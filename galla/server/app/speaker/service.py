"""The speaker layer: models, the voice gallery, the shopkeeper's saved voiceprint, and the
live listener that turns microphone audio into (speaker, text) for the cart pipeline."""
import asyncio
import logging
import time
from pathlib import Path
from typing import Awaitable, Callable, Iterable, List, Optional, Tuple

import numpy as np

from .gallery import SHOP, Decision, Gallery, Thresholds
from .models import SAMPLE_RATE, Segment, VoiceModels, pcm16_to_float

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
        seg = self.models.segmenter(self.t.vad_threshold)
        return seg.feed(samples) + seg.flush()

    def embed(self, samples: np.ndarray) -> np.ndarray:
        return self.models.embed(samples)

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
    soon as each clip ends, then (with a speech-to-text provider) the text goes through the
    normal cart pipeline as that speaker."""

    PAD_BEFORE_S = 0.2
    PAD_AFTER_S = 0.1
    KEEP_S = 30.0

    def __init__(self, voices: VoiceService, galla, publish: Publish, stt=None,
                 clock: Callable[[], float] = time.time) -> None:
        self.voices = voices
        self.galla = galla
        self.publish = publish
        self.stt = stt
        self.clock = clock
        self.seg = voices.models.segmenter(voices.t.vad_threshold)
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
        self._remember(x)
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
        if self._worker:
            await self._queue.put(None)
            try:
                await asyncio.wait_for(self._worker, timeout=20)
            except asyncio.TimeoutError:
                self._worker.cancel()

    # ------------------------------------------------------------------ internals
    def _remember(self, x: np.ndarray) -> None:
        self._buf = np.concatenate([self._buf, x])
        self.fed += len(x)
        extra = len(self._buf) - int(self.KEEP_S * SAMPLE_RATE)
        if extra > 0:
            self._buf = self._buf[extra:]
            self._buf_start += extra

    def _padded(self, s: Segment) -> np.ndarray:
        a = int((s.start - self.PAD_BEFORE_S) * SAMPLE_RATE) - self._buf_start
        b = int((s.end + self.PAD_AFTER_S) * SAMPLE_RATE) - self._buf_start
        a, b = max(0, a), min(len(self._buf), b)
        return self._buf[a:b].copy() if b - a >= len(s.samples) else s.samples

    async def _handle(self, s: Segment) -> None:
        t = self.voices.t
        e = (await asyncio.to_thread(self.voices.embed, s.samples)
             if s.duration >= t.min_embed_s else None)
        start = (self.t0 or self.clock()) + s.start
        d = self.voices.gallery.decide(e, start, start + s.duration)
        self._seq += 1
        info = {"id": self._seq, **d.to_dict(), "color": self._color(d),
                "transcribing": self.stt is not None}
        await self.publish([("speaker.segment", info)])
        if self.stt:
            await self._queue.put((info["id"], self._padded(s), d))

    def _color(self, d: Decision) -> Optional[str]:
        if d.role != "customer" or not d.key:
            return None
        cart = self.galla.engine.cart_for_key(d.key)
        return cart.color if cart else None

    async def _work(self) -> None:
        """Transcribe clips one at a time, in order, so the carts see speech in order."""
        while True:
            item = await self._queue.get()
            if item is None:
                return
            seg_id, samples, d = item
            try:
                text, lang = await self.stt.transcribe(samples)
            except Exception as exc:
                log.warning("speech-to-text failed: %s", exc)
                await self.publish([("stt.error", {"segment_id": seg_id,
                                                   "status": getattr(exc, "status", 0),
                                                   "detail": str(exc)[:300]})])
                continue
            await self.publish([("speaker.text", {"segment_id": seg_id, "text": text,
                                                  "lang": lang})])
            if text:
                try:
                    events = self.galla.process_utterance(d.role, text, d.key, lang, at=d.end)
                except Exception:
                    log.exception("pipeline failed on %r", text)
                    continue
                await self.publish(events)
