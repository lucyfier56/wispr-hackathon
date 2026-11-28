"""Sarvam and Groq requests are built the way the docs describe (checked against fake servers)."""
import asyncio
import io
import json
import wave

import httpx
import numpy as np
import pytest

from app.config import Settings
from app.status import stt_provider
from app.stt import GroqWhisperSTT, SarvamSTT, STTError


def run(coro):
    return asyncio.run(coro)


def fake_sarvam(seen, status=200, body=None):
    def handler(request: httpx.Request) -> httpx.Response:
        seen["request"] = request
        return httpx.Response(status, json=body if body is not None else
                              {"transcript": "do doodh, ek Maggi", "language_code": "hi-IN"})
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def form_fields(request: httpx.Request):
    """Split a multipart body into {name: value} and the uploaded file bytes."""
    ctype = request.headers["content-type"]
    boundary = ctype.split("boundary=")[1].encode()
    fields, file_bytes = {}, None
    for part in request.content.split(b"--" + boundary):
        if b"Content-Disposition" not in part:
            continue
        head, _, data = part.partition(b"\r\n\r\n")
        data = data.rstrip(b"\r\n")
        name = head.split(b'name="')[1].split(b'"')[0].decode()
        if b"filename=" in head:
            file_bytes = data
        else:
            fields[name] = data.decode()
    return fields, file_bytes


def test_request_matches_sarvam_docs():
    seen = {}
    stt = SarvamSTT("sk-test", mode="translit", language="hi-IN",
                    keyterms=["Maggi", "Parle-G", "Maggi", ""], client=fake_sarvam(seen))
    text, lang = run(stt.transcribe(np.zeros(16000, dtype=np.float32)))
    assert (text, lang) == ("do doodh, ek Maggi", "hi-IN")

    r = seen["request"]
    assert str(r.url) == "https://api.sarvam.ai/speech-to-text" and r.method == "POST"
    assert r.headers["api-subscription-key"] == "sk-test"
    fields, wav = form_fields(r)
    assert fields["model"] == "saaras:v4" and fields["mode"] == "translit"
    assert fields["language_code"] == "hi-IN"
    assert json.loads(fields["keyterms"]) == ["Maggi", "Parle-G"]      # de-duplicated
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()) == \
            (16000, 1, 2, 16000)


def test_auto_language_sends_no_language_code():
    seen = {}
    stt = SarvamSTT("k", client=fake_sarvam(seen))
    run(stt.transcribe(np.zeros(8000, dtype=np.float32)))
    fields, _ = form_fields(seen["request"])
    assert "language_code" not in fields and "keyterms" not in fields


def test_bad_key_raises():
    stt = SarvamSTT("bad", client=fake_sarvam({}, status=403, body={"error": {"message": "no"}}))
    with pytest.raises(STTError) as err:
        run(stt.transcribe(np.zeros(8000, dtype=np.float32)))
    assert err.value.status == 403


# --------------------------------------------------------------------------- Groq Whisper
def groq_body(*segments):
    return {"text": " ".join(s[0] for s in segments), "language": "Hindi",
            "segments": [{"text": t, "avg_logprob": lp, "no_speech_prob": nsp,
                          "compression_ratio": 1.1} for t, lp, nsp in segments]}


def fake_groq(seen, responses):
    """responses: list of (status, body), served in order; every request is recorded."""
    seen.setdefault("requests", [])

    def handler(request: httpx.Request) -> httpx.Response:
        seen["requests"].append(request)
        status, body = responses[min(len(seen["requests"]), len(responses)) - 1]
        return httpx.Response(status, json=body)
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def test_groq_request_and_romanized_text():
    seen = {}
    body = groq_body((" दो दूध, एक मैगी", -0.1, 0.01))
    stt = GroqWhisperSTT("gsk-test", language="hi-IN", romanize=lambda t: t.replace("दो दूध", "do doodh"),
                         client=fake_groq(seen, [(200, body)]))
    text, lang = run(stt.transcribe(np.zeros(16000, dtype=np.float32)))
    assert (text, lang) == ("do doodh, एक मैगी", "hi-IN")
    r = seen["requests"][0]
    assert str(r.url) == "https://api.groq.com/openai/v1/audio/transcriptions"
    assert r.headers["authorization"] == "Bearer gsk-test"
    fields, wav = form_fields(r)
    assert fields == {"model": "whisper-large-v3", "response_format": "verbose_json",
                      "temperature": "0", "language": "hi"}      # no prompt: it leaks into noise
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getframerate(), w.getnchannels()) == (16000, 1)


def test_groq_drops_invented_segments():
    body = groq_body((" दो दूध", -0.1, 0.0), (" धन्यवाद।", -0.2, 0.1), (" प्रशान", -1.2, 0.1))
    stt = GroqWhisperSTT("k", client=fake_groq({}, [(200, body)]))
    assert run(stt.transcribe(np.zeros(8000, dtype=np.float32)))[0] == "दो दूध"


def test_groq_rate_limit_falls_back_to_turbo():
    seen = {}
    stt = GroqWhisperSTT("k", client=fake_groq(seen, [(429, {"error": {"message": "slow"}}),
                                                     (200, groq_body((" कैश दिया", -0.2, 0.0)))]))
    assert run(stt.transcribe(np.zeros(8000, dtype=np.float32)))[0] == "कैश दिया"
    assert [form_fields(r)[0]["model"] for r in seen["requests"]] == \
        ["whisper-large-v3", "whisper-large-v3-turbo"]


def test_groq_both_models_limited_raises_429():
    stt = GroqWhisperSTT("k", client=fake_groq({}, [(429, {"error": {"message": "slow"}})]))
    with pytest.raises(STTError) as err:
        run(stt.transcribe(np.zeros(8000, dtype=np.float32)))
    assert err.value.status == 429


def test_provider_choice(monkeypatch):
    for k in ("SARVAM_API_KEY", "GROQ_API_KEY", "LLM_API_KEY", "STT_PROVIDER", "LLM_BASE_URL"):
        monkeypatch.delenv(k, raising=False)
    assert stt_provider(Settings.from_env()) is None
    monkeypatch.setenv("GROQ_API_KEY", "g")
    assert stt_provider(Settings.from_env()) == "groq"
    monkeypatch.setenv("SARVAM_API_KEY", "s")
    assert stt_provider(Settings.from_env()) == "sarvam"          # auto prefers Sarvam
    monkeypatch.setenv("STT_PROVIDER", "groq")
    assert stt_provider(Settings.from_env()) == "groq"
    monkeypatch.delenv("GROQ_API_KEY")
    monkeypatch.setenv("LLM_API_KEY", "llm")                       # Groq LLM key is reused
    assert Settings.from_env().groq_api_key == "llm"
