"""Tokenising and lexicons for romanised Tamil, Hindi and English counter speech.

Everything here is plain data plus small helpers, so it is easy to extend when
real shop recordings show new words. All matching is done on lower-case tokens.
"""
import re
from typing import Dict, List, Optional, Set

# --------------------------------------------------------------------------- numbers
NUMBER_WORDS: Dict[str, float] = {
    # Tamil (romanised)
    "oru": 1, "onnu": 1, "onru": 1, "ondru": 1, "onu": 1,
    "rendu": 2, "randu": 2, "irandu": 2, "rendhu": 2,
    "moonu": 3, "munu": 3, "moonru": 3, "moondru": 3,
    "naalu": 4, "nalu": 4, "naangu": 4, "nangu": 4,
    "anju": 5, "anchu": 5, "ainthu": 5, "aindhu": 5,
    "aaru": 6,
    "ezhu": 7, "yezhu": 7,
    "ettu": 8, "yettu": 8,
    "onbadhu": 9, "ombodhu": 9, "onbathu": 9, "ombadhu": 9,
    "pathu": 10, "paththu": 10, "padhu": 10,
    "irubadhu": 20, "iruvadhu": 20, "irupathu": 20, "iruvathu": 20,
    "muppadhu": 30, "muppathu": 30,
    "narpadhu": 40, "narpathu": 40,
    "aimbadhu": 50, "ambadhu": 50, "aimbathu": 50, "ambathu": 50,
    "nooru": 100, "nuru": 100, "irunooru": 200,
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
    # Tamil
    "kaal": 0.25, "arai": 0.5, "mukkaal": 0.75, "mukal": 0.75,
    "onnarai": 1.5, "onrarai": 1.5, "rendarai": 2.5,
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
    "bunch": ["bunch", "kattu", "katti", "gaddi"],
}.items():
    for _w in _words:
        UNIT_WORDS[_w] = _unit

RUPEE_WORDS = {"rupaye", "rupaiye", "rupay", "rupee", "rupees", "rs", "rupai", "rupaikku",
               "rupaiku", "rupaykku", "ruva", "ruvaikku", "ruvai", "ruvaiku", "₹", "inr", "bucks"}
LINK_WORDS = {"ka", "ki", "ke", "ku", "kku", "of", "worth", "waala", "wala"}

# --------------------------------------------------------------------------- intents
INCREMENT_WORDS = {"aur", "innoru", "innum", "another", "more", "extra", "plus"}
CORRECTION_WORDS = {"illa", "ille", "illai", "illey", "nahi", "nahin", "nai", "no", "nope",
                    "wait", "sorry", "actually", "matlab", "alla"}
REMOVE_WORDS = {"venaam", "vendam", "venda", "vendaam", "vendaa", "cancel", "remove",
                "hatao", "hata", "skip", "minus"}
REMOVE_BIGRAMS = {("nahi", "chahiye"), ("nahin", "chahiye"), ("nai", "chahiye"),
                  ("mat", "do"), ("rehne", "do"), ("dont", "want"), ("no", "need"),
                  ("take", "out"), ("vendaam", "pa")}
DONE_WORDS = {"podhum", "pothum", "bas", "enough"}
DONE_BIGRAMS = {("that", "all"), ("thats", "all"), ("itna", "hi")}

CREDIT_NOUNS = {"khaate", "khate", "khata", "khaata", "khatey", "khaatey", "khaatha",
                "khatha", "kanakkula", "kanakkule", "kanakku", "kanakkil", "kanaku",
                "kanakula", "account", "naam"}
CREDIT_ONLY = {"udhaar", "udhar", "udhari", "udhaari", "credit"}
WRITE_VERBS = {"likh", "likho", "likhdo", "likhna", "likhiye", "likhe", "likha",
               "ezhudhu", "ezhuthu", "ezhudhunga", "ezhuthunga", "ezhudhidunga",
               "ezhudhitten", "yezhudhu", "ezhudhikonga", "podu", "podunga", "pottudu",
               "put", "add", "write", "daal", "daalo", "daldo", "note", "chadha", "chadhao",
               "charge"}
