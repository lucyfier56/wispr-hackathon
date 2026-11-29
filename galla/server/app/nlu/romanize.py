"""Devanagari -> romanised Hinglish, spelled the way people type it ("दो दूध" -> "do doodh").

Whisper writes Hindi in Devanagari, but the rules parser reads romanised words. This
converts letter by letter and drops the silent inherent "a" (कितना -> kitna, not kitana).
It also writes catalog items and English loanwords in the spelling the parser knows
(मैगी -> maggi, कैश -> cash), and snaps near-misses onto parser words
(chaahiye -> chahiye). Latin text and digits pass through unchanged.
"""
import re
import unicodedata
from typing import Dict, FrozenSet, Iterable, List, Optional, Tuple

from . import normalize as N


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "ळ": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}
NUKTA = "़"
WITH_NUKTA = {"क": "k", "ख": "kh", "ग": "g", "ज": "z", "ड": "r", "ढ": "rh", "फ": "f", "य": "y"}
VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri",
          "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e"}
MATRAS = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri",
          "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e"}
VIRAMA = "्"
NASALS = {"ँ", "ं"}            # chandrabindu, anusvara
VISARGA = "ः"
FINAL_SHORT = {"aa": "a", "ee": "i", "oo": "u"}   # चीनी -> cheeni, आधा -> aadha, आलू -> aalu

# Whole words: English loanwords the parser knows in English, and Whisper's usual slips
# on counter Hindi (it often hears "दो" as "दू" and "कैश" as "काश").
WORDS: Dict[str, str] = {
    "कैश": "cash", "काश": "cash", "यूपीआई": "upi", "पेटीएम": "paytm", "फोनपे": "phonepe",
    "गूगल": "google", "फोन": "phone", "फ़ोन": "phone", "पे": "pe", "जीपे": "gpay",
    "स्कैन": "scan", "क्यूआर": "qr", "पैकेट": "packet", "पैक": "pack", "किलो": "kilo",
    "ग्राम": "gram", "लीटर": "litre", "एमएल": "ml", "केजी": "kg", "दर्जन": "darjan",
    "डज़न": "dozen", "डजन": "dozen", "पीस": "piece", "बॉक्स": "box", "बॉटल": "bottle",
    "सिर्फ": "sirf", "सिर्फ़": "sirf", "केवल": "keval",
    "बोतल": "bottle", "टोटल": "total", "तोटल": "total", "बिल": "bill", "कार्ट": "cart",
    "ब्लू": "blue", "ग्रीन": "green", "ऑरेंज": "orange", "पर्पल": "purple",
    "बैलेंस": "balance", "अकाउंट": "account", "क्रेडिट": "credit", "पेंडिंग": "pending",
    "सेल्स": "sales", "कैंसल": "cancel", "रिमूव": "remove", "ऐड": "add", "नोट": "note",
    "हाफ": "half", "हाफ़": "half", "एक्स्ट्रा": "extra", "प्लस": "plus", "माइनस": "minus",
    "प्लीज": "please", "प्लीज़": "please", "ओके": "ok", "सॉरी": "sorry", "डन": "done",
    "पेड": "paid", "रिसीव": "received", "रिसीव्ड": "received", "सेंड": "sent",
    "रुपये": "rupaye", "रुपए": "rupaye", "रुपया": "rupaye", "रूपये": "rupaye", "रुपे": "rupaye",
    "दू": "do",
}

_LETTERS = r"ऀ-ॣॱ-ॿ"          # Devanagari minus danda and digits
_DEVA_WORD = re.compile(f"[{_LETTERS}]+")
_HYPHEN = re.compile(f"(?<=[{_LETTERS}])-(?=[{_LETTERS}])")
_DIGITS = {ord(chr(0x0966 + i)): str(i) for i in range(10)}
_PUNCT = {ord("।"): ".", ord("॥"): ".", 0x200C: None, 0x200D: None}


# --------------------------------------------------------------------------- one word
def _units(word: str) -> List[list]:
    """Split a word into [consonant, vowel, nasal] units. vowel None = inherent schwa,
    "" = no vowel (virama, or a schwa we decide to drop)."""
    units: List[list] = []
    i = 0
    while i < len(word):
        ch = word[i]
        if ch in CONSONANTS:
            c = CONSONANTS[ch]
            if i + 1 < len(word) and word[i + 1] == NUKTA:
                c = WITH_NUKTA.get(ch, c)
                i += 1
            v: Optional[str] = None
            if i + 1 < len(word) and word[i + 1] in MATRAS:
                v = MATRAS[word[i + 1]]
                i += 1
            elif i + 1 < len(word) and word[i + 1] == VIRAMA:
                v = ""
                i += 1
            units.append([c, v, False])
        elif ch in VOWELS:
            units.append(["", VOWELS[ch], False])
        elif ch in NASALS:
            if units:
                units[-1][2] = True
            else:
                units.append(["", "", True])
        elif ch == VISARGA:
            units.append(["h", "", False])
        i += 1
    return units


def _sounds(u: list) -> bool:
    return u[1] is None or u[1] != ""


def _drop_schwas(units: List[list]) -> None:
    n = len(units)
    if n < 2:
        return
    last = units[-1]
    # Word-final schwa is silent (दूध -> doodh), except after a cluster (पत्र -> patra).
    if last[0] and last[1] is None and not last[2] and units[-2][1] != "":
        last[1] = ""
    # Medial schwa between a vowel-consonant and a consonant-vowel is silent
    # (कितना -> kitna). Right to left, so two in a row are never dropped.
    for i in range(n - 2, 0, -1):
        u = units[i]
        if (u[0] and u[1] is None and not u[2] and _sounds(units[i - 1])
                and units[i + 1][0] and _sounds(units[i + 1])):
            u[1] = ""


