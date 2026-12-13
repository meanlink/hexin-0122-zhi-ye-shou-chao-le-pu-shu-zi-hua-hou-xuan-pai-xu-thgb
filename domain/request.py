"""拼页范围."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM page_requests WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 拼页范围", 404, code="not_found")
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
        rows = conn.execute('SELECT * FROM page_requests WHERE "book"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM page_requests WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM page_requests_revisions "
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
    part = body.get('part')
    if part not in ('alto', 'bass', 'soprano', 'tenor'):
        raise BusinessError("part is outside its supported vocabulary", 400, code="input")
    start = body.get('start')
    if type(start) is not int or not 1 <= start <= 999:
        raise BusinessError("start must be an integer in 1–999", 400, code="input")
    stop = body.get('stop')
    if type(stop) is not int or not 1 <= stop <= 999:
        raise BusinessError("stop must be an integer in 1–999", 400, code="input")
    minimum_dpi = body.get('minimum_dpi')
    if type(minimum_dpi) is not int or not 72 <= minimum_dpi <= 1200:
        raise BusinessError("minimum_dpi must be an integer in 72–1200", 400, code="input")
    order = body.get('order')
    if order not in ('folio', 'paired'):
        raise BusinessError("order is outside its supported vocabulary", 400, code="input")
    values = dict(book=book, part=part, start=start, stop=stop, minimum_dpi=minimum_dpi, order=order)
    previous = conn.execute("SELECT * FROM page_requests WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO page_requests ("record_id", "book", "part", "start", "stop", "minimum_dpi", "order") VALUES (?, ?, ?, ?, ?, ?, ?)',
        (record_id, book, part, start, stop, minimum_dpi, order),
    )
    return get(conn, record_id)


from domain import codex

def validate(conn,value):
    book = codex.get(conn,value['book'])
    if not book['first_leaf'] <= value['start'] <= value['stop'] <= book['folios']:
        raise BusinessError('Requested extent lies outside the foliation',422,code='range')
    if value['stop']-value['start']>60:
        raise BusinessError('Use a separate work ticket for each section',422,code='extent')
    if value['order']=='paired' and book['layout']!='dual':
        raise BusinessError('Spread order requires double-sided scans',422,code='spread')

def candidates(conn, query):
    return conn.execute("""
        SELECT v.*,s.dpi,s.side,s.revision AS scan_revision,s.record_id AS scan_id
        FROM voice_marks v JOIN exposures s ON s.record_id=v.scan
        WHERE s.book=? AND v.part=? AND s.state='usable' AND s.dpi>=?
          AND v.first<=? AND v.last>=?
        ORDER BY v.confidence DESC,s.dpi DESC,v.record_id
        """,(query['book'],query['part'],query['minimum_dpi'],query['stop'],query['start'])).fetchall()

def sketch(conn,body,role):
    query = get(conn,body.get('record_id'))
    return {'matching_marks':[r['record_id'] for r in candidates(conn,query)], 'revision':query['revision']}
