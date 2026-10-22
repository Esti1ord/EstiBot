"""Invented archives only; no QQ sends or real model calls."""
import asyncio
import json
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from qq_hermes_bridge import chat_archive, memory_tools, episodic_recall
from qq_hermes_bridge.episodic_memory_runtime import load_episodic_memory_settings
from qq_hermes_bridge.episodic_memory_service import EpisodicMemoryService, EpisodicMemoryCoordinator
from qq_hermes_bridge.episodic_memory_source_reader import EpisodicMemorySourceReader
from qq_hermes_bridge.episodic_memory_contracts import (
    AssignmentQuality, EpisodeAssignment, EpisodeRelation,
)

NOW = 1800000000.0


def setup_store(tmp_path, *, group=101):
    service = EpisodicMemoryService(tmp_path / "groups", key_secret=b"invented-memory-tool-secret")
    config = chat_archive.config_from_values("true", "jsonl", str(tmp_path / "archive"), "12000")
    archive = chat_archive.ChatArchive(config)
    repo = service.repository_for_group(group)
    reader = EpisodicMemorySourceReader(config, keyer=service.opaque_key)
    tool = memory_tools.MemoryTools(repo, reader, now=NOW + 100)
    return service, archive, repo, tool


def add_turn(service, archive, repo, *, text="明天确认键盘采购", episode="episode-a", mid=1, user=22, when=NOW, name="虚构甲"):
    event = {"post_type": "message", "message_type": "group", "group_id": repo.group_id,
             "user_id": user, "self_id": 999, "message_id": mid, "time": when,
             "sender": {"nickname": name}, "message": [{"type": "text", "data": {"text": text}}]}
    assert archive.archive_inbound(event, bot_id=999) == "stored"
    record = chat_archive.inbound_record(event, bot_id=999, max_text_chars=12000,
                                        now_fn=lambda: datetime.now(timezone.utc))
    candidate = service.candidate(
        group_id=repo.group_id, turn_id=record.message_id, user_id=user,
        speaker_label=record.name, text=record.text, observed_at=when,
        segment_types=record.segment_types, source_text=record.text,
        source_segment_types=record.segment_types,
    )
    assert candidate is not None
    assignment = EpisodeAssignment(episode_key=episode, relation=EpisodeRelation.SEED,
                                  quality=AssignmentQuality.NEW_TOPIC, reason_codes=("invented",))
    assert repo.record_assignment(candidate, assignment).status == "stored"
    return candidate


def test_all_group_scope_covers_future_groups_without_mutating_allowlist():
    settings = load_episodic_memory_settings({
        "EPISODIC_MEMORY_ALL_GROUPS": "true", "EPISODIC_MEMORY_LEARNING_ENABLED": "true",
        "EPISODIC_MEMORY_PROJECTION_ENABLED": "true", "EPISODIC_MEMORY_RECONCILIATION_ENABLED": "true",
    }, allowed_group_ids={101})
    assert settings.allowed_group_ids == frozenset()
    for group in (101, 202, 999999):
        assert settings.permits(group) and settings.learning_active(group)
        assert settings.projection_active(group) and settings.reconciliation_active(group)
    for invalid in (True, -1, 0, "202", None):
        assert not settings.permits(invalid)
    assert replace(settings, all_groups=False).permits(202)


@pytest.mark.parametrize("query,expected", [
    ("键盘 采购", True), ("键盘 鼠标", False), ("鼠标 OR 键盘", True),
    ("键盘 -鼠标", True), ("键盘 -采购", False), ("", True),
])
def test_boolean_query(query, expected):
    assert memory_tools.matches("确认键盘采购", query) is expected


