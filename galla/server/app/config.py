"""Settings from environment variables. Every key is optional."""
import os
from dataclasses import dataclass
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
REPLY_LANGS = ("ta-IN", "hi-IN", "en-IN")


def _env(name: str, default: str = "") -> str:
    value = os.environ.get(name, default) or default
    return value.split(" #", 1)[0].strip()   # tolerate "value   # comment"


def _float(name: str, default: float) -> float:
    try:
        return float(_env(name, str(default)))
    except ValueError:
        return default


@dataclass
class Settings:
    sarvam_api_key: str
    elevenlabs_api_key: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    stt_provider: str
    tts_provider: str
    reply_lang: str
    data_dir: str
    speaker_model_dir: str
    speaker_match: float
    speaker_new: float
    speaker_vad_threshold: float
    sarvam_stt_mode: str
    sarvam_stt_lang: str

    @classmethod
    def from_env(cls) -> "Settings":
        reply = _env("REPLY_LANG", "ta-IN")
        return cls(
            sarvam_api_key=_env("SARVAM_API_KEY"),
            elevenlabs_api_key=_env("ELEVENLABS_API_KEY"),
            llm_base_url=_env("LLM_BASE_URL", "https://api.groq.com/openai/v1"),
            llm_api_key=_env("LLM_API_KEY"),
            llm_model=_env("LLM_MODEL"),
            stt_provider=_env("STT_PROVIDER", "auto"),
            tts_provider=_env("TTS_PROVIDER", "auto"),
            reply_lang=reply if reply in REPLY_LANGS else "ta-IN",
            data_dir=_env("DATA_DIR", str(SERVER_DIR / "data")),
            speaker_model_dir=_env("SPEAKER_MODEL_DIR", str(SERVER_DIR / "models")),
            speaker_match=_float("SPEAKER_MATCH", 0.50),
            speaker_new=_float("SPEAKER_NEW", 0.35),
            speaker_vad_threshold=_float("SPEAKER_VAD_THRESHOLD", 0.4),
            sarvam_stt_mode=_env("SARVAM_STT_MODE", "translit"),
            sarvam_stt_lang=_env("SARVAM_STT_LANG", "unknown"),
        )

    @property
    def db_path(self) -> str:
        return str(Path(self.data_dir) / "galla.db")
