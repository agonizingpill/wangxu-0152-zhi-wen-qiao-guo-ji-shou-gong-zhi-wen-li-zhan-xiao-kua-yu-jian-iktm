"""分语查询相关性标注。"""
from domain.inputs import fail, integer, one, rows, text


def label_query(conn, body, role):
    judgment = text(body, 'judgment')
    language = text(body, 'language')
    query_phrase = text(body, 'query_phrase')
    texture = text(body, 'texture')
    grade = integer(body, 'grade', 0,3)
    if language not in ('fr','en','es'):
        fail('Record a supported test locale',400,'unsupported_locale')

    row_id = conn.execute(
        'INSERT INTO judgments (judgment, language, query_phrase, texture, grade) VALUES (?, ?, ?, ?, ?)',
        (judgment, language, query_phrase, texture, grade,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT judgment, language, query_phrase, texture, grade FROM judgments WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def judgment_record(conn, body, role):
    judgment = text(body, 'judgment')
    item = one(
        conn,
        'SELECT * FROM judgments WHERE judgment=?',
        (judgment,),
        'Unknown judgments reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def locale_probes(conn, body, role):
    language = text(body, 'language')

    data = rows(
        conn,
        'SELECT judgment,query_phrase,texture,grade FROM judgments WHERE language=? ORDER BY query_phrase,judgment  LIMIT 100',
        (language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def exact_label(conn, body, role):
    query_phrase = text(body, 'query_phrase')
    language = text(body, 'language')

    data = rows(
        conn,
        'SELECT judgment,grade FROM judgments WHERE query_phrase=? AND language=? ORDER BY texture  LIMIT 100',
        (query_phrase, language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def graded_levels(conn, body, role):
    language = text(body, 'language')

    data = rows(
        conn,
        'SELECT grade,count(*) AS labels FROM judgments WHERE language=? GROUP BY grade  LIMIT 100',
        (language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def wrong_texture_labels(conn, body, role):
    texture = text(body, 'texture')

    data = rows(
        conn,
        'SELECT judgment,query_phrase FROM judgments WHERE texture=? AND grade=0 ORDER BY judgment  LIMIT 100',
        (texture,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def void_labels(conn, body, role):

    data = rows(
        conn,
        "SELECT judgment,revision FROM judgments WHERE state='discarded' ORDER BY judgment  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def query_coverage(conn, body, role):
    floor = integer(body, 'floor', 0,3)

    data = rows(
        conn,
        'SELECT language,count(DISTINCT query_phrase) AS phrases FROM judgments WHERE grade>=? GROUP BY language  LIMIT 100',
        (floor,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from math import log2
from domain.term import candidate_textures

def discard_judgment(conn, body, role):
    judgment = text(body, 'judgment')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM judgments WHERE judgment=?',
        (judgment,),
    )
    if previous['state'] != 'active':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE judgments SET state=?, revision=revision+1 WHERE judgment=?',
        ('discarded', judgment),
    )

    return dict(one(
        conn,
        'SELECT judgment, state, revision FROM judgments WHERE judgment=?',
        (judgment,),
    ))




def score_locale(conn,body,role):
    language=text(body,'language')
    probe_rows=rows(conn,"SELECT * FROM judgments WHERE state='active' AND language=? ORDER BY query_phrase,judgment",(language,))
    groups={}
    for row in probe_rows:
        groups.setdefault(row['query_phrase'],{})[row['texture']]=row['grade']
    quality=[]
    for query,expect in groups.items():
        ordered=candidate_textures(conn,language,query)[:5]
        actual=[expect.get(result['texture'],0) for result in ordered]
        ideal=sorted(expect.values(),reverse=True)[:5]
        def dcg(values):
            return sum((2**value-1)/log2(i+2) for i,value in enumerate(values))
        best=dcg(ideal)
        score=dcg(actual)/best if best else float(not ordered)
        quality.append(dict(query=query,score=round(score,6),found=[r['texture'] for r in ordered]))
    return {'queries':len(quality),'minimum_score':min((x['score'] for x in quality),default=0),'judgments':quality}
