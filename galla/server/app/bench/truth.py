"""truth.csv (who really spoke and what they said) and how Galla is scored against it.

truth.csv columns:
    clip, at_s, dur_s     the clip (clips/<clip>.wav) and where it is in session.wav
    galla_who, galla_heard   what Galla decided live (for reference only)
    who      you fill in: shop | a customer's letter or name (A, B, Priya) |
             - (nobody: noise, TV) | mix (two people at once; not scored for speaker)
    said     you fill in: what was really said, romanized or Devanagari | - for nothing
    note     anything; "from script ... check" marks a line filled in from the script
"""
import csv
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from rapidfuzz import fuzz

from ..nlu.normalize import number_value, tokenize
from ..nlu.romanize import loose

FIELDS = ["clip", "at_s", "dur_s", "galla_who", "galla_heard", "who", "said", "note"]
NOBODY = {"-", "noise", "none", "nobody", "(noise)"}
NOT_SCORED = {"", "?", "mix"}
SCRIPT_MATCH = 70           # how close a transcript must be to a script line to pre-fill it


def clip_name(line: dict) -> str:
    return f"{line['id']:04d}"


def read_truth(folder: Path) -> Dict[str, dict]:
    path = Path(folder) / "truth.csv"
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = {}
        for r in csv.DictReader(f):
            name = (r.get("clip") or "").strip()
            if name:
                rows[name.zfill(4)] = {k: (r.get(k) or "").strip() for k in FIELDS}
        return rows


