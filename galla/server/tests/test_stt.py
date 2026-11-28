"""The Sarvam request is built the way the docs describe (checked against a fake server)."""
import asyncio
import io
import json
import wave

import httpx
import numpy as np
import pytest

from app.stt import SarvamSTT, STTError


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
