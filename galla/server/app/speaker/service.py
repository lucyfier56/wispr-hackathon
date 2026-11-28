"""The speaker layer: models, the voice gallery, the shopkeeper's saved voiceprint, and the
live listener that turns microphone audio into (speaker, text) for the cart pipeline."""
import asyncio
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Awaitable, Callable, Iterable, List, Optional, Tuple

import numpy as np

from .gallery import SHOP, Decision, Gallery, Thresholds, unit
from .models import SAMPLE_RATE, Segment, VoiceModels, pcm16_to_float
from .pyannote_live import SpeakerMap

log = logging.getLogger("galla.voice")

Event = Tuple[str, dict]
Publish = Callable[[Iterable[Event]], Awaitable[None]]

ENROLL_MIN_SPEECH_S = 8.0
ENROLL_PIECE_S = 3.0
ENROLL_WARN_CONSISTENCY = 0.5


def split_pieces(seg: Segment, piece_s: Optional[float] = None, min_s: float = 1.0):
    """Cut a long clip into pieces of about `piece_s` seconds (last one at least `min_s`)."""
    step = int((piece_s or ENROLL_PIECE_S) * SAMPLE_RATE)
    n, low = len(seg.samples), int(min_s * SAMPLE_RATE)
    for i in range(0, n, step):
        part = seg.samples[i:i + step]
        if len(part) >= low:
            yield part


class VoiceService:
    def __init__(self, model_dir: str, data_dir: str,
                 thresholds: Optional[Thresholds] = None) -> None:
        self.models, self.error = VoiceModels.load(model_dir)
        self.gallery = Gallery(thresholds)
        self.path = Path(data_dir) / "voiceprints.npz"
        self.listening = False
        self._pool: Optional[ThreadPoolExecutor] = None
        self.shop_quality: Optional[dict] = None
        if self.models:
            self._load_shop()
            log.info("voiceprints ready (dim %d); shopkeeper %s", self.models.dim,
                     "enrolled" if self.gallery.shop else "not enrolled")
        else:
            log.warning("voiceprints unavailable: %s", self.error)

    @property
    def ready(self) -> bool:
        return self.models is not None

    @property
    def t(self) -> Thresholds:
        return self.gallery.t

    def status(self) -> dict:
        shop = self.gallery.shop
        return {
            "ready": self.ready,
            "error": self.error,
            "shop_enrolled": shop is not None,
            "shop_seconds": round(shop.seconds, 1) if shop else 0,
            "shop_quality": self.shop_quality,
            "customers": len(self.gallery.customers()),
            "listening": self.listening,
            "thresholds": {"match": self.t.match, "new": self.t.new},
        }

    def voices(self) -> List[dict]:
        return [v.to_dict() for v in self.gallery.voices.values()]

    # ------------------------------------------------------------------ offline helpers
    def segments(self, samples: np.ndarray) -> List[Segment]:
        seg = self.models.segmenter(self.t.vad_threshold, max_speech_s=self.t.max_line_s)
        return seg.feed(samples) + seg.flush()

    def embed(self, samples: np.ndarray) -> np.ndarray:
        return self.models.embed(samples)

    async def embed_async(self, samples: np.ndarray) -> np.ndarray:
        """Voiceprint off the event loop, on a thread of its own: the shared default pool also
        resolves host names, and a slow network there must not hold up speaker labels."""
        if self._pool is None:
            self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="voiceprint")
        return await asyncio.get_running_loop().run_in_executor(self._pool, self.embed, samples)

    # ------------------------------------------------------------------ enrolment
    def enroll(self, samples: np.ndarray, at: Optional[float] = None) -> dict:
        """Learn the shopkeeper's voice from 30-60 s of them talking alone."""
        at = time.time() if at is None else at
        segs = self.segments(samples)
        speech = sum(s.duration for s in segs)
        pieces = [p for s in segs for p in split_pieces(s)]
        if speech < ENROLL_MIN_SPEECH_S or len(pieces) < 3:
            raise ValueError(f"Only {speech:.0f} s of speech was heard. Talk for at least "
                             f"30 seconds, close to the laptop.")
        embs = [self.embed(p) for p in pieces]
        centroid = np.mean(embs, axis=0)
        centroid /= np.linalg.norm(centroid)
        sims = [float(e @ centroid) for e in embs]
        quality = {"speech_seconds": round(speech, 1), "pieces": len(pieces),
                   "consistency": round(float(np.mean(sims)), 3),
                   "worst": round(float(min(sims)), 3), "recorded_seconds":
                   round(len(samples) / SAMPLE_RATE, 1)}
        warnings = []
        if speech < 20:
            warnings.append("Less than 20 s of speech. 30-60 s gives a steadier voiceprint.")
        if quality["consistency"] < ENROLL_WARN_CONSISTENCY:
            warnings.append("The voice sounded uneven. Was someone else talking, or is there "
                            "loud noise? Try again in a quieter moment.")
        quality["warnings"] = warnings
        self.gallery.enroll_shop(embs, speech, at)
        self.shop_quality = quality
        self._save_shop()
        return quality

    def forget_shop(self) -> None:
        self.gallery.forget_shop()
        self.shop_quality = None
        if self.path.exists():
            self.path.unlink()

    def _save_shop(self) -> None:
        shop = self.gallery.shop
        if not shop:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        q = self.shop_quality or {}
        np.savez(self.path, exemplars=np.stack(shop.exemplars), seconds=shop.seconds,
                 consistency=q.get("consistency", 0.0), at=shop.first_seen)

    def _load_shop(self) -> None:
        if not self.path.exists():
            return
        try:
            d = np.load(self.path)
            ex = list(d["exemplars"])
            if not ex or len(ex[0]) != self.models.dim:
                log.warning("saved voiceprint does not match the model; ignoring it")
                return
            self.gallery.enroll_shop(ex, float(d["seconds"]), float(d["at"]))
            self.shop_quality = {"speech_seconds": round(float(d["seconds"]), 1),
                                 "pieces": len(ex), "consistency": float(d["consistency"]),
                                 "warnings": []}
        except Exception:
            log.exception("could not read %s", self.path)

    # ------------------------------------------------------------------ test a recording
    def label_recording(self, samples: np.ndarray) -> dict:
        """Label every stretch of speech in a recording, starting from a gallery that knows
        only the shopkeeper. Doesn't touch the live gallery or the carts."""
        g = self.gallery.copy_with_shop_only()
        out = []
        for s in self.segments(samples):
            e = self.embed(s.samples) if s.duration >= g.t.min_embed_s else None
            out.append(g.decide(e, s.start, s.end).to_dict())
        speakers = {}
        for d in out:
            name = d["label"]
            speakers.setdefault(name, {"label": name, "key": d["key"], "clips": 0, "seconds": 0.0})
            speakers[name]["clips"] += 1
            speakers[name]["seconds"] = round(speakers[name]["seconds"] + d["duration"], 1)
        return {"duration": round(len(samples) / SAMPLE_RATE, 2), "segments": out,
                "speakers": list(speakers.values()), "shop_enrolled": g.shop is not None}


