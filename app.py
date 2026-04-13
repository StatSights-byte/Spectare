"""
Spectāre – Personal Finance Application
Flask backend entry point.

Run:
    python app.py           (development)
    flask run               (also development)
"""

from datetime import datetime
from flask import Flask, jsonify, render_template, request, Response, make_response

from services import budget, goals, stocks, caps as caps_svc, export as export_svc
from services.database import init_db

app = Flask(__name__)

# Initialise SQLite schema and migrate legacy JSON data on first run
with app.app_context():
    init_db()


# ── UTILITY ───────────────────────────────────────────────────────────────────

def _today() -> tuple[int, int]:
    now = datetime.today()
    return now.year, now.month


def _err(msg: str, code: int = 400):
    return jsonify({'error': msg}), code


# ══════════════════════════════════════════════════════════════════════════════
# FRONTEND
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    """Serve the Spectāre single-page app."""
    return render_template('index.html')


# ══════════════════════════════════════════════════════════════════════════════
# TRANSACTIONS
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/transactions', methods=['GET'])
def list_transactions():
    """
    GET /api/transactions
    Optional query params:
        year=2025&month=3   → filter by month
    """
    year  = request.args.get('year',  type=int)
    month = request.args.get('month', type=int)

    if year and month:
        data = budget.get_monthly_summary(year, month)
        return jsonify(data['transactions'])

    return jsonify(budget.get_all_transactions())


@app.route('/api/transactions', methods=['POST'])
def create_transaction():
    """
    POST /api/transactions
    Body JSON: { name, amount, type, category, date? }
    """
    body = request.get_json(force=True) or {}
    try:
        tx = budget.add_transaction(
            name     = body.get('name', ''),
            amount   = body.get('amount', 0),
            tx_type  = body.get('type', ''),
            category = body.get('category', 'Other'),
            date     = body.get('date'),
        )
        return jsonify(tx), 201
    except ValueError as e:
        return _err(str(e))


@app.route('/api/transactions/<int:tx_id>', methods=['DELETE'])
def delete_transaction(tx_id: int):
    """DELETE /api/transactions/<id>"""
    if budget.delete_transaction(tx_id):
        return jsonify({'deleted': tx_id})
    return _err('Transaction not found', 404)


# ══════════════════════════════════════════════════════════════════════════════
# SUMMARIES & CHARTS
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/summary')
def monthly_summary():
    """
    GET /api/summary?year=2025&month=3
    Defaults to the current month.
    """
    year, month = _today()
    year  = request.args.get('year',  default=year,  type=int)
    month = request.args.get('month', default=month, type=int)
    return jsonify(budget.get_monthly_summary(year, month))


@app.route('/api/summary/trend')
def trend():
    """
    GET /api/summary/trend?months=6
    Returns income/expense totals for the last N months (for line chart).
    """
    n = request.args.get('months', default=6, type=int)
    return jsonify(budget.get_last_n_months(n))


# ══════════════════════════════════════════════════════════════════════════════
# GOALS
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/goals', methods=['GET'])
def list_goals():
    """GET /api/goals"""
    return jsonify(goals.get_all_goals())


@app.route('/api/goals', methods=['POST'])
def create_goal():
    """
    POST /api/goals
    Body JSON: { name, target, saved? }
    """
    body = request.get_json(force=True) or {}
    try:
        goal = goals.add_goal(
            name   = body.get('name', ''),
            target = body.get('target', 0),
            saved  = body.get('saved', 0),
        )
        return jsonify(goal), 201
    except ValueError as e:
        return _err(str(e))


@app.route('/api/goals/<int:goal_id>', methods=['PATCH'])
def update_goal(goal_id: int):
    """
    PATCH /api/goals/<id>
    Body JSON: { saved: <new_amount> }
    """
    body  = request.get_json(force=True) or {}
    saved = body.get('saved')
    if saved is None:
        return _err("'saved' field required")
    updated = goals.update_goal_progress(goal_id, saved)
    if updated is None:
        return _err('Goal not found', 404)
    return jsonify(updated)


@app.route('/api/goals/<int:goal_id>', methods=['DELETE'])
def delete_goal(goal_id: int):
    """DELETE /api/goals/<id>"""
    if goals.delete_goal(goal_id):
        return jsonify({'deleted': goal_id})
    return _err('Goal not found', 404)


