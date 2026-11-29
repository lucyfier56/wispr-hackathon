"""Live speaker labels from Speechmatics' realtime API (used for speakers only: Galla keeps
Sarvam's text).

Speechmatics is the one hosted service that recognises an enrolled voice inside a live
stream. The shopkeeper's words come back labelled SHOPKEEPER and everyone else's S1, S2, ...
Labels arrive per word in final transcripts, which are never revised, at most `max_delay`
seconds after the word was spoken.

Enrolment: the shopkeeper's 30-60 s recording (Voices tab) is also run through a Speechmatics
session with `get_speakers`, and the returned identifiers are kept in
<data>/speechmatics_shop.json. Without them it still separates speakers, and the local
voiceprint names the shopkeeper, exactly as with pyannote.

Docs: https://docs.speechmatics.com/api-ref/realtime-transcription-websocket
"""
import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Awaitable, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .models import SAMPLE_RATE
from .pyannote_live import Timeline, pieces_in

log = logging.getLogger("galla.speechmatics")

URL = "wss://global.rt.speechmatics.com/v2"
SHOP_LABEL = "SHOPKEEPER"          # must not look like S1, S2 (Speechmatics' own labels)
CHUNK = 1600                       # 100 ms of 16 kHz pcm_s16le per message
MAX_DELAY = 0.7                    # seconds; Speechmatics allows 0.7-4 (default 4)
SHOP_FILE = "speechmatics_shop.json"

Connect = Callable[..., Awaitable]
Publish = Callable[[list], Awaitable[None]]


def _pcm16(x: np.ndarray) -> bytes:
    return (np.clip(x, -1.0, 1.0) * 32767).astype("<i2").tobytes()


def start_message(language: str, model: str, shop_ids: Sequence[str] = (),
                  get_speakers: bool = False, max_delay: float = MAX_DELAY,
                  sensitivity: Optional[float] = None,
                  prefer_current: Optional[bool] = None) -> dict:
    """`sensitivity` (0-1, Speechmatics' default 0.5): higher splits similar voices into
    more speakers. `prefer_current` (default false): true makes it stick with the current
    speaker rather than switch between similar-sounding voices."""
    sdc: dict = {}
    if sensitivity is not None:
        sdc["speaker_sensitivity"] = max(0.0, min(1.0, float(sensitivity)))
    if prefer_current is not None:
        sdc["prefer_current_speaker"] = bool(prefer_current)
    if shop_ids:
        sdc["speakers"] = [{"label": SHOP_LABEL, "speaker_identifiers": list(shop_ids)[:50]}]
    if get_speakers:
        sdc["get_speakers"] = True
    cfg = {"language": language, "model": model, "diarization": "speaker",
           "max_delay": max_delay, "max_delay_mode": "fixed", "enable_partials": True,
           "conversation_config": {"end_of_utterance_silence_trigger": 0.4}}
    if sdc:
        cfg["speaker_diarization_config"] = sdc
    return {"message": "StartRecognition",
            "audio_format": {"type": "raw", "encoding": "pcm_s16le", "sample_rate": SAMPLE_RATE},
            "transcription_config": cfg}


async def _open(url: str, api_key: str, connect: Optional[Connect]):
    if connect is None:
        import websockets
        connect = websockets.connect
    return await connect(url, additional_headers={"Authorization": f"Bearer {api_key}"},
                         max_size=None, open_timeout=15)


async def _started(ws) -> dict:
    """Wait for RecognitionStarted; raise with Speechmatics' reason on an error."""
    while True:
        m = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
        kind = m.get("message")
        if kind == "RecognitionStarted":
            return m
        if kind == "Error":
            raise RuntimeError(f"Speechmatics: {m.get('type')}: {m.get('reason')}")


def _words(m: dict) -> List[Tuple[str, float, float]]:
    """(speaker, start, end) for every word in a transcript message."""
    out = []
    for r in m.get("results") or []:
        if r.get("type") != "word" or not r.get("alternatives"):
            continue
        spk = r["alternatives"][0].get("speaker")
        if spk and spk != "UU":
            out.append((spk, float(r["start_time"]), float(r["end_time"])))
    return out


# --------------------------------------------------------------------------- enrolment
def load_shop_ids(data_dir: str) -> List[str]:
    p = Path(data_dir) / SHOP_FILE
    try:
        return list(json.loads(p.read_text())["identifiers"])
    except (OSError, ValueError, KeyError):
        return []


