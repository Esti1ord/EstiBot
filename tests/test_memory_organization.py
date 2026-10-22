"""Local nightly input/application tests. No model calls or live data."""
from datetime import datetime
import asyncio
import json
from threading import Event

import pytest

from qq_hermes_bridge import chat_archive, memory_assertions as m
from qq_hermes_bridge.memory_organization import (MemoryOrganizationReader, MemoryOrganizationCoordinator,
                                                OrganizationPolicy, EMPTY_BATCH, due_day, load_policy)
from test_background_facts import semantic_service
from test_memory_assertions import assertion, batch


def setup(tmp_path, excluded=lambda gid: frozenset()):
    service = semantic_service(tmp_path / "groups", [])
    config = chat_archive.config_from_values("true", "jsonl", str(tmp_path / "archive"), "12000")
    archive = chat_archive.ChatArchive(config)
    reader = MemoryOrganizationReader(service, config, excluded=excluded, bot_id="999")
    return service, archive, reader


def add(archive, mid=1, user=7, group=123, text="我在星河大学上学。"):
    return archive.archive_inbound({"post_type": "message", "message_type": "group", "group_id": group,
        "user_id": user, "self_id": 999, "message_id": mid, "time": 1800000000,
        "sender": {"nickname": "甲"}, "message": [{"type": "text", "data": {"text": text}}]}, bot_id=999)


def test_local_prepare_and_apply_advances_once_and_keeps_event_time(tmp_path):
    service, archive, reader = setup(tmp_path)
    assert add(archive) == "stored"
    prepared = reader.prepare(123)
    assert len(prepared.sources) == 1
    source = prepared.sources[0]
    a = assertion()
    a["subject"]["id"] = source["author"]
    a["evidence"][0]["source"] = source["source"]
    assert reader.apply(prepared, m.encode(batch(a)), now=1800100000, completed_day="2026-10-15") == 1
    record = service.repository_for_group(123).query_assertions()[0]
    assert record["supported_at"] == 1800000000
    assert record["recorded_at"] == 1800100000
    assert record["evidence"][0]["message_id"] == "1"
    assert reader.prepare(123).sources == ()
    with pytest.raises(ValueError):
        reader.apply(prepared, m.encode(EMPTY_BATCH))


def test_no_history_empty_plan_needs_no_provider(tmp_path):
    service, archive, reader = setup(tmp_path)
    prepared = reader.prepare(123)
    assert prepared.sources == ()
    assert reader.apply(prepared, m.encode(EMPTY_BATCH), completed_day="2026-10-15") == 0
    assert service.repository_for_group(123).organization_state()["completed_day"] == "2026-10-15"


def test_groups_are_independent_and_deleted_sources_are_rechecked(tmp_path):
    excluded = set()
    service, archive, reader = setup(tmp_path, lambda gid: frozenset(excluded))
    add(archive)
    prepared = reader.prepare(123)
    assert reader.prepare(124).sources == ()
    excluded.update(prepared.sources[0]["roots"])
    with pytest.raises(ValueError, match="sources changed"):
        reader.apply(prepared, m.encode(EMPTY_BATCH))
    assert reader.prepare(123).sources == ()


def test_due_schedule_uses_china_time_and_one_catchup_occurrence():
    before = datetime.fromisoformat("2026-10-15T02:29:59+08:00").timestamp()
    after = datetime.fromisoformat("2026-10-15T02:30:00+08:00").timestamp()
    restart = datetime.fromisoformat("2026-10-18T13:00:00+08:00").timestamp()
    assert due_day(before) == "2026-10-14"
    assert due_day(after) == "2026-10-15"
    assert due_day(restart) == "2026-10-18"


def responder(captured):
    def generate(prompt, group):
        payload = json.loads(prompt.split("\n资料：\n", 1)[1])
        assert payload["group_id"] == group
        captured.append(payload)
        source = next(s for s in payload["sources"] if s["nature"] == "message")
        a = assertion()
        a["subject"]["id"] = source["author"]
        a["evidence"] = [{"source": source["source"], "quote": "我在星河大学上学"}]
        return m.encode(batch(a))
    return generate


def coordinator(reader, generate, *, now=lambda: 1800000000, limit=16, groups=lambda: [123]):
    return MemoryOrganizationCoordinator(reader, generate, groups,
        policy=OrganizationPolicy(enabled=True, max_calls_per_group_day=limit), now=now)


def test_worker_organizes_once_then_skips_unchanged_history(tmp_path):
    service, archive, reader = setup(tmp_path)
    add(archive)
    paths = list(archive.config.root.rglob("*.jsonl"))
    before = {p: p.read_bytes() for p in paths}
    captured = []
    worker = coordinator(reader, responder(captured))
    asyncio.run(worker.run_due())
    asyncio.run(worker.run_due())
    assert len(captured) == 1
    assert len(service.repository_for_group(123).query_assertions()) == 1
    restarted = coordinator(reader, responder(captured), now=lambda: 1800000000 + 86400)
    asyncio.run(restarted.run_due())
    assert len(captured) == 1
    assert {p: p.read_bytes() for p in paths} == before
    assert worker.health()["counts"]["provider_calls"] == 1


def test_no_sources_never_invokes_model(tmp_path):
    service, archive, reader = setup(tmp_path)
    def forbidden(*args):
        raise AssertionError("must not call a model")
    worker = coordinator(reader, forbidden)
    asyncio.run(worker.run_due())
    assert "provider_calls" not in worker.health()["counts"]
    assert service.repository_for_group(123).organization_state()["completed_day"]


