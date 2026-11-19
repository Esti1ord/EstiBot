"""Content-safe local admin view helpers for the QQ bot bridge.

The admin surface is intentionally structural: it reports counts, routing labels,
and prompt-section metadata, but never returns raw chat, prompt bodies, model
outputs, OCR text, provider URLs, API-key env names/values, tokens, cookies, or
local secret paths.
"""
from __future__ import annotations

import re
from pathlib import Path
from collections.abc import Iterable, Mapping
from typing import Any
from urllib.parse import urlsplit

from . import prompt_service, transcript_prompt

REDACTED = "[redacted]"

REPLY_ERROR_REASONS: tuple[dict[str, str], ...] = (
    {"key": "direct_generation_failures", "label": "直接回复生成失败"},
    {"key": "direct_send_errors", "label": "直接回复发送失败"},
    {"key": "send_errors", "label": "群消息发送失败"},
    {"key": "command_errors", "label": "命令处理错误"},
    {"key": "model_errors", "label": "模型/API 调用错误"},
)

_SENSITIVE_MARKERS = (
    "http://",
    "https://",
    "authorization",
    "bearer ",
    "cookie",
    "token",
    "secret",
    "passwd",
    "password",
    "api_key",
    "apikey",
)
_SECRET_TOKEN_RE = re.compile(r"(?i)\b(sk|pk|ghp|xox[baprs]?)-[a-z0-9_-]{8,}")
_URLISH_RE = re.compile(r"(?i)\b(?:[a-z0-9-]+\.)+[a-z]{2,}(?::\d+|/|\b)")
_HOST_PORT_RE = re.compile(r"(?i)\b(?:localhost|(?:\d{1,3}\.){3}\d{1,3}|\[[0-9a-f:]+\])(?::\d+|/|\b)")
_ENV_SECRET_NAME_RE = re.compile(r"\b[A-Z][A-Z0-9_]*(?:_(?:API|KEY|TOKEN|SECRET|COOKIE))(?:_[A-Z0-9]+)*\b")
_ABSOLUTE_PATH_RE = re.compile(r"^(?:/|~[/\\]|[a-zA-Z]:[/\\])")

_SECTION_SUMMARIES = {
    "runtime_date": "当前日期/相对时间提示；只展示组成，不展示完整提示词。",
    "summary_context": "生成的群聊摘要缓存会进入模型上下文；这里只展示数量和长度，不展示摘要文本。",
    "recent_context": "最近群聊上下文会进入模型上下文；这里只展示消息数量、角色计数和长度，不展示聊天内容。",
    "quoted_context": "被回复/引用消息会进入模型上下文；管理员视图不展示引用原文。",
    "current_message": "当前触发消息是直接回复的最高优先级输入；管理员视图不展示消息正文或用户标识。",
    "response_strategy": "运行时回复策略、风格限制和安全规则。",
    "media_context": "图片识别结果可作为辅助输入；管理员视图只展示 OCR 配置状态，不展示 OCR 文本或图片 URL。",
    "sender_profile": "提问者资料可作为弱线索；管理员视图不展示资料内容。",
    "mentioned_profiles": "被提及对象资料可作为弱线索；管理员视图不展示资料内容。",
    "related_profiles": "关键词相关群友资料可作为低权重线索；管理员视图不展示资料内容。",
    "self_learning": "群内用语/风格学习提示可作为低权重线索；管理员视图不展示样例或学习文本。",
    "style_examples": "内置回复风格样例与反例。",
    "persona": "基础人设与群聊提示词会进入上下文；管理员视图只展示组成，不展示内容。",
    "decision_strategy": "主动发言判断策略和沉默条件。",
    "trigger_reasons": "主动发言触发原因属于内部诊断；只展示结构和计数。",
    "proactive_examples": "内置主动发言样例与反例。",
}


