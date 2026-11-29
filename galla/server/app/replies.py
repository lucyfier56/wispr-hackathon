"""Short spoken replies in the shopkeeper's language.

Hindi is written in Devanagari so text-to-speech voices read it naturally. Every
reply also carries an English version, used when the browser has no Hindi voice.
"""
from typing import Dict, List

LANGS = {"hi-IN": "hi", "en-IN": "en"}

TEMPLATES: Dict[str, Dict[str, str]] = {
    "upi_received": {
        "en": "Cart {cart}, ₹{amt} received.",
        "hi": "कार्ट {cart}, ₹{amt} मिल गए।",
    },
    "cash_received": {
        "en": "Cart {cart}, ₹{amt} cash received.",
        "hi": "कार्ट {cart}, ₹{amt} कैश मिल गया।",
    },
    "credit_recorded": {
        "en": "Added ₹{amt} to {name}'s account. Balance ₹{bal}.",
        "hi": "{name} के खाते में ₹{amt} लिख दिया। कुल बाकी ₹{bal}।",
    },
    "credit_need_name": {
        "en": "Whose account should I add it to?",
        "hi": "किसके खाते में लिखूँ?",
    },
    "payment_ambiguous": {
        "en": "₹{amt} received. Which cart, {options}?",
        "hi": "₹{amt} आए। कौन सा कार्ट, {options}?",
    },
    "payment_unmatched": {
        "en": "₹{amt} received, no matching bill.",
        "hi": "₹{amt} आए, कोई मिलता हुआ बिल नहीं।",
    },
    "close_which": {
        "en": "Which cart, {options}?",
        "hi": "कौन सा कार्ट, {options}?",
    },
    "which_customer": {
        "en": "Whose is this?",
        "hi": "ये किसका है?",
    },
    "confirm_item": {
        "en": "{item}, is that right?",
        "hi": "{item}, सही है?",
    },
    "unknown_item": {
        "en": "{heard}? Which item is that?",
        "hi": "{heard}? कौन सा सामान?",
    },
    "today_total": {
        "en": "Today's total is ₹{total}. UPI ₹{upi}, cash ₹{cash}, credit ₹{credit}.",
        "hi": "आज का कुल ₹{total}। UPI ₹{upi}, कैश ₹{cash}, उधार ₹{credit}।",
    },
    "balance": {
        "en": "{name} owes ₹{bal}.",
        "hi": "{name} का ₹{bal} बाकी है।",
    },
    "no_balance": {
        "en": "{name} has nothing pending.",
        "hi": "{name} का कुछ बाकी नहीं है।",
    },
    "unknown_customer": {
        "en": "I don't have an account for {name}.",
        "hi": "{name} का खाता नहीं मिला।",
    },
    "cart_total": {
        "en": "Cart {cart} total is ₹{amt}.",
        "hi": "कार्ट {cart} का कुल ₹{amt}।",
    },
    "item_price": {
        "en": "{item} is ₹{price}.",
        "hi": "{item} का दाम ₹{price}।",
    },
    "nothing_open": {
        "en": "There is no open bill.",
        "hi": "कोई खुला बिल नहीं है।",
    },
}

_OR = {"en": " or ", "hi": " या "}


def money(x: float) -> str:
    x = round(float(x), 2)
    return str(int(x)) if x == int(x) else f"{x:.2f}"


def short_lang(reply_lang: str) -> str:
    return LANGS.get(reply_lang, "en")


def join_options(options: List[str], lang: str) -> str:
    if len(options) <= 1:
        return "".join(options)
    return ", ".join(options[:-1]) + _OR.get(lang, " or ") + options[-1]


def render(key: str, reply_lang: str, local: Dict[str, str] = None, **kw) -> dict:
    """Build a `tts.say` payload. `local` overrides values (e.g. item names) for Hindi."""
    lang = short_lang(reply_lang)
    t = TEMPLATES[key]
    en_kw = {k: (money(v) if isinstance(v, float) else v) for k, v in kw.items()}
    local_kw = dict(en_kw)
    if lang != "en" and local:
        local_kw.update(local)
    if "options" in kw and isinstance(kw["options"], list):
        en_kw["options"] = join_options(kw["options"], "en")
        local_kw["options"] = join_options(kw["options"], lang)
    return {
        "key": key,
        "text": t[lang].format(**local_kw),
        "text_en": t["en"].format(**en_kw),
        "lang": reply_lang if reply_lang in LANGS else "en-IN",
        "audio_b64": None,
    }
