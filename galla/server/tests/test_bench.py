"""Speech-to-text hints, the test bench's recorder, truth.csv and scoring."""
import asyncio
import json
import re
import wave

import numpy as np

from app.bench.__main__ import Ctx, VARIANTS, score
from app.bench.recorder import LineRecorder
from app.bench.truth import (action_keys, edit_distance, prefill, read_script, read_truth,
                             speaker_score, sync_truth, word_keys, write_truth)
from app.config import Settings
from app.nlu.romanize import Romanizer
from app.stt import MAX_KEYTERMS, SarvamSTT, describe_stt, keyterm_list
from tests.test_stt import fake_sarvam, form_fields


# ------------------------------------------------------------------ hints
def test_hints_are_spoken_words_names_first(catalog):
    terms = keyterm_list(catalog, ["Ravi", "Sunita", "ravi"])
    assert terms[:2] == ["Ravi", "Sunita"]                 # names first, de-duplicated
    assert len(terms) <= MAX_KEYTERMS and len(set(t.lower() for t in terms)) == len(terms)
    for word in ("Maggi", "Parle-G", "dhaniya", "Surf Excel", "kadi patta"):
        assert word in terms
    assert not any(t[0].isupper() and " ml" in t for t in terms)      # no "Milk 500 ml" labels
    # every hint is a word the parser knows
    aliases = {a.lower().replace("-", " ") for i in catalog.items.values() for a in i.aliases}
    assert all(t.lower().replace("-", " ") in aliases for t in terms[2:])


def test_hints_never_crowd_out_every_item(catalog):
    many = [f"Name{i}" for i in range(40)]
    terms = keyterm_list(catalog, many)
    assert sum(t.startswith("Name") for t in terms) == 12
    assert "Maggi" in terms and len(terms) == MAX_KEYTERMS


def test_hints_are_read_for_every_clip():
    names = ["Ravi"]
    seen = {}
    stt = SarvamSTT("k", language="hi-IN", keyterms=lambda: names + ["Maggi"],
                    client=fake_sarvam(seen))
    asyncio.run(stt.transcribe(np.zeros(8000, np.float32)))
    names.append("Sunita")                                   # a new khata customer
    asyncio.run(stt.transcribe(np.zeros(8000, np.float32)))
    fields, _ = form_fields(seen["request"])
    assert json.loads(fields["keyterms"]) == ["Ravi", "Sunita", "Maggi"]


def test_codemix_text_is_romanized_and_v3_gets_no_hints(catalog):
    seen = {}
    body = {"transcript": "आधा kg चीनी, ₹20 का धनिया।", "language_code": "hi-IN"}
    stt = SarvamSTT("k", mode="codemix", language="hi-IN", keyterms=["Maggi"],
                    romanize=Romanizer.for_catalog(catalog), model="saaras:v3",
                    client=fake_sarvam(seen, body=body))
    text, _ = asyncio.run(stt.transcribe(np.zeros(8000, np.float32)))
    assert not re.search("[ऀ-ॿ]", text) and "sugar" in text and "coriander" in text   # catalog names -> parser words
    fields, _ = form_fields(seen["request"])
    assert fields["model"] == "saaras:v3" and "keyterms" not in fields
    assert describe_stt(stt)["mode"] == "codemix"


def test_rupee_sign_before_the_number(parser):
    acts = parser.parse("aadha kg cheeni, ₹20 ka dhaniya", "customer")
    got = {(a.item_id, a.qty, a.amount_inr) for a in acts}
    assert ("sugar", 0.5, None) in got and ("coriander", None, 20.0) in got


# ------------------------------------------------------------------ recorder
def test_recorder_saves_audio_clips_and_truth(tmp_path):
    rec = LineRecorder(str(tmp_path), {"stt": None}, name="s1")
    rec.audio(np.zeros(32000, np.float32))
    info = {"role": "customer", "key": "voice-1", "label": "Customer 1", "reason": "new",
            "score": 0.2, "scores": {}, "duration": 1.5}
    rec.line(1, 0.4, np.full(27200, 0.1, np.float32), 0.2, info, "SPEAKER_00")
    rec.text(1, "do doodh", "hi-IN", 312)
    rec.close()
    d = tmp_path / "s1"
    with wave.open(str(d / "session.wav")) as w:
        assert (w.getframerate(), w.getnframes()) == (16000, 32000)
    with wave.open(str(d / "clips" / "0001.wav")) as w:
        assert w.getnframes() == 27200
    lines = json.loads((d / "lines.json").read_text())["lines"]
    assert lines[0]["text"] == "do doodh" and lines[0]["diarizer_label"] == "SPEAKER_00"
    truth = read_truth(d)
    assert truth["0001"]["galla_who"] == "Customer 1" and truth["0001"]["galla_heard"] == "do doodh"


def test_a_session_where_nobody_spoke_is_not_kept(tmp_path):
    rec = LineRecorder(str(tmp_path), {}, name="quiet")
    rec.audio(np.zeros(1600, np.float32))
    rec.close()
    assert not (tmp_path / "quiet").exists()


