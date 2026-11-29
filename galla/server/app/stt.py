"""Speech-to-text for one clip at a time.

The speaker layer already cuts the stream into one clip per stretch of speech, so each clip
goes to the provider as a small WAV file (clips are capped at 12 s).

- Sarvam (`mode=translit`) returns romanized text ("do doodh, ek Maggi"), which is what the
  rules parser reads. `keyterm_list` sends the words people actually say at the counter as
  spelling hints: khata customer names first, then each item's spoken name (catalog
  `keyterms`: Maggi, Parle-G, dhaniya, ...).
- Groq Whisper (free tier) returns Hindi in Devanagari ("दो दूध"), so its text goes through
  `nlu.romanize` first. So does Sarvam's text in the other modes.
"""
import json
import logging
from typing import Callable, List, Optional, Sequence, Tuple, Union

import httpx
import numpy as np

from .speaker.models import float_to_wav

log = logging.getLogger("galla.stt")

SARVAM_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_MODES = ("translit", "codemix", "transcribe", "verbatim")
SARVAM_MODELS = ("saaras:v4", "saaras:v3")          # only v4 accepts keyterms
MAX_KEYTERMS = 50                                   # Sarvam's limit (64 characters each)
MAX_NAMES = 12                                      # of those, at most this many customer names

GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
GROQ_MODELS = ("whisper-large-v3", "whisper-large-v3-turbo")
GROQ_LANGS = {"hindi": "hi-IN", "english": "en-IN"}
# Lines Whisper makes up on silence and noise (learned from video captions).
STOCK_LINES = {"धन्यवाद", "शुक्रिया", "सब्सक्राइब करें", "thank you", "thanks for watching",
               "gracias", "you", "bye"}

Terms = Union[Sequence[str], Callable[[], Sequence[str]]]


def keyterm_list(catalog, names: Sequence[str] = (), limit: int = MAX_KEYTERMS,
                 max_names: int = MAX_NAMES) -> List[str]:
    """Spelling hints for speech-to-text, most useful first: khata customer names (the words
    it gets wrong most, e.g. "Ravi" heard as "Ravivar"), then every item's main spoken word,
    then the items' other spoken words. Kept short on purpose: every hint is also a word the
    model may "hear" in noise."""
    out: List[str] = []
    seen = set()

    def add(term: str) -> None:
        term = " ".join((term or "").split())[:64]
        if term and term.lower() not in seen and len(out) < limit:
            seen.add(term.lower())
            out.append(term)

    for n in list(names)[:max_names]:
        add(n)
    items = list(catalog.items.values())
    for t in [it.keyterms[0] for it in items if it.keyterms]:
        add(t)
    for t in [t for it in items for t in it.keyterms[1:]]:
        add(t)
    return out


class STTError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        super().__init__(f"speech-to-text failed ({status}): {detail}")
        self.status = status
        self.detail = detail


class SarvamSTT:
    name = "sarvam"

    def __init__(self, api_key: str, mode: str = "translit", language: str = "unknown",
                 keyterms: Terms = (), url: str = SARVAM_URL,
                 client: Optional[httpx.AsyncClient] = None,
                 romanize: Optional[Callable[[str], str]] = None,
                 model: str = SARVAM_MODELS[0]) -> None:
        self.api_key = api_key
        self.mode = mode if mode in SARVAM_MODES else "translit"
        self.language = language or "unknown"
        self.model = model if model in SARVAM_MODELS else SARVAM_MODELS[0]
        self._keyterms = keyterms            # a list, or a function called for every clip
        self.romanize = romanize
        self.url = url
        self._client = client or httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0))

    @property
    def keyterms(self) -> List[str]:
        terms = self._keyterms() if callable(self._keyterms) else self._keyterms
        return [k[:64] for k in dict.fromkeys(terms) if k][:MAX_KEYTERMS]

    async def transcribe(self, samples: np.ndarray) -> Tuple[str, Optional[str]]:
        """Returns (text, detected language code)."""
        data = {"model": self.model, "mode": self.mode}
        if self.language != "unknown":
            data["language_code"] = self.language
        terms = self.keyterms if self.model == "saaras:v4" else []
        if terms:
            data["keyterms"] = json.dumps(terms, ensure_ascii=False)
        files = {"file": ("clip.wav", float_to_wav(samples), "audio/wav")}
        try:
            r = await self._client.post(self.url, headers={"api-subscription-key": self.api_key},
                                        data=data, files=files)
        except httpx.HTTPError as exc:
            raise STTError(0, f"network error: {exc}") from exc
        if r.status_code != 200:
            raise STTError(r.status_code, r.text[:300])
        body = r.json()
        text = (body.get("transcript") or "").strip()
        if self.romanize and self.mode != "translit":
            text = self.romanize(text).strip()
        return text, body.get("language_code")

    async def aclose(self) -> None:
        await self._client.aclose()


