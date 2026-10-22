"""Budget changes preserve attribution, local originals and supported memory."""
import asyncio
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from datetime import datetime
import json
import pickle

import pytest

from qq_hermes_bridge import answer_tools, generation_service, model_routing, reply_actions
from qq_hermes_bridge import memory_organization as mo, memory_assertions as ma, transcript_prompt as tp
from qq_hermes_bridge.search import evidence_capsule as ec
from qq_hermes_bridge.search.contracts import SearchTurn
from test_admin_routes import load_bridge_module
from test_dialogue_memory_context_repair import request
from test_memory_assertions import assertion, batch
from test_memory_organization import setup, add, coordinator
from test_public_evidence_followup import capsule


def test_transcript_reuses_whole_existing_block_until_compaction_and_restores_it(tmp_path, monkeypatch):
    from test_direct_reply_inflight import configure_bridge, make_at_event
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    monkeypatch.setattr(bridge, "CONTEXT_MAX_MESSAGES", 90)
    monkeypatch.setattr(bridge, "CONTEXT_SUMMARIZE_BATCH", 10)
    monkeypatch.setattr(bridge, "CONTEXT_SUMMARIZE_ENABLED", False)
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", False)
    monkeypatch.setattr(bridge, "CONTEXT_CACHE_FILE", tmp_path / "context.jsonl")
    monkeypatch.setattr(bridge, "DIRECT_PROMPT_TOTAL_BUDGET_CHARS", 48000)
    event = make_at_event(text="current question", message_id=200)
    group = event["group_id"]
    rows = bridge.recent_messages_for_group(group)
    rows.extend({"message_id": i, "user_id": 22, "name": "甲", "text": f"original {i}"} for i in range(1, 91))
    first = bridge.build_prompt(event, "current question")
    bridge.remember_message_item(group, {"message_id": 91, "user_id": 22, "name": "甲", "text": "new line"})
    second = bridge.build_prompt(event, "current question")
    assert "#1 " in first and "original 1" in first
    first_history = [m for m in first.messages if m.content.startswith("#")]
    second_history = [m for m in second.messages if m.content.startswith("#")]
    assert second_history[:90] == first_history
    bridge.save_context_cache()
    bridge.load_context_cache()
    assert len(bridge.recent_messages_for_group(group)) == 91
    for i in range(92, 101):
        bridge.remember_message_item(group, {"message_id": i, "user_id": 22, "name": "甲", "text": f"original {i}"})
    assert len(bridge.recent_messages_for_group(group)) == 90
    assert bridge.recent_messages_for_group(group)[0]["message_id"] == 11


def test_changing_current_account_and_profiles_preserves_history_prefix():
    first = request(30000)
    second = replace(first, sections=tuple(replace(s, body="changed " + s.body)
        if s.key in {"sender_profile", "mentioned_profiles", "related_profiles", "background_facts", "episodic_memory"}
        else s for s in first.sections))
    turns = (tp.TranscriptTurn("甲", "original", message_id="77"),)
    one = tp.render(first, turns, account_context="account one")
    two = tp.render(second, turns, account_context="account two")
    index = next(i for i, m in enumerate(one.messages) if m.content.startswith("#1 "))
    assert one.messages[:index + 1] == two.messages[:index + 1]
    assert "account one" in one.compatibility_text and "account two" in two.compatibility_text
    assert "changed" in two.compatibility_text


def test_only_complete_numbered_bodies_replace_catalog_previews():
    turns = (tp.TranscriptTurn("甲", "全文" * 2400, message_id="1"),
             tp.TranscriptTurn("甲", "完整可见", message_id="2"),
             tp.TranscriptTurn("Esti", "旧机器人发言", True, message_id="3"))
    rendered = tp.render(request(30000), turns)
    visible = tp.visible_history(turns, rendered)
    assert visible == (("2", 2), ("3", 3))
    targets = reply_actions.Targets(101, "99", "22", "4",
        (("p1", "22", "甲", "account-a"), ("p2", "99", "Esti", "account-self")), (
        ("m1", "1", "p1", "全文" * 100, "recent"),
        ("m2", "2", "p1", "完整可见", "recent"),
        ("m3", "3", "p2", "旧机器人发言", "recent")))
    catalog = json.loads(targets.control_catalog(visible))
    assert catalog["history_messages"] == [[2, 3]]
    assert "2" not in catalog["messages"] and "3" not in catalog["messages"]
    assert "2" not in catalog["unshown"]
    assert catalog["unshown"]["1"]["preview"] and catalog["unshown"]["1"]["lookup_message_id"] == "1"
    assert "3" not in catalog["unshown"]
    evicted = tp.render(request(2800), turns)
    assert all(mid != "1" for mid, _ in tp.visible_history(turns, evicted))
    prompt = generation_service.StructuredPromptText(rendered.compatibility_text, rendered.messages, visible_history=visible)
    assert pickle.loads(pickle.dumps(prompt)).visible_history == visible
    assert "完整可见" not in repr(prompt)


