"""Speaker matching rules, with made-up voiceprints (no model needed).

Each fake person is a random direction in 192 dimensions; a clip is that direction plus
noise. With this noise, clips of the same person score about 0.7 and different people
about 0.0, like long clips with the real model.
"""
import numpy as np
import pytest

from app.speaker.gallery import SHOP, Gallery, Thresholds, Voice, unit

DIM = 192


@pytest.fixture
def people():
    rng = np.random.default_rng(7)
    base = {name: unit(rng.normal(size=DIM)) for name in ("shop", "ravi", "meena", "arjun")}

    def clip(name, noise=0.65):
        return unit(base[name] + noise * unit(rng.normal(size=DIM)))
    clip.base = base
    clip.rng = rng
    return clip


@pytest.fixture
def g(people):
    gal = Gallery(Thresholds())
    gal.enroll_shop([people("shop", 0.4) for _ in range(8)], seconds=40.0)
    return gal


def say(g, people, name, t, dur=2.0, noise=0.65):
    return g.decide(people(name, noise) if name else None, t, t + dur)


def test_enrolled_shopkeeper_is_recognised(g, people):
    d = say(g, people, "shop", 0)
    assert (d.role, d.key, d.reason) == ("shop", SHOP, "match")
    assert d.score > 0.5


def test_new_customers_get_their_own_keys(g, people):
    a = say(g, people, "ravi", 0)
    b = say(g, people, "meena", 5)
    assert (a.role, a.key, a.reason) == ("customer", "voice-1", "new")
    assert (b.role, b.key, b.reason) == ("customer", "voice-2", "new")
    assert a.label == "Customer 1"


def test_returning_customer_keeps_key_across_turns(g, people):
    say(g, people, "ravi", 0)
    say(g, people, "meena", 5)
    say(g, people, "shop", 9)
    again = [say(g, people, "ravi", 20 + 10 * i) for i in range(5)]
    assert all(d.key == "voice-1" and d.reason == "match" for d in again)
    assert len(g.customers()) == 2


def test_customer_voice_learns_more_examples(g, people):
    say(g, people, "ravi", 0)
    for i in range(20):
        say(g, people, "ravi", 10 + 5 * i)
    v = g.voices["voice-1"]
    assert len(v.exemplars) == g.t.max_exemplars          # capped
    assert v.clips == 21


def test_very_short_clip_continues_the_last_speaker(g, people):
    say(g, people, "ravi", 0, dur=2.0)                       # ends at 2.0
    d = g.decide(None, 2.3, 2.6)                             # "haan", 0.3 s, too short to embed
    assert (d.key, d.reason) == ("voice-1", "continued")


def test_very_short_clip_after_a_pause_is_unknown(g, people):
    say(g, people, "ravi", 0, dur=2.0)
    d = g.decide(None, 6.0, 6.3)
    assert (d.role, d.key, d.reason) == ("unknown", None, "short")


def test_short_clip_needs_a_strong_match(g, people):
    d = say(g, people, "shop", 10, dur=0.8, noise=0.3)       # clear voice, 0.8 s
    assert (d.key, d.reason) == (SHOP, "match")


def test_short_unfamiliar_clip_does_not_create_a_customer(g, people):
    d = say(g, people, "arjun", 10, dur=1.0)                 # new voice but only 1 s
    assert d.role == "unknown" and d.reason == "short"
    assert g.customers() == []


def test_in_between_score_is_uncertain(people):
    gal = Gallery(Thresholds())
    gal.enroll_shop([people.base["shop"]])
    rng = people.rng
    # a voice that is partly like the shopkeeper: score ~0.42, between new (0.35) and match (0.5)
    mixed = unit(0.42 * people.base["shop"] + np.sqrt(1 - 0.42 ** 2) * unit(rng.normal(size=DIM)))
    d = gal.decide(mixed, 100, 102)
    assert (d.role, d.reason) == ("unknown", "uncertain")
    assert 0.35 <= d.score < 0.5


def test_unsure_clip_right_after_someone_continues_them(people):
    gal = Gallery(Thresholds())
    gal.enroll_shop([people.base["shop"]])
    gal.decide(people("ravi"), 0, 2)                          # voice-1, ends at 2.0
    rng = people.rng
    v1 = gal.voices["voice-1"].centroid
    near = unit(0.45 * v1 + np.sqrt(1 - 0.45 ** 2) * unit(rng.normal(size=DIM)))
    d = gal.decide(near, 2.4, 3.6)
    assert (d.key, d.reason) == ("voice-1", "continued")


def test_two_similar_voices_are_ambiguous(people):
    gal = Gallery(Thresholds())
    for n in (1, 2):                                          # two near-identical voices
        e = unit(people.base["ravi"] + 0.15 * unit(people.rng.normal(size=DIM)))
        gal.voices[f"voice-{n}"] = Voice(f"voice-{n}", "customer", n, [e], e, 0, 0)
    d = gal.decide(people.base["ravi"], 100, 102)
    assert (d.role, d.reason) == ("unknown", "ambiguous")


def test_customers_are_forgotten_after_a_while(g, people):
    say(g, people, "ravi", 0)
    say(g, people, "shop", 25 * 60)
    assert g.customers() == []
    assert g.shop is not None


def test_customer_limit_drops_the_quietest(people):
    gal = Gallery(Thresholds(max_customers=2))
    gal.decide(people("ravi"), 0, 2)
    gal.decide(people("meena"), 10, 12)
    gal.decide(people("arjun"), 20, 22)
    assert sorted(v.key for v in gal.customers()) == ["voice-2", "voice-3"]


def test_reset_keeps_the_shopkeeper(g, people):
    say(g, people, "ravi", 0)
    g.reset_customers()
    assert g.customers() == [] and g.shop is not None
    assert say(g, people, "meena", 10).key == "voice-1"


def test_label_recording_gallery_is_separate(g, people):
    say(g, people, "ravi", 0)
    copy = g.copy_with_shop_only()
    assert copy.customers() == [] and copy.shop is not None
    copy.decide(people("meena"), 0, 2)
    assert [v.key for v in g.customers()] == ["voice-1"]
