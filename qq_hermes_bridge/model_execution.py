"""OpenAI-compatible HTTP route selection, fallback, congestion gating, and naturalness retry."""
from __future__ import annotations
import re
from typing import Any
from . import conversation_state, conversation_view, conversation_voice, generation_service, model_congestion, model_output, prompt_envelope
from .search import evidence_capsule

def _slot_http_config(rt: Any, group_id: int | None) -> dict[str, str] | None:
    if group_id is None:
        return None
    mod = getattr(rt, "admin_routes", None)
    if mod is None:
        return None
    slot = str(mod.get_group_controls(rt, group_id).get("model_slot") or "default")
    if slot == "fallback":
        return rt.fallback_text_http_config()
    if slot == "fallback2" and hasattr(rt, "second_fallback_text_http_config"):
        return rt.second_fallback_text_http_config()
    return None


def primary_model_for_group(rt: Any, group_id: int | None) -> str:
    override = _slot_http_config(rt, group_id)
    if override and override.get("model"):
        return override["model"]
    if group_id is not None and group_id in rt.PRIMARY_MODEL_BY_GROUP:
        return rt.PRIMARY_MODEL_BY_GROUP[group_id]
    return rt.PRIMARY_MODEL

def primary_model_provider_for_group(rt: Any, group_id: int | None) -> str:
    if group_id is not None and group_id in rt.PRIMARY_MODEL_PROVIDER_BY_GROUP:
        return rt.PRIMARY_MODEL_PROVIDER_BY_GROUP[group_id]
    return rt.PRIMARY_MODEL_PROVIDER

def direct_fast_lane_configured(rt: Any) -> bool:
    return any(
        (
            rt.DIRECT_FAST_MODEL_ALIAS,
            rt.DIRECT_STRONG_MODEL_ALIAS,
            rt.DIRECT_CHAT_MODEL_PROVIDER,
            rt.DIRECT_CHAT_MODEL_BASE_URL,
            rt.DIRECT_CHAT_MODEL_API_KEY_ENV,
            rt.DIRECT_MODEL_TIMEOUT_SECONDS,
            rt.DIRECT_MAX_OUTPUT_CHARS,
        )
    )

def direct_transport_override_configured(rt: Any) -> bool:
    return bool(rt.DIRECT_CHAT_MODEL_PROVIDER or rt.DIRECT_CHAT_MODEL_BASE_URL or rt.DIRECT_CHAT_MODEL_API_KEY_ENV)

def direct_model_for_group(rt: Any, group_id: int | None, *, strong: bool = False) -> str:
    override = _slot_http_config(rt, group_id)
    if override and override.get("model"):
        return override["model"]
    if strong and rt.DIRECT_STRONG_MODEL_ALIAS:
        return rt.DIRECT_STRONG_MODEL_ALIAS
    if rt.DIRECT_FAST_MODEL_ALIAS:
        return rt.DIRECT_FAST_MODEL_ALIAS
    return rt.primary_model_for_group(group_id)

def direct_intent_is_reply_to_bot(rt: Any, intent: dict[str, Any]) -> bool:
    event = intent.get("event") if isinstance(intent.get("event"), dict) else {}
    if not event:
        return False
    try:
        return bool(rt.is_reply_to_me(event))
    except Exception:
        return False

def direct_intent_has_media(rt: Any, intent: dict[str, Any]) -> bool:
    event = intent.get("event") if isinstance(intent.get("event"), dict) else {}
    if not event:
        return False
    try:
        return bool(rt.media_refs_for_event(event, max_refs=1, include_reply_media=True))
    except Exception:
        return bool(rt.media.has_processable_media(event.get("message")))

def direct_media_context_available(rt: Any, media_context: Any) -> bool:
    text = str(media_context or "").strip()
    return bool(text and text != "（当前消息没有图片识别结果）")

def direct_profile_for_intent(rt: Any, intent: dict[str, Any], *, media_context: Any = None) -> str:
    trigger = str(intent.get("trigger") or "").strip().lower()
    if trigger == "reply_to_bot" or rt.direct_intent_is_reply_to_bot(intent):
        return "strong"
    if rt.direct_intent_has_media(intent):
        return "strong"
    effective_media_context = intent.get("media_context") if media_context is None else media_context
    if rt.direct_media_context_available(effective_media_context):
        return "strong"
    return "standard"

def direct_provider_for_group(rt: Any, group_id: int | None) -> str:
    return rt.DIRECT_CHAT_MODEL_PROVIDER or rt.primary_model_provider_for_group(group_id)

def direct_model_timeout_seconds(rt: Any) -> int:
    return rt.DIRECT_MODEL_TIMEOUT_SECONDS or rt.MODEL_TIMEOUT_SECONDS

def direct_max_output_chars(rt: Any) -> int:
    # Zero is an intentional no-cap setting. Never fall back to the shorter
    # command/proactive presentation limit here.
    return max(0, rt.DIRECT_MAX_OUTPUT_CHARS)

def _strip_reply_prefix(rt: Any, text: str) -> str:
    clean = str(text or "")
    if rt.REPLY_PREFIX and clean.startswith(rt.REPLY_PREFIX):
        return clean[len(rt.REPLY_PREFIX):].lstrip()
    return clean

