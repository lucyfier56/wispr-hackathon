"""Settings from environment variables. Every key is optional."""
import os
from dataclasses import dataclass
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
REPLY_LANGS = ("hi-IN", "en-IN")


def _env(name: str, default: str = "") -> str:
    value = os.environ.get(name, default) or default
    return value.split(" #", 1)[0].strip()   # tolerate "value   # comment"


def _float(name: str, default: float) -> float:
    try:
        return float(_env(name, str(default)))
    except ValueError:
        return default


def _bool(name: str) -> bool:
    return _env(name).lower() in ("1", "true", "yes", "on")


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
    groq_api_key: str = ""
    groq_stt_model: str = "whisper-large-v3"
    groq_stt_lang: str = "hi"
    pyannoteai_api_key: str = ""
    diarizer: str = "auto"       # auto | pyannote | speechmatics | local
    speechmatics_api_key: str = ""
    speechmatics_lang: str = "hi"
    speechmatics_model: str = "enhanced"
    speechmatics_sensitivity: float = 0.7        # speaker_sensitivity, 0-1 (tested best)
    speechmatics_prefer_current: bool = False    # prefer_current_speaker
    speechmatics_max_delay: float = 0.7          # seconds until words are final (0.7-4)
    speaker_split: bool = True                   # split a line where the speaker changes
    speaker_max_line_s: float = 8.0
    bench_record: bool = False   # save every mic line (audio + what Galla decided) for the bench
    bench_dir: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        reply = _env("REPLY_LANG", "hi-IN")
        llm_base, llm_key = _env("LLM_BASE_URL", "https://api.groq.com/openai/v1"), _env("LLM_API_KEY")
        # One Groq key serves both: reuse the LLM key when the LLM already points at Groq.
        groq_key = _env("GROQ_API_KEY") or (llm_key if "api.groq.com" in llm_base else "")
        on_groq = "api.groq.com" in llm_base
        if on_groq and not llm_key:
            llm_key = groq_key                   # ...and the Groq speech key for the LLM
        llm_model = _env("LLM_MODEL", "qwen/qwen3.8-27b" if on_groq else "")
        return cls(
            sarvam_api_key=_env("SARVAM_API_KEY"),
            elevenlabs_api_key=_env("ELEVENLABS_API_KEY"),
            llm_base_url=llm_base,
            llm_api_key=llm_key,
            llm_model=llm_model,
            stt_provider=_env("STT_PROVIDER", "auto"),
            tts_provider=_env("TTS_PROVIDER", "auto"),
            reply_lang=reply if reply in REPLY_LANGS else "hi-IN",
            data_dir=_env("DATA_DIR", str(SERVER_DIR / "data")),
            speaker_model_dir=_env("SPEAKER_MODEL_DIR", str(SERVER_DIR / "models")),
            speaker_match=_float("SPEAKER_MATCH", 0.50),
            speaker_new=_float("SPEAKER_NEW", 0.35),
            speaker_vad_threshold=_float("SPEAKER_VAD_THRESHOLD", 0.4),
            sarvam_stt_mode=_env("SARVAM_STT_MODE", "translit"),
            sarvam_stt_lang=_env("SARVAM_STT_LANG", "hi-IN"),
            groq_api_key=groq_key,
            groq_stt_model=_env("GROQ_STT_MODEL", "whisper-large-v3"),
            groq_stt_lang=_env("GROQ_STT_LANG", "hi"),
            pyannoteai_api_key=_env("PYANNOTEAI_API_KEY"),
            diarizer=_env("DIARIZER", "auto"),
            speechmatics_api_key=_env("SPEECHMATICS_API_KEY"),
            speechmatics_lang=_env("SPEECHMATICS_LANG", "hi"),
            speechmatics_model=_env("SPEECHMATICS_MODEL", "enhanced"),
            speechmatics_sensitivity=_float("SPEECHMATICS_SENSITIVITY", 0.7),
            speechmatics_prefer_current=_bool("SPEECHMATICS_PREFER_CURRENT_SPEAKER"),
            speechmatics_max_delay=_float("SPEECHMATICS_MAX_DELAY", 0.7),
            speaker_split=_env("SPEAKER_SPLIT", "1").lower() in ("1", "true", "yes", "on"),
            speaker_max_line_s=_float("SPEAKER_MAX_LINE_S", 8.0),
            bench_record=_bool("BENCH_RECORD"),
            bench_dir=_env("BENCH_DIR", str(Path(_env("DATA_DIR", str(SERVER_DIR / "data"))) / "bench")),
        )

    @property
    def db_path(self) -> str:
        return str(Path(self.data_dir) / "galla.db")