@app.route('/api/goals/summary')
def goals_summary():
    """GET /api/goals/summary — counts for the overview metric card."""
    return jsonify(goals.goals_summary())


# ══════════════════════════════════════════════════════════════════════════════
# STOCKS & PROJECTIONS
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/stocks')
def get_stocks():
    """
    GET /api/stocks?tickers=AAPL,MSFT,VOO
    Defaults to the built-in watchlist if no tickers param supplied.
    """
    raw     = request.args.get('tickers', '')
    tickers = [t.strip().upper() for t in raw.split(',') if t.strip()] or None
    return jsonify(stocks.get_watchlist(tickers))


@app.route('/api/stocks/<ticker>/history')
def stock_history(ticker: str):
    """
    GET /api/stocks/AAPL/history?period=6mo
    period: 1mo | 3mo | 6mo | 1y | 5y
    """
    period = request.args.get('period', '6mo')
    return jsonify(stocks.get_price_history(ticker.upper(), period))


@app.route('/api/projections')
def projections():
    """
    GET /api/projections?monthly=500&years=20
    Returns scenario totals + year-by-year chart data.
    """
    monthly = request.args.get('monthly', default=500,  type=float)
    years   = request.args.get('years',   default=20,   type=int)
    return jsonify(stocks.scenario_analysis(monthly, years))


# ══════════════════════════════════════════════════════════════════════════════
# SPENDING CAPS
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/caps', methods=['GET'])
def get_caps():
    """GET /api/caps — all category caps."""
    return jsonify(caps_svc.get_all_caps())


@app.route('/api/caps', methods=['POST'])
def set_cap():
    """
    POST /api/caps
    Body JSON: { category: str, amount: float }
    """
    body = request.get_json(force=True) or {}
    try:
        result = caps_svc.set_cap(
            category=body.get('category', ''),
            amount=body.get('amount', 0),
        )
        return jsonify(result), 201
    except ValueError as e:
        return _err(str(e))


@app.route('/api/caps/<category>', methods=['DELETE'])
def delete_cap(category: str):
    """DELETE /api/caps/<category>"""
    if caps_svc.delete_cap(category):
        return jsonify({'deleted': category})
    return _err('Cap not found', 404)


@app.route('/api/caps/status')
def caps_status():
    """
    GET /api/caps/status?year=2026&month=4
    Returns cap vs actual spending comparison for the month.
    """
    year, month = _today()
    year  = request.args.get('year',  default=year,  type=int)
    month = request.args.get('month', default=month, type=int)
    summary = budget.get_monthly_summary(year, month)
    status  = caps_svc.caps_status(summary['by_category'])
    return jsonify(status)


# ══════════════════════════════════════════════════════════════════════════════
# EXPORT
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/export/csv')
def export_csv():
    """
    GET /api/export/csv?year=2026&month=4&type=summary|transactions
    Downloads a CSV file.
    """
    year, month = _today()
    year    = request.args.get('year',  default=year,  type=int)
    month   = request.args.get('month', default=month, type=int)
    kind    = request.args.get('type',  default='summary')

    summary = budget.get_monthly_summary(year, month)

    if kind == 'transactions':
        csv_data  = export_svc.transactions_to_csv(summary['transactions'])
        filename  = f'spectare_transactions_{year}_{month:02d}.csv'
    else:
        csv_data  = export_svc.summary_to_csv(summary)
        filename  = f'spectare_summary_{year}_{month:02d}.csv'

    return Response(
        csv_data,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'},
    )


@app.route('/api/export/pdf')
def export_pdf():
    """
    GET /api/export/pdf?year=2026&month=4
    Returns a print-ready HTML page. User prints → Save as PDF.
    """
    year, month = _today()
    year  = request.args.get('year',  default=year,  type=int)
    month = request.args.get('month', default=month, type=int)

    summary     = budget.get_monthly_summary(year, month)
    cap_status  = caps_svc.caps_status(summary['by_category'])
    html        = export_svc.summary_to_pdf_html(summary, cap_status)

    return Response(html, mimetype='text/html')


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
