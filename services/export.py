"""
Export service — generates CSV and PDF monthly reports.
PDF uses only the Python standard library + a lightweight HTML→PDF approach
via weasyprint (optional). Falls back to a plain-text PDF if not installed.
"""

import csv
import io
import json
from datetime import datetime


# ── CSV ───────────────────────────────────────────────────────────────────────

def transactions_to_csv(transactions: list[dict]) -> str:
    """Return a CSV string for a list of transaction dicts."""
    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=['id', 'date', 'name', 'category', 'type', 'amount'],
        extrasaction='ignore',
    )
    writer.writeheader()
    for tx in sorted(transactions, key=lambda t: t.get('date', '')):
        writer.writerow(tx)
    return output.getvalue()


def summary_to_csv(summary: dict) -> str:
    """Return a CSV summary report for a month."""
    output = io.StringIO()
    writer = csv.writer(output)

    month_name = datetime(summary['year'], summary['month'], 1).strftime('%B %Y')

    writer.writerow(['Spectāre — Monthly Summary Report'])
    writer.writerow([month_name])
    writer.writerow([])
    writer.writerow(['Metric', 'Amount'])
    writer.writerow(['Total Income',   f"${summary['total_income']:,.2f}"])
    writer.writerow(['Total Expenses', f"${summary['total_expenses']:,.2f}"])
    writer.writerow(['Net Savings',    f"${summary['net_savings']:,.2f}"])
    writer.writerow(['Savings Rate',   f"{summary['savings_rate']}%"])
    writer.writerow([])
    writer.writerow(['Category Breakdown'])
    writer.writerow(['Category', 'Amount'])
    for cat, amt in sorted(summary['by_category'].items(), key=lambda x: -x[1]):
        writer.writerow([cat, f"${amt:,.2f}"])
    writer.writerow([])
    writer.writerow(['Transactions'])
    writer.writerow(['Date', 'Description', 'Category', 'Type', 'Amount'])
    for tx in sorted(summary['transactions'], key=lambda t: t.get('date', '')):
        sign = '+' if tx['type'] == 'income' else '-'
        writer.writerow([
            tx.get('date', ''),
            tx.get('name', ''),
            tx.get('category', ''),
            tx.get('type', '').capitalize(),
            f"{sign}${tx['amount']:,.2f}",
        ])

    return output.getvalue()


# ── PDF ───────────────────────────────────────────────────────────────────────