def describe_stt(stt) -> Optional[dict]:
    """Which provider and settings a speech-to-text client uses (for the test bench)."""
    if stt is None:
        return None
    if isinstance(stt, SarvamSTT):
        return {"provider": "sarvam", "model": stt.model, "mode": stt.mode,
                "language": stt.language, "keyterms": stt.keyterms}
    if isinstance(stt, GroqWhisperSTT):
        return {"provider": "groq", "model": stt.models[0], "language": stt.language}
    return {"provider": getattr(stt, "name", type(stt).__name__)}


def _spoken_text(body: dict) -> str:
    """Whisper's text minus segments it probably made up (it writes words on noise)."""
    segments = body.get("segments")
    if segments is None:
        return body.get("text") or ""
    kept = []
    for s in segments:
        text = (s.get("text") or "").strip()
        lp = s.get("avg_logprob", 0.0)
        if (lp < -0.8 or (s.get("no_speech_prob", 0.0) > 0.6 and lp < -0.5)
                or s.get("compression_ratio", 1.0) > 2.4
                or text.strip(" .।!?").lower() in STOCK_LINES):
            log.info("dropped likely-invented segment %r (logprob %.2f)", text, lp)
            continue
        kept.append(text)
    return " ".join(kept)


class GroqWhisperSTT:
    """Whisper large-v3 on Groq's free tier.

    No prompt is sent on purpose. In testing, any prompt that listed shop words made
    Whisper "hear" those words in plain noise (TV-like babble came back as "आधा किलो चीनी,
    खाते में लिख दो"). The free tier allows 20 requests a minute per model, so a clip that
    hits the limit is sent to the other Whisper model instead."""
    name = "groq"

    def __init__(self, api_key: str, model: str = GROQ_MODELS[0], language: str = "hi",
                 romanize: Optional[Callable[[str], str]] = None, url: str = GROQ_URL,
                 client: Optional[httpx.AsyncClient] = None) -> None:
        self.api_key = api_key
        self.models = [model] + [m for m in GROQ_MODELS if m != model]
        lang = (language or "").split("-")[0].lower()
        self.language = "" if lang in ("", "auto", "unknown") else lang
        self.romanize = romanize or (lambda t: t)
        self.url = url
        self._client = client or httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0))

    async def transcribe(self, samples: np.ndarray) -> Tuple[str, Optional[str]]:
        """Returns (romanized text, detected language code)."""
        wav = float_to_wav(samples)
        limited: Optional[STTError] = None
        for model in self.models:
            data = {"model": model, "response_format": "verbose_json", "temperature": "0"}
            if self.language:
                data["language"] = self.language
            try:
                r = await self._client.post(self.url, data=data,
                                            headers={"Authorization": f"Bearer {self.api_key}"},
                                            files={"file": ("clip.wav", wav, "audio/wav")})
            except httpx.HTTPError as exc:
                raise STTError(0, f"network error: {exc}") from exc
            if r.status_code == 429:
                limited = STTError(429, r.text[:300])
                log.info("%s is rate-limited, trying the next Whisper model", model)
                continue
            if r.status_code != 200:
                raise STTError(r.status_code, r.text[:300])
            body = r.json()
            lang = GROQ_LANGS.get(str(body.get("language", "")).lower())
            return self.romanize(_spoken_text(body)).strip(), lang
        raise limited or STTError(429, "rate limited")

    async def aclose(self) -> None:
        await self._client.aclose()


