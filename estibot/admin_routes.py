"""Content-safe local /admin, /health, and /metrics handlers and state builders."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from fastapi import Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from pydantic import BaseModel, ConfigDict, Field
from . import group_registration

def admin_request_is_allowed(rt: Any, req: Request) -> bool:
    headers = getattr(req, "headers", {})
    if rt.app_helpers.request_is_authorized(headers, rt.BRIDGE_INBOUND_TOKEN) and bool(rt.BRIDGE_INBOUND_TOKEN):
        return True
    if any(name.lower() in {"x-forwarded-for", "forwarded", "x-real-ip"} for name in headers):
        return False
    client = getattr(req, "client", None)
    host = str(getattr(client, "host", "") or "").strip()
    if host in {"localhost", "localhost.localdomain"}:
        return True
    try:
        return rt.ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False

def require_admin_access(rt: Any, req: Request) -> None:
    if not rt.admin_request_is_allowed(req):
        raise rt.HTTPException(status_code=403, detail="admin endpoint is local-only")

def _phase9_group_id(rt: Any, value: object) -> int:
    if not rt.group_access_enabled(value):
        raise rt.HTTPException(status_code=404, detail="unsupported_group")
    return value

def _admin_thread_lock(rt: Any, group_id: int) -> threading.Lock:
    with rt._admin_group_thread_locks_guard:
        lock = rt._admin_group_thread_locks.get(group_id)
        if lock is None:
            lock = rt.threading.Lock()
            rt._admin_group_thread_locks[group_id] = lock
        return lock

async def _run_phase9_operation(rt: Any, group_id: int, callback, *, on_complete=None) -> tuple[str, Any]:
    if len(rt._admin_operation_tasks) >= rt.ADMIN_OPERATION_MAX_TASKS:
        return "busy", None
    lock = rt._admin_thread_lock(group_id)

    def guarded():
        with lock:
            return callback()

    task = rt.asyncio.create_task(rt.asyncio.to_thread(guarded))
    rt._admin_operation_tasks.add(task)
    completion_applied = False

    def apply_completion(value: object) -> None:
        nonlocal completion_applied
        if completion_applied or on_complete is None:
            return
        completion_applied = True
        on_complete(value)

    def completed(done: asyncio.Task) -> None:
        rt._admin_operation_tasks.discard(done)
        if done.cancelled():
            return
        try:
            value = done.result()
            apply_completion(value)
        except BaseException:
            return

    task.add_done_callback(completed)
    try:
        value = await rt.asyncio.wait_for(rt.asyncio.shield(task), timeout=rt.ADMIN_OPERATION_TIMEOUT_SECONDS)
        try:
            apply_completion(value)
        except BaseException:
            pass
        return "ok", value
    except rt.asyncio.TimeoutError:
        return "timeout", None
    except rt.asyncio.CancelledError:
        raise
    except Exception:
        return "error", None

def _admin_reply_queue_size_raw(rt: Any, group_id: int) -> int:
    queue = rt._reply_queue_by_group.get((group_id, "direct"))
    return len(queue or ())

def _admin_group_ids(rt: Any, selected_group_id: int | None = None) -> list[int]:
    ids = set(rt.ALLOWED_GROUP_IDS)
    if selected_group_id is not None:
        ids.add(selected_group_id)
    ids.update(key for key in rt._recent_messages_by_group.keys() if isinstance(key, int))
    ids.update(key for key in rt._context_summaries_by_group.keys() if isinstance(key, int))
    ids.update(key for key in rt.PRIMARY_MODEL_BY_GROUP.keys() if isinstance(key, int))
    ids.update(key for key in rt.PRIMARY_MODEL_PROVIDER_BY_GROUP.keys() if isinstance(key, int))
    for key in rt._reply_queue_by_group.keys():
        if isinstance(key, tuple) and key and isinstance(key[0], int):
            ids.add(key[0])
    return sorted(ids)

def _admin_context_stats_for_group(rt: Any, group_id: int) -> dict[str, Any]:
    messages = list(rt._recent_messages_by_group.get(group_id) or ())
    if not messages and group_id == rt.TARGET_GROUP_ID:
        messages = list(rt._recent_messages)
    summaries = [rt.context_store.summary_text(item) for item in (rt._context_summaries_by_group.get(group_id) or ())]
    return rt.admin_view.summarize_context(messages, summaries)

def _admin_group_state(rt: Any, group_id: int) -> dict[str, Any]:
    direct_queue_size = rt._admin_reply_queue_size_raw(group_id)
    worker = rt._reply_workers_by_group.get(group_id)
    return {
        "group_id": group_id,
        "is_target_group": group_id == rt.TARGET_GROUP_ID,
        "allowed": rt.group_access_enabled(group_id),
        "model": rt.admin_view.safe_model_provider_details(
            rt.primary_model_for_group(group_id),
            rt.primary_model_provider_for_group(group_id),
        ),
        "model_override": group_id in rt.PRIMARY_MODEL_BY_GROUP,
        "provider_override": group_id in rt.PRIMARY_MODEL_PROVIDER_BY_GROUP,
        "context": rt._admin_context_stats_for_group(group_id),
        "queues": {
            "direct": direct_queue_size,
            "total": direct_queue_size,
        },
        "worker_running": bool(worker is not None and not worker.done()),
        "direct_inflight": group_id in rt._direct_reply_inflight_groups,
        "atmosphere_threshold": rt.atmosphere_threshold(group_id),
    }

def _admin_memory_summary_for_group(rt: Any, group_id: int) -> dict[str, Any]:
    try:
        return rt.admin_memory.memory_summary(
            group_id,
            group_config_dir=rt.GROUP_CONFIG_DIR,
        )
    except Exception as exc:
        return {
            "group_id": group_id,
            "total": 0,
            "active": 0,
            "disabled": 0,
            "manual": 0,
            "strengthened": 0,
            "content_hidden": True,
            "error": type(exc).__name__,
        }

def _admin_naturalness_guard_summary(rt: Any) -> dict[str, Any]:
    reasons = {item.value for item in rt.model_output.NaturalnessReason}
    actions = {item.value for item in rt.model_output.NaturalnessAction}
    last_reason = rt._naturalness_guard_state.get("last_reason")
    last_action = rt._naturalness_guard_state.get("last_action")
    return {
        "enabled": rt.NATURALNESS_GUARD_ENABLED,
        "last_reason": last_reason if last_reason in reasons else "guard_error",
        "last_action": last_action if last_action in actions else "suppress",
        "first_pass_accepted_count": max(0, int(rt._runtime_counters.get("naturalness_first_pass_accepted", 0))),
        "retry_count": max(0, int(rt._runtime_counters.get("naturalness_retry", 0))),
        "retry_success_count": max(0, int(rt._runtime_counters.get("naturalness_retry_success", 0))),
        "retry_failure_count": max(0, int(rt._runtime_counters.get("naturalness_retry_failure", 0))),
        "guard_error_count": max(0, int(rt._runtime_counters.get("naturalness_guard_error", 0))),
        "repair_rate_bucket": rt._naturalness_repair_rate_bucket(),
        "content_hidden": True,
        "prompt_hidden": True,
        "reply_hidden": True,
    }

def admin_api_routes(rt: Any, group_id: int | None = None) -> list[dict[str, Any]]:
    """Resolve the same routes used for calls, exporting only safe source names."""
    routes = []

    def add(role, label, model, provider, base_url, api_key_env, enabled, source_env):
        config = rt.text_model_http_config(model=model, provider=provider, base_url=base_url, api_key_env=api_key_env)
        routes.append({"role": role, "label": label,
            "model": rt.admin_view.safe_model_provider_details(model, provider)["model"],
            "source": rt.admin_view.safe_api_source(base_url, rt.os.getenv(source_env, "")),
            "enabled": bool(enabled), "ready": rt.text_http_config_status(config, enabled=enabled)["ready"],
            "route_hash": rt.model_usage.route_hash(base_url, model)})

    primary_model = rt.primary_model_for_group(group_id)
    primary_provider = rt.primary_model_provider_for_group(group_id)
    add("primary", "文字主模型", primary_model, primary_provider,
        rt.PRIMARY_MODEL_BASE_URL, rt.PRIMARY_MODEL_API_KEY_ENV, True, "PRIMARY_MODEL_SOURCE_LABEL")
    if rt.AUXILIARY_MODEL:
        auxiliary = rt.auxiliary_text_http_config_for_group(group_id) or {}
        add("auxiliary", "后台记忆与摘要", rt.AUXILIARY_MODEL, auxiliary.get("provider", ""),
            auxiliary.get("base_url", ""), auxiliary.get("api_key_env", ""), True,
            "AUXILIARY_MODEL_SOURCE_LABEL" if rt.AUXILIARY_MODEL_BASE_URL else "PRIMARY_MODEL_SOURCE_LABEL")
    direct_override = rt.direct_transport_override_configured()
    direct_base = rt.DIRECT_CHAT_MODEL_BASE_URL if direct_override else rt.PRIMARY_MODEL_BASE_URL
    direct_key = rt.DIRECT_CHAT_MODEL_API_KEY_ENV if direct_override else rt.PRIMARY_MODEL_API_KEY_ENV
    direct_source = "DIRECT_MODEL_SOURCE_LABEL" if direct_override else "PRIMARY_MODEL_SOURCE_LABEL"
    if direct_override or rt.direct_model_for_group(group_id) != primary_model:
        add("direct", "直接回答", rt.direct_model_for_group(group_id), rt.direct_provider_for_group(group_id),
            direct_base, direct_key, True, direct_source)
    if rt.DIRECT_STRONG_MODEL_ALIAS and rt.DIRECT_STRONG_MODEL_ALIAS != rt.direct_model_for_group(group_id):
        add("direct_strong", "直接回答（增强）", rt.DIRECT_STRONG_MODEL_ALIAS, rt.direct_provider_for_group(group_id),
            direct_base, direct_key, True, direct_source)
    add("fallback", "文字备用模型", rt.FALLBACK_MODEL, rt.FALLBACK_MODEL_PROVIDER,
        rt.FALLBACK_MODEL_BASE_URL, rt.FALLBACK_MODEL_API_KEY_ENV, rt.MODEL_FALLBACK_ENABLED, "VICE_MODEL_SOURCE_LABEL")
    routes[-1]["native_fallback_supported"] = rt.fallback_text_http_config() is not None
    if rt.SECOND_FALLBACK_MODEL:
        add("fallback2", "文字第二备用模型", rt.SECOND_FALLBACK_MODEL, rt.SECOND_FALLBACK_MODEL_PROVIDER,
            rt.SECOND_FALLBACK_MODEL_BASE_URL, rt.SECOND_FALLBACK_MODEL_API_KEY_ENV,
            rt.MODEL_FALLBACK_ENABLED, "SECOND_FALLBACK_MODEL_SOURCE_LABEL")
        routes[-1]["native_fallback_supported"] = rt.second_fallback_text_http_config() is not None
    add("vision", "图片识别", rt.OCR_MODEL, rt.OCR_PROVIDER, rt.OCR_PROVIDER_BASE_URL, rt.OCR_API_KEY_ENV,
        rt.OCR_ENABLED and rt.OCR_EXTERNAL_PROVIDER_ALLOWED, "PRIMARY_IMAGE_MODEL_SOURCE_LABEL")
    add("vision_fallback", "图片识别备用", rt.OCR_FALLBACK_MODEL, rt.OCR_FALLBACK_PROVIDER,
        rt.OCR_FALLBACK_PROVIDER_BASE_URL, rt.OCR_FALLBACK_API_KEY_ENV,
        rt.OCR_ENABLED and rt.OCR_EXTERNAL_PROVIDER_ALLOWED and rt.OCR_FALLBACK_ENABLED, "VICE_IMAGE_MODEL_SOURCE_LABEL")
    add("image_generation", "生图模型", rt.DRAW_CLIENT.image.model, rt.PRIMARY_MODEL_PROVIDER,
        rt.DRAW_CLIENT.image.base_url, rt.DRAW_CLIENT.image.api_key_env, rt.DRAW_ENABLED, "PRIMARY_MODEL_SOURCE_LABEL")
    return routes

def _build_admin_state_snapshot(rt: Any, selected_group_id: int) -> dict[str, Any]:
    """Summarize live state on its owning event loop before reading disk-backed memory."""
    selected_event = {"message_type": "group", "group_id": selected_group_id}
    controller_eligible = rt.conversation_controller_active(selected_event)
    understanding_eligible = bool(rt.DIRECT_TURN_UNDERSTANDING_ENABLED
                                 and rt.direct_reply_actions_active(selected_event))
    legacy_active = not controller_eligible
    now = rt.time.time()
    group_states = [rt._admin_group_state(gid) for gid in rt._admin_group_ids(selected_group_id)]
    selected_context_stats = rt._admin_context_stats_for_group(selected_group_id)
    primary_model = rt.admin_view.safe_model_provider_details(rt.PRIMARY_MODEL, rt.PRIMARY_MODEL_PROVIDER)
    selected_model = rt.admin_view.safe_model_provider_details(
        rt.primary_model_for_group(selected_group_id),
        rt.primary_model_provider_for_group(selected_group_id),
    )
    fallback_model = rt.admin_view.safe_model_provider_details(rt.FALLBACK_MODEL, rt.FALLBACK_MODEL_PROVIDER)
    direct_strong_model = rt.admin_view.safe_model_provider_details(
        rt.DIRECT_STRONG_MODEL_ALIAS,
        rt.direct_provider_for_group(selected_group_id),
    )
    ocr_primary = rt.admin_view.safe_model_provider_details(rt.OCR_MODEL, rt.OCR_PROVIDER)
    ocr_fallback = rt.admin_view.safe_model_provider_details(rt.OCR_FALLBACK_MODEL, rt.OCR_FALLBACK_PROVIDER)
    ocr_route_enabled = rt.OCR_ENABLED and rt.OCR_EXTERNAL_PROVIDER_ALLOWED
    scheduler_config = rt.ocr_scheduler_config()
    queue_total = sum(int((group.get("queues") or {}).get("total") or 0) for group in group_states)
    active_worker_count = sum(1 for task in rt._reply_workers_by_group.values() if task is not None and not task.done())
    prompt_composition = rt.admin_view.build_context_composition_overview(
        group_id=selected_group_id,
        context_stats=selected_context_stats,
        max_prompt_chars=rt.MAX_PROMPT_CHARS,
        ocr_enabled=rt.OCR_ENABLED,
        direct_prompt_profile=rt.DIRECT_PROMPT_PROFILE,
        direct_prompt_total_budget_chars=rt.DIRECT_PROMPT_TOTAL_BUDGET_CHARS,
        prompt_renderer=rt.PROMPT_RENDERER,
    )
    active_ocr_inflight_count = sum(1 for task in rt._ocr_inflight.values() if task is not None and not task.done())
    active_ocr_content_inflight_count = sum(
        1
        for task in rt._ocr_content_inflight.values()
        if task is not None and not task.done()
    )
    active_ocr_context_tasks = sum(1 for task in rt._ocr_context_tasks if task is not None and not task.done())
    preprocess_config = rt.ocr_preprocess_config()
    runtime_counters = rt.admin_view.safe_counters(rt._runtime_counters)
    reply_errors = rt.admin_view.build_reply_error_summary(runtime_counters)
    strict_http = True
    primary_http_status = rt.text_http_config_status(rt.primary_text_http_config_for_group(selected_group_id))
    direct_http_status = rt.text_http_config_status(rt.direct_text_http_config_for_group(selected_group_id))
    fallback_http_status = rt.text_http_config_status(
        rt.fallback_text_http_config(),
        enabled=rt.MODEL_FALLBACK_ENABLED,
    )
    return {
        "ok": True,
        "generated_at": rt.datetime.fromtimestamp(now).isoformat(timespec="seconds"),
        "reply_trace": rt.REPLY_TRACE_STORE.summary(),
        "connection": {"enabled": rt.ONEBOT_REVERSE_WS_ENABLED, **rt.ONEBOT_REVERSE_WS.status()},
        "draw": rt.draw_status(),
        "fun_commands": rt.fun_status(),
        "action_tools": {"enabled": rt.DIRECT_ANSWER_AGENT_ENABLED and rt.DIRECT_REPLY_ACTIONS_ENABLED,
                         "command_entrypoints": True, "commands": ["jrrp", "jrro", "/stat", "/屏蔽", "/取消屏蔽"],
                         "finish_after_output": True,
                         "tools": sorted(rt.action_tools.NAMES | {"draw", "speak"})},
        "voice": {"enabled": rt.VOICE_OUTPUT_SETTINGS.enabled,
                  "all_groups": rt.VOICE_OUTPUT_SETTINGS.all_groups, **rt.SPEAK_QUEUE.status()},
        "selected_group_id": selected_group_id,
        "runtime": {
            "status": "running",
            "uptime_seconds": max(0, int(now - rt._runtime_started_at)),
            "target_group_configured": bool(rt.TARGET_GROUP_ID),
            "allowed_group_count": len(rt.ALLOWED_GROUP_IDS),
            "group_allow_all": True,
            "group_permissions": "uniform",
            "search_tool_mode": "native",
            "web_page_max_bytes": rt.WEB_SEARCH_CONFIG.page_fetch_max_bytes,
            "private_messages_enabled": False,
            "context_persist_enabled": rt.CONTEXT_PERSIST_ENABLED,
            "runtime_stats_enabled": rt.RUNTIME_STATS_ENABLED,
            "prometheus_enabled": rt.PROMETHEUS_ENABLED,
            "atmosphere_enabled": bool(rt.ATMOSPHERE_SETTINGS.enabled and rt.ATMOSPHERE_SETTINGS.send_enabled),
            "scheduled_speech_enabled": rt.SCHEDULED_SPEECH_ENABLED,
            "ocr_enabled": rt.OCR_ENABLED,
            "pending": {
                "queue_total": queue_total,
                "active_worker_count": active_worker_count,
                "direct_inflight_count": len(rt._direct_reply_inflight_groups),
                "scheduled_inflight_count": rt._scheduled_speech.inflight if rt._scheduled_speech else 0,
            },
            "counters": runtime_counters,
        },
        "model_routing": {
            "primary_chat_congestion": rt.PRIMARY_CHAT_CONGESTION.status(),
            "text_backend": "Direct HTTP API",
            "strict_http": strict_http,
            "http": {
                "primary": primary_http_status,
                "fallback": fallback_http_status,
                "fallback2": rt.text_http_config_status(rt.second_fallback_text_http_config(), enabled=rt.MODEL_FALLBACK_ENABLED),
                "direct": direct_http_status,
                "direct_override_configured": rt.direct_transport_override_configured(),
            },
            "primary": primary_model,
            "selected_group": selected_model,
            "fallback": {
                **fallback_model,
                "enabled": rt.MODEL_FALLBACK_ENABLED,
                "trigger": ("http_503_or_network_error_or_timeout" if rt.DIRECT_PRIMARY_TIMEOUT_SECONDS > 0
                            else "http_503_or_network_error")
                           if rt.MODEL_FALLBACK_503_ONLY else "failure_or_empty",
                "direct_primary_timeout_seconds": rt.DIRECT_PRIMARY_TIMEOUT_SECONDS,
                "available_for_selected_group": rt.model_fallback_available(selected_group_id),
            },
            "direct_strong": {
                **direct_strong_model,
                "enabled": bool(rt.DIRECT_STRONG_MODEL_ALIAS),
                "model_only_override": True,
                "triggered_by": ["reply_to_bot", "media_context"],
            },
            "group_model_override_count": len(rt.PRIMARY_MODEL_BY_GROUP),
            "group_provider_override_count": len(rt.PRIMARY_MODEL_PROVIDER_BY_GROUP),
        },
        "memory": {
            "archive_enabled": rt.CHAT_ARCHIVE_CONFIG.enabled,
            "archive_formats": sorted(rt.CHAT_ARCHIVE_CONFIG.formats),
            "history_tools_enabled": rt.direct_memory_tools_enabled(selected_group_id),
            "image_memory_enabled": rt.IMAGE_MEMORY_ENABLED,
            "explicit_notes_enabled": True,
        },
        "text_send_tool": {"enabled": rt.TEXT_SEND_TOOL_ENABLED,
                           "selected_group_enabled": rt.TEXT_SEND_TOOL_ENABLED and rt.group_access_enabled(selected_group_id),
                           "max_text_messages_per_turn": 3 if rt.CONVERSATION_CANDIDATE_STAGE == "context" else 2},
        "direct_answer_agent": {"enabled": rt.DIRECT_ANSWER_AGENT_ENABLED, "max_rounds": rt.DIRECT_AGENT_MAX_ROUNDS,
                                "timeout_seconds": rt.DIRECT_AGENT_TIMEOUT_SECONDS, "max_output_chars": rt.direct_max_output_chars(),
                                "max_output_tokens": rt.DIRECT_MAX_OUTPUT_TOKENS, "reasoning_effort": rt.DIRECT_REASONING_EFFORT},
        "moderation": {"admin_count": len(rt.BOT_ADMIN_IDS), "group_scoped": True,
            "blocked_count": len(rt.GROUP_MODERATION.groups.get(selected_group_id, ())),
            "loaded": rt.GROUP_MODERATION.loaded, "storage_failed": rt.GROUP_MODERATION.failed},
        "subagent": {"enabled": rt.SUBAGENT_ENABLED, "all_groups": rt.SUBAGENT_ALL_GROUPS,
            "scope_group_count": len(rt.ALLOWED_GROUP_IDS) if rt.SUBAGENT_ALL_GROUPS else len(rt.SUBAGENT_GROUP_IDS),
            "eligible": rt.subagent_active({"message_type": "group", "group_id": selected_group_id}),
            "max_tasks": 1, "max_worker_rounds": 3, "worker_output_tokens": 6144,
            "worker_seconds": 45, "request_attempts": 11, "request_tool_calls": 24},
        "direct_turn_understanding": {"enabled": rt.DIRECT_TURN_UNDERSTANDING_ENABLED,
                                       "eligible": understanding_eligible,
                                       "active": understanding_eligible and legacy_active,
                                       "fallback_only": understanding_eligible and controller_eligible,
                                       "request_local": True, "shared_budget": True},
        "answer_flow": {"preferred_owner": "disabled" if not rt.DIRECT_ANSWER_AGENT_ENABLED else
            "controller" if controller_eligible else "legacy_understanding" if understanding_eligible else "native",
            "active_means": "preferred_path_not_request_execution",
            "actual_owner_stat": "answer_owner", "view_budget_fallback": controller_eligible},
        "atmosphere_observer": (rt.atmosphere_runtime().status(selected_group_id) if rt.ATMOSPHERE_SETTINGS.enabled
            else {"enabled": False, "mode": "observe_only", "threshold": rt.atmosphere_threshold(selected_group_id)}),
        "conversation_controller": {"enabled": rt.CONVERSATION_CONTROLLER_ENABLED,
            "candidate_stage": rt.CONVERSATION_CANDIDATE_STAGE,
            "context_budget_chars": rt.CONVERSATION_CONTROLLER_CONTEXT_BUDGET_CHARS,
            "eligible": rt.conversation_controller_active({"message_type": "group", "group_id": selected_group_id}),
            "request_local": True, "shared_budget": True, "auxiliary_model": False},
        "conversation_view": {"enabled": rt.CONVERSATION_VIEW_ENABLED,
                              "eligible": rt.conversation_view_active({"message_type": "group", "group_id": selected_group_id}),
                              "required_renderer": "transcript_v1", "request_local": True,
                              "budget_fallback": True, "auxiliary_model": False,
                              "all_groups": rt.CONVERSATION_VIEW_ALL_GROUPS,
                              "scope_group_count": len(rt.ALLOWED_GROUP_IDS) if rt.CONVERSATION_VIEW_ALL_GROUPS else int(rt.CONVERSATION_VIEW_TEST_GROUP_ID is not None)},
        "direct_reply_actions": {"enabled": rt.DIRECT_REPLY_ACTIONS_ENABLED,
                                  "active": bool(rt.DIRECT_REPLY_ACTIONS_ENABLED and rt.DIRECT_ANSWER_AGENT_ENABLED),
                                  "states": ["speak", "silence"], "model_selects_delivery": True,
                                  "protocol": "plain_body_optional_controls", "forced_json": False,
                                  "context_snapshot": True, "native_message_segments": True,
                                  "separate_classifier": False},
        "reply_format": {"mode": "plain_text", "local_conversion": True,
                         "additional_model_calls": False},
        "web_search": rt.WEB_SEARCH_RUNTIME.admin_status(),
        "ocr": {
            **ocr_primary,
            **rt.ocr_backend_status(rt.OCR_PROVIDER),
            "http": rt.ocr_http_config_status(
                rt.OCR_PROVIDER,
                rt.OCR_MODEL,
                rt.OCR_PROVIDER_BASE_URL,
                rt.OCR_API_KEY_ENV,
                enabled=ocr_route_enabled,
            ),
            "enabled": rt.OCR_ENABLED,
            "external_provider_allowed": rt.OCR_EXTERNAL_PROVIDER_ALLOWED,
            "include_in_prompt": rt.OCR_INCLUDE_IN_PROMPT,
            "include_in_context": rt.OCR_INCLUDE_IN_CONTEXT,
            "persist_text_in_context": rt.OCR_PERSIST_TEXT_IN_CONTEXT,
            "status": {
                "inflight_count": active_ocr_inflight_count,
                "content_inflight_count": active_ocr_content_inflight_count,
                "direct_task_count": sum(1 for task in rt._ocr_direct_tasks if not task.done()),
                "context_task_count": active_ocr_context_tasks,
                "cache_entries": len(rt._ocr_result_cache),
                "cache_max_entries": rt.OCR_CACHE_MAX_ENTRIES,
                "reference_cache_entries": len(rt._ocr_result_cache),
                "reference_cache_max_entries": rt.OCR_CACHE_MAX_ENTRIES,
                "content_cache_enabled": rt.OCR_CONTENT_CACHE_ENABLED,
                "content_cache_entries": len(rt._ocr_content_result_cache),
                "content_cache_max_entries": rt.OCR_CONTENT_CACHE_MAX_ENTRIES,
                "content_cache_ttl_seconds": rt.OCR_CONTENT_CACHE_TTL_SECONDS,
                "preprocess_enabled": rt.OCR_PREPROCESS_ENABLED,
                "preprocess_available": rt.image_preprocess.pillow_available(),
                "preprocess_limit": scheduler_config.preprocess_limit,
                "direct_reserved_preprocess_slots": scheduler_config.direct_reserved_preprocess_slots,
                "background_preprocess_limit": scheduler_config.background_preprocess_limit,
                "preprocess_max_input_pixels": preprocess_config.max_input_pixels,
                "preprocess_max_output_pixels": preprocess_config.max_output_pixels,
                "preprocess_max_dimension": preprocess_config.max_dimension,
                "preprocess_max_bytes": preprocess_config.max_output_bytes,
                "preprocess_jpeg_quality": preprocess_config.jpeg_quality,
                "provider_limit": scheduler_config.provider_limit,
                "fetch_limit": scheduler_config.fetch_limit,
                "direct_reserved_provider_slots": scheduler_config.direct_reserved_provider_slots,
                "background_provider_limit": scheduler_config.background_provider_limit,
                "context_queue_timeout_seconds": scheduler_config.context_queue_timeout_seconds,
                "context_result_ttl_seconds": scheduler_config.context_result_ttl_seconds,
                "max_pending_direct_tasks": rt.OCR_MAX_PENDING_DIRECT_TASKS,
                "max_pending_context_tasks": rt.OCR_MAX_PENDING_CONTEXT_TASKS,
            },
            "fallback": {
                **ocr_fallback,
                **rt.ocr_backend_status(rt.OCR_FALLBACK_PROVIDER),
                "http": rt.ocr_http_config_status(
                    rt.OCR_FALLBACK_PROVIDER,
                    rt.OCR_FALLBACK_MODEL,
                    rt.OCR_FALLBACK_PROVIDER_BASE_URL,
                    rt.OCR_FALLBACK_API_KEY_ENV,
                    enabled=ocr_route_enabled and rt.OCR_FALLBACK_ENABLED,
                ),
                "enabled": rt.OCR_FALLBACK_ENABLED,
                "available": rt.ocr_fallback_available(),
            },
            "image_memory": {"enabled": rt.IMAGE_MEMORY_ENABLED,
                             "group_scope": "all_connected_groups",
                             "retention_days": rt._ocr_env_int("IMAGE_MEMORY_RETENTION_DAYS", 90),
                             "max_entries_per_group": rt._ocr_env_int("IMAGE_MEMORY_MAX_ENTRIES", 10000)},
        },
        "limits": {
            "max_prompt_chars": rt.MAX_PROMPT_CHARS,
            "context_max_messages": rt.CONTEXT_MAX_MESSAGES,
            "context_summary_max": rt.CONTEXT_SUMMARY_MAX,
            "context_summarize_enabled": rt.CONTEXT_SUMMARIZE_ENABLED,
            "max_reply_chars": rt.MAX_REPLY_CHARS,
        },
        "groups": group_states,
        "reply_errors": reply_errors,
        "naturalness_guard": rt._admin_naturalness_guard_summary(),
        "context_composition": prompt_composition,
        "prompt_composition": prompt_composition,
        "safety": {
            "raw_chat_hidden": True,
            "prompt_text_hidden": True,
            "model_output_hidden": True,
            "ocr_text_hidden": True,
            "provider_urls_hidden": True,
            "api_env_hidden": True,
            "tokens_hidden": True,
        },
    }

def build_admin_state(rt: Any, group_id: int | None = None) -> dict[str, Any]:
    selected_group_id = group_id if group_id is not None else rt.TARGET_GROUP_ID
    state = _build_admin_state_snapshot(rt, selected_group_id)
    state["memory_management"] = rt._admin_memory_summary_for_group(selected_group_id)
    return state

async def admin_page(rt: Any, req: Request) -> HTMLResponse:
    rt.require_admin_access(req)
    return rt.HTMLResponse(rt.admin_view.build_admin_html())

_GROUP_NAME_CACHE: dict[int, str] = {}
_QQ_GROUP_NAMES_AT: float = 0.0
_TG_GROUP_NAMES_AT: float = 0.0
_GROUP_NAME_CACHE_TTL_SECONDS: float = 600.0
_GROUP_CONTROLS_CACHE: dict[int, dict[str, Any]] = {}
_CONTROL_FEATURES: tuple[str, ...] = ("proactive", "voice", "draw", "web_search", "ocr", "fun")
_CONTROL_MODEL_SLOTS: frozenset[str] = frozenset({"default", "fallback", "fallback2"})


def _controls_path(rt: Any, group_id: int) -> Path:
    return Path(rt.GROUP_CONFIG_DIR) / str(int(group_id)) / "admin_controls.json"


def get_group_controls(rt: Any, group_id: int | None) -> dict[str, Any]:
    if group_id is None:
        return {}
    try:
        gid = int(group_id)
    except (TypeError, ValueError):
        return {}
    cached = _GROUP_CONTROLS_CACHE.get(gid)
    if cached is not None:
        return cached
    path = _controls_path(rt, gid)
    data: dict[str, Any] = {}
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                slot = str(loaded.get("model_slot") or "default").strip()
                if slot in _CONTROL_MODEL_SLOTS and slot != "default":
                    data["model_slot"] = slot
                raw_feats = loaded.get("features")
                if isinstance(raw_feats, dict):
                    feats = {k: bool(v) for k, v in raw_feats.items() if k in _CONTROL_FEATURES and isinstance(v, bool)}
                    if feats:
                        data["features"] = feats
        except Exception:
            data = {}
    _GROUP_CONTROLS_CACHE[gid] = data
    return data


def group_feature_enabled(rt: Any, group_id: int | None, feature: str, default: bool = True) -> bool:
    if not default:
        return False
    if group_id is None or feature not in _CONTROL_FEATURES:
        return True
    feats = get_group_controls(rt, group_id).get("features")
    if isinstance(feats, dict) and feature in feats:
        return bool(feats[feature])
    return True


def save_group_controls(rt: Any, group_id: int, *, model_slot: str | None = None,
                        features: dict[str, bool] | None = None) -> dict[str, Any]:
    gid = int(group_id)
    current = dict(get_group_controls(rt, gid))
    if model_slot is not None:
        if model_slot == "default":
            current.pop("model_slot", None)
        elif model_slot in _CONTROL_MODEL_SLOTS:
            current["model_slot"] = model_slot
    if features is not None:
        merged = dict(current.get("features") or {})
        for k, v in features.items():
            if k in _CONTROL_FEATURES and isinstance(v, bool):
                merged[k] = v
        if merged:
            current["features"] = merged
        else:
            current.pop("features", None)
    path = _controls_path(rt, gid)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    _GROUP_CONTROLS_CACHE[gid] = current
    return current


def available_model_slots(rt: Any) -> list[dict[str, str]]:
    slots: list[dict[str, str]] = [
        {
            "id": "default",
            "label": f"默认主模型 ({rt.admin_view.safe_display_value(rt.PRIMARY_MODEL) or '未配置'})",
            "model": rt.admin_view.safe_display_value(rt.PRIMARY_MODEL),
        }
    ]
    fb = rt.fallback_text_http_config()
    if fb and fb.get("model"):
        name = rt.admin_view.safe_display_value(fb["model"])
        slots.append({"id": "fallback", "label": f"备用模型 ({name})", "model": name})
    fb2 = rt.second_fallback_text_http_config() if hasattr(rt, "second_fallback_text_http_config") else None
    if fb2 and fb2.get("model"):
        name = rt.admin_view.safe_display_value(fb2["model"])
        slots.append({"id": "fallback2", "label": f"第二备用 ({name})", "model": name})
    return slots


def _effective_group_features(rt: Any, gid: int) -> dict[str, bool]:
    return {
        "proactive": bool(rt.ATMOSPHERE_SETTINGS.enabled and rt.ATMOSPHERE_SETTINGS.send_enabled
                          and group_feature_enabled(rt, gid, "proactive")),
        "voice": bool(rt.VOICE_OUTPUT_SETTINGS.active(gid) and group_feature_enabled(rt, gid, "voice")),
        "draw": bool(rt.DRAW_ENABLED and group_feature_enabled(rt, gid, "draw")),
        "web_search": bool(rt.WEB_SEARCH_CONFIG.enabled and group_feature_enabled(rt, gid, "web_search")),
        "ocr": bool(rt.OCR_ENABLED and group_feature_enabled(rt, gid, "ocr")),
        "fun": bool((rt.WORDCLOUD_ENABLED or rt.STICKER_ALL_GROUPS or gid in rt.STICKER_GROUPS
                     or rt.FUN_ALL_GROUPS or gid in rt.FUN_GROUPS) and group_feature_enabled(rt, gid, "fun")),
    }


async def _refresh_group_names_if_needed(rt: Any, group_ids: list[int]) -> dict[int, str]:
    global _QQ_GROUP_NAMES_AT, _TG_GROUP_NAMES_AT
    now = rt.time.time()
    if (now - _QQ_GROUP_NAMES_AT) >= _GROUP_NAME_CACHE_TTL_SECONDS:
        try:
            if rt.ONEBOT_REVERSE_WS_ENABLED and rt.ONEBOT_REVERSE_WS.status().get("connected"):
                resp = await rt.ONEBOT_REVERSE_WS.call("get_group_list", {}, timeout=1.5)
                payload = resp.get("data") if isinstance(resp, dict) else None
                if isinstance(payload, dict):
                    payload = payload.get("data")
                if isinstance(payload, list):
                    qq_updated: dict[int, str] = {}
                    for item in payload:
                        if not isinstance(item, dict):
                            continue
                        raw_id = item.get("group_id")
                        raw_name = item.get("group_name") or item.get("group_remark") or ""
                        try:
                            gid = int(raw_id)
                        except (TypeError, ValueError):
                            continue
                        safe_name = rt.admin_view.safe_display_value(raw_name, max_chars=40)
                        if safe_name and safe_name != rt.admin_view.REDACTED:
                            qq_updated[gid] = safe_name
                    if qq_updated:
                        _GROUP_NAME_CACHE.update(qq_updated)
                        _QQ_GROUP_NAMES_AT = now
        except Exception:
            pass
    tg = getattr(rt, "TELEGRAM_RUNTIME", None)
    tg_mod = getattr(rt, "telegram_adapter", None)
    if ((now - _TG_GROUP_NAMES_AT) >= _GROUP_NAME_CACHE_TTL_SECONDS
            and tg is not None and tg_mod is not None
            and getattr(tg, "enabled", False) and getattr(tg, "connected", False)):
        tg_updated: dict[int, str] = {}
        for gid in group_ids:
            if not tg_mod.is_telegram_group(gid):
                continue
            try:
                chat_id = tg_mod.group_id_to_tg_chat_id(gid)
                chat = await rt.asyncio.wait_for(tg._api("getChat", {"chat_id": chat_id}), timeout=2.0)
                if not isinstance(chat, dict):
                    continue
                raw_name = (
                    chat.get("title")
                    or " ".join(p for p in (chat.get("first_name"), chat.get("last_name")) if p)
                    or chat.get("username")
                    or ""
                )
                safe_name = rt.admin_view.safe_display_value(raw_name, max_chars=40)
                if safe_name and safe_name != rt.admin_view.REDACTED:
                    tg_updated[gid] = safe_name
            except Exception:
                continue
        if tg_updated:
            _GROUP_NAME_CACHE.update(tg_updated)
            _TG_GROUP_NAMES_AT = now
    return dict(_GROUP_NAME_CACHE)


async def admin_state(rt: Any, req: Request, group_id: int | None = None) -> dict[str, Any]:
    rt.require_admin_access(req)
    selected_group_id = group_id if group_id is not None else rt.TARGET_GROUP_ID
    state = _build_admin_state_snapshot(rt, selected_group_id)
    state["available_model_slots"] = available_model_slots(rt)
    group_ids = [int(g["group_id"]) for g in (state.get("groups") or ()) if isinstance(g, dict) and g.get("group_id") is not None]
    group_names = await _refresh_group_names_if_needed(rt, group_ids)
    for g in state.get("groups") or ():
        if isinstance(g, dict) and g.get("group_id") is not None:
            gid = int(g["group_id"])
            g["group_name"] = group_names.get(gid, "")
            ctrl = get_group_controls(rt, gid)
            g["model_slot"] = str(ctrl.get("model_slot") or "default")
            g["features"] = _effective_group_features(rt, gid)
            try:
                g["proactive_threshold"] = int(rt.atmosphere_observer.group_threshold(
                    rt.GROUP_CONFIG_DIR, gid, rt.ATMOSPHERE_SETTINGS))
            except Exception:
                g["proactive_threshold"] = int(rt.ATMOSPHERE_SETTINGS.threshold)
            try:
                g["pending_review_count"] = rt.memory_graph.MemoryGraphStore(
                    rt.GROUP_CONFIG_DIR, gid).pending_review_count()
            except Exception:
                g["pending_review_count"] = 0
    status, memory_summary = await rt._run_phase9_operation(
        selected_group_id,
        lambda: rt._admin_memory_summary_for_group(selected_group_id),
    )
    if status != "ok":
        raise rt.HTTPException(status_code=503, detail=f"admin_state_{status}")
    state["memory_management"] = memory_summary
    return state

async def admin_reply_traces(rt: Any, req: Request, group_id: int, limit: int = 20) -> dict[str, Any]:
    rt.require_admin_access(req)
    if not rt.group_access_enabled(group_id):
        raise rt.HTTPException(status_code=403, detail="group_not_allowed")
    try:
        rows = await rt.asyncio.to_thread(rt.REPLY_TRACE_STORE.recent, group_id, limit)
    except Exception:
        raise rt.HTTPException(status_code=503, detail="reply_trace_unavailable") from None
    return {"ok": True, "summary": rt.REPLY_TRACE_STORE.summary(), "traces": rows}

async def admin_model_usage(rt: Any, req: Request, hours: int = 24) -> dict[str, Any]:
    rt.require_admin_access(req)
    if not 1 <= hours <= 24 * 366:
        raise rt.HTTPException(status_code=400, detail="invalid_usage_window")
    return await rt.asyncio.to_thread(rt.model_usage.report, hours=hours)

async def admin_api_status(rt: Any, req: Request, group_id: int | None = None) -> dict[str, Any]:
    rt.require_admin_access(req)
    selected = rt.TARGET_GROUP_ID if group_id is None else group_id
    routes = rt.admin_api_routes(selected)
    observations = await rt.asyncio.to_thread(rt.model_usage.route_observations, [r["route_hash"] for r in routes])
    return {**rt.admin_view.build_api_status(routes, observations), "selected_group_id": selected}

async def admin_availability(rt: Any, req: Request, hours: int = 24) -> dict[str, Any]:
    rt.require_admin_access(req)
    if not 1 <= hours <= 24 * 366:
        raise rt.HTTPException(status_code=400, detail="invalid_availability_window")
    return await rt.asyncio.to_thread(rt.AVAILABILITY_STORE.report, hours=hours)

async def admin_reply_trace(rt: Any, req: Request, trace_id: str, group_id: int) -> dict[str, Any]:
    rt.require_admin_access(req)
    if not rt.group_access_enabled(group_id):
        raise rt.HTTPException(status_code=403, detail="group_not_allowed")
    if not rt.re.fullmatch(r"[a-f0-9]{20}", trace_id):
        raise rt.HTTPException(status_code=400, detail="invalid_trace_id")
    try:
        record = await rt.asyncio.to_thread(rt.REPLY_TRACE_STORE.read, group_id, trace_id)
    except Exception:
        raise rt.HTTPException(status_code=503, detail="reply_trace_unavailable") from None
    if not record["events"]:
        raise rt.HTTPException(status_code=404, detail="reply_trace_not_found")
    return {"ok": True, **record}

class AdminGroupRegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    group_id: int = Field(gt=0, lt=group_registration.MAX_GROUP_ID)

async def admin_register_group(rt: Any, 
    req: Request,
    payload: AdminGroupRegistrationRequest,
) -> dict[str, Any]:
    rt.require_admin_access(req)
    group_id = payload.group_id
    async with rt._admin_group_registration_lock:
        if group_id in rt.ALLOWED_GROUP_IDS:
            raise rt.HTTPException(status_code=409, detail="group_already_exists")
        worker = rt.asyncio.create_task(rt.asyncio.to_thread(
            rt.group_registration.register_group,
            group_id,
            group_config_dir=rt.GROUP_CONFIG_DIR,
            group_list_file=rt.GROUP_LIST_FILE,
        ))
        try:
            result = await rt.asyncio.shield(worker)
        except rt.asyncio.CancelledError:
            while not worker.done():
                try:
                    await rt.asyncio.shield(worker)
                except rt.asyncio.CancelledError:
                    continue
            try:
                result = worker.result()
            except rt.group_registration.GroupRegistrationError:
                result = None
            if result is not None:
                rt.ALLOWED_GROUP_IDS.add(group_id)
            raise
        except rt.group_registration.GroupRegistrationError:
            raise rt.HTTPException(status_code=503, detail="group_registration_failed") from None
        rt.ALLOWED_GROUP_IDS.add(group_id)
    return {
        "ok": True,
        "active": True,
        "persistent": result.persistent,
        "default_file_count": result.created_file_count,
        "requires_restart": False,
    }

class AdminMemoryAddRequest(BaseModel):
    group_id: int | None = None
    entry_type: str = "memory"
    text: str
    weight: float = 1.0

class AdminMemoryDeleteRequest(BaseModel):
    group_id: int | None = None
    entry_id: str
    mode: str = "disable"

class AdminMemoryStrengthenRequest(BaseModel):
    group_id: int | None = None
    entry_id: str
    amount: int = 1

class _StrictAdminModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(content_hidden=True)"

    def __str__(self) -> str:
        return self.__repr__()

class AdminHistoryRecoveryRequest(_StrictAdminModel):
    group_id: int
    after: str
    before: str
    max_pages: int = Field(default=20, ge=1, le=50)

async def admin_history_recover(rt: Any, req: Request, payload: AdminHistoryRecoveryRequest):
    rt.require_admin_access(req)
    if not rt.group_access_enabled(payload.group_id):
        raise rt.HTTPException(status_code=400, detail="invalid_group")
    if rt.telegram_adapter.is_telegram_group(payload.group_id):
        raise rt.HTTPException(status_code=409, detail="telegram_history_unavailable")
    try:
        rt.history_recovery.time_window(payload.after, payload.before)
    except (ValueError, TypeError, OverflowError):
        raise rt.HTTPException(status_code=400, detail="invalid_recovery_window") from None
    if not (rt.CHAT_ARCHIVE_CONFIG.enabled and "jsonl" in rt.CHAT_ARCHIVE_CONFIG.formats):
        raise rt.HTTPException(status_code=409, detail="jsonl_archive_required")
    if not rt.ONEBOT_REVERSE_WS_ENABLED or not rt.ONEBOT_REVERSE_WS.status()["connected"]:
        raise rt.HTTPException(status_code=503, detail="onebot_disconnected")
    group_id = payload.group_id
    if group_id in rt._history_recovery_groups:
        raise rt.HTTPException(status_code=409, detail="recovery_busy")
    rt._history_recovery_groups.add(group_id)
    try:
        async def call(action, params):
            return await rt.ONEBOT_REVERSE_WS.call(action, params, timeout=15)
        result = await rt.history_recovery.recover(rt.CHAT_ARCHIVE_SERVICE, call,
            group_id=group_id, bot_id=rt.bot_id_for_group(group_id), after=payload.after, before=payload.before,
            max_pages=payload.max_pages, excluded=lambda _mid: False)
        return {"ok": True, **result}
    finally:
        rt._history_recovery_groups.discard(group_id)
        rt.schedule_history_index(group_id)

class AdminPersonaReplaceRequest(_StrictAdminModel):
    group_id: int
    text: str = Field(min_length=1, max_length=4000)

class AdminPersonaResetRequest(_StrictAdminModel):
    group_id: int

for _phase9_model in (AdminPersonaReplaceRequest, AdminPersonaResetRequest):
    _phase9_model.model_rebuild()

def _admin_memory_group_id(rt: Any, group_id: int | None) -> int:
    gid = rt.admin_memory.group_id_or_default(group_id, target_group_id=rt.TARGET_GROUP_ID)
    if not rt.group_access_enabled(gid):
        raise rt.HTTPException(status_code=403, detail="group_not_allowed")
    return gid

def _raise_admin_memory_error(rt: Any, exc: Exception) -> None:
    if isinstance(exc, rt.HTTPException):
        raise exc
    if isinstance(exc, rt.admin_memory.AdminMemoryNotFound):
        raise rt.HTTPException(status_code=404, detail="entry not found") from exc
    if isinstance(exc, rt.admin_memory.AdminMemoryError):
        raise rt.HTTPException(status_code=400, detail=str(exc)) from exc
    raise rt.HTTPException(status_code=500, detail="admin memory operation failed") from exc

async def admin_memory_list(rt: Any, req: Request, group_id: int | None = None) -> dict[str, Any]:
    rt.require_admin_access(req)
    try:
        gid = rt._admin_memory_group_id(group_id)
        return rt.admin_memory.list_memory_entries(
            gid,
            group_config_dir=rt.GROUP_CONFIG_DIR,
        )
    except Exception as exc:
        rt._raise_admin_memory_error(exc)
        return {"ok": False}

async def admin_memory_add(rt: Any, req: Request, payload: AdminMemoryAddRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    try:
        gid = rt._admin_memory_group_id(payload.group_id)
        return rt.admin_memory.add_manual_entry(
            gid,
            entry_type=payload.entry_type,
            text=payload.text,
            weight=payload.weight,
            group_config_dir=rt.GROUP_CONFIG_DIR,
        )
    except Exception as exc:
        rt._raise_admin_memory_error(exc)
        return {"ok": False}

async def admin_memory_delete(rt: Any, req: Request, payload: AdminMemoryDeleteRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    try:
        gid = rt._admin_memory_group_id(payload.group_id)
        return rt.admin_memory.delete_or_disable_entry(
            gid,
            entry_id=payload.entry_id,
            mode=payload.mode,
            group_config_dir=rt.GROUP_CONFIG_DIR,
        )
    except Exception as exc:
        rt._raise_admin_memory_error(exc)
        return {"ok": False}

async def admin_memory_strengthen(rt: Any, req: Request, payload: AdminMemoryStrengthenRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    try:
        gid = rt._admin_memory_group_id(payload.group_id)
        return rt.admin_memory.strengthen_entry(
            gid,
            entry_id=payload.entry_id,
            amount=payload.amount,
            group_config_dir=rt.GROUP_CONFIG_DIR,
        )
    except Exception as exc:
        rt._raise_admin_memory_error(exc)
        return {"ok": False}

class AdminGroupModelRequest(_StrictAdminModel):
    group_id: int
    model_slot: str


class AdminGroupFeaturesRequest(_StrictAdminModel):
    group_id: int
    features: dict[str, bool] | None = None
    proactive_threshold: int | None = None


class AdminGroupActionRequest(_StrictAdminModel):
    group_id: int
    action: str


class AdminNoteUpdateRequest(_StrictAdminModel):
    group_id: int
    entry_id: str = Field(min_length=1, max_length=120)
    text: str = Field(min_length=1, max_length=1200)
    entry_type: str | None = None


class AdminPersonaControlRequest(_StrictAdminModel):
    group_id: int
    action: str
    text: str | None = Field(default=None, max_length=4000)


class AdminScheduleCancelRequest(_StrictAdminModel):
    group_id: int
    reminder_id: str = Field(min_length=1, max_length=64)


class AdminVoicePreviewRequest(_StrictAdminModel):
    mode: str
    text: str = Field(min_length=1, max_length=240)
    lang: str = "zh"


class AdminGraphEntityRequest(_StrictAdminModel):
    group_id: int
    action: str
    entity_id: str | None = None
    kind: str | None = None
    canonical_name: str | None = Field(default=None, max_length=60)
    summary: str | None = Field(default=None, max_length=1000)
    status: str | None = None
    alias: str | None = Field(default=None, max_length=160)
    alias_kind: str = "nickname"


class AdminGraphMergeRequest(_StrictAdminModel):
    group_id: int
    keep_id: str = Field(min_length=1, max_length=64)
    drop_id: str = Field(min_length=1, max_length=64)


class AdminGraphDistillRequest(_StrictAdminModel):
    group_id: int
    mode: str = "incremental"


async def admin_set_group_model(rt: Any, req: Request, payload: AdminGroupModelRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = int(payload.group_id)
    if not rt.group_access_enabled(gid):
        raise rt.HTTPException(status_code=403, detail="group_not_allowed")
    slot = str(payload.model_slot or "").strip()
    valid_ids = {s["id"] for s in available_model_slots(rt)}
    if slot not in valid_ids:
        raise rt.HTTPException(status_code=400, detail="invalid_model_slot")
    await rt.asyncio.to_thread(save_group_controls, rt, gid, model_slot=slot)
    return {"ok": True, "group_id": gid, "model_slot": slot, "model": rt.primary_model_for_group(gid)}


async def admin_set_group_features(rt: Any, req: Request, payload: AdminGroupFeaturesRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = int(payload.group_id)
    if not rt.group_access_enabled(gid):
        raise rt.HTTPException(status_code=403, detail="group_not_allowed")
    # Validate all inputs before mutating state
    if payload.features is not None:
        bad_keys = [k for k in payload.features if k not in _CONTROL_FEATURES]
        if bad_keys:
            raise rt.HTTPException(status_code=400, detail="invalid_feature_key")
    th: int | None = None
    if payload.proactive_threshold is not None:
        th = int(payload.proactive_threshold)
        if not 0 <= th <= 100:
            raise rt.HTTPException(status_code=400, detail="invalid_threshold")
    if payload.features is not None:
        await rt.asyncio.to_thread(save_group_controls, rt, gid, features=payload.features)
    if th is not None:
        await rt.asyncio.to_thread(rt.atmosphere_observer.save_group_threshold, rt.GROUP_CONFIG_DIR, gid, th)
    return {
        "ok": True,
        "group_id": gid,
        "features": _effective_group_features(rt, gid),
        "proactive_threshold": int(rt.atmosphere_observer.group_threshold(
            rt.GROUP_CONFIG_DIR, gid, rt.ATMOSPHERE_SETTINGS)),
    }


async def admin_group_action(rt: Any, req: Request, payload: AdminGroupActionRequest) -> dict[str, Any]:
    global _QQ_GROUP_NAMES_AT, _TG_GROUP_NAMES_AT
    rt.require_admin_access(req)
    gid = int(payload.group_id)
    action = str(payload.action or "").strip()
    if action == "clear_context":
        if not rt.group_access_enabled(gid):
            raise rt.HTTPException(status_code=403, detail="group_not_allowed")
        rt.recent_messages_for_group(gid).clear()
        if rt.CONTEXT_PERSIST_ENABLED:
            await rt.save_context_cache_async()
        return {"ok": True, "group_id": gid, "action": action}
    if action == "refresh_group_names":
        _QQ_GROUP_NAMES_AT = 0.0
        _TG_GROUP_NAMES_AT = 0.0
        return {"ok": True, "group_id": gid, "action": action}
    raise rt.HTTPException(status_code=400, detail="invalid_admin_action")


async def admin_notes_list(rt: Any, req: Request, group_id: int) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._admin_memory_group_id(group_id)
    path = Path(rt.GROUP_CONFIG_DIR) / str(gid) / "manual_memory.json"
    entries: list[dict[str, Any]] = []
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            raw_list = data.get("manual_entries") if isinstance(data, dict) else []
            if isinstance(raw_list, list):
                for item in raw_list:
                    if not isinstance(item, dict) or item.get("enabled") is False:
                        continue
                    entries.append({
                        "id": str(item.get("id") or ""),
                        "text": str(item.get("text") or ""),
                        "entry_type": str(item.get("entry_type") or "memory"),
                        "weight": float(item.get("weight") or 1.0),
                        "reinforcement": int(item.get("reinforcement") or 0),
                        "created_at": str(item.get("ts") or ""),
                    })
        except Exception:
            entries = []
    return {"ok": True, "group_id": gid, "entries": entries}


async def admin_notes_update(rt: Any, req: Request, payload: AdminNoteUpdateRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._admin_memory_group_id(payload.group_id)
    new_text = payload.text.strip()
    if not new_text:
        raise rt.HTTPException(status_code=400, detail="empty_note_text")
    path = Path(rt.GROUP_CONFIG_DIR) / str(gid) / "manual_memory.json"
    if not path.is_file():
        raise rt.HTTPException(status_code=404, detail="entry_not_found")
    def _update():
        lock = rt._admin_thread_lock(gid)
        with lock:
            if not path.is_file():
                return False
            data = json.loads(path.read_text(encoding="utf-8"))
            raw_list = data.get("manual_entries") if isinstance(data, dict) else None
            if not isinstance(raw_list, list):
                return False
            target_id = payload.entry_id.strip()
            for item in raw_list:
                if isinstance(item, dict) and str(item.get("id") or "") == target_id:
                    item["text"] = new_text
                    if payload.entry_type in {"memory", "fact", "preference", "rule"}:
                        item["entry_type"] = payload.entry_type
                    data["updated_at"] = rt.datetime.now().isoformat(timespec="seconds")
                    tmp = path.with_name(f".{path.name}.{rt.os.getpid()}.{id(payload)}.tmp")
                    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    tmp.replace(path)
                    return True
            return False
    updated = await rt.asyncio.to_thread(_update)
    if not updated:
        raise rt.HTTPException(status_code=404, detail="entry_not_found")
    return {"ok": True, "group_id": gid, "entry_id": payload.entry_id}


async def admin_control_persona_get(rt: Any, req: Request, group_id: int) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._admin_memory_group_id(group_id)
    path = Path(rt.GROUP_CONFIG_DIR) / str(gid) / "persona.md"
    text = ""
    if path.is_file():
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            text = ""
    return {"ok": True, "group_id": gid, "text": text, "exists": path.is_file(), "chars": len(text)}


async def admin_control_persona_post(rt: Any, req: Request, payload: AdminPersonaControlRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._phase9_group_id(payload.group_id)
    action = str(payload.action or "").strip()
    if action == "replace":
        text = str(payload.text or "").strip()
        if not text:
            raise rt.HTTPException(status_code=400, detail="empty_persona")
        status, outcome = await rt._run_phase9_operation(
            gid, lambda: rt.PERSONA_ADMIN_SERVICE.replace(gid, text))
        if status != "ok" or not outcome:
            raise rt.HTTPException(status_code=400, detail="persona_rejected")
        return {"ok": True, "group_id": gid, "action": "replace", "chars": len(text)}
    if action == "reset":
        status, outcome = await rt._run_phase9_operation(
            gid, lambda: rt.PERSONA_ADMIN_SERVICE.reset(gid))
        if status != "ok":
            raise rt.HTTPException(status_code=503, detail=f"admin_{status}")
        return {"ok": bool(outcome), "group_id": gid, "action": "reset"}
    raise rt.HTTPException(status_code=400, detail="invalid_persona_action")


async def admin_schedules_list(rt: Any, req: Request, group_id: int) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._admin_memory_group_id(group_id)
    sched = getattr(rt, "_scheduled_speech", None)
    if sched is None or not getattr(rt, "SCHEDULED_SPEECH_ENABLED", False):
        return {"ok": True, "enabled": False, "group_id": gid, "reminders": []}
    items = sched.list_reminders(gid)
    return {"ok": True, "enabled": True, "group_id": gid, "reminders": items}


async def admin_schedules_cancel(rt: Any, req: Request, payload: AdminScheduleCancelRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._admin_memory_group_id(payload.group_id)
    sched = getattr(rt, "_scheduled_speech", None)
    if sched is None:
        raise rt.HTTPException(status_code=503, detail="scheduler_unavailable")
    res = sched.cancel_reminder(gid, payload.reminder_id, requester_id=0, is_admin=True)
    if res.get("status") != "cancelled":
        raise rt.HTTPException(status_code=404, detail=res.get("status") or "not_found")
    return {"ok": True, "group_id": gid, "reminder_id": payload.reminder_id}


async def admin_voice_preview(rt: Any, req: Request, payload: AdminVoicePreviewRequest) -> Response:
    rt.require_admin_access(req)
    if not rt.VOICE_OUTPUT_SETTINGS.enabled:
        raise rt.HTTPException(status_code=503, detail="voice_disabled")
    mode = str(payload.mode or "").strip()
    text = payload.text.strip()
    if mode == "tts":
        lang = "ja" if payload.lang == "ja" else "zh"
        audio = await rt.VOICE_OUTPUT_CLIENT.synthesize(((lang, text),))
    elif mode == "sing":
        audio = await rt.VOICE_OUTPUT_CLIENT.sing(text)
    else:
        raise rt.HTTPException(status_code=400, detail="invalid_voice_mode")
    if audio.status != "ok" or not audio.data:
        code = 404 if audio.status == "not_found" else 503 if audio.status in {"busy", "unavailable", "timeout"} else 400
        raise rt.HTTPException(status_code=code, detail=f"voice_{audio.status}")
    return Response(content=audio.data, media_type="audio/wav")


async def admin_graph_get(rt: Any, req: Request, group_id: int) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._admin_memory_group_id(group_id)
    store = rt.memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, gid)
    exported = await rt.asyncio.to_thread(store.export_graph)
    return {"ok": True, "group_id": gid, **exported}


async def admin_graph_entity_action(rt: Any, req: Request, payload: AdminGraphEntityRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._admin_memory_group_id(payload.group_id)
    store = rt.memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, gid)
    act = str(payload.action or "").strip()
    if act == "upsert":
        if not (payload.canonical_name or "").strip():
            raise rt.HTTPException(status_code=400, detail="empty_name")
        aliases: list[tuple[str, str]] = []
        if (payload.alias or "").strip():
            for part in rt.re.split(r"[,，]+", payload.alias):
                item = part.strip()
                if not item:
                    continue
                kind = "qq_id" if item.lower().startswith("qq:") else payload.alias_kind
                aliases.append((item, kind))
        eid = await rt.asyncio.to_thread(
            store.upsert_entity,
            kind=str(payload.kind or "slang"),
            canonical_name=str(payload.canonical_name),
            summary=str(payload.summary or ""),
            aliases=aliases,
            confidence=1.0,
            status=str(payload.status or "locked"),
            source="manual",
        )
        return {"ok": True, "group_id": gid, "entity_id": eid}
    if act == "update":
        if not payload.entity_id:
            raise rt.HTTPException(status_code=400, detail="missing_entity_id")
        manual_conf = 1.0 if payload.status in {"confirmed", "locked"} else None
        ok = await rt.asyncio.to_thread(
            store.update_entity,
            payload.entity_id,
            canonical_name=payload.canonical_name,
            summary=payload.summary,
            status=payload.status,
            confidence=manual_conf,
            add_alias=payload.alias,
            alias_kind=payload.alias_kind,
        )
        if not ok:
            raise rt.HTTPException(status_code=404, detail="entity_not_found")
        return {"ok": True, "group_id": gid, "entity_id": payload.entity_id}
    if act == "delete":
        if not payload.entity_id:
            raise rt.HTTPException(status_code=400, detail="missing_entity_id")
        ok = await rt.asyncio.to_thread(store.delete_entity, payload.entity_id)
        if not ok:
            raise rt.HTTPException(status_code=404, detail="entity_not_found")
        return {"ok": True, "group_id": gid, "entity_id": payload.entity_id}
    if act == "style":
        locked = True if payload.status == "locked" else False if payload.status == "confirmed" else None
        saved = await rt.asyncio.to_thread(
            store.set_style_profile,
            str(payload.summary or ""),
            locked=locked,
            model="manual",
        )
        return {"ok": True, "group_id": gid, "style": saved}
    raise rt.HTTPException(status_code=400, detail="invalid_graph_action")


async def admin_graph_merge(rt: Any, req: Request, payload: AdminGraphMergeRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._admin_memory_group_id(payload.group_id)
    store = rt.memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, gid)
    ok = await rt.asyncio.to_thread(store.merge_entities, payload.keep_id, payload.drop_id, allow_locked=True)
    if not ok:
        raise rt.HTTPException(status_code=404, detail="merge_failed")
    return {"ok": True, "group_id": gid, "keep_id": payload.keep_id, "drop_id": payload.drop_id}


async def admin_graph_distill(rt: Any, req: Request, payload: AdminGraphDistillRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._admin_memory_group_id(payload.group_id)
    mode = str(payload.mode or "incremental").strip()
    if mode == "incremental":
        return await rt.memory_distiller.distill_incremental(rt, gid, force=True, limit=100)
    if mode == "nightly":
        return await rt.memory_distiller.run_nightly_review(rt, gid)
    if mode == "style":
        return await rt.memory_distiller.distill_group_style(rt, gid, force=True)
    if mode == "backfill":
        return await rt.memory_distiller.backfill_history(rt, gid)
    raise rt.HTTPException(status_code=400, detail="invalid_distill_mode")


async def admin_persona_summary(rt: Any, req: Request, group_id: int) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._phase9_group_id(group_id)
    status, summary = await rt._run_phase9_operation(
        gid, lambda: rt.PERSONA_ADMIN_SERVICE.summary(gid),
    )
    if status != "ok" or type(summary) is not rt.persona_service.PersonaSummary:
        raise rt.HTTPException(status_code=503, detail=f"admin_{status}")
    return {"ok": True, **summary.to_public()}

async def admin_persona_replace(rt: Any, req: Request, payload: AdminPersonaReplaceRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._phase9_group_id(payload.group_id)
    def replace_persona():
        changed = rt.PERSONA_ADMIN_SERVICE.replace(gid, payload.text)
        return changed, rt.PERSONA_ADMIN_SERVICE.summary(gid)

    status, outcome = await rt._run_phase9_operation(gid, replace_persona)
    if status != "ok":
        raise rt.HTTPException(status_code=503, detail=f"admin_{status}")
    if type(outcome) is not tuple or len(outcome) != 2 or type(outcome[1]) is not rt.persona_service.PersonaSummary:
        raise rt.HTTPException(status_code=503, detail="admin_error")
    changed, summary = outcome
    if not changed:
        raise rt.HTTPException(status_code=400, detail="persona_rejected")
    return {"ok": True, "action": "persona_replace", "result": "success", **summary.to_public()}

async def admin_persona_reset(rt: Any, req: Request, payload: AdminPersonaResetRequest) -> dict[str, Any]:
    rt.require_admin_access(req)
    gid = rt._phase9_group_id(payload.group_id)
    def reset_persona():
        changed = rt.PERSONA_ADMIN_SERVICE.reset(gid)
        return changed, rt.PERSONA_ADMIN_SERVICE.summary(gid)

    status, outcome = await rt._run_phase9_operation(gid, reset_persona)
    if status != "ok":
        raise rt.HTTPException(status_code=503, detail=f"admin_{status}")
    if type(outcome) is not tuple or len(outcome) != 2 or type(outcome[1]) is not rt.persona_service.PersonaSummary:
        raise rt.HTTPException(status_code=503, detail="admin_error")
    changed, summary = outcome
    return {"ok": bool(changed), "action": "persona_reset", "result": "success" if changed else "error", **summary.to_public()}

async def health(rt: Any, req: Request) -> dict[str, Any]:
    detailed = bool(rt.BRIDGE_INBOUND_TOKEN) and rt.app_helpers.request_is_authorized(req.headers, rt.BRIDGE_INBOUND_TOKEN)
    result = rt.app_helpers.health_response(
        target_group_id=rt.TARGET_GROUP_ID,
        allowed_group_ids=rt.ALLOWED_GROUP_IDS,
        bot_qq=rt.BOT_QQ,
        onebot_http_url=rt.ONEBOT_HTTP_URL,
        detailed=detailed,
    )
    if detailed:
        result["telegram"] = rt.TELEGRAM_RUNTIME.status()
        result["draw"] = rt.draw_status()
        result["fun_commands"] = rt.fun_status()
    return result

async def prometheus_metrics(rt: Any) -> PlainTextResponse:
    if not rt.PROMETHEUS_ENABLED:
        raise rt.HTTPException(status_code=404, detail="metrics disabled")
    return rt.PlainTextResponse(rt.metrics.generate_latest(), media_type=rt.metrics.CONTENT_TYPE)
