"""pyannote live: turns -> labels -> Galla speakers, and the stream protocol (fake server)."""
import asyncio
import json

import httpx
import numpy as np

from app.speaker.gallery import Thresholds
from app.speaker.pyannote_live import CHUNK, PyannoteLive, SpeakerMap, Timeline


def unit(v):
    v = np.asarray(v, dtype=np.float32)
    return v / np.linalg.norm(v)


# ------------------------------------------------------------------ timeline
def test_speaker_with_most_overlap_wins():
    tl = Timeline()
    tl.started("SPEAKER_00", 0.0)
    tl.ended("SPEAKER_00", 3.0)
    tl.started("SPEAKER_01", 3.6)
    tl.heard(5.0)                                   # SPEAKER_01 still talking
    assert tl.speaker_at(0.2, 2.8) == "SPEAKER_00"
    assert tl.speaker_at(2.8, 4.8) == "SPEAKER_01"   # 1.2 s of 01 beats 0.2 s of 00
    assert tl.speaker_at(3.1, 3.5) is None           # nobody in the gap


def test_pieces_cut_a_line_where_the_speaker_changes():
    tl = Timeline()
    for spk, a, b in [("A", 0.0, 0.5), ("A", 0.5, 1.2), ("B", 1.3, 2.0), ("B", 2.0, 2.6),
                      ("A", 2.6, 2.75), ("B", 2.8, 3.4)]:
        tl.add(spk, a, b)
    p = tl.pieces(0.0, 3.6)
    assert [x[0] for x in p] == ["A", "B"]          # A's stray 0.15 s word stays with B
    assert (p[0][1], p[0][2], p[1][2]) == (0.0, 1.25, 3.6)     # cut mid-gap, ends kept
    both = Timeline()
    both.add("A", 0.0, 2.0)
    both.add("B", 1.5, 3.0)                         # B starts while A is still talking
    assert both.pieces(0.0, 3.0) == [("A", 0.0, 1.5), ("B", 1.5, 3.0)]
    assert Timeline().pieces(0, 1) == []


# ------------------------------------------------------------------ speaker map
def test_shopkeeper_label_customers_and_short_lines():
    m = SpeakerMap(Thresholds(), shop_enrolled=True, tag="t")
    assert m.decide("S1", None, 0, 0.4).role == "unknown"        # too short to compare yet
    d = m.decide("S0", 0.2, 1, 3)
    assert (d.role, d.label) == ("customer", "Customer 1")
    assert m.decide("S1", 0.9, 4, 6).role == "shop"
    assert m.decide("S1", None, 7, 7.5).role == "shop"            # short, but pyannote knows it
    d2 = m.decide("S2", 0.1, 8, 10)
    assert (d2.label, d2.key != d.key) == ("Customer 2", True)
    assert m.decide("S0", None, 11, 11.6).key == d.key            # same voice, same cart


def test_voiceprint_overrules_a_wrong_pyannote_group():
    m = SpeakerMap(Thresholds(), shop_enrolled=True, tag="t")
    tara = unit([1, 0.1, 0])
    m.decide("S0", 0.9, 0, 2)                                     # S0 is the shopkeeper
    first = m.decide("S2", 0.3, 3, 5, tara)
    again = m.decide("S0", 0.3, 6, 8, unit([1, 0.12, 0]))         # grouped with shop by mistake
    assert (again.role, again.key, again.reason) == ("customer", first.key, "pyannote+voiceprint")
    strong = m.decide("S2", 0.8, 9, 11)                           # sounds just like the shopkeeper
    assert strong.role == "shop"


def test_a_customer_under_the_shopkeepers_label_is_split_off():
    """pyannote reused the shopkeeper's label for a customer (seen in testing)."""
    m = SpeakerMap(Thresholds(), shop_enrolled=True, tag="t")
    m.decide("S0", 0.85, 0, 2)                                    # the shopkeeper
    a = m.decide("S0", 0.37, 3, 5, unit([0, 1, 0]))               # a new voice, same label
    assert (a.role, a.reason) == ("customer", "pyannote+voiceprint")
    assert m.decide("S0", 0.36, 6, 8, unit([0.05, 1, 0])).key == a.key
    assert m.decide("S0", 0.8, 9, 11).role == "shop"              # the shopkeeper still is
    for t in (12, 15, 18):
        assert m.decide("S1", 0.9, t, t + 2).role == "shop"       # pyannote moves the shop
    assert m.decide("S0", None, 21, 21.6).key == a.key            # S0 is now that customer


def test_cam_splits_two_customers_pyannote_merged():
    m = SpeakerMap(Thresholds(), shop_enrolled=True, tag="t")
    ravi = m.decide("S1", 0.2, 0, 2, unit([1, 0.1, 0]))
    sita = m.decide("S1", 0.1, 3, 5, unit([0, 1, 0.1]))           # same label, another voice
    assert (sita.role, sita.reason) == ("customer", "pyannote+voiceprint")
    assert sita.key != ravi.key
    assert m.decide("S1", 0.2, 6, 8, unit([1, 0.05, 0.05])).key == ravi.key
    assert m.decide("S1", 0.1, 9, 11, unit([0.05, 1, 0])).key == sita.key
    assert m.decide("S1", None, 12, 12.6).key == sita.key          # short: the label's last voice


