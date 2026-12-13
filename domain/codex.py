"""馆藏谱册."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM codices WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 馆藏谱册", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('siglum')
    if 'siglum' in body:
        if type(criterion) is not str:
            raise BusinessError("siglum has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM codices WHERE "siglum"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM codices WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM codices_revisions "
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
    if type(body.get('siglum')) is not str:
        raise BusinessError("siglum must be text", 400, code="input")
    siglum = body['siglum'].strip()
    if not 4 <= len(siglum) <= 30:
        raise BusinessError("siglum length outside 4–30", 400, code="input")
    folios = body.get('folios')
    if type(folios) is not int or not 1 <= folios <= 999:
        raise BusinessError("folios must be an integer in 1–999", 400, code="input")
    first_leaf = body.get('first_leaf')
    if type(first_leaf) is not int or not 1 <= first_leaf <= 999:
        raise BusinessError("first_leaf must be an integer in 1–999", 400, code="input")
    layout = body.get('layout')
    if layout not in ('dual', 'single'):
        raise BusinessError("layout is outside its supported vocabulary", 400, code="input")
    state = body.get('state')
    if state not in ('intake', 'closed'):
        raise BusinessError("state is outside its supported vocabulary", 400, code="input")
    values = dict(siglum=siglum, folios=folios, first_leaf=first_leaf, layout=layout, state=state)
    previous = conn.execute("SELECT * FROM codices WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO codices ("record_id", "siglum", "folios", "first_leaf", "layout", "state") VALUES (?, ?, ?, ?, ?, ?)',
        (record_id, siglum, folios, first_leaf, layout, state),
    )
    return get(conn, record_id)


def validate(conn, value):
    if value['first_leaf'] > value['folios']:
        raise BusinessError('First leaf is beyond the binding', 422, code='leaf')
    if value['state'] != 'intake':
        raise BusinessError('Only intake codices can be registered', 422, code='state')
    if value['layout'] == 'dual' and value['folios'] - value['first_leaf'] < 2:
        raise BusinessError('A dual layout needs a complete spread', 422, code='spread')

def signature(conn, body, role):
    book = get(conn, body.get('record_id'))
    face_count = book['folios'] - book['first_leaf'] + 1
    return {'siglum':book['siglum'], 'face_count':face_count * 2 if book['layout']=='dual' else face_count,
            'revision':book['revision'], 'layout':book['layout']}
