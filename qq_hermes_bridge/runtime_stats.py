"""Content-safe runtime analytics helpers for the QQ bot bridge.

This module intentionally records labels, lengths, counters, statuses and hashes
only. Raw messages, replies, prompts, model output, tokens and responses should
not enter the runtime analytics stream.
"""
from __future__ import annotations

import hashlib
import math
import re
import time
from collections import Counter
from typing import Any, Callable

from .ocr_local_empty_shadow import NATIVE_COHORT_STAT
from . import model_usage

UNSAFE_FIELD_FRAGMENTS = {
    "message",
    "text",
    "reply",
    "prompt",
    "profile",
    "query",
    "ocr",
    "image_url",
    "url",
    "stdout",
    "stderr",
    "token",
    "cookie",
    "qr",
    "password",
    "secret",
    "authorization",
    "response",
}

SAFE_VALUE_TYPES = (str, int, float, bool, type(None))
SAFE_FIELD_NAMES = {
    "message_type",
    "reply_to_bot",
    "text_len",
    "text_len_bucket",
    "query_len",
    "query_len_bucket",
    "output_len_bucket",
    "result_len_bucket",
    "duration_bucket",
    "queue_wait_bucket",
    "e2e_bucket",
    "prompt_build_ms",
    "prompt_profile",
    "direct_model_profile",
    "prompt_section_count",
    "prompt_truncated_count",
    "total_budget_chars",
    "total_truncated",
    "has_non_text",
    "segment_types",
    "ocr_enabled",
    "ocr_route",
    "ocr_status",
}
SAFE_LABEL_REPLACEMENTS = str.maketrans({" ": "_", "/": "_", "\\": "_", ":": "_"})
SEARCH_REPLY_QUALITY_SAFE_FIELDS = frozenset({
    "route",
    "assessment_status",
    "followup_attempted",
    "page_fetched",
    "source_count_bucket",
    "trace_mode",
    "trace_attached",
    "artifact_stripped",
    "false_refusal_proxy",
})
SEARCH_REPLY_QUALITY_ENUMS = {
    "route": frozenset({"direct", "proactive", "unknown"}),
    "assessment_status": frozenset({"sufficient", "qualified", "insufficient", "conflicting", "unknown"}),
    "source_count_bucket": frozenset({"0", "1", "2", "3-5", "6-10", "unknown"}),
    "trace_mode": frozenset({"none", "requested", "high_risk", "unknown"}),
}
SEARCH_REPLY_QUALITY_BOOLEANS = frozenset({
    "followup_attempted", "page_fetched", "trace_attached", "artifact_stripped",
    "false_refusal_proxy",
})
FEEDBACK_LEARNING_SAFE_FIELDS = frozenset({"status", "mode", "signal"})
FEEDBACK_LEARNING_ENUMS = {
    "status": frozenset({
        "disabled", "unrelated", "ignored", "observed", "applied", "repair_tracked",
        "busy", "error", "queued", "expired", "dropped", "echo_held", "echo_adopted", "unknown",
    }),
    "mode": frozenset({"disabled", "observe", "apply", "unknown"}),
    "signal": frozenset({
        "none", "explicit_approval", "positive_continuation", "positive_quote",
        "admin_reinforce", "explicit_correction", "preference_rejection", "admin_disable",
        "message_deletion", "naturalness_repair", "ambiguous_laughter", "ambiguous_followup",
        "ambiguous_silence", "ambiguous_topic_change", "ambiguous_acknowledgement",
        "ambiguous_activity", "unknown",
    }),
}
BACKGROUND_FACT_CANDIDATE_SAFE_FIELDS = frozenset({"status"})
BACKGROUND_FACT_CANDIDATE_ENUMS = {
    "status": frozenset({"disabled", "filtered", "queued", "busy", "error", "unknown"}),
}
BACKGROUND_FACT_LEARNING_SAFE_FIELDS = frozenset({
    "status", "phase", "batch_size", "proposal_count", "stored_count",
    "rejected_count", "eligible_count", "duration_ms", "duration_bucket",
})
BACKGROUND_FACT_LEARNING_ENUMS = {
    "phase": frozenset({"wait", "completion", "unknown"}),
    "status": frozenset({
        "filtered", "stored", "empty", "duplicate", "rejected_secret",
        "malformed", "provider_error", "storage_error", "timeout",
        "cancelled", "error", "unknown",
    }),
}
BACKGROUND_FACT_RETRIEVAL_SAFE_FIELDS = frozenset({
    "route", "status", "candidate_count", "selected_count",
    "rendered_chars", "consumed", "duration_ms", "duration_bucket",
})
BACKGROUND_FACT_RETRIEVAL_ENUMS = {
    "route": frozenset({"direct", "proactive", "unknown"}),
    "status": frozenset({"selected", "empty", "missing", "invalid", "error", "unknown"}),
}
EPISODIC_MEMORY_CANDIDATE_SAFE_FIELDS = frozenset({"status"})
EPISODIC_MEMORY_CANDIDATE_ENUMS = {
    "status": frozenset({"disabled", "filtered", "queued", "busy", "error", "unknown"}),
}
EPISODIC_MEMORY_LEARNING_SAFE_FIELDS = frozenset({
    "status", "batch_size", "stored_count", "duplicate_count",
    "abstained_count", "rejected_count", "error_count", "duration_ms",
    "duration_bucket",
})
EPISODIC_MEMORY_LEARNING_ENUMS = {
    "status": frozenset({
        "stored", "duplicate", "abstained", "rejected", "cancelled",
        "error", "unknown",
    }),
}
EPISODIC_MEMORY_RECONCILIATION_CANDIDATE_SAFE_FIELDS = frozenset({"status"})
EPISODIC_MEMORY_RECONCILIATION_CANDIDATE_ENUMS = {
    "status": frozenset({
        "disabled", "filtered", "queued", "coalesced", "busy", "error",
        "unknown",
    }),
}
EPISODIC_MEMORY_RECONCILIATION_SAFE_FIELDS = frozenset({
    "status", "scanned_count", "stored_count", "upgraded_count",
    "duplicate_count", "filtered_count", "abstained_count",
    "rejected_count", "error_count", "projection_reset_count",
    "more_available", "content_hidden", "identifiers_hidden", "duration_ms",
    "duration_bucket",
})
EPISODIC_MEMORY_RECONCILIATION_ENUMS = {
    "status": frozenset({
        "stored", "duplicate", "filtered", "partial", "empty",
        "unavailable", "cancelled", "error", "unknown",
    }),
}
EPISODIC_MEMORY_PROJECTION_CANDIDATE_SAFE_FIELDS = frozenset({"status"})
EPISODIC_MEMORY_PROJECTION_CANDIDATE_ENUMS = {
    "status": frozenset({"disabled", "filtered", "queued", "busy", "error", "unknown"}),
}
EPISODIC_MEMORY_PROJECTION_SAFE_FIELDS = frozenset({
    "status", "candidate_count", "attempted_count", "stored_count",
    "duplicate_count", "rejected_count", "error_count", "source_count",
    "item_count", "duration_ms", "duration_bucket",
    "recovered_count", "retry_exhausted_count", "legacy_unknown_count",
})
EPISODIC_MEMORY_PROJECTION_ENUMS = {
    "status": frozenset({
        "stored", "duplicate", "rejected", "empty", "cancelled", "error",
        "unknown",
    }),
}
SEARCH_STAGE_SAFE_FIELDS = frozenset({"stage", "outcome", "attempt_count", "attempt_count_bucket"})
SEARCH_STAGE_ENUMS = {
    "stage": frozenset({"primary", "assist", "fallback", "deepseek", "page_fetch", "followup", "final", "unknown"}),
    "outcome": frozenset({"skipped", "ok", "failed", "timeout", "cache_hit", "unknown"}),
    "attempt_count_bucket": frozenset({"0", "1", "2", "3-4", "5-8", "9-16", "17+", "unknown"}),
}
SEARCH_ORCHESTRATION_SAFE_FIELDS = frozenset({
    "orchestrator_mode",
    "orchestrator_status",
    "stop_reason",
    "basic_credit_equivalent_attempts",
    "basic_credit_equivalent_bucket",
})
SEARCH_ORCHESTRATION_ENUMS = {
    "orchestrator_mode": frozenset({"v2", "unknown"}),
    "orchestrator_status": frozenset({
        "selected_v2", "v2_unavailable", "unknown",
    }),
    "stop_reason": frozenset({
        "sufficient", "qualified", "insufficient", "conflicting", "failed",
        "disabled", "no_search", "budget_exhausted", "unknown",
    }),
    "basic_credit_equivalent_bucket": frozenset({"0", "1", "2", "3-4", "5-8", "9-16", "17+", "unknown"}),
}
SEARCH_RESULT_SAFE_FIELDS = frozenset({
    "route", "operation", "action", "reason", "status", "enabled", "ok",
    "result_count", "error_type", "cached", "assessment_status",
    "followup_attempted", "source_count", "page_fetched_count", "duration_ms",
    "duration_bucket",
})
OCR_SCHEDULER_SAFE_FIELDS = frozenset({
    "stage", "route", "status", "queue_wait_ms",
    "pending_count", "pending_limit", "result_age_ms",
})
OCR_SCHEDULER_ENUMS = {
    "stage": frozenset({"fetch", "preprocess", "local", "provider", "task", "context_update", "unknown"}),
    "route": frozenset({"direct", "background", "unknown"}),
    "status": frozenset({"admitted", "stale", "queue_full", "unknown"}),
}
OCR_CACHE_SAFE_FIELDS = frozenset({
    "cache_level", "route", "status", "cache_size", "duration_ms",
})
OCR_CACHE_ENUMS = {
    "cache_level": frozenset({
        "reference", "source_content", "normalized_content", "unknown",
    }),
    "route": frozenset({"direct", "background", "unknown"}),
    "status": frozenset({"hit", "miss", "joined", "stored", "unknown"}),
}
OCR_PREPROCESS_SAFE_FIELDS = frozenset({
    "route", "status", "error_type", "duration_ms",
    "source_bytes_bucket", "output_bytes_bucket",
    "source_pixels_bucket", "output_pixels_bucket",
    "dimension_bucket", "frame_count_bucket", "media_kind",
    "animated", "resized", "reencoded",
})
OCR_PREPROCESS_ENUMS = {
    "route": frozenset({"direct", "background", "unknown"}),
    "status": frozenset({"ok", "error", "disabled", "stale", "unknown"}),
    "error_type": frozenset({
        "none", "empty_image", "preprocess_unavailable", "unsupported_image",
        "decode_error", "invalid_dimensions", "input_pixels_exceeded",
        "encode_error", "output_bytes_exceeded", "internal_error",
        "stale_context_queue", "unknown",
    }),
    "source_bytes_bucket": frozenset({"0", "1-64k", "64-256k", "256k-1m", "1-4m", "4-8m", "8-16m", "16m+", "unknown"}),
    "output_bytes_bucket": frozenset({"0", "1-64k", "64-256k", "256k-1m", "1-4m", "4-8m", "8-16m", "16m+", "unknown"}),
    "source_pixels_bucket": frozenset({"0", "1mp", "1-4mp", "4-8mp", "8-24mp", "24mp+", "unknown"}),
    "output_pixels_bucket": frozenset({"0", "1mp", "1-4mp", "4-8mp", "8-24mp", "24mp+", "unknown"}),
    "dimension_bucket": frozenset({"0", "1k", "1-2k", "2-4k", "4-8k", "8k+", "unknown"}),
    "frame_count_bucket": frozenset({"0", "1", "2-4", "5-16", "17+", "unknown"}),
    "media_kind": frozenset({"jpeg", "png", "webp", "gif", "unknown"}),
}
OCR_LOCAL_SAFE_FIELDS = frozenset({
    "route", "status", "error_type", "duration_ms", "line_count_bucket",
    "result_len_bucket", "confidence_bucket", "prewarmed",
})
OCR_LOCAL_ENUMS = {
    "route": frozenset({"direct", "background", "unknown"}),
    "status": frozenset({"ok", "empty", "error", "unavailable", "disabled", "unknown"}),
    "error_type": frozenset({
        "none", "disabled", "dependency_unavailable", "engine_init_error",
        "inference_error", "invalid_result", "empty_image", "no_text",
        "internal_error", "stale_context_queue", "unknown",
    }),
    "line_count_bucket": frozenset({"0", "1", "2-4", "5-16", "17-64", "65+", "unknown"}),
    "result_len_bucket": frozenset({"0", "1-40", "41-120", "121-400", "401-800", "801+", "unknown"}),
    "confidence_bucket": frozenset({"none", "low", "medium", "high", "unknown"}),
}
OCR_LOCAL_EMPTY_STAGE_SHADOW_SAFE_FIELDS = frozenset({
    "route", "stage", "diagnostic_available", "production_result_unchanged",
})
OCR_LOCAL_EMPTY_STAGE_SHADOW_ENUMS = {
    "route": frozenset({"direct", "background", "unknown"}),
    "stage": frozenset({
        "detector_empty", "recognizer_empty", "below_confidence",
        "sanitizer_empty", "diagnostic_unavailable", "unknown",
    }),
}
OCR_LOCAL_DIRECT_SAFE_FIELDS = frozenset({
    "status", "inclusion_source", "local_limit", "result_count",
    "semantic_continuation", "semantic_overlapped",
})
OCR_LOCAL_DIRECT_ENUMS = {
    "status": frozenset({"included", "empty", "unknown"}),
    "inclusion_source": frozenset({"local", "semantic_cache", "none", "unknown"}),
}
OCR_LOCAL_CONTEXT_SAFE_FIELDS = frozenset({
    "status", "semantic_scheduled", "result_len_bucket",
    "result_age_ms", "duration_ms",
})
OCR_LOCAL_CONTEXT_ENUMS = {
    "status": frozenset({
        "updated", "not_updated", "stale", "empty", "error", "unknown",
    }),
    "result_len_bucket": frozenset({
        "0", "1-40", "41-120", "121-400", "401-800", "801+", "unknown",
    }),
}
OCR_SEMANTIC_CONTINUATION_SAFE_FIELDS = frozenset({
    "status", "pending_count", "pending_limit", "result_count", "ok_count",
    "duration_ms", "result_age_ms", "updated",
})
OCR_SEMANTIC_CONTINUATION_ENUMS = {
    "status": frozenset({
        "scheduled", "completed", "empty", "error", "cancelled",
        "capacity_fallback", "unknown",
    }),
}
OCR_SEMANTIC_SKIP_SHADOW_SAFE_FIELDS = frozenset({
    "status", "decision", "reason", "request_class",
    "local_char_bucket", "local_line_bucket", "local_confidence_bucket",
    "semantic_status", "comparison", "description_present", "duration_ms",
})
OCR_SEMANTIC_SKIP_SHADOW_ENUMS = {
    "status": frozenset({"candidate", "completed", "error", "unknown"}),
    "decision": frozenset({"eligible", "keep_semantic", "unknown"}),
    "reason": frozenset({
        "eligible", "not_local", "semantic_cache", "multiple_images",
        "local_unusable", "local_too_short", "local_low_confidence",
        "visual_request", "ambiguous_request", "unknown",
    }),
    "request_class": frozenset({"text_only", "visual", "ambiguous", "unknown"}),
    "local_char_bucket": frozenset({"0", "1-11", "12-40", "41-120", "121-400", "401+", "unknown"}),
    "local_line_bucket": frozenset({"0", "1", "2-4", "5-16", "17-64", "65+", "unknown"}),
    "local_confidence_bucket": frozenset({"none", "low", "medium", "high", "unknown"}),
    "semantic_status": frozenset({"pending", "ok", "empty", "error", "cancelled", "unavailable", "unknown"}),
    "comparison": frozenset({
        "pending", "exact", "high", "low", "semantic_empty",
        "semantic_error", "not_eligible", "unknown",
    }),
}
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENUMS = {
    **OCR_SEMANTIC_SKIP_SHADOW_ENUMS,
    "request_class": frozenset({"background", "unknown"}),
}
OCR_BACKGROUND_CONFIDENCE_SHADOW_SAFE_FIELDS = frozenset({
    "status", "eligibility_pair", "control_reason", "treatment_reason",
    "local_char_bucket", "local_line_bucket", "local_confidence_bucket",
    "semantic_status", "comparison", "description_present", "duration_ms",
    "error_stage",
})
OCR_BACKGROUND_CONFIDENCE_SHADOW_ENUMS = {
    "status": OCR_SEMANTIC_SKIP_SHADOW_ENUMS["status"],
    "eligibility_pair": frozenset({
        "both_keep", "treatment_only", "both_eligible", "control_only", "unknown",
    }),
    "control_reason": OCR_SEMANTIC_SKIP_SHADOW_ENUMS["reason"],
    "treatment_reason": OCR_SEMANTIC_SKIP_SHADOW_ENUMS["reason"],
    "local_char_bucket": OCR_SEMANTIC_SKIP_SHADOW_ENUMS["local_char_bucket"],
    "local_line_bucket": OCR_SEMANTIC_SKIP_SHADOW_ENUMS["local_line_bucket"],
    "local_confidence_bucket": OCR_SEMANTIC_SKIP_SHADOW_ENUMS["local_confidence_bucket"],
    "semantic_status": OCR_SEMANTIC_SKIP_SHADOW_ENUMS["semantic_status"],
    "comparison": OCR_SEMANTIC_SKIP_SHADOW_ENUMS["comparison"],
    "error_stage": frozenset({
        "candidate_owner", "completion_owner", "unknown",
    }),
}
OCR_DIRECT_LOCAL_INCLUSION_SHADOW_SAFE_FIELDS = frozenset({
    "stage", "status", "inclusion_source", "control_captured",
    "projected_captured", "duration_ms", "additional_wait_ms", "error_stage",
})
OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENUMS = {
    "stage": frozenset({
        "candidate", "prompt_outcome", "late_completion", "error", "unknown",
    }),
    "status": frozenset({
        "pending", "completed", "timeout", "empty", "error", "cancelled", "unknown",
    }),
    "inclusion_source": OCR_LOCAL_DIRECT_ENUMS["inclusion_source"],
    "error_stage": frozenset({
        "candidate_owner", "outcome_owner", "late_owner", "unknown",
    }),
}
NATURALNESS_GUARD_SAFE_FIELDS = frozenset({
    "reason", "action", "stage", "acceptable", "safe_to_finalize", "repair_rate_bucket",
})
NATURALNESS_GUARD_ENUMS = {
    "reason": frozenset({
        "accepted", "empty", "report_framing", "assistant_meta", "excessive_list",
        "excessive_paragraphs", "stacked_disclaimer", "silence_contract",
        "recent_repetition", "detail_violation", "stance_violation", "guard_error", "unknown",
    }),
    "action": frozenset({"accept", "retry", "suppress", "unknown"}),
    "stage": frozenset({"first", "retry", "proactive", "unknown"}),
    "repair_rate_bucket": frozenset({"none", "low", "moderate", "high", "unknown"}),
}

