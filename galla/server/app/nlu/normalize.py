"""Tokenising and lexicons for romanised Hindi and English counter speech.

Everything here is plain data plus small helpers, so it is easy to extend when
real shop recordings show new words. All matching is done on lower-case tokens.
"""
import re
from typing import Dict, List, Optional, Set

# --------------------------------------------------------------------------- numbers
NUMBER_WORDS: Dict[str, float] = {
    # Hindi (romanised)
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4,
    "paanch": 5, "panch": 5, "chhe": 6, "chhah": 6, "cheh": 6,
    "saat": 7, "aath": 8, "nau": 9, "das": 10, "dus": 10,
    "gyarah": 11, "gyara": 11, "barah": 12, "bara": 12, "pandrah": 15, "pandra": 15,
    "bees": 20, "pachees": 25, "pachchis": 25, "tees": 30, "chalis": 40, "chaalis": 40,
    "pachaas": 50, "pachas": 50, "sau": 100,
    # English
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100,
}

FRACTION_WORDS: Dict[str, float] = {
    # Hindi
    "paav": 0.25, "pav": 0.25, "pao": 0.25,
    "aadha": 0.5, "adha": 0.5, "aadhi": 0.5, "adhi": 0.5, "aadhe": 0.5,
    "pauna": 0.75, "sawa": 1.25, "sava": 1.25,
    "dedh": 1.5, "derh": 1.5, "dhai": 2.5, "dhaai": 2.5, "adhai": 2.5, "adai": 2.5,
    # English
    "quarter": 0.25, "half": 0.5,
}
# "sawa do" = 2.25: these add a quarter to the number that follows.
PLUS_QUARTER = {"sawa", "sava"}

# In Hindi, "do" right after these is a verb ("de do", "likh do"), not the number 2.
DO_VERB_PREV = {"de", "likh", "rehne", "kar", "bata", "dikha", "rakh", "laga", "jaane",
                "chhod", "bhej", "le", "daal", "pack", "dena", "likha"}

# --------------------------------------------------------------------------- units
UNIT_WORDS: Dict[str, str] = {}
for _unit, _words in {
    "kg": ["kg", "kgs", "kilo", "kilos", "kilogram", "kilograms"],
    "g": ["g", "gm", "gms", "gram", "grams", "graam"],
    "l": ["l", "litre", "litres", "liter", "liters", "ltr", "lit"],
    "ml": ["ml", "millilitre", "milliliter"],
    "pack": ["packet", "packets", "pocket", "paket", "pakit", "pack", "packs", "pkt",
             "dabba", "dabbi", "box", "pouch", "bottle", "bottles"],
    "dozen": ["dozen", "darjan", "darzan", "dazan"],
    "pcs": ["piece", "pieces", "pcs", "pc"],
    "bunch": ["bunch", "gaddi"],
}.items():
    for _w in _words:
        UNIT_WORDS[_w] = _unit

RUPEE_WORDS = {"rupaye", "rupaiye", "rupay", "rupee", "rupees", "rs", "rupai", "₹", "inr",
               "bucks"}
LINK_WORDS = {"ka", "ki", "ke", "of", "worth", "waala", "wala"}

# --------------------------------------------------------------------------- intents
INCREMENT_WORDS = {"aur", "another", "more", "extra", "plus"}
CORRECTION_WORDS = {"nahi", "nahin", "nai", "no", "nope", "wait", "sorry", "actually", "matlab"}
REMOVE_WORDS = {"cancel", "remove", "hatao", "hata", "hatado", "hataiye", "hatana", "skip",
                "minus", "nikalo", "nikaalo", "nikal", "nikaal", "nikaliye", "nikaaliye",
                "nikalna", "nikaalna", "chhodo", "chodo", "chhod", "chhodiye", "delete"}
