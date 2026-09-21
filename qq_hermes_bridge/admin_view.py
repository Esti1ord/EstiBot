"""Content-safe local admin view helpers for the QQ bot bridge.

The admin surface is intentionally structural: it reports counts, routing labels,
and prompt-section metadata, but never returns raw chat, prompt bodies, model
outputs, OCR text, provider URLs, API-key env names/values, tokens, cookies, or
local secret paths.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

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
        person_profile="hidden",
        mentioned_profiles="hidden",
        related_profiles="hidden",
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


_OPERATIONAL_ADMIN_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>QQ 机器人运行监视</title>
  <style>
    :root { color-scheme: light dark; font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    * { box-sizing: border-box; }
    body { margin: 0; background: #0b1020; color: #e5e7eb; }
    header, main { width: min(1180px, calc(100% - 28px)); margin: 0 auto; }
    header { padding: 24px 0 16px; }
    h1 { margin: 0; font-size: clamp(22px, 4vw, 30px); }
    h2 { margin: 0 0 12px; font-size: 17px; }
    p { margin: 5px 0; color: #94a3b8; }
    button, select, input { border: 1px solid #334155; border-radius: 8px; background: #111827; color: #e5e7eb; padding: 8px 10px; }
    button { cursor: pointer; }
    button:hover { background: #1e293b; }
    input { width: min(220px, 100%); }
    main { display: grid; gap: 14px; padding-bottom: 30px; }
    section { border: 1px solid #263244; border-radius: 12px; background: #111827; padding: 15px; }
    .toolbar, .add-form, .inline { display: flex; flex-wrap: wrap; align-items: center; gap: 9px; }
    .toolbar { margin-top: 15px; }
    .toolbar label { display: inline-flex; align-items: center; gap: 6px; color: #cbd5e1; }
    .toolbar input[type="checkbox"] { width: auto; }
    .status-line { display: flex; flex-wrap: wrap; gap: 8px 18px; margin-top: 12px; color: #cbd5e1; font-size: 14px; }
    .status-line strong { color: #f8fafc; }
    .cards { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
    .card { min-height: 132px; }
    .card-title { color: #94a3b8; font-size: 13px; }
    .card-main { display: block; margin: 7px 0; font-size: 25px; }
    .facts { display: grid; gap: 5px; font-size: 13px; color: #cbd5e1; }
    .facts span { display: flex; justify-content: space-between; gap: 10px; }
    .facts b { color: #f8fafc; text-align: right; }
    .selected-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
    .selected-grid div { border-radius: 9px; background: #0b1020; padding: 11px; }
    .selected-grid span { display: block; color: #94a3b8; font-size: 12px; }
    .selected-grid strong { display: block; margin-top: 4px; overflow-wrap: anywhere; }
    .table-wrap { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 14px; }
    th, td { border-bottom: 1px solid #263244; padding: 9px 7px; text-align: left; white-space: nowrap; }
    th { color: #94a3b8; font-weight: 600; }
    tr[data-selected="true"] { background: #172036; }
    .ok { color: #86efac; }
    .warn { color: #fcd34d; }
    .bad { color: #fca5a5; }
    .muted { color: #94a3b8; }
    .diagnostic-list { display: grid; gap: 7px; margin: 0; padding-left: 20px; }
    .hidden { display: none; }
    @media (max-width: 900px) { .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 620px) { .cards, .selected-grid { grid-template-columns: 1fr; } header, main { width: min(100% - 18px, 1180px); } }
  </style>
</head>
<body>
<header>
  <h1>QQ 机器人运行监视</h1>
  <p>只保留判断服务、回复、模型、积压和群状态所需的信息。</p>
  <div class="status-line">
    <span>服务 <strong id="service-status">连接中</strong></span>
    <span>运行 <strong id="uptime">--</strong></span>
    <span>最近刷新 <strong id="last-refresh">--</strong></span>
    <span id="refresh-error" class="bad"></span>
  </div>
  <div class="toolbar">
    <label>查看群 <select id="group-select" aria-label="查看群"></select></label>
    <button id="refresh" type="button">立即刷新</button>
    <label><input id="auto-refresh" type="checkbox" checked> 自动刷新</label>
    <form id="add-group-form" class="add-form">
      <label for="new-group-id">添加群聊</label>
      <input id="new-group-id" name="group_id" inputmode="numeric" pattern="[0-9]+" autocomplete="off" placeholder="输入 QQ 群号" required>
      <button type="submit">添加并立即启用</button>
      <span id="add-group-status" class="muted">配置会持久化，无需重启。</span>
    </form>
  </div>
</header>
<main>
  <div class="cards">
    <section class="card"><span class="card-title">回复结果</span><strong class="card-main" id="reply-success">0</strong><div class="facts" id="reply-facts"></div></section>
    <section class="card"><span class="card-title">模型路由</span><strong class="card-main" id="model-status">--</strong><div class="facts" id="model-facts"></div></section>
    <section class="card"><span class="card-title">待处理工作</span><strong class="card-main" id="queue-total">0</strong><div class="facts" id="queue-facts"></div></section>
    <section class="card"><span class="card-title">工具与上下文</span><strong class="card-main" id="tools-status">--</strong><div class="facts" id="tools-facts"></div></section>
  </div>
  <section>
    <h2>当前群</h2>
    <div id="selected-group" class="selected-grid"></div>
  </section>
  <section>
    <h2>群聊概览</h2>
    <div class="table-wrap"><table><thead><tr><th>群号</th><th>上下文</th><th>工作</th><th>主动发言</th><th>状态</th></tr></thead><tbody id="group-rows"></tbody></table></div>
  </section>
  <section id="diagnostics-section">
    <h2>需要注意</h2>
    <ul id="diagnostics" class="diagnostic-list"></ul>
  </section>
</main>
<script>
const REFRESH_INTERVAL_MS = 5000;
let selectedGroupId = null;
let refreshTimer = null;
const $ = (id) => document.getElementById(id);
const number = (value) => Number.isFinite(Number(value)) ? Number(value) : 0;
const boolWord = (value) => value ? '可用' : '不可用';
function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
function addFact(parent, label, value) {
  const row = document.createElement('span');
  const key = document.createElement('span');
  const data = document.createElement('b');
  key.textContent = label;
  data.textContent = String(value);
  row.append(key, data);
  parent.appendChild(row);
}
function addSelected(label, value) {
  const box = document.createElement('div');
  const key = document.createElement('span');
  const data = document.createElement('strong');
  key.textContent = label;
  data.textContent = String(value);
  box.append(key, data);
  $('selected-group').appendChild(box);
}
function formatUptime(seconds) {
  const total = Math.max(0, number(seconds));
  const days = Math.floor(total / 86400);
  const hours = Math.floor((total % 86400) / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  return days ? `${days} 天 ${hours} 小时` : hours ? `${hours} 小时 ${minutes} 分` : `${minutes} 分钟`;
}
function proactiveStatus(value) {
  if (!value || value.enabled === false) return '已关闭';
  const blocked = value.blocked || '';
  const labels = {
    disabled_or_ineligible: '未启用', rate_limit: '频率限制', daily_limit: '今日额度已满',
    sensitive_cooldown: '敏感期冷却', group_cooldown: '群冷却中'
  };
  if (blocked) return labels[blocked] || '当前受阻';
  return value.should_trigger ? '达到发言条件' : '等待合适时机';
}
function modelReady(state) {
  const http = ((state.model_routing || {}).http || {});
  return Boolean((http.direct || {}).ready || (http.primary || {}).ready || (http.fallback || {}).ready);
}
function searchReady(state) {
  const search = state.web_search || {};
  if (!search.enabled) return '关闭';
  return boolWord(Boolean(search.available !== undefined ? search.available : search.ready));
}
function ocrReady(state) {
  const ocr = state.ocr || {};
  if (!ocr.enabled) return '关闭';
  return boolWord(Boolean((ocr.http || {}).ready || ((ocr.fallback || {}).http || {}).ready));
}
function selectedGroup(state) {
  return (state.groups || []).find((group) => Number(group.group_id) === Number(state.selected_group_id)) || null;
}
function populateGroups(state) {
  const selector = $('group-select');
  const previous = selectedGroupId;
  clear(selector);
  (state.groups || []).filter((group) => group.allowed).forEach((group) => {
    const option = document.createElement('option');
    option.value = String(group.group_id);
    option.textContent = `${group.group_id}${group.is_target_group ? '（目标）' : ''}`;
    selector.appendChild(option);
  });
  const ids = Array.from(selector.options).map((item) => Number(item.value));
  selectedGroupId = ids.includes(Number(previous)) ? Number(previous) : Number(state.selected_group_id);
  if (ids.includes(selectedGroupId)) selector.value = String(selectedGroupId);
}
function renderCards(state) {
  const counters = (state.runtime || {}).counters || {};
  const errors = state.reply_errors || {};
  const success = number(counters.direct_replies_sent) + number(counters.proactive_replies_sent) + number(counters.command_success);
  $('reply-success').textContent = String(success);
  clear($('reply-facts'));
  addFact($('reply-facts'), '直接回复', number(counters.direct_replies_sent));
  addFact($('reply-facts'), '主动回复', number(counters.proactive_replies_sent));
  addFact($('reply-facts'), '命令回复', number(counters.command_success));
  addFact($('reply-facts'), '失败', number(errors.total));
  const routing = state.model_routing || {};
  const http = routing.http || {};
  $('model-status').textContent = modelReady(state) ? '路由可用' : '路由不可用';
  $('model-status').className = `card-main ${modelReady(state) ? 'ok' : 'bad'}`;
  clear($('model-facts'));
  addFact($('model-facts'), '当前模型', ((routing.selected_group || {}).model || '未配置'));
  addFact($('model-facts'), 'Provider', ((routing.selected_group || {}).provider || '未配置'));
  addFact($('model-facts'), '直接路由', boolWord(Boolean((http.direct || {}).ready)));
  addFact($('model-facts'), '主 / 备', `${boolWord(Boolean((http.primary || {}).ready))} / ${boolWord(Boolean((http.fallback || {}).ready))}`);
  const pending = (state.runtime || {}).pending || {};
  $('queue-total').textContent = String(number(pending.queue_total));
  clear($('queue-facts'));
  addFact($('queue-facts'), '运行 worker', number(pending.active_worker_count));
  addFact($('queue-facts'), '直接生成中', number(pending.direct_inflight_count));
  addFact($('queue-facts'), '主动生成中', number(pending.proactive_inflight_count));
  const group = selectedGroup(state);
  const context = (group || {}).context || {};
  $('tools-status').textContent = '状态概览';
  clear($('tools-facts'));
  addFact($('tools-facts'), '搜索', searchReady(state));
  addFact($('tools-facts'), 'OCR', ocrReady(state));
  addFact($('tools-facts'), '当前上下文', `${number(context.recent_message_count)} 条`);
}
function renderSelected(state) {
  const group = selectedGroup(state);
  clear($('selected-group'));
  if (!group) { addSelected('状态', '没有找到群状态'); return; }
  const context = group.context || {};
  const queues = group.queues || {};
  const proactive = group.proactive || {};
  addSelected('群号', `${group.group_id}${group.is_target_group ? '（目标群）' : ''}`);
  addSelected('上下文', `${number(context.recent_message_count)} 条消息 / ${number(context.summary_count)} 条摘要`);
  addSelected('队列', `直接 ${number(queues.direct)} / 主动 ${number(queues.proactive)}`);
  addSelected('生成中', `直接 ${group.direct_inflight ? '是' : '否'} / 主动 ${group.proactive_inflight ? '是' : '否'}`);
  addSelected('主动评分', `${number(proactive.current_window_score)} / ${number(proactive.threshold)}`);
  addSelected('主动发言', proactiveStatus(proactive));
}
function renderGroups(state) {
  const rows = $('group-rows');
  clear(rows);
  (state.groups || []).filter((group) => group.allowed).forEach((group) => {
    const tr = document.createElement('tr');
    tr.dataset.selected = String(Number(group.group_id) === Number(state.selected_group_id));
    const context = group.context || {};
    const queues = group.queues || {};
    const proactive = group.proactive || {};
    const values = [
      `${group.group_id}${group.is_target_group ? '（目标）' : ''}`,
      `${number(context.recent_message_count)} 消息 / ${number(context.summary_count)} 摘要`,
      `队列 ${number(queues.total)} / 生成中 ${(group.direct_inflight ? 1 : 0) + (group.proactive_inflight ? 1 : 0)}`,
      `${number(proactive.current_window_score)} / ${number(proactive.threshold)}`,
      proactiveStatus(proactive),
    ];
    values.forEach((value) => { const td = document.createElement('td'); td.textContent = value; tr.appendChild(td); });
    rows.appendChild(tr);
  });
}
function renderDiagnostics(state) {
  const list = $('diagnostics');
  clear(list);
  const messages = [];
  ((state.reply_errors || {}).reasons || []).filter((item) => number(item.count) > 0).forEach((item) => messages.push(`${item.label}：${number(item.count)}`));
  if (!modelReady(state)) messages.push('模型路由当前没有可用配置');
  if (searchReady(state) === '不可用') messages.push('联网搜索已启用，但当前不可用');
  if (ocrReady(state) === '不可用') messages.push('OCR 已启用，但当前不可用');
  if (!messages.length) messages.push('当前没有需要处理的运行异常');
  messages.forEach((message) => { const item = document.createElement('li'); item.textContent = message; list.appendChild(item); });
}
function stateUrl() {
  const query = new URLSearchParams();
  if (selectedGroupId) query.set('group_id', String(selectedGroupId));
  const suffix = query.toString();
  return suffix ? `/admin/state?${suffix}` : '/admin/state';
}
async function responseDetail(response) {
  try { const payload = await response.json(); return payload && payload.detail ? payload.detail : ''; }
  catch (ignored) { return ''; }
}
async function loadState() {
  try {
    const response = await fetch(stateUrl(), { cache: 'no-store' });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const state = await response.json();
    populateGroups(state);
    $('service-status').textContent = (state.runtime || {}).status === 'running' ? '运行中' : '异常';
    $('service-status').className = (state.runtime || {}).status === 'running' ? 'ok' : 'bad';
    $('uptime').textContent = formatUptime((state.runtime || {}).uptime_seconds);
    $('last-refresh').textContent = new Date().toLocaleTimeString();
    $('refresh-error').textContent = '';
    renderCards(state);
    renderSelected(state);
    renderGroups(state);
    renderDiagnostics(state);
  } catch (error) {
    $('service-status').textContent = '连接失败';
    $('service-status').className = 'bad';
    $('refresh-error').textContent = error && error.message ? error.message : '刷新失败';
  }
}
async function addGroup(event) {
  event.preventDefault();
  const status = $('add-group-status');
  const raw = $('new-group-id').value.trim();
  if (!/^[0-9]+$/.test(raw)) { status.textContent = '请输入纯数字正整数群号。'; status.className = 'bad'; return; }
  const groupId = Number(raw);
  if (!Number.isSafeInteger(groupId) || groupId <= 0) { status.textContent = '群号无效。'; status.className = 'bad'; return; }
  status.textContent = '正在添加…'; status.className = 'muted';
  try {
    const response = await fetch('/admin/groups', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ group_id: groupId }),
    });
    if (!response.ok) {
      const detail = await responseDetail(response);
      if (detail === 'group_already_exists') throw new Error('该群已启用');
      if (detail === 'invalid_admin_request') throw new Error('群号格式无效');
      throw new Error('添加失败，请检查群配置存储');
    }
    const result = await response.json();
    selectedGroupId = groupId;
    $('new-group-id').value = '';
    status.textContent = `已添加并启用，创建 ${number(result.default_file_count)} 个默认文件，无需重启。`;
    status.className = 'ok';
    await loadState();
  } catch (error) {
    status.textContent = error && error.message ? error.message : '添加失败';
    status.className = 'bad';
  }
}
function scheduleRefresh() {
  if (refreshTimer !== null) window.clearInterval(refreshTimer);
  refreshTimer = $('auto-refresh').checked ? window.setInterval(loadState, REFRESH_INTERVAL_MS) : null;
}
$('refresh').addEventListener('click', loadState);
$('group-select').addEventListener('change', (event) => { selectedGroupId = Number(event.target.value); loadState(); });
$('auto-refresh').addEventListener('change', scheduleRefresh);
$('add-group-form').addEventListener('submit', addGroup);
scheduleRefresh();
loadState();
</script>
</body>
</html>
"""
