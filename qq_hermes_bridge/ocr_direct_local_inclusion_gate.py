"""Cross-restart gate for the no-effect direct local OCR inclusion Shadow."""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from datetime import datetime, timezone
import json
import math
import sys
from typing import Any

from . import runtime_stat_snapshot


SCHEMA = "ocr-direct-local-inclusion-gate-v1"
TARGET_STAT = "ocr_direct_local_inclusion_shadow"
START_STAT = "bridge_start"
CONTROL_WAIT_MS = 1200
TREATMENT_WAIT_MS = 1600
ADDITIONAL_WAIT_MS = TREATMENT_WAIT_MS - CONTROL_WAIT_MS
MIN_CANDIDATES = 30
MIN_SPAN_SECONDS = 7 * 24 * 60 * 60
MIN_CONTROL_CAPTURE_RATE = 0.80
MIN_TREATMENT_CAPTURE_RATE = 0.80
MIN_ABSOLUTE_GAIN = 0.15
MIN_TREATMENT_ONLY_CAPTURES = 5
MIN_TREATMENT_WILSON_LOWER_BOUND = 0.65
MAX_TREATMENT_ONLY_MEDIAN_WAIT_MS = 250
MAX_TREATMENT_ONLY_P90_WAIT_MS = 400
Z_95 = 1.959963984540054
MAX_FILE_BYTES = runtime_stat_snapshot.MAX_FILE_BYTES
MAX_LINE_BYTES = runtime_stat_snapshot.MAX_LINE_BYTES
_MAX_COUNTER = 2**63 - 1

_ERROR_CODES = frozenset({
    "gate_error:type",
    "gate_error:input_state",
    "gate_error:input_size",
    "gate_error:read",
    "gate_error:evaluation",
})
_STAGES = frozenset({"candidate", "prompt_outcome", "late_completion", "error"})
_STATUSES = frozenset({
    "pending", "completed", "timeout", "empty", "error", "cancelled", "unknown",
})
_INCLUSION_SOURCES = frozenset({"local", "semantic_cache", "none", "unknown"})
_CAPTURE_SOURCES = frozenset({"local", "semantic_cache"})
_ERROR_STAGES = frozenset({
    "candidate_owner", "outcome_owner", "late_owner", "unknown",
})
_TARGET_KEYS = frozenset({
    "type", "stat", "stage", "status", "inclusion_source",
    "control_captured", "projected_captured", "duration_ms",
    "additional_wait_ms", "error_stage",
})


class OCRDirectLocalInclusionGateError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _ERROR_CODES else "gate_error:evaluation"
        super().__init__(safe)
        self.code = safe


