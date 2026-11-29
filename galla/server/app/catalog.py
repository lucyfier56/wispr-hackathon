"""Shop catalog: items, prices and the alias index used by the parsers."""
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from rapidfuzz import fuzz, process

from .nlu.normalize import NON_ITEM_WORDS, tokenize

DEFAULT_CATALOG = Path(__file__).resolve().parent.parent / "seed" / "catalog.json"

# Fuzzy scores: >= HIGH is treated as heard correctly, LOW..HIGH is shown as "uncertain".
FUZZY_HIGH = 90
FUZZY_LOW = 80


@dataclass
class Item:
    id: str
    name_en: str
    name_hi: str
    unit: str               # kg | l | pack | pcs | bunch
    price_inr: float        # price per unit
    sold_by: str = "unit"   # unit | weight | amount
    aliases: List[str] = field(default_factory=list)
    pack_qty: Optional[float] = None   # e.g. 0.5 for a 500 ml milk packet
    pack_unit: Optional[str] = None    # "l" or "kg"
    category: str = ""
    keyterms: List[str] = field(default_factory=list)   # spoken words sent to STT as hints

    def to_dict(self) -> dict:
        return asdict(self)


class Catalog:
    def __init__(self, items: List[Item]):
        self.items: Dict[str, Item] = {i.id: i for i in items}
        self.alias_index: Dict[str, str] = {}
        for it in items:
            for alias in [it.name_en, it.name_hi, *it.aliases]:
                key = " ".join(tokenize(alias))
                if key and key not in NON_ITEM_WORDS:
                    self.alias_index.setdefault(key, it.id)
        self.max_ngram = max((len(k.split()) for k in self.alias_index), default=1)
        # Fuzzy matching only on single latin words of 4+ letters, to avoid wild guesses.
        self._fuzzy_keys = [k for k in self.alias_index
                            if " " not in k and len(k) >= 4 and k.isascii()]

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "Catalog":
        data = json.loads(Path(path or DEFAULT_CATALOG).read_text(encoding="utf-8"))
        return cls([Item(**row) for row in data["items"]])

    def get(self, item_id: Optional[str]) -> Optional[Item]:
        return self.items.get(item_id) if item_id else None

    def lookup_exact(self, phrase: str) -> Optional[str]:
        return self.alias_index.get(phrase)

    def lookup_fuzzy(self, word: str) -> Optional[Tuple[str, float]]:
        if len(word) < 4 or not word.isascii() or not self._fuzzy_keys:
            return None
        hit = process.extractOne(word, self._fuzzy_keys, scorer=fuzz.ratio,
                                 score_cutoff=FUZZY_LOW)
        if not hit:
            return None
        key, score, _ = hit
        return self.alias_index[key], float(score)

    def to_list(self) -> List[dict]:
        return [i.to_dict() for i in self.items.values()]
