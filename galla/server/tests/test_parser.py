import pytest


def one(parser, text, role="customer"):
    actions = parser.parse(text, role)
    assert len(actions) == 1, actions
    return actions[0]


def items(parser, text, role="customer"):
    return [(a.type, a.item_id, a.qty, a.amount_inr) for a in parser.parse(text, role)]


# ------------------------------------------------------------------ quantities
@pytest.mark.parametrize("text,expected", [
    ("Bhaiya, do doodh packet, ek Maggi", [("add_item", "milk_500ml", 2, None),
                                           ("add_item", "maggi", 1, None)]),
    ("teen ande", [("add_item", "eggs", 3, None)]),
    ("aadhi kilo shakkar", [("add_item", "sugar", 0.5, None)]),
    ("aadha kilo cheeni", [("add_item", "sugar", 0.5, None)]),
    ("dedh kilo aloo", [("add_item", "potato", 1.5, None)]),
    ("paav kilo pyaaz", [("add_item", "onion", 0.25, None)]),
    ("500 gram sugar", [("add_item", "sugar", 0.5, None)]),
    ("two kg rice", [("add_item", "rice", 2, None)]),
    ("ek darjan anda", [("add_item", "eggs", 12, None)]),
    ("ek litre doodh", [("add_item", "milk_500ml", 2, None)]),     # 1 l = two 500 ml packets
    ("doodh teen", [("add_item", "milk_500ml", 3, None)]),          # number after the item
    ("twenty five rupees of coriander", [("add_item", "coriander", None, 25)]),
])
def test_quantities(parser, text, expected):
    assert items(parser, text) == expected