def test_truth_keeps_what_you_wrote(tmp_path):
    lines = [{"id": 1, "at_s": 0.0, "dur_s": 1.0, "who": {"label": "Customer 1"}, "text": "x"}]
    rows = sync_truth(tmp_path, lines)
    rows["0001"].update(who="A", said="do doodh")
    write_truth(tmp_path, rows)
    lines[0]["text"] = "y"
    lines.append({"id": 2, "at_s": 2.0, "dur_s": 1.0, "who": {"label": "Shopkeeper"}, "text": "z"})
    rows = sync_truth(tmp_path, lines)
    assert (rows["0001"]["who"], rows["0001"]["said"], rows["0001"]["galla_heard"]) == \
        ("A", "do doodh", "y")
    assert rows["0002"]["who"] == ""


def test_script_prefill(tmp_path, catalog):
    script = tmp_path / "script.txt"
    script.write_text("# comment\nA: Bhaiya, do doodh packet aur ek Maggi dena\n"
                      "shop: Ravi bhaiya ke khaate mein likh do\n", encoding="utf-8")
    lines = read_script(script)
    rows = {"0001": {"who": "", "said": ""}, "0002": {"who": "", "said": ""},
            "0003": {"who": "B", "said": "kept"}}
    heard = {"0001": ["Bhaiya, doodh, doodh aur ek Maggi dena."],
             "0002": ["Oom."], "0003": ["Ravivar ke khate mein likh do"]}
    r = Romanizer.for_catalog(catalog)
    assert prefill(rows, heard, lines, lambda t: " ".join(word_keys(t, r))) == 1
    assert rows["0001"]["who"] == "A" and "check" in rows["0001"]["note"]
    assert rows["0002"]["said"] == "" and rows["0003"]["said"] == "kept"


# ------------------------------------------------------------------ scoring
def test_word_keys_forgive_spelling_and_number_style(catalog):
    r = Romanizer.for_catalog(catalog)
    assert word_keys("do doodh, ek Maggi", r, catalog) == word_keys("2 dudh ek maggi", r, catalog)
    assert word_keys("दो दूध", r, catalog) == word_keys("do doodh", r, catalog) == ["2", "#milk_500ml"]
    assert word_keys("kadi patta", r, catalog) == word_keys("curry leaves", r, catalog)
    assert word_keys("theek hai, lao", r) == word_keys("thik hai laao", r)
    assert edit_distance(["a", "b", "c"], ["a", "c"]) == 1


def test_speaker_score_counts_splits_and_merges():
    pairs = [("shop", "shop", "shop"), ("A", "customer", "k1"), ("A", "customer", "k1"),
             ("A", "customer", "k2"),                  # A split across two keys
             ("B", "customer", "k1"),                  # B merged into A's key
             ("B", "unknown", None), ("shop", "customer", "k3")]
    r = speaker_score(pairs)
    assert r["mapping"] == {"k1": "a"}                 # k1 is A's; B has no key of their own
    assert r["right"] == 3 and r["unknown"] == 1 and r["role_right"] == 5


def test_score_cart_lines_and_noise(catalog, parser):
    r = Romanizer.for_catalog(catalog)
    lines = [{"id": i, "clip": f"clips/{i:04d}.wav", "at_s": float(i), "dur_s": 1.0,
              "who": {"role": "customer", "key": "k1", "label": "Customer 1"}}
             for i in (1, 2, 3)]
    truth = {"0001": {"who": "A", "said": "do doodh aur ek Maggi"},
             "0002": {"who": "A", "said": "Ravi ke khaate mein likh do"},
             "0003": {"who": "-", "said": "-"}}
    results = {"variants": {
        "sarvam": {"clips": {"0001": {"text": "Do doodh aur ek Maggi.", "ms": 300},
                             "0002": {"text": "Ravivar ke khate mein likh do", "ms": 350},
                             "0003": {"text": "Chaliye.", "ms": 280}}},
        "groq": {"clips": {"0001": {"text": "doo dood aur ek maggi", "ms": 600},
                           "0002": {"text": "", "error": "429", "ms": 50},
                           "0003": {"text": "ek Maggi", "ms": 500}}}}}
    sc = score(lines, truth, results, ["sarvam", "groq"], {}, parser, r, "live")
    s, g = sc["stt"]["sarvam"], sc["stt"]["groq"]
    assert (s["cart_right"], s["cart_lines"], s["phantom_cart"], s["phantom_text"]) == (1, 2, 0, 1)
    assert g["phantom_cart"] == 1 and g["errors"] == 1 and g["p50"] == 550
    assert sc["per_clip"]["0001"]["sarvam"]["ok"] is True
    assert sc["per_clip"]["0002"]["sarvam"]["ok"] is False       # Ravivar is not Ravi
    assert sc["speakers"]["live"]["clips"] == 2


def test_every_variant_builds(catalog):
    s = Settings.from_env()
    s.sarvam_api_key = s.groq_api_key = "k"
    ctx = Ctx(s, catalog, Romanizer.for_catalog(catalog), keyterm_list(catalog))
    for v in VARIANTS.values():
        stt = v.make(ctx)
        assert describe_stt(stt)["provider"] == v.provider
        asyncio.run(stt.aclose())
    assert action_keys([]) == []
