import pytest


def one(parser, text, role="customer"):
    actions = parser.parse(text, role)
    assert len(actions) == 1, actions
    return actions[0]


def items(parser, text, role="customer"):
    return [(a.type, a.item_id, a.qty, a.amount_inr) for a in parser.parse(text, role)]


# ------------------------------------------------------------------ quantities
@pytest.mark.parametrize("text,expected", [
    ("Anna, rendu paal packet, oru Maggi", [("add_item", "milk_500ml", 2, None),
                                            ("add_item", "maggi", 1, None)]),
    ("moonu muttai", [("add_item", "eggs", 3, None)]),
    ("arai kilo sakkarai", [("add_item", "sugar", 0.5, None)]),
    ("aadha kilo cheeni", [("add_item", "sugar", 0.5, None)]),
    ("dedh kilo aloo", [("add_item", "potato", 1.5, None)]),
    ("paav kilo pyaaz", [("add_item", "onion", 0.25, None)]),
    ("500 gram sugar", [("add_item", "sugar", 0.5, None)]),
    ("two kg rice", [("add_item", "rice_ponni", 2, None)]),
    ("ek darjan anda", [("add_item", "eggs", 12, None)]),
    ("oru litre paal", [("add_item", "milk_500ml", 2, None)]),     # 1 l = two 500 ml packets
    ("paal rendu", [("add_item", "milk_500ml", 2, None)]),          # Tamil: number after item
    ("twenty five rupees of coriander", [("add_item", "coriander", None, 25)]),
])
def test_quantities(parser, text, expected):
    assert items(parser, text) == expected


@pytest.mark.parametrize("text,amount", [
    ("bees rupaye ka dhaniya", 20),
    ("irubadhu rupaikku kothamalli", 20),
    ("dhaniya bees rupaye ka", 20),
    ("₹30 curry leaves", 30),
])
def test_rupee_orders(parser, text, amount):
    a = parser.parse(text)[0]
    assert a.type == "add_item" and a.amount_inr == amount


def test_hindi_do_as_verb_is_not_two(parser):
    assert items(parser, "Maggi de do") == [("add_item", "maggi", None, None)]
    assert items(parser, "cheeni do") == [("add_item", "sugar", None, None)]


def test_bhaiya_mixed_order(parser):
    assert items(parser, "Bhaiya, aadha kilo cheeni, bees rupaye ka dhaniya") == [
        ("add_item", "sugar", 0.5, None), ("add_item", "coriander", None, 20)]


# ------------------------------------------------------------------ corrections
def test_correction_with_item(parser):
    a = one(parser, "Illa, moonu paal")
    assert (a.type, a.item_id, a.qty) == ("set_quantity", "milk_500ml", 3)


def test_correction_without_item(parser):
    a = one(parser, "nahi, teen")
    assert (a.type, a.item_id, a.qty) == ("set_quantity", None, 3)


@pytest.mark.parametrize("text", ["Maggi venaam", "Maggi nahi chahiye", "remove the maggi",
                                  "Maggi rehne do"])
def test_remove(parser, text):
    a = one(parser, text)
    assert (a.type, a.item_id) == ("remove_item", "maggi")


def test_remove_one_and_add_another(parser):
    assert items(parser, "dal nahi chahiye, sabun de do") == [
        ("remove_item", "toor_dal", None, None), ("add_item", "soap", None, None)]


# ------------------------------------------------------------------ closing a sale
@pytest.mark.parametrize("text,name", [
    ("Ravi anna ka khaate mein likh do", "Ravi"),
    ("Ravi anna kanakkula ezhudhu", "Ravi"),
    ("put it on Ravi's account", "Ravi"),
    ("Lakshmi akka udhaar", "Lakshmi"),
])
def test_credit_close(parser, text, name):
    a = one(parser, text, "shop")
    assert (a.type, a.method, a.customer_name) == ("close_cart", "credit", name)