def recent_bot_reply_texts_for_group(rt: Any, group_id: int | None, limit: int = 8) -> list[str]:
    gid = group_id if group_id is not None else rt.TARGET_GROUP_ID
    texts: list[str] = []
    for item in reversed(list(rt.recent_messages_for_group(gid))):
        role = str(item.get("role") or "")
        if "机器人" not in role or "正在生成回复" in role:
            continue
        text = rt._strip_reply_prefix(str(item.get("text") or ""))
        if text:
            texts.append(text)
        if len(texts) >= limit:
            break
    return texts

_NATURALNESS_LIST_REQUEST_RE = re.compile(
    r"(?:列(?:出|一下)|列表|清单|分点|分条|步骤|几点|有哪些|逐条|一二三)",
    re.IGNORECASE,
)

_NATURALNESS_REPEAT_REQUEST_RE = re.compile(
    r"(?:再说(?:一遍|一下)?|重复(?:一遍|一下)?|复述|刚才那句|原话再来)",
    re.IGNORECASE,
)

def naturalness_context_for_reply(rt: Any, 
    *,
    route: str,
    brief: conversation_state.ReplyBrief,
    group_id: int | None,
    current_text: str = "",
    serious_clamp: bool = False,
) -> model_output.NaturalnessContext:
    if type(brief) is not rt.conversation_state.ReplyBrief:
        raise TypeError("naturalness context requires ReplyBrief")
    max_paragraphs = 3 if brief.detail is rt.conversation_state.DetailLevel.SHORT_EXPLANATION else 1
    if brief.fact_mode is rt.conversation_state.FactMode.SEARCHED:
        max_paragraphs = max(max_paragraphs, 2)
    return rt.model_output.NaturalnessContext(
        route="proactive" if route == "proactive" else "direct",
        mode=brief.mode.value,
        detail=brief.detail.value,
        stance=brief.stance.value,
        fact_mode=brief.fact_mode.value,
        list_allowed=bool(_NATURALNESS_LIST_REQUEST_RE.search(current_text[:300])),
        max_paragraphs=max_paragraphs,
        serious_clamp=bool(
            serious_clamp
            or brief.social_risk is rt.conversation_state.SocialRisk.HIGH
            or brief.stance is rt.conversation_state.Stance.EMPATHETIC
        ),
        repetition_allowed=bool(_NATURALNESS_REPEAT_REQUEST_RE.search(current_text[:300])),
        recent_bot_outputs=tuple(rt.recent_bot_reply_texts_for_group(group_id, limit=5)),
    )

def attach_naturalness_context(rt: Any, 
    rendered_text: str,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    context: model_output.NaturalnessContext,
    voice_context: conversation_voice.VoiceContext | None = None,
    public_records: tuple[evidence_capsule.PublicRecord, ...] = (),
    visible_history: tuple[tuple[str, int], ...] = (),
    source_text: str | None = None,
    view_refs: tuple[str, ...] = (),
    view_sources: tuple[conversation_view.SourceRecord, ...] = (),
) -> generation_service.StructuredPromptText:
    return rt.generation_service.StructuredPromptText(rendered_text, messages, context, voice_context, public_records, visible_history, source_text, view_refs, view_sources)

def _model_provider_key(rt: Any, model: str | None, provider: str | None, base_url: str | None = None, api_key_env: str | None = None) -> tuple[str, str, str, str]:
    normalized_provider = {"官方": "deepseek"}.get(str(provider or "").strip(), str(provider or "").strip()).lower()
    if not rt.model_client.provider_supports_direct_http(normalized_provider):
        base_url = ""
        api_key_env = ""
    return (
        str(model or "").strip().lower(),
        normalized_provider,
        str(base_url or "").strip(),
        str(api_key_env or "").strip(),
    )

def text_model_http_config(rt: Any, 
    *,
    model: str | None,
    provider: str | None,
    base_url: str | None,
    api_key_env: str | None,
) -> dict[str, str] | None:
    clean_provider = str(provider or "").strip()
    clean_base_url = str(base_url or "").strip()
    clean_api_key_env = str(api_key_env or "").strip()
    if not rt.model_client.provider_supports_direct_http(clean_provider):
        return None
    if not clean_base_url or not clean_api_key_env:
        return None
    return {
        "model": str(model or "").strip(),
        "provider": clean_provider,
        "base_url": clean_base_url,
        "api_key_env": clean_api_key_env,
    }

def text_model_http_only(rt: Any) -> bool:
    """Text generation is permanently restricted to direct HTTP providers."""

    return True

def missing_text_http_config_result(rt: Any) -> dict[str, Any]:
    return {"ok": False, "text": "", "reason": "http_config_missing"}

def primary_text_http_config_for_group(rt: Any, group_id: int | None = None) -> dict[str, str] | None:
    override = _slot_http_config(rt, group_id)
    if override is not None:
        return override
    return rt.text_model_http_config(
        model=rt.primary_model_for_group(group_id),
        provider=rt.primary_model_provider_for_group(group_id),
        base_url=rt.PRIMARY_MODEL_BASE_URL,
        api_key_env=rt.PRIMARY_MODEL_API_KEY_ENV,
    )

