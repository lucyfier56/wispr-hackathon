"""SQLite storage. Only text and bills are stored; audio never touches disk."""
import sqlite3
from pathlib import Path
from typing import Any, Iterable, List, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE,
    phone TEXT, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS bills (
    id INTEGER PRIMARY KEY, cart_id TEXT, letter TEXT, color TEXT, label TEXT,
    method TEXT NOT NULL, customer_id INTEGER REFERENCES customers(id),
    total REAL NOT NULL, opened_at REAL, closed_at REAL NOT NULL, payment_id INTEGER
);
CREATE TABLE IF NOT EXISTS bill_lines (
    id INTEGER PRIMARY KEY, bill_id INTEGER NOT NULL REFERENCES bills(id), item_id TEXT,
    name TEXT, qty REAL, unit TEXT, unit_price REAL, line_total REAL,
    amount_based INTEGER, confirmed INTEGER, uncertain INTEGER
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY, amount_inr REAL NOT NULL, source TEXT, raw_text TEXT,
    status TEXT NOT NULL, matched_cart_id TEXT, matched_bill_id INTEGER, received_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
    bill_id INTEGER, delta_inr REAL NOT NULL, kind TEXT NOT NULL, at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS utterances (
    id INTEGER PRIMARY KEY, session_id TEXT, speaker_role TEXT, customer_key TEXT,
    text TEXT, lang TEXT, at REAL NOT NULL
);
"""

TABLES = ["ledger", "bill_lines", "bills", "payments", "utterances", "customers"]


class Database:
    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def execute(self, sql: str, params: Iterable[Any] = ()) -> int:
        cur = self.conn.execute(sql, tuple(params))
        self.conn.commit()
        return cur.lastrowid

    def query(self, sql: str, params: Iterable[Any] = ()) -> List[dict]:
        return [dict(r) for r in self.conn.execute(sql, tuple(params)).fetchall()]

    def one(self, sql: str, params: Iterable[Any] = ()) -> Optional[dict]:
        row = self.conn.execute(sql, tuple(params)).fetchone()
        return dict(row) if row else None

    def reset(self) -> None:
        for t in TABLES:
            self.conn.execute(f"DELETE FROM {t}")
        self.conn.commit()