DIALOGUE_TURN_TRACE_STAGES = (
    "queue", "context", "retrieval", "planning",
    "generation", "validation", "send", "outcome",
)
DIALOGUE_TURN_TRACE_SAFE_FIELDS = frozenset({
    "schema_version", "interaction_id", "route", "outcome", "failed_stage",
    "stage_count", "replay_signature",
    *(f"{stage}_status" for stage in DIALOGUE_TURN_TRACE_STAGES),
    *(f"{stage}_duration_ms" for stage in DIALOGUE_TURN_TRACE_STAGES),
})
_DIALOGUE_TURN_TRACE_STATUSES = frozenset({
    "not_reached", "ok", "skipped", "suppressed", "failed", "unknown",
})
DIALOGUE_TURN_TRACE_ENUMS = {
    "route": frozenset({"direct", "proactive", "unknown"}),
    "outcome": frozenset({
        "replied", "failure_notice", "suppressed", "failed", "silent", "unknown",
    }),
    "failed_stage": frozenset({"none", "unknown", *DIALOGUE_TURN_TRACE_STAGES}),
    **{
        f"{stage}_status": _DIALOGUE_TURN_TRACE_STATUSES
        for stage in DIALOGUE_TURN_TRACE_STAGES
    },
}

DIALOGUE_PLANNER_SHADOW_SAFE_FIELDS = frozenset({
    "status", "route", "eligible", "thread_match", "reference_match",
    "addressee_match", "intent_match", "projected_fallback", "confidence",
    "thread_relation", "reference_kind", "speech_act", "intent", "duration_ms",
})
DIALOGUE_PLANNER_SHADOW_ENUMS = {
    "status": frozenset({"observed", "error", "unknown"}),
    "route": frozenset({"direct", "proactive", "unknown"}),
    "confidence": frozenset({"low", "medium", "high", "unknown"}),
    "thread_relation": frozenset({
        "new_topic", "continuation", "correction", "callback", "unknown",
    }),
    "reference_kind": frozenset({
        "none", "bot_reply", "quoted_turn", "deictic_turn",
        "named_participant", "multi_participant", "ambiguous", "unknown",
    }),
    "speech_act": frozenset({
        "question", "request", "clarification", "correction", "disagreement",
        "acknowledgement", "vent", "joke", "rhetorical", "statement", "unknown",
    }),
    "intent": frozenset({
        "information", "help", "clarify", "correct", "disagree", "comfort",
        "banter", "acknowledge", "share", "unknown",
    }),
}

