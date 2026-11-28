"""Payment matching: a "₹X received" closes the one open cart whose total is X.

Ambiguous or unmatched payments are flagged, never guessed.
"""
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import List

ROUNDING_TOLERANCE = 1.0   # a customer may pay up to ₹1 less to round off


def rupees(amount: float) -> int:
    """Round to the nearest rupee, halves up (42.50 -> 43)."""
    return int(Decimal(str(amount)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


@dataclass
class MatchResult:
    kind: str                       # unique | ambiguous | none
    carts: List = field(default_factory=list)
    rounded: bool = False           # matched only after allowing for round-off


def match_payment(amount: float, carts: List) -> MatchResult:
    """`carts` are open Cart objects. Carts with uncertain lines never match."""
    ready = [c for c in carts if c.lines and not c.has_uncertain]
    paid = rupees(amount)
    exact = [c for c in ready if rupees(c.total) == paid]
    if len(exact) == 1:
        return MatchResult("unique", exact)
    if len(exact) > 1:
        return MatchResult("ambiguous", exact)
    near = [c for c in ready if 0 < c.total - amount <= ROUNDING_TOLERANCE]
    if len(near) == 1:
        return MatchResult("unique", near, rounded=True)
    if len(near) > 1:
        return MatchResult("ambiguous", near, rounded=True)
    return MatchResult("none")