def test_cam_keeps_a_customer_pyannote_relabelled():
    m = SpeakerMap(Thresholds(), shop_enrolled=True, tag="t")
    first = m.decide("S1", 0.2, 0, 2, unit([1, 0.1, 0]))
    again = m.decide("S4", 0.2, 30, 32, unit([1, 0, 0.1]))        # new label, same voice
    assert (again.key, again.reason) == (first.key, "pyannote+voiceprint")
    assert m.decide("S4", None, 33, 33.5).key == first.key        # short lines follow it
    assert m.decide("S5", 0.1, 40, 42, unit([0, 0, 1])).key != first.key
    assert m.decide("S1", 0.2, 43, 44.5, unit([1, 0.1, 0.05])).reason == "pyannote"


def test_cam_needs_to_be_sure_before_joining_two_labels():
    """Two different voices that sound a bit alike (0.6) stay apart."""
    m = SpeakerMap(Thresholds(), shop_enrolled=True, tag="t")
    a = m.decide("S1", 0.2, 0, 2, unit([1, 0, 0]))
    c = m.decide("S2", 0.2, 3, 5, unit([0.6, 0.8, 0]))             # 0.6 against A
    assert c.key != a.key and c.reason == "pyannote"


def test_without_enrolled_shopkeeper_everyone_is_a_customer():
    m = SpeakerMap(Thresholds(), shop_enrolled=False, tag="t")
    assert m.decide("S0", None, 0, 0.5).role == "customer"


def test_fallback_continues_the_last_speaker():
    m = SpeakerMap(Thresholds(), shop_enrolled=True, tag="t")
    d = m.decide("S0", 0.1, 0, 2)
    assert m.fallback(None, 2.3, 2.6).key == d.key
    assert m.fallback(None, 9.0, 9.4).role == "unknown"
    assert m.fallback(0.9, 9.5, 11).role == "shop"


# ------------------------------------------------------------------ stream protocol
class FakeWS:
    def __init__(self, messages):
        self.sent = []
        self._q: asyncio.Queue = asyncio.Queue()
        for msg in messages:
            self._q.put_nowait(json.dumps(msg))

    async def send(self, data):
        self.sent.append(data)
        if isinstance(data, str) and "end_of_stream" in data:
            await self._q.put(None)

    def __aiter__(self):
        return self

    async def __anext__(self):
        m = await self._q.get()
        if m is None:
            raise StopAsyncIteration
        return m

    async def close(self):
        pass


def fake_http(seen, status=200):
    def handler(request):
        seen.append(request)
        if status != 200:
            return httpx.Response(status, json={"message": "Subscription is required"})
        return httpx.Response(200, json={"id": "abc", "url": "wss://fake/stream"})
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def test_stream_sends_100ms_chunks_and_labels_lines():
    async def go():
        ws = FakeWS([
            {"type": "diarization_speaker_start", "data": {"timestamp": 0.0, "speaker": "SPEAKER_00"}},
            {"type": "diarization_speaker_end", "data": {"timestamp": 1.0, "speaker": "SPEAKER_00"}},
            {"type": "heartbeat", "data": {"stream_duration": 1.2, "last_predicted_timestamp": 1.2}},
        ])
        urls, seen, states = [], [], []

        async def connect(url, **kw):
            urls.append(url)
            return ws

        async def publish(evs):
            states.extend(d["state"] for t, d in evs if t == "diarizer.state")

        pya = PyannoteLive("sk-test", client=fake_http(seen), connect=connect, publish=publish)
        await pya.start()
        for _ in range(100):
            if pya.live:
                break
            await asyncio.sleep(0.01)
        await pya.feed(np.zeros(4000, np.float32), at_sample=16000)   # stream starts 1 s in
        await asyncio.sleep(0.05)
        label = await pya.speaker_for(1.1, 1.9)        # listener time = 1 s + stream time
        await pya.close()
        return ws, urls, seen, states, pya, label

    ws, urls, seen, states, pya, label = asyncio.run(go())
    assert urls == ["wss://fake/stream"]
    req = seen[0]
    assert req.headers["authorization"] == "Bearer sk-test" and str(req.url).endswith("/v1/live")
    assert json.loads(req.content)["heartbeat"]["enabled"] is True
    audio = [m for m in ws.sent if isinstance(m, bytes)]
    assert len(audio) == 2 and all(len(m) == CHUNK * 4 for m in audio)   # 4000 samples -> 2 chunks
    assert pya.offset == 16000 and label == "SPEAKER_00"
    assert ws.sent[-1] == json.dumps({"type": "end_of_stream"})
    assert states[:2] == ["connecting", "live"]


def test_refused_stream_reports_failed():
    async def go():
        states = []

        async def publish(evs):
            states.extend((d["state"], d["error"]) for t, d in evs if t == "diarizer.state")

        pya = PyannoteLive("bad", client=fake_http([], status=402), publish=publish)
        await pya.start()
        await asyncio.sleep(0.1)
        assert await pya.speaker_for(0, 1) is None
        await pya.close()
        return pya, states

    pya, states = asyncio.run(go())
    assert any(s == "failed" and "402" in e for s, e in states)