def save_shop_ids(data_dir: str, ids: Sequence[str], language: str) -> None:
    p = Path(data_dir) / SHOP_FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"label": SHOP_LABEL, "identifiers": list(ids),
                             "language": language, "at": time.time()}))


def forget_shop_ids(data_dir: str) -> None:
    (Path(data_dir) / SHOP_FILE).unlink(missing_ok=True)


async def enroll(api_key: str, samples: np.ndarray, language: str = "hi",
                 model: str = "enhanced", url: str = URL, connect: Optional[Connect] = None,
                 speed: float = 2.0) -> List[str]:
    """Speechmatics' identifiers for the voice that talks most in `samples` (the shopkeeper
    talking alone). Streams at `speed` times real time."""
    ws = await _open(url, api_key, connect)
    words: Dict[str, int] = {}
    try:
        await ws.send(json.dumps(start_message(language, model, get_speakers=True)))
        await _started(ws)
        seq = 0
        for i in range(0, len(samples), CHUNK):
            await ws.send(_pcm16(samples[i:i + CHUNK]))
            seq += 1
            await asyncio.sleep(CHUNK / SAMPLE_RATE / speed)
        await ws.send(json.dumps({"message": "EndOfStream", "last_seq_no": seq}))
        speakers = None
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=30))
            kind = m.get("message")
            if kind == "AddTranscript":
                for spk, _, _ in _words(m):
                    words[spk] = words.get(spk, 0) + 1
            elif kind == "SpeakersResult":
                speakers = m.get("speakers") or []
            elif kind == "Error":
                raise RuntimeError(f"Speechmatics: {m.get('type')}: {m.get('reason')}")
            elif kind == "EndOfTranscript" and speakers is not None:
                break
        if not speakers:
            raise RuntimeError("Speechmatics returned no speaker identifiers")
        main = max(speakers, key=lambda s: words.get(s.get("label"), 0))
        return list(main.get("speaker_identifiers") or [])
    finally:
        await ws.close()


