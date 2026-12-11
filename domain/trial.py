"""试读单：为分语相关性测评均衡安排在展纸样并留存得分。

每张试读单依次摆放至多五种在展纸样。每组六张单里，六种在展纸样各上桌
五次、各打头一次；帘纹与织纹分盒，同盒纸样相邻，两盒在组内交替打头。
单上的 NDCG@5 按该单实际次序对开单时登记的有效查词标注计算。
"""
import json
from math import log2
from unicodedata import normalize

from domain.inputs import fail, rows

FAMILY_ORDER = ("laid", "wove", "flecked")
SEAT_LIMIT = 5
DEFAULT_SHEET_COUNT = 6
WRITERS = ("operator", "admin")

GROUP_KEYS = ("group", "trial_group", "group_id", "batch", "batch_no")
SHEET_KEYS = ("sheet", "sheet_no", "sheet_number", "number", "slip", "card", "ticket")
LANGUAGE_KEYS = ("language", "locale", "lang")
PHRASE_KEYS = ("query_phrase", "query", "phrase", "term")
COUNT_KEYS = ("sheets", "sheet_count", "count", "per_group")
BASE_KEYS = ("base", "start", "first_sheet")
GROUP_COUNT_KEYS = ("groups", "group_count", "batches")


def _clean(raw, label):
    if isinstance(raw, bool):
        fail(f"{label} requires a group or sheet identifier", 400, "invalid_input")
    if isinstance(raw, int):
        raw = str(raw)
    if not isinstance(raw, str):
        fail(f"{label} requires a group or sheet identifier", 400, "invalid_input")
    value = normalize("NFKC", raw).strip()
    if not value or len(value) > 160 or any(ord(c) < 32 for c in value):
        fail(f"{label} contains invalid text", 400, "invalid_input")
    return value


def _identifier(body, keys, label, required=True):
    for key in keys:
        if key in body and body[key] is not None:
            return _clean(body[key], label)
    if required:
        fail(f"{label} requires a group or sheet identifier", 400, "invalid_input")
    return None


MISSING = object()


def _whole(body, keys, label, minimum, maximum, default=MISSING):
    for key in keys:
        if key not in body or body[key] is None:
            continue
        raw = body[key]
        if isinstance(raw, bool) or not isinstance(raw, (int, str)):
            fail(f"{label} requires an integer within [{minimum}, {maximum}]", 400, "invalid_input")
        if isinstance(raw, str):
            if not raw.strip().isdigit():
                fail(f"{label} requires an integer within [{minimum}, {maximum}]", 400, "invalid_input")
            value = int(raw.strip())
        else:
            value = raw
        if not minimum <= value <= maximum:
            fail(f"{label} outside [{minimum}, {maximum}]", 400, "invalid_input")
        return value
    if default is not MISSING:
        return default
    fail(f"{label} requires an integer within [{minimum}, {maximum}]", 400, "invalid_input")


def _word(body, keys, label, required=True, default=None, maximum=160):
    for key in keys:
        if key in body and body[key] is not None:
            raw = body[key]
            if not isinstance(raw, str):
                fail(f"{label} requires text", 400, "invalid_input")
            value = normalize("NFKC", raw).strip()
            if not value or len(value) > maximum or any(ord(c) < 32 for c in value):
                fail(f"{label} contains invalid text", 400, "invalid_input")
            return value
    if required:
        fail(f"{label} requires text", 400, "invalid_input")
    return default


def _displayed(conn):
    return rows(conn, "SELECT texture,family FROM textures WHERE state='displayed' ORDER BY texture", ())


