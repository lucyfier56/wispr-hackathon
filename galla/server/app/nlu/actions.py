"""The action schema. Both parsers (rules now, LLM later) must return only these."""
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

ActionType = Literal[
    "add_item", "set_quantity", "remove_item", "confirm_items",
    "assign_cart", "close_cart", "query", "ignore",
]
ITEM_ACTIONS = {"add_item", "set_quantity", "remove_item", "confirm_items"}


class Action(BaseModel):
    type: ActionType
    # items
    item_id: Optional[str] = None
    item_ids: List[str] = Field(default_factory=list)
    raw_name: Optional[str] = None        # what was heard when the item is not in the catalog
    qty: Optional[float] = None           # in the item's own unit (kg, l, pack, pcs, bunch)
    amount_inr: Optional[float] = None    # money-based orders: "bees rupaye ka dhaniya"
    increment: bool = False               # "aur ek", "innoru": add to an existing line
    explicit_qty: bool = False            # the speaker actually said a quantity
    confidence: float = 0.95
    # cart targeting
    cart_hint: Literal["speaker", "focused"] = "speaker"
    cart_ref: Optional[str] = None        # "blue", "green", "A", "new", or a customer name
    # closing
    method: Optional[Literal["credit", "cash", "upi"]] = None
    customer_name: Optional[str] = None
    # queries
    kind: Optional[Literal["today_total", "customer_balance", "cart_total", "item_price"]] = None
    reason: Optional[str] = None


class ParseResult(BaseModel):
    actions: List[Action]
    parser: str = "rules"
