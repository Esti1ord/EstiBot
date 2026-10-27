import asyncio
import importlib.util
from pathlib import Path

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test_group_isolation_review", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    # These legacy file-override fixtures explicitly model this default group.
    module.TARGET_GROUP_ID = 975688631
    return module


def make_event(group_id, text="你好", user_id=111, nickname="提问者"):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": 3975680980,
        "sender": {"nickname": nickname},
        "message": [
            {"type": "at", "data": {"qq": "3975680980", "name": "Esti1ord"}},
            {"type": "text", "data": {"text": " " + text}},
        ],
    }


def test_missing_group_id_is_not_allowed():
    bridge = load_bridge_module()
    event = make_event(975688631)
    del event["group_id"]

    assert bridge.is_allowed_group(event) is False
    assert bridge.required_group_id_from_event(event) is None
    assert bridge.group_id_from_event(event, default=bridge.TARGET_GROUP_ID) == bridge.TARGET_GROUP_ID


def test_invalid_group_id_required_helper_does_not_use_default_fallback():
    bridge = load_bridge_module()
    event = make_event("not-a-group")

    assert bridge.is_allowed_group(event) is False
    assert bridge.required_group_id_from_event(event) is None
    assert bridge.group_id_from_event(event, default=bridge.TARGET_GROUP_ID) == bridge.TARGET_GROUP_ID


def test_second_group_does_not_receive_global_people_profiles(tmp_path):
    bridge = load_bridge_module()
    bridge.PERSONA_FILE = tmp_path / "persona.md"
    bridge.PEOPLE_FILE = tmp_path / "people.md"
    bridge.GROUP_CONFIG_DIR = tmp_path / "groups"
    bridge.PERSONA_FILE.write_text("默认人格", encoding="utf-8")
    bridge.PEOPLE_FILE.write_text("""# people\n\n## 1\n- 昵称：武汉人\n- 标签：武汉\n- 经历/背景：旧群的武汉资料。\n""", encoding="utf-8")
    (bridge.GROUP_CONFIG_DIR / "1079839771").mkdir(parents=True)
    (bridge.GROUP_CONFIG_DIR / "1079839771" / "persona.md").write_text("新群人格", encoding="utf-8")

    prompt = bridge.build_prompt(make_event(1079839771, "武汉怎么样"), "武汉怎么样")

    assert "新群人格" in prompt
    assert "旧群的武汉资料" not in prompt


def test_default_group_also_ignores_retired_global_people_profiles(tmp_path):
    bridge = load_bridge_module()
    bridge.PERSONA_FILE = tmp_path / "persona.md"
    bridge.PEOPLE_FILE = tmp_path / "people.md"
    bridge.GROUP_CONFIG_DIR = tmp_path / "groups"
    bridge.PERSONA_FILE.write_text("默认人格", encoding="utf-8")
    bridge.PEOPLE_FILE.write_text("""# people\n\n## 1\n- 昵称：武汉人\n- 标签：武汉\n- 经历/背景：旧群的武汉资料。\n""", encoding="utf-8")

    prompt = bridge.build_prompt(make_event(975688631, "武汉怎么样"), "武汉怎么样")

    assert "旧群的武汉资料" not in prompt



def configure_route_bridge(bridge):
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.USER_COOLDOWN_SECONDS = 0.0
    bridge.MAX_PENDING_DIRECT_REPLIES = 20
    bridge.DIRECT_COALESCE_WINDOW_MS = 0
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 70.0
    bridge.PROACTIVE_TRIGGER_THRESHOLDS_BY_GROUP = {}
    bridge.BOT_QQ = "3975680980"
    bridge.ALLOWED_GROUP_IDS = {975805598, 1079839771}
    bridge._recent_messages_by_group.clear()
    bridge._context_summaries_by_group.clear()
    bridge._proactive_state_by_group.clear()
    bridge._recent_activity_by_group.clear()
    bridge._last_user_reply_at.clear()
    bridge._processed_event_keys.clear()
    bridge._processed_event_key_set.clear()
    bridge._proactive_inflight_groups.clear()
    bridge._direct_reply_inflight_groups.clear()
    bridge._reply_queue_by_group.clear()
    bridge._reply_workers_by_group.clear()
    if hasattr(bridge, "_send_locks_by_group"):
        bridge._send_locks_by_group.clear()
    if hasattr(bridge, "_last_reply_at_by_group"):
        bridge._last_reply_at_by_group.clear()
    bridge._recent_outbound_by_group.clear()
    bridge._outbound_inflight_by_group.clear()
    bridge._recent_messages.clear()


class FakeRequest:
    def __init__(self, event):
        self.event = event
        self.headers = {}

    async def json(self):
        return self.event


