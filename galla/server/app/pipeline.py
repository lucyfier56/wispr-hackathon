"""The counter pipeline: utterance -> parser -> cart engine -> payments / ledger -> replies.

Demo mode and live mode share everything here. Demo mode only replaces the
microphone and speech-to-text with scripted utterances.

All methods are synchronous and return a list of events `(type, data)`; the
web layer broadcasts them to the browser.
"""
import logging
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Tuple

from .carts import CONFIRM_WINDOW_S, Cart, CartEngine
from .catalog import Catalog
from .db import Database
from .ledger import Ledger
from .nlu.actions import ITEM_ACTIONS, Action
from .nlu.rules_parser import RulesParser
from .payments import match_payment
from .replies import render

log = logging.getLogger("galla.pipeline")

Event = Tuple[str, Dict[str, Any]]

CLOSE_FOCUS_WINDOW_S = 20.0   # "cash mila" goes to the cart touched within this window
ADOPT_WINDOW_S = 30.0         # a new customer voice may take over a cart the shopkeeper just started


@dataclass
class Clarification:
    id: int
    kind: str                      # payment | utterance | close
    question: str
    option_cart_ids: List[str]
    allow_new: bool
    created_at: float
    payload: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self, engine: CartEngine) -> dict:
        options = []
        for cid in self.option_cart_ids:
            c = engine.get(cid)
            if c:
                options.append({"cart_id": c.id, "letter": c.letter, "color": c.color,
                                "label": c.label, "total": c.total})
        return {"id": self.id, "kind": self.kind, "question": self.question,
                "options": options, "allow_new": self.allow_new,
                "text": self.payload.get("text"), "amount": self.payload.get("amount"),
                "created_at": self.created_at}


class _Fx:
    """Collects what one input changed, so each cart is sent once."""

    def __init__(self) -> None:
        self.opened: List[str] = []
        self.updated: List[str] = []
        self.events: List[Event] = []
        self.say: List[dict] = []

    def touch(self, cart: Cart, opened: bool = False) -> None:
        if opened and cart.id not in self.opened:
            self.opened.append(cart.id)
        elif cart.id not in self.opened and cart.id not in self.updated:
            self.updated.append(cart.id)


