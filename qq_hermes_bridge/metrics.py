"""Lightweight Prometheus text metrics for the qq-hermes bot service.

This module intentionally avoids the external ``prometheus_client`` dependency so
production deployments can expose basic metrics without changing install steps.
Only low-cardinality, content-safe labels are accepted. Raw message/reply/prompt
text, user hashes, tokens, URLs, and other opaque identifiers must never be
exported.
"""
from __future__ import annotations

import math
import threading
from . import model_usage
from dataclasses import dataclass, field
from typing import Any, Iterable

METRIC_PREFIX = "qq_hermes_"
CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"

_UNSAFE_LABEL_FRAGMENTS = {
    "message",
    "text",
    "reply",
    "prompt",
    "query",
    "user",
    "hash",
    "token",
    "authorization",
    "cookie",
    "secret",
    "password",
    "url",
    "uri",
    "host",
    "stdout",
    "stderr",
    "response",
    "body",
    "ocr_text",
}

_LOW_CARDINALITY_LABELS = {
    "route",
    "operation",
    "result",
    "type",
    "status",
    "component",
    "error_type",
    "group_id",
    "assessment",
    "followup",
    "page_fetched",
    "source_count",
    "trace_mode",
    "trace_attached",
    "artifact_stripped",
    "stage",
    "outcome",
    "stop_reason",
    "orchestrator_mode",
    "orchestrator_status",
    "false_refusal",
    "mode",
    "reason",
    "action",
    "signal",
    "inclusion_source",
    "decision",
    "request_class",
    "comparison",
    "eligibility_pair",
    "control_reason",
    "treatment_reason",
    "error_stage",
    "currency",
}

_DEFAULT_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0)
_SEARCH_ERROR_TYPES = frozenset({
    "authentication_required", "disabled", "empty_results", "empty_sanitized_query",
    "http_error", "http_status", "internal_error", "invalid_api_key_env",
    "invalid_endpoint", "invalid_json", "invalid_response", "missing_api_key",
    "missing_endpoint", "quota_exceeded", "rate_limited", "rpc_error",
    "search_failed", "timeout", "tool_error", "unsupported_provider",
    "busy", "circuit_open", "quota", "rate_limit", "transport_error", "query_too_long",
    "dns_error", "unsafe_address", "invalid_url", "redirect_limit", "invalid_content_type",
    "unsupported_content_encoding", "too_large", "invalid_encoding", "empty_content",
    "invalid_offset", "invalid_find",
})
_SEARCH_STAGES = frozenset({"primary", "assist", "fallback", "deepseek", "page_fetch", "followup", "final", "unknown"})
_SEARCH_STAGE_OUTCOMES = frozenset({"skipped", "ok", "failed", "timeout", "cache_hit", "unknown"})
_SEARCH_STOP_REASONS = frozenset({
    "sufficient", "qualified", "insufficient", "conflicting", "failed",
    "disabled", "no_search", "budget_exhausted", "unknown",
})
_SEARCH_ORCHESTRATOR_STATUSES = frozenset({
    "selected_v2", "v2_unavailable", "unknown",
})
_OCR_SCHEDULER_ROUTES = frozenset({"direct", "background", "unknown"})
_OCR_SCHEDULER_STAGES = frozenset({"fetch", "preprocess", "local", "provider", "task", "context_update", "unknown"})
_OCR_SCHEDULER_STATUSES = frozenset({"admitted", "stale", "queue_full", "unknown"})
_OCR_CACHE_LEVELS = frozenset({"reference", "source_content", "normalized_content", "unknown"})
_OCR_CACHE_STATUSES = frozenset({"hit", "miss", "joined", "stored", "unknown"})
_OCR_PREPROCESS_STATUSES = frozenset({"ok", "error", "disabled", "stale", "unknown"})
_OCR_PREPROCESS_ERRORS = frozenset({
    "none", "empty_image", "preprocess_unavailable", "unsupported_image",
    "decode_error", "invalid_dimensions", "input_pixels_exceeded",
    "encode_error", "output_bytes_exceeded", "internal_error",
    "stale_context_queue", "unknown",
})
_OCR_PREPROCESS_BYTE_BUCKETS = frozenset({"0", "1-64k", "64-256k", "256k-1m", "1-4m", "4-8m", "8-16m", "16m+", "unknown"})
_OCR_PREPROCESS_PIXEL_BUCKETS = frozenset({"0", "1mp", "1-4mp", "4-8mp", "8-24mp", "24mp+", "unknown"})
_OCR_PREPROCESS_DIMENSION_BUCKETS = frozenset({"0", "1k", "1-2k", "2-4k", "4-8k", "8k+", "unknown"})
_OCR_PREPROCESS_FRAME_BUCKETS = frozenset({"0", "1", "2-4", "5-16", "17+", "unknown"})
_OCR_PREPROCESS_MEDIA_KINDS = frozenset({"jpeg", "png", "webp", "gif", "unknown"})
_OCR_LOCAL_STATUSES = frozenset({"ok", "empty", "error", "unavailable", "disabled", "unknown"})
_OCR_LOCAL_ERRORS = frozenset({
    "none", "disabled", "dependency_unavailable", "engine_init_error",
    "inference_error", "invalid_result", "empty_image", "no_text",
    "internal_error", "stale_context_queue", "unknown",
})
_OCR_LOCAL_LINE_BUCKETS = frozenset({"0", "1", "2-4", "5-16", "17-64", "65+", "unknown"})
_OCR_LOCAL_RESULT_BUCKETS = frozenset({"0", "1-40", "41-120", "121-400", "401-800", "801+", "unknown"})
_OCR_LOCAL_CONFIDENCE_BUCKETS = frozenset({"none", "low", "medium", "high", "unknown"})
_OCR_LOCAL_EMPTY_STAGES = frozenset({
    "detector_empty", "recognizer_empty", "below_confidence",
    "sanitizer_empty", "diagnostic_unavailable", "unknown",
})
_OCR_LOCAL_DIRECT_STATUSES = frozenset({"included", "empty", "unknown"})
_OCR_LOCAL_INCLUSION_SOURCES = frozenset({"local", "semantic_cache", "none", "unknown"})
_OCR_LOCAL_CONTEXT_STATUSES = frozenset({
    "updated", "not_updated", "stale", "empty", "error", "unknown",
})
_OCR_SEMANTIC_CONTINUATION_STATUSES = frozenset({
    "scheduled", "completed", "empty", "error", "cancelled",
    "capacity_fallback", "unknown",
})
_OCR_SEMANTIC_SKIP_SHADOW_STATUSES = frozenset({"candidate", "completed", "error", "unknown"})
_OCR_SEMANTIC_SKIP_DECISIONS = frozenset({"eligible", "keep_semantic", "unknown"})
_OCR_SEMANTIC_SKIP_REASONS = frozenset({
    "eligible", "not_local", "semantic_cache", "multiple_images",
    "local_unusable", "local_too_short", "local_low_confidence",
    "visual_request", "ambiguous_request", "unknown",
})
_OCR_SEMANTIC_SKIP_REQUEST_CLASSES = frozenset({"text_only", "visual", "ambiguous", "unknown"})
_OCR_BACKGROUND_SEMANTIC_SKIP_REQUEST_CLASSES = frozenset({"background", "unknown"})
_OCR_BACKGROUND_CONFIDENCE_PAIRS = frozenset({
    "both_keep", "treatment_only", "both_eligible", "control_only", "unknown",
})
_OCR_BACKGROUND_CONFIDENCE_ERROR_STAGES = frozenset({
    "candidate_owner", "completion_owner", "unknown",
})
_OCR_DIRECT_LOCAL_INCLUSION_STAGES = frozenset({
    "candidate", "prompt_outcome", "late_completion", "error", "unknown",
})
_OCR_DIRECT_LOCAL_INCLUSION_STATUSES = frozenset({
    "pending", "completed", "timeout", "empty", "error", "cancelled", "unknown",
})
_OCR_DIRECT_LOCAL_INCLUSION_ERROR_STAGES = frozenset({
    "candidate_owner", "outcome_owner", "late_owner", "unknown",
})
_OCR_SEMANTIC_SKIP_CHAR_BUCKETS = frozenset({"0", "1-11", "12-40", "41-120", "121-400", "401+", "unknown"})
_OCR_SEMANTIC_SKIP_LINE_BUCKETS = frozenset({"0", "1", "2-4", "5-16", "17-64", "65+", "unknown"})
_OCR_SEMANTIC_SKIP_CONFIDENCE_BUCKETS = frozenset({"none", "low", "medium", "high", "unknown"})
_OCR_SEMANTIC_SKIP_SEMANTIC_STATUSES = frozenset({"pending", "ok", "empty", "error", "cancelled", "unavailable", "unknown"})
_OCR_SEMANTIC_SKIP_COMPARISONS = frozenset({
    "pending", "exact", "high", "low", "semantic_empty",
    "semantic_error", "not_eligible", "unknown",
})
_NATURALNESS_REASONS = frozenset({
    "accepted", "empty", "report_framing", "assistant_meta", "excessive_list",
    "excessive_paragraphs", "stacked_disclaimer", "silence_contract",
    "recent_repetition", "detail_violation", "stance_violation", "guard_error", "unknown",
})
_NATURALNESS_ACTIONS = frozenset({"accept", "retry", "suppress", "unknown"})
_NATURALNESS_STAGES = frozenset({"first", "retry", "proactive", "unknown"})
_NATURALNESS_REPAIR_BUCKETS = frozenset({"none", "low", "moderate", "high", "unknown"})
_PARTICIPATION_SHADOW_ARMS = frozenset({"a4", "a5"})
_PARTICIPATION_SHADOW_AGREEMENTS = frozenset({
    "a4_silence_a5_silence", "a4_silence_a5_speak",
    "a4_speak_a5_silence", "a4_speak_a5_speak",
})
_PARTICIPATION_SHADOW_ROLES = frozenset({
    "helper", "banter_peer", "companion", "observer", "unclear",
})
_PARTICIPATION_SHADOW_REASONS = frozenset({
    "always_silent", "always_speak", "heuristic_threshold", "heuristic_low",
    "direct_pending", "cooldown", "stale", "recent_bot_participation",
    "recent_bot_rejection", "role_observer", "sensitive_context",
    "hostile_context", "high_interruption", "ambiguous", "low_utility",
    "utility_threshold",
})
_SOCIAL_ACTION_SHADOW_ELIGIBILITY = frozenset({"a5_speak", "a5_silence"})
_SOCIAL_ACTION_SHADOW_STRATA = frozenset({"production_speak", "production_silence"})
_SOCIAL_ACTION_SHADOW_MODES = frozenset({
    "answer", "acknowledge", "banter", "comfort", "clarify", "disagree", "proactive",
})
_SOCIAL_ACTION_SHADOW_FIELDS = frozenset({
    "mode", "addressee", "topic", "stance", "detail", "social_risk",
    "fact_mode", "continuity", "confidence", "reasons",
})
_ROLE_ACTION_SHADOW_ROLES = _PARTICIPATION_SHADOW_ROLES
_ROLE_ACTION_SHADOW_MODES = _SOCIAL_ACTION_SHADOW_MODES
_ROLE_ACTION_SHADOW_OUTCOMES = frozenset({
    "unchanged", "remapped", "no_eligible_action",
})
_ROLE_ACTION_SHADOW_FIELDS = frozenset({"mode", "stance", "detail"})
_ROLE_ACTION_SHADOW_STRATA = _SOCIAL_ACTION_SHADOW_STRATA
_LANGUAGE_REALIZATION_SHADOW_ARMS = frozenset({
    "control_social_v2", "treatment_fixed_decision_l11_v1",
})
_LANGUAGE_REALIZATION_SHADOW_OUTCOMES = frozenset({
    "treatment_only_pass", "control_only_pass", "both_pass", "neither_pass", "incomplete",
})
_LANGUAGE_REALIZATION_SHADOW_ORDERS = frozenset({"control_first", "treatment_first"})
_LANGUAGE_REALIZATION_SHADOW_FAILURES = frozenset({
    "empty", "silence_contract", "assistant_meta", "assistant_framing",
    "report_framing", "excessive_list", "excessive_paragraphs",
    "stacked_disclaimer", "detail_violation", "stance_violation",
    "internal_label", "url", "new_number", "search_narration",
    "persona_boundary", "mimicry", "hostile_tone", "guard_error",
})
_LANGUAGE_REALIZATION_SHADOW_LENGTHS = frozenset({
    "empty", "1_20", "21_60", "61_120", "121_240", "241_plus",
})
_BACKGROUND_FACT_CANDIDATE_STATUSES = frozenset({
    "disabled", "filtered", "queued", "busy", "error", "unknown",
})
_BACKGROUND_FACT_LEARNING_STATUSES = frozenset({
    "filtered", "stored", "empty", "duplicate", "rejected_secret",
    "malformed", "provider_error", "storage_error", "timeout",
    "cancelled", "error", "unknown",
})
_BACKGROUND_FACT_RETRIEVAL_STATUSES = frozenset({
    "selected", "empty", "missing", "invalid", "error", "unknown",
})


