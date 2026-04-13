"""
caps.py — Per-category monthly spending caps backed by SQLite.
"""

from .database import get_conn


# ── CRUD ──────────────────────────────────────────────────────────────────────

def get_all_caps() -> dict[str, float]:
    with get_conn() as conn:
        rows = conn.execute('SELECT category, amount FROM caps').fetchall()
    return {r['category']: r['amount'] for r in rows}


def set_cap(category: str, amount: float) -> dict:
    if amount < 0:
        raise ValueError('Cap amount cannot be negative')

    with get_conn() as conn:
        conn.execute(
            'INSERT INTO caps (category, amount) VALUES (?, ?) '
            'ON CONFLICT(category) DO UPDATE SET amount = excluded.amount, '
            "updated_at = datetime('now')",
            (category, round(float(amount), 2)),
        )
    return get_all_caps()


def delete_cap(category: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute('DELETE FROM caps WHERE category = ?', (category,))
    return cur.rowcount > 0


# ── STATUS ────────────────────────────────────────────────────────────────────

def caps_status(by_category: dict[str, float]) -> list[dict]:
    """Compare actual spending against caps for the current month."""
    caps   = get_all_caps()
    result = []

    for cat, cap in caps.items():
        spent = by_category.get(cat, 0.0)
        pct   = round((spent / cap * 100) if cap else 0, 1)
        over  = spent > cap

        result.append({
            'category':  cat,
            'cap':       cap,
            'spent':     round(spent, 2),
            'remaining': round(max(0, cap - spent), 2),
            'percent':   min(pct, 100),
            'over':      over,
            'status':    'over' if over else ('warning' if pct >= 80 else 'ok'),
        })

    for cat, spent in by_category.items():
        if cat not in caps:
            result.append({
                'category':  cat,
                'cap':       None,
                'spent':     round(spent, 2),
                'remaining': None,
                'percent':   None,
                'over':      False,
                'status':    'uncapped',
            })

    return sorted(result, key=lambda x: (x['status'] == 'uncapped', x['category']))
