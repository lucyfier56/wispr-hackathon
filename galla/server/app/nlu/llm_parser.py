"""LLM parser: one spoken line plus its context in, Galla's cart actions out.

The rules parser (rules_parser.py) is a fixed list of words and patterns. An LLM reads the
line the way a person would: new phrasings ("Maggi nikalo", "bata dijiye"), questions vs
orders, and what "ek de do" refers to after "kadi patta hai?". It returns the same Action
schema, so carts, payments and the khata don't change.

Any OpenAI-compatible chat API works. Galla uses Groq's free tier (gpt-oss): about 0.5 s a
line. The free limits are per model (8,000 tokens a minute, 1,000 requests a day), so the
prompt is kept small and a rate-limited model hands over to the next one. If every model
fails or is slow, the caller falls back to the rules parser.
"""
import json
import logging
import time
from typing import Callable, Dict, List, Optional, Sequence, Set

import httpx
from pydantic import ValidationError

from .actions import Action

log = logging.getLogger("galla.llm")

# Tried in this order (qwen was fastest and most accurate in testing); each has its own
# free limits, so a rate-limited model hands over to the next.
GROQ_MODELS = ("qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b")
TIMEOUT_S = 3.0
_FIELDS = set(Action.model_fields)
_TYPES = {"add_item", "set_quantity", "remove_item", "confirm_items", "assign_cart",
          "close_cart", "query", "ignore"}


def _flat(a: dict) -> dict:
    """Models write an action three ways: {"type": "add_item", ...}, {"action": "add_item",
    ...} or {"add_item": {...}}. All mean the same."""
    if "type" not in a:
        if a.get("action") in _TYPES:
            a = {**a, "type": a["action"]}
        elif len(a) == 1 and next(iter(a)) in _TYPES and isinstance(next(iter(a.values())), dict):
            kind, fields = next(iter(a.items()))
            a = {**fields, "type": kind}
    return a

RULES = """Turn ONE line said at an Indian kirana counter into cart actions. It is Hindi, Hinglish
or English from speech-to-text, so words may be misspelt. Speaker: customer (their own cart),
shop (the shopkeeper) or unknown.
Reply with JSON only, every action with a "type", e.g. for "Maggi nikalo, sirf bread rakho":
{"actions":[{"type":"remove_item","item_id":"maggi"},{"type":"add_item","item_id":"bread","only":true}]}
Action types and their fields:
add_item{item_id,qty?,amount_inr?,increment?,explicit_qty?,only?} | remove_item{item_id} |
set_quantity{item_id,qty,explicit_qty:true} | close_cart{method:credit|cash|upi,customer_name?} |
query{kind:today_total|customer_balance|cart_total|item_price|item_available,item_id?,item_ids?,
customer_name?} | assign_cart{cart_ref:blue|green|orange|purple|new|NAME} | ignore{reason}
- item_id only from the catalog; anything else: add_item with raw_name.
- qty in the item's unit: kg items in kilos (aadha 0.5, paav 0.25, sawa 1.25, dedh 1.5,
  dhai sau gram 0.25); pack/pcs/bunch items as a count (1 kilo of a 500g pack = 2).
  explicit_qty only if a quantity was said. "bees rupaye ka X" = amount_inr 20.
- Stock question ("aapke paas X hai?", "X milega?", "do you have X?") = query item_available,
  never add. Price question ("X kitne ka?") = item_price. One line can ask about one item and
  order another ("cheeni hai? mujhe rice chahiye" = ask sugar, add rice).
- "X nikalo/hatao/nahi chahiye/mat do", "remove X" = remove_item. "sirf X rakho", "only X" =
  add_item only:true. "nahi, teen X" = set_quantity. "aur ek X" = add_item increment:true qty 1.
- "X ke khaate mein likh do"/udhaar = close_cart credit, customer_name = the khata name it
  sounds like (names get misheard: Ravivar = Ravi). "cash de diya" = cash. "UPI/PhonePe/GPay
  se kar diya" = upi.
- Earlier lines and the carts are context only: their actions are already done. Return
  actions for the NEW LINE only, never repeat earlier ones. Use them to resolve "ek de do",
  "wahi", "usko hata do".
- Chit-chat, noise, anything unclear = ignore. Never invent items or numbers."""


def _size(q: float, u: str) -> str:
    if u in ("l", "kg") and q < 1:
        return f"{q * 1000:g} {'ml' if u == 'l' else 'g'}"
    return f"{q:g} {u}"


def catalog_lines(catalog) -> str:
    """One short line per item: id, how people say it, and the unit qty is counted in."""
    out = []
    for it in catalog.items.values():
        seen, names = set(), []
        for n in [*(it.keyterms or []), *[a for a in it.aliases if a.isascii()]]:
            if n.lower() not in seen:           # spoken name first, no "Maggi,maggi"
                seen.add(n.lower())
                names.append(n)
        if it.sold_by == "amount":
            unit = f"{it.unit} or ₹"
        elif it.pack_qty and it.pack_unit:
            unit = f"pack {_size(it.pack_qty, it.pack_unit).replace(' ', '')}"
        else:
            unit = it.unit
        out.append(f"{it.id}: {','.join(names[:2])} [{unit}]")
    return "\n".join(out)