REMOVE_BIGRAMS = {("nahi", "chahiye"), ("nahin", "chahiye"), ("nai", "chahiye"),
                  ("mat", "do"), ("rehne", "do"), ("dont", "want"), ("no", "need"),
                  ("take", "out"), ("wapas", "lo"), ("wapas", "le"), ("wapas", "kar"),
                  ("vapas", "lo"), ("vapas", "le")}
# "sirf bread rakho" / "keep only bread": the cart keeps only these items.
ONLY_WORDS = {"sirf", "only", "keval", "kewal"}   # not "bas": "bas, Maggi" = that's all + Maggi
DONE_WORDS = {"bas", "enough"}
DONE_BIGRAMS = {("that", "all"), ("thats", "all"), ("itna", "hi")}

CREDIT_NOUNS = {"khaate", "khate", "khata", "khaata", "khatey", "khaatey", "khaatha",
                "khatha", "account", "naam"}
CREDIT_ONLY = {"udhaar", "udhar", "udhari", "udhaari", "credit"}
WRITE_VERBS = {"likh", "likho", "likhdo", "likhna", "likhiye", "likhe", "likha",
               "put", "add", "write", "daal", "daalo", "daldo", "note", "chadha", "chadhao",
               "charge"}
CASH_WORDS = {"cash", "kaash", "nagad", "naqad", "nakad", "kash"}
UPI_WORDS = {"upi", "gpay", "googlepay", "phonepe", "phonepay", "paytm", "scan", "scanned", "qr"}
UPI_BIGRAMS = {("g", "pay"), ("google", "pay"), ("phone", "pe"), ("phone", "pay")}
PAID_WORDS = {"mila", "mil", "gaya", "aaya", "aa", "diya", "diye", "received", "paid", "got",
              "done", "ho", "sent"}

TODAY_WORDS = {"aaj", "today"}
TOTAL_WORDS = {"total", "hisaab", "hisab", "sales"}
BALANCE_WORDS = {"baaki", "baki", "balance", "owe", "owes", "due", "dues", "pending",
                 "udhaar", "udhar"}
ASK_WORDS = {"kitna", "kitne", "kitni", "how", "much", "what"}
# "Aapke paas kadi patta hai?", "Maggi milega?", "rice hoga?", "do you have curry leaves?"
HAVE_WORDS = {"paas", "pass", "paa"}
BE_WORDS = {"hai", "hain", "he", "hoga", "hogi", "honge", "ho", "rakhte", "rakhti"}
GET_WORDS = {"milega", "milegi", "milenge", "milta", "milti", "milte", "mil", "milenga"}
STOCK_WORDS = {"available", "stock", "availability"}
# Words that turn a mention into an order ("mujhe kadi patta chahiye", "ek de do").
# Not "dal"/"daal" ("daal do" = put it in): dal is also an item.
# After these, "dijiye"/"do" asks for information, not goods ("bata dijiye" = tell me).
TELL_WORDS = {"bata", "batao", "bataiye", "batana", "bol", "bolo", "boliye", "dikha", "dikhao",
              "dikhaiye", "check", "confirm", "puch", "poochh"}
ORDER_WORDS = {"chahiye", "chaiye", "chahie", "chahiya", "dena", "dedo", "dede", "de",
               "dijiye", "dijie", "dijiyega", "lena", "lunga", "lungi", "daalo", "dalo", "likh", "likho", "add", "pack", "want", "need", "give"}

COLOR_WORDS = {
    "blue": "blue", "neela": "blue", "neeli": "blue",
    "green": "green", "hara": "green", "hari": "green",
    "orange": "orange", "narangi": "orange", "kesari": "orange",
    "purple": "purple", "jamuni": "purple", "baingani": "purple",
}
CART_WORDS = {"cart", "card", "kart", "bill"}
NEW_WORDS = {"new", "naya", "nayi"}

HONORIFICS = {"sir", "madam", "maam", "aunty", "uncle", "bhaiya", "bhaiyya", "bhai",
              "bhaisaab", "didi", "behen", "bhabhi", "chacha", "chachi", "ji", "saab", "sahab",
              "dada"}
