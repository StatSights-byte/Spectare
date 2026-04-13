import math
from datetime import datetime, timedelta

import yfinance as yf


# ── WATCHLIST ─────────────────────────────────────────────────────────────────

DEFAULT_TICKERS = ['AAPL', 'MSFT', 'VOO', 'QQQ']


def get_quote(ticker: str) -> dict:
    """
    Fetch a real-time quote for a single ticker via yfinance.
    Returns a dict with: ticker, name, price, change, change_pct, currency.
    """
    try:
        t    = yf.Ticker(ticker)
        info = t.info

        price      = info.get('currentPrice') or info.get('regularMarketPrice', 0)
        prev_close = info.get('previousClose') or info.get('regularMarketPreviousClose', price)
        change     = round(price - prev_close, 2)
        change_pct = round((change / prev_close * 100) if prev_close else 0, 2)

        return {
            'ticker':     ticker.upper(),
            'name':       info.get('shortName', ticker),
            'price':      round(float(price), 2),
            'change':     change,
            'change_pct': change_pct,
            'currency':   info.get('currency', 'USD'),
        }
    except Exception as e:
        return {
            'ticker':     ticker.upper(),
            'name':       ticker,
            'price':      0.0,
            'change':     0.0,
            'change_pct': 0.0,
            'currency':   'USD',
            'error':      str(e),
        }


def get_watchlist(tickers: list[str] | None = None) -> list[dict]:
    """Fetch quotes for a list of tickers (defaults to DEFAULT_TICKERS)."""
    tickers = tickers or DEFAULT_TICKERS
    return [get_quote(t) for t in tickers]


# ── HISTORICAL CHART DATA ─────────────────────────────────────────────────────

def get_price_history(ticker: str, period: str = '6mo') -> dict:
    """
    Returns closing price history for charting.
    period examples: '1mo', '3mo', '6mo', '1y', '5y'
    """
    try:
        hist = yf.Ticker(ticker).history(period=period)
        labels = [d.strftime('%b %d') for d in hist.index]
        prices = [round(float(p), 2) for p in hist['Close']]
        return {'ticker': ticker, 'labels': labels, 'prices': prices}
    except Exception as e:
        return {'ticker': ticker, 'labels': [], 'prices': [], 'error': str(e)}


# ── INVESTMENT SCENARIO ANALYSIS ──────────────────────────────────────────────

def future_value(monthly: float, annual_rate: float, years: int) -> float:
    """
    Standard future value of a series of monthly contributions.
    FV = PMT * [(1 + r)^n - 1] / r   where r = monthly rate, n = months
    """
    r = annual_rate / 12
    n = years * 12
    if r == 0:
        return round(monthly * n, 2)
    fv = monthly * ((math.pow(1 + r, n) - 1) / r)
    return round(fv, 2)


def scenario_analysis(monthly: float, years: int) -> dict:
    """
    Returns projected values for three return rate scenarios.
    Conservative: 4%   Moderate: 7%   Aggressive: 10%
    Also returns year-by-year data points for chart rendering.
    """
    scenarios = {
        'conservative': {'rate': 0.04, 'label': 'Conservative (4%)'},
        'moderate':     {'rate': 0.07, 'label': 'Moderate (7%)'},
        'aggressive':   {'rate': 0.10, 'label': 'Aggressive (10%)'},
    }

    result = {
        'monthly': monthly,
        'years':   years,
        'totals':  {},
        'chart':   {'labels': [], 'datasets': {}},
    }

    labels = ['Now'] + [f'Yr {i}' for i in range(1, years + 1)]
    result['chart']['labels'] = labels

    for key, cfg in scenarios.items():
        total = future_value(monthly, cfg['rate'], years)
        result['totals'][key] = {
            'value': total,
            'label': cfg['label'],
            'rate':  cfg['rate'],
        }
        # Year-by-year data for the projection chart
        series = [0] + [
            int(future_value(monthly, cfg['rate'], yr))
            for yr in range(1, years + 1)
        ]
        result['chart']['datasets'][key] = series

    return result
