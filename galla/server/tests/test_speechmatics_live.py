"""Speechmatics realtime: the protocol (fake server), enrolment, and SHOPKEEPER labels."""
import asyncio
import json

import numpy as np

from app.speaker.gallery import Thresholds
from app.speaker.pyannote_live import SpeakerMap
from app.speaker.speechmatics_live import (CHUNK, SHOP_LABEL, SpeechmaticsLive, enroll,
                                           load_shop_ids, save_shop_ids, start_message)


def word(text, a, b, spk):
    return {"type": "word", "start_time": a, "end_time": b,
            "alternatives": [{"content": text, "confidence": 0.9, "speaker": spk}]}


def final(words, end):
    return {"message": "AddTranscript", "metadata": {"start_time": 0, "end_time": end},
            "results": words}


class FakeWS:
    """Answers StartRecognition, then plays `script` messages; EndOfStream ends it."""

    def __init__(self, script, after_eos=()):
        self.sent = []
        self.headers = None
        self._q: asyncio.Queue = asyncio.Queue()
        self._script = script
        self._after = list(after_eos)

    async def send(self, data):
        self.sent.append(data)
        if isinstance(data, str):
            m = json.loads(data)
            if m["message"] == "StartRecognition":
                await self._q.put(json.dumps({"message": "RecognitionStarted", "id": "x"}))
                for s in self._script:
                    await self._q.put(json.dumps(s))
            elif m["message"] == "EndOfStream":
                for s in self._after:
                    await self._q.put(json.dumps(s))
                await self._q.put(json.dumps({"message": "EndOfTranscript"}))
                await self._q.put(None)

    async def recv(self):
        m = await self._q.get()
        if m is None:
            raise ConnectionError("closed")
        return m

    def __aiter__(self):
        return self

    async def __anext__(self):
        m = await self._q.get()
        if m is None:
            raise StopAsyncIteration
        return m

    async def close(self):
        pass


def test_start_message_matches_the_docs():
    m = start_message("hi", "enhanced", ["id1"])
    assert m["message"] == "StartRecognition"
    assert m["audio_format"] == {"type": "raw", "encoding": "pcm_s16le", "sample_rate": 16000}
    tc = m["transcription_config"]
    assert (tc["language"], tc["model"], tc["diarization"]) == ("hi", "enhanced", "speaker")
    assert 0.7 <= tc["max_delay"] <= 4
    assert tc["speaker_diarization_config"]["speakers"] == [
        {"label": SHOP_LABEL, "speaker_identifiers": ["id1"]}]
    assert "speaker_diarization_config" not in start_message("hi", "enhanced")["transcription_config"]
    sdc = start_message("hi", "enhanced", sensitivity=0.8, prefer_current=False)[
        "transcription_config"]["speaker_diarization_config"]
    assert sdc == {"speaker_sensitivity": 0.8, "prefer_current_speaker": False}


def test_stream_labels_lines_with_final_words():
    async def go():
        ws = FakeWS([final([word("do", 0.1, 0.4, "S1"), word("doodh", 0.4, 0.9, "S1")], 1.0),
                     final([word("haan", 1.5, 1.9, SHOP_LABEL)], 2.0),
                     {"message": "AddPartialTranscript", "metadata": {},
                      "results": [word("bas", 2.5, 2.8, "S2")]}])
        seen = {}

        async def connect(url, **kw):
            seen["url"], seen["headers"] = url, kw["additional_headers"]
            return ws

        sm = SpeechmaticsLive("sk", connect=connect, shop_ids=["id1"])
        await sm.start()
        for _ in range(100):
            if sm.live:
                break
            await asyncio.sleep(0.01)
        await sm.feed(np.zeros(4000, np.float32), at_sample=16000)   # starts 1 s in
        await asyncio.sleep(0.05)
        a = await sm.speaker_for(1.1, 1.9)                 # listener time = 1 s + stream time
        b = await sm.speaker_for(2.5, 2.9, timeout=0.2)
        c = await sm.speaker_for(3.6, 3.9, timeout=0.2)    # not final yet: the partial word
        await sm.close()
        return ws, seen, a, b, c

    ws, seen, a, b, c = asyncio.run(go())
    assert seen["url"].startswith("wss://") and seen["headers"]["Authorization"] == "Bearer sk"
    assert (a, b, c) == ("S1", SHOP_LABEL, "S2")
    audio = [m for m in ws.sent if isinstance(m, bytes)]
    assert len(audio) == 2 and all(len(m) == CHUNK * 2 for m in audio)    # 16-bit, 100 ms
    assert json.loads(ws.sent[-1]) == {"message": "EndOfStream", "last_seq_no": 2}


def test_enrolment_keeps_the_main_voice(tmp_path):
    async def go():
        ws = FakeWS([final([word("namaste", 0, 1, "S1"), word("ji", 1, 1.3, "S1"),
                            word("haan", 2, 2.3, "S2")], 2.5)],
                    after_eos=[{"message": "SpeakersResult", "speakers": [
                        {"label": "S1", "speaker_identifiers": ["shop-id"]},
                        {"label": "S2", "speaker_identifiers": ["other-id"]}]}])

        async def connect(url, **kw):
            return ws
        return await enroll("sk", np.zeros(3200, np.float32), connect=connect, speed=100), ws

    ids, ws = asyncio.run(go())
    assert ids == ["shop-id"]
    assert json.loads(ws.sent[0])["transcription_config"]["speaker_diarization_config"] == \
        {"get_speakers": True}
    save_shop_ids(str(tmp_path), ids, "hi")
    assert load_shop_ids(str(tmp_path)) == ["shop-id"] and load_shop_ids("/nonexistent") == []


def test_speechmatics_shopkeeper_label_is_trusted_but_checked():
    m = SpeakerMap(Thresholds(), shop_enrolled=True, tag="t", name="speechmatics",
                   shop_label=SHOP_LABEL)
    assert m.decide(SHOP_LABEL, None, 0, 0.6).role == "shop"         # short, never scored: trusted
    d = m.decide("S1", 0.2, 1, 3)
    assert (d.role, d.reason) == ("customer", "speechmatics")
    # labelled SHOPKEEPER but clearly someone else on a long line: the voiceprint wins
    assert m.decide(SHOP_LABEL, 0.2, 4, 6).role != "shop"
