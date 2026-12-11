"""纸面纹理登记。"""
from domain.inputs import fail, integer, one, rows, text


def register_texture(conn, body, role):
    texture = text(body, 'texture')
    workshop = text(body, 'workshop')
    family = text(body, 'family')
    roughness = integer(body, 'roughness', 1,5)
    weight = integer(body, 'weight', 20,500)
    if family not in ('laid','wove','flecked'):
        fail('Record the forming screen family',400,'paper_family')

    row_id = conn.execute(
        'INSERT INTO textures (texture, workshop, family, roughness, weight) VALUES (?, ?, ?, ?, ?)',
        (texture, workshop, family, roughness, weight,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT texture, workshop, family, roughness, weight FROM textures WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def texture_record(conn, body, role):
    texture = text(body, 'texture')
    item = one(
        conn,
        'SELECT * FROM textures WHERE texture=?',
        (texture,),
        'Unknown textures reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def workshop_swatches(conn, body, role):
    workshop = text(body, 'workshop')

    data = rows(
        conn,
        'SELECT texture,family,roughness FROM textures WHERE workshop=? ORDER BY texture  LIMIT 100',
        (workshop,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def grammage_range(conn, body, role):
    low = integer(body, 'low', 20,500)
    high = integer(body, 'high', 20,500)

    data = rows(
        conn,
        'SELECT texture,weight FROM textures WHERE weight BETWEEN ? AND ? ORDER BY weight,texture  LIMIT 100',
        (low, high,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def surface_families(conn, body, role):
    workshop = text(body, 'workshop')

    data = rows(
        conn,
        'SELECT family,count(*) AS sheets FROM textures WHERE workshop=? GROUP BY family  LIMIT 100',
        (workshop,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def touch_grade(conn, body, role):
    min = integer(body, 'min', 1,5)

    data = rows(
        conn,
        'SELECT texture,roughness,weight FROM textures WHERE roughness>=? ORDER BY roughness,texture  LIMIT 100',
        (min,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def withdrawn_textures(conn, body, role):

    data = rows(
        conn,
        "SELECT texture,revision FROM textures WHERE state='withdrawn' ORDER BY texture  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def lightweight_sample(conn, body, role):
    family = text(body, 'family')
    max = integer(body, 'max', 20,500)

    data = rows(
        conn,
        'SELECT texture,workshop FROM textures WHERE family=? AND weight<=? ORDER BY texture  LIMIT 100',
        (family, max,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def withdraw_texture(conn, body, role):
    texture = text(body, 'texture')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM textures WHERE texture=?',
        (texture,),
    )
    if previous['state'] != 'displayed':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE textures SET state=?, revision=revision+1 WHERE texture=?',
        ('withdrawn', texture),
    )

    return dict(one(
        conn,
        'SELECT texture, state, revision FROM textures WHERE texture=?',
        (texture,),
    ))
