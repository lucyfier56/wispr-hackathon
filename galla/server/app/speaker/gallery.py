"""Who is speaking: compare a clip's voiceprint with the shopkeeper and recent customers.

Pure numpy, no model code, so the rules can be unit-tested with made-up vectors.

A voiceprint is a unit-length vector; two clips of the same voice have a high cosine
score. Scores below are for the CAM++ model and clips of 1 s or more:
same voice roughly 0.45-0.8, different voices roughly 0.0-0.4. Short clips are noisier,
so they need a stronger match and can never start a new customer.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

SHOP = "shop"


@dataclass
class Thresholds:
    match: float = 0.50          # same voice at or above this (clips of 1 s or more)
    new: float = 0.35            # a new voice when every score is below this
    short_match: float = 0.60    # clips of 0.5-1 s need a stronger match...
    margin: float = 0.08         # ...and the best voice must beat the runner-up by this much
    min_embed_s: float = 0.5     # shorter clips are not fingerprinted at all
    min_reliable_s: float = 1.0  # below this a clip is "short"
    min_new_s: float = 1.2       # a new customer needs at least this much speech
    continue_gap_s: float = 0.8  # a clip starting this soon after the last one may continue it
    customer_ttl_s: float = 20 * 60   # forget customers not heard for this long
    max_customers: int = 8
    max_exemplars: int = 12
    vad_threshold: float = 0.4   # speech detector (after auto-gain); lower hears quieter speech
    max_line_s: float = 8.0      # a longer stretch of speech is cut (at the likeliest pause)


@dataclass
class Voice:
    key: str            # "shop" or "voice-3"
    role: str           # "shop" | "customer"
    number: int         # customer number (0 for the shopkeeper)
    exemplars: List[np.ndarray]
    centroid: np.ndarray
    first_seen: float
    last_seen: float
    clips: int = 0
    seconds: float = 0.0
    fixed: int = 1      # leading exemplars that are never dropped (first clip / enrolment)

    def score(self, e: np.ndarray) -> float:
        """Average of the centroid score and the mean of the 3 closest exemplars."""
        cent = float(self.centroid @ e)
        sims = sorted((float(x @ e) for x in self.exemplars), reverse=True)[:3]
        return 0.5 * cent + 0.5 * (sum(sims) / len(sims))

    def learn(self, e: np.ndarray, cap: int) -> None:
        self.exemplars.append(e)
        if len(self.exemplars) > cap:
            del self.exemplars[self.fixed]          # drop the oldest learned clip
        self.centroid = unit(np.mean(self.exemplars, axis=0))

    @property
    def label(self) -> str:
        return "Shopkeeper" if self.role == "shop" else f"Customer {self.number}"

    def to_dict(self) -> dict:
        return {"key": self.key, "role": self.role, "label": self.label, "clips": self.clips,
                "seconds": round(self.seconds, 1), "first_seen": self.first_seen,
                "last_seen": self.last_seen, "exemplars": len(self.exemplars)}


@dataclass
class Decision:
    role: str                  # "shop" | "customer" | "unknown"
    key: Optional[str]         # "shop", "voice-3", or None when unsure
    reason: str                # match | new | continued | short | uncertain | ambiguous | silent
    score: float = 0.0         # score of the chosen voice (or the best score when unsure)
    scores: Dict[str, float] = field(default_factory=dict)
    start: float = 0.0
    end: float = 0.0
    label: str = "Unknown"

    @property
    def duration(self) -> float:
        return self.end - self.start

    def to_dict(self) -> dict:
        top = sorted(self.scores.items(), key=lambda kv: kv[1], reverse=True)[:3]
        return {"role": self.role, "key": self.key, "label": self.label, "reason": self.reason,
                "score": round(self.score, 3), "start": round(self.start, 3),
                "end": round(self.end, 3), "duration": round(self.duration, 2),
                "scores": {k: round(v, 3) for k, v in top}}


def unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32).reshape(-1)
    n = float(np.linalg.norm(v))
    return v / n if n > 0 else v


class Gallery:
    """The voices heard so far: the enrolled shopkeeper plus recent customers."""

    def __init__(self, thresholds: Optional[Thresholds] = None) -> None:
        self.t = thresholds or Thresholds()
        self.voices: Dict[str, Voice] = {}
        self._next = 1
        self._last: Optional[Tuple[str, float]] = None   # (key, end time) of the last decided clip

    # ------------------------------------------------------------------ setup
    def enroll_shop(self, embeddings: List[np.ndarray], seconds: float = 0.0,
                    at: float = 0.0) -> Voice:
        ex = [unit(e) for e in embeddings]
        if not ex:
            raise ValueError("no voiceprints to enroll")
        v = Voice(SHOP, "shop", 0, ex, unit(np.mean(ex, axis=0)), at, at, clips=len(ex),
                  seconds=seconds, fixed=len(ex))
        self.voices[SHOP] = v
        return v

    def forget_shop(self) -> None:
        self.voices.pop(SHOP, None)

    @property
    def shop(self) -> Optional[Voice]:
        return self.voices.get(SHOP)

    def reset_customers(self) -> None:
        self.voices = {k: v for k, v in self.voices.items() if v.role == "shop"}
        self._next = 1
        self._last = None

    def customers(self) -> List[Voice]:
        return [v for v in self.voices.values() if v.role == "customer"]

    def copy_with_shop_only(self) -> "Gallery":
        g = Gallery(self.t)
        if self.shop:
            s = self.shop
            g.voices[SHOP] = Voice(SHOP, "shop", 0, list(s.exemplars), s.centroid.copy(),
                                   s.first_seen, s.last_seen, s.clips, s.seconds, s.fixed)
        return g

    # ------------------------------------------------------------------ deciding
    def decide(self, e: Optional[np.ndarray], start: float, end: float) -> Decision:
        """Label one clip. `e` is its voiceprint, or None when the clip was too short."""
        t = self.t
        self._expire(end)
        duration = end - start
        if e is None or duration < t.min_embed_s:
            return self._continue_or_unknown(None, start, end, "short")

        e = unit(e)
        scores = {k: v.score(e) for k, v in self.voices.items()}
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        best_key, best = ranked[0] if ranked else (None, -1.0)
        second = ranked[1][1] if len(ranked) > 1 else -1.0
        reliable = duration >= t.min_reliable_s
        need = t.match if reliable else t.short_match

        if best_key is not None and best >= need:
            if best - second >= t.margin:
                return self._take(best_key, e, scores, best, start, end, "match", learn=reliable)
            # two voices match about equally: keep the conversation going if one of them
            # was just speaking, otherwise ask
            close = [k for k, s in ranked if best - s < t.margin]
            if self._last and self._last[0] in close and start - self._last[1] <= t.continue_gap_s:
                k = self._last[0]
                return self._take(k, e, scores, scores[k], start, end, "continued", learn=False)
            return self._unknown(start, end, "ambiguous", best, scores)

        if best < t.new and duration >= t.min_new_s:
            return self._new_customer(e, scores, start, end)

        # in between, or a new-sounding voice too short to start a customer on
        too_short = not reliable or (best < t.new and duration < t.min_new_s)
        return self._continue_or_unknown(scores, start, end,
                                         "short" if too_short else "uncertain", best)

    # ------------------------------------------------------------------ helpers
    def _continue_or_unknown(self, scores: Optional[Dict[str, float]], start: float, end: float,
                             reason: str, best: float = 0.0) -> Decision:
        """A clip we can't place on its own: if it follows the last speaker closely and doesn't
        sound clearly different, treat it as that speaker carrying on."""
        t = self.t
        if self._last and self._last[0] in self.voices and start - self._last[1] <= t.continue_gap_s:
            k = self._last[0]
            s = scores.get(k) if scores else None
            if s is None or s >= t.new:
                return self._take(k, None, scores or {}, s or 0.0, start, end, "continued",
                                  learn=False)
        return self._unknown(start, end, reason, best, scores or {})

    def _take(self, key: str, e: Optional[np.ndarray], scores: Dict[str, float], score: float,
              start: float, end: float, reason: str, learn: bool) -> Decision:
        v = self.voices[key]
        v.last_seen = end
        v.clips += 1
        v.seconds += end - start
        if learn and e is not None and v.role == "customer":
            v.learn(e, self.t.max_exemplars)
        self._last = (key, end)
        return Decision(v.role, key, reason, score, scores, start, end, v.label)

    def _new_customer(self, e: np.ndarray, scores: Dict[str, float], start: float,
                      end: float) -> Decision:
        customers = self.customers()
        if len(customers) >= self.t.max_customers:
            oldest = min(customers, key=lambda v: v.last_seen)
            del self.voices[oldest.key]
        n = self._next
        self._next += 1
        key = f"voice-{n}"
        self.voices[key] = Voice(key, "customer", n, [e], e.copy(), start, end, clips=1,
                                 seconds=end - start)
        self._last = (key, end)
        best = max(scores.values()) if scores else 0.0
        return Decision("customer", key, "new", best, scores, start, end, f"Customer {n}")

    def _unknown(self, start: float, end: float, reason: str, best: float,
                 scores: Dict[str, float]) -> Decision:
        return Decision("unknown", None, reason, best, scores, start, end, "Unknown")

    def _expire(self, now: float) -> None:
        ttl = self.t.customer_ttl_s
        for k in [k for k, v in self.voices.items()
                  if v.role == "customer" and now - v.last_seen > ttl]:
            del self.voices[k]
