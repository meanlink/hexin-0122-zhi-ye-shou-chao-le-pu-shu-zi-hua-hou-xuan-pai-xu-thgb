"""拼页清单."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM page_assemblies WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 拼页清单", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('goal')
    if 'goal' in body:
        if type(criterion) is not str:
            raise BusinessError("goal has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM page_assemblies WHERE "goal"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM page_assemblies WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM page_assemblies_revisions "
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
    goal = body.get('goal')
    if type(goal) is not str or not conn.execute(
        "SELECT 1 FROM page_requests WHERE record_id=?", (goal,),
    ).fetchone():
        raise BusinessError("Unknown goal", 422, code="reference")
    if type(body.get('approved_by')) is not str:
        raise BusinessError("approved_by must be text", 400, code="input")
    approved_by = body['approved_by'].strip()
    if not 2 <= len(approved_by) <= 50:
        raise BusinessError("approved_by length outside 2–50", 400, code="input")
    gap_budget = body.get('gap_budget')
    if type(gap_budget) is not int or not 0 <= gap_budget <= 20:
        raise BusinessError("gap_budget must be an integer in 0–20", 400, code="input")
    values = dict(goal=goal, approved_by=approved_by, gap_budget=gap_budget)
    previous = conn.execute("SELECT * FROM page_assemblies WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO page_assemblies ("record_id", "goal", "approved_by", "gap_budget") VALUES (?, ?, ?, ?)',
        (record_id, goal, approved_by, gap_budget),
    )
    return get(conn, record_id)


from domain import request

def validate(conn,value):
    goal = request.get(conn,value['goal'])
    count = goal['stop'] - goal['start'] + 1
    if value['gap_budget'] >= count:
        raise BusinessError('Tolerance must require at least one source leaf',422,code='budget')

def assemble(conn,body,role):
    binder = get(conn,body.get('record_id'))
    goal = request.get(conn,binder['goal'])
    ordered = request.candidates(conn,goal)
    required = ('verso','recto') if goal['order']=='paired' else (None,)
    gaps = []
    items = []
    for leaf in range(goal['start'],goal['stop']+1):
        for side in required:
            pick = next((r for r in ordered if r['first']<=leaf<=r['last']
                         and (side is None or r['side']==side)), None)
            if pick is None:
                gaps.append({'leaf':leaf,'side':side})
                continue
            items.append({'leaf':leaf,'side':pick['side'],'scan':pick['scan_id'],
                          'scan_revision':pick['scan_revision'],'mark_revision':pick['revision']})
    if len(gaps)>binder['gap_budget']:
        raise BusinessError('Usable leaves do not meet the gap budget',code='missing_leaves')
    return {'leaves':items, 'gaps':gaps, 'part':goal['part'], 'request_revision':goal['revision']}