def test_raw_open_history_and_scope_and_filters(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    add_turn(service, archive, repo)
    action = {"action": "search_history", "query": "键盘"}
    result = tool.execute(action)
    assert "明天确认键盘采购" in result and "虚构甲" in result and "UTC" in result
    assert "episode-a" not in result and "turn_key" not in result
    assert "未匹配" in tool.execute({**action, "speaker": "虚构乙"})
    foreign = memory_tools.MemoryTools(service.repository_for_group(202), tool.reader, now=NOW+100)
    assert "明天确认" not in foreign.execute(action)
    assert not (tmp_path / "groups" / "202").exists()


@pytest.mark.parametrize("operation", ["disable", "episode", "participant", "item"])
def test_deleted_history_cannot_resurface_from_cache(tmp_path, operation):
    service, archive, repo, tool = setup_store(tmp_path)
    candidate = add_turn(service, archive, repo)
    action = {"action": "search_history", "query": "键盘"}
    assert "明天确认" in tool.execute(action)
    if operation == "disable":
        repo.set_enabled("episode-a", False)
    elif operation == "episode":
        repo.delete_episode("episode-a")
    elif operation == "participant":
        repo.delete_participant(candidate.speaker_key)
    else:
        from qq_hermes_bridge.episodic_memory_contracts import EpisodeLifecycle, EpisodeProjectionProposal, EpisodeProjectionItem, EpisodeItemKind
        repo.transition_episode("episode-a", EpisodeLifecycle.DORMANT, at=NOW+1)
        proposal = EpisodeProjectionProposal(projector_version="test-v1", episode_key="episode-a",
            topic_label="采购", summary="确认键盘采购", source_turn_keys=(candidate.turn_key,),
            items=(EpisodeProjectionItem(item_ref="decision", kind=EpisodeItemKind.DECISION,
                text="确认键盘采购", source_turn_keys=(candidate.turn_key,)),))
        assert repo.store_projection(proposal, revision_key="revision", created_at=NOW+2).status == "stored"
        item = repo.get_episode_private("episode-a")["items"][0]
        repo.delete_item(item["item_key"])
    assert "明天确认" not in tool.execute(action)


def test_restarted_repository_reads_same_verified_archive(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    add_turn(service, archive, repo)
    _, _, _, restarted = setup_store(tmp_path)
    assert "明天确认" in restarted.execute({"action": "search_history", "query": "键盘"})


def test_all_group_learning_coordinator_accepts_future_group(tmp_path):
    async def run():
        service, archive, repo, _ = setup_store(tmp_path, group=202)
        candidate = add_turn(service, archive, repo)
        coordinator = EpisodicMemoryCoordinator(service, enabled=True, allowed_group_ids=frozenset({101}), all_groups=True)
        assert coordinator.schedule(candidate) == "queued"
        await coordinator.shutdown()
    asyncio.run(run())


def run_loop(actions, outputs, **kwargs):
    calls, prompts = [], []
    async def decide(prompt, timeout):
        prompts.append(prompt)
        action = actions.pop(0)
        if isinstance(action, Exception):
            raise action
        return json.dumps(action, ensure_ascii=False)
    async def execute(action):
        calls.append(action)
        result = outputs.pop(0)
        if isinstance(result, Exception):
            raise result
        return result
    result = asyncio.run(memory_tools.recall("键盘怎么选", decide=decide, execute=execute, **kwargs))
    return result, calls, prompts


def test_model_owns_no_recall_decision():
    result, calls, _ = run_loop([{"action": "answer", "sources": []}], [])
    assert result == "" and not calls


def test_model_refines_query_selects_evidence_and_sees_errors():
    result, calls, prompts = run_loop([
        {"action": "recall_events", "query": "键盘"},
        {"action": "search_history", "query": "采购"},
        {"action": "search_history", "query": "推荐"},
        {"action": "answer", "sources": [2]},
    ], [OSError("private"), "未匹配", "虚构推荐记录"])
    assert len(calls) == 3 and "虚构推荐记录" in result and "未匹配" not in result
    assert "private" not in "".join(prompts)


def test_model_cannot_choose_another_group_or_repeat_call():
    result, calls, _ = run_loop([
        {"action": "search_history", "query": "键盘", "group_id": 202},
        {"action": "search_history", "query": "键盘"},
        {"action": "search_history", "query": "键盘"},
        {"action": "answer"},
    ], ["虚构证据"])
    assert len(calls) == 1 and "虚构证据" in result


def test_timeout_retains_acquired_evidence_and_failure_is_optional():
    result, _, _ = run_loop([{"action": "recall_events", "query": "键盘"}, TimeoutError()], ["虚构证据"])
    assert "虚构证据" in result
    result, _, _ = run_loop([TimeoutError()], [])
    assert result == episodic_recall.UNAVAILABLE


def test_runtime_model_context_is_group_bound_and_skips_old_keyword_gate(monkeypatch, tmp_path):
    import bridge
    from test_episodic_recall_runtime import configure, event
    configure(monkeypatch, tmp_path)
    current = event()
    current["_model_memory_context"] = memory_tools.RecallContext(101, "虚构自主检索结果")
    assert bridge.episodic_context_for_prompt(current, "没有触发词") == "虚构自主检索结果"
    current["_model_memory_context"] = memory_tools.RecallContext(202, "不能泄露")
    assert bridge.episodic_context_for_prompt(current, "没有触发词") == ""


def test_runtime_real_orchestrator_uses_model_without_regex(monkeypatch, tmp_path):
    import bridge
    from test_episodic_recall_runtime import configure
    service = configure(monkeypatch, tmp_path)
    from test_episodic_recall import seed
    seed(service.repository_for_group(101))
    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", replace(bridge.EPISODIC_MEMORY_SETTINGS, model_recall_enabled=True))
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda _: {"model": "invented"})
    actions = iter([{"action": "recall_events", "query": "发布回滚步骤"}, {"action": "answer"}])
    monkeypatch.setattr(bridge, "run_text_http_result", lambda *a, **kw: {"ok": True, "text": json.dumps(next(actions))})
    result = asyncio.run(bridge.orchestrate_direct_memory(101, "发布回滚步骤"))
    assert result.group_id == 101 and "小甲" in result.text
    actions = iter([{"action": "recall_events", "query": "发布"}, {"action": "answer"}])
    other = asyncio.run(bridge.orchestrate_direct_memory(202, "发布"))
    assert other is not None and other.group_id == 202
    assert "小甲" not in other.text