def direct_text_http_config_for_group(rt: Any, group_id: int | None = None, *, strong: bool = False) -> dict[str, str] | None:
    override = _slot_http_config(rt, group_id)
    if override is not None:
        return override
    if rt.direct_transport_override_configured():
        return rt.text_model_http_config(
            model=rt.direct_model_for_group(group_id, strong=strong),
            provider=rt.direct_provider_for_group(group_id),
            base_url=rt.DIRECT_CHAT_MODEL_BASE_URL,
            api_key_env=rt.DIRECT_CHAT_MODEL_API_KEY_ENV,
        )
    return rt.text_model_http_config(
        model=rt.direct_model_for_group(group_id, strong=strong),
        provider=rt.primary_model_provider_for_group(group_id),
        base_url=rt.PRIMARY_MODEL_BASE_URL,
        api_key_env=rt.PRIMARY_MODEL_API_KEY_ENV,
    )

def auxiliary_text_http_config_for_group(rt: Any, group_id: int | None = None) -> dict[str, str] | None:
    """A model-only override reuses the primary destination; a new destination is explicit."""
    primary = rt.primary_text_http_config_for_group(group_id)
    if not rt.AUXILIARY_MODEL:
        return primary
    if not any((rt.AUXILIARY_MODEL_PROVIDER, rt.AUXILIARY_MODEL_BASE_URL, rt.AUXILIARY_MODEL_API_KEY_ENV)):
        return {**primary, "model": rt.AUXILIARY_MODEL} if primary else None
    return rt.text_model_http_config(model=rt.AUXILIARY_MODEL, provider=rt.AUXILIARY_MODEL_PROVIDER,
                                  base_url=rt.AUXILIARY_MODEL_BASE_URL, api_key_env=rt.AUXILIARY_MODEL_API_KEY_ENV)

def fallback_text_http_config(rt: Any) -> dict[str, str] | None:
    return rt.text_model_http_config(
        model=rt.FALLBACK_MODEL,
        provider=rt.FALLBACK_MODEL_PROVIDER,
        base_url=rt.FALLBACK_MODEL_BASE_URL,
        api_key_env=rt.FALLBACK_MODEL_API_KEY_ENV,
    )

def second_fallback_text_http_config(rt: Any) -> dict[str, str] | None:
    if not rt.SECOND_FALLBACK_MODEL:
        return None
    return rt.text_model_http_config(model=rt.SECOND_FALLBACK_MODEL, provider=rt.SECOND_FALLBACK_MODEL_PROVIDER,
        base_url=rt.SECOND_FALLBACK_MODEL_BASE_URL, api_key_env=rt.SECOND_FALLBACK_MODEL_API_KEY_ENV)

def text_fallback_routes(rt: Any, active: dict[str, str]) -> list[tuple[dict[str, str], str]]:
    """Ordered distinct backups; stable route names also select the final editor."""
    if not rt.MODEL_FALLBACK_ENABLED:
        return []
    seen = {rt._model_provider_key(*(active.get(k, "") for k in ("model", "provider", "base_url", "api_key_env")))}
    routes = []
    for route, name in ((rt.fallback_text_http_config(), "fallback"),
                        (rt.second_fallback_text_http_config(), "fallback2")):
        if route is None:
            continue
        identity = rt._model_provider_key(*(route.get(k, "") for k in ("model", "provider", "base_url", "api_key_env")))
        if identity not in seen:
            seen.add(identity)
            routes.append((route, name))
    return routes

def text_http_config_status(rt: Any, config: dict[str, str] | None, *, enabled: bool = True) -> dict[str, bool]:
    """Return content-safe HTTP configuration readiness without exposing config values."""

    configured = bool(
        config
        and str(config.get("model") or "").strip()
        and str(config.get("provider") or "").strip()
        and str(config.get("base_url") or "").strip()
        and str(config.get("api_key_env") or "").strip()
    )
    api_key_env = str((config or {}).get("api_key_env") or "").strip()
    return {
        "configured": configured,
        "ready": bool(enabled and configured and rt.os.getenv(api_key_env, "").strip()),
    }

def primary_chat_gate(rt: Any, config: dict[str, str], purpose: str) -> model_congestion.Gate | None:
    # Draw preparation and background memory retain their separate deadlines.
    if not rt.PRIMARY_CHAT_CONGESTION.enabled or not (purpose.startswith("direct_reply") or purpose == "subagent"):
        return None
    active = rt._model_provider_key(*(config.get(k, "") for k in ("model", "provider", "base_url", "api_key_env")))
    primary = rt._model_provider_key(rt.PRIMARY_MODEL, rt.PRIMARY_MODEL_PROVIDER, rt.PRIMARY_MODEL_BASE_URL, rt.PRIMARY_MODEL_API_KEY_ENV)
    if active != primary or not any(rt.text_http_config_status(route)["ready"] for route, _ in rt.text_fallback_routes(config)):
        return None
    return rt.PRIMARY_CHAT_CONGESTION

