"""
budget.py — Transaction CRUD and financial summaries backed by SQLite.
"""

from datetime import datetime
from dateutil.relativedelta import relativedelta

from .database import get_conn


# ── CRUD ──────────────────────────────────────────────────────────────────────

def get_all_transactions() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            'SELECT * FROM transactions ORDER BY date DESC, id DESC'
        ).fetchall()
    return [dict(r) for r in rows]


def add_transaction(
    name: str,
    amount: float,
    tx_type: str,
    category: str,
    date: str | None = None,
) -> dict:
    if tx_type not in ('income', 'expense'):
        raise ValueError("type must be 'income' or 'expense'")
    if amount <= 0:
        raise ValueError('amount must be positive')

    date = date or datetime.today().strftime('%Y-%m-%d')

    with get_conn() as conn:
        cur = conn.execute(
            'INSERT INTO transactions (name, amount, type, category, date) '
            'VALUES (?, ?, ?, ?, ?)',
            (name.strip(), round(float(amount), 2), tx_type, category.strip(), date),
        )
        row = conn.execute(
            'SELECT * FROM transactions WHERE id = ?', (cur.lastrowid,)
        ).fetchone()
    return dict(row)


def delete_transaction(tx_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute('DELETE FROM transactions WHERE id = ?', (tx_id,))
    return cur.rowcount > 0


# ── SUMMARIES ─────────────────────────────────────────────────────────────────

def get_monthly_summary(year: int, month: int) -> dict:
    prefix = f'{year}-{month:02d}'

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM transactions WHERE date LIKE ? ORDER BY date",
            (f'{prefix}%',),
        ).fetchall()

    transactions = [dict(r) for r in rows]

    total_income   = sum(t['amount'] for t in transactions if t['type'] == 'income')
    total_expenses = sum(t['amount'] for t in transactions if t['type'] == 'expense')
    net_savings    = round(total_income - total_expenses, 2)
    savings_rate   = round((net_savings / total_income * 100) if total_income else 0, 1)

    by_category: dict[str, float] = {}
    for t in transactions:
        if t['type'] == 'expense':
            by_category[t['category']] = round(
                by_category.get(t['category'], 0) + t['amount'], 2
            )

    return {
        'year':           year,
        'month':          month,
        'total_income':   round(total_income, 2),
        'total_expenses': round(total_expenses, 2),
        'net_savings':    net_savings,
        'savings_rate':   savings_rate,
        'by_category':    by_category,
        'transactions':   transactions,
    }


def get_last_n_months(n: int = 6) -> list[dict]:
    """Income/expense totals for the past N calendar months (oldest → newest)."""
    today     = datetime.today()
    summaries = []

    for i in range(n - 1, -1, -1):
        d = today - relativedelta(months=i)
        s = get_monthly_summary(d.year, d.month)
        summaries.append({
            'label':    d.strftime('%b'),
            'income':   s['total_income'],
            'expenses': s['total_expenses'],
        })

    return summaries
