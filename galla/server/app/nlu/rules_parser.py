"""Deterministic parser: turns one utterance into actions without any API key.

Order of checks for one utterance:
  0. availability questions ("aapke paas kadi patta hai?"): asked, never added; other
     sentences in the same line ("... Mujhe chaar kilo chahiye.") are parsed as usual
  1. closing a sale (credit / cash / UPI by voice)
  2. questions (today's total, a customer's balance, cart total, item price)
  3. item lines (add, correct, remove), with quantities, fractions and rupee orders
  4. short answers ("blue", "new") and chit-chat
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional, Set, Tuple

from ..catalog import FUZZY_HIGH, Catalog, Item
from .actions import Action
from .normalize import (
    ASK_WORDS, BALANCE_WORDS, BE_WORDS, CART_WORDS, GET_WORDS, HAVE_WORDS, ORDER_WORDS,
    STOCK_WORDS, TELL_WORDS, CASH_WORDS, COLOR_WORDS, CORRECTION_WORDS,
    CREDIT_NOUNS, CREDIT_ONLY, DO_VERB_PREV, DONE_BIGRAMS, DONE_WORDS, FRACTION_WORDS,
    HONORIFICS, INCREMENT_WORDS, LINK_WORDS, NEW_WORDS, NON_ITEM_WORDS, NON_NAME_WORDS,
    PAID_WORDS, PLUS_QUARTER, REMOVE_BIGRAMS, REMOVE_WORDS, RUPEE_WORDS, TODAY_WORDS,
    TOTAL_WORDS, UNIT_WORDS, ONLY_WORDS, UPI_BIGRAMS, UPI_WORDS, WRITE_VERBS, combine_numbers,
    has_bigram, is_latin_word, number_value, tokenize,
)

_SENTENCE_END = re.compile(r"([?!।]|(?<!\d)\.(?!\d))")


def sentences(text: str) -> List[Tuple[str, bool]]:
    """(sentence, ended with "?") for each sentence of a line."""
    out, buf = [], ""
    for part in _SENTENCE_END.split(text):
        if part in ("?", "!", "।", "."):
            if buf.strip():
                out.append((buf.strip(), part == "?"))
            buf = ""
        else:
            buf += part
    if buf.strip():
        out.append((buf.strip(), False))
    return out


# Cues that a word nobody recognises is still being ordered.
ORDER_BEFORE = {"want", "need", "give", "get", "send", "pack", "add"}
ORDER_AFTER = {"chahiye", "chaiye", "dena", "de", "dedo", "dijiye", "please"}
SKIP_BEFORE_NOUN = {"some", "a", "an", "the", "me", "us", "of", "also"}
# Words that follow "want/need" at a counter but are not things to sell.
NOT_ITEMS = {"pay", "change", "chutta", "bill", "receipt", "total", "time", "minute",
             "minutes", "din", "help", "know", "see", "check", "come", "go", "leave",
             "wait", "talk", "speak", "call", "phone", "number", "upi", "gpay", "cash",
             "anything", "something", "nothing", "everything", "that", "this", "these",
             "those", "more", "less", "only", "just", "also", "too", "very", "fast", "quick",
             "today", "tomorrow", "yesterday", "now", "later", "again", "okay"}


@dataclass
class Span:
    start: int
    end: int            # exclusive
    item_id: str
    confidence: float
    fuzzy: bool = False


@dataclass
class Qty:
    value: Optional[float] = None
    unit: Optional[str] = None
    amount: Optional[float] = None
    increment: bool = False
    tokens: Set[int] = field(default_factory=set)

    @property
    def explicit(self) -> bool:
        return self.value is not None or self.amount is not None or self.unit is not None


class RulesParser:
    name = "rules"

    def __init__(self, catalog: Catalog):
        self.catalog = catalog

    # ------------------------------------------------------------------ public
    def parse(self, text: str, speaker_role: str = "customer") -> List[Action]:
        parts = [c for s, q in sentences(text) for c in self._clauses(s, q)]
        asked = [self._availability(c, q) for c, q in parts]
        if not any(asked):
            return self._parse(text, speaker_role)
        rest_parts = [c for (c, _), a in zip(parts, asked) if a is None]
        if any(self._orders_without_item(c) for c in rest_parts):
            return self._parse(text, speaker_role)     # "Rava hai? Do packet de do." = an order
        # "Aapke paas rava hai? Mujhe chaar kilo chahiye." -> a question, then an order
        rest = " ".join(rest_parts)
        actions = [a for a in self._parse(rest, speaker_role) if a.type != "ignore"] if rest else []
        return actions + [a for a in asked if a is not None]

    def _clauses(self, sentence: str, question_mark: bool) -> List[Tuple[str, bool]]:
        """A sentence, or its clauses when it mixes a stock question with an order
        ("aapke paas cheeni hai aur mujhe rice bhi chahiye")."""
        toks = tokenize(sentence)
        ts = set(toks)
        mixes = (ts & (HAVE_WORDS | GET_WORDS | STOCK_WORDS)) and self._ordered(toks)
        if not mixes or self._availability(sentence, question_mark):
            return [(sentence, question_mark)]
        pieces = [p.strip() for p in re.split(r",|\baur\b|\band\b", sentence) if p.strip()]
        return [(p, question_mark and i == len(pieces) - 1) for i, p in enumerate(pieces)]

    @staticmethod
    def _ordered(toks: List[str]) -> bool:
        """Says "chahiye", "de do", ... (but not "bata dijiye", which asks to be told)."""
        return any(t in ORDER_WORDS and (i == 0 or toks[i - 1] not in TELL_WORDS)
                   for i, t in enumerate(toks))

    def _orders_without_item(self, clause: str) -> bool:
        toks = tokenize(clause)
        if not toks or self._find_items(toks):
            return False
        return self._ordered(toks) or self._said_quantity(toks, [])

    def items_in(self, text: str) -> Set[str]:
        """Catalog items a line names (spelling-tolerant)."""
        return {s.item_id for s in self._find_items(tokenize(text))}

    def _availability(self, sentence: str, question_mark: bool) -> Optional[Action]:
        """An "is it in stock?" question about catalog items, with no word that orders it.
        A quantity makes it an order unless the line ends in "?" ("rice hoga ek kilo?").
        Price questions ("kitne ka hai?") are left to _detect_query."""
        toks = tokenize(sentence)
        spans = [s for s in self._find_items(toks) if not s.fuzzy] or self._find_items(toks)
        if not spans:
            return None
        ts = set(toks)
        english = "you" in ts and bool(ts & {"have", "got", "sell", "keep"})
        if ts & ASK_WORDS or self._ordered(toks):
            return None
        if not (english or question_mark) and self._said_quantity(toks, spans):
            return None
        asked = (english
                 or (ts & HAVE_WORDS and ts & BE_WORDS)
                 or ts & GET_WORDS or ts & STOCK_WORDS
                 or (question_mark and ("kya" in ts or "any" in ts or toks[-1] in BE_WORDS)))
        if not asked:
            return None
        ids = list(dict.fromkeys(s.item_id for s in spans))
        return Action(type="query", kind="item_available", item_id=ids[0], item_ids=ids,
                      reason="asked if it is in stock")

    @staticmethod
    def _said_quantity(toks: List[str], spans: List[Span]) -> bool:
        inside = {i for s in spans for i in range(s.start, s.end)}
        return any(i not in inside and (number_value(t) is not None or t in FRACTION_WORDS
                                        or t in UNIT_WORDS or t in RUPEE_WORDS)
                   for i, t in enumerate(toks))

    def _parse(self, text: str, speaker_role: str) -> List[Action]:
        toks = tokenize(text)
        if not toks:
            return [Action(type="ignore", reason="empty")]

        spans = self._find_items(toks)
        exact_used = {i for s in spans if not s.fuzzy for i in range(s.start, s.end)}
        all_used = {i for s in spans for i in range(s.start, s.end)}
        free = [t for i, t in enumerate(toks) if i not in exact_used]
        ref = self._cart_ref(toks, all_used)

        close = self._detect_close(toks, free, exact_used)
        if close:
            close.cart_ref = ref
            close.cart_hint = "focused" if speaker_role != "customer" else "speaker"
            return [close]

        query = self._detect_query(toks, free, exact_used, spans)
        if query:
            return [query]

        unknown = self._unknown_items(toks, spans, speaker_role)
        if spans or unknown:
            known = self._item_actions(toks, spans, speaker_role) if spans else []
            return known + unknown

        removed = self._removed_unknown(toks, speaker_role)
        if removed:
            return [removed]

        return [self._short_answer(toks, ref)]

    # ------------------------------------------------------------------ items
    def _find_items(self, toks: List[str]) -> List[Span]:
        spans: List[Span] = []
        i = 0
        while i < len(toks):
            hit = None
            for n in range(min(self.catalog.max_ngram, len(toks) - i), 0, -1):
                item_id = self.catalog.lookup_exact(" ".join(toks[i:i + n]))
                if item_id:
                    hit = Span(i, i + n, item_id, 0.95)
                    break
            if not hit:
                hit = self._match_single(toks, i)
            if hit:
                spans.append(hit)
                i = hit.end
            else:
                i += 1
        return spans

    def _match_single(self, toks: List[str], i: int) -> Optional[Span]:
        tok = toks[i]
        if tok in NON_ITEM_WORDS or number_value(tok) is not None:
            return None
        # A word followed by "bhaiya", "didi", "ji"... is a name, never an item.
        if i + 1 < len(toks) and toks[i + 1] in HONORIFICS:
            return None
        fuzzy = self.catalog.lookup_fuzzy(tok)
        if fuzzy:
            item_id, score = fuzzy
            conf = 0.85 if score >= FUZZY_HIGH else 0.6
            return Span(i, i + 1, item_id, conf, fuzzy=True)
        return None

    def _item_actions(self, toks: List[str], spans: List[Span], role: str) -> List[Action]:
        qtys = self._quantities(toks, spans)
        removed = self._removed_spans(toks, spans)
        qty_tokens = {i for q in qtys for i in q.tokens}
        correction = any(t in CORRECTION_WORDS for i, t in enumerate(toks)
                         if i not in qty_tokens and not self._in_span(i, spans))
        actions: List[Action] = []
        for k, (span, q) in enumerate(zip(spans, qtys)):
            item = self.catalog.get(span.item_id)
            if k in removed:
                actions.append(Action(type="remove_item", item_id=span.item_id,
                                      cart_hint=self._hint(role), confidence=span.confidence))
                continue
            qty = self._to_item_qty(item, q) if q.value is not None else None
            if correction and q.explicit:
                actions.append(Action(type="set_quantity", item_id=span.item_id, qty=qty,
                                      amount_inr=q.amount, explicit_qty=True,
                                      cart_hint=self._hint(role), confidence=span.confidence))
            else:
                actions.append(Action(type="add_item", item_id=span.item_id, qty=qty,
                                      amount_inr=q.amount, increment=q.increment,
                                      explicit_qty=q.explicit, cart_hint=self._hint(role),
                                      confidence=span.confidence,
                                      only=self._only(toks, span)))
        return actions

    @staticmethod
    def _only(toks: List[str], span: Span) -> bool:
        """"sirf bread rakho", "keep only bread", "only keep bread": an only-word up to two
        words before the item with no number in between ("sirf do Maggi" is a quantity)."""
        for j in range(max(0, span.start - 2), span.start):
            if toks[j] in ONLY_WORDS:
                between = toks[j + 1:span.start]
                if not any(number_value(t) is not None or t in FRACTION_WORDS for t in between):
                    return True
        return False

    @staticmethod
    def _hint(role: str) -> str:
        return "speaker" if role == "customer" else "focused"

    @staticmethod
    def _in_span(i: int, spans: List[Span]) -> bool:
        return any(s.start <= i < s.end for s in spans)

    def _removed_spans(self, toks: List[str], spans: List[Span]) -> Set[int]:
        """Which item spans a remove word ("Maggi nahi chahiye", "remove Maggi") points at."""
        markers: List[int] = []
        for i, t in enumerate(toks):
            if t in REMOVE_WORDS:
                markers.append(i)
        for i in range(len(toks) - 1):
            if (toks[i], toks[i + 1]) in REMOVE_BIGRAMS:
                markers.append(i)
        # "Maggi nahi" / "doodh nahi": a correction word right after an item, with no number next.
        for k, s in enumerate(spans):
            nxt = s.end
            if nxt < len(toks) and toks[nxt] in CORRECTION_WORDS:
                after = toks[nxt + 1] if nxt + 1 < len(toks) else ""
                if number_value(after) is None and after not in FRACTION_WORDS:
                    markers.append(nxt)
        removed: Set[int] = set()
        for m in markers:
            before = [k for k, s in enumerate(spans) if s.end <= m and m - s.end <= 2]
            after = [k for k, s in enumerate(spans) if s.start > m and s.start - m <= 3]
            if before:
                removed.add(before[-1])
            elif after:
                removed.add(after[0])
        return removed

    def _removed_unknown(self, toks: List[str], role: str) -> Optional[Action]:
        """A remove word next to a word that is not in the catalog: "jam nahi chahiye"."""
        for m, t in enumerate(toks):
            is_marker = t in REMOVE_WORDS or (m + 1 < len(toks) and (t, toks[m + 1]) in REMOVE_BIGRAMS)
            if not is_marker:
                continue
            for j in (m - 1, m + 1, m + 2):
                if 0 <= j < len(toks):
                    w = toks[j]
                    if (is_latin_word(w) and len(w) >= 3 and w not in NON_ITEM_WORDS
                            and w not in NOT_ITEMS and w not in SKIP_BEFORE_NOUN):
                        return Action(type="remove_item", raw_name=w, cart_hint=self._hint(role))
        return None

    # ------------------------------------------------------------------ quantities
    def _quantities(self, toks: List[str], spans: List[Span]) -> List[Qty]:
        consumed: Set[int] = {i for s in spans for i in range(s.start, s.end)}
        qtys = [Qty() for _ in spans]
        # First pass: the quantity said before the item ("do doodh", "aadha kilo cheeni").
        for k, s in enumerate(spans):
            left = spans[k - 1].end if k > 0 else 0
            picked: List[int] = []
            j = s.start - 1
            while j >= left and j not in consumed and len(picked) < 5:
                if self._qty_class(toks, j) is None:
                    break
                picked.append(j)
                j -= 1
            picked.reverse()
            q = self._evaluate(toks, picked)
            if j >= left and toks[j] in INCREMENT_WORDS:
                q.increment = True
            if q.explicit:
                qtys[k] = q
                consumed.update(picked)
            else:
                qtys[k].increment = q.increment
        # Second pass: quantity said after the item ("Maggi teen", "dhaniya bees rupaye ka").
        for k, s in enumerate(spans):
            if qtys[k].explicit:
                continue
            right = spans[k + 1].start if k + 1 < len(spans) else len(toks)
            picked = []
            j = s.end
            while j < right and j not in consumed and len(picked) < 4:
                if toks[j] == "do" or self._qty_class(toks, j) is None:
                    break          # Hindi "Maggi do" means "give Maggi", not two
                picked.append(j)
                j += 1
            q = self._evaluate(toks, picked)
            if q.explicit:
                q.increment = qtys[k].increment
                qtys[k] = q
                consumed.update(picked)
        return qtys

    @staticmethod
    def _qty_class(toks: List[str], j: int) -> Optional[str]:
        t = toks[j]
        if t == "do" and j > 0 and toks[j - 1] in DO_VERB_PREV:
            return None
        if number_value(t) is not None:
            return "num"
        if t in FRACTION_WORDS:
            return "frac"
        if t in UNIT_WORDS:
            return "unit"
        if t in RUPEE_WORDS:
            return "rupee"
        if t in LINK_WORDS:
            return "link"
        return None

    def _evaluate(self, toks: List[str], idx: List[int]) -> Qty:
        nums: List[float] = []
        frac: Optional[float] = None
        plus_quarter = False
        unit: Optional[str] = None
        rupee = False
        for j in idx:
            t = toks[j]
            n = number_value(t)
            if n is not None:
                nums.append(n)
            elif t in FRACTION_WORDS:
                if t in PLUS_QUARTER:
                    plus_quarter = True
                frac = FRACTION_WORDS[t]
            elif t in UNIT_WORDS:
                unit = UNIT_WORDS[t]
            elif t in RUPEE_WORDS:
                rupee = True
        value = combine_numbers(nums)
        if frac is not None:
            if plus_quarter and value is not None:
                value = value + 0.25
            elif value is None:
                value = frac
            elif frac < 1:
                value = value + frac
        q = Qty(tokens=set(idx))
        if rupee and value is not None:
            q.amount = value
            return q
        if value is None and unit is not None:
            value = 1.0
        q.value, q.unit = value, unit
        if value is None:
            q.tokens = set()
        return q

    @staticmethod
    def _to_item_qty(item: Optional[Item], q: Qty) -> float:
        value, unit = float(q.value or 1), q.unit
        if item is None:
            return value
        if item.unit in ("kg", "l"):
            small = "g" if item.unit == "kg" else "ml"
            if unit == small or (unit is None and value >= 50):
                value = value / 1000
        elif unit == "dozen":
            value = value * 12
        elif item.pack_unit and item.pack_qty and unit in ("l", "ml", "kg", "g"):
            base = value / 1000 if unit in ("ml", "g") else value
            value = base / item.pack_qty
        return round(value, 3)

    def _unknown_items(self, toks: List[str], spans: List[Span], role: str) -> List[Action]:
        """Things clearly being ordered that are not in the catalog ("I want honey",
        "ek jam bottle"). They become "?" lines instead of silently disappearing.

        A word counts only inside an order (a catalog item or an order verb is present)
        and with a local cue: a number before it, a unit after it, "want/give" before
        it, or "chahiye/dena" after it. Chit-chat like "ek minute" has neither.
        """
        used = {i for s in spans for i in range(s.start, s.end)}
        ts = set(toks)
        order_context = bool(spans) or bool(ts & (ORDER_BEFORE | ORDER_AFTER)) \
            or any(t in UNIT_WORDS for t in toks)
        if not order_context:
            return []

        def candidate(i: int) -> bool:
            t = toks[i]
            return (i not in used and is_latin_word(t) and len(t) >= 3
                    and t not in NON_ITEM_WORDS and t not in NOT_ITEMS
                    and number_value(t) is None
                    and not (i + 1 < len(toks) and toks[i + 1] in HONORIFICS))

        actions: List[Action] = []
        i = 0
        while i < len(toks):
            if not candidate(i):
                i += 1
                continue
            j = i + 1                       # allow two-word names: "peanut butter"
            if j < len(toks) and candidate(j) and toks[j] not in ORDER_AFTER:
                j += 1
            k = i - 1                       # skip "some", "a", "the", "me" before the noun
            while k >= 0 and toks[k] in SKIP_BEFORE_NOUN:
                k -= 1
            before = toks[k] if k >= 0 else ""
            after = toks[j] if j < len(toks) else ""
            unit_before = before in UNIT_WORDS          # "do packet xylo"
            num_tok = toks[k - 1] if unit_before and k >= 1 else before
            qty = number_value(num_tok) if number_value(num_tok) is not None \
                else FRACTION_WORDS.get(num_tok)
            cue = (qty is not None or unit_before or before in ORDER_BEFORE
                   or after in UNIT_WORDS or after in ORDER_AFTER)
            if cue:
                actions.append(Action(type="add_item", raw_name=" ".join(toks[i:j]),
                                      qty=qty, explicit_qty=qty is not None,
                                      cart_hint=self._hint(role), confidence=0.3))
            i = j
        return actions

    # ------------------------------------------------------------------ closing
    def _detect_close(self, toks: List[str], free: List[str], used: Set[int]) -> Optional[Action]:
        fs = set(free)
        asks = bool(fs & (ASK_WORDS | (BALANCE_WORDS - CREDIT_ONLY))) and not fs & WRITE_VERBS
        credit = (fs & CREDIT_NOUNS and fs & WRITE_VERBS) or (fs & CREDIT_ONLY and not asks)
        if credit:
            anchor = next(i for i, t in enumerate(toks) if t in CREDIT_NOUNS | CREDIT_ONLY)
            return Action(type="close_cart", method="credit",
                          customer_name=self._name(toks, used, anchor))
        has_cash = bool(fs & CASH_WORDS)
        has_upi = bool(fs & UPI_WORDS) or has_bigram(toks, UPI_BIGRAMS)
        if has_cash and has_upi:
            return None   # "cash ya UPI?" is a question, not a close
        if has_cash and not asks:
            return Action(type="close_cart", method="cash")
        if has_upi and fs & PAID_WORDS:
            return Action(type="close_cart", method="upi")
        return None

    # ------------------------------------------------------------------ questions
    def _detect_query(self, toks: List[str], free: List[str], used: Set[int],
                      spans: List[Span]) -> Optional[Action]:
        fs = set(free)
        has_today = bool(fs & TODAY_WORDS)
        has_total = bool(fs & TOTAL_WORDS)
        has_balance = bool(fs & BALANCE_WORDS)
        has_ask = bool(fs & ASK_WORDS)
        if has_today and (has_total or has_ask):
            return Action(type="query", kind="today_total")
        if has_balance:
            anchor = next(i for i, t in enumerate(toks) if t in BALANCE_WORDS)
            name = self._name(toks, used, anchor)
            if name:
                return Action(type="query", kind="customer_balance", customer_name=name)
        if has_total:
            return Action(type="query", kind="cart_total", cart_hint="focused")
        if has_ask:
            exact = [s for s in spans if not s.fuzzy]
            if exact:
                return Action(type="query", kind="item_price", item_id=exact[0].item_id)
            if len(toks) <= 3:
                return Action(type="query", kind="cart_total", cart_hint="focused")
        return None

    # ------------------------------------------------------------------ names and refs
    @staticmethod
    def _name(toks: List[str], used: Set[int], anchor: int) -> Optional[str]:
        def clean(i: int) -> Optional[str]:
            t = toks[i]
            if i in used or t in NON_NAME_WORDS or not is_latin_word(t) or len(t) < 2:
                return None
            return t
        before = [w for w in (clean(i) for i in range(anchor)) if w]
        after = [w for w in (clean(i) for i in range(anchor + 1, len(toks))) if w]
        words = before[-2:] or after[:2]
        return " ".join(w.capitalize() for w in words) if words else None

    @staticmethod
    def _cart_ref(toks: List[str], used: Set[int]) -> Optional[str]:
        for i, t in enumerate(toks):
            if i in used:
                continue
            if t in COLOR_WORDS:
                return COLOR_WORDS[t]
            if t in CART_WORDS:
                for j in (i + 1, i - 1):
                    if 0 <= j < len(toks) and len(toks[j]) == 1 and toks[j] in "abcdefgh":
                        return toks[j].upper()
        return None

    def _short_answer(self, toks: List[str], ref: Optional[str]) -> Action:
        ts = set(toks)
        if ref:
            return Action(type="assign_cart", cart_ref=ref)
        if ts & NEW_WORDS and len(toks) <= 4:
            return Action(type="assign_cart", cart_ref="new")
        if ts & REMOVE_WORDS or has_bigram(toks, REMOVE_BIGRAMS):
            return Action(type="remove_item", cart_hint="speaker")
        if ts & CORRECTION_WORDS:
            nums = [number_value(t) for t in toks if number_value(t) is not None]
            fracs = [FRACTION_WORDS[t] for t in toks if t in FRACTION_WORDS]
            if nums or fracs:
                return Action(type="set_quantity", qty=(nums[-1] if nums else fracs[-1]),
                              explicit_qty=True)
        if ts & DONE_WORDS or has_bigram(toks, DONE_BIGRAMS):
            return Action(type="ignore", reason="done")
        return Action(type="ignore", reason="chit-chat")