CASH_WORDS = {"cash", "kaash", "nagad", "naqad", "nakad", "kaasu", "kash"}
UPI_WORDS = {"upi", "gpay", "googlepay", "phonepe", "phonepay", "paytm", "scan", "scanned", "qr"}
UPI_BIGRAMS = {("g", "pay"), ("google", "pay"), ("phone", "pe"), ("phone", "pay")}
PAID_WORDS = {"mila", "mil", "gaya", "aaya", "aa", "diya", "diye", "kuduthaanga",
              "kuduthanga", "kuduthaachu", "kuduthachu", "vandhuchu", "vanduchu",
              "vandhudichu", "vandhachu", "vandhuduchu", "received", "paid", "got", "done",
              "ho", "sent", "anuppitten", "panniten", "pannitaanga"}

TODAY_WORDS = {"aaj", "today", "inniku", "innaiku", "indru", "inikki", "innikku", "inaikku",
               "inniki"}
TOTAL_WORDS = {"total", "hisaab", "hisab", "motham", "mottham", "sales"}
BALANCE_WORDS = {"baaki", "baki", "bakki", "baakki", "balance", "owe", "owes", "due", "dues",
                 "pending", "udhaar", "udhar"}
ASK_WORDS = {"kitna", "kitne", "kitni", "evlo", "evvalavu", "evalo", "yevlo", "how", "much",
             "enna", "what"}

COLOR_WORDS = {
    "blue": "blue", "neela": "blue", "neeli": "blue", "neelam": "blue", "nila": "blue",
    "green": "green", "hara": "green", "hari": "green", "pachai": "green", "pacha": "green",
    "orange": "orange", "narangi": "orange", "kesari": "orange",
    "purple": "purple", "jamuni": "purple", "baingani": "purple",
}
CART_WORDS = {"cart", "card", "kart", "bill"}
NEW_WORDS = {"new", "naya", "nayi", "puthu", "pudhu", "pudhusa", "puthusa"}

HONORIFICS = {"anna", "annan", "akka", "amma", "appa", "thambi", "thangachi", "paati",
              "thatha", "sir", "madam", "maam", "aunty", "uncle", "bhaiya", "bhai",
              "bhaisaab", "didi", "behen", "ji", "saab", "sahab", "dada"}
FILLERS = {
    "haan", "han", "ha", "haa", "hmm", "um", "uh", "ok", "okay", "sari", "seri", "sariya",
    "aama", "amam", "accha", "acha", "achha", "theek", "thik", "hai", "hain", "ho", "hua",
    "hoga", "tha", "thi", "please", "pls", "kudunga", "kodunga", "kudu", "kodu", "thaanga",
    "thanga", "venum", "vennum", "dena", "dedo", "de", "chahiye", "chaiye", "mujhe", "hume",
    "humko", "mera", "meri", "mere", "enakku", "enaku", "naan", "nee", "neenga", "unga",
    "inga", "anga", "idhu", "adhu", "ye", "yeh", "wo", "woh", "this", "that", "the", "a", "an",
    "and", "give", "me", "i", "want", "need", "get", "some", "also", "with", "for", "to", "in",
    "on", "it", "is", "was", "my", "your", "ko", "se", "mein", "la", "le", "ah", "pa", "ma",
    "da", "di", "va", "vaa", "po", "aachu", "irukku", "iruku", "illaya", "kya", "kaisa",
    "kaise", "aap", "tum", "hum", "mai", "main", "bolo", "sollunga", "sollu", "does", "did",
    "has", "have", "will", "can", "batao", "bataiye", "raha", "rahi", "hoon", "hu",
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
_SCRIPT = "a-zऀ-ॿ஀-௿"
_TOKEN_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?|[" + _SCRIPT + r"0-9]+|₹")


def tokenize(text: str) -> List[str]:
    """Lower-case and split an utterance into word and number tokens."""
    t = text.lower().replace("’", "'")
    t = re.sub(r"'s\b", "", t)          # ravi's -> ravi
    t = t.replace("'", "")              # don't -> dont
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