_IDENTIFIER_KEY_ALIASES = frozenset({
    "gid", "group", "groups", "groupno", "groupnumber", "groupid",
    "groupidentifier", "groupids", "groupidentifiers", "qqgroup", "qqgroups",
    "qqgroupid", "qqgroupidentifier", "targetgroupid", "targetgroupidentifier",
    "selectedgroupid", "selectedgroupidentifier", "requestedgroupid",
    "requestedgroupidentifier", "allowedgroupids", "allowedgroupidentifiers",
    "targetgroup", "selectedgroup", "requestedgroup", "allowedgroups",
    "targetid", "targetidentifier", "selectedid", "selectedidentifier",
    "pid", "ppid", "processid", "processidentifier", "processidentity",
    "procid", "ospid", "parentprocessid", "childprocessid", "threadid",
    "threadidentifier", "threadident", "nativeid", "nativethreadid",
    "workerthreadid", "process", "processes", "thread", "threads",
    "allowedids", "selectedids", "targetids", "requestedids",
    "tid", "lwpid", "threadno", "threadnumber", "processno",
    "processnumber", "grouphandle", "groupkey", "groupuuid", "groupguid",
    "processhandle", "threadhandle", "workerid", "workeridentifier",
})
_EXPLICIT_SAFE_HASH_FIELDS = frozenset({"interaction_id", "user_hash", "replay_signature"})
_SAFE_HASH_PATTERNS = {
    "interaction_id": re.compile(r"[0-9a-f]{20}\Z"),
    "user_hash": re.compile(r"[0-9a-f]{16}\Z"),
    "replay_signature": re.compile(r"[0-9a-f]{64}\Z"),
}
_FIELD_TOKEN_RE = re.compile(r"[A-Z]+(?=[A-Z][a-z]|\d|$)|[A-Z]?[a-z]+|\d+")
_IDENTITY_ROOT_TOKENS = frozenset({
    "allowed", "child", "group", "native", "os", "parent", "process",
    "proc", "requested", "selected", "target", "thread", "worker",
})
_IDENTITY_VALUE_TOKENS = frozenset({
    "code", "guid", "handle", "id", "identifier", "identifiers", "ident",
    "identity", "ids", "key", "no", "number", "pid", "ref", "tid", "uuid",
})