def run_text_http_result(rt: Any, 
    prompt: str,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    config: dict[str, str],
    group_id: int | None = None,
    purpose: str = "unknown",
    phase: str = "primary",
    timeout_s: int | None = None,
    max_reply_chars: int | None = None,
    max_output_tokens: int | None = None,
    json_output: bool = False,
) -> dict[str, Any]:
    remaining_attempts = rt._direct_provider_attempts_remaining.get()
    if remaining_attempts is not None and (type(remaining_attempts) is not int or remaining_attempts <= 0):
        return {"ok": False, "text": "", "reason": "attempt_budget_exhausted"}
    gate = rt.primary_chat_gate(config, purpose)
    lease, skip = gate.acquire() if gate is not None else (None, "")
    if skip:
        rt.runtime_stat("model_route_skip", purpose=purpose, reason=skip)
        return {"ok": False, "text": "", "reason": "primary_congested"}
    result = None
    try:
        if remaining_attempts is not None:
            rt._direct_provider_attempts_remaining.set(remaining_attempts - 1)
        is_direct = purpose.startswith("direct_reply")
        if is_direct and timeout_s is None:
            timeout_s = rt.direct_model_timeout_seconds()
        if is_direct and max_reply_chars is None:
            max_reply_chars = rt.direct_max_output_chars()
        effective_timeout_s = rt.MODEL_TIMEOUT_SECONDS if timeout_s is None else max(1, int(timeout_s or rt.MODEL_TIMEOUT_SECONDS))
        if is_direct:
            effective_max_reply_chars = max(0, int(max_reply_chars))
        else:
            effective_max_reply_chars = (rt.MAX_REPLY_CHARS if max_reply_chars is None
                                         else max(1, int(max_reply_chars or rt.MAX_REPLY_CHARS)))
        start = rt.time.monotonic()
        rt.log({
            "type": "text_http_start",
            "purpose": purpose,
            "group_id": group_id,
            "phase": phase,
            "has_model": bool(config.get("model")),
            "has_provider": bool(config.get("provider")),
            "has_base_url": bool(config.get("base_url")),
            "has_api_key_env": bool(config.get("api_key_env")),
            "timeout_s": effective_timeout_s,
            "output_cap_chars": effective_max_reply_chars,
        })
        result = rt.model_client.run_openai_compatible_chat_completion(
            prompt,
            messages=messages,
            base_url=config.get("base_url", ""),
            model=config.get("model", ""),
            api_key_env=config.get("api_key_env", ""),
            timeout=effective_timeout_s,
            max_reply_chars=effective_max_reply_chars,
            max_output_tokens=max_output_tokens if max_output_tokens is not None else rt.DIRECT_MAX_OUTPUT_TOKENS if is_direct else 0,
            reasoning_effort=rt.DIRECT_REASONING_EFFORT if is_direct else "off",
            usage_purpose=purpose,
            usage_phase=phase,
            json_output=json_output,
        )
        duration = rt.runtime_stats.duration_ms(start)
        ok = bool(result.get("ok") and str(result.get("text") or "").strip())
        rt.runtime_stat(
            "model_call",
            purpose=purpose,
            group_id=group_id,
            duration_ms=duration,
            ok=ok,
            error="" if ok else str(result.get("reason") or "unknown"),
            input_chars=sum(len(item.content) for item in messages) if messages else len(prompt),
            output_len=len(str(result.get("text") or "")),
            timeout_s=effective_timeout_s,
            output_cap_chars=effective_max_reply_chars,
            model_configured=bool(config.get("model")),
            provider_configured=bool(config.get("provider")),
            transport="http",
            phase=phase,
        )
        rt.increment_runtime_counter("model_calls")
        if not ok:
            rt.increment_runtime_counter("model_errors")
        rt.log({
            "type": "text_http_result",
            "purpose": purpose,
            "group_id": group_id,
            "phase": phase,
            "ok": ok,
            "reason": result.get("reason") or "",
            "output_len": len(str(result.get("text") or "")),
            "duration_ms": duration,
        })
        return result
    finally:
        unattempted = isinstance(result, dict) and result.get("reason") in {"missing_api_key", "http_config_missing"}
        if unattempted and remaining_attempts is not None:
            rt._direct_provider_attempts_remaining.set(remaining_attempts)
        if gate is not None and lease is not None:
            gate.finish(lease, failed=None if result is None or unattempted else rt.model_congestion.congested(
                result.get("reason", ""), result.get("status_code")))

def model_fallback_available(rt: Any, 
    group_id: int | None = None,
    *,
    active_model: str | None = None,
    active_provider: str | None = None,
    active_base_url: str | None = None,
    active_api_key_env: str | None = None,
) -> bool:
    active = {
        "model": rt.primary_model_for_group(group_id) if active_model is None else active_model,
        "provider": rt.primary_model_provider_for_group(group_id) if active_provider is None else active_provider,
        "base_url": rt.PRIMARY_MODEL_BASE_URL if active_base_url is None else active_base_url,
        "api_key_env": rt.PRIMARY_MODEL_API_KEY_ENV if active_api_key_env is None else active_api_key_env,
    }
    return bool(rt.text_fallback_routes(active))

def direct_primary_timeout_seconds(rt: Any, config: dict[str, str], group_id: int | None) -> int:
    timeout = rt.direct_model_timeout_seconds()
    if (rt.DIRECT_PRIMARY_TIMEOUT_SECONDS > 0
            and any(rt.text_http_config_status(route)["ready"] for route, _ in rt.text_fallback_routes(config))
            and rt.model_fallback_available(group_id, active_model=config.get("model"),
                active_provider=config.get("provider"), active_base_url=config.get("base_url"),
                active_api_key_env=config.get("api_key_env"))):
        return min(timeout, rt.DIRECT_PRIMARY_TIMEOUT_SECONDS)
    return timeout

def _model_failure_allows_fallback(rt: Any, status: object, reason: str = "", *, direct: bool = False) -> bool:
    return (not rt.MODEL_FALLBACK_503_ONLY or (type(status) is int and status == 503)
            or reason in {"missing_api_key", "http_config_missing"}
            or (direct and reason in {"network_error", "primary_congested"})
            or (direct and rt.DIRECT_PRIMARY_TIMEOUT_SECONDS > 0
                and (reason == "timeout" or (type(status) is int and status == 408))))

