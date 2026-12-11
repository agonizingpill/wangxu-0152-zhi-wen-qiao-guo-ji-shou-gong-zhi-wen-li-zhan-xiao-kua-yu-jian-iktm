"""展销的纸张目录。"""
from domain.inputs import fail, integer, one, rows, text


def offer_sheet(conn, body, role):
    sheet = text(body, 'sheet')
    texture = text(body, 'texture')
    maker = text(body, 'maker')
    stock = integer(body, 'stock', 1,1000)
    region = text(body, 'region')
    public_name = text(body, 'public_name')
    if one(conn,'SELECT state FROM textures WHERE texture=?',(texture,))['state']!='displayed':
        fail('The texture sample is no longer in the display',code='texture_closed')

    row_id = conn.execute(
        'INSERT INTO sheets (sheet, texture, maker, stock, region, public_name) VALUES (?, ?, ?, ?, ?, ?)',
        (sheet, texture, maker, stock, region, public_name,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT sheet, texture, maker, stock, region, public_name FROM sheets WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def sheet_record(conn, body, role):
    sheet = text(body, 'sheet')
    item = one(
        conn,
        'SELECT * FROM sheets WHERE sheet=?',
        (sheet,),
        'Unknown sheets reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def maker_catalog(conn, body, role):
    maker = text(body, 'maker')

    data = rows(
        conn,
        'SELECT sheet,stock,public_name FROM sheets WHERE maker=? ORDER BY public_name  LIMIT 100',
        (maker,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def texture_availability(conn, body, role):
    texture = text(body, 'texture')

    data = rows(
        conn,
        'SELECT texture,sum(stock) AS inventory FROM sheets WHERE texture=? GROUP BY texture  LIMIT 100',
        (texture,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def region_offer(conn, body, role):
    region = text(body, 'region')

    data = rows(
        conn,
        "SELECT sheet,maker,public_name FROM sheets WHERE region=? AND state='offered' AND stock>0 ORDER BY sheet  LIMIT 100",
        (region,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def paper_supply(conn, body, role):
    minimum = integer(body, 'minimum', 1,1000)

    data = rows(
        conn,
        'SELECT sheet,stock FROM sheets WHERE stock>=? ORDER BY stock DESC,sheet  LIMIT 100',
        (minimum,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def withdrawn_sheets(conn, body, role):

    data = rows(
        conn,
        "SELECT sheet,revision FROM sheets WHERE state='removed' ORDER BY sheet  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def weight_stock(conn, body, role):
    weight = integer(body, 'weight', 20,500)

    data = rows(
        conn,
        'SELECT s.sheet,t.weight,s.stock FROM sheets s JOIN textures t USING(texture) WHERE t.weight<=? ORDER BY t.weight,s.sheet  LIMIT 100',
        (weight,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def remove_sheet(conn, body, role):
    sheet = text(body, 'sheet')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM sheets WHERE sheet=?',
        (sheet,),
    )
    if previous['state'] != 'offered':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE sheets SET state=?, revision=revision+1 WHERE sheet=?',
        ('removed', sheet),
    )

    return dict(one(
        conn,
        'SELECT sheet, state, revision FROM sheets WHERE sheet=?',
        (sheet,),
    ))




def reduce_stock(conn,body,role):
    item=sheet_record(conn,body,role)
    qty=integer(body,'qty',1,1000)
    if item['state']!='offered' or qty>item['stock'] or item['revision']!=integer(body,'revision',1):
        fail('Confirm the current offered quantity before a sale',code='stock_conflict')
    conn.execute('UPDATE sheets SET stock=stock-?,revision=revision+1 WHERE sheet=?',(qty,item['sheet']))
    return sheet_record(conn,body,role)