def search_attempt_bucket(value: Any) -> str:
    try:
        count = max(0, int(value or 0))
    except (TypeError, ValueError):
        count = 0
    if count <= 2:
        return str(count)
    if count <= 4:
        return "3-4"
    if count <= 8:
        return "5-8"
    if count <= 16:
        return "9-16"
    return "17+"


def _bounded_search_attempt_count(value: Any) -> int:
    try:
        parsed = int(value or 0)
    except (TypeError, ValueError, OverflowError):
        parsed = 0
    return max(0, min(64, parsed))


def _bounded_ocr_scheduler_numeric(key: str, value: Any) -> int:
    try:
        parsed = int(float(value or 0))
    except (TypeError, ValueError, OverflowError):
        parsed = 0
    upper = 3_600_000 if key in {"queue_wait_ms", "result_age_ms"} else 10_000
    return max(0, min(upper, parsed))


def _bounded_dialogue_trace_numeric(value: Any, *, upper: int) -> int:
    if type(value) not in {int, float}:
        return 0
    numeric = float(value)
    if not math.isfinite(numeric):
        return 0
    return max(0, min(upper, int(numeric)))


def _bounded_dialogue_planner_latency_ms(value: Any) -> float:
    if type(value) not in {int, float}:
        return 0.0
    numeric = float(value)
    if not math.isfinite(numeric):
        return 0.0
    return round(max(0.0, min(60_000.0, numeric)), 3)