def parse_bool(value: Any, default: bool = False) -> bool:
    if value in (None, ""):
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _prefixed(name: str) -> str:
    clean = _sanitize_name(name)
    if clean.startswith(METRIC_PREFIX):
        return clean
    return f"{METRIC_PREFIX}{clean}"


def _sanitize_name(value: Any) -> str:
    text = str(value or "unknown").strip().lower()
    chars = [ch if ch.isalnum() or ch == "_" else "_" for ch in text]
    clean = "".join(chars).strip("_") or "unknown"
    if clean[0].isdigit():
        clean = f"_{clean}"
    return clean[:120]


def _sanitize_label_value(value: Any, *, default: str = "unknown") -> str:
    text = str(value if value not in (None, "") else default).strip()
    if len(text) > 64:
        return default
    if not text:
        return default
    lowered = text.lower()
    if any(marker in lowered for marker in ("http://", "https://", "bearer", "token", "secret", "password")):
        return default
    if not all(ch.isascii() and (ch.isalnum() or ch in {"_", "-", "."}) for ch in text):
        return default
    return lowered


def _enum_label(value: Any, allowed: frozenset[str], *, default: str = "unknown") -> str:
    normalized = _sanitize_label_value(value, default=default)
    return normalized if normalized in allowed else default


def _label_name_is_safe(name: str) -> bool:
    clean = str(name or "").lower()
    if clean not in _LOW_CARDINALITY_LABELS:
        return False
    return not any(fragment in clean for fragment in _UNSAFE_LABEL_FRAGMENTS)


def _label_value_is_safe(value: Any) -> bool:
    return isinstance(value, (str, int, float, bool, type(None)))