def _model_result_needs_fallback(rt: Any, result: dict[str, Any], *, direct: bool = False) -> bool:
    failed = not result.get("ok") or not str(result.get("text") or "").strip()
    return failed and rt._model_failure_allows_fallback(result.get("status_code"), result.get("reason", ""), direct=direct)

def run_model_fallback_result(rt: Any, 
    prompt: str,
    group_id: int | None = None,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    purpose: str = "unknown",
    primary_reason: str = "",
    active_model: str | None = None,
    active_provider: str | None = None,
    active_base_url: str | None = None,
    active_api_key_env: str | None = None,
    timeout_s: int | None = None,
    max_reply_chars: int | None = None,
) -> dict[str, Any] | None:
    active = {
        "model": rt.primary_model_for_group(group_id) if active_model is None else active_model,
        "provider": rt.primary_model_provider_for_group(group_id) if active_provider is None else active_provider,
        "base_url": rt.PRIMARY_MODEL_BASE_URL if active_base_url is None else active_base_url,
        "api_key_env": rt.PRIMARY_MODEL_API_KEY_ENV if active_api_key_env is None else active_api_key_env,
    }
    result = None
    for http_config, route_name in rt.text_fallback_routes(active):
        rt.log({"type": "model_fallback_attempt", "group_id": group_id, "purpose": purpose,
             "route": route_name, "primary_reason": primary_reason or "unknown"})
        result = rt.run_text_http_result(prompt, messages=messages, config=http_config,
            group_id=group_id, purpose=f"{purpose}_fallback" if purpose else "fallback",
            phase="fallback", timeout_s=timeout_s, max_reply_chars=max_reply_chars)
        rt.log({"type": "model_fallback_result", "group_id": group_id, "purpose": purpose,
             "route": route_name, "ok": bool(result.get("ok") and str(result.get("text") or "").strip()),
             "reason": result.get("reason") or "", "output_len": len(str(result.get("text") or ""))})
        if not rt._model_result_needs_fallback(result, direct=purpose.startswith("direct_reply")):
            break
    return result

def _generate_standard_text_result(rt: Any, 
    prompt: str,
    group_id: int | None = None,
    use_context: bool = True,
    purpose: str = "unknown",
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
) -> dict[str, Any]:
    auxiliary = purpose in rt.model_routing.AUXILIARY_PURPOSES and bool(rt.AUXILIARY_MODEL)
    http_config = rt.auxiliary_text_http_config_for_group(group_id) if auxiliary else rt.primary_text_http_config_for_group(group_id)
    if http_config is not None:
        primary = rt.run_text_http_result(
            prompt,
            messages=messages,
            config=http_config,
            group_id=group_id,
            purpose=purpose,
            phase="primary",
        )
    else:
        primary = rt.missing_text_http_config_result()
    if not auxiliary and rt._model_result_needs_fallback(primary):
        fallback = rt.run_model_fallback_result(
            prompt,
            group_id,
            messages=messages,
            purpose=purpose,
            primary_reason=str(primary.get("reason") or "unknown"),
        )
        if fallback is not None:
            return fallback
    return primary

def _generate_direct_text_result(rt: Any, 
    prompt: str,
    group_id: int | None = None,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    use_context: bool = True,
    purpose: str = "direct_reply",
    strong: bool = False,
) -> dict[str, Any]:
    timeout_s = rt.direct_model_timeout_seconds()
    max_output_chars = rt.direct_max_output_chars()
    http_config = rt.direct_text_http_config_for_group(group_id, strong=strong)
    if http_config is not None:
        primary = rt.run_text_http_result(
            prompt,
            messages=messages,
            config=http_config,
            group_id=group_id,
            purpose=purpose,
            phase="primary",
            timeout_s=rt.direct_primary_timeout_seconds(http_config, group_id),
            max_reply_chars=max_output_chars,
        )
        active_model = http_config.get("model") or ""
        active_provider = http_config.get("provider") or ""
        active_base_url = http_config.get("base_url") or ""
        active_api_key_env = http_config.get("api_key_env") or ""
    else:
        primary = rt.missing_text_http_config_result()
        active_model = rt.direct_model_for_group(group_id, strong=strong)
        active_provider = rt.direct_provider_for_group(group_id)
        active_base_url = rt.DIRECT_CHAT_MODEL_BASE_URL if rt.direct_transport_override_configured() else rt.PRIMARY_MODEL_BASE_URL
        active_api_key_env = rt.DIRECT_CHAT_MODEL_API_KEY_ENV if rt.direct_transport_override_configured() else rt.PRIMARY_MODEL_API_KEY_ENV
    if rt._model_result_needs_fallback(primary, direct=True):
        fallback = rt.run_model_fallback_result(
            prompt,
            group_id,
            messages=messages,
            purpose=purpose,
            primary_reason=str(primary.get("reason") or "unknown"),
            active_model=active_model,
            active_provider=active_provider,
            active_base_url=active_base_url,
            active_api_key_env=active_api_key_env,
            timeout_s=timeout_s,
            max_reply_chars=max_output_chars,
        )
        if fallback is not None:
            return fallback
    return primary

