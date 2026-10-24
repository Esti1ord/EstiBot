"""Raw native argument limits must match the intent owner's declared contract."""
import json

import pytest

from qq_hermes_bridge import native_chat, speech_intent, turn_understanding


def payload(name, size):
    arguments = '{}' + ' ' * (size - 2)
    return {"choices": [{"message": {"tool_calls": [{"id": "invented", "type": "function",
        "function": {"name": name, "arguments": arguments}}]}}]}


@pytest.mark.parametrize("size", [6001, 7999, 8000])
def test_intent_transport_accepts_its_declared_raw_budget(size):
    turn = native_chat.parse_turn(payload(speech_intent.NAME, size))
    assert turn.ok
    arguments = turn.message["tool_calls"][0]["function"]["arguments"]
    assert len(arguments) == size and json.loads(arguments) == {}


def test_intent_transport_rejects_over_budget_before_semantic_validation():
    assert native_chat.parse_turn(payload(speech_intent.NAME, 8001)).reason == "invalid_tool_calls"


@pytest.mark.parametrize("name,limit", [
    ("open_images", 6000),
    ("choose_delivery", 6000),
    (turn_understanding.NAME, turn_understanding.MAX_ARGUMENT_CHARS),
    ("finish_turn", 100000),
])
def test_existing_tool_budgets_are_unchanged(name, limit):
    assert native_chat.parse_turn(payload(name, limit)).ok
    assert native_chat.parse_turn(payload(name, limit + 1)).reason == "invalid_tool_calls"
