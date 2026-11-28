"""Which keys are set and which provider is active. Drives the "key not set" chips."""
from .config import Settings

# Flip these as each live provider is wired in.
LIVE_STT_READY = False
LLM_PARSER_READY = False
SARVAM_TTS_READY = False
DIARIZATION_READY = False


def status(s: Settings) -> dict:
    sarvam = bool(s.sarvam_api_key)
    llm = bool(s.llm_api_key and s.llm_model)
    eleven = bool(s.elevenlabs_api_key)
    stt_live = sarvam and LIVE_STT_READY and s.stt_provider in ("auto", "sarvam")
    return {
        "stt": "sarvam" if stt_live else "mock",
        "stt_key_set": sarvam,
        "live_mic_ready": stt_live,
        "llm_key_set": llm,
        "parser": "llm+rules" if (llm and LLM_PARSER_READY) else "rules",
        "tts": "sarvam" if (sarvam and SARVAM_TTS_READY and s.tts_provider != "browser")
               else "browser",
        "tts_key_set": sarvam,
        "elevenlabs_key_set": eleven,
        "diarization": eleven and DIARIZATION_READY,
        "pending": {   # key is set but the provider is not wired yet in this build
            "stt": sarvam and not LIVE_STT_READY,
            "llm": llm and not LLM_PARSER_READY,
            "tts": sarvam and not SARVAM_TTS_READY,
            "diarization": eleven and not DIARIZATION_READY,
        },
    }
