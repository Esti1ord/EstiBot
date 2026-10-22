"""Invented, digest-verified episode archives; no private-history replay."""
import asyncio
from dataclasses import replace
import re

import pytest

from qq_hermes_bridge import answer_tools, answer_agent, memory_tools
from qq_hermes_bridge.episodic_memory_contracts import EpisodeLifecycle, EpisodeProjectionProposal, EpisodeProjectionItem, EpisodeItemKind
from test_memory_tools import setup_store, NOW
from qq_hermes_bridge import chat_archive
from qq_hermes_bridge.episodic_memory_contracts import EpisodeAssignment, EpisodeRelation, AssignmentQuality
from datetime import datetime, timezone


def add_turn(service, archive, repo, *, text="明天确认键盘采购", episode="episode-a", mid=1, user=22, when=NOW, name="虚构甲"):
    event = {"post_type": "message", "message_type": "group", "group_id": repo.group_id,
             "user_id": user, "self_id": 999, "message_id": mid, "time": when,
             "sender": {"nickname": name}, "message": [{"type": "text", "data": {"text": text}}]}
    assert archive.archive_inbound(event, bot_id=999) == "stored"
    record = chat_archive.inbound_record(event, bot_id=999, max_text_chars=12000,
                                        now_fn=lambda: datetime.now(timezone.utc))
    candidate = service.candidate(
        group_id=repo.group_id, turn_id=record.message_id, user_id=user,
        speaker_label=record.name, text=record.text[:1000], observed_at=when,
        segment_types=record.segment_types, source_text=record.text,
        source_segment_types=record.segment_types,
    )
    assert candidate is not None
    existing = bool(repo.history_sources(episode_key=episode))
    assignment = EpisodeAssignment(episode_key=episode, relation=EpisodeRelation.CONTINUATION if existing else EpisodeRelation.SEED,
                                  quality=AssignmentQuality.STRONG_TOPIC if existing else AssignmentQuality.NEW_TOPIC, reason_codes=("invented",))
    assert repo.record_assignment(candidate, assignment).status == "stored"
    return candidate


def project(repo, candidates, episode="episode-a"):
    latest = max(c.observed_at for c in candidates)
    repo.transition_episode(episode, EpisodeLifecycle.DORMANT, at=latest+1)
    keys = tuple(c.turn_key for c in candidates[:24])
    proposal = EpisodeProjectionProposal(projector_version="test-v1", episode_key=episode,
        topic_label="键盘采购", summary="曾经讨论键盘采购，后来更正", source_turn_keys=keys,
        items=(EpisodeProjectionItem(item_ref="decision", kind=EpisodeItemKind.DECISION,
            text="键盘采购后来更正", source_turn_keys=keys),))
    assert repo.store_projection(proposal, revision_key=episode+"-revision", created_at=latest+2).status == "stored"


def recall(tool):
    output = tool.execute({"action": "recall_events", "query": "键盘采购"})
    assert "原文事件编号：e1" in output
    assert "episode-a" not in output
    return {"action": "read_episode", "episode": "e1"}


def test_recall_then_read_multiauthor_correction_chronology_and_replies(tmp_path, monkeypatch):
    service, archive, repo, tool = setup_store(tmp_path)
    first = add_turn(service, archive, repo, text="键盘采购：原计划周五", user=22, name="虚构甲")
    original = repo.record_assignment
    def record(candidate, assignment):
        return original(replace(candidate, reply_target_turn_key=first.turn_key), assignment)
    monkeypatch.setattr(repo, "record_assignment", record)
    second = add_turn(service, archive, repo, text="更正为周六，已经确认", mid=2, when=NOW+2, user=33, name="虚构乙")
    monkeypatch.setattr(repo, "record_assignment", original)
    add_turn(service, archive, repo, episode="foreign-event", mid=3, text="不能混入的别的事件")
    project(repo, [first, second])
    action = recall(tool)
    output = tool.execute(action)
    assert output.index("原计划周五") < output.index("更正为周六")
    assert "虚构甲" in output and "虚构乙" in output and output.count("账号:") == 2
    assert "回复 #1" in output and "UTC" in output
    assert "不能混入" not in output and "episode-a" not in output
    assert first.turn_key not in output and first.speaker_key not in output
    assert tool.execute({"action": "recall_events", "query": "键盘采购"}).count("e1") == 1


