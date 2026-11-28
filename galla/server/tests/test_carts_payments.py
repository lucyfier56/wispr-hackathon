from app.payments import match_payment, rupees

from .conftest import T0


def carts(galla):
    return {c.letter: c for c in galla.engine.open_carts()}


def test_rupee_rounding():
    assert rupees(42.5) == 43 and rupees(42.49) == 42 and rupees(98) == 98


def test_separate_cart_per_customer(galla):
    galla.process_utterance("customer", "rendu paal", "cust1", at=T0)
    galla.process_utterance("customer", "oru Maggi", "cust2", at=T0 + 1)
    galla.process_utterance("customer", "oru bread", "cust1", at=T0 + 2)
    c = carts(galla)
    assert set(c) == {"A", "B"}
    assert [l.item_id for l in c["A"].lines] == ["milk_500ml", "bread"]
    assert c["A"].color == "blue" and c["B"].color == "green"


def test_shop_repeat_back_confirms_not_adds(galla):
    galla.process_utterance("customer", "rendu paal, oru Maggi", "cust1", at=T0)
    galla.process_utterance("customer", "oru bread", "cust2", at=T0 + 3)
    galla.process_utterance("shop", "haan, do doodh, ek Maggi", at=T0 + 6)
    a = carts(galla)["A"]
    assert len(a.lines) == 2 and all(l.confirmed for l in a.lines)
    assert a.total == 70
    assert len(carts(galla)["B"].lines) == 1


def test_shop_different_qty_sets_and_flags(galla):
    galla.process_utterance("customer", "rendu paal", "cust1", at=T0)
    events = galla.process_utterance("shop", "moonu paal", at=T0 + 4)
    line = carts(galla)["A"].lines[0]
    assert line.qty == 3 and line.review and line.confirmed
    assert any(t == "line.flagged" for t, _ in events)


def test_customer_repeat_same_qty_is_not_double(galla):
    galla.process_utterance("customer", "rendu paal", "cust1", at=T0)
    galla.process_utterance("customer", "rendu paal", "cust1", at=T0 + 2)
    assert carts(galla)["A"].lines[0].qty == 2


def test_increment(galla):
    galla.process_utterance("customer", "oru Maggi", "cust1", at=T0)
    galla.process_utterance("customer", "innoru Maggi", "cust1", at=T0 + 2)
    assert carts(galla)["A"].lines[0].qty == 2


def test_payment_unique_match_closes_cart(galla):
    galla.process_utterance("customer", "rendu paal", "cust1", at=T0)      # 56
    galla.process_utterance("customer", "oru Maggi", "cust2", at=T0 + 1)   # 14
    events = galla.process_payment(56, at=T0 + 5)
    assert [c.letter for c in galla.engine.open_carts()] == ["B"]
    assert any(t == "cart.closed" and d["method"] == "upi" for t, d in events)


def test_payment_ambiguous_asks(galla):
    galla.process_utterance("customer", "oru Maggi", "cust1", at=T0)
    galla.process_utterance("customer", "oru Maggi", "cust2", at=T0 + 1)
    events = galla.process_payment(14, at=T0 + 5)
    assert len(galla.engine.open_carts()) == 2
    assert any(t == "clarify.request" for t, _ in events)
    # Shopkeeper answers by voice.
    galla.process_utterance("shop", "green", at=T0 + 7)
    assert [c.letter for c in galla.engine.open_carts()] == ["A"]
    assert galla.ledger.payments_today(T0)[0]["status"] == "matched"


def test_payment_unmatched_is_logged(galla):
    galla.process_utterance("customer", "oru Maggi", "cust1", at=T0)
    events = galla.process_payment(500, at=T0 + 5)
    assert len(galla.engine.open_carts()) == 1
    assert galla.ledger.payments_today(T0)[0]["status"] == "unmatched"
    assert any(t == "tts.say" and "no matching bill" in d["text_en"] for t, d in events)


def test_payment_round_off(galla):
    galla.process_utterance("customer", "aadha kilo cheeni", "cust1", at=T0)   # 22.50
    galla.process_payment(22, at=T0 + 3)
    assert galla.engine.open_carts() == []


