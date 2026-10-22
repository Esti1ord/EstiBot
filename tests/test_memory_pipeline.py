import asyncio

from qq_hermes_bridge import memory_tools
from qq_hermes_bridge.episodic_memory_runtime import load_episodic_memory_settings
from test_direct_reply_inflight import load_bridge_module, configure_bridge, make_at_event
from test_memory_tools import setup_store, add_turn


def test_memory_reaches_final_generation_but_not_web_planner(monkeypatch, tmp_path):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", load_episodic_memory_settings({
        "EPISODIC_MEMORY_PROMPT_ENABLED": "true",
        "EPISODIC_MEMORY_ALL_GROUPS": "true",
    }, allowed_group_ids={101}))
    monkeypatch.setattr(bridge, "GROUP_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(bridge, "recent_messages_for_group", lambda _: [])
    sent = []

    async def memory(group, text):
        assert group == 101
        return memory_tools.RecallContext(101, "虚构历史：我们约在蓝杉书店集合")

    async def search(group, text):
        assert "蓝杉书店" not in text
        return {"status": "not_required", "duration_ms": 0, "context": ""}

    def generate(prompt, group_id=None, **kwargs):
        assert "蓝杉书店" in prompt
        return {"ok": True, "generation_failed": False, "reply": "之前约在蓝杉书店。"}

    async def send(group, message):
        sent.append(message)
        return {"ok": True}

    monkeypatch.setattr(bridge, "orchestrate_direct_memory", memory)
    monkeypatch.setattr(bridge, "orchestrate_direct_search", search)
    monkeypatch.setattr(bridge, "generate_direct_reply", generate)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    event = make_at_event(text="集合去哪", group_id=101, user_id=22, self_id=999)
    result = asyncio.run(bridge.process_direct_reply_intent(101, {
        "kind": "direct", "event": event, "user_text": "集合去哪", "trigger": "at",
    }))
    assert result["replied"] and len(sent) == 1 and "蓝杉书店" in sent[0]


def test_history_date_ranges_can_exclude_recent_and_find_older(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    add_turn(service, archive, repo)
    query = {"action": "search_history", "query": "键盘"}
    assert "明天确认" in tool.execute({**query, "after": "2027-01-01", "before": "2027-01-31"})
    assert "明天确认" not in tool.execute({**query, "before": "2026-12-31"})
    assert "日期格式" in tool.execute({**query, "after": "bad"})
