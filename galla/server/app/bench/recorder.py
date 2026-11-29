"""Save a mic session for the test bench: the audio, every clip and Galla's live decisions.

Only used when BENCH_RECORD=1. Everything else in Galla keeps audio in memory only."""
import json
import logging
import shutil
import time
import wave
from datetime import datetime
from pathlib import Path
from typing import Optional

import numpy as np

from ..ledger import IST
from ..speaker.models import SAMPLE_RATE
from .truth import sync_truth

log = logging.getLogger("galla.bench")


def pcm16(samples: np.ndarray) -> bytes:
    return (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2").tobytes()


def write_wav(path: Path, samples: np.ndarray) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm16(samples))


def new_session_dir(root: str, name: Optional[str] = None) -> Path:
    base = Path(root) / (name or datetime.now(IST).strftime("%Y-%m-%d_%H%M%S"))
    path, n = base, 1
    while path.exists():
        n += 1
        path = base.with_name(f"{base.name}_{n}")
    (path / "clips").mkdir(parents=True)
    return path


class LineRecorder:
    def __init__(self, root: str, meta: Optional[dict] = None, name: Optional[str] = None) -> None:
        self.dir = new_session_dir(root, name)
        self.meta = {**(meta or {}), "started": time.time(), "sample_rate": SAMPLE_RATE}
        self.lines: dict = {}
        self._wav = wave.open(str(self.dir / "session.wav"), "wb")
        self._wav.setnchannels(1)
        self._wav.setsampwidth(2)
        self._wav.setframerate(SAMPLE_RATE)
        self._closed = False
        self._save()
        log.info("saving mic lines for the test bench in %s", self.dir)

    @property
    def name(self) -> str:
        return self.dir.name

    def audio(self, samples: np.ndarray) -> None:
        if not self._closed:
            self._wav.writeframes(pcm16(samples))

    def line(self, seg_id: int, at_s: float, samples: np.ndarray, lead_s: float, info: dict,
             diarizer_label: Optional[str] = None, label_wait_ms: Optional[float] = None) -> None:
        """One clip as sent to speech-to-text. `at_s` is where the speech starts in
        session.wav, `lead_s` how much padding the clip has before it."""
        clip = f"clips/{seg_id:04d}.wav"
        write_wav(self.dir / clip, samples)
        self.lines[seg_id] = {
            "id": seg_id, "clip": clip, "at_s": round(at_s, 3),
            "dur_s": round(info.get("duration", 0.0), 3), "lead_s": round(lead_s, 3),
            "who": {k: info.get(k) for k in ("role", "key", "label", "reason", "score", "scores")},
            "diarizer_label": diarizer_label,
            # how long the live diarizer made this line wait for its speaker label
            "label_wait_ms": round(label_wait_ms) if label_wait_ms is not None else None,
            "text": None, "lang": None, "ms": None, "error": None,
        }
        self._save()

    def text(self, seg_id: int, text: str, lang: Optional[str], ms: float,
             error: Optional[str] = None, after_ms: Optional[float] = None) -> None:
        """`ms`: the speech-to-text request itself; `after_ms`: from the line being cut to
        its text being ready for the carts (what the shopkeeper waits for)."""
        row = self.lines.get(seg_id)
        if row is None:
            return
        row.update(text=text, lang=lang, ms=round(ms), error=error,
                   text_after_ms=round(after_ms) if after_ms is not None else None)
        self._save()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._wav.close()
        if not self.lines:                       # nobody spoke: don't leave an empty session
            shutil.rmtree(self.dir, ignore_errors=True)
            return
        self.meta["ended"] = time.time()
        self._save()
        sync_truth(self.dir, self.rows())
        log.info("test bench session saved: %s (%d lines)", self.dir, len(self.lines))

    def rows(self) -> list:
        return [self.lines[k] for k in sorted(self.lines)]

    def _save(self) -> None:
        data = {"meta": self.meta, "lines": self.rows()}
        tmp = self.dir / "lines.json.tmp"
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.dir / "lines.json")
