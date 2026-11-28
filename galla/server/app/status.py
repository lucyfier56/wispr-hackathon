"""Which keys are set and which provider is active. Drives the status chips."""
from typing import Optional

from .config import Settings

# Flip these as each live provider is wired in.
LIVE_STT_READY = True        # Sarvam or Groq Whisper, one request per clip (app/stt.py)
LLM_PARSER_READY = True
SARVAM_TTS_READY = False

NO_VOICE = {"ready": False, "error": "", "shop_enrolled": False, "listening": False}


def stt_provider(s: Settings) -> Optional[str]:
    """Which speech-to-text runs: "auto" prefers Sarvam (better Hindi), then Groq Whisper."""
    if not LIVE_STT_READY:
        return None
    if s.stt_provider in ("auto", "sarvam") and s.sarvam_api_key:
        return "sarvam"
    if s.stt_provider in ("auto", "groq") and s.groq_api_key:
        return "groq"
    return None


def stt_active(s: Settings) -> bool:
    return stt_provider(s) is not None


def diarizer(s: Settings) -> str:
    """Who labels speakers live: DIARIZER if its key is set; with auto, pyannoteAI, then
    Speechmatics; else the local voiceprints alone."""
    if s.diarizer in ("auto", "pyannote") and s.pyannoteai_api_key:
        return "pyannote"
    if s.diarizer in ("auto", "speechmatics") and s.speechmatics_api_key:
        return "speechmatics"
    return "local"


def status(s: Settings, voice: Optional[dict] = None) -> dict:
    v = voice or NO_VOICE
    sarvam = bool(s.sarvam_api_key)
    groq = bool(s.groq_api_key)
    llm = bool(s.llm_api_key and s.llm_model)
    return {
        "stt": stt_provider(s) or "mock",
        "stt_key_set": sarvam or groq,
        "sarvam_key_set": sarvam,
        "groq_key_set": groq,
        "diarizer": diarizer(s),
        "pyannote_key_set": bool(s.pyannoteai_api_key),
        "speechmatics_key_set": bool(s.speechmatics_api_key),
        # The mic works with voiceprints alone (speaker labels, no text); text needs a key.
        "live_mic_ready": bool(v["ready"]),
        "voiceprints": bool(v["ready"]),
        "voiceprint_error": v.get("error", ""),
        "shop_enrolled": bool(v["shop_enrolled"]),
        "listening": bool(v["listening"]),
        "llm_key_set": llm,
        "parser": "llm+rules" if (llm and LLM_PARSER_READY) else "rules",
        "tts": "sarvam" if (sarvam and SARVAM_TTS_READY and s.tts_provider != "browser")
               else "browser",
        "tts_key_set": sarvam,
        "elevenlabs_key_set": bool(s.elevenlabs_api_key),
        "diarization": bool(v["ready"]),
        "pending": {   # key is set but the provider is not wired yet in this build
            "stt": (sarvam or groq) and not LIVE_STT_READY,
            "llm": llm and not LLM_PARSER_READY,
            "tts": sarvam and not SARVAM_TTS_READY,
            "diarization": False,
        },
    }