def test_uncertain_lines_block_matching(galla):
    galla.process_utterance("customer", "oru Mangi", "cust1", at=T0)     # misheard -> "?"
    assert match_payment(14, galla.engine.open_carts()).kind == "none"
    galla.process_utterance("shop", "haan, oru Maggi", at=T0 + 2)         # confirmed
    assert match_payment(14, galla.engine.open_carts()).kind == "unique"


def test_credit_updates_balance(galla):
    galla.process_utterance("customer", "oru Maggi", "cust1", at=T0)
    galla.process_utterance("shop", "Ravi anna kanakkula ezhudhu", at=T0 + 2)
    galla.process_utterance("customer", "rendu Maggi", "cust2", at=T0 + 4)
    galla.process_utterance("shop", "Ravi ka khaate mein likh do", at=T0 + 6)
    ravi = galla.ledger.find_customer("Ravi")
    assert galla.ledger.balance(ravi["id"]) == 42


def test_credit_without_name_asks(galla):
    galla.process_utterance("customer", "oru Maggi", "cust1", at=T0)
    events = galla.process_utterance("shop", "khaate mein likh do", at=T0 + 2)
    assert len(galla.engine.open_carts()) == 1
    assert any(t == "tts.say" and "Whose account" in d["text_en"] for t, d in events)


def test_unknown_speaker_goes_to_tray(galla):
    galla.process_utterance("customer", "oru Maggi", "cust1", at=T0)
    events = galla.process_utterance("unknown", "oru bread", at=T0 + 2)
    assert galla.clarifications and any(t == "clarify.request" for t, _ in events)
    assert len(carts(galla)["A"].lines) == 1
    galla.resolve_clarification(galla.clarifications[0].id, carts(galla)["A"].id, at=T0 + 3)
    assert [l.item_id for l in carts(galla)["A"].lines] == ["maggi", "bread"]


def test_tap_fallbacks(galla):
    galla.process_utterance("customer", "oru Mangi", "cust1", at=T0)
    cart = carts(galla)["A"]
    galla.edit_line(cart.id, cart.lines[0].id, confirm=True, at=T0 + 1)
    assert not cart.has_uncertain
    galla.close_cart_manual(cart.id, "cash", at=T0 + 2)
    assert galla.ledger.today_summary(T0)["cash"] == 14


def test_unknown_item_blocks_payment_until_removed(galla):
    galla.process_utterance("customer", "oru Maggi, oru jam bottle", "cust1", at=T0)
    cart = carts(galla)["A"]
    assert [l.heard_as for l in cart.lines if l.item_id is None] == ["jam"]
    galla.process_utterance("shop", "haan, oru Maggi, oru jam bottle", at=T0 + 2)
    assert cart.has_uncertain                        # still no price for jam
    assert match_payment(14, galla.engine.open_carts()).kind == "none"
    galla.process_utterance("shop", "jam venaam", at=T0 + 4)   # unknown words can be removed too
    assert not cart.has_uncertain and len(cart.lines) == 1


def test_customer_takes_over_cart_the_shopkeeper_started(galla):
    galla.process_utterance("shop", "rendu paal, oru bread", at=T0)
    galla.process_utterance("customer", "aur oru Maggi", "voice-1", at=T0 + 3)
    c = galla.engine.open_carts()
    assert len(c) == 1 and c[0].customer_key == "voice-1" and len(c[0].lines) == 3


def test_close_asks_when_several_carts_and_nothing_recent(galla):
    galla.process_utterance("customer", "oru Maggi", "cust1", at=T0)
    galla.process_utterance("customer", "rendu paal", "cust2", at=T0 + 2)
    events = galla.process_utterance("shop", "cash mila", at=T0 + 60)
    assert len(galla.engine.open_carts()) == 2              # nothing guessed
    assert any(t == "clarify.request" and d["kind"] == "close" for t, d in events)
    galla.process_utterance("shop", "blue", at=T0 + 62)
    assert [c.letter for c in galla.engine.open_carts()] == ["B"]
    assert galla.ledger.today_summary(T0)["cash"] == 14


def test_close_uses_cart_just_handled(galla):
    galla.process_utterance("customer", "oru Maggi", "cust1", at=T0)
    galla.process_utterance("customer", "rendu paal", "cust2", at=T0 + 2)
    galla.process_utterance("shop", "haan, rendu paal", at=T0 + 4)
    galla.process_utterance("shop", "cash mila", at=T0 + 6)
    assert [c.letter for c in galla.engine.open_carts()] == ["A"]