def safe_display_value(value: Any, *, max_chars: int = 80) -> str:
    """Return a short display label, redacting URL/token/path-shaped values."""
    text = str(value or "").strip()
    if not text:
        return ""
    lower = text.lower()
    if any(marker in lower for marker in _SENSITIVE_MARKERS):
        return REDACTED
    if _SECRET_TOKEN_RE.search(text) or _URLISH_RE.search(text) or _HOST_PORT_RE.search(text) or _ENV_SECRET_NAME_RE.search(text):
        return REDACTED
    if _ABSOLUTE_PATH_RE.search(text):
        return REDACTED
    if len(text) > max_chars:
        return text[: max(1, max_chars - 1)] + "…"
    return text


def safe_model_provider_details(model: Any, provider: Any) -> dict[str, Any]:
    """Build content-safe model/provider display details."""
    model_text = str(model or "").strip()
    provider_text = str(provider or "").strip()
    safe_model = safe_display_value(model_text)
    safe_provider = safe_display_value(provider_text)
    return {
        "model": safe_model,
        "provider": safe_provider,
        "model_configured": bool(model_text),
        "provider_configured": bool(provider_text),
        "model_redacted": bool(model_text and safe_model == REDACTED),
        "provider_redacted": bool(provider_text and safe_provider == REDACTED),
    }


def safe_api_source(base_url: str, label: str = "") -> str:
    """Display a source name, never an endpoint or credentials."""
    if label.strip():
        return safe_display_value(label)
    try:
        host = urlsplit(base_url).hostname
    except ValueError:
        return "未配置"
    return {"api.deepseek.com": "DeepSeek 官方 API", "opencode.ai": "OpenCode Zen / Go",
            "api.openai.com": "OpenAI 官方 API", "api.anthropic.com": "Anthropic 官方 API",
            "localhost": "本机 API 代理", "127.0.0.1": "本机 API 代理", "::1": "本机 API 代理"}.get(
                host, "自定义 API" if host else "未配置")


def build_api_status(routes: list[dict], observations: dict) -> dict:
    """Combine configured sources with recent observed inference outcomes."""
    now = observations["generated_at"]
    rows, unique = [], {}
    for config in routes:
        config = dict(config)
        key = config.pop("route_hash")
        values = observations["routes"].get(key, {})
        row = {**config, **values}
        outcome, response = row.get("last_outcome"), row.get("last_response_state")
        last_at = row.get("last_at")
        if not row["enabled"]:
            status = "disabled"
        elif not row["ready"]:
            status = "not_configured"
        elif not observations["enabled"] or observations["ledger_unavailable"]:
            status = "unknown"
        elif last_at is None:
            status = "unknown"
        elif not observations.get("latest_only") and now - last_at > observations["fresh_seconds"]:
            status = "stale"
        elif observations.get("latest_only") and outcome == "cancelled":
            status = "cancelled"
        elif outcome == "ok" and response == "valid":
            status = "available"
        elif outcome in {None, "unknown", "cancelled"} or (outcome == "ok" and response is None):
            status = "unknown"
        else:
            status = "unavailable"
        row["status"] = status
        row["last_reason"] = ("empty_response" if response == "empty" else "invalid_response"
                              if outcome == "ok" and response == "invalid" else outcome)
        rows.append(row)
        if row["enabled"]:
            unique[key] = values
    calls = sum(v.get("calls", 0) for v in unique.values())
    successes = sum(v.get("successes", 0) for v in unique.values())
    failures = sum(v.get("failures", 0) for v in unique.values())
    latency_calls = sum(v.get("latency_known_calls", 0) for v in unique.values())
    total_duration = sum((v.get("average_duration_ms") or 0) * v.get("latency_known_calls", 0) for v in unique.values())
    return {"ok": True, "enabled": observations["enabled"],
            "ledger_unavailable": observations["ledger_unavailable"], "generated_at": now,
            "window_seconds": observations["window_seconds"], "fresh_seconds": observations["fresh_seconds"],
            "routes": rows, "summary": {"calls": calls, "successes": successes, "failures": failures,
                "success_rate": successes / (successes + failures) if successes + failures else None,
                "latency_known_calls": latency_calls,
                "average_duration_ms": round(total_duration / latency_calls, 3) if latency_calls else None}}


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if number != number or number in (float("inf"), float("-inf")):
        return default
    return number