@pytest.mark.parametrize("text,amount", [
    ("bees rupaye ka dhaniya", 20),
    ("20 rupaye ka hara dhaniya", 20),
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
    a = one(parser, "Nahi, teen doodh")
    assert (a.type, a.item_id, a.qty) == ("set_quantity", "milk_500ml", 3)


def test_correction_without_item(parser):
    a = one(parser, "nahi, teen")
    assert (a.type, a.item_id, a.qty) == ("set_quantity", None, 3)


@pytest.mark.parametrize("text", ["Maggi hatao", "Maggi nahi chahiye", "remove the maggi",
                                  "Maggi rehne do"])
def test_remove(parser, text):
    a = one(parser, text)
    assert (a.type, a.item_id) == ("remove_item", "maggi")


def test_remove_one_and_add_another(parser):
    assert items(parser, "dal nahi chahiye, sabun de do") == [
        ("remove_item", "toor_dal", None, None), ("add_item", "soap", None, None)]


# ------------------------------------------------------------------ closing a sale
@pytest.mark.parametrize("text,name", [
    ("Ravi bhaiya ka khaate mein likh do", "Ravi"),
    ("Ravi bhaiya ke naam likh do", "Ravi"),
    ("put it on Ravi's account", "Ravi"),
    ("Lakshmi didi udhaar", "Lakshmi"),
])
def test_credit_close(parser, text, name):
    a = one(parser, text, "shop")
    assert (a.type, a.method, a.customer_name) == ("close_cart", "credit", name)


@pytest.mark.parametrize("text,method", [
    ("cash mila", "cash"), ("cash diya", "cash"), ("UPI aaya", "upi"),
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
@pytest.mark.parametrize("text", ["Aaj ka total?", "aaj ki sales kitni hui", "today's total",
                                  "aaj ka hisaab batao"])
def test_today_total(parser, text):
    a = one(parser, text, "shop")
    assert (a.type, a.kind) == ("query", "today_total")


@pytest.mark.parametrize("text", ["Ravi bhaiya ka kitna baaki?", "Ravi ka kitna baaki hai",
                                  "how much does Ravi owe", "Ravi ka udhaar kitna hai"])
def test_customer_balance(parser, text):
    a = one(parser, text, "shop")
    assert (a.type, a.kind, a.customer_name) == ("query", "customer_balance", "Ravi")


def test_item_price(parser):
    a = one(parser, "Maggi kitne ka hai?")
    assert (a.type, a.kind, a.item_id) == ("query", "item_price", "maggi")


# ------------------------------------------------------------------ noise
@pytest.mark.parametrize("text", ["Breaking news, India won the match", "aaj bahut garmi hai",
                                  "Haan", "accha accha", "ek minute"])
def test_chit_chat_is_ignored(parser, text):
    assert one(parser, text).type == "ignore"


def test_misheard_item_is_uncertain(parser):
    a = one(parser, "ek Mangi dena")
    assert a.item_id == "maggi" and a.confidence < 0.7


def test_unknown_item(parser):
    a = one(parser, "do packet xylo")
    assert a.type == "add_item" and a.item_id is None and a.raw_name == "xylo"


def test_names_are_not_items(parser):
    a = one(parser, "Ravi ka khaate mein likh do", "shop")
    assert a.customer_name == "Ravi"


def test_short_answers(parser):
    assert one(parser, "blue", "shop").cart_ref == "blue"
    assert one(parser, "neela", "shop").cart_ref == "blue"
    assert one(parser, "naya", "shop").cart_ref == "new"


def test_native_script(parser):
    assert items(parser, "दूध")[0][1] == "milk_500ml"
    assert items(parser, "मैगी")[0][1] == "maggi"


# ------------------------------------------------------------------ items not in the catalog
def test_catalog_item_honey(parser):
    assert items(parser, "I want milk, I want honey") == [
        ("add_item", "milk_500ml", None, None), ("add_item", "honey_250g", None, None)]


@pytest.mark.parametrize("text,raw,qty", [
    ("I want milk, I want jam", "jam", None),
    ("do doodh, ek jam bottle", "jam", 1),
    ("peanut butter chahiye", "peanut butter", None),
    ("do packet xylo", "xylo", 2),
])
def test_unknown_items_become_question_lines(parser, text, raw, qty):
    unknown = [a for a in parser.parse(text) if a.item_id is None]
    assert len(unknown) == 1 and unknown[0].raw_name == raw and unknown[0].qty == qty
    assert unknown[0].confidence < 0.7


@pytest.mark.parametrize("text", ["I want to pay", "ek minute", "do din ho gaye",
                                  "Bhaiya, kaise ho?", "I need change"])
def test_no_false_unknown_items(parser, text):
    assert all(a.raw_name is None for a in parser.parse(text))


# ------------------------------------------------------------------ "do you have it?"
@pytest.mark.parametrize("text,expected", [
    ("Aapke paas kadi patta hai?", ["curry_leaves"]),
    ("Kadi patta hai kya?", ["curry_leaves"]),
    ("Aapke paas rice hoga?", ["rice"]),
    ("Aapke paas rava aur salt hai?", ["rava", "salt"]),
    ("Sooji nahi hai kya?", ["rava"]),
    ("Maggi milega?", ["maggi"]),
    ("Do you have curry leaves?", ["curry_leaves"]),
    ("Surf Excel available hai?", ["detergent"]),
    ("Aapke paas dal hai?", ["toor_dal"]),
    ("आपके पास कड़ी पत्ता है?", ["curry_leaves"]),
    ("Aapke paas sooji hoga ek-ek kilo?", ["rava"]),
])
def test_asking_if_it_is_in_stock_adds_nothing(parser, text, expected):
    from app.nlu.romanize import Romanizer
    text = Romanizer.for_catalog(parser.catalog)(text)
    a = one(parser, text)
    assert (a.type, a.kind, a.item_ids) == ("query", "item_available", expected)


def test_question_then_order_in_one_line(parser):
    acts = parser.parse("Aapke paas rava hai? Mujhe do packet rava chahiye.", "customer")
    assert [(a.type, a.kind or a.item_id) for a in acts] == [
        ("add_item", "rava"), ("query", "item_available")]
    assert acts[0].qty == 2


@pytest.mark.parametrize("text", [
    "Mere ko bhi rava chahiye",          # an order
    "Aapke paas rava hai, do packet de do",
    "Do kilo cheeni",
])
def test_orders_are_still_orders(parser, text):
    assert any(a.type == "add_item" for a in parser.parse(text, "customer"))


def test_price_question_is_still_a_price_question(parser):
    a = one(parser, "Kadi patta kitne ka hai?")
    assert (a.kind, a.item_id) == ("item_price", "curry_leaves")


def test_asking_does_not_touch_the_cart(galla):
    out = galla.process_utterance("customer", "Aapke paas kadi patta hai?", "voice-1", "hi-IN")
    assert not any(t in ("cart.opened", "cart.updated") for t, _ in out)
    assert not galla.engine.open_carts()


@pytest.mark.parametrize("text,asked,added", [
    ("Aapke paas cheeni hai aur mujhe rice bhi chahiye.", ["sugar"], ["rice"]),
    ("Mere ko curd chahiye paanch gram aur aapke paas rice wagairah hai toh bata dijiye.",
     ["rice"], ["curd_500g"]),
    ("Aapke paas rava aur salt hai?", ["rava", "salt"], []),
    ("Rava hai? Do packet de do.", [], ["rava"]),          # the follow-up orders it
    ("Aapke paas cheeni hai aur ek kilo de do", [], ["sugar"]),
])
def test_stock_question_mixed_with_an_order(parser, text, asked, added):
    acts = parser.parse(text, "customer")
    got_asked = [i for a in acts if a.kind == "item_available" for i in a.item_ids]
    got_added = [a.item_id for a in acts if a.type == "add_item"]
    assert (got_asked, got_added) == (asked, added)


# ------------------------------------------------------------------ removing, keeping only
@pytest.mark.parametrize("text", [
    "Maggi nikalo", "Maggi nikaal do", "Maggi nikal do", "Maggi hata do", "Maggi chhod do",
    "Maggi wapas le lo", "Remove Maggi", "मैगी निकालो",
])
def test_hindi_and_english_removals(parser, text):
    from app.nlu.romanize import Romanizer
    text = Romanizer.for_catalog(parser.catalog)(text)
    a = one(parser, text)
    assert (a.type, a.item_id) == ("remove_item", "maggi")


@pytest.mark.parametrize("text", [
    "Ab Maggi nikalo, sirf bread rakho.",
    "Remove Maggi, keep only bread.",
    "Now remove the Maggi, only keep bread.",
    "अब मैगी निकालो, सिर्फ ब्रेड रखो।",
])
def test_remove_and_keep_only(parser, text):
    from app.nlu.romanize import Romanizer
    text = Romanizer.for_catalog(parser.catalog)(text)
    acts = parser.parse(text, "customer")
    assert [(a.type, a.item_id, a.only) for a in acts] == [
        ("remove_item", "maggi", False), ("add_item", "bread", True)]


def test_sirf_with_a_number_is_a_quantity(parser):
    a = one(parser, "sirf do packet Maggi")
    assert (a.type, a.qty, a.only) == ("add_item", 2, False)


def test_keep_only_empties_the_rest_of_the_cart(galla):
    galla.process_utterance("customer", "do doodh, ek Maggi, ek bread", "voice-1", "hi-IN")
    galla.process_utterance("customer", "Ab Maggi nikalo, sirf bread rakho.", "voice-1", "hi-IN")
    cart = galla.engine.cart_for_key("voice-1")
    assert [(l.item_id, l.qty) for l in cart.lines] == [("bread", 1)]