@pytest.mark.parametrize("text,method", [
    ("cash mila", "cash"), ("cash kuduthaanga", "cash"), ("UPI vandhuchu", "upi"),
    ("GPay aa gaya", "upi"),
])
def test_cash_and_upi_close(parser, text, method):
    a = one(parser, text, "shop")
    assert (a.type, a.method) == ("close_cart", method)


def test_cash_or_upi_question_is_not_a_close(parser):
    assert one(parser, "cash ya UPI?", "shop").type == "ignore"


def test_close_with_cart_colour(parser):
    a = one(parser, "Green cart, cash", "shop")
    assert (a.type, a.method, a.cart_ref) == ("close_cart", "cash", "green")


# ------------------------------------------------------------------ questions
@pytest.mark.parametrize("text", ["Aaj ka total?", "Inniku total evlo?", "today's total",
                                  "aaj ka hisaab batao"])
def test_today_total(parser, text):
    a = one(parser, text, "shop")
    assert (a.type, a.kind) == ("query", "today_total")


@pytest.mark.parametrize("text", ["Ravi anna evlo baaki?", "Ravi ka kitna baaki hai",
                                  "how much does Ravi owe", "Ravi ka udhaar kitna hai"])
def test_customer_balance(parser, text):
    a = one(parser, text, "shop")
    assert (a.type, a.kind, a.customer_name) == ("query", "customer_balance", "Ravi")


def test_item_price(parser):
    a = one(parser, "Maggi evlo?")
    assert (a.type, a.kind, a.item_id) == ("query", "item_price", "maggi")


# ------------------------------------------------------------------ noise
@pytest.mark.parametrize("text", ["Breaking news, India won the match", "mazhai varudhu pola",
                                  "Haan", "seri seri", "ek minute"])
def test_chit_chat_is_ignored(parser, text):
    assert one(parser, text).type == "ignore"


def test_misheard_item_is_uncertain(parser):
    a = one(parser, "oru Mangi kudunga")
    assert a.item_id == "maggi" and a.confidence < 0.7


def test_unknown_item(parser):
    a = one(parser, "rendu packet xylo")
    assert a.type == "add_item" and a.item_id is None and a.raw_name == "xylo"


def test_names_are_not_items(parser):
    a = one(parser, "Ravi ka khaate mein likh do", "shop")
    assert a.customer_name == "Ravi"


def test_short_answers(parser):
    assert one(parser, "blue", "shop").cart_ref == "blue"
    assert one(parser, "neela", "shop").cart_ref == "blue"
    assert one(parser, "puthu", "shop").cart_ref == "new"


def test_native_script(parser):
    assert items(parser, "இரண்டு பால்")[0][1] == "milk_500ml"
    assert items(parser, "दूध")[0][1] == "milk_500ml"


# ------------------------------------------------------------------ items not in the catalog
def test_catalog_item_honey(parser):
    assert items(parser, "I want milk, I want honey") == [
        ("add_item", "milk_500ml", None, None), ("add_item", "honey_250g", None, None)]


@pytest.mark.parametrize("text,raw,qty", [
    ("I want milk, I want jam", "jam", None),
    ("rendu paal, oru jam bottle", "jam", 1),
    ("peanut butter venum", "peanut butter", None),
    ("rendu packet xylo", "xylo", 2),
])
def test_unknown_items_become_question_lines(parser, text, raw, qty):
    unknown = [a for a in parser.parse(text) if a.item_id is None]
    assert len(unknown) == 1 and unknown[0].raw_name == raw and unknown[0].qty == qty
    assert unknown[0].confidence < 0.7


@pytest.mark.parametrize("text", ["I want to pay", "ek minute", "rendu naal aachu",
                                  "Anna, eppadi irukeenga?", "I need change"])
def test_no_false_unknown_items(parser, text):
    assert all(a.raw_name is None for a in parser.parse(text))
