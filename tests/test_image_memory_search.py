"""Invented image text + real temporary archive joins; no provider calls."""
import asyncio
import json
from datetime import datetime

import pytest

from qq_hermes_bridge import answer_agent, image_memory, image_memory_search, memory_tools, speaker_identity
from test_memory_tools import setup_store, add_turn, NOW


def prepare(tmp_path):
    tmp_path.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp_path.chmod(0o700)
    keyer, archive, tool = setup_store(tmp_path)
    groups_dir = tmp_path / "groups"
    groups_dir.mkdir(parents=True, exist_ok=True)
    groups_dir.chmod(0o700)
    tool.image_store = image_memory.ImageMemory(groups_dir / "101")
    return keyer, archive, tool


def add_image(keyer, archive, tool, *, body="型号 X42，售价 2499", **kwargs):
    candidate = add_turn(keyer, archive, **kwargs)
    assert tool.image_store.put((candidate.turn_key,), body, kind="basic", now=tool.now)
    return candidate


def test_joint_speaker_time_topic_and_visual_query(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    add_turn(keyer, archive, text="讨论显卡怎么买", mid=1, user=77, name="讨论者", when=NOW - 20)
    add_image(keyer, archive, tool, text="这是那张报价表", mid=2, user=22, name="小林", when=NOW)
    query = {"action": "search_images", "query": "2499", "topic": "显卡", "speaker": "小林", "hours": 1}
    result = tool.execute(query)
    assert "型号 X42" in result and "这是那张报价表" in result
    assert "小林" in result and "讨论显卡怎么买" in result
    assert "附近对话线索" in result and "不保证与图片同一话题" in result
    assert "型号 X42" not in tool.execute({**query, "speaker": "讨论者"})
    assert "型号 X42" not in tool.execute({**query, "topic": "相机"})


def test_recent_image_survives_large_index(tmp_path, monkeypatch):
    from qq_hermes_bridge import history_query
    keyer, archive, tool = prepare(tmp_path)
    add_image(keyer, archive, tool)
    index = history_query.HistoryIndex(archive.config, 101)
    monkeypatch.setattr(history_query.history_lexical, 'install', lambda connection: False)
    connection = index.connect_synced()
    try:
        connection.execute('''WITH RECURSIVE old(num) AS (
            VALUES(2) UNION ALL SELECT num+1 FROM old WHERE num<=50002)
            INSERT INTO messages SELECT 'r'||num,'f'||num,'old',?,'','22','member',num,
            'inbound','old text','[]',num FROM old''', (NOW-86400,))
        connection.commit()
    finally:
        connection.close()
    assert '型号 X42' in tool.execute({'action':'search_images', 'hours':1})
    result = tool.execute({'action':'search_images'})
    assert '型号 X42' in result and '覆盖不完整' in result


def test_image_date_is_beijing_calendar_not_utc_or_storage_time(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    source_time = datetime(2026, 9, 21, 0, 5, tzinfo=image_memory_search.LOCAL_TIMEZONE).timestamp()
    tool.now = source_time + 86400
    add_image(keyer, archive, tool, mid=1, when=source_time, body="凌晨价格表")
    query = {"action": "search_images", "after": "2026-09-21", "before": "2026-09-21"}
    assert "凌晨价格表" in tool.execute(query)
    assert "凌晨价格表" not in tool.execute({**query, "after": "2026-09-22", "before": "2026-09-22"})


def test_nearby_context_is_bounded_and_rechecked_after_deletion(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    add_turn(keyer, archive, text="遥远相机话题", mid=1, when=NOW - 500)
    add_turn(keyer, archive, text="这里讨论显卡", mid=2, when=NOW - 10)
    add_image(keyer, archive, tool, text="看图片", mid=3)
    query = {"action": "search_images", "topic": "显卡"}
    assert "型号 X42" in tool.execute(query)
    assert "型号 X42" not in tool.execute({**query, "topic": "相机"})
    assert archive.revoke_shared(101, "2") == "stored"
    assert "型号 X42" not in tool.execute(query)
    assert "型号 X42" in tool.execute({"action": "search_images", "query": "2499"})
    assert archive.revoke_shared(101, "3") == "stored"
    assert "型号 X42" not in tool.execute({"action": "search_images", "query": "2499"})


def test_duplicate_nicknames_remain_distinct_and_group_isolation(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    add_image(keyer, archive, tool, mid=1, user=22, name="同名", body="甲图", when=NOW - 10)
    add_image(keyer, archive, tool, mid=2, user=33, name="同名", body="乙图")
    result = tool.execute({"action": "search_images", "speaker": "同名"})
    label_a = speaker_identity.account_label(keyer(101, "speaker", 22))
    label_b = speaker_identity.account_label(keyer(101, "speaker", 33))
    assert "甲图" in result and "乙图" in result and label_a in result and label_b in result
    assert label_a != label_b
    foreign = memory_tools.MemoryTools(
        archive.config, 202, keyer=keyer, now=tool.now,
        image_store=image_memory.ImageMemory(tmp_path / "groups" / "202"),
    )
    assert "甲图" not in foreign.execute({"action": "search_images"})


def test_missing_archive_still_returns_visual_but_never_guesses_nickname(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    stored = add_image(keyer, archive, tool)
    # Without archive details, eligible visual observations remain readable when turn_key is known,
    # while missing archive config fails closed rather than guessing speaker names.
    detached = memory_tools.MemoryTools(None, 101, keyer=keyer, now=tool.now, image_store=tool.image_store)
    assert "覆盖不完整" in detached.execute({"action": "search_images"})
    assert "型号 X42" not in detached.execute({"action": "search_images", "speaker": "虚构甲"})
    direct = tool.image_store.search(
        "2499",
        eligible={stored.turn_key: memory_tools.ImageSource(stored.turn_key, NOW, stored.speaker_key)},
        partial=True,
        matches=memory_tools.matches,
        now=tool.now,
    )
    assert "型号 X42" in direct and "覆盖不完整" in direct


def test_ranking_prefers_visual_matches_and_recent_uses_message_time(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    add_image(keyer, archive, tool, mid=1, text="旧图", when=NOW - 1000, body="旧图显卡 2499")
    add_turn(keyer, archive, text="显卡话题", mid=2, when=NOW - 10)
    add_image(keyer, archive, tool, mid=3, text="新图", body="新图 X42")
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
    _, _, tool = prepare(tmp_path)
    assert "图片识别记忆" not in tool.execute({"action": "search_images", **fields})


def test_native_schema_allows_joint_filters_but_not_paths_or_foreign_group():
    schema = answer_agent.SEARCH_IMAGES_TOOL
    assert answer_agent.valid_arguments(
        {"query": "表", "topic": "显卡", "speaker": "小林", "hours": 1, "order": "recent"},
        schema,
    )
    assert not answer_agent.valid_arguments({"query": "表", "group_id": 202}, schema)
    assert not answer_agent.valid_arguments({"query": "表", "path": "/etc/passwd"}, schema)


def test_output_budget_allows_multiple_long_image_candidates(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    for n in range(10):
        add_image(keyer, archive, tool, mid=n + 1, when=NOW - n, text=f"图{n}", body=f"候选{n} " + "图中文字" * 1100)
    result = tool.execute({"action": "search_images", "order": "recent"})
    assert len(result) <= 8000
    assert all(f"候选{n}" in result for n in range(8))
    assert "候选8 " not in result and "还有更多" in result


def test_restarted_join_reads_existing_rows_without_rewriting_image_memory(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    add_image(keyer, archive, tool, text="价格表配文", name="小林")
    before = tool.image_store.path.read_bytes()
    restarted = memory_tools.MemoryTools(
        archive.config, 101, keyer=keyer, now=tool.now,
        image_store=image_memory.ImageMemory(tool.image_store.directory),
    )
    assert "型号 X42" in restarted.execute({"action": "search_images", "speaker": "小林", "topic": "价格表"})
    assert tool.image_store.path.read_bytes() == before


def test_late_keyword_is_visible_in_excerpt_and_raw_links_are_not_returned(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    add_image(keyer, archive, tool, text="测试配文", body="无关文字" * 1100 + "目标型号 QZ77 https://example.test/private")
    result = tool.execute({"action": "search_images", "query": "QZ77"})
    assert "QZ77" in result and "https://" not in result


def test_deep_batch_requires_all_sources_but_date_and_speaker_bind_same_source(tmp_path):
    keyer, archive, tool = prepare(tmp_path)
    older = add_turn(keyer, archive, mid=1, name="小林", when=NOW - 7200)
    newer = add_turn(keyer, archive, mid=2, name="小王", when=NOW)
    tool.image_store.put((older.turn_key, newer.turn_key), "两图差异 QZ77", kind="deep", now=tool.now)
    query = {"action": "search_images", "query": "QZ77", "hours": 1, "speaker": "小王"}
    assert "两图差异 QZ77" in tool.execute(query)
    assert "两图差异 QZ77" not in tool.execute({**query, "speaker": "小林"})
    assert archive.revoke_shared(101, "1") == "stored"
    assert "两图差异 QZ77" not in tool.execute(query)


def test_runtime_native_agent_returns_joint_image_evidence(monkeypatch, tmp_path):
    from test_answer_agent import turn
    from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event

    bridge = load_bridge_module()
    configure_bridge(bridge)
    keyer, archive, tool = prepare(tmp_path / "joint")
    add_turn(keyer, archive, mid=1, text="显卡话题", when=NOW - 10)
    add_image(keyer, archive, tool, mid=2, name="小林", text="报价表")
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {101})
    monkeypatch.setattr(bridge, "IMAGE_MEMORY_ENABLED", True)
    monkeypatch.setattr(bridge, "GROUP_CONFIG_DIR", tool.image_store.directory.parent)
    monkeypatch.setattr(bridge, "memory_opaque_key", keyer)
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_CONFIG", archive.config)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(
        bridge, "direct_text_http_config_for_group",
        lambda *a, **kw: {"model": "invented", "base_url": "https://invalid.test", "api_key_env": "NATIVE_TEST_KEY"},
    )
    original = memory_tools.MemoryTools
    monkeypatch.setattr(memory_tools, "MemoryTools", lambda *args, **kw: original(*args, now=NOW + 100, **kw))
    seen = []

    async def complete(messages, tools, **kwargs):
        seen.append(messages.copy())
        if len(seen) == 1:
            return turn(calls=[("search_images", {"query": "2499", "topic": "显卡", "speaker": "小林"})])
        assert "型号 X42" in messages[-1]["content"] and "小林" in messages[-1]["content"]
        return turn("小林发的报价表里型号是 X42，售价 2499。")

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    event = make_at_event(group_id=101, text="小林讨论显卡时的价格表")
    result, _ = asyncio.run(bridge.generate_direct_agent_reply("测试", 101, event, {}, "小林讨论显卡时的价格表"))
    assert result["ok"] and "X42" in result["reply"]