class _Accumulator:
    __slots__ = (
        "lines_seen", "bridge_starts", "target_records", "invalid_lines",
        "invalid_target_records", "candidates", "prompt_outcomes",
        "late_completions", "errors", "prompt_pending", "late_pending",
        "interrupted_prompt", "interrupted_late", "outcome_without_candidate",
        "late_without_timeout", "control_captures", "projected_captures",
        "treatment_only_captures", "treatment_only_invalid_sources",
        "first_candidate_at", "last_candidate_at", "additional_histogram",
        "additional_total_ms", "additional_max_ms",
    )

    def __init__(self) -> None:
        self.lines_seen = 0
        self.bridge_starts = 0
        self.target_records = 0
        self.invalid_lines = 0
        self.invalid_target_records = 0
        self.candidates = 0
        self.prompt_outcomes = 0
        self.late_completions = 0
        self.errors = 0
        self.prompt_pending = 0
        self.late_pending = 0
        self.interrupted_prompt = 0
        self.interrupted_late = 0
        self.outcome_without_candidate = 0
        self.late_without_timeout = 0
        self.control_captures = 0
        self.projected_captures = 0
        self.treatment_only_captures = 0
        self.treatment_only_invalid_sources = 0
        self.first_candidate_at: float | None = None
        self.last_candidate_at: float | None = None
        self.additional_histogram = [0] * (ADDITIONAL_WAIT_MS + 1)
        self.additional_total_ms = 0
        self.additional_max_ms = 0

    @staticmethod
    def _increment(value: int, amount: int = 1) -> int:
        return min(_MAX_COUNTER, max(0, value) + max(0, amount))

    def process(self, raw_line: object) -> None:
        self.lines_seen = self._increment(self.lines_seen)
        line = _exact_line_bytes(raw_line)
        if line is None:
            self.invalid_lines = self._increment(self.invalid_lines)
            return
        try:
            payload = json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError):
            self.invalid_lines = self._increment(self.invalid_lines)
            return
        if type(payload) is not dict or type(payload.get("event")) is not dict:
            self.invalid_lines = self._increment(self.invalid_lines)
            return
        event = payload["event"]
        stat_name = event.get("stat")
        if type(stat_name) is not str:
            self.invalid_lines = self._increment(self.invalid_lines)
            return
        if stat_name == START_STAT:
            self.bridge_starts = self._increment(self.bridge_starts)
            self.interrupted_prompt = self._increment(
                self.interrupted_prompt, self.prompt_pending
            )
            self.interrupted_late = self._increment(
                self.interrupted_late, self.late_pending
            )
            self.prompt_pending = 0
            self.late_pending = 0
            return
        if stat_name != TARGET_STAT:
            return
        self.target_records = self._increment(self.target_records)
        record = _validated_target_record(payload, event)
        if record is None:
            self.invalid_target_records = self._increment(
                self.invalid_target_records
            )
            return
        (
            timestamp, stage, status, inclusion_source, control_captured,
            projected_captured, duration_ms, additional_wait_ms, error_stage,
        ) = record
        if stage == "candidate":
            self.candidates = self._increment(self.candidates)
            self.prompt_pending = self._increment(self.prompt_pending)
            self.first_candidate_at = (
                timestamp
                if self.first_candidate_at is None
                else min(self.first_candidate_at, timestamp)
            )
            self.last_candidate_at = (
                timestamp
                if self.last_candidate_at is None
                else max(self.last_candidate_at, timestamp)
            )
            return
        if stage == "prompt_outcome":
            self.prompt_outcomes = self._increment(self.prompt_outcomes)
            matched = self._consume_prompt()
            if control_captured and matched:
                self.control_captures = self._increment(self.control_captures)
                self.projected_captures = self._increment(self.projected_captures)
            if status == "timeout" and matched:
                self.late_pending = self._increment(self.late_pending)
            return
        if stage == "late_completion":
            self.late_completions = self._increment(self.late_completions)
            matched = self._consume_late()
            if projected_captured and matched:
                self.projected_captures = self._increment(self.projected_captures)
                self.treatment_only_captures = self._increment(
                    self.treatment_only_captures
                )
                if inclusion_source not in _CAPTURE_SOURCES:
                    self.treatment_only_invalid_sources = self._increment(
                        self.treatment_only_invalid_sources
                    )
                bounded_wait = min(ADDITIONAL_WAIT_MS, additional_wait_ms)
                self.additional_histogram[bounded_wait] = self._increment(
                    self.additional_histogram[bounded_wait]
                )
                self.additional_total_ms = self._increment(
                    self.additional_total_ms, bounded_wait
                )
                self.additional_max_ms = max(self.additional_max_ms, bounded_wait)
            return

        self.errors = self._increment(self.errors)
        if error_stage == "outcome_owner":
            self._consume_prompt()
        elif error_stage == "late_owner":
            self._consume_late()

    def _consume_prompt(self) -> bool:
        if self.prompt_pending > 0:
            self.prompt_pending -= 1
            return True
        else:
            self.outcome_without_candidate = self._increment(
                self.outcome_without_candidate
            )
            return False

    def _consume_late(self) -> bool:
        if self.late_pending > 0:
            self.late_pending -= 1
            return True
        else:
            self.late_without_timeout = self._increment(
                self.late_without_timeout
            )
            return False

    def percentile_additional_wait_ms(self, percentile: float) -> float:
        total = self.treatment_only_captures
        if total <= 0:
            return 0.0
        if percentile == 0.5 and total % 2 == 0:
            left = _histogram_rank(self.additional_histogram, total // 2 - 1)
            right = _histogram_rank(self.additional_histogram, total // 2)
            return (left + right) / 2.0
        rank = max(0, min(total - 1, math.ceil(percentile * total) - 1))
        return float(_histogram_rank(self.additional_histogram, rank))


def wilson_lower_bound(successes: object, total: object) -> float:
    if type(successes) is not int or type(total) is not int:
        raise OCRDirectLocalInclusionGateError("gate_error:type")
    if total <= 0 or successes < 0 or successes > total:
        return 0.0
    estimate = successes / total
    z2 = Z_95 * Z_95
    denominator = 1.0 + z2 / total
    centre = estimate + z2 / (2.0 * total)
    margin = Z_95 * math.sqrt(
        estimate * (1.0 - estimate) / total + z2 / (4.0 * total * total)
    )
    result = (centre - margin) / denominator
    return max(0.0, min(1.0, result)) if math.isfinite(result) else 0.0


def evaluate_lines(lines: object) -> dict[str, Any]:
    if not isinstance(lines, Iterable) or isinstance(lines, (str, bytes, bytearray)):
        raise OCRDirectLocalInclusionGateError("gate_error:type")
    accumulator = _Accumulator()
    try:
        for line in lines:
            accumulator.process(line)
    except OCRDirectLocalInclusionGateError:
        raise
    except Exception:
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation") from None
    result = _build_result(accumulator)
    validate_result(result)
    return result


def evaluate_file(path: object) -> dict[str, Any]:
    if type(path) is not str or not path:
        raise OCRDirectLocalInclusionGateError("gate_error:type")
    return evaluate_lines(_read_snapshot_lines(path))


def validate_result(value: object) -> dict[str, Any]:
    if type(value) is not dict:
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    expected = {
        "schema", "status", "passed", "treatment_authorized",
        "content_hidden", "identifiers_hidden", "timestamps_hidden",
        "persistent_input_read_only", "production_wait_unchanged",
        "thresholds", "counts", "span", "rates", "additional_wait",
        "wilson", "gates",
    }
    if set(value) != expected or value.get("schema") != SCHEMA:
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    if value.get("status") not in {
        "control_adequate", "treatment_gate_passed", "gate_failed",
        "insufficient_evidence", "invalid_evidence",
    }:
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    for key in (
        "passed", "treatment_authorized", "content_hidden", "identifiers_hidden",
        "timestamps_hidden", "persistent_input_read_only",
        "production_wait_unchanged",
    ):
        if type(value.get(key)) is not bool:
            raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    if not all(value[key] for key in (
        "content_hidden", "identifiers_hidden", "timestamps_hidden",
        "persistent_input_read_only", "production_wait_unchanged",
    )):
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    if value.get("thresholds") != _thresholds():
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    counts = value.get("counts")
    count_keys = {
        "lines_seen", "bridge_starts", "target_records", "invalid_lines",
        "invalid_target_records", "candidates", "prompt_outcomes",
        "late_completions", "errors", "control_captures",
        "projected_captures", "treatment_only_captures",
        "treatment_only_invalid_sources", "interrupted_prompt",
        "interrupted_late", "outcome_without_candidate", "late_without_timeout",
        "pending_prompt", "pending_late", "pairing_loss",
    }
    if (
        type(counts) is not dict
        or set(counts) != count_keys
        or any(type(item) is not int or item < 0 for item in counts.values())
    ):
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    if counts["target_records"] != (
        counts["candidates"] + counts["prompt_outcomes"]
        + counts["late_completions"] + counts["errors"]
        + counts["invalid_target_records"]
    ):
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    if counts["projected_captures"] != (
        counts["control_captures"] + counts["treatment_only_captures"]
    ):
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    if not (
        counts["control_captures"]
        <= counts["projected_captures"]
        <= counts["candidates"]
    ):
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    expected_pairing = sum(counts[key] for key in (
        "interrupted_prompt", "interrupted_late", "outcome_without_candidate",
        "late_without_timeout", "pending_prompt", "pending_late",
    ))
    if counts["pairing_loss"] != expected_pairing:
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    span = value.get("span")
    if (
        type(span) is not dict
        or set(span) != {"seconds", "days"}
        or type(span.get("seconds")) is not int
        or span["seconds"] < 0
        or span.get("days") != round(span["seconds"] / 86400.0, 6)
    ):
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    candidates = counts["candidates"]
    control_rate = _rate(counts["control_captures"], candidates)
    projected_rate = _rate(counts["projected_captures"], candidates)
    gain = projected_rate - control_rate
    if value.get("rates") != {
        "control_capture": round(control_rate, 12),
        "projected_capture": round(projected_rate, 12),
        "absolute_gain": round(gain, 12),
    }:
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    waits = value.get("additional_wait")
    if (
        type(waits) is not dict
        or set(waits) != {"count", "total_ms", "max_ms", "median_ms", "p90_ms"}
        or waits.get("count") != counts["treatment_only_captures"]
        or type(waits.get("total_ms")) is not int
        or type(waits.get("max_ms")) is not int
        or type(waits.get("median_ms")) is not float
        or type(waits.get("p90_ms")) is not float
        or not 0 <= waits["max_ms"] <= ADDITIONAL_WAIT_MS
        or not 0 <= waits["total_ms"] <= waits["count"] * ADDITIONAL_WAIT_MS
        or not 0.0 <= waits["median_ms"] <= waits["max_ms"]
        or not 0.0 <= waits["p90_ms"] <= waits["max_ms"]
    ):
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    expected_wilson = round(
        wilson_lower_bound(counts["projected_captures"], candidates), 12
    )
    if value.get("wilson") != {
        "successes": counts["projected_captures"],
        "total": candidates,
        "lower_bound": expected_wilson,
    }:
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    expected_gates = _gates(
        counts, span["seconds"], control_rate, projected_rate, gain,
        expected_wilson, waits["median_ms"], waits["p90_ms"],
    )
    if value.get("gates") != expected_gates:
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    expected_status = _decision(expected_gates)
    expected_passed = expected_status in {"control_adequate", "treatment_gate_passed"}
    if (
        value["status"] != expected_status
        or value["passed"] is not expected_passed
        or value["treatment_authorized"]
        is not (expected_status == "treatment_gate_passed")
    ):
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    forbidden = (
        "group_id", "user_id", "message_id", "interaction_id", "image_url",
        "provider", "endpoint", "credential", "request_text",
        "ocr_text", "media_context", "first_candidate_at", "last_candidate_at",
        "input_path",
    )
    if any(item in rendered for item in forbidden):
        raise OCRDirectLocalInclusionGateError("gate_error:evaluation")
    return value


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1 or type(arguments[0]) is not str:
        print(_error_json("gate_error:type"))
        return 2
    try:
        result = evaluate_file(arguments[0])
    except OCRDirectLocalInclusionGateError as exc:
        print(_error_json(exc.code))
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return 0 if result["passed"] else 1


def _validated_target_record(
    payload: dict[str, Any],
    event: dict[str, Any],
) -> tuple[float, str, str, str, bool, bool, int, int, str] | None:
    event_keys = set(event)
    if (
        event_keys not in {_TARGET_KEYS, _TARGET_KEYS | {"uptime_s"}}
        or event.get("type") != "runtime_stat"
        or (
            "uptime_s" in event
            and (type(event["uptime_s"]) is not int or event["uptime_s"] < 0)
        )
    ):
        return None
    timestamp = _timestamp_seconds(payload.get("ts"))
    stage = _enum(event.get("stage"), _STAGES)
    status = _enum(event.get("status"), _STATUSES)
    inclusion_source = _enum(event.get("inclusion_source"), _INCLUSION_SOURCES)
    error_stage = _enum(event.get("error_stage"), _ERROR_STAGES)
    control_captured = event.get("control_captured")
    projected_captured = event.get("projected_captured")
    duration_ms = event.get("duration_ms")
    additional_wait_ms = event.get("additional_wait_ms")
    if (
        timestamp is None or stage is None or status is None
        or inclusion_source is None or error_stage is None
        or type(control_captured) is not bool
        or type(projected_captured) is not bool
        or type(duration_ms) is not int
        or type(additional_wait_ms) is not int
        or not 0 <= duration_ms <= 3_600_000
        or not 0 <= additional_wait_ms <= 3_600_000
    ):
        return None
    if stage == "candidate":
        valid = (
            status == "pending" and inclusion_source == "none"
            and not control_captured and not projected_captured
            and duration_ms == 0 and additional_wait_ms == 0
            and error_stage == "unknown"
        )
    elif stage == "prompt_outcome":
        valid = (
            status in {"completed", "timeout"}
            and additional_wait_ms == 0
            and error_stage == "unknown"
            and projected_captured is control_captured
            and (
                status == "completed"
                and (
                    (control_captured and inclusion_source in _CAPTURE_SOURCES)
                    or not control_captured
                )
                or status == "timeout"
                and inclusion_source == "none"
                and not control_captured
            )
        )
    elif stage == "late_completion":
        expected_additional = max(0, duration_ms - CONTROL_WAIT_MS)
        valid = (
            status in {"completed", "empty", "cancelled", "unknown"}
            and not control_captured
            and additional_wait_ms == expected_additional
            and error_stage == "unknown"
            and (
                status == "completed" and inclusion_source in _CAPTURE_SOURCES
                or status == "empty" and inclusion_source in _INCLUSION_SOURCES
                or status == "cancelled" and inclusion_source == "none"
                or status == "unknown" and inclusion_source == "unknown"
            )
            and projected_captured is (
                status == "completed"
                and inclusion_source in _CAPTURE_SOURCES
                and CONTROL_WAIT_MS < duration_ms <= TREATMENT_WAIT_MS
            )
        )
    else:
        valid = (
            status == "error" and inclusion_source == "unknown"
            and not control_captured and not projected_captured
            and additional_wait_ms == max(0, duration_ms - CONTROL_WAIT_MS)
            and error_stage in {"candidate_owner", "outcome_owner", "late_owner"}
        )
    if not valid:
        return None
    return (
        timestamp, stage, status, inclusion_source, control_captured,
        projected_captured, duration_ms, additional_wait_ms, error_stage,
    )


def _build_result(accumulator: _Accumulator) -> dict[str, Any]:
    if accumulator.first_candidate_at is None or accumulator.last_candidate_at is None:
        span_seconds = 0
    else:
        span_seconds = max(
            0,
            min(
                10 * 365 * 24 * 60 * 60,
                int(accumulator.last_candidate_at - accumulator.first_candidate_at),
            ),
        )
    pairing_loss = sum((
        accumulator.interrupted_prompt,
        accumulator.interrupted_late,
        accumulator.outcome_without_candidate,
        accumulator.late_without_timeout,
        accumulator.prompt_pending,
        accumulator.late_pending,
    ))
    counts = {
        "lines_seen": accumulator.lines_seen,
        "bridge_starts": accumulator.bridge_starts,
        "target_records": accumulator.target_records,
        "invalid_lines": accumulator.invalid_lines,
        "invalid_target_records": accumulator.invalid_target_records,
        "candidates": accumulator.candidates,
        "prompt_outcomes": accumulator.prompt_outcomes,
        "late_completions": accumulator.late_completions,
        "errors": accumulator.errors,
        "control_captures": accumulator.control_captures,
        "projected_captures": accumulator.projected_captures,
        "treatment_only_captures": accumulator.treatment_only_captures,
        "treatment_only_invalid_sources": accumulator.treatment_only_invalid_sources,
        "interrupted_prompt": accumulator.interrupted_prompt,
        "interrupted_late": accumulator.interrupted_late,
        "outcome_without_candidate": accumulator.outcome_without_candidate,
        "late_without_timeout": accumulator.late_without_timeout,
        "pending_prompt": accumulator.prompt_pending,
        "pending_late": accumulator.late_pending,
        "pairing_loss": pairing_loss,
    }
    control_rate = _rate(accumulator.control_captures, accumulator.candidates)
    projected_rate = _rate(accumulator.projected_captures, accumulator.candidates)
    gain = projected_rate - control_rate
    lower_bound = wilson_lower_bound(
        accumulator.projected_captures, accumulator.candidates
    )
    median_ms = accumulator.percentile_additional_wait_ms(0.5)
    p90_ms = accumulator.percentile_additional_wait_ms(0.9)
    gates = _gates(
        counts, span_seconds, control_rate, projected_rate, gain,
        lower_bound, median_ms, p90_ms,
    )
    status = _decision(gates)
    return {
        "schema": SCHEMA,
        "status": status,
        "passed": status in {"control_adequate", "treatment_gate_passed"},
        "treatment_authorized": status == "treatment_gate_passed",
        "content_hidden": True,
        "identifiers_hidden": True,
        "timestamps_hidden": True,
        "persistent_input_read_only": True,
        "production_wait_unchanged": True,
        "thresholds": _thresholds(),
        "counts": counts,
        "span": {
            "seconds": span_seconds,
            "days": round(span_seconds / 86400.0, 6),
        },
        "rates": {
            "control_capture": round(control_rate, 12),
            "projected_capture": round(projected_rate, 12),
            "absolute_gain": round(gain, 12),
        },
        "additional_wait": {
            "count": accumulator.treatment_only_captures,
            "total_ms": accumulator.additional_total_ms,
            "max_ms": accumulator.additional_max_ms,
            "median_ms": float(median_ms),
            "p90_ms": float(p90_ms),
        },
        "wilson": {
            "successes": accumulator.projected_captures,
            "total": accumulator.candidates,
            "lower_bound": round(lower_bound, 12),
        },
        "gates": gates,
    }


def _gates(
    counts: dict[str, int],
    span_seconds: int,
    control_rate: float,
    projected_rate: float,
    gain: float,
    lower_bound: float,
    median_ms: float,
    p90_ms: float,
) -> dict[str, bool]:
    return {
        "sample_count": counts["candidates"] >= MIN_CANDIDATES,
        "elapsed_span": span_seconds >= MIN_SPAN_SECONDS,
        "evidence_valid": counts["invalid_lines"] + counts["invalid_target_records"] == 0,
        "observer_errors_zero": counts["errors"] == 0,
        "pairing_balanced": counts["pairing_loss"] == 0,
        "control_adequate": control_rate >= MIN_CONTROL_CAPTURE_RATE,
        "projected_capture_rate": projected_rate >= MIN_TREATMENT_CAPTURE_RATE,
        "absolute_gain": gain >= MIN_ABSOLUTE_GAIN,
        "treatment_only_count": (
            counts["treatment_only_captures"] >= MIN_TREATMENT_ONLY_CAPTURES
        ),
        "treatment_wilson": lower_bound >= MIN_TREATMENT_WILSON_LOWER_BOUND,
        "treatment_only_median_wait": median_ms <= MAX_TREATMENT_ONLY_MEDIAN_WAIT_MS,
        "treatment_only_p90_wait": p90_ms <= MAX_TREATMENT_ONLY_P90_WAIT_MS,
        "treatment_sources_valid": counts["treatment_only_invalid_sources"] == 0,
    }


def _decision(gates: dict[str, bool]) -> str:
    if not gates["evidence_valid"]:
        return "invalid_evidence"
    if not all(gates[key] for key in (
        "observer_errors_zero", "pairing_balanced", "treatment_sources_valid",
    )):
        return "gate_failed"
    if not gates["sample_count"] or not gates["elapsed_span"]:
        return "insufficient_evidence"
    if gates["control_adequate"]:
        return "control_adequate"
    treatment_gates = (
        "projected_capture_rate", "absolute_gain", "treatment_only_count",
        "treatment_wilson", "treatment_only_median_wait",
        "treatment_only_p90_wait", "treatment_sources_valid",
    )
    return (
        "treatment_gate_passed"
        if all(gates[key] for key in treatment_gates)
        else "gate_failed"
    )


def _thresholds() -> dict[str, Any]:
    return {
        "control_wait_ms": CONTROL_WAIT_MS,
        "treatment_wait_ms": TREATMENT_WAIT_MS,
        "additional_wait_ms": ADDITIONAL_WAIT_MS,
        "minimum_candidates": MIN_CANDIDATES,
        "minimum_span_seconds": MIN_SPAN_SECONDS,
        "minimum_control_capture_rate": MIN_CONTROL_CAPTURE_RATE,
        "minimum_treatment_capture_rate": MIN_TREATMENT_CAPTURE_RATE,
        "minimum_absolute_gain": MIN_ABSOLUTE_GAIN,
        "minimum_treatment_only_captures": MIN_TREATMENT_ONLY_CAPTURES,
        "minimum_treatment_wilson_lower_bound": MIN_TREATMENT_WILSON_LOWER_BOUND,
        "maximum_treatment_only_median_wait_ms": MAX_TREATMENT_ONLY_MEDIAN_WAIT_MS,
        "maximum_treatment_only_p90_wait_ms": MAX_TREATMENT_ONLY_P90_WAIT_MS,
        "confidence_level": 0.95,
    }


def _exact_line_bytes(value: object) -> bytes | None:
    if type(value) is bytes:
        data = value
    elif type(value) is str:
        try:
            data = value.encode("utf-8")
        except UnicodeEncodeError:
            return None
    else:
        return None
    if not data or len(data) > MAX_LINE_BYTES:
        return None
    if data.endswith(b"\n"):
        data = data[:-1]
    if not data or b"\n" in data or b"\r" in data:
        return None
    return data


def _timestamp_seconds(value: object) -> float | None:
    if type(value) is not str or not value or len(value) > 64:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    try:
        result = parsed.timestamp()
    except (OverflowError, OSError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _enum(value: object, allowed: frozenset[str]) -> str | None:
    return value if type(value) is str and value in allowed else None


def _rate(successes: int, total: int) -> float:
    if total <= 0:
        return 0.0
    result = successes / total
    return result if math.isfinite(result) else 0.0


def _histogram_rank(histogram: list[int], rank: int) -> int:
    seen = 0
    for value, count in enumerate(histogram):
        seen += count
        if rank < seen:
            return value
    return 0


def _read_snapshot_lines(path: str) -> Iterator[bytes]:
    try:
        yield from runtime_stat_snapshot.iter_snapshot_lines(path)
    except runtime_stat_snapshot.RuntimeStatSnapshotError as exc:
        raise OCRDirectLocalInclusionGateError(f"gate_error:{exc.reason}") from None


def _error_json(code: str) -> str:
    safe = code if code in _ERROR_CODES else "gate_error:evaluation"
    return json.dumps(
        {
            "schema": SCHEMA,
            "status": "gate_error",
            "error": safe,
            "content_hidden": True,
            "identifiers_hidden": True,
            "timestamps_hidden": True,
            "production_wait_unchanged": True,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


if __name__ == "__main__":
    raise SystemExit(main())
