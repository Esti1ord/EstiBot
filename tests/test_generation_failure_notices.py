import asyncio

import pytest

from qq_hermes_bridge import reply_processing
from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event


@pytest.mark.parametrize("reason, expected", [
    ("understanding_context_budget", "本次对话内容过长，超出上下文容量，未能完成回答。"),
    ("controller_context_budget", "本次对话内容过长，超出上下文容量，未能完成回答。"),
    ("token_budget", "本次回答的输出额度已用尽，未能完成回答。"),
    ("round_budget", "本次处理已达到轮次上限，未能完成回答。"),
    ("timeout", "本次回答处理超时，请稍后重试。"),
    ("understanding_invalid", "模型返回格式异常，未能完成回答。"),
    ("controller_protocol", "模型未按要求完成回答步骤，未能完成回答。"),
    ("text_protocol", "模型未按要求完成回答步骤，未能完成回答。"),
    ("understanding_source_mismatch", "相关消息或引用无法匹配，本次回答已中止。"),
    ("empty_answer", "模型未返回有效回答，请重试。"),
    ("invalid_tool_calls", "模型返回格式异常，未能完成回答。"),
    ("transport_error", "连接模型服务失败，请稍后重试。"),
    ("http_status", "模型服务返回错误，本次回答失败，请稍后重试。"),
    ("http_config_missing", "模型服务配置异常，暂时无法回答。"),
    ("provider body: private secret", "本次回答生成失败，请稍后重试。"),
])
def test_native_failure_reason_reaches_send_and_annotated_history(monkeypatch, reason, expected):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "DIRECT_ANSWER_AGENT_ENABLED", True)
    sent = []
    calls = []
    logs = []

    async def generate(*args, **kwargs):
        calls.append(1)
        return bridge._failed_direct_generation(975688631, reason), {}

    async def send(group_id, message, once=False, **kwargs):
        sent.append((group_id, message, once))
        return {"ok": True}, False

    monkeypatch.setattr(bridge, "generate_direct_agent_reply", generate)
    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", send)
    monkeypatch.setattr(bridge, "log", logs.append)
    event = make_at_event(message_id=301, user_id=1)
    result = asyncio.run(bridge.process_direct_reply_intent(975688631, {
        "kind": "direct", "event": event, "user_text": "invented", "trigger": "at",
    }))
    safe_reason = "direct_generation_failed" if reason.startswith("provider body") else reason
    assert calls == [1]
    assert sent == [(975688631, "[CQ:reply,id=301][CQ:at,qq=1] " + expected, False)]
    assert result["error"] == safe_reason
    assert result["generation_failed"] and result["failure_notice_sent"]
    history = bridge.format_recent_context(975688631)
    assert expected in history and "平台错误提示" in history and safe_reason in history
    assert "private secret" not in repr((sent, result, history, logs))


@pytest.mark.parametrize("notice", sorted(set(reply_processing.GENERATION_FAILURE_NOTICES.values())) + [
    reply_processing.LEGACY_GENERATION_FAILURE_NOTICE,
    *reply_processing.RETIRED_FAILURE_NOTICES,
])
def test_notice_echo_is_repaired_once_instead_of_sent_as_an_answer(monkeypatch, notice):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    calls = []

    def generate(*args, **kwargs):
        calls.append(kwargs)
        return notice.rstrip("。") + "！" if len(calls) == 1 else "重试后的有效回答"

    monkeypatch.setattr(bridge, "generate_direct_text_raw", generate)
    result = bridge.generate_direct_reply("invented", 975688631)
    assert result["reply"] == "重试后的有效回答" and not result["generation_failed"]
    assert len(calls) == 2 and calls[1]["use_context"] is False


def test_notice_detection_is_exact_and_unknown_details_are_never_reflected():
    notice = reply_processing.generation_failure_notice("timeout")
    assert not reply_processing.is_generation_failure_notice("刚才提示“" + notice + "”，现在恢复了。")
    assert not reply_processing.is_generation_failure_notice(None)
    for value in (None, {}, [], "unknown private provider data"):
        assert reply_processing.generation_failure_notice(value) == reply_processing.DEFAULT_GENERATION_FAILURE_NOTICE
