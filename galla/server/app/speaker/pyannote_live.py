"""Live speaker turns from pyannoteAI's streaming API (/v1/live, model Live-1).

pyannote hears the whole stream, so it keeps one anonymous label per voice (SPEAKER_00,
SPEAKER_01, ...) for the whole session, even across short lines. Galla's own speech
detector still cuts the lines; each line gets the pyannote speaker it overlaps most.

Live-1 can't match voiceprints, so every line of 1 s or more is also checked with the local
CAM++ voiceprint ("fingerprint"):
- the shopkeeper is whoever matches the enrolled shopkeeper, whatever pyannote's label says;
- each customer keeps CAM++ prints of their own lines, so a customer pyannote lumped in with
  someone else is split off, and a customer pyannote gave a fresh label keeps their cart.
Short lines (under 1 s) carry too little voice to fingerprint and follow pyannote's label.
"""
import asyncio
import json
import logging
from dataclasses import dataclass
from typing import Awaitable, Callable, Dict, List, Optional, Tuple

import httpx
import numpy as np

from .gallery import SHOP, Decision, Thresholds, unit
from .models import SAMPLE_RATE

log = logging.getLogger("galla.pyannote")

API = "https://api.pyannote.ai/v1"
CHUNK = 1600                 # the API takes exactly 100 ms of 16 kHz float32 per message
HEARTBEAT_MS = 200           # how often pyannote reports how far it has listened
KEEP_TURNS_S = 120.0         # forget turns older than this
# CAM++ score a line needs before it overrules pyannote and joins another customer. Higher
# than the usual match bar on purpose: in testing, two different male voices scored up to
# 0.62 against each other, while a person's own lines never scored under 0.64. Merging two
# customers' items into one bill is worse than giving one customer a second cart.
VOICE_SURE = 0.70


@dataclass
class Turn:
    speaker: str
    start: float
    end: Optional[float] = None      # None while the speaker is still talking


class Timeline:
    """Speaker turns in stream time (seconds of audio sent to pyannote)."""

    def __init__(self) -> None:
        self.turns: List[Turn] = []
        self.progress = 0.0          # pyannote has decided everything up to here

    def started(self, speaker: str, t: float) -> None:
        self.turns.append(Turn(speaker, t))
        self.heard(t)

    def ended(self, speaker: str, t: float) -> None:
        for turn in reversed(self.turns):
            if turn.speaker == speaker and turn.end is None:
                turn.end = t
                break
        self.heard(t)

    def add(self, speaker: str, start: float, end: float) -> None:
        """A finished stretch of one speaker (e.g. one word from Speechmatics)."""
        self.turns.append(Turn(speaker, start, end))
        self.heard(end)

    def heard(self, t: float) -> None:
        self.progress = max(self.progress, t)
        old = self.progress - KEEP_TURNS_S
        if self.turns and self.turns[0].end is not None and self.turns[0].end < old:
            self.turns = [x for x in self.turns if x.end is None or x.end >= old]

    def pieces(self, a: float, b: float, min_s: float = 0.4) -> List[Tuple[str, float, float]]:
        """[a, b] cut wherever the speaker changes: (speaker, start, end) pieces that cover
        all of it. A run shorter than `min_s` (often one mislabelled word) joins the run
        before it. Overlapping talk is cut where the second speaker starts."""
        items = []
        for turn in self.turns:
            end = turn.end if turn.end is not None else self.progress
            x, y = max(a, turn.start), min(b, end)
            if y > x:
                items.append((x, y, turn.speaker))
        runs: List[List] = []
        for x, y, spk in sorted(items):
            if runs and runs[-1][0] == spk:
                runs[-1][2] = max(runs[-1][2], y)
            else:
                runs.append([spk, x, y])
        merged: List[List] = []
        for r in runs:
            if merged and (r[2] - r[1] < min_s or merged[-1][0] == r[0]):
                merged[-1][2] = max(merged[-1][2], r[2])      # too short: same speaker
            else:
                merged.append(r)
        if len(merged) > 1 and merged[0][2] - merged[0][1] < min_s:
            merged[1][1] = merged[0][1]                         # a short first run joins the next
            merged.pop(0)
        if not merged:
            return []
        out = []
        for i, (spk, x, y) in enumerate(merged):
            start = a if i == 0 else out[-1][2]
            if i == len(merged) - 1:
                end = b
            else:
                nxt = merged[i + 1][1]
                end = (y + nxt) / 2 if nxt >= y else nxt   # mid-gap, or where talk overlaps
            out.append((spk, start, max(start, end)))
        return out

    def speaker_at(self, a: float, b: float) -> Optional[str]:
        """Who talks most inside [a, b], if they cover at least a quarter of it."""
        overlap: Dict[str, float] = {}
        for turn in self.turns:
            end = turn.end if turn.end is not None else self.progress
            o = min(b, end) - max(a, turn.start)
            if o > 0:
                overlap[turn.speaker] = overlap.get(turn.speaker, 0.0) + o
        if not overlap:
            return None
        speaker, o = max(overlap.items(), key=lambda kv: kv[1])
        return speaker if o >= 0.25 * max(b - a, 1e-6) else None


