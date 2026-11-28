"""The demo scenarios through the real pipeline with the rules parser (no keys)."""
from .conftest import T0, play


def test_golden_chennai_rush(galla):
    events, said = play(galla, "chennai_rush")

    opened = [d for t, d in events if t == "cart.opened"]
    assert [(c["letter"], c["color"]) for c in opened] == [("A", "blue"), ("B", "green")]
    assert opened[0]["total"] == 70
    assert opened[1]["total"] == 42.5

    closed = {d["letter"]: d for t, d in events if t == "cart.closed"}
    assert closed["A"]["method"] == "upi" and closed["A"]["total"] == 98
    a_lines = {l["item_id"]: l for l in closed["A"]["cart"]["lines"]}
    assert a_lines["milk_500ml"]["qty"] == 3 and a_lines["maggi"]["confirmed"]
    assert len(a_lines) == 2                                  # repeat-back did not double-add
    assert closed["B"]["method"] == "credit" and closed["B"]["customer"] == "Ravi"
    assert closed["B"]["total"] == 42.5

    s = galla.ledger.today_summary(T0)
    assert (s["total"], s["upi"], s["credit"], s["cash"]) == (140.5, 98, 42.5, 0)
    ravi = galla.ledger.find_customer("Ravi")
    assert galla.ledger.balance(ravi["id"]) == 42.5

    assert "Cart A, ₹98 received." in said
    assert any("Added ₹42.50 to Ravi's account" in s for s in said)
    assert any("Today's total is ₹140.50" in s for s in said)
    assert any("Ravi owes ₹42.50" in s for s in said)
    assert galla.engine.open_carts() == []


def test_hindi_rush(galla):
    events, said = play(galla, "hindi_rush")
    closed = {d["letter"]: d for t, d in events if t == "cart.closed"}
    assert closed["A"]["method"] == "upi" and closed["A"]["total"] == 138
    assert closed["B"]["method"] == "cash" and closed["B"]["total"] == 190
    b_items = [l["item_id"] for l in closed["B"]["cart"]["lines"]]
    assert b_items == ["oil_sunflower", "soap"]                  # dal removed
    assert any("Today's total is ₹328" in s for s in said)


def test_noisy_rush(galla):
    events, said = play(galla, "noisy_rush")
    closed = {d["letter"]: d for t, d in events if t == "cart.closed"}
    assert closed["A"]["method"] == "upi" and closed["A"]["total"] == 62
    assert closed["B"]["method"] == "cash" and closed["B"]["total"] == 59
    b_items = [l["item_id"] for l in closed["B"]["cart"]["lines"]]
    assert b_items == ["maggi", "bread"]                         # tray answer + unknown removed
    pays = {p["amount_inr"]: p["status"] for p in galla.ledger.payments_today(T0)}
    assert pays == {62: "matched", 500: "unmatched"}
    assert any("Whose is this?" in s for s in said)
    assert any("Today's total is ₹121" in s for s in said)
    assert len([t for t, _ in events if t == "cart.opened"]) == 2   # TV line opened nothing