class LLMParser:
    name = "llm"

    def __init__(self, base_url: str, api_key: str, catalog, models: Sequence[str],
                 timeout: float = TIMEOUT_S, client: Optional[httpx.AsyncClient] = None,
                 mentions: Optional[Callable[[str], Set[str]]] = None) -> None:
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.catalog = catalog
        self.models = [m for m in dict.fromkeys(models) if m]
        self.timeout = timeout
        self.mentions = mentions             # which catalog items a line names (a safety check)
        self.system = RULES + "\nCatalog (item_id: names [unit]):\n" + catalog_lines(catalog)
        self._client = client or httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=3.0))
        self._resting: Dict[str, float] = {}       # model -> monotonic time it may be used again
        self.last: dict = {}                        # what the last call did (for logs and the bench)

    def _body(self, model: str, prompt: str) -> dict:
        body = {"model": model, "temperature": 0, "max_completion_tokens": 600,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": self.system},
                             {"role": "user", "content": prompt}]}
        if "gpt-oss" in model:
            body["reasoning_effort"] = "low"
        elif "qwen" in model:
            body["reasoning_effort"] = "none"
        return body

    async def parse(self, text: str, role: str, context: str = "") -> Optional[List[Action]]:
        """Actions for one line, or None if no model answered in time (use the rules then)."""
        prompt = ((f"{context}\n" if context else "")
                  + f"NEW LINE from {role} (actions for this line only): {text}")
        deadline = time.monotonic() + self.timeout
        for model in self.models:
            if self._resting.get(model, 0) > time.monotonic():
                continue
            left = deadline - time.monotonic()
            if left <= 0.3:
                break
            t0 = time.perf_counter()
            try:
                r = await self._client.post(self.url, json=self._body(model, prompt), timeout=left,
                                            headers={"Authorization": f"Bearer {self.api_key}"})
            except httpx.HTTPError as exc:
                log.warning("LLM %s failed: %s", model, exc)
                continue
            ms = (time.perf_counter() - t0) * 1000
            if r.status_code == 429:
                wait = float(r.headers.get("retry-after") or 20)
                self._resting[model] = time.monotonic() + min(wait, 120)
                log.info("LLM %s is rate-limited for %.0f s; trying the next model", model, wait)
                continue
            if r.status_code != 200:
                log.warning("LLM %s: HTTP %s %s", model, r.status_code, r.text[:200])
                continue
            try:
                content = r.json()["choices"][0]["message"]["content"]
                actions = self._actions(json.loads(content))
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                log.warning("LLM %s gave unusable output: %s", model, exc)
                continue
            actions = self._only_this_line(text, actions)
            usage = r.json().get("usage") or {}
            self.last = {"model": model, "ms": round(ms), "tokens": usage.get("total_tokens")}
            return actions
        self.last = {"model": None}
        return None

    def _only_this_line(self, text: str, actions: List[Action]) -> List[Action]:
        """Models sometimes repeat the actions of earlier lines they were shown as context.
        An action about an item the new line doesn't name is kept only when it is a single
        reference ("ek de do" after "kadi patta hai?") and the line isn't closing a bill."""
        if self.mentions is None:
            return actions
        said = self.mentions(text)
        if {"sab", "sabhi", "all", "everything", "saara", "saare", "sara", "sare"} & set(
                text.lower().replace(",", " ").replace(".", " ").split()):
            return actions                                       # "sab hata do"
        extra = [a for a in actions
                 if a.type in ("add_item", "remove_item", "set_quantity", "query")
                 and (a.item_id or a.item_ids)
                 and not ({a.item_id, *a.item_ids} - {None}) & said]
        closes = any(a.type == "close_cart" for a in actions)
        if extra and (len(extra) > 1 or closes):
            log.info("dropped %d LLM actions about items %r doesn't mention", len(extra), text)
            drop = {id(a) for a in extra}
            actions = [a for a in actions if id(a) not in drop]
        return actions or [Action(type="ignore", reason="llm: nothing for this line")]

    def _actions(self, data) -> List[Action]:
        raw = data.get("actions") if isinstance(data, dict) else data
        if not isinstance(raw, list):
            raise ValueError("no actions list")
        out = []
        for a in raw:
            if not isinstance(a, dict):
                continue
            a = {k: v for k, v in _flat(a).items() if k in _FIELDS and v is not None}
            item = a.get("item_id")
            if item and item not in self.catalog.items:          # never trust an unknown id
                a.setdefault("raw_name", str(item))
                a.pop("item_id")
            if "item_ids" in a:
                a["item_ids"] = [i for i in a["item_ids"] if i in self.catalog.items]
            if a.get("kind") == "item_available" and not a.get("item_ids") and a.get("item_id"):
                a["item_ids"] = [a["item_id"]]
            if a.get("type") in ("add_item", "remove_item", "set_quantity") \
                    and not a.get("item_id") and not a.get("raw_name") and a["type"] != "remove_item":
                continue                                         # nothing to add
            try:
                out.append(Action(**a))
            except ValidationError as exc:
                log.info("dropped an invalid action %s: %s", a, exc.errors()[:1])
        return out or [Action(type="ignore", reason="llm: nothing to do")]

    async def aclose(self) -> None:
        await self._client.aclose()
