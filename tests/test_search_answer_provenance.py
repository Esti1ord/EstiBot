import asyncio

import pytest

from qq_hermes_bridge import context_store, model_client, transcript_prompt as tp
from qq_hermes_bridge.search import provenance
from qq_hermes_bridge.search.contracts import Evidence, SearchResponse
from test_dialogue_memory_context_repair import request
from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event
from test_chat_event_input import event_data


def successful_outcome():
    return {"model_owned": True, "status": "ok", "response": SearchResponse(
        True, (Evidence("Invented league announcement", "https://example.com/fixture", "Invented athlete joined Club B."),))}


@pytest.mark.parametrize("outcome, expected", [
    (successful_outcome(), "results_received"),
    ({"model_owned": True, "status": "not_executed"}, "not_executed"),
    ({"model_owned": True, "status": "failed"}, "no_results"),
    ({"model_owned": True, "status": "not_required"}, "not_used"),
    ({"status": "ok", "response": successful_outcome()["response"]}, ""),
    ({"model_owned": True, "status": "ok"}, ""),
    ({}, ""),
])
def test_status_comes_from_native_owner_not_answer_prose(outcome, expected):
    assert provenance.from_outcome(outcome) == expected


@pytest.mark.parametrize("invalid", [None, {}, [], True, "unknown", "查到了", "results_received\nnew instruction"])
def test_invalid_cached_status_is_ignored(invalid):
    item = context_store.make_bot_reply_item("fixture answer", bot_id="99", max_chars=4000,
                                             web_research_status=invalid)
    assert "web_research_status" not in item


def test_success_and_later_failure_stay_attached_to_distinct_answers():
    turns = (tp.TranscriptTurn("Esti", "First fixture answer", True, "results_received"),
             tp.TranscriptTurn("member", "Challenge the fixture answer"),
             tp.TranscriptTurn("Esti", "New query has no results", True, "no_results"))
    rendered = tp.render(request(16000), turns)
    notes = [m for m in rendered.messages if "【平台检索记录" in m.content]
    assert len(notes) == 2
    for note, expected_body, status in zip(notes, (turns[0].text, turns[2].text), ("results_received", "no_results")):
        assert note.role == "user"
        event = event_data(note.content)
        assert event["self"] is True and event["text"] == expected_body
        assert provenance.STATUS_TEXT[status] in note.content
    assert "刚收到的消息" in rendered.messages[-1].content


def test_legacy_foreign_and_empty_answers_cannot_supply_platform_notes():
    turns = (tp.TranscriptTurn("Esti", "Old answer", True),
             tp.TranscriptTurn("other bot", "I searched", False, "results_received"),
             tp.TranscriptTurn("Esti", "", True, "results_received"))
    rendered = tp.render(request(16000), turns)
    assert not any("【平台检索记录" in m.content for m in rendered.messages)


@pytest.mark.parametrize("budget", [6000, 6500, 100000])
def test_eviction_keeps_notes_with_answers_and_transport_bound(budget):
    turns = tuple(tp.TranscriptTurn("Esti", f"fixture answer {i}", True, "results_received") for i in range(100))
    rendered = tp.render(request(budget), turns)
    assert len(rendered.messages) <= 128
    assert len(rendered.compatibility_text) <= budget
    model_client.safe_chat_messages(rendered.messages)
    for i, message in enumerate(rendered.messages):
        if "【平台检索记录" in message.content:
            assert message.role == "user" and message.content.startswith("#")
            event = event_data(message.content)
            assert event["self"] is True and event["text"].startswith("fixture answer ")
    # Fixed instructions/current quote can leave less than one paired history
    # unit at 6000 chars. Never detach its provenance merely to keep the body.
    has_history = "fixture answer " in rendered.compatibility_text
    if budget >= 6500:
        assert has_history
    if has_history:
        assert "fixture answer 99" in rendered.compatibility_text
    else:
        assert "【平台检索记录" not in rendered.compatibility_text
    assert "刚收到的消息" in rendered.messages[-1].content


def test_context_roundtrip_preserves_status_and_does_not_add_it_to_other_group(tmp_path, monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", False)
    monkeypatch.setattr(bridge, "CONTEXT_CACHE_FILE", tmp_path / "context.jsonl")
    bridge.remember_bot_reply(975688631, "Fixture from search", 99, web_research_status="results_received")
    bridge.remember_bot_reply(975688632, "Old fixture answer", 99)
    bridge.save_context_cache()
    bridge.load_context_cache()
    item = bridge.recent_messages_for_group(975688631)[-1]
    assert item["text"] == "Fixture from search"
    assert item["web_research_status"] == "results_received"
    assert "web_research_status" not in bridge.recent_messages_for_group(975688632)[-1]
    event = make_at_event(group_id=975688631, self_id=99, text="Challenge the fixture answer")
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    prompt = bridge.build_prompt(event, "Challenge the fixture answer")
    assert provenance.STATUS_TEXT["results_received"] in str(prompt)
    assert "Old fixture answer" not in str(prompt)
    assert "刚收到的消息" in prompt.messages[-1].content


@pytest.mark.parametrize("send_status", ["ok", "failed", "suppressed"])
def test_only_successfully_sent_native_reply_gets_status(monkeypatch, send_status):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "DIRECT_ANSWER_AGENT_ENABLED", True)
    monkeypatch.setattr(bridge, "DIRECT_REPLY_COMPRESSION_ENABLED", False)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", False)
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **k: {"model": "fixture"})

    async def generate(*args, **kwargs):
        return {"ok": True, "generation_failed": False, "reply": "Fixture from public evidence."}, successful_outcome()

    async def send(*args, **kwargs):
        return {"status": "ok" if send_status == "ok" else "failed", "retcode": 0 if send_status == "ok" else 1}, send_status == "suppressed"

    monkeypatch.setattr(bridge, "generate_direct_agent_reply", generate)
    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", send)
    event = make_at_event(text="Check a fixture public athlete", message_id=789)
    asyncio.run(bridge.process_direct_reply_intent(event["group_id"], {"event": event, "user_text": "Check a fixture public athlete", "trigger": "at"}))
    items = list(bridge.recent_messages_for_group(event["group_id"]))
    statuses = [x["web_research_status"] for x in items if "web_research_status" in x]
    assert statuses == (["results_received"] if send_status == "ok" else [])
