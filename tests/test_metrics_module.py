import asyncio
import importlib.util
from pathlib import Path

import pytest
from fastapi import HTTPException

from qq_hermes_bridge import metrics

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test_metrics", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def setup_function():
    metrics.reset()
    metrics.configure(enabled=True, include_group_id_label=False)


def test_metrics_export_prometheus_text_and_omit_group_id_by_default():
    metrics.observe_runtime_stat("route_decision", {"route": "direct", "group_id": 975688631, "queued": True})
    metrics.observe_runtime_stat("direct_reply_result", {"ok": True, "replied": True, "e2e_ms": 2500, "group_id": 975688631})
    metrics.record_queue_size(975688631, "direct", 2)

    rendered = metrics.generate_latest()

    assert "# TYPE qq_hermes_messages_total counter" in rendered
    assert 'qq_hermes_messages_total{result="queued",route="direct"} 1' in rendered
    assert 'qq_hermes_replies_total{status="sent",type="direct"} 1' in rendered
    assert "qq_hermes_reply_duration_seconds_bucket" in rendered
    assert 'qq_hermes_queue_size{type="direct"} 2' in rendered
    assert "group_id" not in rendered


def test_background_fact_metrics_are_low_cardinality_and_content_safe():
    metrics.observe_runtime_stat(
        "background_fact_candidate",
        {"status": "queued", "group_id": 101, "message": "PRIVATE"},
    )
    metrics.observe_runtime_stat(
        "background_fact_learning",
        {"status": "stored", "duration_ms": 250, "model_output": "PRIVATE"},
    )
    metrics.observe_runtime_stat(
        "background_fact_retrieval",
        {"route": "direct", "status": "selected", "duration_ms": 2, "query": "PRIVATE"},
    )
    rendered = metrics.generate_latest()

    assert 'qq_hermes_background_fact_candidates_total{status="queued"} 1' in rendered
    assert 'qq_hermes_background_fact_learning_total{status="stored"} 1' in rendered
    assert 'qq_hermes_background_fact_learning_duration_seconds_count{status="stored"} 1' in rendered
    assert 'qq_hermes_background_fact_retrieval_total{route="direct",status="selected"} 1' in rendered
    assert 'qq_hermes_background_fact_retrieval_duration_seconds_count{route="direct",status="selected"} 1' in rendered
    assert "PRIVATE" not in rendered
    assert "101" not in rendered


def test_metrics_include_group_id_only_when_enabled():
    metrics.configure(enabled=True, include_group_id_label=True)

    metrics.observe_runtime_stat("route_decision", {"route": "ignored", "group_id": 12345, "reason": "not_at_me"})

    rendered = metrics.generate_latest()

    assert 'group_id="12345"' in rendered
    assert 'result="not_at_me"' in rendered


def test_group_and_user_style_learning_metrics_are_independent_and_content_safe():
    metrics.record_style_learning("stored", "observe")
    first = metrics.generate_latest()
    assert 'qq_hermes_style_learning_events_total{mode="observe",status="stored"} 1' in first
    assert "qq_hermes_user_style_learning_events_total" not in first

    metrics.record_user_style_learning("queued", "inject")
    rendered = metrics.generate_latest()
    assert 'qq_hermes_style_learning_events_total{mode="observe",status="stored"} 1' in rendered
    assert 'qq_hermes_user_style_learning_events_total{mode="inject",status="queued"} 1' in rendered


def test_feedback_learning_metrics_are_fixed_and_content_safe():
    metrics.record_feedback_learning("applied", "apply", "preference_rejection")
    metrics.set_feedback_learning_summary(pending=2, expired=3, dropped=4, tasks=1)
    metrics.record_feedback_repair_bucket("repeated")
    metrics.record_feedback_learning("PRIVATE STATUS", "https://private.example", "PRIVATE SIGNAL")
    rendered = metrics.generate_latest()
    assert 'qq_hermes_feedback_learning_events_total{mode="apply",signal="preference_rejection",status="applied"} 1' in rendered
    assert "PRIVATE" not in rendered
    assert "private.example" not in rendered
    assert "qq_hermes_feedback_learning_pending 2" in rendered
    assert "qq_hermes_feedback_learning_expired_total 3" in rendered
    assert 'qq_hermes_feedback_learning_repair_streak_bucket{status="repeated"} 1' in rendered
    assert "nickname" not in rendered and "speaker_key" not in rendered


def test_session_rhythm_metrics_are_fixed_aggregate_bands_without_identifiers_or_content():
    metrics.record_session_rhythm("observed")
    metrics.set_session_rhythm_summary(
        enabled=True,
        state={
            "active": True,
            "tempo": "rapid",
            "participation": "crowded",
            "message_length": "short",
            "expressiveness": "high",
            "topic_heat": "hot",
            "emotional_temperature": "warm",
            "freshness": "fresh",
            "confidence": "high",
            "observation_count_bucket": "9+",
            "serious_sensitive_clamp": False,
            "recent_bot_participation": True,
            "private_topic": "must-not-render",
        },
        tracker={
            "group_state_count": 3,
            "expired_count": 2,
            "topic_reset_count": 1,
            "capacity_eviction_count": 0,
            "invalid_clock_count": 0,
            "group_id": 975688631,
        },
    )
    rendered = metrics.generate_latest()
    assert 'qq_hermes_session_rhythm_events_total{status="observed"} 1' in rendered
    assert "qq_hermes_session_rhythm_enabled 1" in rendered
    assert "qq_hermes_session_rhythm_group_state_count 3" in rendered
    assert 'qq_hermes_session_rhythm_state{status="rapid",type="tempo"} 1' in rendered
    assert 'qq_hermes_session_rhythm_state{status="9_plus",type="observation_count"} 1' in rendered
    assert "session_rhythm_capacity_eviction_count" not in rendered
    assert "session_rhythm_invalid_clock_count" not in rendered
    assert "975688631" not in rendered
    assert "must-not-render" not in rendered
    assert "private_topic" not in rendered


