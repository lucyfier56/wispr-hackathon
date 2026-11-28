"""Which keys are set and which provider is active. Drives the status chips."""
from typing import Optional

from .config import Settings

# Flip these as each live provider is wired in.
LIVE_STT_READY = True        # Sarvam REST, one request per clip (app/stt.py)
LLM_PARSER_READY = False
SARVAM_TTS_READY = False

NO_VOICE = {"ready": False, "error": "", "shop_enrolled": False, "listening": False}


def stt_active(s: Settings) -> bool:
    return bool(s.sarvam_api_key) and LIVE_STT_READY and s.stt_provider in ("auto", "sarvam")


def status(s: Settings, voice: Optional[dict] = None) -> dict:
    v = voice or NO_VOICE
    sarvam = bool(s.sarvam_api_key)
    llm = bool(s.llm_api_key and s.llm_model)
    return {
        "stt": "sarvam" if stt_active(s) else "mock",
        "stt_key_set": sarvam,
        # The mic works with voiceprints alone (speaker labels, no text); text needs Sarvam.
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
            "stt": sarvam and not LIVE_STT_READY,
            "llm": llm and not LLM_PARSER_READY,
            "tts": sarvam and not SARVAM_TTS_READY,
            "diarization": False,
        },
    }
