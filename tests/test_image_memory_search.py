"""Invented image text + real temporary archive/episode joins; no provider calls."""
import asyncio
import json
from datetime import datetime

import pytest

from qq_hermes_bridge import image_memory, image_memory_search, memory_tools, speaker_identity
from test_memory_tools import setup_store, add_turn, NOW


def prepare(tmp_path):
    tmp_path.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp_path.chmod(0o700)
    service, archive, repo, tool = setup_store(tmp_path)
    repo.database_path.parent.parent.mkdir(parents=True, exist_ok=True)
    repo.database_path.parent.parent.chmod(0o700)
    tool.image_store = image_memory.ImageMemory(repo.database_path.parent)
    return service, archive, repo, tool


def add_image(service, archive, repo, tool, *, body="型号 X42，售价 2499", **kwargs):
    kwargs.setdefault("episode", "image-" + str(kwargs.get("mid", 1)))
    candidate = add_turn(service, archive, repo, **kwargs)
    assert tool.image_store.put((candidate.turn_key,), body, kind="basic", now=tool.now)
    return candidate


def test_joint_speaker_time_topic_and_visual_query(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    add_turn(service, archive, repo, text="讨论显卡怎么买", mid=1, user=77, name="讨论者", when=NOW-20)
    add_image(service, archive, repo, tool, text="这是那张报价表", mid=2, user=22, name="小林", when=NOW)
    query = {"action": "search_images", "query": "2499", "topic": "显卡", "speaker": "小林", "hours": 1}
    result = tool.execute(query)
    assert "型号 X42" in result and "这是那张报价表" in result
    assert "小林" in result and "讨论显卡怎么买" in result
    assert "附近对话线索" in result and "不保证与图片同一话题" in result
    assert "型号 X42" not in tool.execute({**query, "speaker": "讨论者"})
    assert "型号 X42" not in tool.execute({**query, "topic": "相机"})


def test_image_date_is_beijing_calendar_not_utc_or_storage_time(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    source_time = datetime(2026, 9, 21, 0, 5, tzinfo=image_memory_search.LOCAL_TIMEZONE).timestamp()
    tool.now = source_time + 86400
    add_image(service, archive, repo, tool, mid=1, when=source_time, body="凌晨价格表")
    query = {"action": "search_images", "after": "2026-09-21", "before": "2026-09-21"}
    assert "凌晨价格表" in tool.execute(query)
    assert "凌晨价格表" not in tool.execute({**query, "after": "2026-09-22", "before": "2026-09-22"})


def test_nearby_context_is_bounded_and_rechecked_after_deletion(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    add_turn(service, archive, repo, text="遥远相机话题", episode="old", mid=1, when=NOW-500)
    add_turn(service, archive, repo, text="这里讨论显卡", episode="topic", mid=2, when=NOW-10)
    add_image(service, archive, repo, tool, text="看图片", episode="image", mid=3)
    query = {"action": "search_images", "topic": "显卡"}
    assert "型号 X42" in tool.execute(query)
    assert "型号 X42" not in tool.execute({**query, "topic": "相机"})
    repo.delete_episode("topic")
    assert "型号 X42" not in tool.execute(query)
    assert "型号 X42" in tool.execute({"action": "search_images", "query": "2499"})
    repo.delete_episode("image")
    assert "型号 X42" not in tool.execute({"action": "search_images", "query": "2499"})


def test_duplicate_nicknames_remain_distinct_and_group_isolation(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    add_image(service, archive, repo, tool, mid=1, user=22, name="同名", body="甲图", when=NOW-10)
    add_image(service, archive, repo, tool, mid=2, user=33, name="同名", body="乙图")
    result = tool.execute({"action": "search_images", "speaker": "同名"})
    label_a = speaker_identity.account_label(service.opaque_key(repo.group_id, "speaker", 22))
    label_b = speaker_identity.account_label(service.opaque_key(repo.group_id, "speaker", 33))
    assert "甲图" in result and "乙图" in result and label_a in result and label_b in result
    assert label_a != label_b
    foreign_repo = service.repository_for_group(202)
    foreign = memory_tools.MemoryTools(foreign_repo, tool.reader, now=tool.now,
                                      image_store=image_memory.ImageMemory(foreign_repo.database_path.parent))
    assert "甲图" not in foreign.execute({"action": "search_images"})


def test_missing_archive_still_returns_visual_but_never_guesses_nickname(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    add_image(service, archive, repo, tool)
    tool.reader = None
    result = tool.execute({"action": "search_images", "query": "2499"})
    assert "型号 X42" in result and "覆盖不完整" in result
    assert "型号 X42" not in tool.execute({"action": "search_images", "speaker": "虚构甲"})


def test_ranking_prefers_visual_matches_and_recent_uses_message_time(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    add_image(service, archive, repo, tool, mid=1, text="旧图", when=NOW-1000, body="旧图显卡 2499")
    add_turn(service, archive, repo, text="显卡话题", mid=2, when=NOW-10)
    add_image(service, archive, repo, tool, mid=3, text="新图", body="新图 X42")
    result = tool.execute({"action": "search_images", "query": "显卡"})
    assert result.index("旧图显卡") < result.index("新图 X42")
    result = tool.execute({"action": "search_images", "order": "recent"})
    assert result.index("新图 X42") < result.index("旧图显卡")
    tool.now += 3600
    assert "新图 X42" not in tool.execute({"action": "search_images", "hours": 1})


@pytest.mark.parametrize("fields", [
    {"topic": []}, {"hours": True}, {"hours": -1}, {"order": "random"}, {"after": "yesterday"},
])
def test_invalid_fields_do_not_search(tmp_path, fields):
    _, _, _, tool = prepare(tmp_path)
    assert "图片识别记忆" not in tool.execute({"action": "search_images", **fields})


def test_model_can_choose_joint_filters_but_not_paths_or_foreign_group():
    actions = iter([
        {"action": "search_images", "query": "表", "topic": "显卡", "speaker": "小林", "hours": 1, "order": "recent", "group_id": 202},
        {"action": "search_images", "query": "表", "topic": "显卡", "speaker": "小林", "hours": 1, "order": "recent"},
        {"action": "answer", "sources": [1]},
    ])
    calls = []
    async def decide(prompt, timeout):
        assert '"local_timezone": "Asia/Shanghai"' in prompt
        return json.dumps(next(actions), ensure_ascii=False)
    async def execute(action):
        calls.append(action)
        return "实际查得的图片证据"
    result = asyncio.run(memory_tools.recall("刚才小林讨论显卡的表", decide=decide, execute=execute))
    assert len(calls) == 1 and "图片证据" in result


def test_output_budget_allows_multiple_long_image_candidates(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    for n in range(10):
        add_image(service, archive, repo, tool, mid=n+1, when=NOW-n, text=f"图{n}", body=f"候选{n} " + "图中文字"*1100)
    result = tool.execute({"action": "search_images", "order": "recent"})
    assert len(result) <= 8000
    assert all(f"候选{n}" in result for n in range(8))
    assert "候选8 " not in result and "还有更多" in result


def test_restarted_join_reads_existing_rows_without_rewriting_image_memory(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    add_image(service, archive, repo, tool, text="价格表配文", name="小林")
    before = tool.image_store.path.read_bytes()
    restarted = memory_tools.MemoryTools(repo, tool.reader, now=tool.now,
        image_store=image_memory.ImageMemory(repo.database_path.parent))
    assert "型号 X42" in restarted.execute({"action": "search_images", "speaker": "小林", "topic": "价格表"})
    assert tool.image_store.path.read_bytes() == before


def test_late_keyword_is_visible_in_excerpt_and_raw_links_are_not_returned(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    add_image(service, archive, repo, tool, text="测试配文", body="无关文字"*1100 + "目标型号 QZ77 https://example.test/private")
    result = tool.execute({"action": "search_images", "query": "QZ77"})
    assert "QZ77" in result and "https://" not in result


def test_deep_batch_requires_all_sources_but_date_and_speaker_bind_same_source(tmp_path):
    service, archive, repo, tool = prepare(tmp_path)
    older = add_turn(service, archive, repo, episode="old", mid=1, name="小林", when=NOW-7200)
    newer = add_turn(service, archive, repo, episode="new", mid=2, name="小王", when=NOW)
    tool.image_store.put((older.turn_key, newer.turn_key), "两图差异 QZ77", kind="deep", now=tool.now)
    query = {"action": "search_images", "query": "QZ77", "hours": 1, "speaker": "小王"}
    assert "两图差异 QZ77" in tool.execute(query)
    assert "两图差异 QZ77" not in tool.execute({**query, "speaker": "小林"})
    repo.delete_episode("old")
    assert "两图差异 QZ77" not in tool.execute(query)


def test_runtime_orchestrator_returns_joint_image_evidence(monkeypatch, tmp_path):
    from dataclasses import replace
    import bridge
    from test_episodic_recall_runtime import configure
    configure(monkeypatch, tmp_path)
    service, archive, repo, tool = prepare(tmp_path / "joint")
    add_turn(service, archive, repo, mid=1, text="显卡话题", when=NOW-10)
    add_image(service, archive, repo, tool, mid=2, name="小林", text="报价表")
    monkeypatch.setattr(bridge, "IMAGE_MEMORY_ENABLED", True)
    monkeypatch.setattr(bridge, "GROUP_CONFIG_DIR", repo.database_path.parent.parent)
    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", replace(
        bridge.EPISODIC_MEMORY_SETTINGS, model_recall_enabled=True))
    monkeypatch.setattr(bridge, "episodic_memory_service_runtime", lambda: service)
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_CONFIG", tool.reader._config)
    original = memory_tools.MemoryTools
    monkeypatch.setattr(memory_tools, "MemoryTools", lambda *args, **kw: original(*args, now=NOW+100, **kw))
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda gid: {"model": "invented"})
    actions = iter([{"action": "search_images", "query": "2499", "topic": "显卡", "speaker": "小林"},
                    {"action": "answer", "sources": [1]}])
    monkeypatch.setattr(bridge, "run_text_http_result", lambda *args, **kw: {"ok": True, "text": json.dumps(next(actions))})
    result = asyncio.run(bridge.orchestrate_direct_memory(101, "小林讨论显卡时的价格表"))
    assert result.group_id == 101 and "型号 X42" in result.text and "小林" in result.text