def test_metrics_expose_latency_breakdowns_with_safe_labels():
    metrics.observe_runtime_stat(
        "direct_reply_result",
        {"ok": True, "replied": True, "e2e_ms": 2500, "queue_wait_ms": 125, "group_id": 975688631},
    )
    metrics.observe_runtime_stat(
        "model_call",
        {"ok": True, "duration_ms": 1500, "transport": "http", "phase": "primary", "purpose": "direct_reply"},
    )
    metrics.observe_runtime_stat(
        "model_call",
        {"ok": False, "duration_ms": 3000, "transport": "http", "phase": "fallback", "error": "timeout"},
    )
    metrics.observe_runtime_stat("prompt_rendered", {"kind": "direct", "char_count": 2345, "truncated_count": 2})
    metrics.observe_runtime_stat(
        "ocr_route_result",
        {"route": "direct", "duration_ms": 4000, "enabled": True, "ok_count": 1, "error_count": 0, "skipped_count": 0},
    )

    rendered = metrics.generate_latest()

    assert "qq_hermes_queue_wait_seconds_bucket" in rendered
    assert 'qq_hermes_reply_duration_seconds_count{status="sent",type="direct"} 1' in rendered
    assert 'qq_hermes_queue_wait_seconds_count{type="direct"} 1' in rendered
    assert 'qq_hermes_model_call_duration_seconds_count{status="ok",type="http_primary"} 1' in rendered
    assert 'qq_hermes_model_call_duration_seconds_count{status="timeout",type="http_fallback"} 1' in rendered
    assert 'qq_hermes_prompt_chars_count{type="direct"} 1' in rendered
    assert 'qq_hermes_prompt_truncated_sections_count{type="direct"} 1' in rendered
    assert 'qq_hermes_ocr_duration_seconds_count{status="ok",type="route_direct"} 1' in rendered
    assert "975688631" not in rendered


