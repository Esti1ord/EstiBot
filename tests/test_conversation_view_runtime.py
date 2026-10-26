"""A1 group isolation and actual native queue integration with mocked I/O."""
import asyncio
from copy import deepcopy

import pytest

from qq_hermes_bridge import conversation_view as cv
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native
from test_conversation_view import original_messages


def configure(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "CONVERSATION_VIEW_ENABLED", True)
    monkeypatch.setattr(bridge, "CONVERSATION_VIEW_TEST_GROUP_ID", GROUP)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    monkeypatch.setattr(bridge, "DIRECT_PROMPT_TOTAL_BUDGET_CHARS", 48000)
    monkeypatch.setattr(bridge, "current_date_context", lambda: "虚构日期")
    return bridge


@pytest.mark.parametrize("disabled", ["switch", "empty_scope", "outside", "private", "agent", "renderer"])
def test_ineligible_requests_are_byte_identical(monkeypatch, disabled):
    bridge = configure(monkeypatch)
    event = make_at_event(message_id=51)
    if disabled == "empty_scope":
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_TEST_GROUP_ID", None)
    elif disabled == "outside":
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_TEST_GROUP_ID", GROUP + 1)
    elif disabled == "private":
        event["message_type"] = "private"
    elif disabled == "agent":
        monkeypatch.setattr(bridge, "DIRECT_ANSWER_AGENT_ENABLED", False)
    elif disabled == "renderer":
        monkeypatch.setattr(bridge, "PROMPT_RENDERER", "social_v2")
    elif disabled == "switch":
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_ENABLED", False)
    tested = bridge.build_prompt(deepcopy(event), "测试")
    monkeypatch.setattr(bridge, "CONVERSATION_VIEW_ENABLED", False)
    baseline = bridge.build_prompt(deepcopy(event), "测试")
    assert str(tested) == str(baseline)
    assert tested.messages == baseline.messages
    assert cv.READING_GUIDE not in str(tested)


def test_snapshot_source_replaces_live_buffer_and_keeps_original_material(monkeypatch):
    bridge = configure(monkeypatch)
    event = make_at_event(message_id=51)
    bridge.recent_messages_for_group(GROUP).append(
        {"message_id": "50", "user_id": 222, "name": "甲", "text": "冻结原话"})
    intent = {"kind": "direct", "event": event, "user_text": "测试", "trigger": "at"}
    bridge.enqueue_reply_intent(GROUP, intent)
    event = {**event, "_reply_context_snapshot": intent["_reply_context_snapshot"]}
    bridge.recent_messages_for_group(GROUP).append(
        {"message_id": "52", "user_id": 333, "name": "乙", "text": "快照外新消息"})
    candidate = bridge.build_prompt(deepcopy(event), "测试")
    assert cv.READING_GUIDE in candidate
    assert "快照外新消息" not in candidate
    monkeypatch.setattr(bridge, "CONVERSATION_VIEW_ENABLED", False)
    baseline = bridge.build_prompt(deepcopy(event), "测试")
    assert original_messages(candidate) == baseline.messages
    other = {**event, "group_id": GROUP + 1}
    with pytest.raises(ValueError, match="direct_context_changed"):
        bridge.build_prompt(other, "测试")


@pytest.mark.parametrize("real_at,revoke", [(True, False), (False, False), (True, "model"), (True, "wait")])
def test_native_path_same_calls_obligation_silence_and_revocation(monkeypatch, real_at, revoke):
    bridge = configure(monkeypatch)
    event = make_at_event(message_id=51)
    if not real_at:
        event["message"] = [s for s in event["message"] if s["type"] != "at"]
    seen, sent = [], []

    async def complete(messages, schemas, **kwargs):
        seen.append(deepcopy(messages))
        if revoke == "model":
            bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
        if not real_at:
            return turn(calls=[("skip_reply", {})])
        return turn("两点出发")

    async def send(group, message):
        sent.append((group, message))
        return {"status": "ok", "data": {"message_id": 61}}

    async def forbidden(*args, **kwargs):
        pytest.fail("information projection must not request extra evidence")

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    monkeypatch.setattr(bridge.answer_tools.PublicResearch, "execute", forbidden)
    if revoke == "wait":
        monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 30)
        monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())
        async def wait(_):
            bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
            # Switching off while waiting cannot bypass the captured guard.
            bridge.CONVERSATION_VIEW_ENABLED = False
        monkeypatch.setattr(bridge.asyncio, "sleep", wait)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        "event": event, "user_text": "Esti怎么看", "trigger": "at" if real_at else "name"}))
    assert len(seen) == 1
    assert any(cv.READING_GUIDE in m["content"] for m in seen[0])
    assert bool(sent) == (real_at and not revoke)
    assert result["replied"] == bool(sent)
    if revoke:
        assert result["ignored"] == "conversation_view_source_changed"


@pytest.mark.parametrize("naturalness", [False, True])
def test_wrapping_does_not_duplicate_cached_image_material(monkeypatch, naturalness):
    from qq_hermes_bridge import media
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", naturalness)
    monkeypatch.setattr(bridge, "OCR_INCLUDE_IN_PROMPT", True)
    monkeypatch.setattr(bridge, "ocr_enabled_for_route", lambda *a: True)
    monkeypatch.setattr(bridge, "IMAGE_MEMORY_ENABLED", False)
    monkeypatch.setattr(bridge, "cached_ocr_reference_result", lambda *a, **k:
        media.MediaRecognition(0, "image", "ok", text='第一行\n第二行"引文"'))
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **k: False)
    seen = []
    async def complete(messages, schemas, **kwargs):
        seen.append(deepcopy(messages))
        return turn("两张图都有两行文字。")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    event = make_at_event(text="两张图写了什么？")
    event["message"] += [{"type": "image", "data": {"file": name}} for name in ("first", "second")]
    image_text = media.format_media_context(
        [media.MediaRecognition(0, "image", "ok", text='第一行\n第二行"引文"')], max_chars=0)
    prompt = bridge.build_prompt(event, "两张图写了什么？", media_context=image_text)
    assert prompt.source_text and image_text in prompt.source_text
    assert deepcopy(prompt).source_text == prompt.source_text
    asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, "两张图写了什么？"))
    assert len(seen) == 1
    text = "\n".join(m.get("content", "") for m in seen[0])
    assert text.count("- 图片1：文字：第一行") == 1
    assert text.count("- 图片2：文字：第一行") == 1
