"""Bills, customers, credit (khata) balances, payments log and daily totals."""
import time
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from rapidfuzz import fuzz, process

from .db import Database

IST = timezone(timedelta(hours=5, minutes=30))


def day_bounds(ts: Optional[float] = None) -> Tuple[float, float]:
    d = datetime.fromtimestamp(ts if ts is not None else time.time(), IST).date()
    start = datetime(d.year, d.month, d.day, tzinfo=IST).timestamp()
    return start, start + 86400


def name_key(name: str) -> str:
    return " ".join(name.lower().split())


class Ledger:
    def __init__(self, db: Database):
        self.db = db

    # ------------------------------------------------------------------ customers
    def get_or_create_customer(self, name: str, at: float) -> dict:
        key = name_key(name)
        row = self.db.one("SELECT * FROM customers WHERE name_key = ?", (key,))
        if row:
            return row
        match = self.find_customer(name, cutoff=90)
        if match:
            return match
        cid = self.db.execute(
            "INSERT INTO customers (name, name_key, created_at) VALUES (?, ?, ?)",
            (name.strip().title(), key, at))
        return self.db.one("SELECT * FROM customers WHERE id = ?", (cid,))

    def find_customer(self, name: str, cutoff: int = 80) -> Optional[dict]:
        rows = self.db.query("SELECT * FROM customers")
        if not rows:
            return None
        hit = process.extractOne(name_key(name), [r["name_key"] for r in rows],
                                 scorer=fuzz.ratio, score_cutoff=cutoff)
        return rows[hit[2]] if hit else None

    def balance(self, customer_id: int) -> float:
        row = self.db.one("SELECT COALESCE(SUM(delta_inr), 0) AS bal FROM ledger "
                          "WHERE customer_id = ?", (customer_id,))
        return round(row["bal"], 2)

    def customers(self) -> List[dict]:
        rows = self.db.query(
            "SELECT c.id, c.name, c.created_at, COALESCE(SUM(l.delta_inr), 0) AS balance, "
            "MAX(l.at) AS last_entry_at, COUNT(l.id) AS entries "
            "FROM customers c LEFT JOIN ledger l ON l.customer_id = c.id "
            "GROUP BY c.id ORDER BY balance DESC, c.name")
        for r in rows:
            r["balance"] = round(r["balance"], 2)
        return rows

    def recent_names(self, limit: int = 12) -> List[str]:
        """Khata customers, most recently active first (spelling hints for speech-to-text)."""
        rows = self.db.query(
            "SELECT c.name FROM customers c LEFT JOIN ledger l ON l.customer_id = c.id "
            "GROUP BY c.id ORDER BY MAX(COALESCE(l.at, c.created_at)) DESC LIMIT ?", (limit,))
        return [r["name"] for r in rows]

    def customer_entries(self, customer_id: int) -> List[dict]:
        return self.db.query(
            "SELECT l.id, l.delta_inr, l.kind, l.at, l.bill_id, b.letter, b.total "
            "FROM ledger l LEFT JOIN bills b ON b.id = l.bill_id "
            "WHERE l.customer_id = ? ORDER BY l.at DESC", (customer_id,))

    def add_entry(self, customer_id: int, bill_id: Optional[int], delta: float, kind: str,
                  at: float) -> None:
        self.db.execute("INSERT INTO ledger (customer_id, bill_id, delta_inr, kind, at) "
                        "VALUES (?, ?, ?, ?, ?)", (customer_id, bill_id, delta, kind, at))

    # ------------------------------------------------------------------ bills
    def save_bill(self, cart, method: str, customer_id: Optional[int], at: float,
                  payment_id: Optional[int] = None) -> int:
        bill_id = self.db.execute(
            "INSERT INTO bills (cart_id, letter, color, label, method, customer_id, total, "
            "opened_at, closed_at, payment_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (cart.id, cart.letter, cart.color, cart.label, method, customer_id, cart.total,
             cart.opened_at, at, payment_id))
        for l in cart.lines:
            self.db.execute(
                "INSERT INTO bill_lines (bill_id, item_id, name, qty, unit, unit_price, "
                "line_total, amount_based, confirmed, uncertain) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (bill_id, l.item_id, l.name, l.qty, l.unit, l.unit_price, l.line_total,
                 int(l.amount_based), int(l.confirmed), int(l.uncertain)))
        return bill_id

    def bills(self, limit: int = 100) -> List[dict]:
        bills = self.db.query(
            "SELECT b.*, c.name AS customer_name FROM bills b "
            "LEFT JOIN customers c ON c.id = b.customer_id ORDER BY b.closed_at DESC LIMIT ?",
            (limit,))
        for b in bills:
            b["lines"] = self.db.query("SELECT * FROM bill_lines WHERE bill_id = ? ORDER BY id",
                                       (b["id"],))
        return bills

    # ------------------------------------------------------------------ payments
    def add_payment(self, amount: float, source: str, raw_text: str, at: float) -> int:
        return self.db.execute(
            "INSERT INTO payments (amount_inr, source, raw_text, status, received_at) "
            "VALUES (?, ?, ?, 'pending', ?)", (amount, source, raw_text, at))

    def set_payment(self, payment_id: int, status: str, cart_id: Optional[str] = None,
                    bill_id: Optional[int] = None) -> None:
        self.db.execute("UPDATE payments SET status = ?, matched_cart_id = ?, "
                        "matched_bill_id = ? WHERE id = ?", (status, cart_id, bill_id, payment_id))

    def get_payment(self, payment_id: int) -> Optional[dict]:
        return self.db.one("SELECT * FROM payments WHERE id = ?", (payment_id,))

    def payments_today(self, now: Optional[float] = None) -> List[dict]:
        start, end = day_bounds(now)
        return self.db.query("SELECT p.*, b.letter FROM payments p LEFT JOIN bills b "
                             "ON b.id = p.matched_bill_id WHERE p.received_at >= ? "
                             "AND p.received_at < ? ORDER BY p.received_at DESC", (start, end))

    # ------------------------------------------------------------------ summaries
    def today_summary(self, now: Optional[float] = None) -> dict:
        start, end = day_bounds(now)
        rows = self.db.query("SELECT method, COUNT(*) AS n, COALESCE(SUM(total), 0) AS amt "
                             "FROM bills WHERE closed_at >= ? AND closed_at < ? GROUP BY method",
                             (start, end))
        by = {r["method"]: r for r in rows}
        out = {m: round(by.get(m, {}).get("amt", 0.0), 2) for m in ("upi", "cash", "credit")}
        out["total"] = round(sum(out.values()), 2)
        out["bills"] = sum(r["n"] for r in rows)
        unmatched = self.db.one(
            "SELECT COUNT(*) AS n, COALESCE(SUM(amount_inr), 0) AS amt FROM payments "
            "WHERE status IN ('unmatched', 'ambiguous') AND received_at >= ? AND received_at < ?",
            (start, end))
        out["unmatched_count"] = unmatched["n"]
        out["unmatched_amount"] = round(unmatched["amt"], 2)
        out["credit_outstanding"] = round(self.db.one(
            "SELECT COALESCE(SUM(delta_inr), 0) AS s FROM ledger")["s"], 2)
        return out