# --------------------------------------------------------------------------- live stream
class SpeechmaticsLive:
    """One Speechmatics realtime session for one microphone session. Same interface as
    PyannoteLive, so the listener and SpeakerMap treat both alike."""

    name = "speechmatics"
    shop_label = SHOP_LABEL

    def __init__(self, api_key: str, language: str = "hi", model: str = "enhanced",
                 shop_ids: Sequence[str] = (), url: str = URL,
                 connect: Optional[Connect] = None, publish: Optional[Publish] = None,
                 max_delay: float = MAX_DELAY, sensitivity: Optional[float] = None,
                 prefer_current: Optional[bool] = None) -> None:
        self.api_key = api_key
        self.sensitivity = sensitivity
        self.prefer_current = prefer_current
        self.language = language
        self.model = model
        self.shop_ids = list(shop_ids)
        self.url = url
        self.max_delay = max_delay
        self._connect = connect
        self._publish = publish
        self.timeline = Timeline()
        self.partial: List[Tuple[str, float, float]] = []
        self.state = "idle"          # idle | connecting | live | failed | closed
        self.error = ""
        self.offset: Optional[int] = None   # listener sample where Speechmatics' time 0 is
        self._ws = None
        self._pending = np.zeros(0, dtype=np.float32)
        self._seq = 0
        self._task: Optional[asyncio.Task] = None

    @property
    def live(self) -> bool:
        return self.state == "live"

    async def start(self) -> None:
        self.state = "connecting"
        self._task = asyncio.create_task(self._run())

    async def _say(self) -> None:
        if self._publish:
            await self._publish([("diarizer.state", {"name": self.name, "state": self.state,
                                                     "error": self.error})])

    async def _run(self) -> None:
        await self._say()
        try:
            self._ws = await _open(self.url, self.api_key, self._connect)
            await self._ws.send(json.dumps(start_message(
                self.language, self.model, self.shop_ids, max_delay=self.max_delay,
                sensitivity=self.sensitivity, prefer_current=self.prefer_current)))
            started = await _started(self._ws)
            self.state = "live"
            await self._say()
            log.info("Speechmatics session %s is live (%s, shopkeeper %s, sensitivity %s, "
                     "prefer_current_speaker %s)", started.get("id"), self.language,
                     "enrolled" if self.shop_ids else "not enrolled", self.sensitivity,
                     self.prefer_current)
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
                log.warning("Speechmatics stream failed, using local voiceprints: %s", exc)
        await self._say()

    def _on_message(self, raw) -> None:
        try:
            m = json.loads(raw)
        except (TypeError, ValueError):
            return
        kind = m.get("message")
        if kind == "AddTranscript":
            for spk, a, b in _words(m):
                self.timeline.add(spk, a, b)
            end = (m.get("metadata") or {}).get("end_time")
            if end is not None:
                self.timeline.heard(float(end))
                self.partial = [w for w in self.partial if w[1] >= float(end)]
        elif kind == "AddPartialTranscript":
            self.partial = _words(m)
        elif kind == "EndOfUtterance":
            # a pause: everything up to here is final
            end = (m.get("metadata") or {}).get("end_time")
            if end is not None:
                self.timeline.heard(float(end))
        elif kind == "Error":
            self.state, self.error = "failed", f"{m.get('type')}: {m.get('reason')}"[:300]
            log.warning("Speechmatics error: %s", self.error)
        elif kind == "Warning":
            log.info("Speechmatics warning: %s: %s", m.get("type"), m.get("reason"))

    async def feed(self, x: np.ndarray, at_sample: int) -> None:
        """Send microphone audio (float32, 16 kHz). Audio from before the session was ready
        is skipped; `offset` remembers where Speechmatics' clock starts."""
        if not self.live:
            return
        if self.offset is None:
            self.offset = at_sample
        self._pending = np.concatenate([self._pending, x.astype(np.float32, copy=False)])
        while len(self._pending) >= CHUNK:
            chunk, self._pending = self._pending[:CHUNK], self._pending[CHUNK:]
            try:
                await self._ws.send(_pcm16(chunk))
                self._seq += 1
            except Exception as exc:
                self.state, self.error = "failed", f"send failed: {exc}"[:300]
                log.warning("Speechmatics stream lost: %s", exc)
                await self._say()
                return

    def pieces(self, start_s: float, end_s: float) -> List[Tuple[str, float, float]]:
        """The line cut at speaker changes, in listener seconds (call after speaker_for)."""
        return pieces_in(self.timeline, self.offset, start_s, end_s)

    async def speaker_for(self, start_s: float, end_s: float,
                          timeout: Optional[float] = None) -> Optional[str]:
        """The speaker label for a line (times in listener seconds). Waits for final words
        up to the end of the line; if they are late, uses the partial words too.

        Galla cuts a line 0.4 s after the talking stops and Speechmatics finalises a word at
        most `max_delay` after it is said, so by `max_delay` from now every word of the line
        is final (the wait used to run to a longer timeout whenever the last word ended a
        little before the line did)."""
        timeout = self.max_delay if timeout is None else timeout
        if not self.live or self.offset is None:
            return None
        zero = self.offset / SAMPLE_RATE
        a, b = start_s - zero, end_s - zero
        if b <= 0.2:
            return None                      # said before Speechmatics was listening
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        # Galla's line ends a little after the last word (the detector's hang-over), so
        # finals reaching within 0.3 s of the line's end cover all of it.
        while self.timeline.progress < b - 0.3 and self.live and loop.time() < deadline:
            await asyncio.sleep(0.05)
        label = self.timeline.speaker_at(max(a, 0.0), b)
        if label is None and self.partial:
            votes: Dict[str, float] = {}
            for spk, x, y in self.partial:
                o = min(b, y) - max(a, x)
                if o > 0:
                    votes[spk] = votes.get(spk, 0.0) + o
            label = max(votes, key=votes.get) if votes else None
        return label

    async def close(self) -> None:
        was_live = self.live
        self.state = "closed"
        if self._ws is not None and was_live:
            try:
                await self._ws.send(json.dumps({"message": "EndOfStream",
                                                "last_seq_no": self._seq}))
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


# --------------------------------------------------------------------------- try it
def main() -> None:
    import argparse
    from ..config import Settings
    from .models import read_wav

    p = argparse.ArgumentParser(prog="python -m app.speaker.speechmatics_live")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enroll", help="enrol the shopkeeper with Speechmatics from a WAV")
    e.add_argument("wav")
    args = p.parse_args()
    s = Settings.from_env()
    if not s.speechmatics_api_key:
        raise SystemExit("SPEECHMATICS_API_KEY is not set")
    ids = asyncio.run(enroll(s.speechmatics_api_key, read_wav(args.wav), s.speechmatics_lang,
                             s.speechmatics_model))
    save_shop_ids(s.data_dir, ids, s.speechmatics_lang)
    print(f"saved {len(ids)} Speechmatics identifier(s) for the shopkeeper in "
          f"{Path(s.data_dir) / SHOP_FILE}")


if __name__ == "__main__":
    main()