def test_call_budget_persists_across_restart_and_error_does_not_advance_cursor(tmp_path):
    service, archive, reader = setup(tmp_path)
    add(archive)
    worker = coordinator(reader, lambda *_: "malformed", limit=1)
    asyncio.run(worker.run_due())
    repo = service.repository_for_group(123)
    assert repo.organization_state()["checkpoint"] == ""
    assert worker.health()["counts"]["validation_commit_error"] == 1
    captured = []
    restarted = coordinator(reader, responder(captured), now=lambda: 1800000301, limit=1)
    asyncio.run(restarted.run_due())
    assert captured == []
    assert restarted.health()["counts"]["budget_exhausted"] == 1
    next_day = coordinator(reader, responder(captured), now=lambda: 1800000000 + 86400, limit=1)
    asyncio.run(next_day.run_due())
    assert len(captured) == 1
    assert repo.organization_state()["checkpoint"]


def test_partial_success_restarts_at_last_committed_batch(tmp_path):
    service, archive, reader = setup(tmp_path)
    for mid in range(1, 66):
        add(archive, mid=mid)
    captured = []
    good = responder(captured)
    def interrupted(prompt, group):
        return good(prompt, group) if not captured else "malformed"
    worker = coordinator(reader, interrupted)
    asyncio.run(worker.run_due())
    repo = service.repository_for_group(123)
    assert len(captured[0]["sources"]) == 64
    assert len(reader.prepare(123).sources) == 1
    restart = coordinator(reader, good, now=lambda: 1800000301)
    asyncio.run(restart.run_due())
    assert len(captured[-1]["sources"]) == 1
    assert repo.organization_state()["completed_day"]


def test_cancelled_provider_result_cannot_commit(tmp_path):
    service, archive, reader = setup(tmp_path)
    add(archive)
    entered, release = Event(), Event()
    def blocked(prompt, group):
        entered.set()
        release.wait(3)
        return m.encode(EMPTY_BATCH)
    worker = coordinator(reader, blocked)
    async def run():
        worker.start()
        for _ in range(200):
            if entered.is_set():
                break
            await asyncio.sleep(.005)
        assert entered.is_set()
        await worker.shutdown()
        release.set()
        await asyncio.sleep(.02)
    asyncio.run(run())
    assert service.repository_for_group(123).organization_state()["checkpoint"] == ""


def test_live_group_discovery_stays_separate(tmp_path):
    service, archive, reader = setup(tmp_path)
    add(archive, group=123, user=7)
    add(archive, group=124, user=8)
    active, captured = [123], []
    worker = coordinator(reader, responder(captured), groups=lambda: active)
    asyncio.run(worker.run_due())
    active.append(124)
    asyncio.run(worker.run_due())
    assert [p["group_id"] for p in captured] == [123, 124]
    # Short aliases are request-local; persisted accounts retain group identity.
    assert captured[0]["sources"][0]["author"] == captured[1]["sources"][0]["author"] == "u1"
    first = service.repository_for_group(123).query_assertions()[0]
    second = service.repository_for_group(124).query_assertions()[0]
    assert first["subject"]["id"] != second["subject"]["id"]
    assert all(p["known"] == [] for p in captured)


def test_configuration_follows_global_learning_and_preserves_kill_switch():
    assert load_policy({}, learning_enabled=True).enabled
    assert not load_policy({"MEMORY_ORGANIZATION_ENABLED": "false"}, learning_enabled=True).enabled
    assert not load_policy({}).enabled
    policy = load_policy({"MEMORY_ORGANIZATION_HOUR": "bad", "MEMORY_ORGANIZATION_MAX_CALLS_PER_GROUP_DAY": "9999"})
    assert policy.hour == 2 and policy.max_calls_per_group_day == 128


def test_messages_without_platform_ids_keep_distinct_source_anchors(tmp_path):
    service, archive, reader = setup(tmp_path)
    assert add(archive, mid=None) == "stored"
    assert add(archive, mid=None, text="我明天去图书馆。") == "stored"
    sources = reader.prepare(123).sources
    assert len({s["source"] for s in sources}) == 2
    assert all(s["message_id"] is None for s in sources)


def test_actual_episode_keys_match_fact_sources_and_qq_query(tmp_path):
    from qq_hermes_bridge import memory_tools, speaker_identity
    from test_memory_tools import setup_store
    episode_service, archive, episode_repo, _ = setup_store(tmp_path, group=123)
    facts = semantic_service(tmp_path / "groups", [])
    add(archive)
    reader = MemoryOrganizationReader(facts, archive.config, history_keyer=episode_service.opaque_key)
    captured = []
    asyncio.run(coordinator(reader, responder(captured)).run_due())
    fact_repo = facts.repository_for_group(123)
    record = fact_repo.query_assertions()[0]
    history_root = episode_service.opaque_key(123, "turn", "1")
    assert record["roots"] == [history_root]
    assert fact_repo.query_assertions(excluded={history_root}) == []
    assert record["history_account"] == speaker_identity.account_label(episode_service.opaque_key(123, "speaker", 7))
    from qq_hermes_bridge.episodic_memory_source_reader import EpisodicMemorySourceReader
    source_reader = EpisodicMemorySourceReader(archive.config, keyer=episode_service.opaque_key)
    tool = memory_tools.MemoryTools(episode_repo, source_reader, fact_repository=fact_repo, fact_keyer=facts.opaque_key, now=1800000100)
    assert json.loads(tool.execute({"action": "query_facts", "subject": "7"}))["assertions"]
    assert json.loads(tool.execute({"action": "query_facts", "subject": record["history_account"]}))["assertions"]
    fact_repo.delete_fact(record["id"])
    # Forgetting a derived-memory record never removes its archived original.
    assert "我在星河大学上学" in tool.execute({"action": "search_history", "query": "星河大学"})
