"""
database.py — SQLite backend for Spectāre.

Single source of truth for the DB connection and schema.
All other services import get_conn() from here.

Tables:
  transactions  — income and expense records
  goals         — savings goals
  caps          — per-category monthly spending limits

Migration:
  On first run, if the old JSON files exist their data is imported
  automatically so nothing is lost.
"""

import json
import os
import sqlite3
from pathlib import Path

# ── PATH SETUP ────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).parent.parent
DB_PATH  = BASE_DIR / 'data' / 'spectare.db'

# Legacy JSON paths (used only for one-time migration)
_JSON = {
    'transactions': BASE_DIR / 'data' / 'transactions.json',
    'goals':        BASE_DIR / 'data' / 'goals.json',
    'caps':         BASE_DIR / 'data' / 'caps.json',
}


# ── CONNECTION ────────────────────────────────────────────────────────────────

def get_conn() -> sqlite3.Connection:
    """
    Return a SQLite connection with row_factory set so rows behave like dicts.
    Creates the database file and tables on first call.
    """
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')   # better concurrency
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


# ── SCHEMA ────────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    amount      REAL    NOT NULL CHECK(amount > 0),
    type        TEXT    NOT NULL CHECK(type IN ('income','expense')),
    category    TEXT    NOT NULL DEFAULT 'Other',
    date        TEXT    NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_tx_date ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_tx_type ON transactions(type);

CREATE TABLE IF NOT EXISTS goals (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    target      REAL    NOT NULL CHECK(target > 0),
    saved       REAL    NOT NULL DEFAULT 0 CHECK(saved >= 0),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS caps (
    category    TEXT    PRIMARY KEY,
    amount      REAL    NOT NULL CHECK(amount >= 0),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""


def init_db() -> None:
    """Create tables and run JSON migration if needed. Called once at app startup."""
    with get_conn() as conn:
        conn.executescript(SCHEMA)

    _migrate_json()


# ── JSON → SQLITE MIGRATION ───────────────────────────────────────────────────

def _migrate_json() -> None:
    """
    One-time import of legacy JSON data into SQLite.
    Skips gracefully if JSON files don't exist or data is already imported.
    """
    with get_conn() as conn:

        # ── transactions ──
        tx_file = _JSON['transactions']
        if tx_file.exists():
            existing = conn.execute('SELECT COUNT(*) FROM transactions').fetchone()[0]
            if existing == 0:
                try:
                    txns = json.loads(tx_file.read_text())
                    conn.executemany(
                        'INSERT OR IGNORE INTO transactions (id, name, amount, type, category, date) '
                        'VALUES (:id, :name, :amount, :type, :category, :date)',
                        txns,
                    )
                    print(f'[db] Migrated {len(txns)} transactions from JSON.')
                except Exception as e:
                    print(f'[db] Transaction migration skipped: {e}')

        # ── goals ──
        goals_file = _JSON['goals']
        if goals_file.exists():
            existing = conn.execute('SELECT COUNT(*) FROM goals').fetchone()[0]
            if existing == 0:
                try:
                    goals = json.loads(goals_file.read_text())
                    conn.executemany(
                        'INSERT OR IGNORE INTO goals (id, name, target, saved) '
                        'VALUES (:id, :name, :target, :saved)',
                        goals,
                    )
                    print(f'[db] Migrated {len(goals)} goals from JSON.')
                except Exception as e:
                    print(f'[db] Goals migration skipped: {e}')

        # ── caps ──
        caps_file = _JSON['caps']
        if caps_file.exists():
            existing = conn.execute('SELECT COUNT(*) FROM caps').fetchone()[0]
            if existing == 0:
                try:
                    caps = json.loads(caps_file.read_text())
                    conn.executemany(
                        'INSERT OR IGNORE INTO caps (category, amount) VALUES (?, ?)',
                        caps.items(),
                    )
                    print(f'[db] Migrated {len(caps)} caps from JSON.')
                except Exception as e:
                    print(f'[db] Caps migration skipped: {e}')