def test_onebot_missing_group_id_is_ignored_without_reply_side_effects(monkeypatch):
    bridge = load_bridge_module()
    configure_route_bridge(bridge)
    event = make_event(975805598, text="会触发直接回复", user_id=222)
    del event["group_id"]
    calls = {"remember": 0, "direct_ocr": 0, "context_ocr": 0, "proactive": 0, "direct_action": 0, "worker": 0, "send": 0}

    monkeypatch.setattr(bridge, "remember_message", lambda *args, **kwargs: calls.__setitem__("remember", calls["remember"] + 1))
    monkeypatch.setattr(bridge, "schedule_direct_ocr_for_event", lambda *args, **kwargs: calls.__setitem__("direct_ocr", calls["direct_ocr"] + 1))
    monkeypatch.setattr(bridge, "schedule_context_ocr_for_event", lambda *args, **kwargs: calls.__setitem__("context_ocr", calls["context_ocr"] + 1))
    monkeypatch.setattr(bridge, "select_proactive_route_action", lambda *args, **kwargs: calls.__setitem__("proactive", calls["proactive"] + 1) or {"ok": True})
    monkeypatch.setattr(bridge, "select_direct_route_action", lambda *args, **kwargs: calls.__setitem__("direct_action", calls["direct_action"] + 1) or {"kind": "process_reply_intent", "group_id": 975805598})
    monkeypatch.setattr(bridge, "ensure_reply_worker", lambda *args, **kwargs: calls.__setitem__("worker", calls["worker"] + 1) or {"ok": True})

    async def fake_send(*args, **kwargs):
        calls["send"] += 1
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    result = asyncio.run(bridge.onebot_event(FakeRequest(event)))

    assert result == {"ok": True, "ignored": "missing_group_id"}
    assert calls == {"remember": 0, "direct_ocr": 0, "context_ocr": 0, "proactive": 0, "direct_action": 0, "worker": 0, "send": 0}
    assert bridge._reply_queue_by_group == {}
    assert bridge._recent_messages_by_group == {}


def test_onebot_invalid_group_id_does_not_fallback_to_default_group(monkeypatch):
    bridge = load_bridge_module()
    configure_route_bridge(bridge)
    event = make_event("not-a-group", text="会触发直接回复", user_id=333)
    remembered = []
    enqueued = []
    sent = []

    monkeypatch.setattr(bridge, "remember_message", lambda *args, **kwargs: remembered.append(args))
    monkeypatch.setattr(bridge, "enqueue_reply_intent", lambda group_id, intent: enqueued.append((group_id, intent)) or {"queued": True, "kind": intent.get("kind"), "queue_size": 1})

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    result = asyncio.run(bridge.onebot_event(FakeRequest(event)))

    assert result == {"ok": True, "ignored": "missing_group_id"}
    assert remembered == []
    assert enqueued == []
    assert sent == []
    assert bridge._reply_queue_by_group == {}
    assert bridge._recent_messages_by_group == {}


def test_proactive_route_uses_required_group_id_for_state(monkeypatch):
    bridge = load_bridge_module()
    configure_route_bridge(bridge)
    monkeypatch.setattr(bridge, "PROACTIVE_ENABLED", True)
    monkeypatch.setattr(bridge, "PROACTIVE_NIGHT_SCORE_MULTIPLIER", 1.0)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    event = make_event("not-a-group", text="精神状态不太行", user_id=444)
    event["message"] = [{"type": "text", "data": {"text": "精神状态不太行"}}]
    enqueued = []

    monkeypatch.setattr(
        bridge,
        "enqueue_reply_intent",
        lambda group_id, intent: enqueued.append((group_id, intent))
        or {"queued": True, "kind": intent.get("kind"), "queue_size": 1},
    )

    action = bridge.select_proactive_route_action(event, group_id=1079839771)

    assert action["kind"] == "process_reply_intent"
    assert action["group_id"] == 1079839771
    assert enqueued and enqueued[0][0] == 1079839771
    assert 1079839771 in bridge._proactive_state_by_group
    assert bridge.TARGET_GROUP_ID not in bridge._proactive_state_by_group


def test_non_allowlisted_group_ignored_then_allowlisted_direct_reply_still_enqueues(monkeypatch):
    bridge = load_bridge_module()
    configure_route_bridge(bridge)
    bridge.ALLOWED_GROUP_IDS = {975805598}
    sent = []
    prompts = []

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, purpose="unknown", **_kwargs):
        prompts.append((group_id, prompt))
        return "允许群回答"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_events():
        ignored = await bridge.onebot_event(FakeRequest(make_event(1079839771, text="不允许群", user_id=444)))
        allowed = await bridge.onebot_event(FakeRequest(make_event(975805598, text="允许群", user_id=555)))
        await bridge.wait_reply_worker(975805598)
        await bridge.wait_reply_worker(1079839771)
        return ignored, allowed

    ignored, allowed = asyncio.run(run_events())

    assert ignored["queued"] is True
    assert allowed["queued"] is True
    assert sorted(group_id for group_id, _prompt in prompts) == [975805598, 1079839771]
    assert sorted(sent) == [(975805598, "允许群回答"), (1079839771, "允许群回答")]
    assert 1079839771 in bridge._recent_messages_by_group
    assert bridge.reply_queue_size(1079839771) == 0


def test_test_request_can_choose_group_id():
    bridge = load_bridge_module()
    req = bridge.TestRequest(text="测试", group_id=1079839771)

    assert req.group_id == 1079839771