def _runtime_generation_adapter(rt: Any, request: generation_service.GenerationRequest) -> dict[str, Any]:
    prompt = request.legacy_prompt()
    message_kwargs = {"messages": request.messages} if request.messages else {}
    if request.profile in {"direct", "direct_strong"}:
        return rt._generate_direct_text_result(
            prompt,
            request.group_id,
            **message_kwargs,
            use_context=request.use_context,
            purpose=request.purpose,
            strong=request.profile == "direct_strong",
        )
    return rt._generate_standard_text_result(
        prompt,
        request.group_id,
        **message_kwargs,
        use_context=request.use_context,
        purpose=request.purpose,
    )

def generate_text_result(rt: Any, 
    prompt: str,
    group_id: int | None = None,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    compatibility_prompt: str = "",
    use_context: bool = True,
    purpose: str = "unknown",
    profile: generation_service.GenerationProfile = "standard",
) -> dict[str, Any]:
    if not messages and isinstance(prompt, rt.generation_service.StructuredPromptText):
        messages = prompt.messages
        compatibility_prompt = compatibility_prompt or str(prompt)
        prompt = ""
    request = rt.generation_service.GenerationRequest(
        prompt=prompt,
        messages=messages,
        compatibility_prompt=compatibility_prompt,
        group_id=group_id,
        purpose=purpose,
        use_context=use_context,
        profile=profile,
    )
    return rt.TEXT_GENERATION_SERVICE.generate(request).to_mapping()

def generate_text_raw(rt: Any, 
    prompt: str,
    group_id: int | None = None,
    *,
    use_context: bool = True,
    purpose: str = "unknown",
    profile: generation_service.GenerationProfile = "standard",
) -> str:
    return str(
        rt.generate_text_result(
            prompt,
            group_id,
            use_context=use_context,
            purpose=purpose,
            profile=profile,
        ).get("text")
        or ""
    )

def generate_text(rt: Any, prompt: str, group_id: int | None = None, *, use_context: bool = True, purpose: str = "unknown") -> str:
    raw = rt.generate_text_raw(prompt, group_id, use_context=use_context, purpose=purpose)
    if not raw:
        if purpose in rt.model_routing.AUXILIARY_PURPOSES:
            return ""  # A failure notice must never become remembered context.
        return rt.pick_template("model_error", str(group_id or ""))
    return rt.finalize_reply(raw)

def generate_direct_text_raw(rt: Any, 
    prompt: str,
    group_id: int | None = None,
    *,
    use_context: bool = True,
    purpose: str = "direct_reply",
    strong: bool = False,
) -> str:
    if rt.direct_fast_lane_configured() or (strong and rt.DIRECT_STRONG_MODEL_ALIAS):
        return rt.generate_text_raw(
            prompt,
            group_id,
            use_context=use_context,
            purpose=purpose,
            profile="direct_strong" if strong else "direct",
        )
    return rt.generate_text_raw(
        prompt,
        group_id,
        use_context=use_context,
        purpose=purpose,
    )

def generate_direct_text_result(rt: Any, 
    prompt: str,
    group_id: int | None = None,
    *,
    use_context: bool = True,
    purpose: str = "direct_reply",
    strong: bool = False,
) -> dict[str, Any]:
    return rt.generate_text_result(
        prompt,
        group_id,
        use_context=use_context,
        purpose=purpose,
        profile="direct_strong" if strong else "direct",
    )

def direct_retry_prompt(rt: Any, prompt: str) -> str:
    return (
        f"{prompt}\n\n"
        "注意：上一轮直接回复生成了空内容。当前消息是群友明确 @/提到 Esti 的直接提问，必须输出一条可发送到群里的简短回复；"
        "如果不确定，就用自然群聊口吻简短追问，不要输出空字符串。"
    )

def naturalness_context_from_prompt(rt: Any, 
    prompt: object,
    *,
    expected_route: str,
) -> model_output.NaturalnessContext | None:
    if type(prompt) is not rt.generation_service.StructuredPromptText:
        return None
    context = prompt.naturalness_context
    if context is None:
        return None
    fallback_route = "proactive" if expected_route == "proactive" else "direct"
    if type(context) is not rt.model_output.NaturalnessContext:
        return rt.model_output.NaturalnessContext(
            route=fallback_route,
            mode="proactive" if fallback_route == "proactive" else "answer",
            detail="fragment" if fallback_route == "proactive" else "one_sentence",
            stance="neutral",
            fact_mode="local_context",
        )
    try:
        copied = rt.model_output.NaturalnessContext(
            route=context.route,
            mode=context.mode,
            detail=context.detail,
            stance=context.stance,
            fact_mode=context.fact_mode,
            list_allowed=context.list_allowed,
            max_paragraphs=context.max_paragraphs,
            serious_clamp=context.serious_clamp,
            repetition_allowed=context.repetition_allowed,
            recent_bot_outputs=context.recent_bot_outputs,
        )
    except (AttributeError, TypeError, ValueError):
        return rt.model_output.NaturalnessContext(
            route=fallback_route,
            mode="proactive" if fallback_route == "proactive" else "answer",
            detail="fragment" if fallback_route == "proactive" else "one_sentence",
            stance="neutral",
            fact_mode="local_context",
        )
    if copied.route != fallback_route:
        return rt.model_output.NaturalnessContext(
            route=fallback_route,
            mode="proactive" if fallback_route == "proactive" else "answer",
            detail="fragment" if fallback_route == "proactive" else "one_sentence",
            stance="neutral",
            fact_mode="local_context",
        )
    return copied

