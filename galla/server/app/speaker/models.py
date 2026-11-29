"""Speech detection (Silero VAD) and voiceprints (CAM++) through sherpa-onnx, on the CPU.

Both models ship in the Docker image (see Dockerfile). If they or sherpa-onnx are missing,
`VoiceModels.load` returns None with the reason, and the rest of Galla keeps working.
"""
import io
import logging
import threading
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np

log = logging.getLogger("galla.voice")

SAMPLE_RATE = 16000
VAD_FILE = "silero_vad.onnx"
EMBED_FILE = "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"


@dataclass
class Segment:
    start: float          # seconds from the start of the stream
    samples: np.ndarray   # float32 mono 16 kHz

    @property
    def duration(self) -> float:
        return len(self.samples) / SAMPLE_RATE

    @property
    def end(self) -> float:
        return self.start + self.duration


class VoiceModels:
    def __init__(self, model_dir: Path, sherpa) -> None:
        self.dir = model_dir
        self._sherpa = sherpa
        cfg = sherpa.SpeakerEmbeddingExtractorConfig(model=str(model_dir / EMBED_FILE),
                                                     num_threads=1, provider="cpu")
        if not cfg.validate():
            raise RuntimeError("voiceprint model config is invalid")
        self.extractor = sherpa.SpeakerEmbeddingExtractor(cfg)
        self.dim = self.extractor.dim
        self._lock = threading.Lock()

    @classmethod
    def load(cls, model_dir: str) -> Tuple[Optional["VoiceModels"], str]:
        d = Path(model_dir)
        missing = [f for f in (VAD_FILE, EMBED_FILE) if not (d / f).is_file()]
        if missing:
            return None, f"model files missing in {d}: {', '.join(missing)}"
        try:
            import sherpa_onnx
        except ImportError:
            return None, "sherpa-onnx is not installed"
        try:
            return cls(d, sherpa_onnx), ""
        except Exception as exc:   # bad model file, unsupported CPU, ...
            log.exception("could not load voice models")
            return None, f"could not load voice models: {exc}"

    def segmenter(self, threshold: float = 0.4, silence_s: float = 0.4,
                  max_speech_s: float = 12.0) -> "Segmenter":
        return Segmenter(self, threshold, silence_s, max_speech_s)

    def embed(self, samples: np.ndarray) -> np.ndarray:
        with self._lock:
            s = self.extractor.create_stream()
            s.accept_waveform(SAMPLE_RATE, np.ascontiguousarray(samples, dtype=np.float32))
            s.input_finished()
            e = np.asarray(self.extractor.compute(s), dtype=np.float32)
        n = float(np.linalg.norm(e))
        return e / n if n > 0 else e


class AutoGain:
    """Lifts quiet stretches (a customer standing back) before speech detection, which
    otherwise misses them. Gain per 100 ms frame toward `target` RMS, up to `max_gain`,
    never below 1; drops fast and rises slowly. Frames quieter than `floor` count as room
    noise and aren't chased."""

    def __init__(self, target: float = 0.06, floor: float = 0.004, max_gain: float = 8.0,
                 frame: int = SAMPLE_RATE // 10) -> None:
        self.target, self.floor, self.max_gain, self.frame = target, floor, max_gain, frame
        self.gain = 1.0

    def process(self, x: np.ndarray) -> np.ndarray:
        out = np.empty_like(x)
        for i in range(0, len(x), self.frame):
            part = x[i:i + self.frame]
            rms = float(np.sqrt(np.mean(part * part) + 1e-12))
            want = min(self.max_gain, max(1.0, self.target / max(rms, self.floor)))
            self.gain = want if want < self.gain else self.gain + 0.15 * (want - self.gain)
            out[i:i + self.frame] = part * self.gain
        return np.clip(out, -1.0, 1.0)


class Segmenter:
    """Cuts a stream of audio into one clip per stretch of speech. Detection runs on an
    auto-gained copy; the clips it returns are the original audio."""

    KEEP_S = 75.0   # original audio kept to cut clips from (max clip 12 s + detector buffer)

    def __init__(self, models: VoiceModels, threshold: float, silence_s: float,
                 max_speech_s: float) -> None:
        sherpa = models._sherpa
        cfg = sherpa.VadModelConfig()
        cfg.silero_vad.model = str(models.dir / VAD_FILE)
        cfg.silero_vad.threshold = threshold
        cfg.silero_vad.min_silence_duration = silence_s
        cfg.silero_vad.min_speech_duration = 0.25
        cfg.silero_vad.max_speech_duration = max_speech_s
        cfg.sample_rate = SAMPLE_RATE
        self.vad = sherpa.VoiceActivityDetector(cfg, buffer_size_in_seconds=60)
        self.window = cfg.silero_vad.window_size
        self.agc = AutoGain()
        self._pending = np.zeros(0, dtype=np.float32)
        self._orig = np.zeros(0, dtype=np.float32)
        self._orig_start = 0     # sample index of _orig[0]

    def feed(self, x: np.ndarray) -> List[Segment]:
        x = x.astype(np.float32, copy=False)
        self._orig = np.concatenate([self._orig, x])
        extra = len(self._orig) - int(self.KEEP_S * SAMPLE_RATE)
        if extra > 0:
            self._orig = self._orig[extra:]
            self._orig_start += extra
        self._pending = np.concatenate([self._pending, self.agc.process(x)])
        w = self.window
        n = len(self._pending) // w * w
        for i in range(0, n, w):
            self.vad.accept_waveform(self._pending[i:i + w])
        self._pending = self._pending[n:]
        return self._collect()

    def flush(self) -> List[Segment]:
        self.vad.flush()
        return self._collect()

    @property
    def speaking(self) -> bool:
        return bool(self.vad.is_speech_detected())

    def _collect(self) -> List[Segment]:
        out = []
        while not self.vad.empty():
            f = self.vad.front
            n = len(f.samples)
            a = f.start - self._orig_start
            if 0 <= a and a + n <= len(self._orig):
                samples = self._orig[a:a + n].copy()
            else:   # older than what we kept: fall back to the gained copy
                samples = np.array(f.samples, dtype=np.float32)
            out.append(Segment(f.start / SAMPLE_RATE, samples))
            self.vad.pop()
        return out


# --------------------------------------------------------------------------- audio helpers
def pcm16_to_float(data: bytes) -> np.ndarray:
    if len(data) % 2:
        data = data[:-1]
    return np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0


def float_to_wav(samples: np.ndarray, rate: int = SAMPLE_RATE) -> bytes:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def read_wav(path: str) -> np.ndarray:
    """Read a PCM WAV file as float32 mono 16 kHz (mixes channels, resamples linearly)."""
    with wave.open(path, "rb") as w:
        rate, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width == 2:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif width == 4:
        x = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    elif width == 1:
        x = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        raise ValueError(f"unsupported WAV sample width: {width} bytes")
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if rate != SAMPLE_RATE:
        n = int(round(len(x) * SAMPLE_RATE / rate))
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    return x