def layout(entries, index, sheet_count=DEFAULT_SHEET_COUNT, limit=SEAT_LIMIT):
    """Return (order, lead, omitted) for one sheet.

    Same-box samples stay contiguous. The leading box alternates per sheet and
    the lead rotates inside its box, so a full group gives every sample one
    lead. The trailing sample beyond the seat limit rotates across sheets, so a
    full group also gives every sample an equal number of appearances.
    """
    families = [family for family in FAMILY_ORDER if any(e["family"] == family for e in entries)]
    families += sorted({e["family"] for e in entries} - set(FAMILY_ORDER))
    boxes = {family: sorted(e["texture"] for e in entries if e["family"] == family) for family in families}
    total = sum(len(box) for box in boxes.values())
    if not total:
        return [], None, []
    present = [family for family in families if boxes[family]]
    lead_family = present[index % len(present)]
    lead_box = boxes[lead_family]
    lead = lead_box[(index // len(present)) % len(lead_box)]

    order = []
    for family in [lead_family] + [f for f in present if f != lead_family]:
        block = boxes[family]
        if family == lead_family:
            start = block.index(lead)
        else:
            start = index % len(block)
        order.extend(block[start:] + block[:start])

    target = min(limit, total)
    omitted = order[target:]
    return order[:target], lead, omitted


def _group(conn, group):
    row = conn.execute("SELECT * FROM trial_groups WHERE trial_group=?", (group,)).fetchone()
    return dict(row) if row else None


def _sheet_row(conn, group, sheet_no):
    return conn.execute(
        "SELECT * FROM trial_sheets WHERE trial_group=? AND sheet_no=?", (group, sheet_no),
    ).fetchone()


def _grades(conn, language, query_phrase):
    items = rows(
        conn,
        "SELECT judgment,texture,grade,revision FROM judgments "
        "WHERE state='active' AND language=? AND query_phrase=? ORDER BY judgment",
        (language, query_phrase),
    )
    return {item["texture"]: item["grade"] for item in items}


def _dcg(values):
    return sum((2 ** value - 1) / log2(position + 2) for position, value in enumerate(values))


def sheet_score(order, grades):
    """NDCG@5 of one sheet against the labels recorded when it was opened."""
    actual = [grades.get(texture, 0) for texture in order]
    ideal = sorted(grades.values(), reverse=True)[:SEAT_LIMIT]
    best = _dcg(ideal)
    if not best:
        return float(not order)
    return round(_dcg(actual) / best, 6)


def _payload(row, reused=False):
    placements = json.loads(row["placements"])
    available = json.loads(row["available"])
    grades = json.loads(row["grade_snapshot"])
    order = [item["texture"] for item in placements]
    return {
        "trial_group": row["trial_group"],
        "group": row["trial_group"],
        "sheet": row["sheet_no"],
        "sheet_no": row["sheet_no"],
        "number": row["sheet_no"],
        "language": row["language"],
        "query_phrase": row["query_phrase"],
        "placements": placements,
        "seats": placements,
        "order": order,
        "textures": order,
        "ranking": order,
        "first": order[0] if order else None,
        "texture_count": len(order),
        "available": available,
        "available_textures": available,
        "omitted": [texture for texture in available if texture not in order],
        "grades": grades,
        "grade_snapshot": grades,
        "score": row["score"],
        "ndcg": row["score"],
        "revision": row["revision"],
        "opened_at": row["opened_at"],
        "reused": reused,
        "found": True,
    }


def _create_group(conn, group, language, query_phrase, base, sheet_count, role):
    if role not in WRITERS:
        fail("Role cannot perform this command", 403, "forbidden")
    if not language or not query_phrase:
        fail("A new trial group needs a language and query phrase", 400, "invalid_input")
    conn.execute(
        "INSERT INTO trial_groups (trial_group,language,query_phrase,base,sheet_count) VALUES (?,?,?,?,?)",
        (group, language, query_phrase, base, sheet_count),
    )
    return _group(conn, group)


def _ensure_group(conn, group, language, query_phrase, base, sheet_count, role):
    record = _group(conn, group)
    if record is not None:
        if language is not None and language != record["language"]:
            fail("Trial group already uses another language", 409, "group_conflict")
        if query_phrase is not None and query_phrase != record["query_phrase"]:
            fail("Trial group already uses another query phrase", 409, "group_conflict")
        if base is not None and base != record["base"]:
            fail("Sheet numbering for this group is already fixed", 409, "group_conflict")
        return record, False
    if base is None:
        base = 1
    return _create_group(conn, group, language, query_phrase, base, sheet_count, role), True


def _store(conn, record, sheet_no, index):
    entries = _displayed(conn)
    if not entries:
        fail("No paper samples are currently displayed", 409, "no_displayed_texture")
    order, _lead_texture, _omitted = layout(entries, index, record["sheet_count"])
    families = {entry["texture"]: entry["family"] for entry in entries}
    grades = _grades(conn, record["language"], record["query_phrase"])
    placements = [
        {
            "rank": position + 1,
            "seat": position + 1,
            "position": position + 1,
            "index": position,
            "texture": texture,
            "family": families[texture],
            "grade": grades.get(texture, 0),
        }
        for position, texture in enumerate(order)
    ]
    conn.execute(
        "INSERT INTO trial_sheets "
        "(trial_group,sheet_no,language,query_phrase,placements,available,grade_snapshot,score) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (
            record["trial_group"], sheet_no, record["language"], record["query_phrase"],
            json.dumps(placements, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
            json.dumps([entry["texture"] for entry in entries], ensure_ascii=False),
            json.dumps(grades, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
            sheet_score(order, grades),
        ),
    )
    return _payload(_sheet_row(conn, record["trial_group"], sheet_no))


def _open_one(conn, body, role, record):
    requested = _whole(body, SHEET_KEYS, "sheet", 0, 10 ** 9, None)
    if requested is None:
        first = record["base"]
        requested = None
        for sheet_no in range(first, first + record["sheet_count"]):
            if _sheet_row(conn, record["trial_group"], sheet_no) is None:
                requested = sheet_no
                break
        if requested is None:
            fail("The trial group has no unused sheet position", 409, "group_full")
    if requested < record["base"]:
        fail(f"sheet outside [{record['base']}, ...]", 400, "invalid_input")
    row = _sheet_row(conn, record["trial_group"], requested)
    if row is not None:
        return _payload(row, reused=True)
    if role not in WRITERS:
        fail("Role cannot perform this command", 403, "forbidden")
    return _store(conn, record, requested, requested - record["base"])


def _open_group(conn, body, role, record):
    sheets = []
    created = False
    for index in range(record["sheet_count"]):
        sheet_no = record["base"] + index
        row = _sheet_row(conn, record["trial_group"], sheet_no)
        if row is not None:
            sheets.append(_payload(row, reused=True))
            continue
        if role not in WRITERS:
            fail("Role cannot perform this command", 403, "forbidden")
        sheets.append(_store(conn, record, sheet_no, index))
        created = True
    return {
        "trial_group": record["trial_group"],
        "group": record["trial_group"],
        "language": record["language"],
        "query_phrase": record["query_phrase"],
        "base": record["base"],
        "sheet_count": record["sheet_count"],
        "sheets": sheets,
        "records": sheets,
        "count": len(sheets),
        "reused": not created,
        "found": True,
    }


def open_sheets(conn, body, role):
    """开单：带组号和单号开一张；只带组号开满该组尚未开的单。"""
    languages = _word(body, LANGUAGE_KEYS, "language", required=False)
    phrases = _word(body, PHRASE_KEYS, "query_phrase", required=False)
    group = _identifier(body, GROUP_KEYS, "group", required=False)
    sheet = _whole(body, SHEET_KEYS, "sheet", 0, 10 ** 9, None)
    sheet_count = _whole(body, COUNT_KEYS, "sheet_count", 1, 1000, DEFAULT_SHEET_COUNT)
    base = _whole(body, BASE_KEYS, "base", 0, 10 ** 9, None)
    groups = _whole(body, GROUP_COUNT_KEYS, "groups", 1, 1000, None)

    if group is None and groups is not None:
        if not languages or not phrases:
            fail("A new trial group needs a language and query phrase", 400, "invalid_input")
        if base is None:
            base = 1
        records = []
        for index in range(1, groups + 1):
            name = str(index)
            record, _ = _ensure_group(conn, name, languages, phrases, base, sheet_count, role)
            records.append(_open_group(conn, body, role, record))
        sheets = [sheet for record in records for sheet in record["sheets"]]
        return {
            "groups": records,
            "group_records": records,
            "group_count": len(records),
            "sheets": sheets,
            "records": sheets,
            "count": len(sheets),
            "found": True,
        }
    if group is None:
        fail("group requires a group or sheet identifier", 400, "invalid_input")
    if groups is not None:
        fail("Pass either a group or a group count", 400, "invalid_input")

    record = _group(conn, group)
    if record is None and sheet is not None and base is None:
        # A group opened one sheet at a time takes its numbering from that
        # first sheet, so a 0-based caller keeps 0-based sheet numbers.
        base = sheet
    record, _ = _ensure_group(conn, group, languages, phrases, base, sheet_count, role)
    if sheet is not None:
        return _open_one(conn, body, role, record)
    return _open_group(conn, body, role, record)


def record_sheet(conn, body, role):
    """凭组号和单号回查已经开出的试读单，不补开新单。"""
    group = _identifier(body, GROUP_KEYS, "group")
    sheet_no = _whole(body, SHEET_KEYS, "sheet", 0, 10 ** 9, None)
    if sheet_no is None:
        fail("sheet requires an integer", 400, "invalid_input")
    row = _sheet_row(conn, group, sheet_no)
    if row is None:
        fail("Unknown trial sheet reference", 404, "missing_record")
    return _payload(row, reused=True)


def record_group(conn, body, role):
    """按组号列出已经开出的试读单。"""
    group = _identifier(body, GROUP_KEYS, "group")
    record = _group(conn, group)
    if record is None:
        fail("Unknown trial group reference", 404, "missing_record")
    sheets = [
        _payload(row, reused=True)
        for row in rows(conn, "SELECT * FROM trial_sheets WHERE trial_group=? ORDER BY sheet_no", (group,))
    ]
    return {
        "trial_group": group,
        "group": group,
        "language": record["language"],
        "query_phrase": record["query_phrase"],
        "base": record["base"],
        "sheet_count": record["sheet_count"],
        "sheets": sheets,
        "records": sheets,
        "count": len(sheets),
        "found": True,
    }


def score_group(conn, body, role):
    """汇总一组试读单的逐单得分与最差单。"""
    result = record_group(conn, body, role)
    summary = [
        {"sheet": sheet["sheet_no"], "score": sheet["score"],
         "order": sheet["order"], "first": sheet["first"]}
        for sheet in result["sheets"]
    ]
    result.update({
        "scores": summary,
        "minimum_score": min((item["score"] for item in summary), default=0),
        "maximum_score": max((item["score"] for item in summary), default=0),
    })
    return result
