"""The speaker layer on real voices, with the real models.

Needs the two voice models (in the Docker image at /models) and a folder of test recordings:
sherpa-onnx's speaker test clips of two men, `fangjun-*.wav` and `leijun-*.wav`
(https://github.com/csukuangfj/sr-data). Skipped when either is missing:

    GALLA_TEST_AUDIO=/path/to/clips SPEAKER_MODEL_DIR=/models pytest tests/test_speaker_audio.py
"""
import asyncio
import os
from pathlib import Path

import numpy as np
import pytest

from app.pipeline import Galla
from app.speaker import service as service_mod
from app.speaker.models import SAMPLE_RATE, read_wav
from app.speaker.service import LiveListener, VoiceService

AUDIO = Path(os.environ.get("GALLA_TEST_AUDIO", "/testaudio"))
MODELS = os.environ.get("SPEAKER_MODEL_DIR", "/models")
NEEDED = ["fangjun-sr-1.wav", "fangjun-sr-2.wav", "fangjun-test-sr-1.wav", "leijun-sr-1.wav",
          "leijun-test-sr-1.wav"]

pytestmark = pytest.mark.skipif(
    not all((AUDIO / f).is_file() for f in NEEDED) or not VoiceService(MODELS, "/tmp").ready,
    reason="needs test recordings (GALLA_TEST_AUDIO) and voice models (SPEAKER_MODEL_DIR)")

GAP = np.zeros(int(1.0 * SAMPLE_RATE), dtype=np.float32)


@pytest.fixture
def svc(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "ENROLL_MIN_SPEECH_S", 4.0)   # test clip is only 5 s,
    monkeypatch.setattr(service_mod, "ENROLL_PIECE_S", 1.5)        # so use shorter pieces
    s = VoiceService(MODELS, str(tmp_path))
    q = s.enroll(read_wav(str(AUDIO / "fangjun-sr-2.wav")))          # fangjun = shopkeeper
    assert q["consistency"] > 0.5
    return s


def conversation():
    """shop, customer, shop, customer, with 1 s gaps. Returns audio and who spoke when."""
    parts, spans, t = [], [], 0.0
    for who, name in [("shop", "fangjun-sr-1.wav"), ("cust", "leijun-sr-1.wav"),
                      ("shop", "fangjun-test-sr-1.wav"), ("cust", "leijun-test-sr-1.wav")]:
        x = read_wav(str(AUDIO / name))
        spans.append((who, t, t + len(x) / SAMPLE_RATE))
        parts += [x, GAP]
        t += (len(x) + len(GAP)) / SAMPLE_RATE
    return np.concatenate(parts), spans


def who_at(spans, mid):
    return next(w for w, a, b in spans if a - 0.3 <= mid <= b + 0.3)


def test_enrolment_is_saved_and_reloaded(svc, tmp_path):
    again = VoiceService(MODELS, str(tmp_path))
    assert again.gallery.shop is not None
    assert len(again.gallery.shop.exemplars) == len(svc.gallery.shop.exemplars)


def test_recording_is_labelled_shop_and_one_customer(svc):
    audio, spans = conversation()
    res = svc.label_recording(audio)
    assert res["segments"], "no speech found"
    for d in res["segments"]:
        truth = who_at(spans, (d["start"] + d["end"]) / 2)
        if d["role"] == "unknown":
            assert d["duration"] < 1.0, d          # only short clips may stay unknown
        elif truth == "shop":
            assert d["role"] == "shop", d
        else:
            assert (d["role"], d["key"]) == ("customer", "voice-1"), d
    labels = {s["label"] for s in res["speakers"]}
    assert {"Shopkeeper", "Customer 1"} <= labels and "Customer 2" not in labels


class ScriptedSTT:
    name = "fake"

    def __init__(self):
        self.calls = 0

    async def transcribe(self, samples):
        self.calls += 1
        return "oru Maggi", "ta-IN"


def test_live_mic_fills_the_right_cart(svc):
    """Stream the conversation like a mic (100 ms chunks): the customer's voice owns the cart."""
    audio, spans = conversation()
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
    galla = Galla(":memory:", reply_lang="en-IN")
    published = []

    async def publish(events):
        published.extend(events)

    async def run():
        stt = ScriptedSTT()
        lis = LiveListener(svc, galla, publish, stt)
        chunk = SAMPLE_RATE // 10 * 2
        for i in range(0, len(pcm), chunk):
            await lis.feed(pcm[i:i + chunk])
        await lis.close()
        return stt

    stt = asyncio.run(run())
    segs = [d for t, d in published if t == "speaker.segment"]
    assert stt.calls == len(segs) >= 4
    carts = galla.engine.open_carts()
    assert len(carts) == 1 and carts[0].customer_key == "voice-1"
    assert [l.item_id for l in carts[0].lines] == ["maggi"]
    roles = [e["speaker_role"] for e in galla.transcript]
    assert "shop" in roles and "customer" in roles


@pytest.mark.parametrize("level,hiss", [(0.4, 0.0), (0.6, 0.002)])
def test_quiet_customer_is_still_heard(svc, level, hiss):
    """A customer a step back from the mic (quieter by 4-8 dB, light room hiss). Speech
    detection used to drop them; auto-gain in front of the detector keeps them. (A quiet
    customer in loud noise, under ~6 dB above it, is still missed: a limit, not a bug.)"""
    audio, spans = conversation()
    rng = np.random.default_rng(0)
    for who, a, b in spans:
        if who == "cust":
            audio[int(a * SAMPLE_RATE):int(b * SAMPLE_RATE)] *= level
    audio = audio + rng.normal(0, hiss, len(audio)).astype(np.float32)
    res = svc.label_recording(audio)
    last_cust = spans[-1]
    heard = [d for d in res["segments"] if d["end"] > last_cust[1]]
    assert sum(d["duration"] for d in heard) > 5.0, res["segments"]
    assert all(d["role"] != "shop" for d in heard)
