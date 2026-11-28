"""Invented archives and manual group notes only; no QQ sends or real model calls."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import admin_memory, answer_agent, answer_tools, chat_archive, memory_tools, speaker_identity

NOW = 1800000000.0
SECRET = b"invented-memory-tool-secret"


def setup_store(tmp_path, *, group=101):
    keyer = lambda gid, ns, val: speaker_identity.opaque_key(SECRET, gid, ns, val)
    config = chat_archive.config_from_values("true", "jsonl", str(tmp_path / "archive"), "12000")
    archive = chat_archive.ChatArchive(config)
    tool = memory_tools.MemoryTools(config, group, keyer=keyer, now=NOW + 100, bot_id="999")
    return keyer, archive, tool


def add_turn(keyer, archive, *, group=101, text="明天确认键盘采购", mid=1, user=22, when=NOW, name="虚构甲"):
    event = {
        "post_type": "message",
        "message_type": "group",
        "group_id": group,
        "user_id": user,
        "self_id": 999,
        "message_id": mid,
        "time": when,
        "sender": {"nickname": name},
        "message": [{"type": "text", "data": {"text": text}}],
    }
    assert archive.archive_inbound(event, bot_id=999) == "stored"
    return SimpleNamespace(
        turn_key=keyer(group, "turn", str(mid)),
        speaker_key=keyer(group, "speaker", str(user)),
        message_id=str(mid),
    )


@pytest.mark.parametrize("query,expected", [
    ("键盘 采购", True), ("键盘 鼠标", False), ("鼠标 OR 键盘", True),
    ("键盘 -鼠标", True), ("键盘 -采购", False), ("", True),
])
def test_boolean_query(query, expected):
    assert memory_tools.matches("确认键盘采购", query) is expected


def test_raw_open_history_and_scope_and_filters(tmp_path):
    keyer, archive, tool = setup_store(tmp_path)
    add_turn(keyer, archive)
    action = {"action": "search_history", "query": "键盘"}
    result = tool.execute(action)
    assert "明天确认键盘采购" in result and "虚构甲" in result and "Asia/Shanghai" in result
    assert "turn_key" not in result
    assert json.loads(tool.execute({**action, "speaker": "虚构乙"}))["results"] == []
    foreign = memory_tools.MemoryTools(archive.config, 202, keyer=keyer, now=NOW + 100)
    assert "明天确认" not in foreign.execute(action)
    assert not (tmp_path / "groups" / "202").exists()


def test_recalled_or_excluded_history_cannot_resurface(tmp_path):
    keyer, archive, tool = setup_store(tmp_path)
    stored = add_turn(keyer, archive)
    action = {"action": "search_history", "query": "键盘"}
    assert "明天确认" in tool.execute(action)
    excluded_tool = memory_tools.MemoryTools(
        archive.config, 101, keyer=keyer, now=NOW + 100,
        excluded=lambda: frozenset({stored.turn_key}),
    )
    assert "明天确认" not in excluded_tool.execute(action)
    assert archive.revoke_shared(101, "1") == "stored"
    assert "明天确认" not in tool.execute(action)


def test_restarted_owner_reads_same_verified_archive(tmp_path):
    keyer, archive, _ = setup_store(tmp_path)
    add_turn(keyer, archive)
    _, _, restarted = setup_store(tmp_path)
    assert "明天确认" in restarted.execute({"action": "search_history", "query": "键盘"})


def test_explicit_group_notes_save_delete_isolation_and_secret_rejection(tmp_path):
    groups_dir = tmp_path / "groups"
    saved_raw = admin_memory.save_group_note(101, "每周五晚八点固定组队打副本", group_config_dir=groups_dir, now=NOW)
    saved = json.loads(saved_raw)
    assert saved["status"] == "saved" and saved["note_id"].startswith("manual:")
    admin_memory.add_manual_entry(
        101, entry_type="prompt_guidance", text="本群讨论技术问题时先给简明结论", weight=2.0,
        group_config_dir=groups_dir, now=NOW + 1,
    )
    rendered = admin_memory.render_group_notes_for_prompt(101, group_config_dir=groups_dir)
    assert saved["note_id"] in rendered
    assert "(指导) 本群讨论技术问题时先给简明结论" in rendered
    assert "(备忘) 每周五晚八点固定组队打副本" in rendered
    assert admin_memory.render_group_notes_for_prompt(202, group_config_dir=groups_dir) == ""

    for bad in ("sk-" + "a" * 32, "https://example.test/secret", "成员QQ 123456789", "api_key=abc"):
        rejected = json.loads(admin_memory.save_group_note(101, bad, group_config_dir=groups_dir))
        assert rejected["status"] == "rejected"

    deleted = json.loads(admin_memory.delete_group_note(101, saved["note_id"], group_config_dir=groups_dir))
    assert deleted == {"status": "deleted", "note_id": saved["note_id"]}
    after = admin_memory.render_group_notes_for_prompt(101, group_config_dir=groups_dir)
    assert "固定组队打副本" not in after
    assert "先给简明结论" in after


def test_explicit_notes_injected_into_prompt_and_managed_by_native_tools(tmp_path, monkeypatch):
    from test_answer_agent import turn
    from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event

    bridge = load_bridge_module()
    configure_bridge(bridge)
    gid = 975688631
    monkeypatch.setattr(bridge, "GROUP_CONFIG_DIR", tmp_path / "groups")
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {gid, 202})
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(
        bridge, "direct_text_http_config_for_group",
        lambda *a, **kw: {"model": "fixture", "base_url": "https://invalid.test", "api_key_env": "NATIVE_TEST_KEY"},
    )

    # Tool catalog exposes explicit note tools and omits retired auto-memory tools.
    enabled = {t["function"]["name"] for t in answer_tools.enabled_tools(web=False, memory=False, images=False, notes=True)}
    assert enabled == {"save_memory_note", "delete_memory_note"}
    all_names = {t["function"]["name"] for t in answer_agent.TOOLS}
    assert {"search_history", "query_history", "search_images", "save_memory_note", "delete_memory_note"} <= all_names
    assert not ({"query_facts", "recall_events", "read_episode"} & all_names)

    rounds = []
    saved_id = []

    async def complete(messages, tools, **kwargs):
        rounds.append((messages.copy(), {t["function"]["name"] for t in tools}))
        assert {"save_memory_note", "delete_memory_note"} <= rounds[-1][1]
        if len(rounds) == 1:
            return turn(calls=[("save_memory_note", {"note": "下周三前收集所有报名表"})])
        if len(rounds) == 2:
            obs = json.loads(messages[-1]["content"])
            assert obs["status"] == "saved"
            saved_id.append(obs["note_id"])
            return turn("好，已经记下了。")
        if len(rounds) == 3:
            return turn(calls=[("delete_memory_note", {"note_id": saved_id[0]})])
        obs = json.loads(messages[-1]["content"])
        assert obs["status"] == "deleted"
        return turn("已经删掉那条备忘了。")

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    event = make_at_event(group_id=gid, text="记住下周三前收集所有报名表")
    res1, _ = asyncio.run(bridge.generate_direct_agent_reply("记住", gid, event, {}, "记住下周三前收集所有报名表"))
    assert res1["ok"] and res1["reply"] == "好，已经记下了。" and len(saved_id) == 1

    # Prompt now carries the saved group note for gid, and never leaks to group 202.
    prompt_same = str(bridge.build_prompt(event, "最近有什么备忘"))
    prompt_other = str(bridge.build_prompt({**event, "group_id": 202}, "最近有什么备忘"))
    assert "下周三前收集所有报名表" in prompt_same and saved_id[0] in prompt_same
    assert "下周三前收集所有报名表" not in prompt_other

    res2, _ = asyncio.run(bridge.generate_direct_agent_reply("忘掉", gid, event, {}, "把刚才记的那条删掉"))
    assert res2["ok"] and res2["reply"] == "已经删掉那条备忘了。"
    assert "下周三前收集所有报名表" not in str(bridge.build_prompt(event, "最近有什么备忘"))


def test_clean_name_triggers_env_aliases_work_alongside_legacy_names(monkeypatch):
    from test_direct_reply_inflight import load_bridge_module
    monkeypatch.delenv("PROACTIVE_NAME_TRIGGERS", raising=False)
    monkeypatch.delenv("PROACTIVE_NAME_TRIGGERS_BY_GROUP", raising=False)
    monkeypatch.setenv("NAME_TRIGGERS", "Esti,小E")
    monkeypatch.setenv("NAME_TRIGGERS_BY_GROUP", "101=Lamp|小灯")
    bridge = load_bridge_module()
    assert bridge.name_triggers_for_group(101) == ["Esti", "小E", "Lamp", "小灯"]
    assert bridge.name_triggers_for_group(202) == ["Esti", "小E"]
