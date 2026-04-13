"""
goals.py — Savings goal CRUD backed by SQLite.
"""

from .database import get_conn


def _enrich(row: dict) -> dict:
    target = row.get('target', 0) or 0
    saved  = row.get('saved',  0) or 0
    row['percent']   = round(min(100, (saved / target * 100)) if target else 0, 1)
    row['remaining'] = round(max(0, target - saved), 2)
    row['completed'] = saved >= target
    return row


# ── CRUD ──────────────────────────────────────────────────────────────────────

def get_all_goals() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            'SELECT * FROM goals ORDER BY created_at'
        ).fetchall()
    return [_enrich(dict(r)) for r in rows]


def add_goal(name: str, target: float, saved: float = 0.0) -> dict:
    if target <= 0:
        raise ValueError('target must be positive')
    if saved < 0:
        raise ValueError('saved cannot be negative')

    with get_conn() as conn:
        cur = conn.execute(
            'INSERT INTO goals (name, target, saved) VALUES (?, ?, ?)',
            (name.strip(), round(float(target), 2), round(float(saved), 2)),
        )
        row = conn.execute(
            'SELECT * FROM goals WHERE id = ?', (cur.lastrowid,)
        ).fetchone()
    return _enrich(dict(row))


def update_goal_progress(goal_id: int, saved: float) -> dict | None:
    with get_conn() as conn:
        conn.execute(
            'UPDATE goals SET saved = ? WHERE id = ?',
            (round(float(saved), 2), goal_id),
        )
        row = conn.execute(
            'SELECT * FROM goals WHERE id = ?', (goal_id,)
        ).fetchone()
    if row is None:
        return None
    return _enrich(dict(row))


def delete_goal(goal_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute('DELETE FROM goals WHERE id = ?', (goal_id,))
    return cur.rowcount > 0


# ── STATS ─────────────────────────────────────────────────────────────────────

def goals_summary() -> dict:
    goals     = get_all_goals()
    total     = len(goals)
    completed = sum(1 for g in goals if g['completed'])
    return {
        'total':           total,
        'completed':       completed,
        'on_track':        completed,
        'needs_attention': total - completed,
    }
