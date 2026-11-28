"""Speech-to-text for one clip at a time.

The speaker layer already cuts the stream into one clip per stretch of speech, so each clip
goes to Sarvam's REST endpoint as a small WAV file (limit 30 s; clips are capped at 12 s).
`mode=translit` returns romanized text ("do doodh, ek Maggi"), which is what the rules
parser reads. Catalog names go in as `keyterms` to help with brand names.
"""
import json
import logging
from typing import List, Optional, Sequence, Tuple

import httpx
import numpy as np

from .speaker.models import float_to_wav

log = logging.getLogger("galla.stt")

SARVAM_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_MODES = ("translit", "codemix", "transcribe", "verbatim")


class STTError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        super().__init__(f"speech-to-text failed ({status}): {detail}")
        self.status = status
        self.detail = detail


class SarvamSTT:
    name = "sarvam"

    def __init__(self, api_key: str, mode: str = "translit", language: str = "unknown",
                 keyterms: Sequence[str] = (), url: str = SARVAM_URL,
                 client: Optional[httpx.AsyncClient] = None) -> None:
        self.api_key = api_key
        self.mode = mode if mode in SARVAM_MODES else "translit"
        self.language = language or "unknown"
        self.keyterms: List[str] = [k[:64] for k in dict.fromkeys(keyterms) if k][:50]
        self.url = url
        self._client = client or httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0))

    async def transcribe(self, samples: np.ndarray) -> Tuple[str, Optional[str]]:
        """Returns (text, detected language code)."""
        data = {"model": "saaras:v4", "mode": self.mode}
        if self.language != "unknown":
            data["language_code"] = self.language
        if self.keyterms:
            data["keyterms"] = json.dumps(self.keyterms, ensure_ascii=False)
        files = {"file": ("clip.wav", float_to_wav(samples), "audio/wav")}
        try:
            r = await self._client.post(self.url, headers={"api-subscription-key": self.api_key},
                                        data=data, files=files)
        except httpx.HTTPError as exc:
            raise STTError(0, f"network error: {exc}") from exc
        if r.status_code != 200:
            raise STTError(r.status_code, r.text[:300])
        body = r.json()
        return (body.get("transcript") or "").strip(), body.get("language_code")

    async def aclose(self) -> None:
        await self._client.aclose()