class SpeakerMap:
    """Ties a live diarizer's labels (pyannote's SPEAKER_00, Speechmatics' S1 ...) to
    Galla's speakers for one stream. `shop_label` is a label the diarizer itself gives the
    enrolled shopkeeper (Speechmatics' SHOPKEEPER), if it has one."""

    def __init__(self, t: Thresholds, shop_enrolled: bool, tag: str, name: str = "pyannote",
                 shop_label: Optional[str] = None) -> None:
        self.t = t
        self.name = name
        self.shop_label = shop_label
        self.shop_enrolled = shop_enrolled
        self.tag = tag
        # A voice is the shopkeeper when its lines average a full match. (A lower bar let a
        # customer's first line, at 0.445, take the shopkeeper's place in testing.)
        self.shop_bar = t.match
        # pyannote Live sometimes reuses one label for two voices (in testing, the
        # shopkeeper's label later went to a customer whose lines scored 0.36-0.37 against
        # the shopkeeper). So on a line of 1 s or more the voiceprint decides: below the
        # midpoint between "new voice" and "match" it is not the shopkeeper, whatever the
        # label says. Real shopkeeper lines scored 0.69-0.87.
        self.not_shop_bar = (t.new + t.match) / 2
        self.shop_scores: Dict[str, List[float]] = {}
        # Customers are "voices": a pyannote label, or a voice CAM++ split off a label
        # ("SPEAKER_01/1"). Each keeps the CAM++ prints of its own lines of 1 s or more.
        self.numbers: Dict[str, int] = {}                # voice -> customer number
        self.prints: Dict[str, List[np.ndarray]] = {}    # voice -> recent CAM++ prints
        self.alias: Dict[str, str] = {}                  # pyannote label -> the voice it means now
        self.splits: Dict[str, int] = {}                 # label -> voices split off it
        self._last: Optional[Tuple[Decision, float]] = None

    def _shop_label(self) -> Optional[Tuple[str, float]]:
        best = None
        for label, xs in self.shop_scores.items():
            m = float(np.mean(xs[-8:]))
            if m >= self.shop_bar and (best is None or m > best[1]):
                best = (label, m)
        return best

    def _sounds_like_shop(self, score: Optional[float], duration: float) -> bool:
        t = self.t
        return score is not None and score >= (
            t.match if duration >= t.min_reliable_s else t.short_match)

    def _clearly_not_shop(self, score: Optional[float], duration: float) -> bool:
        return (score is not None and duration >= self.t.min_reliable_s
                and score < self.not_shop_bar)

    def _voice_score(self, voice: str, e: np.ndarray) -> float:
        """How much a line sounds like a customer voice (as in the gallery: the average of
        the centroid score and the mean of the 3 closest past lines)."""
        xs = self.prints[voice]
        cent = unit(np.mean(xs, axis=0))
        sims = sorted((float(x @ e) for x in xs), reverse=True)[:3]
        return 0.5 * float(cent @ e) + 0.5 * sum(sims) / len(sims)

    def _voice_scores(self, e: Optional[np.ndarray], scores: dict) -> Dict[str, float]:
        if e is None:
            return {}
        vs = {v: self._voice_score(v, e) for v in self.prints}
        for v, x in sorted(vs.items(), key=lambda kv: -kv[1])[:2]:     # shown on hover
            scores[f"live-{self.tag}-{self.numbers[v]}"] = x
        return vs

    def _split(self, label: str) -> str:
        n = self.splits[label] = self.splits.get(label, 0) + 1
        return f"{label}/{n}"

    def _customer(self, voice: str, e: Optional[np.ndarray], scores: dict, start: float,
                  end: float, reason: Optional[str] = None, score: Optional[float] = None
                  ) -> Decision:
        n = self.numbers.setdefault(voice, len(self.numbers) + 1)
        if e is not None and end - start >= self.t.min_reliable_s:     # learn from clear lines
            self.prints.setdefault(voice, []).append(e)
            del self.prints[voice][:-self.t.max_exemplars]
        return Decision("customer", f"live-{self.tag}-{n}", reason or self.name,
                        score if score is not None else 0.0, scores, start, end,
                        f"Customer {n}")

    def _closest_customer(self, e: Optional[np.ndarray],
                          scores: dict) -> Optional[Tuple[str, float]]:
        vs = self._voice_scores(e, scores)
        best = max(vs.items(), key=lambda kv: kv[1]) if vs else None
        return best if best and best[1] >= VOICE_SURE else None

    def _pick_customer(self, label: str, e: Optional[np.ndarray], scores: dict,
                       start: float, end: float) -> Decision:
        """A line under a customer label. pyannote's label decides, unless CAM++ clearly
        hears another voice on a line of 1 s or more."""
        duration = end - start
        voice = self.alias.get(label, label)
        if e is None or duration < self.t.min_reliable_s:
            return self._customer(voice, e, scores, start, end)
        vs = self._voice_scores(e, scores)
        own = vs.get(voice)
        others = [(v, x) for v, x in vs.items() if v != voice]
        best = max(others, key=lambda kv: kv[1]) if others else None
        reason, score = self.name, own
        if best and best[1] >= VOICE_SURE and (own is None or best[1] - own >= self.t.margin):
            # sounds like a customer we already know: pyannote gave them another label
            voice, score, reason = best[0], best[1], self.name + "+voiceprint"
        elif (own is not None and own < self.t.new and duration >= self.t.min_new_s
              and (best is None or best[1] < self.t.new)):
            # sounds like nobody we know, not even this label's voice: a new customer
            voice, score, reason = self._split(label), None, self.name + "+voiceprint"
        self.alias[label] = voice
        return self._customer(voice, e, scores, start, end, reason, score)

    def decide(self, label: str, shop_score: Optional[float], start: float, end: float,
               e: Optional[np.ndarray] = None) -> Decision:
        """`e` is the line's local voiceprint (unit length), when it was long enough."""
        if shop_score is not None:
            self.shop_scores.setdefault(label, []).append(shop_score)
        scores = {"shop": shop_score} if shop_score is not None else {}
        duration = end - start
        shop = self._shop_label()
        if self.shop_label and label == self.shop_label:      # the diarizer itself knows the shop
            xs = self.shop_scores.get(label, [])
            shop = (label, float(np.mean(xs[-8:])) if xs else 1.0)
        if shop and shop[0] == label:
            if not self._clearly_not_shop(shop_score, duration):
                d = Decision("shop", SHOP, self.name, shop[1], scores, start, end, "Shopkeeper")
            else:
                # pyannote grouped this line with the shopkeeper, but the voiceprint clearly
                # says otherwise: give it to the customer it sounds like, start a new one
                # if it is long enough to be sure, or ask
                near = self._closest_customer(e, scores)
                if near:
                    self.alias[label] = near[0]
                    d = self._customer(near[0], e, scores, start, end, self.name + "+voiceprint",
                                       near[1])
                elif e is not None and duration >= self.t.min_new_s:
                    voice = self.alias[label] = self._split(label)
                    d = self._customer(voice, e, scores, start, end, self.name + "+voiceprint")
                else:
                    d = Decision("unknown", None, "uncertain", 0.0, scores, start, end,
                                 "Unknown")
        elif self._sounds_like_shop(shop_score, duration):
            d = Decision("shop", SHOP, "match", shop_score, scores, start, end, "Shopkeeper")
        elif self.shop_enrolled and label not in self.shop_scores:
            # never heard long enough to compare with the shopkeeper: don't guess yet
            d = Decision("unknown", None, "short", 0.0, scores, start, end, "Unknown")
        else:
            d = self._pick_customer(label, e, scores, start, end)
        if d.role != "unknown":
            self._last = (d, end)
        return d

    def fallback(self, shop_score: Optional[float], start: float, end: float) -> Decision:
        """A line pyannote didn't place (too short, or said before the stream was ready)."""
        scores = {"shop": shop_score} if shop_score is not None else {}
        if shop_score is not None and shop_score >= self.t.match:
            d = Decision("shop", SHOP, "match", shop_score, scores, start, end, "Shopkeeper")
            self._last = (d, end)
            return d
        if self._last and start - self._last[1] <= self.t.continue_gap_s:
            p = self._last[0]
            self._last = (p, end)
            return Decision(p.role, p.key, "continued", p.score, scores, start, end, p.label)
        return Decision("unknown", None, "uncertain", 0.0, scores, start, end, "Unknown")


