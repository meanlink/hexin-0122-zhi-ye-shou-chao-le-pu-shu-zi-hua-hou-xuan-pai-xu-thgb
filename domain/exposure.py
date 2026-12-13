"""扫描页束."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM exposures WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 扫描页束", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('book')
    if 'book' in body:
        if type(criterion) is not str:
            raise BusinessError("book has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM exposures WHERE "book"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM exposures WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM exposures_revisions "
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
    book = body.get('book')
    if type(book) is not str or not conn.execute(
        "SELECT 1 FROM codices WHERE record_id=?", (book,),
    ).fetchone():
        raise BusinessError("Unknown book", 422, code="reference")
    start = body.get('start')
    if type(start) is not int or not 1 <= start <= 999:
        raise BusinessError("start must be an integer in 1–999", 400, code="input")
    end = body.get('end')
    if type(end) is not int or not 1 <= end <= 999:
        raise BusinessError("end must be an integer in 1–999", 400, code="input")
    dpi = body.get('dpi')
    if type(dpi) is not int or not 72 <= dpi <= 2400:
        raise BusinessError("dpi must be an integer in 72–2400", 400, code="input")
    state = body.get('state')
    if state not in ('usable', 'void'):
        raise BusinessError("state is outside its supported vocabulary", 400, code="input")
    side = body.get('side')
    if side not in ('recto', 'verso'):
        raise BusinessError("side is outside its supported vocabulary", 400, code="input")
    values = dict(book=book, start=start, end=end, dpi=dpi, state=state, side=side)
    previous = conn.execute("SELECT * FROM exposures WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO exposures ("record_id", "book", "start", "end", "dpi", "state", "side") VALUES (?, ?, ?, ?, ?, ?, ?)',
        (record_id, book, start, end, dpi, state, side),
    )
    return get(conn, record_id)


from domain import codex

def validate(conn,value):
    volume = codex.get(conn,value['book'])
    if not volume['first_leaf'] <= value['start'] <= value['end'] <= volume['folios']:
        raise BusinessError('Exposure does not fit the binding',422,code='range')
    if volume['layout']=='single' and value['side']!='recto':
        raise BusinessError('This binding has no verso exposures',422,code='layout')
    if value['state'] != 'usable':
        raise BusinessError('Register usable exposures only',422,code='state')

def dimensions(conn,body,role):
    scan = get(conn,body.get('record_id'))
    if scan['state'] != 'usable':
        raise BusinessError('Exposure was voided',code='void')
    return {'leaves':list(range(scan['start'],scan['end']+1)), 'side':scan['side'],
            'dpi':scan['dpi'],'revision':scan['revision']}


def change(conn, body, role):
    current = get(conn, body.get('record_id'))
    revision = body.get('expected')
    if type(revision) is not int or revision != current['revision']:
        raise BusinessError('Source revision does not match', code='stale')
    if current['state'] == 'void':
        return current
    if current['state'] != 'usable':
        raise BusinessError('This state does not allow the transition', code='state')
    conn.execute('UPDATE exposures SET state=?,revision=revision+1 WHERE record_id=?',
                 ('void', current['record_id']))
    return get(conn, current['record_id'])