def test_metrics_expose_send_ocr_deadline_and_skip_breakdowns_safely():
    metrics.observe_runtime_stat(
        "send_group_msg_rate_limited",
        {"ok": True, "duration_ms": 240, "rate_limit_wait_ms": 120, "group_id": 975688631, "output_len": 20},
    )
    metrics.observe_runtime_stat(
        "send_group_msg_rate_limited",
        {"ok": True, "duration_ms": 0, "rate_limit_wait_ms": 0, "suppressed_duplicate": True, "output_len": 20},
    )
    metrics.observe_runtime_stat(
        "ocr_direct_prompt_wait",
        {"wait_ms": 1201, "timeout_ms": 1200, "status": "timeout", "included": False, "pending": True},
    )
    metrics.observe_runtime_stat(
        "proactive_reply_result",
        {"ok": True, "skipped": True, "ignored": "direct_pending", "queue_wait_ms": 40, "generation_ms": 0},
    )
    metrics.observe_runtime_stat(
        "direct_reply_result",
        {"ok": True, "ignored": "duplicate_outbound", "suppressed_duplicate": True, "prompt_build_ms": 12, "generation_ms": 34},
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_sends_total{status="ok"} 1' in rendered
    assert 'qq_hermes_sends_total{status="duplicate_suppressed"} 1' in rendered
    assert 'qq_hermes_send_duration_seconds_count{status="ok"} 1' in rendered
    assert 'qq_hermes_send_rate_limit_wait_seconds_count{status="ok"} 1' in rendered
    assert 'qq_hermes_ocr_direct_prompt_waits_total{status="timeout"} 1' in rendered
    assert 'qq_hermes_ocr_direct_prompt_wait_seconds_count{status="timeout"} 1' in rendered
    assert 'qq_hermes_ocr_direct_prompt_timeout_seconds_count{status="timeout"} 1' in rendered
    assert 'qq_hermes_replies_total{status="direct_pending",type="proactive"} 1' in rendered
    assert 'qq_hermes_proactive_skips_total{status="direct_pending"} 1' in rendered
    assert 'qq_hermes_direct_coalesced_total{status="duplicate_suppressed"} 1' in rendered
    assert 'qq_hermes_reply_stage_duration_seconds_count{component="prompt_build",status="duplicate_suppressed",type="direct"} 1' in rendered
    assert "975688631" not in rendered
    assert "output_len" not in rendered
    assert "message" not in rendered


def test_metrics_expose_queue_coalescing_events_safely():
    metrics.observe_runtime_stat(
        "queue_event",
        {
            "kind": "direct",
            "queued": True,
            "coalesced": True,
            "merged_count": 1,
            "coalesced_count": 2,
            "coalesce_window_ms": 500,
            "direct_queue_size": 1,
            "proactive_queue_size": 0,
            "group_id": 975688631,
            "message": "SECRET_CHAT_TEXT",
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_queue_events_total{status="coalesced",type="direct"} 1' in rendered
    assert 'qq_hermes_queue_size{type="direct"} 1' in rendered
    assert "group_id" not in rendered
    assert "SECRET_CHAT_TEXT" not in rendered
    assert "message" not in rendered


def test_metrics_expose_web_search_outcomes_without_query_or_url_labels():
    metrics.observe_runtime_stat(
        "web_search_result",
        {
            "status": "failed",
            "error_type": "timeout",
            "duration_ms": 8001,
            "group_id": 975688631,
            "query": "SECRET SEARCH QUERY",
            "url": "https://secret.example/path",
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_web_searches_total{operation="unknown",status="failed"} 1' in rendered
    assert 'qq_hermes_web_search_duration_seconds_count{operation="unknown",status="failed"} 1' in rendered
    assert 'qq_hermes_errors_total{component="search",error_type="timeout"} 1' in rendered
    assert "SECRET SEARCH QUERY" not in rendered
    assert "secret.example" not in rendered
    assert "group_id" not in rendered


def test_read_url_errors_are_separate_from_search_errors():
    metrics.observe_runtime_stat("web_search_result", {
        "operation": "read_url", "status": "failed", "error_type": "unsafe_address", "duration_ms": 1})
    rendered = metrics.generate_latest()
    assert 'qq_hermes_web_searches_total{operation="read_url",status="failed"} 1' in rendered
    assert 'component="page_fetch",error_type="unsafe_address"' in rendered
    assert 'component="search"' not in rendered


def test_metrics_allow_only_fixed_search_error_types():
    metrics.observe_runtime_stat(
        "web_search_result",
        {"status": "failed", "error_type": "authentication_required", "duration_ms": 5},
    )
    metrics.observe_runtime_stat(
        "web_search_result",
        {"status": "failed", "error_type": "synthetic-high-cardinality-value", "duration_ms": 5},
    )

    rendered = metrics.generate_latest()

    assert 'error_type="authentication_required"' in rendered
    assert 'error_type="search_failed"' in rendered
    assert "synthetic-high-cardinality-value" not in rendered


def test_metrics_expose_fixed_search_stage_stop_and_local_credit_attempts_only():
    metrics.observe_runtime_stat(
        "web_search_stage",
        {
            "stage": "primary", "outcome": "ok", "attempt_count": 3,
            "provider": "PRIVATE_PROVIDER", "query": "PRIVATE QUERY",
        },
    )
    metrics.observe_runtime_stat(
        "web_search_orchestration",
        {
            "orchestrator_mode": "v2", "orchestrator_status": "selected_v2",
            "stop_reason": "sufficient", "basic_credit_equivalent_attempts": 3,
            "url": "https://private.example/item", "key": "PRIVATE_KEY",
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_web_search_stage_attempts_total{outcome="ok",stage="primary"} 3' in rendered
    assert 'qq_hermes_web_search_stops_total{orchestrator_mode="v2",orchestrator_status="selected_v2",stop_reason="sufficient"} 1' in rendered
    assert "qq_hermes_web_search_basic_credit_equivalent_attempts_total 3" in rendered
    assert "PRIVATE" not in rendered
    assert "private.example" not in rendered


def test_metrics_allow_fixed_v2_readiness_state():
    metrics.observe_runtime_stat(
        "web_search_orchestration",
        {
            "orchestrator_mode": "v2", "orchestrator_status": "selected_v2",
            "stop_reason": "sufficient", "basic_credit_equivalent_attempts": 1,
        },
    )
    rendered = metrics.generate_latest()
    assert 'orchestrator_mode="v2"' in rendered
    assert 'orchestrator_status="selected_v2"' in rendered


def test_metrics_reject_unapproved_search_stage_and_stop_values():
    metrics.observe_runtime_stat(
        "web_search_stage",
        {"stage": "private-provider", "outcome": "private-outcome", "attempt_count": 1},
    )
    metrics.observe_runtime_stat(
        "web_search_orchestration",
        {
            "orchestrator_mode": "v9", "orchestrator_status": "private-selector",
            "stop_reason": "private-stop", "basic_credit_equivalent_attempts": 0,
        },
    )

    rendered = metrics.generate_latest()

    assert 'stage="unknown"' in rendered
    assert 'outcome="unknown"' in rendered
    assert 'stop_reason="unknown"' in rendered
    assert "private-provider" not in rendered
    assert "private-selector" not in rendered


def test_metrics_expose_only_low_cardinality_search_reply_quality():
    metrics.observe_runtime_stat(
        "web_search_reply_quality",
        {
            "route": "direct",
            "assessment_status": "sufficient",
            "followup_attempted": True,
            "page_fetched": True,
            "source_count_bucket": "3-5",
            "trace_mode": "requested",
            "trace_attached": True,
            "artifact_stripped": True,
            "false_refusal_proxy": True,
            "query": "PRIVATE QUERY",
            "url": "https://private.example/item",
            "provider": "private-topology",
            "score": 0.987654,
        },
    )

    rendered = metrics.generate_latest()

    assert "qq_hermes_web_search_reply_quality_total" in rendered
    assert 'route="direct"' in rendered
    assert 'assessment="sufficient"' in rendered
    assert 'trace_mode="requested"' in rendered
    assert 'trace_attached="yes"' in rendered
    assert 'artifact_stripped="yes"' in rendered
    assert 'false_refusal="yes"' in rendered
    assert "PRIVATE QUERY" not in rendered
    assert "private.example" not in rendered
    assert "private-topology" not in rendered
    assert "0.987654" not in rendered


def test_search_reply_quality_metric_normalizes_unknown_enum_and_non_boolean_values():
    metrics.observe_runtime_stat(
        "web_search_reply_quality",
        {
            "assessment_status": "custom-topology-label",
            "followup_attempted": "yes",
            "page_fetched": 1,
            "source_count_bucket": "734",
            "trace_mode": "private-provider-route",
            "trace_attached": "true",
            "artifact_stripped": object(),
        },
    )

    rendered = metrics.generate_latest()

    assert 'assessment="unknown"' in rendered
    assert 'route="unknown"' in rendered
    assert 'source_count="unknown"' in rendered
    assert 'trace_mode="none"' in rendered
    assert 'followup="no"' in rendered
    assert 'page_fetched="no"' in rendered
    assert 'trace_attached="no"' in rendered
    assert "custom-topology-label" not in rendered
    assert "private-provider-route" not in rendered


def test_metrics_preserve_proactive_search_skip_reasons():
    metrics.observe_runtime_stat(
        "proactive_reply_result",
        {
            "ok": True,
            "skipped": True,
            "ignored": "proactive_search_failed",
            "search_ms": 120,
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_replies_total{status="proactive_search_failed",type="proactive"} 1' in rendered
    assert 'qq_hermes_proactive_skips_total{status="proactive_search_failed"} 1' in rendered
    assert 'component="search",status="proactive_search_failed",type="proactive"' in rendered

def test_metrics_drop_unsafe_or_high_cardinality_labels_and_values():
    metrics._registry.counter(  # noqa: SLF001 - focused safety regression for the lightweight exporter
        "messages_total",
        "Message routing decisions by route and result.",
        1,
        route="direct",
        result="queued",
        user_hash="abc123",
        token="secret-token",
        url="https://secret.example/path",
    )
    metrics._registry.counter(  # noqa: SLF001
        "errors_total",
        "Errors observed by bridge component.",
        1,
        component="onebot",
        error_type="https://secret.example/path?token=abc",
    )

    rendered = metrics.generate_latest()

    assert "abc123" not in rendered
    assert "secret-token" not in rendered
    assert "secret.example" not in rendered
    assert "token" not in rendered
    assert 'error_type="unknown"' in rendered


def test_bridge_metrics_endpoint_returns_plaintext():
    bridge = load_bridge_module()
    bridge.metrics.reset()
    bridge.metrics.configure(enabled=True, include_group_id_label=False)
    bridge.PROMETHEUS_ENABLED = True
    bridge.runtime_route_decision("direct", group_id=975688631, queued=True)

    response = asyncio.run(bridge.prometheus_metrics())
    body = response.body.decode("utf-8")

    assert response.media_type.startswith("text/plain")
    assert "qq_hermes_messages_total" in body
    assert "group_id" not in body


def test_bridge_metrics_endpoint_can_be_disabled():
    bridge = load_bridge_module()
    bridge.PROMETHEUS_ENABLED = False

    with pytest.raises(HTTPException) as exc:
        asyncio.run(bridge.prometheus_metrics())

    assert exc.value.status_code == 404


def test_naturalness_metrics_expose_only_fixed_reason_action_and_repair_bucket():
    metrics.observe_runtime_stat(
        "naturalness_guard",
        {
            "reason": "report_framing",
            "action": "retry",
            "stage": "first",
            "acceptable": False,
            "repair_rate_bucket": "low",
            "prompt": "PRIVATE PROMPT",
            "reply": "PRIVATE REPLY",
        },
    )
    rendered = metrics.generate_latest()
    assert "qq_hermes_naturalness_guard_total" in rendered
    assert 'reason="report_framing"' in rendered
    assert 'action="retry"' in rendered
    assert 'stage="first"' in rendered
    assert 'qq_hermes_naturalness_repair_rate_bucket{status="low"} 1' in rendered
    assert "PRIVATE" not in rendered


def test_metrics_expose_content_safe_ocr_scheduler_admission_and_drop_breakdowns():
    metrics.observe_runtime_stat(
        "ocr_scheduler_wait",
        {
            "stage": "provider",
            "route": "direct",
            "status": "admitted",
            "queue_wait_ms": 12,
            "url": "https://private.example/image",
            "ocr_text": "PRIVATE OCR",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_scheduler_task",
        {"route": "background", "status": "queue_full", "pending_count": 32, "pending_limit": 32},
    )
    metrics.observe_runtime_stat(
        "ocr_scheduler_context_update",
        {"route": "background", "status": "stale", "result_age_ms": 46000},
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_scheduler_events_total{route="direct",stage="provider",status="admitted"} 1' in rendered
    assert 'qq_hermes_ocr_scheduler_events_total{route="background",stage="task",status="queue_full"} 1' in rendered
    assert 'qq_hermes_ocr_scheduler_events_total{route="background",stage="context_update",status="stale"} 1' in rendered
    assert 'qq_hermes_ocr_scheduler_queue_wait_seconds_count{route="direct",stage="provider",status="admitted"} 1' in rendered
    assert 'qq_hermes_ocr_scheduler_pending_tasks_count{route="background",status="queue_full"} 1' in rendered
    assert 'qq_hermes_ocr_scheduler_context_result_age_seconds_count{route="background",status="stale"} 1' in rendered
    assert "PRIVATE OCR" not in rendered
    assert "private.example" not in rendered


def test_metrics_normalize_unapproved_ocr_scheduler_labels():
    metrics.observe_runtime_stat(
        "ocr_scheduler_wait",
        {"stage": "private-stage", "route": "private-route", "status": "private-status", "queue_wait_ms": 1},
    )

    rendered = metrics.generate_latest()

    assert 'route="unknown"' in rendered
    assert 'stage="unknown"' in rendered
    assert 'status="unknown"' in rendered
    assert "private-stage" not in rendered
    assert "private-route" not in rendered


def test_metrics_expose_bounded_ocr_preprocess_and_content_cache_aggregates():
    metrics.observe_runtime_stat(
        "ocr_preprocess_result",
        {
            "route": "direct",
            "status": "ok",
            "error_type": "none",
            "duration_ms": 125,
            "source_bytes_bucket": "8-16m",
            "output_bytes_bucket": "256k-1m",
            "source_pixels_bucket": "8-24mp",
            "output_pixels_bucket": "4-8mp",
            "dimension_bucket": "4-8k",
            "frame_count_bucket": "2-4",
            "media_kind": "png",
            "animated": True,
            "resized": True,
            "reencoded": True,
            "content_sha256": "PRIVATE_HASH",
            "ocr_text": "PRIVATE OCR",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_cache_event",
        {
            "cache_level": "source_content",
            "route": "background",
            "status": "hit",
            "cache_size": 12,
            "duration_ms": 2,
            "hash": "PRIVATE_HASH",
            "url": "https://private.example/image",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_scheduler_wait",
        {
            "stage": "preprocess",
            "route": "direct",
            "status": "admitted",
            "queue_wait_ms": 3,
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_preprocess_events_total{error_type="none",route="direct",status="ok"} 1' in rendered
    assert 'qq_hermes_ocr_preprocess_duration_seconds_count{route="direct",status="ok"} 1' in rendered
    assert 'qq_hermes_ocr_preprocess_buckets_total{status="8-16m",type="source_bytes"} 1' in rendered
    assert 'qq_hermes_ocr_cache_events_total{route="background",status="hit",type="source_content"} 1' in rendered
    assert 'qq_hermes_ocr_cache_entries{type="source_content"} 12' in rendered
    assert 'qq_hermes_ocr_scheduler_events_total{route="direct",stage="preprocess",status="admitted"} 1' in rendered
    assert "PRIVATE_HASH" not in rendered
    assert "PRIVATE OCR" not in rendered
    assert "private.example" not in rendered


def test_metrics_expose_content_safe_local_ocr_and_semantic_continuations():
    metrics.observe_runtime_stat(
        "ocr_local_result",
        {
            "route": "direct",
            "status": "ok",
            "error_type": "none",
            "duration_ms": 125,
            "line_count_bucket": "2-4",
            "result_len_bucket": "41-120",
            "confidence_bucket": "high",
            "prewarmed": True,
            "ocr_text": "PRIVATE OCR",
            "image_hash": "PRIVATE_HASH",
            "endpoint": "https://private.example",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_local_direct_result",
        {
            "status": "included",
            "inclusion_source": "local",
            "local_limit": 1,
            "result_count": 1,
            "semantic_continuation": True,
            "semantic_overlapped": True,
            "message_id": "PRIVATE_MESSAGE",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_semantic_continuation",
        {
            "status": "completed",
            "pending_count": 2,
            "pending_limit": 16,
            "result_count": 2,
            "ok_count": 1,
            "duration_ms": 3100,
            "result_age_ms": 3300,
            "updated": True,
            "provider": "PRIVATE_PROVIDER",
            "result_text": "PRIVATE RESULT",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_scheduler_wait",
        {
            "stage": "local",
            "route": "direct",
            "status": "admitted",
            "queue_wait_ms": 4,
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_local_events_total{error_type="none",route="direct",status="ok"} 1' in rendered
    assert 'qq_hermes_ocr_local_duration_seconds_count{route="direct",status="ok"} 1' in rendered
    assert 'qq_hermes_ocr_local_buckets_total{status="2-4",type="lines"} 1' in rendered
    assert 'qq_hermes_ocr_local_buckets_total{status="41-120",type="result_chars"} 1' in rendered
    assert 'qq_hermes_ocr_local_buckets_total{status="high",type="confidence"} 1' in rendered
    assert 'qq_hermes_ocr_local_direct_inclusions_total{inclusion_source="local",status="included"} 1' in rendered
    assert 'qq_hermes_ocr_local_direct_semantic_continuations_total{status="scheduled"} 1' in rendered
    assert 'qq_hermes_ocr_local_direct_semantic_overlap_total{status="true"} 1' in rendered
    assert 'qq_hermes_ocr_semantic_continuations_total{status="completed"} 1' in rendered
    assert 'qq_hermes_ocr_semantic_continuation_pending_tasks_count{status="completed"} 1' in rendered
    assert 'qq_hermes_ocr_semantic_continuation_duration_seconds_count{status="completed"} 1' in rendered
    assert 'qq_hermes_ocr_semantic_continuation_updates_total{status="true"} 1' in rendered
    assert 'qq_hermes_ocr_scheduler_events_total{route="direct",stage="local",status="admitted"} 1' in rendered
    assert "PRIVATE" not in rendered
    assert "private.example" not in rendered


def test_metrics_normalize_unapproved_local_ocr_values():
    metrics.observe_runtime_stat(
        "ocr_local_result",
        {
            "route": "private-route",
            "status": "private-status",
            "error_type": "private-error",
            "line_count_bucket": "private-lines",
            "result_len_bucket": "private-result",
            "confidence_bucket": "private-confidence",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_local_direct_result",
        {
            "status": "private-status",
            "inclusion_source": "private-source",
            "semantic_overlapped": "yes",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_semantic_continuation",
        {"status": "private-continuation"},
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_local_events_total{error_type="unknown",route="unknown",status="unknown"} 1' in rendered
    assert 'qq_hermes_ocr_local_direct_inclusions_total{inclusion_source="unknown",status="unknown"} 1' in rendered
    assert 'qq_hermes_ocr_local_direct_semantic_overlap_total{status="false"} 1' in rendered
    assert 'qq_hermes_ocr_semantic_continuations_total{status="unknown"} 1' in rendered
    assert "private-route" not in rendered
    assert "private-source" not in rendered
    assert "private-continuation" not in rendered


def test_metrics_expose_local_empty_stage_shadow_without_content():
    metrics.observe_runtime_stat(
        "ocr_local_empty_stage_shadow",
        {
            "route": "background",
            "stage": "recognizer_empty",
            "diagnostic_available": True,
            "production_result_unchanged": True,
            "ocr_text": "PRIVATE OCR",
            "group_id": 975688631,
        },
    )
    metrics.observe_runtime_stat(
        "ocr_local_empty_stage_shadow",
        {
            "route": "PRIVATE",
            "stage": "PRIVATE",
            "diagnostic_available": "yes",
        },
    )

    rendered = metrics.generate_latest()

    assert (
        'qq_hermes_ocr_local_empty_stage_shadow_events_total'
        '{route="background",stage="recognizer_empty",status="available"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_local_empty_stage_shadow_events_total'
        '{route="unknown",stage="unknown",status="unavailable"} 1'
        in rendered
    )
    assert "PRIVATE" not in rendered
    assert "975688631" not in rendered


def test_metrics_expose_content_safe_semantic_skip_shadow_aggregates():
    metrics.observe_runtime_stat(
        "ocr_semantic_skip_shadow",
        {
            "status": "candidate",
            "decision": "eligible",
            "reason": "eligible",
            "request_class": "text_only",
            "local_char_bucket": "12-40",
            "local_line_bucket": "2-4",
            "local_confidence_bucket": "high",
            "semantic_status": "pending",
            "comparison": "pending",
            "description_present": False,
            "duration_ms": 0,
            "request_text": "PRIVATE REQUEST",
            "local_text": "PRIVATE LOCAL",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_semantic_skip_shadow",
        {
            "status": "completed",
            "decision": "eligible",
            "reason": "eligible",
            "request_class": "text_only",
            "local_char_bucket": "12-40",
            "local_line_bucket": "2-4",
            "local_confidence_bucket": "high",
            "semantic_status": "ok",
            "comparison": "high",
            "description_present": True,
            "duration_ms": 3200,
            "semantic_text": "PRIVATE SEMANTIC",
            "endpoint": "https://private.example",
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_semantic_skip_shadow_candidates_total{decision="eligible",reason="eligible",request_class="text_only"} 1' in rendered
    assert 'qq_hermes_ocr_semantic_skip_shadow_local_buckets_total{decision="eligible",status="12-40",type="chars"} 1' in rendered
    assert 'qq_hermes_ocr_semantic_skip_shadow_completions_total{comparison="high",decision="eligible",status="ok"} 1' in rendered
    assert 'qq_hermes_ocr_semantic_skip_shadow_duration_seconds_count{comparison="high",decision="eligible"} 1' in rendered
    assert 'qq_hermes_ocr_semantic_skip_shadow_descriptions_total{decision="eligible",status="true"} 1' in rendered
    assert "PRIVATE" not in rendered
    assert "private.example" not in rendered


def test_metrics_expose_separate_background_semantic_skip_shadow_aggregates():
    metrics.observe_runtime_stat(
        "ocr_background_semantic_skip_shadow",
        {
            "status": "candidate",
            "decision": "eligible",
            "reason": "eligible",
            "request_class": "background",
            "local_char_bucket": "41-120",
            "local_line_bucket": "2-4",
            "local_confidence_bucket": "high",
            "semantic_status": "pending",
            "comparison": "pending",
            "description_present": False,
            "duration_ms": 0,
            "local_text": "PRIVATE LOCAL",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_background_semantic_skip_shadow",
        {
            "status": "completed",
            "decision": "eligible",
            "reason": "eligible",
            "request_class": "background",
            "local_char_bucket": "41-120",
            "local_line_bucket": "2-4",
            "local_confidence_bucket": "high",
            "semantic_status": "ok",
            "comparison": "high",
            "description_present": False,
            "duration_ms": 4200,
            "semantic_text": "PRIVATE SEMANTIC",
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_background_semantic_skip_shadow_candidates_total{decision="eligible",reason="eligible",request_class="background"} 1' in rendered
    assert 'qq_hermes_ocr_background_semantic_skip_shadow_completions_total{comparison="high",decision="eligible",status="ok"} 1' in rendered
    assert 'qq_hermes_ocr_background_semantic_skip_shadow_duration_seconds_count{comparison="high",decision="eligible"} 1' in rendered
    assert "PRIVATE" not in rendered


def test_metrics_expose_separate_background_confidence_shadow_aggregates():
    metrics.observe_runtime_stat(
        "ocr_background_confidence_shadow",
        {
            "status": "candidate",
            "eligibility_pair": "treatment_only",
            "control_reason": "local_low_confidence",
            "treatment_reason": "eligible",
            "local_char_bucket": "41-120",
            "local_line_bucket": "5-16",
            "local_confidence_bucket": "medium",
            "semantic_status": "pending",
            "comparison": "pending",
            "description_present": False,
            "duration_ms": 0,
            "local_text": "PRIVATE LOCAL",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_background_confidence_shadow",
        {
            "status": "completed",
            "eligibility_pair": "treatment_only",
            "control_reason": "local_low_confidence",
            "treatment_reason": "eligible",
            "local_char_bucket": "41-120",
            "local_line_bucket": "5-16",
            "local_confidence_bucket": "medium",
            "semantic_status": "ok",
            "comparison": "high",
            "description_present": True,
            "duration_ms": 4200,
            "semantic_text": "PRIVATE SEMANTIC",
        },
    )

    rendered = metrics.generate_latest()

    assert "qq_hermes_ocr_background_confidence_shadow_candidates_total" in rendered
    assert "control_reason=\"local_low_confidence\"" in rendered
    assert "eligibility_pair=\"treatment_only\"" in rendered
    assert "treatment_reason=\"eligible\"" in rendered
    assert "qq_hermes_ocr_background_confidence_shadow_completions_total" in rendered
    assert "qq_hermes_ocr_background_confidence_shadow_duration_seconds_count" in rendered
    assert "qq_hermes_ocr_background_confidence_shadow_descriptions_total" in rendered
    assert "PRIVATE" not in rendered


def test_metrics_normalize_unapproved_background_confidence_values():
    metrics.observe_runtime_stat(
        "ocr_background_confidence_shadow",
        {
            "status": "private-phase",
            "eligibility_pair": "private-pair",
            "control_reason": "private-control",
            "treatment_reason": "private-treatment",
            "semantic_status": "private-status",
            "comparison": "private-comparison",
        },
    )
    rendered = metrics.generate_latest()

    assert "qq_hermes_ocr_background_confidence_shadow_errors_total" in rendered
    assert "error_stage=\"unknown\"" in rendered
    assert "qq_hermes_ocr_background_confidence_shadow_completions_total" not in rendered
    assert "private-" not in rendered


def test_metrics_keep_background_confidence_errors_separate_from_completions():
    metrics.observe_runtime_stat(
        "ocr_background_confidence_shadow",
        {
            "status": "error",
            "eligibility_pair": "unknown",
            "control_reason": "unknown",
            "treatment_reason": "unknown",
            "local_char_bucket": "unknown",
            "local_line_bucket": "unknown",
            "local_confidence_bucket": "unknown",
            "semantic_status": "error",
            "comparison": "semantic_error",
            "description_present": False,
            "duration_ms": 0,
            "error_stage": "candidate_owner",
            "semantic_text": "PRIVATE SEMANTIC",
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_background_confidence_shadow_errors_total{error_stage="candidate_owner"} 1' in rendered
    assert "qq_hermes_ocr_background_confidence_shadow_completions_total" not in rendered
    assert "qq_hermes_ocr_background_confidence_shadow_duration_seconds" not in rendered
    assert "PRIVATE" not in rendered


def test_metrics_keep_direct_and_background_request_classes_isolated():
    metrics.observe_runtime_stat(
        "ocr_semantic_skip_shadow",
        {
            "status": "candidate",
            "decision": "eligible",
            "reason": "eligible",
            "request_class": "background",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_background_semantic_skip_shadow",
        {
            "status": "candidate",
            "decision": "eligible",
            "reason": "eligible",
            "request_class": "text_only",
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_semantic_skip_shadow_candidates_total{decision="eligible",reason="eligible",request_class="unknown"} 1' in rendered
    assert 'qq_hermes_ocr_background_semantic_skip_shadow_candidates_total{decision="eligible",reason="eligible",request_class="unknown"} 1' in rendered


def test_metrics_normalize_unapproved_semantic_skip_shadow_values():
    metrics.observe_runtime_stat(
        "ocr_semantic_skip_shadow",
        {
            "status": "private-phase",
            "decision": "private-decision",
            "reason": "private-reason",
            "request_class": "private-class",
            "semantic_status": "private-status",
            "comparison": "private-comparison",
        },
    )
    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_semantic_skip_shadow_completions_total{comparison="unknown",decision="unknown",status="unknown"} 1' in rendered
    assert "private-decision" not in rendered
    assert "private-reason" not in rendered
    assert "private-comparison" not in rendered


def test_metrics_normalize_unapproved_ocr_preprocess_and_cache_values():
    metrics.observe_runtime_stat(
        "ocr_preprocess_result",
        {
            "route": "private-route",
            "status": "private-status",
            "error_type": "private-error",
            "source_bytes_bucket": "private-bucket",
            "media_kind": "private-kind",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_cache_event",
        {
            "cache_level": "private-level",
            "route": "private-route",
            "status": "private-status",
        },
    )

    rendered = metrics.generate_latest()

    assert 'qq_hermes_ocr_preprocess_events_total{error_type="unknown",route="unknown",status="unknown"} 1' in rendered
    assert 'qq_hermes_ocr_cache_events_total{route="unknown",status="unknown",type="unknown"} 1' in rendered
    assert "private-route" not in rendered
    assert "private-level" not in rendered
    assert "private-kind" not in rendered


def test_phase9_metrics_expose_only_local_context_update_aggregates():
    metrics.observe_runtime_stat(
        "ocr_local_context_update",
        {
            "status": "updated",
            "semantic_scheduled": True,
            "result_len_bucket": "41-120",
            "result_age_ms": 420,
            "duration_ms": 3,
            "ocr_text": "PRIVATE LOCAL",
            "semantic_text": "PRIVATE SEMANTIC",
            "message_id": "PRIVATE_MESSAGE",
            "endpoint": "https://private.example",
        },
    )
    metrics.observe_runtime_stat(
        "ocr_local_context_update",
        {
            "status": "private-status",
            "semantic_scheduled": "yes",
            "result_len_bucket": "private-bucket",
        },
    )

    rendered = metrics.generate_latest()

    assert (
        'qq_hermes_ocr_local_context_updates_total{status="updated"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_local_context_semantic_continuations_total'
        '{status="scheduled"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_local_context_result_buckets_total'
        '{status="41-120"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_local_context_update_duration_seconds_count'
        '{status="updated"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_local_context_result_age_seconds_count'
        '{status="updated"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_local_context_updates_total{status="unknown"} 1'
        in rendered
    )
    assert "PRIVATE" not in rendered
    assert "private.example" not in rendered
    assert "private-status" not in rendered


def test_metrics_expose_direct_local_inclusion_shadow_lifecycle_without_content():
    for fields in (
        {
            "stage": "candidate",
            "status": "pending",
            "inclusion_source": "none",
            "control_captured": False,
            "projected_captured": False,
            "duration_ms": 0,
            "additional_wait_ms": 0,
            "error_stage": "unknown",
        },
        {
            "stage": "prompt_outcome",
            "status": "timeout",
            "inclusion_source": "none",
            "control_captured": False,
            "projected_captured": False,
            "duration_ms": 1200,
            "additional_wait_ms": 0,
            "error_stage": "unknown",
        },
        {
            "stage": "late_completion",
            "status": "completed",
            "inclusion_source": "local",
            "control_captured": False,
            "projected_captured": True,
            "duration_ms": 1400,
            "additional_wait_ms": 200,
            "error_stage": "unknown",
            "ocr_text": "PRIVATE OCR",
            "group_id": 975688631,
        },
        {
            "stage": "error",
            "status": "error",
            "inclusion_source": "unknown",
            "control_captured": False,
            "projected_captured": False,
            "duration_ms": 1400,
            "additional_wait_ms": 200,
            "error_stage": "late_owner",
        },
    ):
        metrics.observe_runtime_stat("ocr_direct_local_inclusion_shadow", fields)

    rendered = metrics.generate_latest()

    assert (
        'qq_hermes_ocr_direct_local_inclusion_shadow_events_total'
        '{inclusion_source="none",stage="candidate",status="pending"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_direct_local_inclusion_shadow_captures_total'
        '{status="captured",type="projected"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_direct_local_inclusion_shadow_captures_total'
        '{status="missed",type="control"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_direct_local_inclusion_shadow_captures_total'
        '{status="missed",type="projected"}'
        not in rendered
    )
    assert (
        'qq_hermes_ocr_direct_local_inclusion_shadow_duration_seconds_count'
        '{stage="late_completion",status="completed"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_direct_local_inclusion_shadow_additional_wait_seconds_count'
        '{inclusion_source="local"} 1'
        in rendered
    )
    assert (
        'qq_hermes_ocr_direct_local_inclusion_shadow_errors_total'
        '{error_stage="late_owner"} 1'
        in rendered
    )
    assert "PRIVATE" not in rendered
    assert "975688631" not in rendered
