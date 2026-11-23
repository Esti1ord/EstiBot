"""Short quoted follow-ups retain their referent through real prompt dispatch.

Invented fixtures verify transport and role separation, not model quality.
"""
import asyncio
from pathlib import Path

import pytest

from qq_hermes_bridge import persona_prompt, reply_actions
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native


@pytest.mark.parametrize("compiler", ["transcript_v1", "social_v2", "envelope", "legacy"])
@pytest.mark.parametrize("custom_role", [False, True])
def test_quoted_question_keeps_own_reply_despite_other_members_picture(monkeypatch, compiler, custom_role):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", compiler)
    base = Path(bridge.BASE_PERSONA_FILE).read_text()
    role = persona_prompt.GROUP_ROLE_HEADER + "\n你是温和寡言的旅行者，不熟悉的事会请教。" if custom_role else ""
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt",
                        lambda _: persona_prompt.bundle(base, role))
    previous = "你夸我挺勇，其实也就比你敢跟管理员顶嘴罢了。"
    response = "夸我一句，我还顺手损你一下，确实有点欠。"
    records = [
        {"group_id": GROUP, "message_id": 47, "user_id": 111, "name": "甲", "text": "你挺勇啊"},
        {"group_id": GROUP, "message_id": 48, "user_id": 999, "name": "Esti", "text": previous, "role": "机器人"},
        {"group_id": GROUP, "message_id": 49, "user_id": 222, "name": "乙", "text": "[图片]一家餐厅的招聘广告"},
    ]
    monkeypatch.setattr(bridge, "recent_messages_for_group", lambda _: records)
    event = make_at_event(text="？", group_id=GROUP, user_id=111, self_id=999, message_id=50)
    event["message"].insert(0, {"type": "reply", "data": {"id": "48", "qq": "999", "text": previous}})
    calls, sent = [], []

    async def complete(messages, tools, **kwargs):
        calls.append(messages)
        assert reply_actions.CONTEXT_POLICY in messages[0]["content"]
        assert previous in str(messages) and "招聘广告" in str(messages)
        assert "？" in messages[-1]["content"]
        assert "原话" in str(messages)
        assert ("### 正例示例6" in str(messages)) is ("### 正例示例6" in base and not custom_role)
        if custom_role:
            assert role in messages[0]["content"]
        if compiler == "transcript_v1":
            assert "短促疑问也先接住被引用的话" in messages[-1]["content"]
        return turn(response)

    async def send(group, message):
        sent.append(message)
        return {"ok": True, "message_id": 51}

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        {"event": event, "user_text": "？", "trigger": "at"}))
    assert result["replied"] and len(calls) == 1 and len(sent) == 1
    assert sent[0][-1]["data"]["text"] == response
