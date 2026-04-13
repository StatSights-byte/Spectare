# Spectāre · Personal Finance App

![Spectāre Dashboard](SpectareREADmE-1.png)

A full-stack personal finance application built with Python (Flask) and vanilla JS.

---

## Project Structure

```
spectare/
├── app.py                  ← Flask app & all API routes
├── requirements.txt        ← Python dependencies
├── data/
│   ├── transactions.json   ← Persistent transaction store
│   └── goals.json          ← Persistent goals store
├── services/
│   ├── budget.py           ← Income / expense / summary logic
│   ├── goals.py            ← Savings goal CRUD & stats
│   └── stocks.py           ← yfinance live quotes + scenario math
├── static/
│   ├── css/style.css       ← Full Spectāre stylesheet
│   └── js/main.js          ← Frontend JS (API calls, charts, UI)
└── templates/
    └── index.html          ← Jinja2 single-page template
```

---

## Setup in VS Code

### 1. Open the folder
```
File → Open Folder → select the `spectare/` directory
```

### 2. Create a virtual environment
Open the VS Code terminal (`Ctrl+`` ` ``) and run:
```bash
python -m venv .venv
```

Activate it:
- **Windows:**  `.venv\Scripts\activate`
- **macOS/Linux:** `source .venv/bin/activate`

### 3. Install dependencies
```bash
pip install -r requirements.txt
pip install python-dateutil   # needed by budget.py trend endpoint
```

### 4. Run the app
```bash
python app.py
```

Then open your browser to: **http://localhost:5000**

For mobile testing on the same Wi-Fi network, use your machine's local IP:
```
http://192.168.x.x:5000
```
(Find your IP with `ipconfig` on Windows or `ifconfig` on macOS/Linux)

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/summary?year=&month=` | Monthly income/expense/savings totals |
| GET | `/api/summary/trend?months=6` | Last N months for line chart |
| GET | `/api/transactions` | All transactions |
| POST | `/api/transactions` | Add a transaction |
| DELETE | `/api/transactions/<id>` | Delete a transaction |
| GET | `/api/goals` | All savings goals |
| POST | `/api/goals` | Add a goal |
| PATCH | `/api/goals/<id>` | Update saved amount |
| DELETE | `/api/goals/<id>` | Delete a goal |
| GET | `/api/goals/summary` | Goal counts for metric card |
| GET | `/api/stocks?tickers=AAPL,MSFT` | Live stock quotes via yfinance |
| GET | `/api/stocks/<ticker>/history?period=6mo` | Price history for chart |
| GET | `/api/projections?monthly=500&years=20` | Investment scenario analysis |

---

## Notes

- **Data persistence** is flat JSON files in `data/`. For production, swap in SQLite or PostgreSQL.
- **Stock quotes** use `yfinance` — live data, no API key required.
- **Dark mode** respects `prefers-color-scheme` and has a manual toggle button.
- **Mobile** — the app is fully responsive down to 320px wide.
