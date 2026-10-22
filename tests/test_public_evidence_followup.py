"""Only invented public data; no network or model evaluation."""
import asyncio
import copy
from datetime import datetime
import json
import pickle

import pytest

from qq_hermes_bridge import answer_tools, generation_service, transcript_prompt as tp
from qq_hermes_bridge.search import evidence_capsule as ec
from qq_hermes_bridge.search.contracts import Evidence, SearchOutcome, SearchIntent, SearchResponse, SearchTurn
from test_dialogue_memory_context_repair import request
from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event


def capsule(text="Invented official announcement", url="https://example.com/fixture"):
    return {"version": 1, "queries": ["invented public topic"], "sources": [
        {"title": "Fixture source", "url": url, "text": text, "published_at": "2026-01-01",
         "retrieved_at": 1800000000, "truncated": False}]}


def test_bounded_idempotent_copy_with_honest_omissions():
    raw = capsule("x"*3000)
    raw["sources"] *= 10
    raw["queries"] = [f"public query {i}" for i in range(8)]
    normalized = ec.normalize(raw)
    assert len(json.dumps(normalized, ensure_ascii=False)) <= 9000
    assert len(normalized["sources"]) == 6 and normalized["omitted_sources"] == 4
    assert all(s["truncated"] and len(s["text"]) == 1000 for s in normalized["sources"])
    assert normalized["omitted_queries"] == 5
    assert ec.normalize(normalized) == normalized
    raw["sources"][0]["text"] = "mutated"
    assert normalized["sources"][0]["text"] != "mutated"


@pytest.mark.parametrize("value", [None, [], {"version": 1}, capsule(url="http://127.0.0.1/"), capsule(url="https://user:password@example.com/"), capsule(text="OPENAI_API_KEY=sk-abcdefghijklmnopqrstuvwxyz1234567890")])
def test_invalid_private_or_secret_capsules_omitted(value):
    assert ec.normalize(value) == {}


def test_retained_records_are_own_answer_only_and_evict_as_unit():
    turns = (tp.TranscriptTurn("Esti", "answer", True, "results_received", capsule()),
             tp.TranscriptTurn("foreign bot", "foreign", False, "results_received", capsule()))
    rendered = tp.render(request(16000), turns)
    records = tp.retained_public_records(101, turns, rendered)
    assert len(records) == 1 and records[0].index == 1
    assert "previous=1" in rendered.compatibility_text
    assert "1800000000" in rendered.compatibility_text
    for convert in (copy.copy, copy.deepcopy, lambda p: pickle.loads(pickle.dumps(p))):
        prompt = generation_service.StructuredPromptText(rendered.compatibility_text, rendered.messages, public_records=records)
        assert convert(prompt).public_records == records
        assert "example.com" not in repr(prompt) and "example.com" not in repr(records[0])
        with pytest.raises(AttributeError): prompt.public_records = ()
    many = turns[:1]*50
    rendered = tp.render(request(6000), many)
    kept = tp.retained_public_records(101, many, rendered)
    for record in kept:
        assert f"previous={record.index}" in rendered.compatibility_text
    assert len(kept) < len(many)


def test_reference_page_reread_keeps_group_scope_and_old_timestamp():
    requested = []
    class Runtime:
        async def search_tool(self, turn, query, timeout):
            requested.append(query)
            return SearchOutcome("failed", SearchIntent("search", "unknown", ""), SearchResponse(False), None, "")
        async def read_url_tool(self, turn, url, timeout, **kwargs):
            requested.append((url, kwargs))
            return SearchOutcome("ok", SearchIntent("search", "unknown", ""), SearchResponse(True, (Evidence("read", url, "new actual excerpt"),)), None, "")
    record = ec.record(101, 3, capsule())
    owner = answer_tools.PublicResearch("What changed?", SearchTurn("", "direct", datetime.now()), search_runtime=Runtime(), group_id=101, previous_records=(record, ec.record(202, 9, capsule("foreign"))))
    assert "无效" in asyncio.run(owner.execute("read_url", {"previous": 9, "source": 1}, 20))
    assert not requested
    asyncio.run(owner.execute("web_search", {"query": "invented public verification"}, 20))
    assert requested == ["invented public verification"]
    assert owner.outcome()["public_evidence"] == {}
    assert record.data()["sources"][0]["retrieved_at"] == 1800000000
    result = asyncio.run(owner.execute("read_url", {"previous": 3, "source": 1, "offset": 200}, 20))
    assert "new actual excerpt" in result
    assert requested[-1] == ("https://example.com/fixture", {"offset": 200})
    assert owner.outcome()["public_evidence"]["sources"][0]["text"] == "new actual excerpt"