def _label_tuple(labels: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    safe: list[tuple[str, str]] = []
    for raw_name, raw_value in labels.items():
        name = _sanitize_name(raw_name)
        if not _label_name_is_safe(name) or not _label_value_is_safe(raw_value):
            continue
        safe.append((name, _sanitize_label_value(raw_value)))
    return tuple(sorted(safe))


def _format_labels(labels: tuple[tuple[str, str], ...]) -> str:
    if not labels:
        return ""
    rendered = []
    for key, value in labels:
        escaped = value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')
        rendered.append(f'{key}="{escaped}"')
    return "{" + ",".join(rendered) + "}"


def _format_number(value: float) -> str:
    if math.isinf(value):
        return "+Inf" if value > 0 else "-Inf"
    if math.isnan(value):
        return "NaN"
    return f"{float(value):.12g}"


@dataclass
class _Counter:
    name: str
    documentation: str
    values: dict[tuple[tuple[str, str], ...], float] = field(default_factory=dict)


@dataclass
class _Gauge:
    name: str
    documentation: str
    values: dict[tuple[tuple[str, str], ...], float] = field(default_factory=dict)


@dataclass
class _Histogram:
    name: str
    documentation: str
    buckets: tuple[float, ...] = _DEFAULT_BUCKETS
    counts: dict[tuple[tuple[str, str], ...], list[int]] = field(default_factory=dict)
    sums: dict[tuple[tuple[str, str], ...], float] = field(default_factory=dict)
    totals: dict[tuple[tuple[str, str], ...], int] = field(default_factory=dict)

    def observe(self, labels: tuple[tuple[str, str], ...], value: float) -> None:
        value = max(0.0, float(value or 0.0))
        bucket_counts = self.counts.setdefault(labels, [0 for _ in self.buckets])
        for index, upper_bound in enumerate(self.buckets):
            if value <= upper_bound:
                bucket_counts[index] += 1
        self.totals[labels] = self.totals.get(labels, 0) + 1
        self.sums[labels] = self.sums.get(labels, 0.0) + value


class MetricsRegistry:
    """In-memory Prometheus text registry with content-safe labels only."""

    def __init__(self, *, enabled: bool = True, include_group_id_label: bool = False) -> None:
        self.enabled = bool(enabled)
        self.include_group_id_label = bool(include_group_id_label)
        self._lock = threading.RLock()
        self._counters: dict[str, _Counter] = {}
        self._gauges: dict[str, _Gauge] = {}
        self._histograms: dict[str, _Histogram] = {}

    def reset(self) -> None:
        with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._histograms.clear()

    def configure(self, *, enabled: bool | None = None, include_group_id_label: bool | None = None) -> None:
        with self._lock:
            if enabled is not None:
                self.enabled = bool(enabled)
            if include_group_id_label is not None:
                self.include_group_id_label = bool(include_group_id_label)

    def counter(self, name: str, documentation: str, amount: float = 1.0, **labels: Any) -> None:
        if not self.enabled:
            return
        metric_name = _prefixed(name)
        label_values = self._labels(labels)
        with self._lock:
            metric = self._counters.setdefault(metric_name, _Counter(metric_name, documentation))
            metric.values[label_values] = metric.values.get(label_values, 0.0) + max(0.0, float(amount or 0.0))

    def gauge(self, name: str, documentation: str, value: float, **labels: Any) -> None:
        if not self.enabled:
            return
        metric_name = _prefixed(name)
        label_values = self._labels(labels)
        with self._lock:
            metric = self._gauges.setdefault(metric_name, _Gauge(metric_name, documentation))
            metric.values[label_values] = float(value or 0.0)

    def histogram(self, name: str, documentation: str, value: float, *, buckets: Iterable[float] | None = None, **labels: Any) -> None:
        if not self.enabled:
            return
        metric_name = _prefixed(name)
        label_values = self._labels(labels)
        with self._lock:
            metric = self._histograms.get(metric_name)
            if metric is None:
                raw_buckets = tuple(float(x) for x in (buckets or _DEFAULT_BUCKETS))
                metric = _Histogram(metric_name, documentation, tuple(sorted(set(raw_buckets))))
                self._histograms[metric_name] = metric
            metric.observe(label_values, float(value or 0.0))

    def render(self) -> str:
        lines: list[str] = []
        with self._lock:
            for name in sorted(self._counters):
                metric = self._counters[name]
                lines.append(f"# HELP {name} {metric.documentation}")
                lines.append(f"# TYPE {name} counter")
                for labels, value in sorted(metric.values.items()):
                    lines.append(f"{name}{_format_labels(labels)} {_format_number(value)}")
            for name in sorted(self._gauges):
                metric = self._gauges[name]
                lines.append(f"# HELP {name} {metric.documentation}")
                lines.append(f"# TYPE {name} gauge")
                for labels, value in sorted(metric.values.items()):
                    lines.append(f"{name}{_format_labels(labels)} {_format_number(value)}")
            for name in sorted(self._histograms):
                metric = self._histograms[name]
                lines.append(f"# HELP {name} {metric.documentation}")
                lines.append(f"# TYPE {name} histogram")
                for labels in sorted(metric.totals):
                    bucket_counts = metric.counts.get(labels, [])
                    for upper_bound, count in zip(metric.buckets, bucket_counts):
                        bucket_labels = tuple(sorted(labels + (("le", _format_number(upper_bound)),)))
                        lines.append(f"{name}_bucket{_format_labels(bucket_labels)} {count}")
                    inf_labels = tuple(sorted(labels + (("le", "+Inf"),)))
                    lines.append(f"{name}_bucket{_format_labels(inf_labels)} {metric.totals.get(labels, 0)}")
                    lines.append(f"{name}_count{_format_labels(labels)} {metric.totals.get(labels, 0)}")
                    lines.append(f"{name}_sum{_format_labels(labels)} {_format_number(metric.sums.get(labels, 0.0))}")
        return "\n".join(lines) + "\n"

    def _labels(self, labels: dict[str, Any]) -> tuple[tuple[str, str], ...]:
        filtered = dict(labels)
        if not self.include_group_id_label:
            filtered.pop("group_id", None)
        return _label_tuple(filtered)


_registry = MetricsRegistry()


def configure(*, enabled: bool = True, include_group_id_label: bool = False) -> None:
    _registry.configure(enabled=enabled, include_group_id_label=include_group_id_label)


def reset() -> None:
    _registry.reset()


def generate_latest() -> str:
    return _registry.render()


def observe_runtime_counter(name: str, amount: int = 1) -> None:
    """Expose existing internal runtime counters as safe low-cardinality metrics."""
    normalized = _sanitize_label_value(name)
    _registry.counter(
        "runtime_counters_total",
        "Internal bridge runtime counters.",
        amount,
        type=normalized,
    )


def observe_runtime_stat(stat: str, fields: dict[str, Any]) -> None:
    """Map existing runtime_stat/emit_perf_stat records to Prometheus metrics."""
    safe_fields = dict(fields or {})
    stat_name = _sanitize_label_value(stat)

    if stat_name == "background_fact_candidate":
        status = _enum_label(safe_fields.get("status"), _BACKGROUND_FACT_CANDIDATE_STATUSES)
        _registry.counter(
            "background_fact_candidates_total",
            "Background fact candidate admission outcomes.",
            1,
            status=status,
        )
        return

    if stat_name == "background_fact_learning":
        status = _enum_label(safe_fields.get("status"), _BACKGROUND_FACT_LEARNING_STATUSES)
        _registry.counter(
            "background_fact_learning_total",
            "Asynchronous background fact learning batch outcomes.",
            1,
            status=status,
        )
        _registry.histogram(
            "background_fact_learning_duration_seconds",
            "Asynchronous background fact learning latency in seconds.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            status=status,
        )
        return

    if stat_name == "background_fact_retrieval":
        route = _enum_label(safe_fields.get("route"), frozenset({"direct", "proactive", "unknown"}))
        status = _enum_label(safe_fields.get("status"), _BACKGROUND_FACT_RETRIEVAL_STATUSES)
        _registry.counter(
            "background_fact_retrieval_total",
            "Local background fact retrieval outcomes.",
            1,
            route=route,
            status=status,
        )
        _registry.histogram(
            "background_fact_retrieval_duration_seconds",
            "Local background fact retrieval latency in seconds.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            route=route,
            status=status,
        )
        return

    if stat_name == "route_decision":
        route = _sanitize_label_value(safe_fields.get("route") or "unknown")
        result = _route_result(route, safe_fields)
        _registry.counter(
            "messages_total",
            "Message routing decisions by route and result.",
            1,
            route=route,
            result=result,
            group_id=safe_fields.get("group_id"),
        )
        return

    if stat_name in {"direct_reply_result", "proactive_reply_result", "command_result"}:
        reply_type = _reply_type(stat_name, safe_fields)
        status = _reply_status(stat_name, safe_fields)
        _registry.counter(
            "replies_total",
            "Reply attempts and outcomes by type and status.",
            1,
            type=reply_type,
            status=status,
        )
        duration_ms = safe_fields.get("e2e_ms") or safe_fields.get("duration_ms")
        if duration_ms not in (None, ""):
            _registry.histogram(
                "reply_duration_seconds",
                "End-to-end reply latency in seconds.",
                _milliseconds_to_seconds(duration_ms),
                type=reply_type,
                status=status,
            )
        queue_wait_ms = safe_fields.get("queue_wait_ms")
        if queue_wait_ms not in (None, ""):
            _registry.histogram(
                "queue_wait_seconds",
                "Reply queue wait latency in seconds.",
                _milliseconds_to_seconds(queue_wait_ms),
                type=reply_type,
            )
        _observe_reply_stage(reply_type, status, "prompt_build", safe_fields.get("prompt_build_ms"))
        _observe_reply_stage(reply_type, status, "search", safe_fields.get("search_ms"))
        _observe_reply_stage(reply_type, status, "generation", safe_fields.get("generation_ms"))
        if reply_type == "proactive" and status not in {"ok", "sent"}:
            _registry.counter(
                "proactive_skips_total",
                "Proactive replies skipped or cancelled by status.",
                1,
                status=status,
            )
        if reply_type == "direct" and status == "duplicate_suppressed":
            _registry.counter(
                "direct_coalesced_total",
                "Direct replies suppressed by duplicate outbound coalescing.",
                1,
                status=status,
            )
        return

    if stat_name == "web_search_result":
        status = _sanitize_label_value(safe_fields.get("status") or "unknown")
        operation = _enum_label(safe_fields.get("operation"), frozenset({"search", "read_url"}), default="unknown")
        _registry.counter(
            "web_searches_total",
            "Bridge-owned web search decisions and outcomes by status.",
            1,
            status=status,
            operation=operation,
        )
        _registry.histogram(
            "web_search_duration_seconds",
            "Bridge-owned web search orchestration latency in seconds.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            status=status,
            operation=operation,
        )
        if status == "failed":
            _registry.counter(
                "errors_total",
                "Errors observed by bridge component.",
                1,
                component="page_fetch" if operation == "read_url" else "search",
                error_type=_enum_label(
                    safe_fields.get("error_type") or "search_failed",
                    _SEARCH_ERROR_TYPES,
                    default="search_failed",
                ),
            )
        return

    if stat_name == "web_search_reply_quality":
        _registry.counter(
            "web_search_reply_quality_total",
            "Content-safe quality outcomes for visible search-backed replies.",
            1,
            route=_enum_label(
                safe_fields.get("route"),
                frozenset({"direct", "proactive", "unknown"}),
            ),
            assessment=_enum_label(
                safe_fields.get("assessment_status"),
                frozenset({"sufficient", "qualified", "insufficient", "conflicting", "unknown"}),
            ),
            followup="yes" if safe_fields.get("followup_attempted") is True else "no",
            page_fetched="yes" if safe_fields.get("page_fetched") is True else "no",
            source_count=_enum_label(
                safe_fields.get("source_count_bucket"),
                frozenset({"0", "1", "2", "3-5", "6-10", "unknown"}),
            ),
            trace_mode=_enum_label(
                safe_fields.get("trace_mode"),
                frozenset({"none", "requested", "high_risk", "unknown"}),
                default="none",
            ),
            trace_attached="yes" if safe_fields.get("trace_attached") is True else "no",
            artifact_stripped="yes" if safe_fields.get("artifact_stripped") is True else "no",
            false_refusal="yes" if safe_fields.get("false_refusal_proxy") is True else "no",
        )
        return

    if stat_name == "web_search_stage":
        stage = _enum_label(safe_fields.get("stage"), _SEARCH_STAGES)
        outcome = _enum_label(safe_fields.get("outcome"), _SEARCH_STAGE_OUTCOMES)
        try:
            attempts = max(0, min(64, int(safe_fields.get("attempt_count") or 0)))
        except (TypeError, ValueError):
            attempts = 0
        _registry.counter(
            "web_search_stage_attempts_total",
            "Content-safe search stage attempts by fixed stage and outcome.",
            attempts,
            stage=stage,
            outcome=outcome,
        )
        _registry.counter(
            "web_search_stage_observations_total",
            "Content-safe search stage observations by fixed stage and outcome.",
            1,
            stage=stage,
            outcome=outcome,
        )
        return

    if stat_name == "web_search_orchestration":
        stop_reason = _enum_label(safe_fields.get("stop_reason"), _SEARCH_STOP_REASONS)
        mode = _enum_label(
            safe_fields.get("orchestrator_mode"), frozenset({"v2", "unknown"}),
        )
        selection_status = _enum_label(
            safe_fields.get("orchestrator_status"),
            _SEARCH_ORCHESTRATOR_STATUSES,
        )
        _registry.counter(
            "web_search_stops_total",
            "Bridge-owned search final stops by fixed reason and v2 readiness state.",
            1,
            stop_reason=stop_reason,
            orchestrator_mode=mode,
            orchestrator_status=selection_status,
        )
        try:
            credit_attempts = max(0, min(64, int(safe_fields.get("basic_credit_equivalent_attempts") or 0)))
        except (TypeError, ValueError):
            credit_attempts = 0
        _registry.counter(
            "web_search_basic_credit_equivalent_attempts_total",
            "Locally computed basic-search credit-equivalent attempts; not provider billing.",
            credit_attempts,
        )
        return

    if stat_name == "model_usage":
        safe_fields = model_usage.safe_event(safe_fields)
        labels = {"type": safe_fields.get("purpose", "other"),
                  "stage": safe_fields.get("phase", "unknown"),
                  "route": safe_fields.get("kind", "unknown")}
        _registry.counter("model_usage_requests_total", "Actual provider requests, including failed attempts.",
                          1, status=safe_fields.get("outcome", "unknown"), **labels)
        for field, direction in (("prompt_tokens", "input"), ("completion_tokens", "output"),
                                 ("cached_input_tokens", "cached_input"), ("uncached_input_tokens", "uncached_input"),
                                 ("reasoning_tokens", "reasoning_subset")):
            if field in safe_fields:
                _registry.counter("model_usage_tokens_total", "Reported token counts; cache and reasoning are subsets.",
                                  safe_fields[field], component=direction, **labels)
        _registry.counter("model_usage_cache_observations_total", "Coverage of provider cache statistics.",
                          1, status=safe_fields.get("cache_status", "unknown"), **labels)
        for prefix in ("reported", "estimated"):
            if prefix + "_cost" in safe_fields:
                _registry.counter("model_usage_" + prefix + "_cost_total", "Provider reported or separately estimated cost; never sum both.",
                                  safe_fields[prefix + "_cost"], currency=safe_fields[prefix + "_currency"], **labels)
        return

    if stat_name == "model_call":
        model_call_type = _model_call_type(safe_fields)
        status = _operation_status(safe_fields)
        _registry.histogram(
            "model_call_duration_seconds",
            "Text model generation call duration in seconds.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            type=model_call_type,
            status=status,
        )
        if safe_fields.get("ok") is False:
            _registry.counter(
                "errors_total",
                "Errors observed by bridge component.",
                1,
                component="model",
                error_type=_sanitize_label_value(safe_fields.get("error") or "nonzero_returncode"),
            )
        return

    if stat_name == "naturalness_guard":
        _registry.counter(
            "naturalness_guard_total",
            "Deterministic naturalness outcomes by fixed reason and action.",
            1,
            reason=_enum_label(safe_fields.get("reason"), _NATURALNESS_REASONS),
            action=_enum_label(safe_fields.get("action"), _NATURALNESS_ACTIONS),
            stage=_enum_label(safe_fields.get("stage"), _NATURALNESS_STAGES),
            status="accepted" if safe_fields.get("acceptable") is True else "flagged",
        )
        repair_bucket = _enum_label(
            safe_fields.get("repair_rate_bucket"),
            _NATURALNESS_REPAIR_BUCKETS,
            default="none",
        )
        for bucket in sorted(_NATURALNESS_REPAIR_BUCKETS - {"unknown"}):
            _registry.gauge(
                "naturalness_repair_rate_bucket",
                "Current naturalness repair-rate regression bucket.",
                1.0 if repair_bucket == bucket else 0.0,
                status=bucket,
            )
        return

    if stat_name == "prompt_rendered":
        prompt_type = _sanitize_label_value(safe_fields.get("kind") or safe_fields.get("type") or "unknown")
        _registry.histogram(
            "prompt_chars",
            "Rendered prompt size in characters.",
            _float_value(safe_fields.get("char_count")),
            buckets=(100, 250, 500, 1000, 2000, 4000, 8000, 16000),
            type=prompt_type,
        )
        _registry.histogram(
            "prompt_truncated_sections",
            "Rendered prompt truncated section count.",
            _float_value(safe_fields.get("truncated_count")),
            buckets=(0, 1, 2, 3, 5, 8, 13),
            type=prompt_type,
        )
        return

    if stat_name in {"ocr_fetch_result", "ocr_provider_result", "ocr_route_result"}:
        status = _ocr_status(stat_name, safe_fields)
        _registry.histogram(
            "ocr_duration_seconds",
            "OCR and image-processing duration in seconds.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            type=_ocr_type(stat_name, safe_fields),
            status=status,
        )
        if safe_fields.get("ok") is False or int(float(safe_fields.get("error_count") or 0)) > 0:
            _registry.counter(
                "errors_total",
                "Errors observed by bridge component.",
                1,
                component="ocr",
                error_type=_sanitize_label_value(safe_fields.get("error") or status),
            )
        return

    if stat_name == "send_group_msg_rate_limited":
        status = _send_status(safe_fields)
        _registry.counter(
            "sends_total",
            "Outbound OneBot send attempts and suppressed duplicates by status.",
            1,
            status=status,
        )
        _registry.histogram(
            "send_duration_seconds",
            "Outbound OneBot send path duration in seconds.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            status=status,
        )
        _registry.histogram(
            "send_rate_limit_wait_seconds",
            "Time spent waiting for the global send rate limit in seconds.",
            _milliseconds_to_seconds(safe_fields.get("rate_limit_wait_ms")),
            status=status,
        )
        if safe_fields.get("ok") is False:
            _registry.counter(
                "errors_total",
                "Errors observed by bridge component.",
                1,
                component="onebot",
                error_type=_sanitize_label_value(safe_fields.get("onebot_status") or safe_fields.get("status_code") or "send_failed"),
            )
        return

    if stat_name == "ocr_cache_event":
        cache_level = _enum_label(safe_fields.get("cache_level"), _OCR_CACHE_LEVELS)
        route = _enum_label(safe_fields.get("route"), _OCR_SCHEDULER_ROUTES)
        status = _enum_label(safe_fields.get("status"), _OCR_CACHE_STATUSES)
        _registry.counter(
            "ocr_cache_events_total",
            "OCR recognition cache events by safe cache level, route, and status.",
            1,
            type=cache_level,
            route=route,
            status=status,
        )
        _registry.histogram(
            "ocr_cache_duration_seconds",
            "OCR recognition cache lookup or store duration.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            type=cache_level,
            status=status,
        )
        _registry.gauge(
            "ocr_cache_entries",
            "Current bounded OCR recognition cache entries observed at an event.",
            _float_value(safe_fields.get("cache_size")),
            type=cache_level,
        )
        return

    if stat_name == "ocr_preprocess_result":
        route = _enum_label(safe_fields.get("route"), _OCR_SCHEDULER_ROUTES)
        status = _enum_label(safe_fields.get("status"), _OCR_PREPROCESS_STATUSES)
        error = _enum_label(safe_fields.get("error_type"), _OCR_PREPROCESS_ERRORS)
        _registry.counter(
            "ocr_preprocess_events_total",
            "Bounded image preprocessing outcomes.",
            1,
            route=route,
            status=status,
            error_type=error,
        )
        _registry.histogram(
            "ocr_preprocess_duration_seconds",
            "Image preprocessing execution duration.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            route=route,
            status=status,
        )
        for kind, field, allowed in (
            ("source_bytes", "source_bytes_bucket", _OCR_PREPROCESS_BYTE_BUCKETS),
            ("output_bytes", "output_bytes_bucket", _OCR_PREPROCESS_BYTE_BUCKETS),
            ("source_pixels", "source_pixels_bucket", _OCR_PREPROCESS_PIXEL_BUCKETS),
            ("output_pixels", "output_pixels_bucket", _OCR_PREPROCESS_PIXEL_BUCKETS),
            ("dimension", "dimension_bucket", _OCR_PREPROCESS_DIMENSION_BUCKETS),
            ("frames", "frame_count_bucket", _OCR_PREPROCESS_FRAME_BUCKETS),
        ):
            _registry.counter(
                "ocr_preprocess_buckets_total",
                "Coarse bounded image preprocessing input/output buckets.",
                1,
                type=kind,
                status=_enum_label(safe_fields.get(field), allowed),
            )
        _registry.counter(
            "ocr_preprocess_media_total",
            "Normalized image media kinds.",
            1,
            type=_enum_label(
                safe_fields.get("media_kind"),
                _OCR_PREPROCESS_MEDIA_KINDS,
            ),
        )
        for flag in ("animated", "resized", "reencoded"):
            _registry.counter(
                "ocr_preprocess_flags_total",
                "Bounded image preprocessing transformation flags.",
                1,
                type=flag,
                status="true" if safe_fields.get(flag) is True else "false",
            )
        return

    if stat_name == "ocr_local_result":
        route = _enum_label(safe_fields.get("route"), _OCR_SCHEDULER_ROUTES)
        status = _enum_label(safe_fields.get("status"), _OCR_LOCAL_STATUSES)
        error = _enum_label(safe_fields.get("error_type"), _OCR_LOCAL_ERRORS)
        _registry.counter(
            "ocr_local_events_total",
            "Bounded local OCR outcomes by fixed route, status, and error.",
            1,
            route=route,
            status=status,
            error_type=error,
        )
        _registry.histogram(
            "ocr_local_duration_seconds",
            "Local OCR execution or prewarm duration.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            route=route,
            status=status,
        )
        for kind, field, allowed in (
            ("lines", "line_count_bucket", _OCR_LOCAL_LINE_BUCKETS),
            ("result_chars", "result_len_bucket", _OCR_LOCAL_RESULT_BUCKETS),
            ("confidence", "confidence_bucket", _OCR_LOCAL_CONFIDENCE_BUCKETS),
        ):
            _registry.counter(
                "ocr_local_buckets_total",
                "Content-free local OCR result buckets.",
                1,
                type=kind,
                status=_enum_label(safe_fields.get(field), allowed),
            )
        _registry.counter(
            "ocr_local_prewarm_state_total",
            "Observed local OCR prewarm state.",
            1,
            status="true" if safe_fields.get("prewarmed") is True else "false",
        )
        return

    if stat_name == "ocr_local_empty_stage_shadow":
        _registry.counter(
            "ocr_local_empty_stage_shadow_events_total",
            "No-effect local OCR empty-stage observations by fixed route and stage.",
            1,
            route=_enum_label(
                safe_fields.get("route"),
                _OCR_SCHEDULER_ROUTES,
            ),
            stage=_enum_label(
                safe_fields.get("stage"),
                _OCR_LOCAL_EMPTY_STAGES,
            ),
            status=(
                "available"
                if safe_fields.get("diagnostic_available") is True
                else "unavailable"
            ),
        )
        return

    if stat_name == "ocr_local_direct_result":
        status = _enum_label(safe_fields.get("status"), _OCR_LOCAL_DIRECT_STATUSES)
        source = _enum_label(
            safe_fields.get("inclusion_source"),
            _OCR_LOCAL_INCLUSION_SOURCES,
        )
        _registry.counter(
            "ocr_local_direct_inclusions_total",
            "Direct prompt local OCR inclusion outcomes by fixed source.",
            1,
            status=status,
            inclusion_source=source,
        )
        _registry.histogram(
            "ocr_local_direct_limits",
            "Bounded local image limit observed for a direct OCR result.",
            _float_value(safe_fields.get("local_limit")),
            buckets=(0, 1, 2, 3, 4),
            status=status,
        )
        _registry.histogram(
            "ocr_local_direct_results",
            "Bounded direct OCR results available inside the prompt wait.",
            _float_value(safe_fields.get("result_count")),
            buckets=(0, 1, 2, 3, 4),
            status=status,
        )
        _registry.counter(
            "ocr_local_direct_semantic_continuations_total",
            "Whether a semantic continuation accompanied the direct local result.",
            1,
            status=(
                "scheduled"
                if safe_fields.get("semantic_continuation") is True
                else "none"
            ),
        )
        _registry.counter(
            "ocr_local_direct_semantic_overlap_total",
            "Whether direct semantic work started before local OCR completed.",
            1,
            status=(
                "true"
                if safe_fields.get("semantic_overlapped") is True
                else "false"
            ),
        )
        return

    if stat_name == "ocr_local_context_update":
        status = _enum_label(
            safe_fields.get("status"),
            _OCR_LOCAL_CONTEXT_STATUSES,
        )
        _registry.counter(
            "ocr_local_context_updates_total",
            "Early background local OCR context update outcomes.",
            1,
            status=status,
        )
        _registry.counter(
            "ocr_local_context_semantic_continuations_total",
            "Whether semantic recognition continued after background local OCR.",
            1,
            status=(
                "scheduled"
                if safe_fields.get("semantic_scheduled") is True
                else "none"
            ),
        )
        _registry.counter(
            "ocr_local_context_result_buckets_total",
            "Content-free background local OCR context size buckets.",
            1,
            status=_enum_label(
                safe_fields.get("result_len_bucket"),
                _OCR_LOCAL_RESULT_BUCKETS,
            ),
        )
        _registry.histogram(
            "ocr_local_context_update_duration_seconds",
            "Early background local OCR context mutation duration.",
            _milliseconds_to_seconds(safe_fields.get("duration_ms")),
            status=status,
        )
        _registry.histogram(
            "ocr_local_context_result_age_seconds",
            "Age of an early background local OCR result at context mutation.",
            _milliseconds_to_seconds(safe_fields.get("result_age_ms")),
            status=status,
        )
        return

    if stat_name == "ocr_semantic_continuation":
        status = _enum_label(
            safe_fields.get("status"),
            _OCR_SEMANTIC_CONTINUATION_STATUSES,
        )
        _registry.counter(
            "ocr_semantic_continuations_total",
            "Progressive direct semantic continuation outcomes.",
            1,
            status=status,
        )
        if "pending_count" in safe_fields:
            _registry.histogram(
                "ocr_semantic_continuation_pending_tasks",
                "Pending semantic continuation tasks at admission.",
                _float_value(safe_fields.get("pending_count")),
                buckets=(0, 1, 2, 4, 8, 16, 32, 64),
                status=status,
            )
        if "result_count" in safe_fields:
            _registry.histogram(
                "ocr_semantic_continuation_results",
                "Bounded semantic continuation result count.",
                _float_value(safe_fields.get("result_count")),
                buckets=(0, 1, 2, 4, 8, 16),
                status=status,
            )
        if "ok_count" in safe_fields:
            _registry.histogram(
                "ocr_semantic_continuation_ok_results",
                "Bounded successful semantic continuation result count.",
                _float_value(safe_fields.get("ok_count")),
                buckets=(0, 1, 2, 4, 8, 16),
                status=status,
            )
        if "duration_ms" in safe_fields:
            _registry.histogram(
                "ocr_semantic_continuation_duration_seconds",
                "Semantic continuation processing duration.",
                _milliseconds_to_seconds(safe_fields.get("duration_ms")),
                status=status,
            )
        if "result_age_ms" in safe_fields:
            _registry.histogram(
                "ocr_semantic_continuation_result_age_seconds",
                "Age of a semantic continuation result at context mutation.",
                _milliseconds_to_seconds(safe_fields.get("result_age_ms")),
                status=status,
            )
        if "updated" in safe_fields:
            _registry.counter(
                "ocr_semantic_continuation_updates_total",
                "Whether semantic continuation updated recent context.",
                1,
                status="true" if safe_fields.get("updated") is True else "false",
            )
        return

    if stat_name == "ocr_background_confidence_shadow":
        phase = _enum_label(
            safe_fields.get("status"),
            _OCR_SEMANTIC_SKIP_SHADOW_STATUSES,
        )
        eligibility_pair = _enum_label(
            safe_fields.get("eligibility_pair"),
            _OCR_BACKGROUND_CONFIDENCE_PAIRS,
        )
        control_reason = _enum_label(
            safe_fields.get("control_reason"),
            _OCR_SEMANTIC_SKIP_REASONS,
        )
        treatment_reason = _enum_label(
            safe_fields.get("treatment_reason"),
            _OCR_SEMANTIC_SKIP_REASONS,
        )
        semantic_status = _enum_label(
            safe_fields.get("semantic_status"),
            _OCR_SEMANTIC_SKIP_SEMANTIC_STATUSES,
        )
        comparison = _enum_label(
            safe_fields.get("comparison"),
            _OCR_SEMANTIC_SKIP_COMPARISONS,
        )
        if phase == "candidate":
            _registry.counter(
                "ocr_background_confidence_shadow_candidates_total",
                "Paired no-effect background confidence Shadow candidates.",
                1,
                eligibility_pair=eligibility_pair,
                control_reason=control_reason,
                treatment_reason=treatment_reason,
            )
            for kind, field, allowed in (
                ("chars", "local_char_bucket", _OCR_SEMANTIC_SKIP_CHAR_BUCKETS),
                ("lines", "local_line_bucket", _OCR_SEMANTIC_SKIP_LINE_BUCKETS),
                ("confidence", "local_confidence_bucket", _OCR_SEMANTIC_SKIP_CONFIDENCE_BUCKETS),
            ):
                _registry.counter(
                    "ocr_background_confidence_shadow_local_buckets_total",
                    "Content-free local buckets for paired confidence Shadow.",
                    1,
                    type=kind,
                    status=_enum_label(safe_fields.get(field), allowed),
                    eligibility_pair=eligibility_pair,
                )
            return
        if phase == "completed":
            _registry.counter(
                "ocr_background_confidence_shadow_completions_total",
                "Paired confidence comparisons after unchanged semantic dispatch.",
                1,
                eligibility_pair=eligibility_pair,
                status=semantic_status,
                comparison=comparison,
            )
            _registry.histogram(
                "ocr_background_confidence_shadow_duration_seconds",
                "Observed semantic duration for paired confidence Shadow.",
                _milliseconds_to_seconds(safe_fields.get("duration_ms")),
                eligibility_pair=eligibility_pair,
                comparison=comparison,
            )
            _registry.counter(
                "ocr_background_confidence_shadow_descriptions_total",
                "Whether the unchanged semantic result contained a description.",
                1,
                status="true" if safe_fields.get("description_present") is True else "false",
                eligibility_pair=eligibility_pair,
            )
            return
        _registry.counter(
            "ocr_background_confidence_shadow_errors_total",
            "Persistent fixed owner errors for the paired confidence Shadow.",
            1,
            error_stage=_enum_label(
                safe_fields.get("error_stage"),
                _OCR_BACKGROUND_CONFIDENCE_ERROR_STAGES,
            ),
        )
        return

    if stat_name == "ocr_direct_local_inclusion_shadow":
        stage = _enum_label(
            safe_fields.get("stage"),
            _OCR_DIRECT_LOCAL_INCLUSION_STAGES,
        )
        status = _enum_label(
            safe_fields.get("status"),
            _OCR_DIRECT_LOCAL_INCLUSION_STATUSES,
        )
        inclusion_source = _enum_label(
            safe_fields.get("inclusion_source"),
            _OCR_LOCAL_INCLUSION_SOURCES,
        )
        _registry.counter(
            "ocr_direct_local_inclusion_shadow_events_total",
            "No-effect direct local OCR inclusion lifecycle events.",
            1,
            stage=stage,
            status=status,
            inclusion_source=inclusion_source,
        )
        if stage in {"prompt_outcome", "late_completion"}:
            if stage == "prompt_outcome":
                _registry.counter(
                    "ocr_direct_local_inclusion_shadow_captures_total",
                    "Observed control and projected local/cache OCR captures.",
                    1,
                    type="control",
                    status=(
                        "captured"
                        if safe_fields.get("control_captured") is True
                        else "missed"
                    ),
                )
            if stage == "late_completion" or status == "completed":
                _registry.counter(
                    "ocr_direct_local_inclusion_shadow_captures_total",
                    "Observed control and projected local/cache OCR captures.",
                    1,
                    type="projected",
                    status=(
                        "captured"
                        if safe_fields.get("projected_captured") is True
                        else "missed"
                    ),
                )
            _registry.histogram(
                "ocr_direct_local_inclusion_shadow_duration_seconds",
                "Total elapsed time from the unchanged direct OCR wait start.",
                _milliseconds_to_seconds(safe_fields.get("duration_ms")),
                stage=stage,
                status=status,
            )
            if safe_fields.get("projected_captured") is True:
                _registry.histogram(
                    "ocr_direct_local_inclusion_shadow_additional_wait_seconds",
                    "Projected treatment-only wait beyond the 1200ms control.",
                    _milliseconds_to_seconds(safe_fields.get("additional_wait_ms")),
                    inclusion_source=inclusion_source,
                )
        if stage == "error":
            _registry.counter(
                "ocr_direct_local_inclusion_shadow_errors_total",
                "Fixed owner failures in the no-effect inclusion Shadow.",
                1,
                error_stage=_enum_label(
                    safe_fields.get("error_stage"),
                    _OCR_DIRECT_LOCAL_INCLUSION_ERROR_STAGES,
                ),
            )
        return

    if stat_name in {
        "ocr_semantic_skip_shadow",
        "ocr_background_semantic_skip_shadow",
    }:
        metric_base = (
            "ocr_background_semantic_skip_shadow"
            if stat_name == "ocr_background_semantic_skip_shadow"
            else "ocr_semantic_skip_shadow"
        )
        phase = _enum_label(safe_fields.get("status"), _OCR_SEMANTIC_SKIP_SHADOW_STATUSES)
        decision = _enum_label(safe_fields.get("decision"), _OCR_SEMANTIC_SKIP_DECISIONS)
        reason = _enum_label(safe_fields.get("reason"), _OCR_SEMANTIC_SKIP_REASONS)
        request_classes = (
            _OCR_BACKGROUND_SEMANTIC_SKIP_REQUEST_CLASSES
            if stat_name == "ocr_background_semantic_skip_shadow"
            else _OCR_SEMANTIC_SKIP_REQUEST_CLASSES
        )
        request_class = _enum_label(
            safe_fields.get("request_class"),
            request_classes,
        )
        semantic_status = _enum_label(
            safe_fields.get("semantic_status"),
            _OCR_SEMANTIC_SKIP_SEMANTIC_STATUSES,
        )
        comparison = _enum_label(
            safe_fields.get("comparison"),
            _OCR_SEMANTIC_SKIP_COMPARISONS,
        )
        if phase == "candidate":
            _registry.counter(
                f"{metric_base}_candidates_total",
                "No-effect semantic skip Shadow candidates by fixed decision and reason.",
                1,
                decision=decision,
                reason=reason,
                request_class=request_class,
            )
            for kind, field, allowed in (
                ("chars", "local_char_bucket", _OCR_SEMANTIC_SKIP_CHAR_BUCKETS),
                ("lines", "local_line_bucket", _OCR_SEMANTIC_SKIP_LINE_BUCKETS),
                ("confidence", "local_confidence_bucket", _OCR_SEMANTIC_SKIP_CONFIDENCE_BUCKETS),
            ):
                _registry.counter(
                    f"{metric_base}_local_buckets_total",
                    "Content-free local-signal buckets for semantic skip Shadow.",
                    1,
                    type=kind,
                    status=_enum_label(safe_fields.get(field), allowed),
                    decision=decision,
                )
        else:
            _registry.counter(
                f"{metric_base}_completions_total",
                "No-effect semantic skip Shadow comparisons after unchanged semantic dispatch.",
                1,
                decision=decision,
                status=semantic_status,
                comparison=comparison,
            )
            _registry.histogram(
                f"{metric_base}_duration_seconds",
                "Observed semantic continuation duration for Shadow candidates.",
                _milliseconds_to_seconds(safe_fields.get("duration_ms")),
                decision=decision,
                comparison=comparison,
            )
            _registry.counter(
                f"{metric_base}_descriptions_total",
                "Whether the unchanged semantic result contained a description.",
                1,
                status="true" if safe_fields.get("description_present") is True else "false",
                decision=decision,
            )
        return

    if stat_name in {"ocr_scheduler_wait", "ocr_scheduler_task", "ocr_scheduler_context_update"}:
        route = _enum_label(safe_fields.get("route"), _OCR_SCHEDULER_ROUTES)
        default_stage = {
            "ocr_scheduler_wait": "unknown",
            "ocr_scheduler_task": "task",
            "ocr_scheduler_context_update": "context_update",
        }[stat_name]
        stage = _enum_label(safe_fields.get("stage") or default_stage, _OCR_SCHEDULER_STAGES)
        status = _enum_label(safe_fields.get("status"), _OCR_SCHEDULER_STATUSES)
        _registry.counter(
            "ocr_scheduler_events_total",
            "Bounded OCR scheduler admissions and drops by stage, route, and status.",
            1,
            stage=stage,
            route=route,
            status=status,
        )
        if stat_name == "ocr_scheduler_wait":
            _registry.histogram(
                "ocr_scheduler_queue_wait_seconds",
                "Time OCR work waited for bounded stage admission.",
                _milliseconds_to_seconds(safe_fields.get("queue_wait_ms")),
                stage=stage,
                route=route,
                status=status,
            )
        if stat_name == "ocr_scheduler_task":
            _registry.histogram(
                "ocr_scheduler_pending_tasks",
                "Pending OCR event tasks observed when applying task admission.",
                _float_value(safe_fields.get("pending_count")),
                buckets=(0, 1, 2, 4, 8, 16, 32, 64),
                route=route,
                status=status,
            )
        if stat_name == "ocr_scheduler_context_update":
            _registry.histogram(
                "ocr_scheduler_context_result_age_seconds",
                "Age of OCR context results rejected or admitted for mutation.",
                _milliseconds_to_seconds(safe_fields.get("result_age_ms")),
                route=route,
                status=status,
            )
        return

    if stat_name == "ocr_direct_prompt_wait":
        status = _sanitize_label_value(safe_fields.get("status") or "unknown")
        _registry.counter(
            "ocr_direct_prompt_waits_total",
            "Direct prompt OCR wait outcomes by status.",
            1,
            status=status,
        )
        _registry.histogram(
            "ocr_direct_prompt_wait_seconds",
            "Time direct prompt construction waited for OCR in seconds.",
            _milliseconds_to_seconds(safe_fields.get("wait_ms")),
            status=status,
        )
        _registry.histogram(
            "ocr_direct_prompt_timeout_seconds",
            "Configured direct prompt OCR wait deadline in seconds.",
            _milliseconds_to_seconds(safe_fields.get("timeout_ms")),
            status=status,
        )
        return

    if stat_name == "send_group_msg" and safe_fields.get("ok") is False:
        _registry.counter(
            "errors_total",
            "Errors observed by bridge component.",
            1,
            component="onebot",
            error_type=_sanitize_label_value(safe_fields.get("onebot_status") or safe_fields.get("status_code") or "send_failed"),
        )
        return

    if stat_name == "queue_event":
        _set_queue_gauges_from_fields(safe_fields)
        if safe_fields.get("coalesced"):
            try:
                merged_count = max(1.0, float(safe_fields.get("merged_count") or 1))
            except (TypeError, ValueError):
                merged_count = 1.0
            _registry.counter(
                "queue_events_total",
                "Reply queue events by type and status.",
                merged_count,
                type=_sanitize_label_value(safe_fields.get("kind") or "direct"),
                status="coalesced",
                group_id=safe_fields.get("group_id"),
            )
        if not safe_fields.get("queued", True):
            _registry.counter(
                "errors_total",
                "Errors observed by bridge component.",
                1,
                component="queue",
                error_type=_sanitize_label_value(safe_fields.get("reason") or "queue_rejected"),
            )
        return

    if stat_name in {"reply_intent_dequeued", "reply_worker_started", "reply_worker_drained"}:
        _set_queue_gauges_from_fields(safe_fields)
        if int(float(safe_fields.get("error_count") or 0)) > 0:
            _registry.counter(
                "errors_total",
                "Errors observed by bridge component.",
                int(float(safe_fields.get("error_count") or 1)),
                component="queue",
                error_type="worker_error",
            )
        return

    if stat_name == "context_compaction":
        set_context_messages(safe_fields.get("group_id"), safe_fields.get("recent_context_count") or 0)
        return


def record_queue_size(group_id: Any, kind: str, size: int | float) -> None:
    _registry.gauge(
        "queue_size",
        "Current reply queue depth by type.",
        float(size or 0),
        group_id=group_id,
        type=_sanitize_label_value(kind),
    )


def set_context_messages(group_id: Any, count: int | float) -> None:
    _registry.gauge(
        "context_messages",
        "Current recent-context message count.",
        float(count or 0),
        group_id=group_id,
    )


def record_style_learning(status: Any, mode: Any) -> None:
    """Record aggregate-only style-learning activity without identifiers."""
    safe_status = _enum_label(
        status,
        frozenset({"stored", "filtered", "disabled", "busy", "error", "queued"}),
    )
    safe_mode = _enum_label(
        mode,
        frozenset({"disabled", "observe", "inject"}),
        default="observe",
    )
    _registry.counter(
        "style_learning_events_total",
        "Aggregate group-style learning events by fixed status and mode.",
        1,
        status=safe_status,
        mode=safe_mode,
    )


def record_user_style_learning(status: Any, mode: Any) -> None:
    """Record bounded per-user preference activity without any user label."""
    safe_status = _enum_label(
        status,
        frozenset({"stored", "filtered", "disabled", "busy", "error", "queued"}),
    )
    safe_mode = _enum_label(
        mode,
        frozenset({"disabled", "observe", "inject"}),
        default="observe",
    )
    _registry.counter(
        "user_style_learning_events_total",
        "Bounded interaction-preference learning events by fixed status and mode.",
        1,
        status=safe_status,
        mode=safe_mode,
    )


def record_feedback_learning(status: Any, mode: Any, signal: Any = "none") -> None:
    """Record one bounded feedback outcome without content or identities."""
    safe_status = _enum_label(
        status,
        frozenset({
            "disabled", "unrelated", "ignored", "observed", "applied",
            "repair_tracked", "busy", "error", "queued", "expired", "dropped",
            "echo_held", "echo_adopted",
        }),
    )
    safe_mode = _enum_label(mode, frozenset({"disabled", "observe", "apply"}), default="observe")
    safe_signal = _enum_label(
        signal,
        frozenset({
            "none", "explicit_approval", "positive_continuation", "positive_quote",
            "admin_reinforce", "explicit_correction", "preference_rejection",
            "admin_disable", "message_deletion", "naturalness_repair",
            "ambiguous_laughter", "ambiguous_followup", "ambiguous_silence",
            "ambiguous_topic_change", "ambiguous_acknowledgement", "ambiguous_activity",
        }),
        default="none",
    )
    _registry.counter(
        "feedback_learning_events_total",
        "Bounded style-feedback outcomes by fixed mode, signal, and status.",
        1,
        mode=safe_mode,
        signal=safe_signal,
        status=safe_status,
    )


def set_feedback_learning_summary(*, pending: Any, expired: Any, dropped: Any, tasks: Any) -> None:
    """Publish bounded aggregate feedback state without labels or identifiers."""
    for name, value in (
        ("feedback_learning_pending", pending),
        ("feedback_learning_expired_total", expired),
        ("feedback_learning_dropped_total", dropped),
        ("feedback_learning_tasks", tasks),
    ):
        try:
            bounded = max(0, min(1_000_000, int(value or 0)))
        except (TypeError, ValueError):
            bounded = 0
        _registry.gauge(name, "Bounded aggregate feedback-learning runtime state.", bounded)


def record_feedback_repair_bucket(bucket: Any) -> None:
    safe = _enum_label(bucket, frozenset({"none", "one", "repeated", "high"}), default="none")
    _registry.counter(
        "feedback_learning_repair_streak_bucket",
        "Observed bounded feedback repair-streak bucket.",
        1,
        status=safe,
    )


def record_session_rhythm(status: Any) -> None:
    """Record one content-free ephemeral-rhythm runtime outcome."""
    safe_status = _enum_label(
        status,
        frozenset({"observed", "blocked", "disabled", "error"}),
    )
    _registry.counter(
        "session_rhythm_events_total",
        "Aggregate ephemeral session-rhythm events by fixed status.",
        1,
        status=safe_status,
    )


def record_participation_shadow_error() -> None:
    """Record one fixed Shadow failure without content or identifiers."""
    _registry.counter(
        "participation_shadow_errors_total",
        "Aggregate participation Shadow observer or telemetry failures.",
        1,
    )


def record_participation_shadow_observation(value: Any) -> None:
    """Export one trusted aggregate-only A4/A5 Shadow comparison."""
    a4 = getattr(value, "a4", None)
    a5 = getattr(value, "a5", None)
    role = getattr(value, "social_role", None)
    production_speak = getattr(value, "production_speak", None)
    latency_ms = getattr(value, "latency_ms", None)
    agreement = _enum_label(
        getattr(value, "agreement_cell", None),
        _PARTICIPATION_SHADOW_AGREEMENTS,
    )
    if production_speak is not True and production_speak is not False:
        return
    if a4 is None or a5 is None:
        return
    decisions = (("a4", a4), ("a5", a5))
    _registry.counter(
        "participation_shadow_observations_total",
        "Aggregate opt-in participation Shadow observations.",
        1,
    )
    _registry.counter(
        "participation_shadow_agreement_total",
        "A4/A5 speak-silence agreement cells.",
        1,
        status=agreement,
    )
    for arm, decision in decisions:
        safe_arm = _enum_label(arm, _PARTICIPATION_SHADOW_ARMS)
        speak = getattr(decision, "speak", None) is True
        _registry.counter(
            "participation_shadow_speak_total",
            "Participation Shadow speak decisions by fixed arm.",
            1 if speak else 0,
            type=safe_arm,
        )
        _registry.counter(
            "participation_shadow_production_alignment_total",
            "Shadow-arm alignment with the unchanged production heuristic.",
            1,
            type=safe_arm,
            status="aligned" if speak is production_speak else "misaligned",
        )
        _registry.counter(
            "participation_shadow_reason_total",
            "Participation Shadow fixed decision reasons by arm.",
            1,
            type=safe_arm,
            reason=_enum_label(
                getattr(getattr(decision, "reason", None), "value", None),
                _PARTICIPATION_SHADOW_REASONS,
            ),
        )
    _registry.counter(
        "participation_shadow_role_total",
        "Revised immediate social roles observed in Shadow.",
        1,
        status=_enum_label(getattr(role, "value", None), _PARTICIPATION_SHADOW_ROLES),
    )
    if getattr(a4, "speak", None) is True and getattr(a5, "speak", None) is False:
        _registry.counter(
            "participation_shadow_interventions_total",
            "A5 interventions relative to A4.",
            1,
            action="silence",
        )
    if getattr(a4, "speak", None) is False and getattr(a5, "speak", None) is True:
        _registry.counter(
            "participation_shadow_interventions_total",
            "A5 interventions relative to A4.",
            1,
            action="addition",
        )
    if getattr(a4, "reply_act", None) is not getattr(a5, "reply_act", None):
        _registry.counter(
            "participation_shadow_decision_disagreements_total",
            "A4/A5 structured decision disagreements.",
            1,
            type="reply_act",
        )
    if getattr(a4, "addressee", None) is not getattr(a5, "addressee", None):
        _registry.counter(
            "participation_shadow_decision_disagreements_total",
            "A4/A5 structured decision disagreements.",
            1,
            type="addressee",
        )
    _registry.histogram(
        "participation_shadow_decision_latency_seconds",
        "Bounded participation Shadow decision latency.",
        min(60.0, _milliseconds_to_seconds(latency_ms)),
        buckets=(0.001, 0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 1.0, 60.0),
    )


def record_social_action_shadow_error() -> None:
    """Record one fixed social-action Shadow failure."""
    _registry.counter(
        "social_action_shadow_errors_total",
        "Aggregate social-action Shadow projection or telemetry failures.",
        1,
    )


def record_social_action_shadow_observation(value: Any) -> None:
    """Export one trusted content-free fixed-speak brief comparison."""
    eligible = getattr(value, "eligible", None)
    production_speak = getattr(value, "production_speak", None)
    eligibility = _enum_label(
        getattr(value, "eligibility_reason", None),
        _SOCIAL_ACTION_SHADOW_ELIGIBILITY,
    )
    latency_ms = getattr(value, "latency_ms", None)
    if type(eligible) is not bool or type(production_speak) is not bool:
        return
    _registry.counter(
        "social_action_shadow_observations_total",
        "Aggregate fixed-speak social-action Shadow observations.",
        1,
    )
    _registry.counter(
        "social_action_shadow_eligibility_total",
        "A5 speak eligibility for social-action projection.",
        1,
        status=eligibility,
    )
    _registry.histogram(
        "social_action_shadow_latency_seconds",
        "Bounded social-action Shadow comparison latency.",
        min(60.0, _milliseconds_to_seconds(latency_ms)),
        buckets=(0.001, 0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 1.0, 60.0),
    )
    if not eligible:
        return
    stratum = _enum_label(
        getattr(value, "production_stratum", None),
        _SOCIAL_ACTION_SHADOW_STRATA,
    )
    _registry.counter(
        "social_action_shadow_production_stratum_total",
        "Unchanged production-speak stratum among A5-speak windows.",
        1,
        status=stratum,
    )
    for arm, attribute in (("control", "control_mode"), ("treatment", "treatment_mode")):
        mode = getattr(getattr(value, attribute, None), "value", None)
        _registry.counter(
            "social_action_shadow_mode_total",
            "Control and treatment reply-mode distributions.",
            1,
            type=arm,
            mode=_enum_label(mode, _SOCIAL_ACTION_SHADOW_MODES),
        )
    changed_fields = getattr(value, "changed_fields", ())
    if type(changed_fields) is tuple:
        for name in changed_fields:
            safe_name = _enum_label(name, _SOCIAL_ACTION_SHADOW_FIELDS)
            if safe_name != "unknown":
                _registry.counter(
                    "social_action_shadow_field_changes_total",
                    "ReplyBrief fields changed by the social-action projection.",
                    1,
                    type=safe_name,
                )
    for name, attribute in (
        ("brief", "brief_exact_match"),
        ("social_action", "social_action_exact_match"),
    ):
        matched = getattr(value, attribute, None) is True
        _registry.counter(
            "social_action_shadow_exact_match_total",
            "Exact control/treatment equality by fixed comparison scope.",
            1,
            type=name,
            status="match" if matched else "mismatch",
        )
    _registry.counter(
        "social_action_shadow_role_action_consistency_total",
        "Frozen immediate-role and projected-action consistency.",
        1,
        status=(
            "consistent"
            if getattr(value, "role_action_consistent", None) is True
            else "inconsistent"
        ),
    )


def record_role_action_shadow_error() -> None:
    """Record one fixed role-action reconciliation Shadow failure."""
    _registry.counter(
        "role_action_shadow_errors_total",
        "Aggregate role-action Shadow projection or telemetry failures.",
        1,
    )


def record_role_action_shadow_observation(value: Any) -> None:
    """Export one trusted aggregate-only role-action comparison."""
    production_speak = getattr(value, "production_speak", None)
    role = getattr(getattr(value, "social_role", None), "value", None)
    outcome = getattr(value, "outcome", None)
    latency_ms = getattr(value, "latency_ms", None)
    if type(production_speak) is not bool:
        return
    _registry.counter(
        "role_action_shadow_observations_total",
        "Aggregate role-action reconciliation Shadow observations.",
        1,
    )
    _registry.counter(
        "role_action_shadow_production_stratum_total",
        "Unchanged production-speak stratum for role-action observations.",
        1,
        status=_enum_label(
            getattr(value, "production_stratum", None),
            _ROLE_ACTION_SHADOW_STRATA,
        ),
    )
    _registry.counter(
        "role_action_shadow_role_total",
        "Fixed immediate social roles in role-action observations.",
        1,
        status=_enum_label(role, _ROLE_ACTION_SHADOW_ROLES),
    )
    _registry.counter(
        "role_action_shadow_outcome_total",
        "Frozen role-action reconciliation outcomes.",
        1,
        status=_enum_label(outcome, _ROLE_ACTION_SHADOW_OUTCOMES),
    )
    for arm, attribute in (("control", "control_mode"), ("treatment", "treatment_mode")):
        mode = getattr(getattr(value, attribute, None), "value", None)
        if arm == "treatment" and mode is None:
            continue
        _registry.counter(
            "role_action_shadow_mode_total",
            "Control and reconciled treatment mode distributions.",
            1,
            type=arm,
            mode=_enum_label(mode, _ROLE_ACTION_SHADOW_MODES),
        )
    changed_fields = getattr(value, "changed_fields", ())
    if type(changed_fields) is tuple:
        for name in changed_fields:
            safe_name = _enum_label(name, _ROLE_ACTION_SHADOW_FIELDS)
            if safe_name != "unknown":
                _registry.counter(
                    "role_action_shadow_field_changes_total",
                    "ReplyBrief fields changed by role-action reconciliation.",
                    1,
                    type=safe_name,
                )
    for stage, attribute in (
        ("before", "before_consistent"),
        ("after", "after_consistent"),
    ):
        _registry.counter(
            "role_action_shadow_consistency_total",
            "Role-action consistency before and after reconciliation.",
            1,
            stage=stage,
            status=(
                "consistent"
                if getattr(value, attribute, None) is True
                else "inconsistent"
            ),
        )
    _registry.histogram(
        "role_action_shadow_latency_seconds",
        "Bounded role-action reconciliation Shadow latency.",
        min(60.0, _milliseconds_to_seconds(latency_ms)),
        buckets=(0.001, 0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 1.0, 60.0),
    )


def record_language_realization_shadow_error() -> None:
    """Record one fixed language-realization Shadow failure."""
    _registry.counter(
        "language_realization_shadow_errors_total",
        "Aggregate language-realization Shadow runtime or telemetry failures.",
        1,
    )


def record_language_realization_shadow_observation(value: Any) -> None:
    """Export one trusted content-free fixed-decision language pair."""
    order = _enum_label(
        getattr(value, "order", None),
        _LANGUAGE_REALIZATION_SHADOW_ORDERS,
    )
    outcome = _enum_label(
        getattr(value, "outcome", None),
        _LANGUAGE_REALIZATION_SHADOW_OUTCOMES,
    )
    control = getattr(value, "control", None)
    treatment = getattr(value, "treatment", None)
    if control is None or treatment is None:
        return
    _registry.counter(
        "language_realization_shadow_observations_total",
        "Aggregate no-send fixed-decision language-realization pairs.",
        1,
    )
    _registry.counter(
        "language_realization_shadow_outcome_total",
        "Deterministic paired language-realization outcomes.",
        1,
        status=outcome,
    )
    _registry.counter(
        "language_realization_shadow_order_total",
        "Balanced control-first and treatment-first pair order.",
        1,
        status=order,
    )
    for assessment in (control, treatment):
        arm = _enum_label(
            getattr(getattr(assessment, "arm", None), "value", None),
            _LANGUAGE_REALIZATION_SHADOW_ARMS,
        )
        generated = getattr(assessment, "generated", None)
        accepted = getattr(assessment, "accepted", None)
        if type(generated) is not bool or type(accepted) is not bool:
            continue
        _registry.counter(
            "language_realization_shadow_generation_total",
            "Model generation completion by fixed language arm.",
            1,
            type=arm,
            status="succeeded" if generated else "failed",
        )
        _registry.counter(
            "language_realization_shadow_acceptance_total",
            "Deterministic language contract acceptance by fixed arm.",
            1,
            type=arm,
            status="accepted" if accepted else "flagged",
        )
        _registry.counter(
            "language_realization_shadow_guard_reason_total",
            "Naturalness guard reasons by fixed language arm.",
            1,
            type=arm,
            reason=_enum_label(
                getattr(getattr(assessment, "guard_reason", None), "value", None),
                _NATURALNESS_REASONS,
            ),
        )
        _registry.counter(
            "language_realization_shadow_length_total",
            "Generated output length buckets by fixed language arm.",
            1,
            type=arm,
            status=_enum_label(
                getattr(assessment, "length_bucket", None),
                _LANGUAGE_REALIZATION_SHADOW_LENGTHS,
            ),
        )
        failures = getattr(assessment, "failures", ())
        if type(failures) is tuple:
            for failure in failures:
                reason = _enum_label(
                    getattr(failure, "value", None),
                    _LANGUAGE_REALIZATION_SHADOW_FAILURES,
                )
                if reason != "unknown":
                    _registry.counter(
                        "language_realization_shadow_failure_total",
                        "Deterministic failure families by fixed language arm.",
                        1,
                        type=arm,
                        reason=reason,
                    )
        try:
            hard_count = max(0, min(32, int(getattr(assessment, "hard_failure_count", 0))))
        except (TypeError, ValueError):
            hard_count = 0
        _registry.counter(
            "language_realization_shadow_hard_failures_total",
            "Hard boundary failures by fixed language arm.",
            hard_count,
            type=arm,
        )
    _registry.histogram(
        "language_realization_shadow_latency_seconds",
        "Bounded paired language-realization model latency.",
        min(120.0, _milliseconds_to_seconds(getattr(value, "pair_latency_ms", None))),
        buckets=(0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0),
    )


def _set_session_band(name: str, value: Any, allowed: frozenset[str]) -> None:
    normalized = _enum_label(value, allowed)
    for band in sorted(allowed):
        _registry.gauge(
            "session_rhythm_state",
            "Current aggregate session-rhythm state by fixed band.",
            1.0 if band == normalized else 0.0,
            type=name,
            status=band,
        )


def set_session_rhythm_summary(
    *,
    enabled: Any,
    state: dict[str, Any],
    tracker: dict[str, Any],
) -> None:
    """Publish bounded count/band/boolean gauges without group or content labels."""
    safe_state = state if type(state) is dict else {}
    safe_tracker = tracker if type(tracker) is dict else {}
    _registry.gauge(
        "session_rhythm_enabled",
        "Whether ephemeral session rhythm is enabled for the observed path.",
        1.0 if enabled is True else 0.0,
    )
    for key in ("group_state_count", "expired_count", "topic_reset_count"):
        try:
            count = max(0, min(2**31 - 1, int(safe_tracker.get(key) or 0)))
        except (TypeError, ValueError):
            count = 0
        _registry.gauge(
            f"session_rhythm_{key}",
            "Content-free bounded session-rhythm tracker count.",
            float(count),
        )
    _set_session_band("tempo", safe_state.get("tempo"), frozenset({"quiet", "steady", "rapid"}))
    _set_session_band(
        "participation", safe_state.get("participation"),
        frozenset({"solo", "small", "crowded"}),
    )
    _set_session_band(
        "message_length", safe_state.get("message_length"),
        frozenset({"short", "normal", "long"}),
    )
    _set_session_band(
        "expressiveness", safe_state.get("expressiveness"),
        frozenset({"sparse", "normal", "high"}),
    )
    _set_session_band(
        "topic_heat", safe_state.get("topic_heat"),
        frozenset({"cool", "warm", "hot"}),
    )
    _set_session_band(
        "emotional_temperature", safe_state.get("emotional_temperature"),
        frozenset({"cool", "warm", "heated"}),
    )
    _set_session_band(
        "freshness", safe_state.get("freshness"),
        frozenset({"fresh", "expiring", "expired"}),
    )
    _set_session_band(
        "confidence", safe_state.get("confidence"),
        frozenset({"low", "medium", "high"}),
    )
    observation_bucket = safe_state.get("observation_count_bucket")
    if observation_bucket == "9+":
        observation_bucket = "9_plus"
    _set_session_band(
        "observation_count", observation_bucket,
        frozenset({"0", "1-4", "5-8", "9_plus"}),
    )
    for key in ("active", "serious_sensitive_clamp", "recent_bot_participation"):
        _registry.gauge(
            f"session_rhythm_{key}",
            "Content-free session-rhythm boolean.",
            1.0 if safe_state.get(key) is True else 0.0,
        )


def _set_queue_gauges_from_fields(fields: dict[str, Any]) -> None:
    group_id = fields.get("group_id")
    if "direct_queue_size" in fields:
        record_queue_size(group_id, "direct", fields.get("direct_queue_size") or 0)
    if "proactive_queue_size" in fields:
        record_queue_size(group_id, "proactive", fields.get("proactive_queue_size") or 0)
    if "queue_size" in fields and "direct_queue_size" not in fields and "proactive_queue_size" not in fields:
        record_queue_size(group_id, fields.get("kind") or "unknown", fields.get("queue_size") or 0)


def _route_result(route: str, fields: dict[str, Any]) -> str:
    if fields.get("queued") is True:
        return "queued"
    if fields.get("queued") is False:
        return "not_queued"
    if route == "ignored":
        return _sanitize_label_value(fields.get("reason") or "ignored")
    if fields.get("ok") is False:
        return "error"
    return "selected"


def _reply_type(stat_name: str, fields: dict[str, Any]) -> str:
    if stat_name.startswith("direct"):
        return "direct"
    if stat_name.startswith("proactive"):
        return "proactive"
    return _sanitize_label_value(fields.get("command") or "command")


def _reply_status(stat_name: str, fields: dict[str, Any]) -> str:
    if fields.get("suppressed_duplicate") or fields.get("ignored") == "duplicate_outbound":
        return "duplicate_suppressed"
    if fields.get("generation_failed"):
        return "generation_failed"
    if fields.get("send_failed") or fields.get("error") == "send_failed":
        return "send_failed"
    if fields.get("replied") or fields.get("sent") or fields.get("proactive_replied"):
        return "sent"
    if fields.get("skipped") or fields.get("ignored"):
        return _skip_status(fields)
    if fields.get("ok") is False:
        return "error"
    return "ok"


def _skip_status(fields: dict[str, Any]) -> str:
    reason = _sanitize_label_value(fields.get("ignored") or fields.get("reason") or fields.get("blocked") or "skipped")
    known = {
        "direct_pending",
        "stale",
        "proactive_model_skipped",
        "proactive_revalidated_blocked",
        "proactive_revalidated_score_low",
        "proactive_search_disabled",
        "proactive_search_failed",
        "duplicate_suppressed",
        "skipped",
    }
    return reason if reason in known else "skipped"


def _model_call_type(fields: dict[str, Any]) -> str:
    transport = _sanitize_label_value(fields.get("transport") or "http")
    phase = _sanitize_label_value(fields.get("phase") or ("fallback" if "fallback" in str(fields.get("purpose") or "").lower() else "primary"))
    if phase not in {"primary", "fallback"}:
        phase = "primary"
    return _sanitize_label_value(f"{transport}_{phase}")


def _observe_reply_stage(reply_type: str, status: str, component: str, duration_ms: Any) -> None:
    if duration_ms in (None, ""):
        return
    _registry.histogram(
        "reply_stage_duration_seconds",
        "Reply pipeline stage duration in seconds.",
        _milliseconds_to_seconds(duration_ms),
        type=reply_type,
        status=status,
        component=component,
    )


def _send_status(fields: dict[str, Any]) -> str:
    if fields.get("suppressed_duplicate"):
        return "duplicate_suppressed"
    if fields.get("ok") is True:
        return "ok"
    if fields.get("ok") is False:
        return "error"
    return "unknown"


def _operation_status(fields: dict[str, Any]) -> str:
    if fields.get("ok") is True:
        return "ok"
    if fields.get("ok") is False:
        error = _sanitize_label_value(fields.get("error") or fields.get("reason") or "error")
        if error in {"timeout", "timeoutexpired"}:
            return "timeout"
        if error in {"model_empty_output", "malformed_response"}:
            return "empty"
        return "error"
    return "unknown"


def _ocr_type(stat_name: str, fields: dict[str, Any]) -> str:
    if stat_name == "ocr_route_result":
        route = _sanitize_label_value(fields.get("route") or "unknown")
        return _sanitize_label_value(f"route_{route}")
    if stat_name == "ocr_fetch_result":
        return "fetch"
    if stat_name == "ocr_provider_result":
        return "provider"
    return "unknown"


def _ocr_status(stat_name: str, fields: dict[str, Any]) -> str:
    if stat_name == "ocr_route_result" and not fields.get("enabled", True):
        return "disabled"
    if int(float(fields.get("skipped_count") or 0)) > 0 and int(float(fields.get("ok_count") or 0)) == 0:
        return "skipped"
    if int(float(fields.get("error_count") or 0)) > 0:
        return "error"
    return _sanitize_label_value(fields.get("status") or ("ok" if fields.get("ok", True) else "error"))


def _float_value(value: Any) -> float:
    try:
        return max(0.0, float(value or 0.0))
    except Exception:
        return 0.0


def _milliseconds_to_seconds(value: Any) -> float:
    return _float_value(value) / 1000.0
