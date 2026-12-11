"""译名裁决。"""
from domain.inputs import fail, integer, one, rows, text


def submit_translation(conn, body, role):
    term = text(body, 'term')
    texture = text(body, 'texture')
    language = text(body, 'language')
    phrase = text(body, 'phrase')
    confidence = integer(body, 'confidence', 1,10)
    if language not in ('fr','en','es') or len(phrase.split())>8:
        fail('Use a short documented exhibition translation',400,'translation_shape')

    row_id = conn.execute(
        'INSERT INTO translations (term, texture, language, phrase, confidence) VALUES (?, ?, ?, ?, ?)',
        (term, texture, language, phrase, confidence,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT term, texture, language, phrase, confidence FROM translations WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def term_record(conn, body, role):
    term = text(body, 'term')
    item = one(
        conn,
        'SELECT * FROM translations WHERE term=?',
        (term,),
        'Unknown translations reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def sample_vocab(conn, body, role):
    texture = text(body, 'texture')

    data = rows(
        conn,
        'SELECT term,language,phrase FROM translations WHERE texture=? ORDER BY language,phrase  LIMIT 100',
        (texture,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def language_variants(conn, body, role):
    language = text(body, 'language')

    data = rows(
        conn,
        'SELECT term,texture,confidence FROM translations WHERE language=? ORDER BY confidence DESC,term  LIMIT 100',
        (language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def waiting_terms(conn, body, role):
    language = text(body, 'language')

    data = rows(
        conn,
        "SELECT term,phrase FROM translations WHERE language=? AND status='proposed' ORDER BY term  LIMIT 100",
        (language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def retracted_terms(conn, body, role):

    data = rows(
        conn,
        "SELECT term,phrase,revision FROM translations WHERE status='retracted' ORDER BY term  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def high_confidence(conn, body, role):
    cutoff = integer(body, 'cutoff', 1,10)

    data = rows(
        conn,
        'SELECT language,count(*) AS accepted FROM translations WHERE confidence>=? GROUP BY language ORDER BY language  LIMIT 100',
        (cutoff,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def surface_names(conn, body, role):
    language = text(body, 'language')
    family = text(body, 'family')

    data = rows(
        conn,
        'SELECT t.texture,t.term,t.phrase,x.family FROM translations t JOIN textures x USING(texture) WHERE t.language=? AND x.family=? ORDER BY t.term  LIMIT 100',
        (language, family,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def accept_translation(conn, body, role):
    term = text(body, 'term')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM translations WHERE term=?',
        (term,),
    )
    if previous['status'] != 'proposed':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')
    if previous['confidence']<5:
        fail('Translation needs another human reference',code='weak_translation')
    conn.execute(
        'UPDATE translations SET status=?, revision=revision+1 WHERE term=?',
        ('accepted', term),
    )

    return dict(one(
        conn,
        'SELECT term, status, revision FROM translations WHERE term=?',
        (term,),
    ))



def retract_translation(conn, body, role):
    term = text(body, 'term')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM translations WHERE term=?',
        (term,),
    )
    if previous['status'] != 'accepted':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE translations SET status=?, revision=revision+1 WHERE term=?',
        ('retracted', term),
    )

    return dict(one(
        conn,
        'SELECT term, status, revision FROM translations WHERE term=?',
        (term,),
    ))




from unicodedata import normalize,combining

def words(phrase):
    return {''.join(c for c in normalize('NFKD',w.casefold()) if not combining(c)) for w in phrase.split()}


def candidate_textures(conn,locale,query):
    search=words(query)
    scored={}
    for entry in rows(conn,"SELECT t.*,x.revision AS texture_revision FROM translations t JOIN textures x USING(texture) WHERE t.language=? AND t.status='accepted' AND x.state='displayed' ORDER BY term",(locale,)):
        target=words(entry['phrase'])
        common=search&target
        if not common:
            continue
        grade=3*len(common)/len(search|target)+entry['confidence']/20
        result=dict(texture=entry['texture'],term=entry['term'],term_revision=entry['revision'],texture_revision=entry['texture_revision'],score=round(grade,5))
        if entry['texture'] not in scored or scored[entry['texture']]['score']<result['score']:
            scored[entry['texture']]=result
    return sorted(scored.values(),key=lambda r:(-r['score'],r['texture']))[:20]