def _round_float(value: Any, digits: int = 3, default: float = 0.0) -> float:
    return round(_safe_float(value, default), digits)


def safe_counters(counters: Mapping[str, Any]) -> dict[str, int]:
    """Return runtime counters with controlled names and integer values only."""
    safe: dict[str, int] = {}
    for key, value in counters.items():
        name = re.sub(r"[^a-zA-Z0-9_:-]", "_", str(key or "unknown"))[:80]
        if not name:
            continue
        safe[name] = _safe_int(value)
    return dict(sorted(safe.items()))


def build_reply_error_summary(counters: Mapping[str, Any]) -> dict[str, Any]:
    """Aggregate stable reply error counters for /admin/state."""
    reasons = [
        {
            "key": reason["key"],
            "label": reason["label"],
            "count": _safe_int(counters.get(reason["key"])),
        }
        for reason in REPLY_ERROR_REASONS
    ]
    return {
        "total": sum(reason["count"] for reason in reasons),
        "reasons": reasons,
    }


def summarize_context(messages: Iterable[Mapping[str, Any]], summaries: Iterable[Any]) -> dict[str, Any]:
    """Summarize context buffers without exposing message or summary text."""
    message_list = [item for item in messages if isinstance(item, Mapping)]
    summary_list = list(summaries)
    human_count = 0
    bot_count = 0
    pending_bot_count = 0
    annotated_count = 0
    media_ref_count = 0
    ocr_nonpersistent_count = 0
    total_text_chars = 0
    max_text_chars = 0

    for item in message_list:
        role = str(item.get("role") or "")
        if "机器人" in role:
            bot_count += 1
            if "正在生成回复" in role:
                pending_bot_count += 1
        else:
            human_count += 1
        if str(item.get("annotation") or "").strip():
            annotated_count += 1
        refs = item.get("media_refs") or ()
        try:
            media_ref_count += len(refs)  # type: ignore[arg-type]
        except TypeError:
            media_ref_count += 0
        if item.get("ocr_text_nonpersistent"):
            ocr_nonpersistent_count += 1
        text_len = len(str(item.get("text") or ""))
        total_text_chars += text_len
        max_text_chars = max(max_text_chars, text_len)

    summary_total_chars = sum(len(str(summary or "")) for summary in summary_list)
    return {
        "recent_message_count": len(message_list),
        "human_message_count": human_count,
        "bot_message_count": bot_count,
        "pending_bot_message_count": pending_bot_count,
        "annotated_message_count": annotated_count,
        "media_ref_count": media_ref_count,
        "ocr_nonpersistent_message_count": ocr_nonpersistent_count,
        "stored_text_total_chars": total_text_chars,
        "stored_text_max_chars": max_text_chars,
        "summary_count": len(summary_list),
        "summary_total_chars": summary_total_chars,
        "content_hidden": True,
    }


