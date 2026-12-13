"""声部区间."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM voice_marks WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 声部区间", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('scan')
    if 'scan' in body:
        if type(criterion) is not str:
            raise BusinessError("scan has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM voice_marks WHERE "scan"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM voice_marks WHERE record_id>? ORDER BY record_id LIMIT ?",
            (after, limit + 1),
        ).fetchall()
    return {"items": [dict(row) for row in rows[:limit]],
            "next": rows[limit - 1]["record_id"] if len(rows) > limit else None}


def history(conn, body, role):
    current = get(conn, body.get("record_id"))
    since, limit = body.get("after_revision", 0), body.get("limit", 25)
    if type(since) is not int or not 0 <= since <= current["revision"]:
        raise BusinessError("Revision cursor is out of range", 400, code="input")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("History limit must be in 1–100", 400, code="input")
    rows = conn.execute(
        "SELECT revision,snapshot,recorded_at FROM voice_marks_revisions "
        "WHERE record_id=? AND revision>? ORDER BY revision LIMIT ?",
        (current["record_id"], since, limit + 1),
    ).fetchall()
    return {
        "record_id": current["record_id"], "revision": current["revision"],
        "history": [{"revision": row["revision"], "recorded_at": row["recorded_at"],
                      "snapshot": json.loads(row["snapshot"])} for row in rows[:limit]],
        "next_revision": rows[limit - 1]["revision"] if len(rows) > limit else None,
    }


def create(conn, body, role):
    record_id = body.get("record_id")
    if type(record_id) is not str or not 1 <= len(record_id.strip()) <= 64:
        raise BusinessError("record_id must identify the source record", 400, code="input")
    record_id = record_id.strip()
    scan = body.get('scan')
    if type(scan) is not str or not conn.execute(
        "SELECT 1 FROM exposures WHERE record_id=?", (scan,),
    ).fetchone():
        raise BusinessError("Unknown scan", 422, code="reference")
    part = body.get('part')
    if part not in ('alto', 'bass', 'soprano', 'tenor'):
        raise BusinessError("part is outside its supported vocabulary", 400, code="input")
    first = body.get('first')
    if type(first) is not int or not 1 <= first <= 999:
        raise BusinessError("first must be an integer in 1–999", 400, code="input")
    last = body.get('last')
    if type(last) is not int or not 1 <= last <= 999:
        raise BusinessError("last must be an integer in 1–999", 400, code="input")
    confidence = body.get('confidence')
    if type(confidence) is not int or not 0 <= confidence <= 100:
        raise BusinessError("confidence must be an integer in 0–100", 400, code="input")
    values = dict(scan=scan, part=part, first=first, last=last, confidence=confidence)
    previous = conn.execute("SELECT * FROM voice_marks WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO voice_marks ("record_id", "scan", "part", "first", "last", "confidence") VALUES (?, ?, ?, ?, ?, ?)',
        (record_id, scan, part, first, last, confidence),
    )
    return get(conn, record_id)


from domain import exposure

def validate(conn,value):
    scan = exposure.get(conn,value['scan'])
    if scan['state']!='usable':
        raise BusinessError('Voice marks need a usable scan',422,code='void')
    if not scan['start'] <= value['first'] <= value['last'] <= scan['end']:
        raise BusinessError('Voice interval must sit inside the exposure',422,code='interval')
    if value['confidence']<50:
        raise BusinessError('Uncertain annotation requires reconciliation',422,code='uncertain')

def intervals(conn,body,role):
    ref = exposure.dimensions(conn,body,role)
    voices = conn.execute('SELECT part,first,last,confidence FROM voice_marks WHERE scan=? ORDER BY first,part',
                         (body['record_id'],)).fetchall()
    return {'voices':[dict(row) for row in voices], 'scan_revision':ref['revision']}
