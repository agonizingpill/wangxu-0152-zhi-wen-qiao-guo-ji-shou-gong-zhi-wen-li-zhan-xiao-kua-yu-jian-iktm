"""跨语言检索发布。"""
from domain.inputs import fail, integer, number, one, rows, text


def publish_locale(conn, body, role):
    edition = text(body, 'edition')
    language = text(body, 'language')
    minimum = integer(body, 'minimum', 1,100)
    threshold = number(body, 'threshold', 0,1)
    grade=score_locale(conn,{'language':language},role)
    if grade['queries']<minimum or grade['minimum_score']<threshold:
        fail('Relevance grade or locale coverage is below the release rule',code='relevance_gate')
    pin=signature(conn,language)

    row_id = conn.execute(
        'INSERT INTO editions (edition, language, minimum, threshold) VALUES (?, ?, ?, ?)',
        (edition, language, minimum, threshold,),
    ).lastrowid
    conn.execute('UPDATE editions SET signature=?,score=? WHERE edition=?',(pin,grade['minimum_score'],edition))
    recorded = one(
        conn,
        'SELECT edition, language, minimum, threshold FROM editions WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def edition_record(conn, body, role):
    edition = text(body, 'edition')
    item = one(
        conn,
        'SELECT * FROM editions WHERE edition=?',
        (edition,),
        'Unknown editions reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def release_book(conn, body, role):
    language = text(body, 'language')

    data = rows(
        conn,
        'SELECT edition,minimum,threshold,state FROM editions WHERE language=? ORDER BY edition  LIMIT 100',
        (language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def language_status(conn, body, role):

    data = rows(
        conn,
        "SELECT language,count(*) AS running FROM editions WHERE state='serving' GROUP BY language  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def stale_release_book(conn, body, role):

    data = rows(
        conn,
        "SELECT edition,signature FROM editions WHERE state='stale' ORDER BY edition  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def high_quality_release(conn, body, role):
    cutoff = number(body, 'cutoff', 0,1)

    data = rows(
        conn,
        'SELECT edition,score FROM editions WHERE score>=? ORDER BY score DESC,edition  LIMIT 100',
        (cutoff,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def releases_sample_floor(conn, body, role):
    minimum = integer(body, 'minimum', 1,100)

    data = rows(
        conn,
        'SELECT edition,language,minimum FROM editions WHERE minimum>=? ORDER BY minimum,edition  LIMIT 100',
        (minimum,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from hashlib import sha256
from domain.judgment import score_locale
from domain.term import candidate_textures


def signature(conn,locale):
    terms=rows(conn,'SELECT t.term,t.status,t.revision,x.revision AS tex FROM translations t JOIN textures x USING(texture) WHERE language=? ORDER BY term',(locale,))
    labels=rows(conn,'SELECT judgment,revision,state FROM judgments WHERE language=? ORDER BY judgment',(locale,))
    return sha256(repr((terms,labels)).encode()).hexdigest()


def expire(conn):
    for edition in rows(conn,"SELECT * FROM editions WHERE state='serving'"):
        if edition['signature']!=signature(conn,edition['language']):
            conn.execute("UPDATE editions SET state='stale' WHERE edition=?",(edition['edition'],))



def fair_lookup(conn,body,role):
    edition=edition_record(conn,body,role)
    phrase=text(body,'phrase')
    if edition['state']!='serving' or edition['signature']!=signature(conn,edition['language']):
        return {'mode':'paper_catalog','hits':[],'reason':'regrade_locale'}
    items=[]
    for result in candidate_textures(conn,edition['language'],phrase):
        offers=rows(conn,"SELECT sheet,maker,public_name,stock FROM sheets WHERE texture=? AND state='offered' AND stock>0 ORDER BY sheet LIMIT 10",(result['texture'],))
        for offer in offers:
            items.append({**offer,'score':result['score'],'term':result['term']})
    return {'mode':'translated','hits':items[:20],'reason':'matched' if items else 'no_live_stock'}