class Galla:
    def __init__(self, db_path: str, reply_lang: str = "hi-IN",
                 catalog_path: Optional[Path] = None, clock=time.time):
        self.clock = clock
        self.catalog = Catalog.load(catalog_path)
        self.db = Database(db_path)
        self.ledger = Ledger(self.db)
        self.engine = CartEngine(self.catalog, clock)
        self.parser = RulesParser(self.catalog)
        self.llm = None          # an LLMParser (nlu/llm_parser.py) when a key is set
        self.reply_lang = reply_lang
        self.transcript: Deque[dict] = deque(maxlen=80)
        self.clarifications: List[Clarification] = []
        self._clar_seq = 0

    # ================================================================== inputs
    async def process_utterance_async(self, speaker_role: str, text: str,
                                      customer_key: Optional[str] = None,
                                      lang: Optional[str] = None,
                                      at: Optional[float] = None) -> List[Event]:
        """Like process_utterance, but the LLM reads the line (with its context) when one is
        set up; the rules parser takes over if it fails or is slow."""
        at = self.clock() if at is None else at
        actions, parser, info = None, "rules", None
        if self.llm is not None and text.strip():
            context = self.llm_context(speaker_role, customer_key, at)
            try:
                actions = await self.llm.parse(text, speaker_role, context)
            except Exception:
                log.exception("LLM parser failed; using the rules")
                actions = None
            info = dict(self.llm.last)
            if actions is not None:
                parser = "llm"
        return self.process_utterance(speaker_role, text, customer_key, lang, at,
                                      actions=actions, parser=parser, llm_info=info)

    def llm_context(self, role: str, key: Optional[str], at: float) -> str:
        """What the LLM needs besides the line: the last minute and a half of conversation,
        the speaker's cart (or the open carts, for the shopkeeper) and the khata names."""
        out = []
        recent = [e for e in self.transcript if at - e["at"] <= 90][-4:]
        if recent:
            out.append("Earlier lines, already handled (oldest first):")
            for e in recent:
                if e["speaker_role"] == "shop":
                    who = "shopkeeper"
                elif key and e.get("customer_key") == key:
                    who = "this customer"
                elif e.get("cart_letter"):
                    who = f"customer {e['cart_letter']}"
                else:
                    who = "a customer"
                out.append(f"- {who}: {e['text']}")
        def lines(c) -> str:
            return ", ".join(f"{l.item_id or l.name} x{l.qty:g}" if l.qty else
                             f"{l.item_id or l.name} ₹{l.line_total:g}" for l in c.lines) or "empty"
        if role == "customer":
            cart = self.engine.cart_for_key(key)
            out.append(f"This customer's cart: {lines(cart) if cart else 'none yet'}")
        else:
            carts = self.engine.open_carts()
            if carts:
                out.append("Open carts: " + "; ".join(
                    f"{c.letter} ({c.color}{', ' + c.customer_name if c.customer_name else ''}): "
                    f"{lines(c)}" for c in carts))
        names = self.ledger.recent_names(8)
        if names:
            out.append("Khata customers: " + ", ".join(names))
        return "\n".join(out)

    def process_utterance(self, speaker_role: str, text: str, customer_key: Optional[str] = None,
                          lang: Optional[str] = None, at: Optional[float] = None,
                          actions: Optional[List[Action]] = None, parser: str = "rules",
                          llm_info: Optional[dict] = None) -> List[Event]:
        at = self.clock() if at is None else at
        role = speaker_role if speaker_role in ("shop", "customer", "unknown") else "unknown"
        if role == "customer" and not customer_key:
            role = "unknown"
        uid = self.db.execute(
            "INSERT INTO utterances (session_id, speaker_role, customer_key, text, lang, at) "
            "VALUES (?, ?, ?, ?, ?, ?)", ("counter", role, customer_key, text, lang, at))
        if actions is None:
            actions, parser = self.parser.parse(text, role), "rules"
        fx = _Fx()

        item_actions = [a for a in actions if a.type in ITEM_ACTIONS]
        if role == "unknown" and item_actions:
            self._ask_which_customer(item_actions, text, uid, at, fx)
        else:
            self._apply(actions, role if role != "unknown" else "shop", customer_key, at, uid, fx)

        cart = self.engine.cart_for_key(customer_key) if role == "customer" else None
        entry = {"id": uid, "speaker_role": role, "customer_key": customer_key,
                 "color": cart.color if cart else None, "cart_letter": cart.letter if cart else None,
                 "text": text, "lang": lang, "at": at,
                 "parsed": [a.model_dump(exclude_defaults=True) for a in actions],
                 "parser": parser}
        if llm_info:
            entry["llm"] = llm_info
        self.transcript.append(entry)
        return [("transcript.final", entry)] + self._flush(fx)

    def process_payment(self, amount: float, source: str = "simulator", raw_text: str = "",
                        at: Optional[float] = None) -> List[Event]:
        at = self.clock() if at is None else at
        amount = round(float(amount), 2)
        pid = self.ledger.add_payment(amount, source, raw_text, at)
        fx = _Fx()
        result = match_payment(amount, self.engine.open_carts())
        if result.kind == "unique":
            cart = result.carts[0]
            bill_id = self._close(cart, "upi", cart.customer_name, at, fx, payment_id=pid)
            self.ledger.set_payment(pid, "matched", cart.id, bill_id)
            status, matched, letter = "matched", cart.id, cart.letter
        elif result.kind == "ambiguous":
            colors = [c.color for c in result.carts]
            say = render("payment_ambiguous", self.reply_lang, amt=amount, options=colors)
            self._new_clarification("payment", say["text"], [c.id for c in result.carts],
                                    False, at, {"payment_id": pid, "amount": amount}, fx)
            fx.say.append(say)
            self.ledger.set_payment(pid, "ambiguous")
            status, matched, letter = "ambiguous", None, None
        else:
            fx.say.append(render("payment_unmatched", self.reply_lang, amt=amount))
            self.ledger.set_payment(pid, "unmatched")
            status, matched, letter = "unmatched", None, None
        fx.events.insert(0, ("payment.received", {
            "payment_id": pid, "amount": amount, "status": status, "matched_cart_id": matched,
            "letter": letter, "source": source, "at": at}))
        fx.events.append(("summary.updated", self.ledger.today_summary(at)))
        return self._flush(fx)

    def resolve_clarification(self, clar_id: int, target: str,
                              at: Optional[float] = None) -> List[Event]:
        """`target` is a cart id or "new"."""
        at = self.clock() if at is None else at
        clar = next((c for c in self.clarifications if c.id == clar_id), None)
        if not clar:
            return []
        fx = _Fx()
        self._resolve(clar, target, at, fx)
        return self._flush(fx)

    def assign_payment(self, payment_id: int, cart_id: str,
                       at: Optional[float] = None) -> List[Event]:
        """Tap fallback: attach an unmatched payment to a cart and close it as UPI."""
        at = self.clock() if at is None else at
        pay = self.ledger.get_payment(payment_id)
        cart = self.engine.get(cart_id)
        if not pay or not cart or pay["status"] == "matched":
            return []
        fx = _Fx()
        bill_id = self._close(cart, "upi", cart.customer_name, at, fx, payment_id=payment_id)
        self.ledger.set_payment(payment_id, "matched", cart.id, bill_id)
        for c in [c for c in self.clarifications if c.payload.get("payment_id") == payment_id]:
            self.clarifications.remove(c)
            fx.events.append(("clarify.resolved", {"id": c.id}))
        fx.events.append(("payment.updated", {"payment_id": payment_id, "status": "matched",
                                              "matched_cart_id": cart.id, "letter": cart.letter}))
        return self._flush(fx)

    def close_cart_manual(self, cart_id: str, method: str, customer_name: Optional[str] = None,
                          at: Optional[float] = None) -> List[Event]:
        at = self.clock() if at is None else at
        cart = self.engine.get(cart_id)
        if not cart or not cart.lines:
            return []
        name = customer_name or cart.customer_name
        fx = _Fx()
        if method == "credit" and not name:
            fx.say.append(render("credit_need_name", self.reply_lang))
            return self._flush(fx)
        self._close(cart, method, name, at, fx)
        return self._flush(fx)

    def edit_line(self, cart_id: str, line_id: str, qty: Optional[float] = None,
                  confirm: bool = False, remove: bool = False,
                  at: Optional[float] = None) -> List[Event]:
        at = self.clock() if at is None else at
        cart = self.engine.get(cart_id)
        line = next((l for l in cart.lines if l.id == line_id), None) if cart else None
        if not line:
            return []
        fx = _Fx()
        if remove:
            self.engine.remove_line(cart, line)
        else:
            if qty is not None:
                self.engine.set_line_qty(line, qty, None, at)
            if confirm or qty is not None:
                line.confirmed, line.review = True, False
                if line.item_id:
                    line.uncertain = False
        fx.touch(cart)
        return self._flush(fx)

    def set_reply_lang(self, lang: str) -> None:
        self.reply_lang = lang

    def reset(self) -> List[Event]:
        self.db.reset()
        self.engine.reset()
        self.transcript.clear()
        self.clarifications.clear()
        return [("reset", {})]

    def snapshot(self) -> dict:
        return {
            "carts": [c.to_dict() for c in self.engine.open_carts()],
            "focused_cart_id": (self.engine.focused().id if self.engine.focused() else None),
            "transcript": list(self.transcript),
            "clarifications": [c.to_dict(self.engine) for c in self.clarifications],
            "payments": self.ledger.payments_today(self.clock()),
            "summary": self.ledger.today_summary(self.clock()),
            "reply_lang": self.reply_lang,
        }

    # ================================================================== actions
    def _apply(self, actions: List[Action], role: str, key: Optional[str], at: float,
               uid: int, fx: _Fx) -> None:
        shop_items: List[Action] = []
        for a in actions:
            if a.type in ITEM_ACTIONS:
                if role == "customer":
                    cart = self.engine.cart_for_key(key) or self._adopt_unowned(key, at)
                    self._customer_item(cart, key, a, at, uid, fx)
                elif a.type == "add_item":
                    shop_items.append(a)
                else:
                    cart = self.engine.find_ref(a.cart_ref) or self.engine.focused()
                    if cart:
                        self._customer_item(cart, cart.customer_key, a, at, uid, fx)
            elif a.type == "close_cart":
                self._close_by_voice(a, role, key, at, fx)
            elif a.type == "assign_cart":
                self._assign(a, at, fx)
            elif a.type == "query":
                self._query(a, at, fx)
        if shop_items:
            self._shop_items(shop_items, at, uid, fx)
        only = {a.item_id for a in actions if a.type == "add_item" and a.only and a.item_id}
        if only:   # "sirf bread rakho": everything else in that cart goes
            cart = self.engine.cart_for_key(key) if role == "customer" else self.engine.focused()
            if cart:
                for line in [l for l in cart.lines if l.item_id not in only]:
                    self.engine.remove_line(cart, line)
                self.engine.touch(cart, at)
                fx.touch(cart)

    def _adopt_unowned(self, key: Optional[str], at: float) -> Optional[Cart]:
        """The shopkeeper named items before the customer spoke: if exactly one cart has
        no customer yet and was just used, the first new customer voice takes it over."""
        unowned = [c for c in self.engine.open_carts()
                   if c.customer_key is None and at - c.last_activity <= ADOPT_WINDOW_S]
        if len(unowned) != 1 or not key:
            return None
        unowned[0].customer_key = key
        return unowned[0]

    def _customer_item(self, cart: Optional[Cart], key: Optional[str], a: Action, at: float,
                       uid: int, fx: _Fx) -> None:
        """A customer's own add / correction / removal, applied to their cart."""
        item = self.catalog.get(a.item_id)
        if a.type == "set_quantity" and item and (cart is None or cart.find_line(item.id) is None):
            a = a.model_copy(update={"type": "add_item"})   # "nahi, do Maggi" with no Maggi yet
        if a.type == "add_item":
            opened = False
            if cart is None:
                cart = self.engine.open_cart(key, at)
                opened = True
            line = cart.find_line(a.item_id) if item else cart.find_unknown(a.raw_name)
            if line is None:
                line = self.engine.add_line(cart, item, a.qty, a.amount_inr, a.confidence, at,
                                            raw_name=a.raw_name, utterance_id=uid)
                if line.uncertain:
                    fx.say.append(self._uncertain_reply(line))
            elif a.increment:
                self.engine.set_line_qty(line, line.qty + (a.qty or 1), None, at)
                line.confirmed = False
            elif a.explicit_qty and not self.engine.same_qty(line, a.qty, a.amount_inr):
                self.engine.set_line_qty(line, a.qty, a.amount_inr, at)
                line.confirmed = False
            self.engine.touch(cart, at)
            fx.touch(cart, opened)
            return
        if cart is None:
            return
        if a.item_id:
            line = cart.find_line(a.item_id)
        elif a.raw_name:
            line = cart.find_unknown(a.raw_name)
        else:
            line = cart.last_line()
        if line is None:
            return
        if a.type == "set_quantity":
            self.engine.set_line_qty(line, a.qty, a.amount_inr, at)
            line.confirmed, line.uncertain, line.review = False, line.item_id is None, False
        elif a.type == "remove_item":
            self.engine.remove_line(cart, line)
        self.engine.touch(cart, at)
        fx.touch(cart)

    def _shop_items(self, group: List[Action], at: float, uid: int, fx: _Fx) -> None:
        """Shopkeeper names items: usually a repeat-back that confirms a customer's lines."""
        target = self._best_confirm_target(group, at)
        opened = False
        if target is None:
            target = self.engine.focused()
        if target is None:
            target = self.engine.open_cart(None, at)
            opened = True
        for a in group:
            item = self.catalog.get(a.item_id)
            line = target.find_line(a.item_id) if item else target.find_unknown(a.raw_name)
            if line is None:
                line = self.engine.add_line(target, item, a.qty, a.amount_inr, a.confidence, at,
                                            confirmed=True, raw_name=a.raw_name, utterance_id=uid)
                if line.uncertain:
                    fx.say.append(self._uncertain_reply(line))
                continue
            # An item that is not in the catalog has no price, so it stays "?" until fixed.
            still_unknown = line.item_id is None
            if not a.explicit_qty or self.engine.same_qty(line, a.qty, a.amount_inr):
                line.confirmed, line.uncertain = True, still_unknown
            else:
                self.engine.set_line_qty(line, a.qty, a.amount_inr, at)
                line.confirmed, line.uncertain, line.review = True, still_unknown, True
                fx.events.append(("line.flagged", {"cart_id": target.id, "line_id": line.id,
                                                   "reason": "shopkeeper_changed_qty"}))
        self.engine.touch(target, at)
        fx.touch(target, opened)

    def _best_confirm_target(self, group: List[Action], at: float) -> Optional[Cart]:
        focused = self.engine.focused()
        best, best_score = None, 0
        for cart in self.engine.open_carts():
            score = 0
            for a in group:
                line = cart.find_line(a.item_id)
                if line and not line.confirmed and at - line.updated_at <= CONFIRM_WINDOW_S:
                    score += 1
            better = score > best_score or (
                score == best_score and score > 0 and focused is not None and cart.id == focused.id)
            if better:
                best, best_score = cart, score
        return best

    def _close_by_voice(self, a: Action, role: str, key: Optional[str], at: float,
                        fx: _Fx) -> None:
        cart = self.engine.find_ref(a.cart_ref)
        if cart is None and a.customer_name:
            cart = self.engine.find_ref(a.customer_name)
        if cart is None and role == "customer":
            cart = self.engine.cart_for_key(key)
        if cart is None:
            # "cash mila" with no cart named. Use the cart the shopkeeper was just dealing
            # with; if several carts are open and none was touched recently, ask instead
            # of guessing, because this moves money.
            cart = self.engine.focused()
            open_with_items = [c for c in self.engine.open_carts() if c.lines]
            stale = cart is None or at - cart.last_activity > CLOSE_FOCUS_WINDOW_S
            if len(open_with_items) > 1 and stale:
                label = f"{a.method or 'cash'}" + (f" · {a.customer_name}" if a.customer_name else "")
                say = render("close_which", self.reply_lang,
                             options=[c.color for c in open_with_items])
                self._new_clarification("close", say["text"], [c.id for c in open_with_items],
                                        False, at, {"method": a.method or "cash",
                                                    "customer_name": a.customer_name,
                                                    "text": f"Close as {label}"}, fx)
                fx.say.append(say)
                return
        if cart is None or not cart.lines:
            fx.say.append(render("nothing_open", self.reply_lang))
            return
        name = a.customer_name or cart.customer_name
        if a.method == "credit" and not name:
            fx.say.append(render("credit_need_name", self.reply_lang))
            return
        self._close(cart, a.method or "cash", name, at, fx)

    def _close(self, cart: Cart, method: str, name: Optional[str], at: float, fx: _Fx,
               payment_id: Optional[int] = None) -> int:
        customer = self.ledger.get_or_create_customer(name, at) if name else None
        if customer:
            cart.customer_name = customer["name"]
        self.engine.close(cart, method, at)
        bill_id = self.ledger.save_bill(cart, method, customer["id"] if customer else None, at,
                                        payment_id)
        data = {"cart_id": cart.id, "letter": cart.letter, "color": cart.color, "method": method,
                "customer": cart.customer_name, "total": cart.total, "bill_id": bill_id,
                "cart": cart.to_dict()}
        if method == "credit" and customer:
            self.ledger.add_entry(customer["id"], bill_id, cart.total, "credit", at)
            bal = self.ledger.balance(customer["id"])
            data["balance"] = bal
            fx.say.append(render("credit_recorded", self.reply_lang, name=customer["name"],
                                 amt=float(cart.total), bal=float(bal)))
        elif method == "upi":
            fx.say.append(render("upi_received", self.reply_lang, cart=cart.letter,
                                 amt=float(cart.total)))
        else:
            fx.say.append(render("cash_received", self.reply_lang, cart=cart.letter,
                                 amt=float(cart.total)))
        fx.events.append(("cart.closed", data))
        # Questions that pointed at this cart no longer make sense for it.
        for c in list(self.clarifications):
            if cart.id in c.option_cart_ids:
                c.option_cart_ids.remove(cart.id)
                if not c.option_cart_ids and not c.allow_new:
                    self.clarifications.remove(c)
                    fx.events.append(("clarify.resolved", {"id": c.id}))
        fx.events.append(("summary.updated", self.ledger.today_summary(at)))
        return bill_id

    # ================================================================== clarifications
    def _ask_which_customer(self, actions: List[Action], text: str, uid: int, at: float,
                            fx: _Fx) -> None:
        say = render("which_customer", self.reply_lang)
        self._new_clarification("utterance", say["text"],
                                [c.id for c in self.engine.open_carts()], True, at,
                                {"actions": [a.model_dump() for a in actions], "text": text,
                                 "utterance_id": uid}, fx)
        fx.say.append(say)

    def _new_clarification(self, kind: str, question: str, cart_ids: List[str], allow_new: bool,
                           at: float, payload: dict, fx: _Fx) -> Clarification:
        self._clar_seq += 1
        clar = Clarification(self._clar_seq, kind, question, cart_ids, allow_new, at, payload)
        self.clarifications.append(clar)
        fx.events.append(("clarify.request", clar.to_dict(self.engine)))
        return clar

    def _assign(self, a: Action, at: float, fx: _Fx) -> None:
        """A short answer like "blue" or "new": resolves the oldest open question."""
        if self.clarifications:
            clar = self.clarifications[0]
            if a.cart_ref == "new":
                if clar.allow_new:
                    self._resolve(clar, "new", at, fx)
                return
            cart = self.engine.find_ref(a.cart_ref)
            if cart:
                self._resolve(clar, cart.id, at, fx)
            return
        cart = self.engine.find_ref(a.cart_ref)
        if cart:
            self.engine.touch(cart, at)
            fx.touch(cart)

    def _resolve(self, clar: Clarification, target: str, at: float, fx: _Fx) -> None:
        if clar in self.clarifications:
            self.clarifications.remove(clar)
        fx.events.append(("clarify.resolved", {"id": clar.id}))
        if clar.kind == "payment":
            cart = self.engine.get(target)
            pid = clar.payload["payment_id"]
            if cart:
                bill_id = self._close(cart, "upi", cart.customer_name, at, fx, payment_id=pid)
                self.ledger.set_payment(pid, "matched", cart.id, bill_id)
                fx.events.append(("payment.updated", {"payment_id": pid, "status": "matched",
                                                      "matched_cart_id": cart.id,
                                                      "letter": cart.letter}))
            return
        if clar.kind == "close":
            cart = self.engine.get(target)
            if not cart:
                return
            name = clar.payload.get("customer_name") or cart.customer_name
            if clar.payload["method"] == "credit" and not name:
                fx.say.append(render("credit_need_name", self.reply_lang))
                return
            self._close(cart, clar.payload["method"], name, at, fx)
            return
        if clar.kind == "utterance":
            opened = False
            if target == "new":
                cart = self.engine.open_cart(None, at)
                opened = True
            else:
                cart = self.engine.get(target)
            if not cart:
                return
            if opened:
                fx.touch(cart, opened=True)
            for raw in clar.payload.get("actions", []):
                self._customer_item(cart, cart.customer_key, Action(**raw), at,
                                    clar.payload.get("utterance_id"), fx)

    # ================================================================== questions
    def _query(self, a: Action, at: float, fx: _Fx) -> None:
        lang = self.reply_lang
        if a.kind == "today_total":
            s = self.ledger.today_summary(at)
            fx.say.append(render("today_total", lang, total=float(s["total"]),
                                 upi=float(s["upi"]), cash=float(s["cash"]),
                                 credit=float(s["credit"])))
        elif a.kind == "customer_balance" and a.customer_name:
            c = self.ledger.find_customer(a.customer_name)
            if not c:
                fx.say.append(render("unknown_customer", lang, name=a.customer_name))
                return
            bal = self.ledger.balance(c["id"])
            key = "balance" if bal > 0 else "no_balance"
            fx.say.append(render(key, lang, name=c["name"], bal=float(bal)))
        elif a.kind == "cart_total":
            cart = self.engine.focused()
            if cart:
                fx.say.append(render("cart_total", lang, cart=cart.letter, amt=float(cart.total)))
            else:
                fx.say.append(render("nothing_open", lang))
        elif a.kind == "item_price":
            item = self.catalog.get(a.item_id)
            if item:
                fx.say.append(render("item_price", lang, local={"item": item.name_hi},
                                     item=item.name_en,
                                     price=float(item.price_inr)))
        if fx.say:
            fx.say[-1]["kind"] = "answer"

    def _uncertain_reply(self, line) -> dict:
        item = self.catalog.get(line.item_id)
        if item is None:
            return render("unknown_item", self.reply_lang, heard=line.heard_as or "?")
        return render("confirm_item", self.reply_lang, local={"item": item.name_hi},
                      item=item.name_en)

    # ================================================================== output
    def _flush(self, fx: _Fx) -> List[Event]:
        out: List[Event] = []
        for cid in fx.opened:
            c = self.engine.get(cid)
            if c:
                out.append(("cart.opened", c.to_dict()))
        for cid in fx.updated:
            c = self.engine.get(cid)
            if c:
                out.append(("cart.updated", c.to_dict()))
        out.extend(fx.events)
        if fx.say:
            say = dict(fx.say[-1])
            if len(fx.say) > 1:
                say["text"] = " ".join(s["text"] for s in fx.say)
                say["text_en"] = " ".join(s["text_en"] for s in fx.say)
            out.append(("tts.say", say))
        focused = self.engine.focused()
        out.append(("focus", {"cart_id": focused.id if focused else None}))
        return out
