"""Cart engine: one open cart per customer, lines, focus and confirmation rules.

Pure in-memory state. Closing a cart hands it to the ledger, which stores the bill.
"""
import itertools
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .catalog import Catalog, Item
from .payments import rupees

COLORS = ["blue", "green", "orange", "purple", "teal", "pink"]
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CONFIRM_WINDOW_S = 20.0      # shopkeeper repeat-back within this window confirms lines
UNCERTAIN_BELOW = 0.7        # parser confidence under this shows the line as "?"

_line_ids = itertools.count(1)


@dataclass
class Line:
    id: str
    item_id: Optional[str]
    name: str
    qty: float
    unit: str
    unit_price: float
    line_total: float
    amount_based: bool = False
    confirmed: bool = False
    uncertain: bool = False
    review: bool = False          # shopkeeper said a different quantity
    heard_as: Optional[str] = None
    updated_at: float = 0.0
    source_utterance_id: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id, "item_id": self.item_id, "name": self.name, "qty": self.qty,
            "unit": self.unit, "unit_price": self.unit_price, "line_total": self.line_total,
            "amount_based": self.amount_based, "confirmed": self.confirmed,
            "uncertain": self.uncertain, "review": self.review, "heard_as": self.heard_as,
        }


@dataclass
class Cart:
    id: str
    letter: str
    color: str
    number: int
    customer_key: Optional[str]
    opened_at: float
    last_activity: float
    customer_name: Optional[str] = None
    lines: List[Line] = field(default_factory=list)
    state: str = "open"
    closed_at: Optional[float] = None
    method: Optional[str] = None

    @property
    def label(self) -> str:
        return self.customer_name or f"Customer {self.number}"

    @property
    def total(self) -> float:
        return round(sum(l.line_total for l in self.lines), 2)

    @property
    def has_uncertain(self) -> bool:
        return any(l.uncertain for l in self.lines)

    def find_line(self, item_id: Optional[str]) -> Optional[Line]:
        if not item_id:
            return None
        return next((l for l in self.lines if l.item_id == item_id), None)

    def find_unknown(self, heard: Optional[str]) -> Optional[Line]:
        if not heard:
            return None
        return next((l for l in self.lines if l.item_id is None and l.heard_as == heard), None)

    def last_line(self) -> Optional[Line]:
        if not self.lines:
            return None
        return max(enumerate(self.lines), key=lambda p: (p[1].updated_at, p[0]))[1]

    def to_dict(self) -> dict:
        return {
            "id": self.id, "letter": self.letter, "color": self.color, "number": self.number,
            "label": self.label, "customer_key": self.customer_key,
            "customer_name": self.customer_name, "state": self.state,
            "lines": [l.to_dict() for l in self.lines], "total": self.total,
            "total_rounded": rupees(self.total), "has_uncertain": self.has_uncertain,
            "opened_at": self.opened_at, "last_activity": self.last_activity,
            "closed_at": self.closed_at, "method": self.method,
        }


def price_line(item: Item, qty: Optional[float], amount: Optional[float]):
    """Returns (qty, line_total, amount_based) for an item."""
    if amount is not None and item.price_inr > 0:
        return round(amount / item.price_inr, 2), round(amount, 2), True
    q = 1.0 if qty is None else float(qty)
    return q, round(q * item.price_inr, 2), False


class CartEngine:
    def __init__(self, catalog: Catalog, clock=time.time):
        self.catalog = catalog
        self.clock = clock
        self.reset()

    def reset(self) -> None:
        self.carts: Dict[str, Cart] = {}
        self.focused_id: Optional[str] = None
        self._letter = 0
        self._number = 0

    # ------------------------------------------------------------------ lookup
    def open_carts(self) -> List[Cart]:
        return sorted((c for c in self.carts.values() if c.state == "open"),
                      key=lambda c: c.opened_at)

    def get(self, cart_id: str) -> Optional[Cart]:
        c = self.carts.get(cart_id)
        return c if c and c.state == "open" else None

    def cart_for_key(self, key: Optional[str]) -> Optional[Cart]:
        if not key:
            return None
        return next((c for c in self.open_carts() if c.customer_key == key), None)

    def focused(self) -> Optional[Cart]:
        c = self.get(self.focused_id) if self.focused_id else None
        if c:
            return c
        carts = self.open_carts()
        return max(carts, key=lambda x: x.last_activity) if carts else None

    def find_ref(self, ref: Optional[str]) -> Optional[Cart]:
        """Find an open cart by colour ("blue"), letter ("A") or customer name."""
        if not ref:
            return None
        r = ref.strip().lower()
        for c in self.open_carts():
            if r in (c.color, c.letter.lower()) or (c.customer_name and c.customer_name.lower() == r):
                return c
        return None

    # ------------------------------------------------------------------ changes
    def open_cart(self, customer_key: Optional[str], at: float) -> Cart:
        used = {c.color for c in self.open_carts()}
        color = next((c for c in COLORS if c not in used), COLORS[self._number % len(COLORS)])
        letter = LETTERS[self._letter % len(LETTERS)]
        self._letter += 1
        self._number += 1
        cart = Cart(id=f"cart-{self._number}-{int(at * 1000) % 100000}", letter=letter,
                    color=color, number=self._number, customer_key=customer_key,
                    opened_at=at, last_activity=at)
        self.carts[cart.id] = cart
        self.focused_id = cart.id
        return cart

    def touch(self, cart: Cart, at: float, focus: bool = True) -> None:
        cart.last_activity = at
        if focus:
            self.focused_id = cart.id

    def add_line(self, cart: Cart, item: Optional[Item], qty: Optional[float],
                 amount: Optional[float], confidence: float, at: float,
                 confirmed: bool = False, raw_name: Optional[str] = None,
                 utterance_id: Optional[int] = None) -> Line:
        if item is None:
            line = Line(id=f"l{next(_line_ids)}", item_id=None, name=raw_name or "?",
                        qty=float(qty or 1), unit="pcs", unit_price=0.0, line_total=0.0,
                        uncertain=True, heard_as=raw_name, updated_at=at,
                        source_utterance_id=utterance_id)
        else:
            q, total, amount_based = price_line(item, qty, amount)
            line = Line(id=f"l{next(_line_ids)}", item_id=item.id, name=item.name_en, qty=q,
                        unit=item.unit, unit_price=item.price_inr, line_total=total,
                        amount_based=amount_based, confirmed=confirmed,
                        uncertain=confidence < UNCERTAIN_BELOW, updated_at=at,
                        source_utterance_id=utterance_id)
        cart.lines.append(line)
        return line

    def set_line_qty(self, line: Line, qty: Optional[float], amount: Optional[float],
                     at: float) -> None:
        item = self.catalog.get(line.item_id)
        if item is None:
            if qty is not None:
                line.qty = float(qty)
        else:
            line.qty, line.line_total, line.amount_based = price_line(item, qty, amount)
        line.updated_at = at

    def remove_line(self, cart: Cart, line: Line) -> None:
        cart.lines = [l for l in cart.lines if l.id != line.id]

    def close(self, cart: Cart, method: str, at: float) -> Cart:
        cart.state = "closed"
        cart.method = method
        cart.closed_at = at
        if self.focused_id == cart.id:
            self.focused_id = None
        return cart

    @staticmethod
    def same_qty(line: Line, qty: Optional[float], amount: Optional[float]) -> bool:
        if amount is not None:
            return abs(line.line_total - amount) < 0.01
        return abs(line.qty - (1.0 if qty is None else qty)) < 0.001