FILLERS = {
    "haan", "han", "ha", "haa", "hmm", "um", "uh", "ok", "okay", "accha", "acha", "achha",
    "theek", "thik", "hai", "hain", "ho", "hua", "hoga", "tha", "thi", "please", "pls",
    "dena", "dedo", "de", "chahiye", "chaiye", "mujhe", "hume", "humko", "mera", "meri",
    "mere", "ye", "yeh", "wo", "woh", "this", "that", "the", "a", "an", "and", "give", "me",
    "i", "want", "need", "get", "some", "also", "with", "for", "to", "in", "on", "it", "is",
    "was", "my", "your", "ko", "se", "mein", "le", "di", "kya", "kaisa", "kaise", "aap",
    "tum", "hum", "mai", "main", "bolo", "does", "did", "has", "have", "will", "can",
    "batao", "bataiye", "raha", "rahi", "hoon", "hu", "bhi", "toh", "wagairah", "wagaira",
    "vagaira", "vagairah",
}

NON_ITEM_WORDS: Set[str] = (
    set(NUMBER_WORDS) | set(FRACTION_WORDS) | set(UNIT_WORDS) | RUPEE_WORDS | LINK_WORDS
    | INCREMENT_WORDS | CORRECTION_WORDS | REMOVE_WORDS | DONE_WORDS | CREDIT_NOUNS
    | CREDIT_ONLY | WRITE_VERBS | CASH_WORDS | UPI_WORDS | PAID_WORDS | TODAY_WORDS
    | TOTAL_WORDS | BALANCE_WORDS | ASK_WORDS | set(COLOR_WORDS) | CART_WORDS | NEW_WORDS
    | HONORIFICS | FILLERS | DO_VERB_PREV
)
# Words that can never be part of a customer's name.
NON_NAME_WORDS: Set[str] = NON_ITEM_WORDS | {"g", "pay", "google", "phone", "pe", "take", "out",
                                            "dont", "all", "thats", "itna", "hi", "mat"}

# --------------------------------------------------------------------------- tokenising
_SCRIPT = "a-zऀ-ॿ"
_TOKEN_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?|[" + _SCRIPT + r"0-9]+|₹")


def tokenize(text: str) -> List[str]:
    """Lower-case and split an utterance into word and number tokens."""
    t = text.lower().replace("’", "'")
    t = re.sub(r"'s\b", "", t)          # ravi's -> ravi
    t = t.replace("'", "")              # don't -> dont
    t = re.sub(r"₹\s*(\d+(?:\.\d+)?)", r"\1 rupaye", t)   # ₹20 ka -> 20 rupaye ka
    t = re.sub(r"(\d)([" + _SCRIPT + r"])", r"\1 \2", t)   # 500ml -> 500 ml
    t = re.sub(r"([" + _SCRIPT + r"])(\d)", r"\1 \2", t)   # rs20 -> rs 20
    return _TOKEN_RE.findall(t)


def number_value(tok: str) -> Optional[float]:
    if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", tok):
        return float(tok)
    return NUMBER_WORDS.get(tok)


def combine_numbers(values: List[float]) -> Optional[float]:
    """Combine spoken number tokens: [20, 5] -> 25, [2, 100] -> 200."""
    if not values:
        return None
    total, cur = 0.0, 0.0
    for v in values:
        if v == 100:
            cur = (cur or 1) * 100
            total += cur
            cur = 0
        elif cur >= 10 and cur % 10 == 0 and 0 < v < 10:
            cur += v
        else:
            if cur:
                total, cur = 0.0, 0.0   # two separate numbers: keep the latest one
            cur = v
    return total + cur


def has_bigram(tokens: List[str], bigrams: Set[tuple]) -> bool:
    return any((a, b) in bigrams for a, b in zip(tokens, tokens[1:]))


def is_latin_word(tok: str) -> bool:
    return bool(re.fullmatch(r"[a-z]+", tok))