def enabled_from_env(value: str) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def safe_user_hash(user_id: Any, *, salt: str) -> str:
    raw = f"{salt}:{user_id}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def safe_hash(value: Any, *, salt: str, length: int = 16) -> str:
    raw = f"{salt}:{value}".encode("utf-8", errors="ignore")
    digest = hashlib.sha256(raw).hexdigest()
    return digest[: max(4, min(64, int(length or 16)))]


def safe_interaction_hash(parts: list[Any] | tuple[Any, ...], *, salt: str) -> str:
    raw = "\0".join(str(part) for part in parts if part not in (None, ""))
    return safe_hash(raw or "unknown", salt=salt, length=20)


def validated_interaction_hash(value: Any) -> str | None:
    """Return only an interaction hash accepted by the canonical sanitizer owner."""
    return _validated_safe_hash("interaction_id", value)


def normalize_label(value: Any, *, default: str = "unknown", max_len: int = 48) -> str:
    label = str(value or default).strip().lower().translate(SAFE_LABEL_REPLACEMENTS)
    label = "".join(ch for ch in label if ch.isalnum() or ch in {"_", "-", "."})
    return (label or default)[:max(1, int(max_len or 48))]


def value_bucket(value: int | float, ranges: list[tuple[int | float, str]], *, overflow: str) -> str:
    n = max(0, float(value or 0))
    for upper, label in ranges:
        if n <= float(upper):
            return label
    return overflow


def duration_bucket(duration: int | float) -> str:
    return value_bucket(
        duration,
        [(0, "0ms"), (100, "1-100ms"), (500, "101-500ms"), (1000, "501-1000ms"), (3000, "1-3s"), (10000, "3-10s"), (30000, "10-30s")],
        overflow="30s+",
    )


def length_bucket(length: int | float) -> str:
    return value_bucket(
        length,
        [(0, "0"), (20, "1-20"), (80, "21-80"), (200, "81-200"), (500, "201-500"), (1200, "501-1200")],
        overflow="1200+",
    )


def text_len_bucket(length: int) -> str:
    return length_bucket(length)


def segment_type_counts(message: Any) -> dict[str, int]:
    if not isinstance(message, list):
        return {}
    counts: Counter[str] = Counter()
    for item in message:
        if isinstance(item, dict):
            typ = str(item.get("type") or "unknown")[:40]
        else:
            typ = "unknown"
        counts[typ] += 1
    return dict(counts)


def safe_event_record(
    event: dict[str, Any],
    *,
    message_to_text_fn: Callable[[Any], str],
    is_allowed_group_fn: Callable[[dict[str, Any]], bool],
    is_at_me_fn: Callable[[dict[str, Any]], bool],
    is_reply_to_me_fn: Callable[[dict[str, Any]], bool],
    user_hash_salt: str,
) -> dict[str, Any]:
    text = message_to_text_fn(event.get("message"))
    seg_counts = segment_type_counts(event.get("message"))
    user_id = event.get("user_id")
    return {
        "post_type": event.get("post_type"),
        "message_type": event.get("message_type"),
        "user_hash": safe_user_hash(user_id, salt=user_hash_salt) if user_id not in (None, "") else "",
        "allowed_group": bool(is_allowed_group_fn(event)),
        "has_at_bot": bool(is_at_me_fn(event)),
        "reply_to_bot": bool(is_reply_to_me_fn(event)),
        "text_len": len(text or ""),
        "text_len_bucket": text_len_bucket(len(text or "")),
        "segment_types": seg_counts,
        "has_non_text": any(k != "text" for k in seg_counts),
    }


def duration_ms(start: float, end: float | None = None) -> int:
    finish = time.monotonic() if end is None else end
    return max(0, int((finish - start) * 1000))


def _field_is_unsafe(clean_key: str) -> bool:
    lowered = clean_key.lower()
    if clean_key in SAFE_FIELD_NAMES:
        return False
    return _field_is_identifier(clean_key) or any(fragment in lowered for fragment in UNSAFE_FIELD_FRAGMENTS)


def _field_is_identifier(clean_key: str) -> bool:
    """Reject raw process/thread/group identity aliases without blocking safe counts."""
    lowered = clean_key.strip().lower()
    if lowered in _EXPLICIT_SAFE_HASH_FIELDS:
        return False
    compact = "".join(ch for ch in lowered if ch.isalnum())
    if compact in _IDENTIFIER_KEY_ALIASES or compact in {"id", "identifier"}:
        return True
    tokens = [token.lower() for token in _FIELD_TOKEN_RE.findall(clean_key.replace("-", " ").replace("_", " "))]
    if not tokens:
        tokens = re.findall(r"[a-z0-9]+", lowered)
    token_set = set(tokens)
    if token_set.intersection(_IDENTITY_ROOT_TOKENS) and token_set.intersection(_IDENTITY_VALUE_TOKENS):
        return True
    if token_set.intersection({"pid", "tid", "lwpid"}):
        return True
    if token_set.intersection(_IDENTITY_ROOT_TOKENS) and any(token.isdigit() for token in tokens):
        return True
    return False