def romanize_word(word: str) -> str:
    units = _units(word)
    _drop_schwas(units)
    out: List[str] = []
    n = len(units)
    for k, (c, v, nasal) in enumerate(units):
        v = "a" if v is None else v
        if k == n - 1 and n > 1:
            v = FINAL_SHORT.get(v, v)
        if not c and v and out and out[-1].endswith(("i", "ee")):
            c = "y"                                   # चाहिए -> chahiye, लिए -> liye
        out.append(c + v + (("in" if v == "e" else "n") if nasal else ""))
    return "".join(out)


# --------------------------------------------------------------------------- snapping
def loose(word: str) -> str:
    """A spelling-insensitive key: vowel length, aspiration and doubling ignored."""
    w = word.replace("w", "v").replace("z", "j").replace("q", "k").replace("f", "ph")
    w = w.replace("chh", "ch")
    w = re.sub(r"([kgjtdpb])h", r"\1", w)
    w = w.replace("ee", "i").replace("oo", "u")
    return re.sub(r"(.)\1+", r"\1", w)


_DICTS = ("NUMBER_WORDS", "FRACTION_WORDS", "UNIT_WORDS", "COLOR_WORDS")
_SETS = ("PLUS_QUARTER", "DO_VERB_PREV", "RUPEE_WORDS", "LINK_WORDS", "INCREMENT_WORDS",
         "CORRECTION_WORDS", "REMOVE_WORDS", "DONE_WORDS", "CREDIT_NOUNS", "CREDIT_ONLY",
         "WRITE_VERBS", "CASH_WORDS", "UPI_WORDS", "PAID_WORDS", "TODAY_WORDS", "TOTAL_WORDS",
         "BALANCE_WORDS", "ASK_WORDS", "CART_WORDS", "NEW_WORDS", "HONORIFICS", "FILLERS",
         "ONLY_WORDS")
_BIGRAMS = ("REMOVE_BIGRAMS", "DONE_BIGRAMS", "UPI_BIGRAMS")


def _lexicon_meanings() -> Dict[str, FrozenSet[tuple]]:
    """Every parser word with what it means, so two spellings that mean the same thing
    can share a loose key and two that differ never do."""
    meanings: Dict[str, set] = {}
    for name in _DICTS:
        for w, val in getattr(N, name).items():
            meanings.setdefault(w, set()).add((name, val))
    for name in _SETS:
        for w in getattr(N, name):
            meanings.setdefault(w, set()).add((name, None))
    for name in _BIGRAMS:
        for pair in getattr(N, name):
            for w in pair:
                meanings.setdefault(w, set()).add(("bigram", w))
    return {w: frozenset(m) for w, m in meanings.items() if w.isascii() and w.isalpha()}


# --------------------------------------------------------------------------- whole text
class Romanizer:
    def __init__(self, phrases: Optional[Dict[str, str]] = None,
                 known: Iterable[str] = ()) -> None:
        table = {_nfc(k): v for k, v in WORDS.items()}
        table.update({_nfc(k): v for k, v in (phrases or {}).items()})
        keys = sorted(table, key=len, reverse=True)
        self._table = table
        self._phrase_re = re.compile(
            f"(?<![{_LETTERS}])(" + "|".join(re.escape(k) for k in keys) + f")(?![{_LETTERS}])"
        ) if keys else None
        meanings = _lexicon_meanings()
        self.known = set(meanings) | {w for k in known for w in k.lower().split()}
        by_key: Dict[str, Optional[str]] = {}
        seen: Dict[str, FrozenSet[tuple]] = {}
        for w in sorted(meanings):
            k = loose(w)
            if k not in by_key:
                by_key[k], seen[k] = w, meanings[w]
            elif seen[k] != meanings[w]:
                by_key[k] = None                      # two meanings: never guess
        self._snap = {k: w for k, w in by_key.items() if w}

    @classmethod
    def for_catalog(cls, catalog) -> "Romanizer":
        """Native-script catalog names map to an English alias the parser indexes."""
        phrases: Dict[str, str] = {}
        known: List[str] = []
        for it in catalog.items.values():
            latin = [a for a in it.aliases if a.isascii()]
            known.extend(latin)
            if not latin:
                continue
            for name in [it.name_hi, *it.aliases]:
                words = _HYPHEN.sub(" ", name or "").split()        # पारले-जी -> पारले जी
                deva = [t for t in words if _DEVA_WORD.fullmatch(t)]
                if deva:
                    phrases.setdefault(" ".join(deva), latin[0])
                if len(deva) >= 3:                     # "पारले जी बिस्किट" is said "पारले जी"
                    phrases.setdefault(" ".join(deva[:2]), latin[0])
        return cls(phrases, known)

    def snap(self, word: str) -> str:
        if len(word) < 2 or word in self.known:
            return word
        return self._snap.get(loose(word), word)

    def __call__(self, text: str) -> str:
        if not text or not _DEVA_WORD.search(text):
            return text
        t = _HYPHEN.sub(" ", _nfc(text).translate(_DIGITS).translate(_PUNCT))
        if self._phrase_re:
            t = self._phrase_re.sub(lambda m: self._table[m.group(1)], t)
        return _DEVA_WORD.sub(lambda m: self.snap(romanize_word(m.group(0))), t)
