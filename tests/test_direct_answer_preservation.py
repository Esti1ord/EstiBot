"""Synthetic direct-answer regressions; no provider or QQ traffic."""
import asyncio

import pytest

from qq_hermes_bridge import text_utils
from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event


ANSWERS = (
    "先固定容器截面 A，入口流量 u，出口系数 k。\n\n"
    "质量守恒：A dh/dt=u-k√h。\n\n"
    "平衡点：u₀=k√h₀。\n\n"
    "线性化：A dδh/dt=δu-kδh/(2√h₀)。\n\n"
    "传递函数：δh(s)/δu(s)=1/(As+k/(2√h₀))。",
    "比较前先固定等级和目标抗性。\n\n"
    "- 第一种随当前生命比例变化。\n- 第二种计入自身特性与场地。\n"
    "- 命中弱点另有乘数。\n\n中性与弱点目标应分开比较。",
    "先确认标签要求冷藏还是允许常温。\n\n"
    "1. 需冷链的按标签温度冷藏。\n2. 保存更久前确认可否冷冻。\n"
    "3. 真空包装不等于无菌。\n\n运输温度或处理方式不明时向商家确认。",
    "作为一个 AI，我先说明一下。\n\n- 第一条\n- 第二条\n- 第三条",
)


@pytest.mark.parametrize("renderer", ["transcript_v1", "social_v2", "envelope", "legacy"])
@pytest.mark.parametrize("answer", ANSWERS)
def test_direct_preserves_first_answer_without_style_retry(monkeypatch, renderer, answer):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", renderer)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", True)
    monkeypatch.setattr(bridge, "PUNCTUATION_STYLE_ENABLED", False)
    calls = []

    def generate(*args, **kwargs):
        calls.append(kwargs["purpose"])
        return answer

    monkeypatch.setattr(bridge, "generate_direct_text_raw", generate)
    prompt = bridge.build_prompt(make_at_event(text="Esti 解释这道题"), "解释这道题")
    result = bridge.generate_direct_reply(prompt, 975688631)

    assert not result["generation_failed"]
    assert result["guard_reason"] == "accepted"
    assert calls == ["direct_reply"]
    assert result["reply"] == answer


def test_mocked_inbound_sends_and_remembers_expanded_answer_once(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", True)
    monkeypatch.setattr(bridge, "PUNCTUATION_STYLE_ENABLED", False)
    sent, calls = [], []
    answer = ANSWERS[0]

    def generate(*args, **kwargs):
        calls.append(kwargs["purpose"])
        return answer

    async def send(group_id, message):
        sent.append(message)
        return {"status": "ok", "retcode": 0}

    monkeypatch.setattr(bridge, "generate_direct_text_raw", generate)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    event = make_at_event(text="Esti 解释这道题", user_id=1, message_id=905)
    result = asyncio.run(bridge.process_direct_reply_intent(
        975688631, {"kind": "direct", "event": event, "user_text": "解释这道题", "trigger": "at"},
    ))

    assert result["replied"] is True
    assert calls == ["direct_reply"]
    delivered = answer.replace("\n\n", "\n")
    assert sent == ["[CQ:reply,id=905]" + delivered]
    stored = [item for item in bridge.recent_messages_for_group(975688631)
              if item.get("role", "").startswith("机器人") and "正在生成回复" not in item.get("role", "")]
    assert len(stored) == 1
    assert stored[0]["text"].endswith(delivered)


def test_paragraph_preservation_keeps_cleanup_and_hard_output_cap():
    raw = "#18 Esti：@123456789 第一段。\n\n第二段。\n\n第三段。"
    clean = "第一段。\n\n第二段。\n\n第三段。"
    assert text_utils.finalize_reply(raw, max_chars=450, empty_reply="失败",
                                     punctuation_style_enabled=False, preserve_paragraphs=True) == clean
    assert text_utils.finalize_reply(raw, max_chars=12, empty_reply="失败",
                                     punctuation_style_enabled=False, preserve_paragraphs=True) == clean[:12]
    assert text_utils.finalize_reply(raw, max_chars=450, empty_reply="失败",
                                     punctuation_style_enabled=False) == "第一段。 第二段。 第三段。"


@pytest.mark.parametrize("unsafe", [
    "我选择保持沉默，不输出内容。\n\n其他解释。",
    "<tool_call>private argument",
])
def test_detail_preservation_does_not_make_control_or_meta_output_sendable(monkeypatch, unsafe):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", True)
    calls = []
    monkeypatch.setattr(bridge, "generate_direct_text_raw",
                        lambda *a, **kw: calls.append(kw["purpose"]) or unsafe)
    prompt = bridge.build_prompt(make_at_event(text="Esti 解释这道题"), "解释这道题")
    result = bridge.generate_direct_reply(prompt, 975688631)
    assert result["generation_failed"] is True
    assert calls == ["direct_reply", "direct_reply_retry"]
    assert "private argument" not in result["reply"]