def _validated_safe_hash(clean_key: str, value: Any) -> str | None:
    """Accept only hashes minted by this module, never arbitrary identifier text."""
    if type(value) is not str:
        return None
    if value == "":
        return ""
    pattern = _SAFE_HASH_PATTERNS.get(clean_key)
    return value if pattern is not None and pattern.fullmatch(value) else None


def sanitize_passive_identifiers(value: Any, *, depth: int = 0) -> Any:
    """Remove raw runtime identities without changing ordinary log semantics."""
    if type(value) in SAFE_VALUE_TYPES:
        return value
    if depth >= 6:
        return type(value).__name__
    if type(value) in {list, tuple}:
        return [sanitize_passive_identifiers(item, depth=depth + 1) for item in value[:200]]
    if type(value) is dict:
        safe: dict[str, Any] = {}
        for key, item in list(value.items())[:200]:
            if type(key) is not str:
                continue
            clean_key = key[:80]
            if _field_is_identifier(clean_key):
                continue
            if clean_key in _EXPLICIT_SAFE_HASH_FIELDS:
                hashed = _validated_safe_hash(clean_key, item)
                if hashed is not None:
                    safe[clean_key] = hashed
                continue
            safe[clean_key] = sanitize_passive_identifiers(item, depth=depth + 1)
        return safe
    return type(value).__name__


def _sanitize_dict(value: dict[Any, Any]) -> dict[str, Any]:
    safe: dict[str, Any] = {}
    if type(value) is not dict:
        return safe
    for key, item in list(value.items())[:40]:
        if type(key) is not str:
            continue
        clean_key = str(key or "")[:60]
        if _field_is_unsafe(clean_key):
            continue
        if clean_key in _EXPLICIT_SAFE_HASH_FIELDS:
            hashed = _validated_safe_hash(clean_key, item)
            if hashed is not None:
                safe[clean_key] = hashed
            continue
        sanitized = _safe_scalar(item, depth=1)
        if sanitized is not None or item is None:
            safe[clean_key] = sanitized
    return safe


def _safe_scalar(value: Any, *, trusted_dict_keys: bool = False, depth: int = 0) -> Any:
    if type(value) in SAFE_VALUE_TYPES:
        return value
    if depth >= 4:
        return type(value).__name__
    if type(value) in {list, tuple}:
        return [_safe_scalar(x, depth=depth + 1) for x in value[:20] if isinstance(x, SAFE_VALUE_TYPES)]
    if type(value) is dict:
        safe: dict[str, Any] = {}
        for key, item in list(value.items())[:40]:
            if type(key) is not str:
                continue
            clean_key = str(key or "")[:60]
            if _field_is_identifier(clean_key):
                continue
            if not trusted_dict_keys and _field_is_unsafe(clean_key):
                continue
            if clean_key in _EXPLICIT_SAFE_HASH_FIELDS:
                hashed = _validated_safe_hash(clean_key, item)
                if hashed is not None:
                    safe[clean_key] = hashed
                continue
            sanitized = _safe_scalar(item, depth=depth + 1)
            if sanitized is not None or item is None:
                safe[clean_key] = sanitized
        return safe
    return str(type(value).__name__)


