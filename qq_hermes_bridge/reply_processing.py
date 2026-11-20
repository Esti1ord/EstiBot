"""Result builders for queued direct/proactive reply processing."""
from __future__ import annotations

from typing import Any

from . import matching


DEFAULT_GENERATION_FAILURE_NOTICE = "本次回答生成失败，请稍后重试。"
LEGACY_GENERATION_FAILURE_NOTICE = "没有油烧了谁给我加加油"
RETIRED_FAILURE_NOTICES = ("本次对话理解校验失败，未能完成回答。", "本次回答流程校验失败，未能完成回答。")

# Fixed text only: never expose provider bodies, exceptions or private context.
GENERATION_FAILURE_NOTICES = {
    reason: notice
    for reasons, notice in (
        (("direct_generation_failed",), DEFAULT_GENERATION_FAILURE_NOTICE),
        (("understanding_context_budget", "speech_intent_context_budget", "controller_context_budget"),
         "本次对话内容过长，超出上下文容量，未能完成回答。"),
        (("token_budget",), "本次回答的输出额度已用尽，未能完成回答。"),
        (("round_budget",), "本次处理已达到轮次上限，未能完成回答。"),
        (("attempt_budget_exhausted",), "本次模型调用次数已达上限，未能完成回答。"),
        (("timeout",), "本次回答处理超时，请稍后重试。"),
        (("context_timeout",), "读取聊天资料超时，请稍后重试。"),
        (("context_busy",), "聊天资料仍在处理中，请稍后重试。"),
        (("understanding_invalid", "understanding_missing"),
         "模型返回格式异常，未能完成回答。"),
        (("speech_intent_invalid", "speech_intent_missing", "speech_intent_required",
          "controller_protocol", "controller_plan_missing", "text_protocol",
          "controller_fixed_gate_conflict", "participation_decision_missing"),
         "模型未按要求完成回答步骤，未能完成回答。"),
        (("understanding_source_mismatch", "controller_source_mismatch"),
         "相关消息或引用无法匹配，本次回答已中止。"),
        (("direct_model_empty", "empty_answer"), "模型未返回有效回答，请重试。"),
        (("invalid_response", "invalid_json", "invalid_tool_calls", "completion_format"),
         "模型返回格式异常，未能完成回答。"),
        (("http_status",), "模型服务返回错误，本次回答失败，请稍后重试。"),
        (("transport_error", "network_error"), "连接模型服务失败，请稍后重试。"),
        (("http_config_missing",), "模型服务配置异常，暂时无法回答。"),
        (("direct_naturalness_failed", "output_guard"),
         "生成的回复未通过检查，本次未发送正文。"),
        (("direct_delivery_missing",), "未能确定有效的回复对象，本次未发送正文。"),
        (("completion_target_changed", "direct_target_changed", "direct_context_changed",
          "understanding_source_changed", "speech_intent_source_changed", "controller_source_changed"),
         "生成期间相关消息或上下文发生变化，本次回答已中止。"),
        (("direct_reply_failed",), "本次回答处理发生内部异常，请稍后重试。"),
    )
    for reason in reasons
}


def generation_failure_reason(reason: object) -> str:
    return reason if type(reason) is str and reason in GENERATION_FAILURE_NOTICES else "direct_generation_failed"


def generation_failure_notice(reason: object = "") -> str:
    return GENERATION_FAILURE_NOTICES[generation_failure_reason(reason)]


_FAILURE_NOTICE_KEYS = frozenset(
    matching.compact_text_key(text)
    for text in (*GENERATION_FAILURE_NOTICES.values(), LEGACY_GENERATION_FAILURE_NOTICE, *RETIRED_FAILURE_NOTICES)
)


def is_generation_failure_notice(output: object) -> bool:
    return type(output) is str and matching.compact_text_key(output) in _FAILURE_NOTICE_KEYS


def direct_reply_success_result(*, trigger: str, queue_remaining: int) -> dict[str, Any]:
    return {
        "ok": True,
        "replied": True,
        "trigger": trigger,
        "queue_remaining": queue_remaining,
    }


def direct_reply_duplicate_result(*, trigger: str, queue_remaining: int) -> dict[str, Any]:
    return {
        "ok": True,
        "replied": False,
        "trigger": trigger,
        "ignored": "duplicate_outbound",
        "queue_remaining": queue_remaining,
    }


def direct_reply_send_failed_result(*, trigger: str, response: dict[str, Any]) -> dict[str, Any]:
    return {
        "ok": False,
        "replied": False,
        "trigger": trigger,
        "error": "send_failed",
        "response": response,
    }


def direct_reply_generation_failed_result(*, trigger: str, reason: str, queue_remaining: int, failure_notice_sent: bool, response: dict[str, Any] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "ok": False,
        "replied": False,
        "trigger": trigger,
        "error": reason,
        "generation_failed": True,
        "failure_notice_sent": failure_notice_sent,
        "queue_remaining": queue_remaining,
    }
    if response is not None:
        result["response"] = response
    return result


def proactive_sent_result(proactive: dict[str, Any], *, queue_remaining: int) -> dict[str, Any]:
    return {
        "ok": True,
        "proactive_replied": True,
        "score": proactive.get("score"),
        "reasons": proactive.get("reasons", []),
        "queue_remaining": queue_remaining,
    }


def proactive_duplicate_result(proactive: dict[str, Any], *, queue_remaining: int) -> dict[str, Any]:
    return {
        "ok": True,
        "proactive_replied": False,
        "ignored": "duplicate_outbound",
        "score": proactive.get("score"),
        "reasons": proactive.get("reasons", []),
        "queue_remaining": queue_remaining,
    }


def proactive_skipped_result(
    proactive: dict[str, Any],
    *,
    queue_remaining: int,
    reason: str = "proactive_model_skipped",
    blocked: str = "",
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "ok": True,
        "ignored": reason,
        "score": proactive.get("score"),
        "queue_remaining": queue_remaining,
    }
    if blocked:
        result["blocked"] = blocked
    return result


def proactive_send_failed_result(response: dict[str, Any]) -> dict[str, Any]:
    return {
        "ok": False,
        "proactive_replied": False,
        "error": "send_failed",
        "response": response,
    }