# --------------------------------------------------------------------------- try it
async def _try(paths: List[str], provider: str, variants: List[str],
               language: Optional[str]) -> None:
    import time

    from .catalog import Catalog
    from .config import Settings
    from .nlu.romanize import Romanizer
    from .nlu.rules_parser import RulesParser
    from .speaker.models import read_wav

    s = Settings.from_env()
    key = s.groq_api_key if provider == "groq" else s.sarvam_api_key
    if not key:
        env = "GROQ_API_KEY" if provider == "groq" else "SARVAM_API_KEY"
        raise SystemExit(f"{env} is not set (put it in .env, then docker compose up -d)")
    catalog = Catalog.load()
    parser = RulesParser(catalog)
    romanizer = Romanizer.for_catalog(catalog)
    terms = keyterm_list(catalog)

    def make(variant: str):
        if provider == "groq":
            return GroqWhisperSTT(key, variant, language or s.groq_stt_lang, romanizer)
        return SarvamSTT(key, variant, language or s.sarvam_stt_lang, terms, romanize=romanizer)

    for path in paths:
        samples = read_wav(path)
        print(f"\n{path}  ({len(samples) / 16000:.1f} s)")
        for variant in variants:
            stt = make(variant)
            t0 = time.perf_counter()
            try:
                text, lang = await stt.transcribe(samples)
            except STTError as exc:
                print(f"  {variant:<10} ERROR {exc}")
                continue
            finally:
                await stt.aclose()
            ms = (time.perf_counter() - t0) * 1000
            print(f"  {variant:<10} {ms:5.0f} ms  [{lang}]  {text!r}")
            for a in parser.parse(text, "customer"):
                what = a.item_id or (f"? {a.raw_name}" if a.raw_name else "")
                qty = f" qty={a.qty}" if a.qty is not None else ""
                amt = f" ₹{a.amount_inr}" if a.amount_inr is not None else ""
                extra = " ".join(x for x in (a.method or "", a.kind or "", a.customer_name or "") if x)
                print(f"  {'':<10}   -> {a.type} {what}{qty}{amt} {extra}".rstrip())


def main() -> None:
    import argparse
    import asyncio

    p = argparse.ArgumentParser(prog="python -m app.stt",
                                description="Transcribe WAV files and show how the parser reads "
                                            "them. Uses a little credit / free quota per clip.")
    p.add_argument("wav", nargs="+")
    p.add_argument("--provider", choices=("sarvam", "groq"),
                   help="default: the one STT_PROVIDER picks")
    p.add_argument("--mode", action="append", choices=SARVAM_MODES,
                   help="Sarvam: repeat to compare modes (default: SARVAM_STT_MODE)")
    p.add_argument("--model", action="append", choices=GROQ_MODELS,
                   help="Groq: repeat to compare models (default: GROQ_STT_MODEL)")
    p.add_argument("--lang", help="language, e.g. hi-IN for Sarvam or hi for Groq")
    args = p.parse_args()
    from .config import Settings
    from .status import stt_provider
    s = Settings.from_env()
    provider = args.provider or stt_provider(s) or "sarvam"
    variants = ((args.model or [s.groq_stt_model]) if provider == "groq"
                else (args.mode or [s.sarvam_stt_mode]))
    asyncio.run(_try(args.wav, provider, variants, args.lang))


if __name__ == "__main__":
    main()
