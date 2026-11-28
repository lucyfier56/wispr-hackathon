import json
from pathlib import Path

import pytest

from app.catalog import Catalog
from app.demo import speaker_of
from app.ledger import day_bounds
from app.nlu.rules_parser import RulesParser
from app.pipeline import Galla

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios"
T0 = day_bounds()[0] + 10 * 3600   # 10 am today, IST


@pytest.fixture(scope="session")
def catalog():
    return Catalog.load()


@pytest.fixture
def parser(catalog):
    return RulesParser(catalog)


@pytest.fixture
def galla():
    return Galla(":memory:", reply_lang="en-IN", clock=lambda: T0)


def play(galla, name):
    """Run a scenario synchronously; returns every event and every spoken reply."""
    data = json.loads((SCENARIOS / f"{name}.json").read_text(encoding="utf-8"))
    events, said = [], []
    for ev in data["events"]:
        at = T0 + ev["t"]
        if ev.get("type") == "payment":
            out = galla.process_payment(ev["amount"], source="demo", at=at)
        else:
            role, key = speaker_of(ev["speaker"])
            out = galla.process_utterance(role, ev["text"], key, ev.get("lang"), at=at)
        events.extend(out)
        said.extend(d["text_en"] for t, d in out if t == "tts.say")
    return events, said