def test_compact_projection_preserves_full_saved_text_and_local_read_has_no_fresh_search():
    original = capsule("a" * 850 + "target" + "b" * 144)
    before = deepcopy(original)
    projection = ec.prompt_projection(original)
    assert original == before
    assert len(projection["sources"][0]["text"]) == ec.PROMPT_EXCERPT
    assert projection["sources"][0]["projection_truncated"]
    record = ec.record(101, 2, original)
    owner = answer_tools.PublicResearch("follow up", SearchTurn("", "direct", datetime.now()),
        search_runtime=object(), group_id=101, previous_records=(record, ec.record(202, 9, capsule("foreign"))))
    result = json.loads(asyncio.run(owner.execute("read_evidence", {"previous": 2, "source": 1}, 1)))
    assert len(result["text"]) == 800 and result["next_offset"] == 800
    more = json.loads(asyncio.run(owner.execute("read_evidence", {"previous": 2, "source": 1, "offset": 800}, 1)))
    assert result["text"] + more["text"] == original["sources"][0]["text"]
    found = json.loads(asyncio.run(owner.execute("read_evidence", {"previous": 2, "source": 1, "find": "target"}, 1)))
    assert "target" in found["text"] and found["retrieved_at"] == 1800000000
    assert not found["fresh_lookup"] and found["origin"] == "local_saved_excerpt"
    assert not owner.attempted and owner.outcome()["status"] == "not_required"
    foreign = json.loads(asyncio.run(owner.execute("read_evidence", {"previous": 9, "source": 1}, 1)))
    assert foreign["error"] == "unknown_previous"
    assert record.data()["sources"][0]["text"] == original["sources"][0]["text"]
    names = {t["function"]["name"] for t in answer_tools.enabled_tools(web=False, memory=False, images=False, saved_evidence=True)}
    assert names == {"read_evidence"}


def test_deleted_or_evicted_evidence_not_available_for_local_expansion():
    turns = (tp.TranscriptTurn("Esti", "answer" * 1000, True, public_evidence=capsule()),
             tp.TranscriptTurn("甲", "recent"))
    rendered = tp.render(request(2800), turns)
    records = tp.retained_public_records(101, turns, rendered)
    assert not records
    owner = answer_tools.PublicResearch("follow up", SearchTurn("", "direct", datetime.now()),
        search_runtime=object(), group_id=101, previous_records=records)
    assert json.loads(owner.read_evidence({"previous": 1, "source": 1}))["error"] == "unknown_previous"


def test_model_aliases_restore_storage_ids_and_drop_only_unsupported_inferences(tmp_path):
    service, archive, reader = setup(tmp_path)
    add(archive)
    prepared = reader.prepare(123)
    a = assertion("n1", subject={"type": "account", "id": "u1", "label": "甲"},
                  evidence=[{"source": "s1", "quote": "我在星河大学上学"}])
    unsupported = assertion("n2", subject=a["subject"], kind="derived", evidence=[], premises=["n1"], rule_id="absent")
    dependent = {**unsupported, "id": "n3", "premises": ["n2"]}
    counts = Counter()
    assert reader.apply(prepared, ma.encode(batch(a, unsupported, dependent)), observe=counts.update) == 1
    stored = service.repository_for_group(123).query_assertions()[0]
    assert stored["subject"]["id"] == prepared.sources[0]["author"]
    assert stored["evidence"][0]["source"] == prepared.sources[0]["source"]
    assert counts["unsupported_inferences"] == 2
    with pytest.raises(ValueError, match="no supported"):
        mo.normalize_model_batch(ma.encode(batch(unsupported)), prepared, service.repository_for_group(123).assertion_catalog())