def targeted_direct_retry_prompt(rt: Any, 
    prompt: str,
    reason: model_output.NaturalnessReason,
) -> str:
    instruction = rt.model_output.naturalness_retry_instruction(reason)
    compatibility = f"{prompt}\n\n补充要求：{instruction}"
    if type(prompt) is not rt.generation_service.StructuredPromptText:
        return compatibility
    messages = prompt.messages
    if messages:
        user_index = next(
            (index for index in range(len(messages) - 1, -1, -1) if messages[index].role == "user"),
            None,
        )
        if user_index is not None:
            current = messages[user_index]
            replacement = rt.prompt_envelope.PromptMessage("user", f"{current.content}\n\n补充要求：{instruction}")
            messages = (*messages[:user_index], replacement, *messages[user_index + 1:])
        elif len(messages) < 8:
            messages = (*messages, rt.prompt_envelope.PromptMessage("user", f"补充要求：{instruction}"))
    return rt.generation_service.StructuredPromptText(
        compatibility,
        messages,
        prompt.naturalness_context,
    )

def _naturalness_repair_rate_bucket(rt: Any) -> str:
    accepted = max(0, int(rt._runtime_counters.get("naturalness_first_pass_accepted", 0)))
    repairs = max(0, int(rt._runtime_counters.get("naturalness_retry", 0)))
    assessed = accepted + repairs
    if assessed <= 0 or repairs <= 0:
        return "none"
    rate = repairs / assessed
    if rate < 0.03:
        return "low"
    if rate < 0.10:
        return "moderate"
    return "high"

def record_naturalness_guard(rt: Any, 
    assessment: model_output.NaturalnessAssessment,
    *,
    stage: str,
) -> None:
    rt._naturalness_guard_state["last_reason"] = assessment.reason.value
    rt._naturalness_guard_state["last_action"] = assessment.action.value
    rt.emit_perf_stat(
        "naturalness_guard",
        reason=assessment.reason.value,
        action=assessment.action.value,
        stage=stage if stage in {"first", "retry", "proactive"} else "first",
        acceptable=assessment.acceptable,
        safe_to_finalize=assessment.safe_to_finalize,
        repair_rate_bucket=rt._naturalness_repair_rate_bucket(),
    )

def assess_naturalness_safely(rt: Any, 
    output: object,
    context: model_output.NaturalnessContext,
) -> model_output.NaturalnessAssessment | None:
    try:
        return rt.model_output.assess_naturalness(output, context)
    except Exception:
        rt.increment_runtime_counter("naturalness_guard_error")
        rt.emit_perf_stat(
            "naturalness_guard",
            reason="guard_error",
            action="suppress" if context.route == "proactive" else "accept",
            stage="proactive" if context.route == "proactive" else "first",
            acceptable=False,
            safe_to_finalize=context.route == "direct",
            repair_rate_bucket=rt._naturalness_repair_rate_bucket(),
        )
        return None

def _failed_direct_generation(rt: Any, group_id: int | None, reason: str) -> dict[str, Any]:
    fixed_reason = rt.reply_processing.generation_failure_reason(reason)
    reply = rt.reply_processing.generation_failure_notice(fixed_reason)
    rt.log({"type": "direct_reply_generation_failed", "group_id": group_id, "reason": fixed_reason})
    return {"ok": False, "generation_failed": True, "reason": fixed_reason, "reply": reply}

def _direct_output_is_failure_notice(rt: Any, output: object) -> bool:
    return rt.reply_processing.is_generation_failure_notice(output)

def _direct_naturalness_assessment(rt: Any, 
    output: object,
    context: model_output.NaturalnessContext,
) -> model_output.NaturalnessAssessment | None:
    if rt._direct_output_is_failure_notice(output):
        return rt.model_output.NaturalnessAssessment(
            False,
            rt.model_output.NaturalnessReason.RECENT_REPETITION,
            rt.model_output.NaturalnessAction.RETRY,
            False,
        )
    return rt.assess_naturalness_safely(output, context)

def _finalized_candidate_safe_to_send(rt: Any, 
    output: object,
    context: model_output.NaturalnessContext,
) -> str:
    if type(output) is not str or not output.strip() or rt._direct_output_is_failure_notice(output):
        return ""
    finalized = rt.finalize_direct_reply(output)
    if (
        not finalized
        or rt._direct_output_is_failure_notice(finalized)
        or not rt.model_output.output_safe_when_guard_unavailable(finalized)
    ):
        return ""
    try:
        assessment = rt.model_output.assess_naturalness(finalized, context)
    except Exception:
        return ""
    return finalized if assessment.acceptable or assessment.safe_to_finalize else ""