def write_truth(folder: Path, rows: Dict[str, dict]) -> None:
    path = Path(folder) / "truth.csv"
    tmp = path.with_suffix(".csv.tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for name in sorted(rows):
            w.writerow({k: rows[name].get(k, "") for k in FIELDS})
    tmp.replace(path)


def sync_truth(folder: Path, lines: Sequence[dict]) -> Dict[str, dict]:
    """Add a row for every clip; never touches who / said / note you already wrote."""
    rows = read_truth(folder)
    for line in lines:
        name = clip_name(line)
        row = rows.setdefault(name, {k: "" for k in FIELDS})
        row.update(clip=name, at_s=f"{line['at_s']:.1f}", dur_s=f"{line['dur_s']:.1f}",
                   galla_who=(line.get("who") or {}).get("label") or "",
                   galla_heard=line.get("text") or "")
    write_truth(folder, rows)
    return rows


# --------------------------------------------------------------------------- script
def read_script(path: Path) -> List[Tuple[str, str]]:
    """Lines of `who: what they say`. Blank lines and # comments are skipped."""
    out = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" in line:
            who, said = line.split(":", 1)
            if who.strip() and said.strip():
                out.append((who.strip(), said.strip()))
    return out


def prefill(rows: Dict[str, dict], heard: Dict[str, List[str]],
            script: Sequence[Tuple[str, str]], norm: Callable[[str], str]) -> int:
    """Fill empty who/said from the script line closest to anything heard in that clip.
    Returns how many rows were filled. Each one is marked in `note` for you to check."""
    keys = [norm(said) for _, said in script]
    filled = 0
    for name, row in rows.items():
        if row.get("who") or row.get("said"):
            continue
        best, best_i = 0.0, -1
        for text in heard.get(name, []):
            t = norm(text)
            if not t:
                continue
            for i, k in enumerate(keys):
                s = fuzz.ratio(t, k)
                if s > best:
                    best, best_i = s, i
        if best_i >= 0 and best >= SCRIPT_MATCH:
            row["who"], row["said"] = script[best_i]
            row["note"] = f"from script ({best:.0f}%) - check"
            filled += 1
    return filled


# --------------------------------------------------------------------------- words
def word_keys(text: str, romanize: Callable[[str], str] = lambda t: t,
              catalog=None) -> List[str]:
    """Spelling-tolerant words: romanized, catalog names as their item ("doodh" = "dudh" =
    "milk" = "दूध"), other words as loose keys ("dhaniya" = "dhania"), numbers as digits
    ("do" = "2")."""
    toks = tokenize(romanize(text or ""))
    out, i = [], 0
    while i < len(toks):
        if catalog is not None:
            for n in range(min(catalog.max_ngram, len(toks) - i), 0, -1):
                item = catalog.lookup_exact(" ".join(toks[i:i + n]))
                if item:
                    out.append(f"#{item}")
                    i += n
                    break
            else:
                item = None
            if item:
                continue
        n = number_value(toks[i])
        out.append(f"{n:g}" if n is not None else loose(toks[i]))
        i += 1
    return [w for w in out if w]


def edit_distance(a: Sequence[str], b: Sequence[str]) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


# --------------------------------------------------------------------------- cart actions
def action_keys(actions) -> List[tuple]:
    """What a line does to the carts, without parser bookkeeping (confidence etc.)."""
    out = []
    for a in actions:
        if a.type == "ignore":
            continue
        item = a.item_id or (f"? {a.raw_name}" if a.raw_name else None)
        out.append((a.type, item, tuple(sorted(a.item_ids)), a.qty, a.amount_inr, a.method,
                    (a.customer_name or "").lower() or None, a.kind, a.cart_ref))
    return sorted(out, key=repr)


def describe(keys: Sequence[tuple]) -> str:
    parts = []
    for (typ, item, items, qty, amt, method, name, kind, ref) in keys:
        bits = [typ.replace("_item", "").replace("_", " ")]
        if item:
            bits.append(item)
        if items:
            bits.append("+".join(items))
        if qty is not None:
            bits.append(f"x{qty:g}")
        if amt is not None:
            bits.append(f"₹{amt:g}")
        bits += [x for x in (method, name, kind, ref) if x]
        parts.append(" ".join(bits))
    return "; ".join(parts)


def role_of(who: str) -> str:
    return "shop" if who.lower() in ("shop", "shopkeeper") else "customer"


# --------------------------------------------------------------------------- speakers
def label_score(pairs: Sequence[Tuple[str, Optional[str]]]) -> dict:
    """A diarizer's own labels with no voiceprint help: pairs are (true who, label). Each
    label is matched one-to-one to the person it was used for most (the shopkeeper counts
    as a person), as if it named them."""
    counts: Dict[Tuple[str, str], int] = {}
    for who, label in pairs:
        if label:
            counts[(who.lower(), label)] = counts.get((who.lower(), label), 0) + 1
    mapping: Dict[str, str] = {}
    used = set()
    for (person, label), n in sorted(counts.items(), key=lambda kv: -kv[1]):
        if label not in mapping and person not in used:
            mapping[label] = person
            used.add(person)
    right = role_right = unknown = 0
    wrong: List[int] = []
    for i, (who, label) in enumerate(pairs):
        got = mapping.get(label) if label else None
        unknown += label is None
        if got is not None and role_of(got) == role_of(who):
            role_right += 1
        if got == who.lower():
            right += 1
        else:
            wrong.append(i)
    return {"clips": len(pairs), "right": right, "role_right": role_right,
            "unknown": unknown, "mapping": mapping, "wrong": wrong}


def speaker_score(pairs: Sequence[Tuple[str, str, Optional[str]]]) -> dict:
    """pairs: (true who, Galla role, Galla key) for clips with one real speaker.

    The shopkeeper is right when Galla says shop. Customers are matched one-to-one: each
    true person gets the Galla customer key used most for them (a key can belong to only
    one person), so splitting a person or merging two people both cost clips."""
    counts: Dict[Tuple[str, str], int] = {}
    for who, role, key in pairs:
        if role_of(who) == "customer" and role == "customer" and key:
            counts[(who.lower(), key)] = counts.get((who.lower(), key), 0) + 1
    mapping: Dict[str, str] = {}
    used_people = set()
    for (person, key), n in sorted(counts.items(), key=lambda kv: -kv[1]):
        if key not in mapping and person not in used_people:
            mapping[key] = person
            used_people.add(person)
    right = role_right = unknown = 0
    wrong: List[int] = []
    for i, (who, role, key) in enumerate(pairs):
        truth = role_of(who)
        if role == "unknown":
            unknown += 1
        if role == truth:
            role_right += 1
        if truth == "shop" and role == "shop":
            right += 1
        elif truth == "customer" and role == "customer" and mapping.get(key) == who.lower():
            right += 1
        else:
            wrong.append(i)
    return {"clips": len(pairs), "right": right, "role_right": role_right,
            "unknown": unknown, "mapping": mapping, "wrong": wrong}