Connect = Callable[..., Awaitable]
Publish = Callable[[list], Awaitable[None]]


def pieces_in(timeline: Timeline, offset: Optional[int], start_s: float,
              end_s: float) -> List[Tuple[str, float, float]]:
    """Timeline.pieces for a line given in listener seconds (`offset` = listener sample
    where the diarizer's clock starts)."""
    if offset is None:
        return []
    zero = offset / SAMPLE_RATE
    return [(spk, a + zero, b + zero)
            for spk, a, b in timeline.pieces(max(start_s - zero, 0.0), end_s - zero)]


class PyannoteLive:
    """One pyannote stream for one microphone session."""

    name = "pyannote"
    shop_label = None

    def __init__(self, api_key: str, base: str = API,
                 client: Optional[httpx.AsyncClient] = None,
                 connect: Optional[Connect] = None, publish: Optional[Publish] = None) -> None:
        self.api_key = api_key
        self.base = base
        self._client = client or httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=10.0))
        self._connect = connect
        self._publish = publish
        self.timeline = Timeline()
        self.state = "idle"          # idle | connecting | live | failed | closed
        self.error = ""
        self.offset: Optional[int] = None   # listener sample where pyannote's time 0 is
        self._ws = None
        self._pending = np.zeros(0, dtype=np.float32)
        self._task: Optional[asyncio.Task] = None

    @property
    def live(self) -> bool:
        return self.state == "live"

    async def start(self) -> None:
        self.state = "connecting"
        self._task = asyncio.create_task(self._run())

    async def _say(self) -> None:
        if self._publish:
            await self._publish([("diarizer.state", {"name": "pyannote", "state": self.state,
                                                     "error": self.error})])

    async def _run(self) -> None:
        await self._say()
        try:
            r = await self._client.post(f"{self.base}/live", json={
                "heartbeat": {"enabled": True, "interval": HEARTBEAT_MS}},
                headers={"Authorization": f"Bearer {self.api_key}"})
            if r.status_code != 200:
                raise RuntimeError(f"pyannote refused the stream ({r.status_code}): "
                                   f"{r.text[:200]}")
            connect = self._connect
            if connect is None:
                import websockets
                connect = websockets.connect
            self._ws = await connect(r.json()["url"], max_size=None, open_timeout=15)
            self.state = "live"
            await self._say()
            log.info("pyannote stream %s is live", r.json().get("id"))
            async for raw in self._ws:
                self._on_message(raw)
            if self.state == "live":
                self.state = "closed"
        except asyncio.CancelledError:
            self.state = "closed"
            raise
        except Exception as exc:
            if self.state != "closed":
                self.state, self.error = "failed", str(exc)[:300]
                log.warning("pyannote stream failed, using local voiceprints: %s", exc)
        await self._say()

    def _on_message(self, raw) -> None:
        try:
            m = json.loads(raw)
        except (TypeError, ValueError):
            return
        d = m.get("data") or {}
        kind = m.get("type")
        if kind == "diarization_speaker_start":
            self.timeline.started(d["speaker"], float(d["timestamp"]))
        elif kind == "diarization_speaker_end":
            self.timeline.ended(d["speaker"], float(d["timestamp"]))
        elif kind == "heartbeat":
            self.timeline.heard(float(d.get("last_predicted_timestamp", 0.0)))
        elif kind == "error":
            log.warning("pyannote: %s", m.get("message"))

    async def feed(self, x: np.ndarray, at_sample: int) -> None:
        """Send microphone audio (float32, 16 kHz). Audio from before the stream was ready
        is skipped; `offset` remembers where pyannote's clock starts."""
        if not self.live:
            return
        if self.offset is None:
            self.offset = at_sample
        self._pending = np.concatenate([self._pending, x.astype(np.float32, copy=False)])
        while len(self._pending) >= CHUNK:
            chunk, self._pending = self._pending[:CHUNK], self._pending[CHUNK:]
            try:
                await self._ws.send(chunk.astype("<f4").tobytes())
            except Exception as exc:
                self.state, self.error = "failed", f"send failed: {exc}"[:300]
                log.warning("pyannote stream lost: %s", exc)
                await self._say()
                return

    def pieces(self, start_s: float, end_s: float) -> List[Tuple[str, float, float]]:
        """The line cut at speaker changes, in listener seconds (call after speaker_for)."""
        return pieces_in(self.timeline, self.offset, start_s, end_s)

    async def speaker_for(self, start_s: float, end_s: float,
                          timeout: float = 1.5) -> Optional[str]:
        """pyannote's label for a line (times in listener seconds), waiting briefly for
        pyannote to catch up with the end of the line."""
        if not self.live or self.offset is None:
            return None
        zero = self.offset / SAMPLE_RATE
        a, b = start_s - zero, end_s - zero
        if b <= 0.2:
            return None                      # said before pyannote was listening
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        while self.timeline.progress < b and self.live and loop.time() < deadline:
            await asyncio.sleep(0.05)
        return self.timeline.speaker_at(max(a, 0.0), b)

    async def close(self) -> None:
        was_live = self.live
        self.state = "closed"
        if self._ws is not None and was_live:
            try:
                await self._ws.send(json.dumps({"type": "end_of_stream"}))
            except Exception:
                pass
        if self._task:
            try:
                await asyncio.wait_for(self._task, timeout=3)
            except (asyncio.TimeoutError, asyncio.CancelledError, Exception):
                self._task.cancel()
        if self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
        await self._client.aclose()