def generate_direct_reply(rt: Any, prompt: str, group_id: int | None = None, *, strong: bool = False) -> dict[str, Any]:
    naturalness_context = (
        rt.naturalness_context_from_prompt(prompt, expected_route="direct")
        if rt.NATURALNESS_GUARD_ENABLED
        else None
    )
    if naturalness_context is None:
        raw = rt.generate_direct_text_raw(prompt, group_id, purpose="direct_reply", strong=strong)
        raw = rt.review_generated_reply(raw)
        if not raw or rt._direct_output_is_failure_notice(raw):
            rt.log({"type": "direct_reply_empty_retry", "group_id": group_id, "retry_use_context": False})
            raw = rt.generate_direct_text_raw(rt.direct_retry_prompt(prompt), group_id, use_context=False, purpose="direct_reply_retry", strong=strong)
            raw = rt.review_generated_reply(raw)
        if not raw or rt._direct_output_is_failure_notice(raw):
            return rt._failed_direct_generation(group_id, "direct_model_empty")
        return {
            "ok": True, "generation_failed": False, "reply": rt.finalize_direct_reply(raw),
            "guard_reason": "none", "guard_action": "none",
        }

    budget_token = rt._direct_provider_attempts_remaining.set(1 + len(rt.text_fallback_routes(rt.direct_text_http_config_for_group(group_id) or {})))
    try:
        raw = rt.generate_direct_text_raw(prompt, group_id, purpose="direct_reply", strong=strong)
        raw = rt.review_generated_reply(raw)
        first = rt._direct_naturalness_assessment(raw, naturalness_context)
        if first is None:
            if not rt._direct_output_is_failure_notice(raw) and rt.model_output.output_safe_when_guard_unavailable(raw):
                return {
                    "ok": True, "generation_failed": False, "reply": rt.finalize_direct_reply(raw),
                    "guard_reason": "guard_error", "guard_action": "accept",
                }
            return rt._failed_direct_generation(
                group_id,
                "direct_model_empty" if not raw else "direct_naturalness_failed",
            )
        if first.acceptable:
            rt.increment_runtime_counter("naturalness_first_pass_accepted")
            rt.record_naturalness_guard(first, stage="first")
            return {
                "ok": True, "generation_failed": False, "reply": rt.finalize_direct_reply(raw),
                "guard_reason": first.reason.value, "guard_action": first.action.value,
            }

        rt.increment_runtime_counter("naturalness_retry")
        rt.record_naturalness_guard(first, stage="first")
        rt.log({
            "type": "direct_reply_naturalness_retry",
            "group_id": group_id,
            "reason": first.reason.value,
            "retry_use_context": False,
        })
        retry_prompt = rt.targeted_direct_retry_prompt(prompt, first.reason)
        # The single repair gets one bounded attempt per configured distinct route.
        rt._direct_provider_attempts_remaining.set(1 + len(rt.text_fallback_routes(rt.direct_text_http_config_for_group(group_id) or {})))
        retry_raw = rt.generate_direct_text_raw(
            retry_prompt,
            group_id,
            use_context=False,
            purpose="direct_reply_retry",
            strong=strong,
        )
        retry_raw = rt.review_generated_reply(retry_raw)
        second = rt._direct_naturalness_assessment(retry_raw, naturalness_context)
        if second is None:
            if not rt._direct_output_is_failure_notice(retry_raw) and rt.model_output.output_safe_when_guard_unavailable(retry_raw):
                rt.increment_runtime_counter("naturalness_retry_success")
                return {
                    "ok": True, "generation_failed": False, "reply": rt.finalize_direct_reply(retry_raw),
                    "guard_reason": first.reason.value, "guard_action": "retry",
                }
            finalized = rt._finalized_candidate_safe_to_send(raw, naturalness_context) if first.safe_to_finalize else ""
            if finalized:
                rt.increment_runtime_counter("naturalness_retry_success")
                return {
                    "ok": True, "generation_failed": False, "reply": finalized,
                    "guard_reason": first.reason.value, "guard_action": "retry",
                }
            rt.increment_runtime_counter("naturalness_retry_failure")
            return rt._failed_direct_generation(
                group_id,
                "direct_model_empty"
                if first.reason is rt.model_output.NaturalnessReason.EMPTY and not retry_raw
                else "direct_naturalness_failed",
            )
        if second.acceptable:
            rt.increment_runtime_counter("naturalness_retry_success")
            rt.record_naturalness_guard(second, stage="retry")
            return {
                "ok": True, "generation_failed": False, "reply": rt.finalize_direct_reply(retry_raw),
                "guard_reason": first.reason.value, "guard_action": "retry",
            }

        rt.record_naturalness_guard(second, stage="retry")
        for candidate, assessment in ((retry_raw, second), (raw, first)):
            if not assessment.safe_to_finalize:
                continue
            finalized = rt._finalized_candidate_safe_to_send(candidate, naturalness_context)
            if not finalized:
                continue
            rt.increment_runtime_counter("naturalness_retry_success")
            return {
                "ok": True, "generation_failed": False, "reply": finalized,
                "guard_reason": first.reason.value, "guard_action": "retry",
            }
        rt.increment_runtime_counter("naturalness_retry_failure")
        return rt._failed_direct_generation(
            group_id,
            "direct_model_empty"
            if first.reason is rt.model_output.NaturalnessReason.EMPTY and not retry_raw
            else "direct_naturalness_failed",
        )
    finally:
        rt._direct_provider_attempts_remaining.reset(budget_token)

def direct_failure_notice_for_event(rt: Any, event: dict[str, Any], reason: str = "") -> str:
    parts: list[str] = []
    message_id = event.get("message_id") or event.get("id") or event.get("message_seq") or event.get("real_id")
    if message_id not in (None, ""):
        parts.append(f"[CQ:reply,id={message_id}]")
    user_id = event.get("user_id")
    if user_id not in (None, ""):
        parts.append(f"[CQ:at,qq={user_id}]")
    parts.append(" " + rt.reply_processing.generation_failure_notice(reason))
    return "".join(parts).strip()