@pytest.mark.parametrize("guard", [False, True])
def test_cache_and_runtime_snapshot_both_guard_modes(tmp_path, monkeypatch, guard):
    bridge = load_bridge_module(); configure_bridge(bridge)
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", False)
    monkeypatch.setattr(bridge, "CONTEXT_CACHE_FILE", tmp_path/"context.jsonl")
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", guard)
    bridge.remember_bot_reply(975688631, "public fixture answer", 99, web_research_status="results_received", public_evidence=capsule())
    bridge.remember_bot_reply(975688632, "other group", 99)
    bridge.save_context_cache(); bridge.load_context_cache()
    assert bridge.recent_messages_for_group(975688631)[-1]["public_evidence"] == ec.normalize(capsule())
    assert "public_evidence" not in bridge.recent_messages_for_group(975688632)[-1]
    prompt = bridge.build_prompt(make_at_event(self_id=99, text="What changed?"), "What changed?")
    assert len(prompt.public_records) == 1 and prompt.public_records[0].group_id == 975688631


@pytest.mark.parametrize("send_status", ["ok", "failed", "suppressed", "generation_failed"])
def test_actual_send_owns_persistence(monkeypatch, send_status):
    bridge = load_bridge_module(); configure_bridge(bridge)
    for name, value in (("DIRECT_ANSWER_AGENT_ENABLED", True), ("DIRECT_REPLY_COMPRESSION_ENABLED", False), ("NATURALNESS_GUARD_ENABLED", False), ("CONTEXT_PERSIST_ENABLED", False)):
        monkeypatch.setattr(bridge, name, value)
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **k: {"model": "fixture"})
    async def generate(*a, **k):
        return {"ok": send_status != "generation_failed", "generation_failed": send_status == "generation_failed", "reply": "Fixture public answer."}, {"model_owned": True, "status": "ok", "response": SearchResponse(True,(Evidence("fixture", "https://example.com/fixture", "evidence"),)), "public_evidence": capsule()}
    async def send(*a, **k):
        return {"status": "failed" if send_status == "failed" else "ok", "retcode": 1 if send_status == "failed" else 0}, send_status == "suppressed"
    monkeypatch.setattr(bridge, "generate_direct_agent_reply", generate)
    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", send)
    event = make_at_event(text="public question", message_id=789)
    asyncio.run(bridge.process_direct_reply_intent(event["group_id"], {"event": event, "user_text": "public question", "trigger": "at"}))
    saved = [x["public_evidence"] for x in bridge.recent_messages_for_group(event["group_id"]) if "public_evidence" in x]
    assert saved == ([ec.normalize(capsule())] if send_status == "ok" else [])


def test_cache_retrieval_time_and_read_page_priority_survive_later_failure():
    from qq_hermes_bridge.search.contracts import PageVerification
    old = datetime.fromtimestamp(1800000000)
    replies = [SearchResponse(True, (Evidence("page", "https://example.com/read", "snippet", page_verification=PageVerification("verified", "actual read page", verified_at=old)),)),
               SearchResponse(True, tuple(Evidence(f"snippet {i}", f"https://example.com/{i}", "short actual snippet") for i in range(8)) + (Evidence("later snippet", "https://example.com/read", "must not overwrite page"),)),
               SearchResponse(False)]
    class Runtime:
        async def read_url_tool(self, *a, **k): return result()
        async def search_tool(self, *a, **k): return result()
    def result(): return SearchOutcome("ok", SearchIntent("search", "unknown", ""), replies.pop(0), None, "")
    owner = answer_tools.PublicResearch("https://example.com/read", SearchTurn("", "direct", datetime.now()), search_runtime=Runtime())
    asyncio.run(owner.execute("read_url", {"source": 1}, 20))
    asyncio.run(owner.execute("web_search", {"query": "actual dispatched public query"}, 20))
    asyncio.run(owner.execute("web_search", {"query": "actual dispatched public query"}, 20))
    evidence = owner.outcome()["public_evidence"]
    assert evidence["sources"][0]["text"] == "actual read page"
    assert evidence["sources"][0]["retrieved_at"] == old.timestamp()
    assert evidence["queries"] == ["actual dispatched public query"]
    assert evidence["omitted_sources"] == 3
