"""LLM parser: request shape, the three ways models write actions, model hand-over on rate
limits, falling back to the rules, and the context the pipeline gives it (fake server)."""
import asyncio
import json

import httpx

from app.nlu.actions import Action
from app.nlu.llm_parser import LLMParser, catalog_lines


def server(replies, seen=None):
    """replies: per model, a (status, content) pair; content is put in an OpenAI reply."""
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if seen is not None:
            seen.append(body)
        status, content = replies[body["model"]]
        if status != 200:
            return httpx.Response(status, headers={"retry-after": "30"}, json={"error": "x"})
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(content)}}],
                                         "usage": {"total_tokens": 900}})
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def parser(catalog, replies, seen=None, models=("m1", "m2")):
    return LLMParser("https://llm.example/v1", "k", catalog, list(models),
                     client=server(replies, seen))


def run(coro):
    return asyncio.run(coro)


def test_request_carries_rules_catalog_context_and_line(catalog):
    seen = []
    p = parser(catalog, {"m1": (200, {"actions": [{"type": "ignore", "reason": "x"}]})}, seen)
    run(p.parse("ek de do", "customer", "Conversation so far:\n- this customer: kadi patta hai?"))
    body = seen[0]
    system, user = body["messages"][0]["content"], body["messages"][1]["content"]
    assert body["response_format"] == {"type": "json_object"} and body["temperature"] == 0
    assert "item_available" in system and "curry_leaves:" in system and "[pack 500ml]" in system
    assert user.endswith("NEW LINE from customer (actions for this line only): ek de do")
    assert "kadi patta hai?" in user


def test_all_three_action_shapes_are_understood(catalog):
    content = {"actions": [
        {"type": "remove_item", "item_id": "maggi"},
        {"action": "add_item", "item_id": "bread", "only": True},
        {"query": {"kind": "item_available", "item_id": "curry_leaves"}}]}
    acts = run(parser(catalog, {"m1": (200, content)}).parse("x", "customer"))
    assert [(a.type, a.item_id, a.only) for a in acts] == [
        ("remove_item", "maggi", False), ("add_item", "bread", True),
        ("query", "curry_leaves", False)]
    assert acts[2].item_ids == ["curry_leaves"]


def test_unknown_ids_become_raw_names_never_catalog_items(catalog):
    content = {"actions": [{"type": "add_item", "item_id": "paneer", "qty": 1},
                           {"type": "add_item", "qty": 2},              # nothing to add
                           {"type": "close_cart", "method": "bitcoin"}]}   # invalid: dropped
    acts = run(parser(catalog, {"m1": (200, content)}).parse("x", "customer"))
    assert [(a.type, a.item_id, a.raw_name) for a in acts] == [("add_item", None, "paneer")]


def test_rate_limited_model_hands_over_and_rests(catalog):
    replies = {"m1": (429, None), "m2": (200, {"actions": [{"type": "add_item", "item_id": "maggi"}]})}
    seen = []
    p = parser(catalog, replies, seen)
    assert run(p.parse("Maggi", "customer"))[0].item_id == "maggi"
    assert [b["model"] for b in seen] == ["m1", "m2"] and p.last["model"] == "m2"
    run(p.parse("Maggi", "customer"))
    assert [b["model"] for b in seen][2:] == ["m2"]          # m1 is resting for 30 s


def test_repeated_earlier_actions_are_dropped(catalog):
    from app.nlu.rules_parser import RulesParser
    repeat = {"actions": [{"type": "add_item", "item_id": "milk_500ml", "qty": 2},
                          {"type": "add_item", "item_id": "curry_leaves"},
                          {"type": "add_item", "item_id": "rice"},
                          {"type": "close_cart", "method": "credit", "customer_name": "Ravi"}]}
    p = LLMParser("https://llm.example/v1", "k", catalog, ["m1"], client=server({"m1": (200, repeat)}),
                  mentions=RulesParser(catalog).items_in)
    acts = run(p.parse("Ravi ke khaate mein likh do", "customer"))
    assert [(a.type, a.customer_name) for a in acts] == [("close_cart", "Ravi")]
    one_ref = {"actions": [{"type": "add_item", "item_id": "curry_leaves", "qty": 1}]}
    p2 = LLMParser("https://llm.example/v1", "k", catalog, ["m1"],
                   client=server({"m1": (200, one_ref)}), mentions=RulesParser(catalog).items_in)
    assert run(p2.parse("ek de do", "customer"))[0].item_id == "curry_leaves"   # a reference


def test_no_answer_means_use_the_rules(catalog):
    replies = {"m1": (500, None), "m2": (200, "not json at all")}
    assert run(parser(catalog, replies).parse("x", "customer")) is None


def test_catalog_lines_are_short(catalog):
    text = catalog_lines(catalog)
    assert len(text.splitlines()) == len(catalog.items) and len(text) < 1800
    assert "milk_500ml: doodh,milk [pack 500ml]" in text and "sugar: cheeni,sugar [kg]" in text


# ------------------------------------------------------------------ in the pipeline
class FakeLLM:
    def __init__(self, actions):
        self.actions, self.calls, self.last = actions, [], {"model": "fake"}

    async def parse(self, text, role, context=""):
        self.calls.append((text, role, context))
        return self.actions


def test_pipeline_uses_llm_actions_and_gives_it_context(galla):
    galla.process_utterance("customer", "Aapke paas kadi patta hai?", "voice-1", "hi-IN")
    galla.process_utterance("shop", "Haan hai", None, "hi-IN")
    galla.llm = FakeLLM([Action(type="add_item", item_id="curry_leaves", qty=1)])
    out = asyncio.run(galla.process_utterance_async("customer", "ek de do", "voice-1", "hi-IN"))
    text, role, context = galla.llm.calls[0]
    assert (text, role) == ("ek de do", "customer")
    assert "this customer: Aapke paas kadi patta hai?" in context and "shopkeeper: Haan hai" in context
    assert "already handled" in context
    cart = galla.engine.cart_for_key("voice-1")
    assert [l.item_id for l in cart.lines] == ["curry_leaves"]
    entry = next(d for t, d in out if t == "transcript.final")
    assert entry["parser"] == "llm" and entry["llm"] == {"model": "fake"}


def test_pipeline_falls_back_to_rules_without_an_llm_answer(galla):
    galla.llm = FakeLLM(None)
    out = asyncio.run(galla.process_utterance_async("customer", "do doodh", "voice-1", "hi-IN"))
    assert next(d for t, d in out if t == "transcript.final")["parser"] == "rules"
    assert galla.engine.cart_for_key("voice-1").lines[0].qty == 2