def sanitize_stat_fields(stat: str, fields: dict[str, Any]) -> dict[str, Any]:
    safe: dict[str, Any] = {"type": "runtime_stat", "stat": str(stat or "unknown")[:80]}
    if type(fields) is not dict:
        return safe
    if stat == "model_usage":
        return {**safe, **model_usage.safe_event(fields)}
    if stat == "controller_protocol":
        from .conversation_controller import PROTOCOL_ERRORS
        fields = {key: value for key, value in fields.items()
                  if key in {"interaction_id", "reason", "round", "repair_available", "uptime_s"}}
        reason = fields.get("reason")
        fields["reason"] = reason if type(reason) is str and reason in PROTOCOL_ERRORS else "unknown"
    if stat == "answer_owner":
        fields = {key: value for key, value in fields.items()
                  if key in {"interaction_id", "owner", "candidate_stage", "understanding", "intent", "uptime_s"}}
        fields["owner"] = fields.get("owner") if fields.get("owner") in (
            "controller", "legacy_understanding", "native") else "unknown"
        fields["candidate_stage"] = fields.get("candidate_stage") if fields.get("candidate_stage") in (
            "", "participation", "context", "language", "unedited", "release", "continuity") else "unknown"
    stat_allowlists = {
        "web_search_result": SEARCH_RESULT_SAFE_FIELDS,
        "web_search_reply_quality": SEARCH_REPLY_QUALITY_SAFE_FIELDS,
        "web_search_stage": SEARCH_STAGE_SAFE_FIELDS,
        "web_search_orchestration": SEARCH_ORCHESTRATION_SAFE_FIELDS,
        "naturalness_guard": NATURALNESS_GUARD_SAFE_FIELDS,
        "feedback_learning": FEEDBACK_LEARNING_SAFE_FIELDS,
        "background_fact_candidate": BACKGROUND_FACT_CANDIDATE_SAFE_FIELDS,
        "background_fact_learning": BACKGROUND_FACT_LEARNING_SAFE_FIELDS,
        "background_fact_retrieval": BACKGROUND_FACT_RETRIEVAL_SAFE_FIELDS,
        "episodic_memory_candidate": EPISODIC_MEMORY_CANDIDATE_SAFE_FIELDS,
        "episodic_memory_learning": EPISODIC_MEMORY_LEARNING_SAFE_FIELDS,
        "episodic_memory_reconciliation_candidate": EPISODIC_MEMORY_RECONCILIATION_CANDIDATE_SAFE_FIELDS,
        "episodic_memory_reconciliation": EPISODIC_MEMORY_RECONCILIATION_SAFE_FIELDS,
        "episodic_memory_projection_candidate": EPISODIC_MEMORY_PROJECTION_CANDIDATE_SAFE_FIELDS,
        "episodic_memory_projection": EPISODIC_MEMORY_PROJECTION_SAFE_FIELDS,
        "ocr_scheduler_wait": OCR_SCHEDULER_SAFE_FIELDS,
        "ocr_scheduler_task": OCR_SCHEDULER_SAFE_FIELDS,
        "ocr_scheduler_context_update": OCR_SCHEDULER_SAFE_FIELDS,
        "ocr_cache_event": OCR_CACHE_SAFE_FIELDS,
        "ocr_preprocess_result": OCR_PREPROCESS_SAFE_FIELDS,
        "ocr_local_result": OCR_LOCAL_SAFE_FIELDS,
        "ocr_local_empty_stage_shadow": OCR_LOCAL_EMPTY_STAGE_SHADOW_SAFE_FIELDS,
        NATIVE_COHORT_STAT: OCR_LOCAL_EMPTY_STAGE_SHADOW_SAFE_FIELDS,
        "ocr_local_direct_result": OCR_LOCAL_DIRECT_SAFE_FIELDS,
        "ocr_local_context_update": OCR_LOCAL_CONTEXT_SAFE_FIELDS,
        "ocr_semantic_continuation": OCR_SEMANTIC_CONTINUATION_SAFE_FIELDS,
        "ocr_semantic_skip_shadow": OCR_SEMANTIC_SKIP_SHADOW_SAFE_FIELDS,
        "ocr_background_semantic_skip_shadow": OCR_SEMANTIC_SKIP_SHADOW_SAFE_FIELDS,
        "ocr_background_confidence_shadow": OCR_BACKGROUND_CONFIDENCE_SHADOW_SAFE_FIELDS,
        "ocr_direct_local_inclusion_shadow": OCR_DIRECT_LOCAL_INCLUSION_SHADOW_SAFE_FIELDS,
        "dialogue_turn_trace": DIALOGUE_TURN_TRACE_SAFE_FIELDS,
        "dialogue_planner_shadow": DIALOGUE_PLANNER_SHADOW_SAFE_FIELDS,
    }
    enum_allowlists = {
        "web_search_result": {"operation": frozenset({"search", "read_url", "unknown"})},
        "web_search_reply_quality": SEARCH_REPLY_QUALITY_ENUMS,
        "web_search_stage": SEARCH_STAGE_ENUMS,
        "web_search_orchestration": SEARCH_ORCHESTRATION_ENUMS,
        "naturalness_guard": NATURALNESS_GUARD_ENUMS,
        "feedback_learning": FEEDBACK_LEARNING_ENUMS,
        "background_fact_candidate": BACKGROUND_FACT_CANDIDATE_ENUMS,
        "background_fact_learning": BACKGROUND_FACT_LEARNING_ENUMS,
        "background_fact_retrieval": BACKGROUND_FACT_RETRIEVAL_ENUMS,
        "episodic_memory_candidate": EPISODIC_MEMORY_CANDIDATE_ENUMS,
        "episodic_memory_learning": EPISODIC_MEMORY_LEARNING_ENUMS,
        "episodic_memory_reconciliation_candidate": EPISODIC_MEMORY_RECONCILIATION_CANDIDATE_ENUMS,
        "episodic_memory_reconciliation": EPISODIC_MEMORY_RECONCILIATION_ENUMS,
        "episodic_memory_projection_candidate": EPISODIC_MEMORY_PROJECTION_CANDIDATE_ENUMS,
        "episodic_memory_projection": EPISODIC_MEMORY_PROJECTION_ENUMS,
        "ocr_scheduler_wait": OCR_SCHEDULER_ENUMS,
        "ocr_scheduler_task": OCR_SCHEDULER_ENUMS,
        "ocr_scheduler_context_update": OCR_SCHEDULER_ENUMS,
        "ocr_cache_event": OCR_CACHE_ENUMS,
        "ocr_preprocess_result": OCR_PREPROCESS_ENUMS,
        "ocr_local_result": OCR_LOCAL_ENUMS,
        "ocr_local_empty_stage_shadow": OCR_LOCAL_EMPTY_STAGE_SHADOW_ENUMS,
        NATIVE_COHORT_STAT: OCR_LOCAL_EMPTY_STAGE_SHADOW_ENUMS,
        "ocr_local_direct_result": OCR_LOCAL_DIRECT_ENUMS,
        "ocr_local_context_update": OCR_LOCAL_CONTEXT_ENUMS,
        "ocr_semantic_continuation": OCR_SEMANTIC_CONTINUATION_ENUMS,
        "ocr_semantic_skip_shadow": OCR_SEMANTIC_SKIP_SHADOW_ENUMS,
        "ocr_background_semantic_skip_shadow": OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENUMS,
        "ocr_background_confidence_shadow": OCR_BACKGROUND_CONFIDENCE_SHADOW_ENUMS,
        "ocr_direct_local_inclusion_shadow": OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENUMS,
        "dialogue_turn_trace": DIALOGUE_TURN_TRACE_ENUMS,
        "dialogue_planner_shadow": DIALOGUE_PLANNER_SHADOW_ENUMS,
    }
    for key, value in list(fields.items())[:80]:
        if type(key) is not str:
            continue
        clean_key = str(key or "")[:80]
        if stat in stat_allowlists and clean_key not in stat_allowlists[stat]:
            continue
        exact_trace_field = (
            stat == "dialogue_turn_trace"
            and clean_key in DIALOGUE_TURN_TRACE_SAFE_FIELDS
        )
        if _field_is_unsafe(clean_key) and not exact_trace_field:
            continue
        if clean_key in _EXPLICIT_SAFE_HASH_FIELDS:
            hashed = _validated_safe_hash(clean_key, value)
            if hashed is not None:
                safe[clean_key] = hashed
            continue
        if stat in enum_allowlists:
            if clean_key in enum_allowlists[stat]:
                if stat == "dialogue_turn_trace":
                    normalized = (
                        value.strip().casefold()
                        if type(value) is str and len(value) <= 80
                        else "unknown"
                    )
                else:
                    normalized = str(value or "unknown").strip().casefold()
                safe[clean_key] = (
                    normalized
                    if normalized in enum_allowlists[stat][clean_key]
                    else "unknown"
                )
                continue
        if stat in {"ocr_scheduler_wait", "ocr_scheduler_task", "ocr_scheduler_context_update"}:
            if clean_key in {"queue_wait_ms", "result_age_ms", "pending_count", "pending_limit"}:
                safe[clean_key] = _bounded_ocr_scheduler_numeric(clean_key, value)
                continue
        if stat == "ocr_cache_event":
            if clean_key == "cache_size":
                safe[clean_key] = _bounded_ocr_scheduler_numeric(clean_key, value)
                continue
            if clean_key == "duration_ms":
                safe[clean_key] = _bounded_ocr_scheduler_numeric("queue_wait_ms", value)
                continue
        if stat == "ocr_preprocess_result":
            if clean_key == "duration_ms":
                safe[clean_key] = _bounded_ocr_scheduler_numeric("queue_wait_ms", value)
                continue
            if clean_key in {"animated", "resized", "reencoded"}:
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat == "ocr_local_result":
            if clean_key == "duration_ms":
                safe[clean_key] = _bounded_ocr_scheduler_numeric("queue_wait_ms", value)
                continue
            if clean_key == "prewarmed":
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat in {"ocr_local_empty_stage_shadow", NATIVE_COHORT_STAT}:
            if clean_key in {
                "diagnostic_available", "production_result_unchanged",
            }:
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat == "ocr_local_direct_result":
            if clean_key in {"local_limit", "result_count"}:
                safe[clean_key] = _bounded_ocr_scheduler_numeric(clean_key, value)
                continue
            if clean_key in {"semantic_continuation", "semantic_overlapped"}:
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat == "ocr_local_context_update":
            if clean_key in {"duration_ms", "result_age_ms"}:
                safe[clean_key] = _bounded_ocr_scheduler_numeric(
                    "queue_wait_ms",
                    value,
                )
                continue
            if clean_key == "semantic_scheduled":
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat == "ocr_semantic_continuation":
            if clean_key in {
                "pending_count", "pending_limit", "result_count", "ok_count",
                "duration_ms", "result_age_ms",
            }:
                numeric_key = (
                    "queue_wait_ms"
                    if clean_key in {"duration_ms", "result_age_ms"}
                    else clean_key
                )
                safe[clean_key] = _bounded_ocr_scheduler_numeric(numeric_key, value)
                continue
            if clean_key == "updated":
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat in {
            "ocr_semantic_skip_shadow",
            "ocr_background_semantic_skip_shadow",
            "ocr_background_confidence_shadow",
        }:
            if clean_key == "duration_ms":
                safe[clean_key] = _bounded_ocr_scheduler_numeric("queue_wait_ms", value)
                continue
            if clean_key == "description_present":
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat == "ocr_direct_local_inclusion_shadow":
            if clean_key in {"duration_ms", "additional_wait_ms"}:
                safe[clean_key] = _bounded_ocr_scheduler_numeric(
                    "queue_wait_ms",
                    value,
                )
                continue
            if clean_key in {"control_captured", "projected_captured"}:
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat == "dialogue_turn_trace":
            if clean_key == "schema_version":
                safe[clean_key] = 1
                continue
            if clean_key == "stage_count":
                safe[clean_key] = _bounded_dialogue_trace_numeric(
                    value,
                    upper=len(DIALOGUE_TURN_TRACE_STAGES),
                )
                continue
            if clean_key.endswith("_duration_ms"):
                safe[clean_key] = _bounded_dialogue_trace_numeric(
                    value,
                    upper=3_600_000,
                )
                continue
        if stat == "dialogue_planner_shadow":
            if clean_key == "duration_ms":
                safe[clean_key] = _bounded_dialogue_planner_latency_ms(value)
                continue
            if clean_key in {
                "eligible", "thread_match", "reference_match",
                "addressee_match", "intent_match", "projected_fallback",
            }:
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat in {
            "background_fact_learning",
            "background_fact_retrieval",
            "episodic_memory_learning",
            "episodic_memory_reconciliation",
            "episodic_memory_projection",
        }:
            if clean_key in {
                "batch_size", "proposal_count", "stored_count", "rejected_count",
                "eligible_count", "candidate_count", "selected_count", "rendered_chars",
                "duplicate_count", "abstained_count", "error_count",
                "attempted_count", "source_count", "item_count",
                "recovered_count", "retry_exhausted_count", "legacy_unknown_count",
                "scanned_count", "upgraded_count", "filtered_count",
                "projection_reset_count",
            }:
                safe[clean_key] = _bounded_ocr_scheduler_numeric("result_count", value)
                continue
            if clean_key == "duration_ms":
                safe[clean_key] = _bounded_dialogue_planner_latency_ms(value)
                continue
            if clean_key == "consumed":
                safe[clean_key] = value if type(value) is bool else False
                continue
            if clean_key in {
                "more_available", "content_hidden", "identifiers_hidden",
            }:
                safe[clean_key] = value if type(value) is bool else False
                continue
        if stat == "web_search_reply_quality":
            if clean_key in SEARCH_REPLY_QUALITY_BOOLEANS:
                safe[clean_key] = value if isinstance(value, bool) else False
                continue
        if stat == "naturalness_guard" and clean_key in {"acceptable", "safe_to_finalize"}:
            safe[clean_key] = value if type(value) is bool else False
            continue
        if stat == "web_search_stage" and clean_key == "attempt_count":
            safe[clean_key] = _bounded_search_attempt_count(value)
            continue
        if (
            stat == "web_search_orchestration"
            and clean_key == "basic_credit_equivalent_attempts"
        ):
            safe[clean_key] = _bounded_search_attempt_count(value)
            continue
        safe[clean_key] = _safe_scalar(value, trusted_dict_keys=clean_key in SAFE_FIELD_NAMES)
    return safe


def runtime_summary(counters: dict[str, int], *, started_at: float, now: float | None = None) -> dict[str, Any]:
    current = time.time() if now is None else now
    return {
        "uptime_s": max(0, int(current - started_at)),
        "counters": {str(k): int(v) for k, v in sorted(counters.items())},
    }