class LiveListener:
    """One microphone stream. Feed it 16 kHz 16-bit PCM; it publishes `speaker.segment` as
    soon as each clip is labelled, then (with a speech-to-text provider) the text goes
    through the normal cart pipeline as that speaker.

    Labels come from the local voiceprints, or with `diarizer` (pyannoteAI live) from
    pyannote's speaker turns, with the local voiceprint only naming the shopkeeper.

    With `recorder` (BENCH_RECORD=1) the audio, every clip and every decision are also saved
    for the test bench (`app.bench`)."""

    PAD_BEFORE_S = 0.2
    PAD_AFTER_S = 0.1
    PIECE_PAD_S = 0.05       # padding where a line was split between two speakers
    KEEP_S = 30.0

    def __init__(self, voices: VoiceService, galla, publish: Publish, stt=None,
                 clock: Callable[[], float] = time.time,
                 diarizer=None, recorder=None, split_speakers: bool = True) -> None:
        self.voices = voices
        self.recorder = recorder
        self.galla = galla
        self.publish = publish
        self.stt = stt
        self.clock = clock
        self.diarizer = diarizer
        self.split_speakers = split_speakers
        self.map = SpeakerMap(voices.t, voices.gallery.shop is not None,
                              tag=f"{int(clock()) % 100000:05d}",
                              name=getattr(diarizer, "name", "pyannote"),
                              shop_label=getattr(diarizer, "shop_label", None))
        self._decide_q: "asyncio.Queue" = asyncio.Queue()
        self._decider = asyncio.create_task(self._decide_loop()) if diarizer else None
        self.seg = voices.models.segmenter(voices.t.vad_threshold,
                                           max_speech_s=voices.t.max_line_s)
        self.t0: Optional[float] = None
        self.fed = 0                      # samples received so far
        self._buf = np.zeros(0, dtype=np.float32)
        self._buf_start = 0               # sample index of _buf[0]
        self._speaking = False
        self._seq = 0
        self._queue: "asyncio.Queue" = asyncio.Queue()
        self._worker = asyncio.create_task(self._work()) if stt else None

    async def feed(self, data: bytes) -> None:
        x = pcm16_to_float(data)
        if not len(x):
            return
        if self.t0 is None:
            self.t0 = self.clock() - len(x) / SAMPLE_RATE
        if self.recorder:
            self.recorder.audio(x)
        at = self.fed
        self._remember(x)
        if self.diarizer:
            await self.diarizer.feed(x, at)
        segs = self.seg.feed(x)
        speaking = self.seg.speaking
        if speaking != self._speaking:
            self._speaking = speaking
            await self.publish([("mic.activity", {"speaking": speaking})])
        for s in segs:
            await self._handle(s)

    async def close(self) -> None:
        for s in self.seg.flush():
            await self._handle(s)
        if self._decider:
            await self._decide_q.put(None)
            try:
                await asyncio.wait_for(self._decider, timeout=10)
            except asyncio.TimeoutError:
                self._decider.cancel()
        if self.diarizer:
            await self.diarizer.close()
        if self._worker:
            await self._queue.put(None)
            try:
                await asyncio.wait_for(self._worker, timeout=20)
            except asyncio.TimeoutError:
                self._worker.cancel()
        if self.recorder:
            self.recorder.close()

    # ------------------------------------------------------------------ internals
    def _remember(self, x: np.ndarray) -> None:
        self._buf = np.concatenate([self._buf, x])
        self.fed += len(x)
        extra = len(self._buf) - int(self.KEEP_S * SAMPLE_RATE)
        if extra > 0:
            self._buf = self._buf[extra:]
            self._buf_start += extra

    def _padded(self, s: Segment, before: Optional[float] = None,
                after: Optional[float] = None) -> Tuple[np.ndarray, float]:
        """The clip with a little audio either side, and how many seconds come before it."""
        before = self.PAD_BEFORE_S if before is None else before
        after = self.PAD_AFTER_S if after is None else after
        a = int((s.start - before) * SAMPLE_RATE) - self._buf_start
        b = int((s.end + after) * SAMPLE_RATE) - self._buf_start
        a, b = max(0, a), min(len(self._buf), b)
        if b - a < len(s.samples):
            return s.samples, 0.0
        return self._buf[a:b].copy(), max(0.0, s.start - (a + self._buf_start) / SAMPLE_RATE)

    def _start_stt(self, samples: np.ndarray) -> Optional[asyncio.Task]:
        if not self.stt:
            return None
        task = asyncio.create_task(self._timed_stt(samples))
        task.add_done_callback(lambda t: t.cancelled() or t.exception())   # never "unretrieved"
        return task

    async def _timed_stt(self, samples: np.ndarray):
        t0 = time.perf_counter()
        text, lang = await self.stt.transcribe(samples)
        return text, lang, (time.perf_counter() - t0) * 1000

    async def _handle(self, s: Segment) -> None:
        cut_at = time.perf_counter()
        t = self.voices.t
        e = (await self.voices.embed_async(s.samples)
             if s.duration >= t.min_embed_s else None)
        if self._decider:
            # The live diarizer needs a moment for its label. Start transcribing now: most
            # lines are one speaker, so the text is ready when the label is.
            samples, lead = self._padded(s)
            task = self._start_stt(samples)
            await self._decide_q.put((s, e, cut_at, samples, lead, task))
            return
        start = (self.t0 or self.clock()) + s.start
        await self._emit(s, self.voices.gallery.decide(e, start, start + s.duration),
                         cut_at=cut_at)

    async def _split(self, s: Segment, e) -> List[tuple]:
        """The line cut where the diarizer heard the speaker change: [(piece, voiceprint,
        (pad before, pad after))]. One item when one person spoke."""
        cuts = self.diarizer.pieces(s.start, s.end)
        if len(cuts) < 2:
            return [(s, e, None)]
        out = []
        for i, (_, a, b) in enumerate(cuts):
            i0 = max(0, int(round((a - s.start) * SAMPLE_RATE)))
            i1 = min(len(s.samples), int(round((b - s.start) * SAMPLE_RATE)))
            piece = Segment(s.start + i0 / SAMPLE_RATE, s.samples[i0:i1])
            if piece.duration < 0.15:
                continue
            pe = (await self.voices.embed_async(piece.samples)
                  if piece.duration >= self.voices.t.min_embed_s else None)
            pads = (self.PAD_BEFORE_S if i == 0 else self.PIECE_PAD_S,
                    self.PAD_AFTER_S if i == len(cuts) - 1 else self.PIECE_PAD_S)
            out.append((piece, pe, pads))
        if len(out) > 1:
            log.info("split a %.1f s line between %d speakers", s.duration, len(out))
        return out if len(out) > 1 else [(s, e, None)]

    async def _decide_loop(self) -> None:
        """Label clips in order with the live diarizer's speaker turns, splitting a line in
        which the speaker changed so each person's words go to their own cart."""
        while True:
            item = await self._decide_q.get()
            if item is None:
                return
            s, e, cut_at, samples, lead, task = item
            parts = [(s, e, None)]
            waited = False
            if self.split_speakers and self.diarizer.live:
                try:
                    await self.diarizer.speaker_for(s.start, s.end)    # wait for its turns once
                    waited = True
                    parts = await self._split(s, e)
                except Exception:
                    log.exception("could not split the line by speaker")
            if len(parts) > 1 and task:
                task.cancel()                  # transcribe each speaker's piece instead
                task = None
            for piece, pe, pads in parts:
                start = (self.t0 or self.clock()) + piece.start
                end = start + piece.duration
                label = None
                try:
                    d, label = await self._pyannote_decision(piece, pe, start, end,
                                                             wait=not waited)
                except Exception:
                    log.exception("live speaker labelling failed; using the local voiceprint")
                    d = self.voices.gallery.decide(pe, start, end)
                wait = (time.perf_counter() - cut_at) * 1000
                if len(parts) == 1:
                    await self._emit(piece, d, label, wait, cut_at, samples, lead, task)
                else:
                    await self._emit(piece, d, label, wait, cut_at, pads=pads)

    async def _pyannote_decision(self, s: Segment, e, start: float, end: float,
                                 wait: bool = True) -> Tuple[Decision, Optional[str]]:
        """The decision, and the diarizer's own label for the clip (None if it had none)."""
        if not self.diarizer.live:
            return self.voices.gallery.decide(e, start, end), None   # connecting, or failed
        shop = self.voices.gallery.shop
        e = unit(e) if e is not None else None
        shop_score = shop.score(e) if (shop is not None and e is not None) else None
        label = (await self.diarizer.speaker_for(s.start, s.end) if wait
                 else await self.diarizer.speaker_for(s.start, s.end, timeout=0))
        if label is None:
            return self.map.fallback(shop_score, start, end), None
        return self.map.decide(label, shop_score, start, end, e), label

    async def _emit(self, s: Segment, d: Decision, diarizer_label: Optional[str] = None,
                    label_wait_ms: Optional[float] = None, cut_at: Optional[float] = None,
                    samples: Optional[np.ndarray] = None, lead: float = 0.0,
                    task: Optional[asyncio.Task] = None, pads=None) -> None:
        self._seq += 1
        info = {"id": self._seq, **d.to_dict(), "color": self._color(d),
                "transcribing": self.stt is not None}
        await self.publish([("speaker.segment", info)])
        if samples is None:
            samples, lead = self._padded(s, *(pads or (None, None)))
        if self.recorder:
            try:
                self.recorder.line(info["id"], s.start, samples, lead, info, diarizer_label,
                                   label_wait_ms)
            except Exception:
                log.exception("could not save the clip for the test bench")
        if self.stt:
            await self._queue.put((info["id"], d, task or self._start_stt(samples), cut_at))

    def _color(self, d: Decision) -> Optional[str]:
        if d.role != "customer" or not d.key:
            return None
        cart = self.galla.engine.cart_for_key(d.key)
        return cart.color if cart else None

    async def _work(self) -> None:
        """Hand transcripts to the carts in the order the lines were spoken (the requests
        themselves run in parallel)."""
        while True:
            item = await self._queue.get()
            if item is None:
                return
            seg_id, d, task, cut_at = item
            after = (lambda: (time.perf_counter() - cut_at) * 1000 if cut_at else None)
            try:
                text, lang, ms = await task
            except Exception as exc:
                log.warning("speech-to-text failed: %s", exc)
                if self.recorder:
                    self.recorder.text(seg_id, "", None, 0, error=str(exc)[:300],
                                       after_ms=after())
                await self.publish([("stt.error", {"segment_id": seg_id,
                                                   "status": getattr(exc, "status", 0),
                                                   "detail": str(exc)[:300]})])
                continue
            if self.recorder:
                self.recorder.text(seg_id, text, lang, ms, after_ms=after())
            await self.publish([("speaker.text", {"segment_id": seg_id, "text": text,
                                                  "lang": lang})])
            if text:
                try:
                    events = await self.galla.process_utterance_async(d.role, text, d.key, lang,
                                                                      at=d.end)
                except Exception:
                    log.exception("pipeline failed on %r", text)
                    continue
                await self.publish(events)