def _safe_reason_label(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    if ":" in text:
        prefix, detail = text.split(":", 1)
        safe_prefix = re.sub(r"[^a-zA-Z0-9_.-]", "_", prefix)[:32] or "reason"
        safe_detail = safe_display_value(detail, max_chars=32) or REDACTED
        return f"{safe_prefix}:{safe_detail}"
    return safe_display_value(text, max_chars=48) or REDACTED


def _safe_reason_labels(reasons: Any, *, limit: int = 20) -> list[str]:
    if isinstance(reasons, (str, bytes)):
        values = [reasons]
    else:
        try:
            values = list(reasons or [])
        except TypeError:
            values = []
    labels: list[str] = []
    for item in values[: max(0, int(limit or 20))]:
        label = _safe_reason_label(item)
        if label:
            labels.append(label)
    return labels


def safe_proactive_state(
    state: Mapping[str, Any],
    *,
    now: float,
    scoring: Mapping[str, Any] | None = None,
    activity: Mapping[str, Any] | None = None,
    limits: Mapping[str, Any] | None = None,
    score_model: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    scoring = scoring or {}
    activity = activity or {}
    limits = limits or {}
    score_model = score_model or {}
    sensitive_until = _safe_float(state.get("sensitive_until"), 0.0)
    reasons = _safe_reason_labels(scoring.get("reasons"))
    daily_remaining = limits.get("daily_remaining")
    return {
        "enabled": bool(score_model.get("enabled", True)),
        "score": _round_float(scoring.get("score", state.get("score"))),
        "current_window_score": _round_float(scoring.get("score", state.get("score"))),
        "last_recorded_score": _round_float(state.get("score")),
        "heat": _round_float(scoring.get("heat")),
        "opening_score": _round_float(scoring.get("opening_score")),
        "threshold": _round_float(scoring.get("threshold", score_model.get("threshold"))),
        "threshold_source": safe_display_value(scoring.get("threshold_source") or score_model.get("threshold_source") or "default", max_chars=32),
        "should_trigger": bool(scoring.get("should_trigger", False)),
        "blocked": safe_display_value(scoring.get("blocked") or "", max_chars=48),
        "direct_name_trigger": bool(scoring.get("direct_name_trigger", False)),
        "reasons": reasons,
        "reason_count": len(reasons),
        "score_scale": "0-100",
        "score_model": {
            "mode": safe_display_value(score_model.get("mode") or "bounded_sliding_window", max_chars=48) or "bounded_sliding_window",
            "scale": "0-100",
            "scale_min": _round_float(score_model.get("scale_min"), default=0.0),
            "scale_max": _round_float(score_model.get("scale_max"), default=100.0),
            "window_seconds": _round_float(score_model.get("window_seconds")),
            "threshold": _round_float(score_model.get("threshold", scoring.get("threshold"))),
            "default_threshold": _round_float(score_model.get("default_threshold")),
            "threshold_source": safe_display_value(score_model.get("threshold_source") or scoring.get("threshold_source") or "default", max_chars=32),
            "legacy_accumulation": False,
            "content_hidden": True,
        },
        "activity": {
            "window_seconds": _round_float(activity.get("window_seconds")),
            "message_count": _safe_int(activity.get("message_count")),
            "speaker_count": _safe_int(activity.get("speaker_count")),
            "dominant_speaker_share": _round_float(activity.get("dominant_speaker_share")),
            "max_consecutive_same_speaker": _safe_int(activity.get("max_consecutive_same_speaker")),
            "content_hidden": True,
        },
        "limits": {
            "group_cooldown_seconds": _round_float(limits.get("group_cooldown_seconds")),
            "group_cooldown_remaining_seconds": _safe_int(limits.get("group_cooldown_remaining_seconds")),
            "daily_limit_per_group": _safe_int(limits.get("daily_limit_per_group")),
            "daily_remaining": None if daily_remaining is None else _safe_int(daily_remaining),
            "rate_limit_window_seconds": _round_float(limits.get("rate_limit_window_seconds")),
            "rate_limit_max_replies": _safe_int(limits.get("rate_limit_max_replies")),
            "rate_limit_recent_replies": _safe_int(limits.get("rate_limit_recent_replies")),
            "rate_limit_reset_seconds": _safe_int(limits.get("rate_limit_reset_seconds")),
            "sensitive_cooldown_remaining_seconds": _safe_int(limits.get("sensitive_cooldown_remaining_seconds")),
        },
        "daily_count": _safe_int(state.get("daily_count"), 0),
        "sensitive_active": bool(sensitive_until and sensitive_until > now),
        "content_hidden": True,
    }


def _request_for_kind(
    kind: str,
    *,
    group_id: int | None,
    max_prompt_chars: int,
    direct_prompt_profile: str = "rich",
    direct_prompt_total_budget_chars: int | None = None,
) -> prompt_service.PromptRequest:
    if kind == "proactive":
        return prompt_service.build_proactive_prompt_request(
            group_id=group_id,
            date_context="hidden",
            context_summaries="hidden",
            recent_context="hidden",
            persona="hidden",
            reasons=["hidden"],
        )
    return prompt_service.build_direct_prompt_request(
        group_id=group_id,
        date_context="hidden",
        context_summaries="hidden",
        recent_context="hidden",
        reply_context="hidden",
        reply_to_bot_note="hidden",
        nick="hidden",
        user_id="hidden",
        mentioned_labels="hidden",
        user_text="hidden",
        person_profile="",
        mentioned_profiles="",
        related_profiles="",
        persona="hidden",
        max_prompt_chars=max_prompt_chars,
        style_hint="hidden",
        media_context="hidden",
        learning_context="hidden",
        direct_prompt_profile=direct_prompt_profile,
        total_budget_chars=direct_prompt_total_budget_chars,
    )


def _section_metrics(key: str, *, context_stats: Mapping[str, Any], ocr_enabled: bool, self_learning_enabled: bool) -> dict[str, Any]:
    if key == "summary_context":
        return {
            "summary_count": _safe_int(context_stats.get("summary_count")),
            "summary_total_chars": _safe_int(context_stats.get("summary_total_chars")),
        }
    if key == "recent_context":
        return {
            "recent_message_count": _safe_int(context_stats.get("recent_message_count")),
            "human_message_count": _safe_int(context_stats.get("human_message_count")),
            "bot_message_count": _safe_int(context_stats.get("bot_message_count")),
            "pending_bot_message_count": _safe_int(context_stats.get("pending_bot_message_count")),
            "stored_text_total_chars": _safe_int(context_stats.get("stored_text_total_chars")),
        }
    if key == "media_context":
        return {
            "ocr_enabled": bool(ocr_enabled),
            "media_ref_count": _safe_int(context_stats.get("media_ref_count")),
            "ocr_text_hidden": True,
        }
    if key == "self_learning":
        return {"enabled": bool(self_learning_enabled), "examples_hidden": True}
    if key in {"current_message", "quoted_context"}:
        return {"raw_text_hidden": True}
    if key in {"sender_profile", "mentioned_profiles", "related_profiles", "persona"}:
        return {"content_hidden": True}
    return {}


def _prompt_kind_overview(
    kind: str,
    *,
    group_id: int | None,
    context_stats: Mapping[str, Any],
    max_prompt_chars: int,
    ocr_enabled: bool,
    self_learning_enabled: bool,
    direct_prompt_profile: str = "rich",
    direct_prompt_total_budget_chars: int | None = None,
    prompt_renderer: str = "social_v2",
) -> dict[str, Any]:
    request = _request_for_kind(
        kind,
        group_id=group_id,
        max_prompt_chars=max_prompt_chars,
        direct_prompt_profile=direct_prompt_profile,
        direct_prompt_total_budget_chars=direct_prompt_total_budget_chars,
    )
    renderer = prompt_service.normalize_prompt_renderer(prompt_renderer)
    if renderer == "transcript_v1" and kind == "proactive":
        renderer = "legacy"
    sections: list[dict[str, Any]] = []
    profile = request.profile
    if renderer == "transcript_v1":
        rendered = transcript_prompt.render(request, ())
        profile = rendered.profile
        for diagnostic in rendered.diagnostics:
            sections.append({
                "key": diagnostic.key, "title": diagnostic.key.replace("_", " "),
                "source": diagnostic.layer, "priority": diagnostic.precedence,
                "budget_chars": None, "char_count": diagnostic.rendered_char_count,
                "truncated": diagnostic.truncated, "content_hidden": True,
                "summary": "按来源分层的角色化对话；当前消息位于最后。", "metrics": {},
            })
        sections.append({"key": "recent_context", "title": "chronological role messages",
                         "source": "conversation_state", "priority": 20, "budget_chars": None,
                         "summary": "历史逐条保留说话人与 user/assistant 角色。",
                         "metrics": _section_metrics("recent_context", context_stats=context_stats,
                                                    ocr_enabled=ocr_enabled, self_learning_enabled=self_learning_enabled),
                         "content_hidden": True})
    elif renderer == "social_v2":
        envelope = prompt_service.build_social_prompt_envelope(request)
        rendered = prompt_service.render_social_prompt_envelope(envelope)
        profile = rendered.profile
        diagnostics = {item.key: item for item in rendered.diagnostics}
        for part in envelope.ordered_parts():
            diagnostic = diagnostics[part.key]
            sections.append({
                "key": part.key,
                "title": part.key.replace("_", " "),
                "source": part.layer,
                "priority": prompt_service.prompt_envelope.PROMPT_PRECEDENCE[part.layer],
                "budget_chars": None,
                "char_count": diagnostic.rendered_char_count,
                "truncated": diagnostic.truncated,
                "summary": _SECTION_SUMMARIES.get(part.key, "该组成部分会进入模型上下文；管理员视图不展示原文。"),
                "metrics": _section_metrics(
                    part.key,
                    context_stats=context_stats,
                    ocr_enabled=ocr_enabled,
                    self_learning_enabled=self_learning_enabled,
                ),
                "content_hidden": True,
            })
    else:
        for section in request.sections:
            budget = prompt_service._budget_for_section(request.kind, section, profile=request.profile)  # noqa: SLF001 - prompt metadata only; no body exposed.
            sections.append({
                "key": section.key,
                "title": section.title,
                "source": section.source,
                "priority": section.priority,
                "budget_chars": budget,
                "summary": _SECTION_SUMMARIES.get(section.key, "该组成部分会进入模型上下文；管理员视图不展示原文。"),
                "metrics": _section_metrics(
                    section.key,
                    context_stats=context_stats,
                    ocr_enabled=ocr_enabled,
                    self_learning_enabled=self_learning_enabled,
                ),
                "content_hidden": True,
            })
    return {
        "kind": request.kind,
        "renderer": renderer,
        "compiler_version": renderer if renderer in {"social_v2", "transcript_v1"} else "compatibility_v1",
        "section_count": len(sections),
        "rules_count": 1 if renderer in {"social_v2", "transcript_v1"} else len(request.rules),
        "max_prompt_chars": max_prompt_chars if request.kind == "direct" else None,
        "profile": profile,
        "total_budget_chars": request.total_budget_chars if request.kind == "direct" else None,
        "output_contract": "group_text_only" if request.kind == "direct" else "group_text_or_silent_marker",
        "sections": sections,
    }


def build_context_composition_overview(
    *,
    group_id: int | None,
    context_stats: Mapping[str, Any],
    max_prompt_chars: int,
    ocr_enabled: bool,
    self_learning_enabled: bool,
    direct_prompt_profile: str = "rich",
    direct_prompt_total_budget_chars: int | None = None,
    prompt_renderer: str = "social_v2",
) -> dict[str, Any]:
    """Return prompt composition metadata without prompt/body content."""
    return {
        "selected_group_id": group_id,
        "content_hidden": True,
        "direct": _prompt_kind_overview(
            "direct",
            group_id=group_id,
            context_stats=context_stats,
            max_prompt_chars=max_prompt_chars,
            ocr_enabled=ocr_enabled,
            self_learning_enabled=self_learning_enabled,
            direct_prompt_profile=direct_prompt_profile,
            direct_prompt_total_budget_chars=direct_prompt_total_budget_chars,
            prompt_renderer=prompt_renderer,
        ),
        "proactive": _prompt_kind_overview(
            "proactive",
            group_id=group_id,
            context_stats=context_stats,
            max_prompt_chars=max_prompt_chars,
            ocr_enabled=ocr_enabled,
            self_learning_enabled=self_learning_enabled,
            direct_prompt_profile=direct_prompt_profile,
            direct_prompt_total_budget_chars=direct_prompt_total_budget_chars,
            prompt_renderer=prompt_renderer,
        ),
    }


def build_admin_html() -> str:
    """Return a dependency-free admin page that renders /admin/state safely."""
    return _OPERATIONAL_ADMIN_HTML


_OPERATIONAL_ADMIN_HTML = Path(__file__).with_name("admin_dashboard.html").read_text(encoding="utf-8")