def summary_to_pdf_html(summary: dict, caps_status: list[dict] | None = None) -> str:
    """
    Build a self-contained HTML string styled to match Spectāre.
    The browser's Print → Save as PDF produces a clean result,
    or weasyprint can render it server-side if installed.
    """
    month_name = datetime(summary['year'], summary['month'], 1).strftime('%B %Y')
    generated  = datetime.now().strftime('%B %d, %Y at %I:%M %p')

    # ── category rows ──
    cat_rows = ''
    for cat, amt in sorted(summary['by_category'].items(), key=lambda x: -x[1]):
        cat_rows += f'<tr><td>{cat}</td><td class="num">${amt:,.2f}</td></tr>\n'

    # ── transaction rows ──
    tx_rows = ''
    for tx in sorted(summary['transactions'], key=lambda t: t.get('date', '')):
        sign  = '+'  if tx['type'] == 'income'  else '-'
        color = '#2D5A3D' if tx['type'] == 'income' else '#8B3A2A'
        tx_rows += (
            f'<tr>'
            f'<td>{tx.get("date","")}</td>'
            f'<td>{tx.get("name","")}</td>'
            f'<td>{tx.get("category","")}</td>'
            f'<td style="color:{color};font-weight:600">'
            f'{sign}${tx["amount"]:,.2f}</td>'
            f'</tr>\n'
        )

    # ── spending caps section ──
    caps_html = ''
    if caps_status:
        cap_rows = ''
        for c in caps_status:
            if c['cap'] is None:
                continue
            bar_color = '#8B3A2A' if c['over'] else ('#B8860B' if c['percent'] >= 80 else '#2D5A3D')
            cap_rows += f'''
            <tr>
              <td>{c["category"]}</td>
              <td class="num">${c["spent"]:,.2f}</td>
              <td class="num">${c["cap"]:,.2f}</td>
              <td>
                <div style="background:#E8DDD0;border-radius:2px;height:8px;width:120px">
                  <div style="background:{bar_color};width:{min(c["percent"],100):.0f}%;height:100%;border-radius:2px"></div>
                </div>
              </td>
              <td style="color:{bar_color};font-weight:600">{c["percent"]:.0f}%</td>
            </tr>'''

        if cap_rows:
            caps_html = f'''
            <div class="section">
              <h2>Spending Caps</h2>
              <table>
                <thead><tr><th>Category</th><th>Spent</th><th>Cap</th><th>Progress</th><th>%</th></tr></thead>
                <tbody>{cap_rows}</tbody>
              </table>
            </div>'''

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<title>Spectāre — {month_name}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600&family=DM+Sans:wght@400;600&family=DM+Mono:wght@400;500&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: "DM Sans", sans-serif; background: #F7F0E6; color: #2C1A0E; padding: 40px; font-size: 13px; }}
  .header {{ text-align: center; margin-bottom: 32px; padding-bottom: 20px; border-bottom: 1px solid #C9BAA8; }}
  .logo {{ font-family: "Cinzel", serif; font-size: 36px; font-weight: 600;
           background: linear-gradient(160deg,#5C2A0A,#C07C3A,#D4A843,#8B3A2A);
           -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }}
  .subtitle {{ font-size: 11px; color: #8B6B52; letter-spacing: 2px; margin-top: 4px; font-style: italic; }}
  .period {{ font-size: 18px; font-weight: 600; margin-top: 8px; color: #3B1F0E; }}
  .generated {{ font-size: 10px; color: #8B6B52; margin-top: 4px; }}
  .metrics {{ display: grid; grid-template-columns: repeat(4,1fr); gap: 12px; margin-bottom: 28px; }}
  .metric {{ background: #EDE0CC; border: 1px solid #C9BAA8; border-radius: 2px; padding: 12px; text-align: center; position: relative; overflow: hidden; }}
  .metric::before {{ content: ""; display: block; height: 2px; background: linear-gradient(90deg,#C8920A,#8B3A2A); position: absolute; top: 0; left: 0; right: 0; }}
  .metric-label {{ font-size: 8px; font-weight: 700; letter-spacing: 1.5px; color: #3B1F0E; text-transform: uppercase; margin-bottom: 6px; }}
  .metric-value {{ font-family: "DM Mono", monospace; font-size: 18px; font-weight: 500; }}
  .positive {{ color: #2D5A3D; }} .negative {{ color: #8B3A2A; }}
  .section {{ margin-bottom: 28px; }}
  h2 {{ font-family: "DM Sans", sans-serif; font-size: 9px; font-weight: 700; letter-spacing: 1.5px;
        text-transform: uppercase; color: #3B1F0E; padding-bottom: 6px;
        border-bottom: 1px solid #E8DDD0; margin-bottom: 12px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th {{ font-size: 9px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase;
        color: #8B6B52; padding: 6px 8px; text-align: left; border-bottom: 1px solid #C9BAA8; }}
  td {{ padding: 7px 8px; border-bottom: 1px solid #E8DDD0; font-size: 12px; }}
  tr:last-child td {{ border-bottom: none; }}
  .num {{ font-family: "DM Mono", monospace; text-align: right; }}
  .footer {{ text-align: center; font-size: 10px; color: #8B6B52; margin-top: 32px;
             padding-top: 16px; border-top: 1px solid #C9BAA8; font-style: italic; }}
  @media print {{ body {{ background: white; padding: 20px; }} }}
</style>
</head>
<body>

<div class="header">
  <div class="logo">Spect&#257;re</div>
  <div class="subtitle">Personal Finance</div>
  <div class="period">{month_name} — Monthly Report</div>
  <div class="generated">Generated {generated}</div>
</div>

<div class="metrics">
  <div class="metric">
    <div class="metric-label">Total Income</div>
    <div class="metric-value positive">${summary['total_income']:,.2f}</div>
  </div>
  <div class="metric">
    <div class="metric-label">Total Expenses</div>
    <div class="metric-value negative">${summary['total_expenses']:,.2f}</div>
  </div>
  <div class="metric">
    <div class="metric-label">Net Savings</div>
    <div class="metric-value {'positive' if summary['net_savings'] >= 0 else 'negative'}">${summary['net_savings']:,.2f}</div>
  </div>
  <div class="metric">
    <div class="metric-label">Savings Rate</div>
    <div class="metric-value positive">{summary['savings_rate']}%</div>
  </div>
</div>

<div class="section">
  <h2>Spending by Category</h2>
  <table>
    <thead><tr><th>Category</th><th style="text-align:right">Amount</th></tr></thead>
    <tbody>{cat_rows}</tbody>
  </table>
</div>

{caps_html}

<div class="section">
  <h2>All Transactions</h2>
  <table>
    <thead><tr><th>Date</th><th>Description</th><th>Category</th><th style="text-align:right">Amount</th></tr></thead>
    <tbody>{tx_rows}</tbody>
  </table>
</div>

<div class="footer">Spectāre · Personal Finance · {month_name}</div>

</body>
</html>'''

    return html