@pytest.mark.parametrize("operation", ["disable", "episode", "participant", "item"])
def test_original_read_rechecks_deletion_even_with_cached_body(tmp_path, operation):
    service, archive, repo, tool = setup_store(tmp_path)
    candidate = add_turn(service, archive, repo)
    project(repo, [candidate])
    action = recall(tool)
    assert "明天确认" in tool.execute(action)
    if operation == "disable": repo.set_enabled("episode-a", False)
    elif operation == "episode": repo.delete_episode("episode-a")
    elif operation == "participant": repo.delete_participant(candidate.speaker_key)
    else: repo.delete_item(repo.get_episode_private("episode-a")["items"][0]["item_key"])
    assert "明天确认" not in tool.execute(action)
    assert "当前没有" in tool.execute(action)


def test_unknown_foreign_and_guessed_raw_handles_are_unavailable(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    c = add_turn(service, archive, repo); project(repo, [c])
    action = recall(tool)
    foreign = memory_tools.MemoryTools(service.repository_for_group(202), tool.reader, now=NOW+100)
    assert "编号无效" in foreign.execute(action)
    assert "编号无效" in tool.execute({**action, "episode": "episode-a"})
    assert "编号无效" in tool.execute({**action, "episode": "e99"})
    assert "明天确认" not in foreign.execute({"action": "recall_events", "query": "键盘采购"})
    assert not answer_agent.valid_arguments({"episode": "e1", "group_id": 202}, next(t for t in answer_agent.TOOLS if t['function']['name']=='read_episode'))


def test_long_message_pages_preserve_text_and_attribution(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    text = "键盘采购开头" + "甲"*11950 + "末尾更正周六"
    c = add_turn(service, archive, repo, text=text)
    project(repo, [c]); action = recall(tool)
    first = tool.execute(action)
    assert len(first) <= 12000 and "末尾更正" not in first
    cursor = re.search(r'offset=(\d+), text_offset=(\d+)', first)
    assert cursor
    second = tool.execute({**action, "offset": int(cursor[1]), "text_offset": int(cursor[2])})
    assert "末尾更正周六" in second and "虚构甲" in second and "账号:" in second
    first_body = first.split("\n#1 ", 1)[1].split("）：", 1)[1].split("\n尚有", 1)[0]
    second_body = second.split("继续）", 1)[1].split("\n当前可读", 1)[0]
    assert first_body + second_body == text
    assert "超出" in tool.execute({**action, "offset": 999})


def test_many_messages_continue_without_losing_later_correction(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    candidates = [add_turn(service, archive, repo, text=f"键盘采购记录 {i}" + "甲"*500,
        mid=i+1, when=NOW+i) for i in range(30)]
    project(repo, candidates); action = recall(tool)
    output, positions = [], set()
    while True:
        page = tool.execute(action); output.append(page)
        assert len(page) <= 12000
        cursor = re.search(r'offset=(\d+), text_offset=(\d+)', page)
        if not cursor: break
        position = (int(cursor[1]), int(cursor[2])); assert position not in positions
        positions.add(position); action = {**action, "offset": position[0], "text_offset": position[1]}
    assert len(output) > 1
    assert all(f"键盘采购记录 {i}" in "\n".join(output) for i in range(30))


@pytest.mark.parametrize("damage", ["missing", "tampered"])
def test_missing_and_bad_digest_do_not_reconstruct_from_summary(tmp_path, damage):
    service, archive, repo, tool = setup_store(tmp_path)
    c = add_turn(service, archive, repo); project(repo, [c]); action = recall(tool)
    path = next(archive._config.root.rglob("*.jsonl")) if hasattr(archive, "_config") else next(tool.reader._config.root.rglob("*.jsonl"))
    if damage == "missing": path.unlink()
    else: path.write_text(path.read_text().replace("明天确认键盘采购", "被替换的错误原文"))
    output = tool.execute(action)
    assert "明天确认" not in output and "被替换" not in output
    assert "校验失败" in output or "缺失" in output


def test_native_session_uses_recall_handle_then_reads_originals(tmp_path):
    from test_answer_agent import turn
    service, archive, repo, tool = setup_store(tmp_path)
    c = add_turn(service, archive, repo); project(repo, [c])
    outputs = iter([turn(calls=[("recall_events", {"query": "键盘采购"})]),
                    turn(calls=[("read_episode", {"episode": "e1"})]), turn("依据原话回答")])
    observations = []
    async def complete(session, *a): observations.append(list(session)); return next(outputs)
    async def execute(name, args, timeout): return tool.execute({"action": name, **args})
    result = asyncio.run(answer_agent.run([], tools=answer_tools.enabled_tools(web=False, memory=True, images=False),
        complete=complete, execute=execute, accept=bool, repair=lambda _: "repair"))
    assert result.text == "依据原话回答" and result.tool_calls == 2
    assert any("明天确认" in m.get("content", "") for m in observations[-1] if m["role"] == "tool")


@pytest.mark.parametrize("still_enabled", [True, False])
def test_runtime_read_route_rechecks_memory_scope_after_recall(monkeypatch, still_enabled):
    from types import SimpleNamespace
    from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event
    from test_answer_agent import turn
    bridge = load_bridge_module(); configure_bridge(bridge)
    monkeypatch.setattr(bridge, 'direct_text_http_config_for_group', lambda *a, **k: {'model':'synthetic','base_url':'https://invalid.test','api_key_env':'TEST_KEY'})
    active = [True]
    monkeypatch.setattr(bridge, 'EPISODIC_MEMORY_SETTINGS', SimpleNamespace(prompt_enabled=True, model_recall_enabled=True, permits=lambda gid: gid == 975688631 and active[0]))
    monkeypatch.setattr(bridge, 'NATURALNESS_GUARD_ENABLED', False)
    bound, actions, seen = [], [], []
    repo = object()
    service = SimpleNamespace(repository_for_group=lambda gid: bound.append(gid) or repo, opaque_key=lambda *a: 'opaque')
    monkeypatch.setattr(bridge, 'episodic_memory_service_runtime', lambda: service)
    monkeypatch.setattr(bridge, 'image_memory_store', lambda gid: None)
    class Owner:
        def __init__(self, repository, *a, **k): assert repository is repo
        def execute(self, action):
            actions.append(action)
            return "事件编号 e1" if action['action'] == 'recall_events' else "invented original body"
    monkeypatch.setattr(bridge.memory_tools, 'MemoryTools', Owner)
    async def complete(session, *a, **k):
        seen.append(list(session))
        if len(seen) == 1: return turn(calls=[('recall_events', {'query':'fixture'})])
        if len(seen) == 2:
            active[0] = still_enabled
            return turn(calls=[('read_episode', {'episode':'e1'})])
        return turn('依据可用记录回答。')
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    generated, _ = asyncio.run(bridge.generate_direct_agent_reply('test', 975688631, make_at_event(text='test'), {}, 'test'))
    assert generated['ok'] and bound == [975688631]
    assert [a['action'] for a in actions] == (['recall_events', 'read_episode'] if still_enabled else ['recall_events'])
    assert any(('invented original body' if still_enabled else '未启用') in m.get('content','') for m in seen[-1] if m['role']=='tool')


def test_deleting_earlier_message_does_not_shift_continuation(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    candidates = [add_turn(service, archive, repo, text=f"键盘采购记录 {i}" + "甲"*500,
        mid=i+1, when=NOW+i, user=33 if i == 0 else 22) for i in range(30)]
    project(repo, candidates[1:]); action = recall(tool)
    first = tool.execute(action)
    cursor = re.search(r'offset=(\d+), text_offset=(\d+)', first)
    assert cursor
    repo.delete_participant(candidates[0].speaker_key)
    second = tool.execute({**action, "offset": int(cursor[1]), "text_offset": int(cursor[2])})
    assert "可读范围已变化" in second
    first_message = next(line for line in second.splitlines() if line.startswith("#"))
    assert first_message.startswith(f"#{int(cursor[1])+1} [")
    assert "键盘采购记录 0" not in second