def test_assumptions_weaken_inference_without_repairing_fabricated_quotes(tmp_path):
    service, archive, reader = setup(tmp_path)
    add(archive)
    prepared = reader.prepare(123)
    a = assertion("n1", subject={"type": "account", "id": "u1", "label": "甲"},
                  evidence=[{"source": "s1", "quote": "我在星河大学上学"}])
    inferred = assertion("n2", subject=a["subject"], predicate="currently_in",
                         object={"type": "place", "id": "city", "label": "武汉"}, kind="derived", evidence=[],
                         premises=["n1"], rule_id="assumed", confidence={"score": .95, "basis": "假设仍在学校"})
    raw = batch(a, inferred, rules=[{"id": "assumed", "description": "就学地点推测居住地", "assumptions": ["仍住学校附近"]}])
    assert reader.apply(prepared, ma.encode(raw)) == 2
    stored = service.repository_for_group(123).query_assertions()
    assert next(v for v in stored if v["kind"] == "hypothesis")["confidence"]["score"] <= .75
    raw["assertions"][0]["evidence"][0]["quote"] = "never said"
    with pytest.raises(ValueError):
        reader.apply(reader.prepare(123), ma.encode(raw))


def test_invalid_batches_bisect_across_restart_and_identical_singleton_stops_spending(tmp_path):
    service, archive, reader = setup(tmp_path)
    for mid in range(8):
        add(archive, mid=mid + 1)
    seen = []
    def bad(prompt, group):
        seen.append(len(json.loads(prompt.split("\n资料：\n")[1])["sources"]))
        return "invalid"
    for i in range(7):
        worker = coordinator(reader, bad, now=lambda i=i: 1800000000 + i * 301)
        asyncio.run(worker.run_due())
    assert seen == [8, 4, 2, 1, 1]
    assert worker.health()["counts"]["blocked_batch"] == 1
    repo = service.repository_for_group(123)
    assert repo.organization_state()["checkpoint"] == ""
    assert repo.organization_recovery("other day") == {"limit": 64, "blocked": ""}


def test_auxiliary_model_only_inherits_transport_and_never_changes_answer_or_editor(monkeypatch):
    bridge = load_bridge_module()
    primary = {"model": "pro", "provider": "custom", "base_url": "https://api.example/v1", "api_key_env": "TEST_KEY"}
    monkeypatch.setattr(bridge, "primary_text_http_config_for_group", lambda gid: dict(primary))
    for key, value in (("AUXILIARY_MODEL", "flash"), ("AUXILIARY_MODEL_PROVIDER", ""),
                       ("AUXILIARY_MODEL_BASE_URL", ""), ("AUXILIARY_MODEL_API_KEY_ENV", "")):
        monkeypatch.setattr(bridge, key, value)
    assert bridge.auxiliary_text_http_config_for_group(101) == {**primary, "model": "flash"}
    routes = []
    monkeypatch.setattr(bridge, "run_text_http_result", lambda *a, **kw: routes.append(kw["config"]) or {"ok": True, "text": "ok"})
    for purpose in ("context_summary", "background_fact_extraction", "memory_organization", "direct_reply", "direct_reply_compression"):
        bridge._generate_standard_text_result("invented", 101, purpose=purpose)
    assert [c["model"] for c in routes] == ["flash", "flash", "flash", "pro", "pro"]
    monkeypatch.setattr(bridge, "AUXILIARY_MODEL_BASE_URL", "https://another.example/v1")
    assert bridge.auxiliary_text_http_config_for_group(101) is None  # No implicit primary key at another host.
    monkeypatch.setattr(bridge, "run_model_fallback_result", lambda *a, **kw: pytest.fail("background must not escalate price"))
    assert not bridge._generate_standard_text_result("invented", 101, purpose="context_summary")["ok"]
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *a, **kw: "")
    assert bridge.generate_text("invented", 101, purpose="context_summary") == ""
    monkeypatch.setattr(bridge, "AUXILIARY_MODEL", "")
    assert bridge.auxiliary_text_http_config_for_group(101) == primary


def test_auxiliary_loader_and_admin_follow_effective_route(monkeypatch):
    monkeypatch.setenv("AUXILIARY_MODEL", "test-flash")
    monkeypatch.setenv("AUXILIARY_MODEL_URL", "https://aux.example/v1")
    config = model_routing.load_model_routing_config()
    assert config.auxiliary_model == "test-flash" and config.auxiliary_base_url == "https://aux.example/v1"
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, "AUXILIARY_MODEL", "test-flash")
    monkeypatch.setattr(bridge, "auxiliary_text_http_config_for_group", lambda gid: {
        "provider": "custom", "base_url": "https://aux.example/v1", "api_key_env": "TEST_AUX_KEY"})
    route = next(r for r in bridge.admin_api_routes(101) if r["role"] == "auxiliary")
    assert route["model"] == "test-flash"
    assert "https://" not in json.dumps(route) and "TEST_AUX_KEY" not in json.dumps(route)
