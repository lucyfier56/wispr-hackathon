"""Whisper's Devanagari becomes the romanized Hinglish the rules parser reads."""
import pytest

from app.catalog import Catalog
from app.nlu.romanize import Romanizer, loose, romanize_word
from app.nlu.rules_parser import RulesParser


@pytest.fixture(scope="module")
def catalog():
    return Catalog.load()


@pytest.fixture(scope="module")
def rom(catalog):
    return Romanizer.for_catalog(catalog)


@pytest.mark.parametrize("deva,latin", [
    ("कितना", "kitna"),        # silent medial schwa
    ("दूध", "doodh"),          # silent final schwa
    ("समझ", "samajh"),
    ("पंद्रह", "pandrah"),     # anusvara, cluster
    ("दर्जन", "darjan"),
    ("चाहिए", "chaahiye"),     # glide between i and e
    ("नहीं", "nahin"),
    ("में", "mein"),
    ("हाँ", "haan"),
    ("चीनी", "cheeni"),        # final long vowel written short
    ("आधा", "aadha"),
    ("डेढ़", "derh"),          # nukta
    ("पत्र", "patra"),         # final schwa kept after a cluster
])
def test_letters(deva, latin):
    assert romanize_word(deva) == latin


def test_latin_and_digits_pass_through(rom):
    assert rom("2 Maggi, ₹20 UPI") == "2 Maggi, ₹20 UPI"
    assert rom("२० रुपये") == "20 rupaye"


def test_snaps_to_parser_spelling(rom):
    assert rom("चाहिए") == "chahiye"
    assert rom("ग्यारह") == "gyarah"
    assert loose("chaahiye") == loose("chahiye")


def test_catalog_names_and_loanwords(rom):
    assert rom("मैगी") == "maggi"
    assert rom("कैश दिया।") == "cash diya."
    assert rom("पारले-जी") == rom("पारले जी") != "paarle ji"


@pytest.mark.parametrize("heard,expect", [
    # Real Groq whisper-large-v3 outputs for synthetic Hindi counter speech.
    ("घ्या, दू दूद, और एक मैगी देना।", [("add_item", "milk_500ml", 2.0), ("add_item", "maggi", 1.0)]),
    ("आधा किलो चीनी, 20 रुपे का धन्या.", [("add_item", "sugar", 0.5), ("add_item", "coriander", None)]),
    ("दाल नहीं चाहिए।", [("remove_item", "toor_dal", None)]),
    ("काश दिया।", [("close_cart", None, None)]),
    ("पाव किलो अगरक और दो साबुन,", [("add_item", "ginger", 0.25), ("add_item", "soap", 2.0)]),
    ("एक पारले जी, दू कुरकुरे.", [("add_item", "biscuit_parleg", 1.0), ("add_item", "kurkure", 2.0)]),
])
def test_whisper_lines_parse(rom, catalog, heard, expect):
    acts = RulesParser(catalog).parse(rom(heard), "customer")
    assert [(a.type, a.item_id, a.qty) for a in acts] == expect


def test_noise_words_add_nothing(rom, catalog):
    for heard in ("प्राप्त", "प्रभाव", "प्रशान पर प्रशान"):
        assert all(a.type == "ignore" for a in RulesParser(catalog).parse(rom(heard), "customer"))
