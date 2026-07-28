"""Cross-restart no-effect gate for a projected direct visual semantic grace."""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from datetime import datetime, timezone
import json
import math
import sys
from typing import Any, Callable

from . import ocr_dispatch_shadow
from . import runtime_stat_snapshot


SCHEMA = "ocr-direct-visual-semantic-grace-gate-v1"
TARGET_STAT = "ocr_semantic_skip_shadow"
START_STAT = "bridge_start"
Z_95 = 1.959963984540054
GRACE_MS = 6000
MIN_ELIGIBLE_COMPLETIONS = 30
MIN_SPAN_SECONDS = 7 * 24 * 60 * 60
MIN_CAPTURE_RATE = 0.80
MIN_CAPTURE_WILSON_LOWER_BOUND = 0.65
MIN_SEMANTIC_SUCCESS_RATE = 0.95
MAX_PROJECTED_MEDIAN_WAIT_MS = 5000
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
_ELIGIBLE_REASONS = frozenset({
    "visual_request",
    "not_local",
    "local_unusable",
    "local_too_short",
    "local_low_confidence",
})
_STATUSES = frozenset({"candidate", "completed", "error"})
_DECISIONS = frozenset(ocr_dispatch_shadow.DECISIONS)
_REASONS = frozenset(ocr_dispatch_shadow.REASONS)
_REQUEST_CLASSES = frozenset(ocr_dispatch_shadow.REQUEST_CLASSES)
_CHAR_BUCKETS = frozenset(ocr_dispatch_shadow.CHAR_BUCKETS)
_LINE_BUCKETS = frozenset(ocr_dispatch_shadow.LINE_BUCKETS)
_CONFIDENCE_BUCKETS = frozenset(ocr_dispatch_shadow.CONFIDENCE_BUCKETS)
_SEMANTIC_STATUSES = frozenset((*ocr_dispatch_shadow.SEMANTIC_STATUSES, "pending"))
_COMPARISONS = frozenset((*ocr_dispatch_shadow.COMPARISONS, "pending"))


class OCRDirectVisualGraceGateError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _ERROR_CODES else "gate_error:evaluation"
        super().__init__(safe)
        self.code = safe


EligibilityPredicate = Callable[[str, str, str], bool]


class _Accumulator:
    __slots__ = (
        "lines_seen",
        "bridge_starts",
        "target_records",
        "invalid_lines",
        "invalid_target_records",
        "candidates",
        "completions",
        "errors",
        "pending",
        "interrupted_candidates",
        "completion_without_candidate",
        "eligible_visual_completions",
        "excluded_completions",
        "within_grace_completions",
        "capture_successes",
        "semantic_successes",
        "first_eligible_at",
        "last_eligible_at",
        "wait_histogram",
        "wait_total_ms",
        "wait_max_ms",
        "_eligible_completion",
    )

    def __init__(self, eligibility: EligibilityPredicate | None = None) -> None:
        if eligibility is not None and not callable(eligibility):
            raise TypeError("eligibility predicate required")
        self._eligible_completion = (
            _eligible_visual_completion if eligibility is None else eligibility
        )
        self.lines_seen = 0
        self.bridge_starts = 0
        self.target_records = 0
        self.invalid_lines = 0
        self.invalid_target_records = 0
        self.candidates = 0
        self.completions = 0
        self.errors = 0
        self.pending = 0
        self.interrupted_candidates = 0
        self.completion_without_candidate = 0
        self.eligible_visual_completions = 0
        self.excluded_completions = 0
        self.within_grace_completions = 0
        self.capture_successes = 0
        self.semantic_successes = 0
        self.first_eligible_at: float | None = None
        self.last_eligible_at: float | None = None
        self.wait_histogram = [0] * (GRACE_MS + 1)
        self.wait_total_ms = 0
        self.wait_max_ms = 0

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
        if type(payload) is not dict:
            self.invalid_lines = self._increment(self.invalid_lines)
            return
        event = payload.get("event")
        if type(event) is not dict:
            self.invalid_lines = self._increment(self.invalid_lines)
            return
        stat_name = event.get("stat")
        if type(stat_name) is not str:
            self.invalid_lines = self._increment(self.invalid_lines)
            return
        if stat_name == START_STAT:
            self.bridge_starts = self._increment(self.bridge_starts)
            if self.pending:
                self.interrupted_candidates = self._increment(
                    self.interrupted_candidates,
                    self.pending,
                )
                self.pending = 0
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
            timestamp,
            status,
            decision,
            reason,
            request_class,
            semantic_status,
            duration,
        ) = record
        if status == "candidate":
            self.candidates = self._increment(self.candidates)
            self.pending = self._increment(self.pending)
            return
        if status == "error":
            self.errors = self._increment(self.errors)
            self._consume_pending()
            return

        self.completions = self._increment(self.completions)
        self._consume_pending()
        if not self._eligible_completion(decision, reason, request_class):
            self.excluded_completions = self._increment(
                self.excluded_completions
            )
            return
        self.eligible_visual_completions = self._increment(
            self.eligible_visual_completions
        )
        projected_wait = min(duration, GRACE_MS)
        self.wait_histogram[projected_wait] = self._increment(
            self.wait_histogram[projected_wait]
        )
        self.wait_total_ms = self._increment(self.wait_total_ms, projected_wait)
        self.wait_max_ms = max(self.wait_max_ms, projected_wait)
        if duration <= GRACE_MS:
            self.within_grace_completions = self._increment(
                self.within_grace_completions
            )
        if semantic_status == "ok":
            self.semantic_successes = self._increment(self.semantic_successes)
            if duration <= GRACE_MS:
                self.capture_successes = self._increment(self.capture_successes)
        self.first_eligible_at = (
            timestamp
            if self.first_eligible_at is None
            else min(self.first_eligible_at, timestamp)
        )
        self.last_eligible_at = (
            timestamp
            if self.last_eligible_at is None
            else max(self.last_eligible_at, timestamp)
        )

    def _consume_pending(self) -> None:
        if self.pending > 0:
            self.pending -= 1
        else:
            self.completion_without_candidate = self._increment(
                self.completion_without_candidate
            )

    def median_wait_ms(self) -> float:
        total = self.eligible_visual_completions
        if total <= 0:
            return 0.0
        left_rank = (total - 1) // 2
        right_rank = total // 2
        seen = 0
        left_value = 0
        right_value = 0
        for value, count in enumerate(self.wait_histogram):
            next_seen = seen + count
            if seen <= left_rank < next_seen:
                left_value = value
            if seen <= right_rank < next_seen:
                right_value = value
                return (left_value + right_value) / 2.0
            seen = next_seen
        return 0.0


def wilson_lower_bound(successes: object, total: object) -> float:
    if type(successes) is not int or type(total) is not int:
        raise OCRDirectVisualGraceGateError("gate_error:type")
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
    if not math.isfinite(result):
        return 0.0
    return max(0.0, min(1.0, result))


def evaluate_lines(lines: object) -> dict[str, Any]:
    if not isinstance(lines, Iterable) or isinstance(lines, (str, bytes, bytearray)):
        raise OCRDirectVisualGraceGateError("gate_error:type")
    accumulator = _Accumulator()
    try:
        for line in lines:
            accumulator.process(line)
    except OCRDirectVisualGraceGateError:
        raise
    except Exception:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation") from None
    result = _build_result(accumulator)
    validate_result(result)
    return result


def evaluate_file(path: object) -> dict[str, Any]:
    if type(path) is not str or not path:
        raise OCRDirectVisualGraceGateError("gate_error:type")
    return evaluate_lines(_read_snapshot_lines(path))


def validate_result(value: object) -> dict[str, Any]:
    if type(value) is not dict:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    expected = {
        "schema", "status", "passed", "content_hidden", "identifiers_hidden",
        "timestamps_hidden", "persistent_input_read_only", "production_unchanged",
        "thresholds", "counts", "span", "rates", "projected_wait", "wilson",
        "gates",
    }
    if set(value) != expected:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    if value.get("schema") != SCHEMA or type(value.get("passed")) is not bool:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    if value.get("status") not in {
        "passed", "insufficient_evidence", "gate_failed", "invalid_evidence"
    }:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    for key in (
        "content_hidden", "identifiers_hidden", "timestamps_hidden",
        "persistent_input_read_only", "production_unchanged",
    ):
        if value.get(key) is not True:
            raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    thresholds = value.get("thresholds")
    if thresholds != {
        "grace_ms": GRACE_MS,
        "minimum_eligible_completions": MIN_ELIGIBLE_COMPLETIONS,
        "minimum_span_seconds": MIN_SPAN_SECONDS,
        "minimum_capture_rate": MIN_CAPTURE_RATE,
        "minimum_capture_wilson_lower_bound": MIN_CAPTURE_WILSON_LOWER_BOUND,
        "minimum_semantic_success_rate": MIN_SEMANTIC_SUCCESS_RATE,
        "maximum_projected_median_wait_ms": MAX_PROJECTED_MEDIAN_WAIT_MS,
        "confidence_level": 0.95,
    }:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    count_keys = {
        "lines_seen", "bridge_starts", "target_records", "invalid_lines",
        "invalid_target_records", "candidates", "completions", "errors",
        "eligible_visual_completions", "excluded_completions",
        "within_grace_completions", "projected_timeouts", "capture_successes",
        "semantic_successes", "semantic_failures", "interrupted_candidates",
        "completion_without_candidate", "pending_candidates", "pairing_loss",
    }
    counts = value.get("counts")
    if (
        type(counts) is not dict
        or set(counts) != count_keys
        or any(type(item) is not int or item < 0 for item in counts.values())
    ):
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    if counts["target_records"] != (
        counts["candidates"] + counts["completions"] + counts["errors"]
        + counts["invalid_target_records"]
    ):
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    if counts["completions"] != (
        counts["eligible_visual_completions"] + counts["excluded_completions"]
    ):
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    eligible = counts["eligible_visual_completions"]
    if counts["projected_timeouts"] != eligible - counts["within_grace_completions"]:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    if counts["semantic_failures"] != eligible - counts["semantic_successes"]:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    if not (
        counts["capture_successes"]
        <= counts["within_grace_completions"]
        <= eligible
    ):
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    if not counts["capture_successes"] <= counts["semantic_successes"] <= eligible:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    if counts["pairing_loss"] != (
        counts["interrupted_candidates"]
        + counts["completion_without_candidate"]
        + counts["pending_candidates"]
    ):
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")

    span = value.get("span")
    if (
        type(span) is not dict
        or set(span) != {"seconds", "days"}
        or type(span.get("seconds")) is not int
        or span["seconds"] < 0
        or type(span.get("days")) not in {int, float}
        or not math.isfinite(float(span["days"]))
        or span["days"] != round(span["seconds"] / 86400.0, 6)
    ):
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    capture_rate = _rate(counts["capture_successes"], eligible)
    semantic_rate = _rate(counts["semantic_successes"], eligible)
    rates = value.get("rates")
    if rates != {
        "capture": round(capture_rate, 12),
        "semantic_success": round(semantic_rate, 12),
    }:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    waits = value.get("projected_wait")
    if (
        type(waits) is not dict
        or set(waits) != {"count", "total_ms", "max_ms", "median_ms"}
        or waits.get("count") != eligible
        or type(waits.get("total_ms")) is not int
        or waits["total_ms"] < 0
        or waits["total_ms"] > eligible * GRACE_MS
        or type(waits.get("max_ms")) is not int
        or waits["max_ms"] < 0
        or waits["max_ms"] > GRACE_MS
        or type(waits.get("median_ms")) is not float
        or not math.isfinite(waits["median_ms"])
        or waits["median_ms"] < 0
        or waits["median_ms"] > waits["max_ms"]
    ):
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    expected_lower = round(
        wilson_lower_bound(counts["capture_successes"], eligible),
        12,
    )
    wilson = value.get("wilson")
    if wilson != {
        "successes": counts["capture_successes"],
        "total": eligible,
        "lower_bound": expected_lower,
    }:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    expected_gates = {
        "sample_count": eligible >= MIN_ELIGIBLE_COMPLETIONS,
        "elapsed_span": span["seconds"] >= MIN_SPAN_SECONDS,
        "capture_rate": capture_rate >= MIN_CAPTURE_RATE,
        "capture_wilson": expected_lower >= MIN_CAPTURE_WILSON_LOWER_BOUND,
        "semantic_success": semantic_rate >= MIN_SEMANTIC_SUCCESS_RATE,
        "projected_median_wait": (
            waits["median_ms"] <= MAX_PROJECTED_MEDIAN_WAIT_MS
        ),
        "observer_errors_zero": counts["errors"] == 0,
        "evidence_valid": (
            counts["invalid_lines"] + counts["invalid_target_records"] == 0
        ),
        "pairing_balanced": counts["pairing_loss"] == 0,
    }
    gates = value.get("gates")
    if gates != expected_gates or any(type(item) is not bool for item in gates.values()):
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    passed = all(gates.values())
    hard_failed = not all(
        gates[key]
        for key in (
            "observer_errors_zero", "evidence_valid", "pairing_balanced",
        )
    )
    expected_status = (
        "passed"
        if passed
        else "invalid_evidence"
        if not gates["evidence_valid"]
        else "gate_failed"
        if hard_failed or (gates["sample_count"] and gates["elapsed_span"])
        else "insufficient_evidence"
    )
    if value["passed"] is not passed or value["status"] != expected_status:
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    forbidden = (
        "group_id", "user_id", "message_id", "image_url", "provider",
        "endpoint", "credential", "prompt", "request_text", "local_text",
        "semantic_text", "first_eligible_at", "last_eligible_at", "input_path",
    )
    if any(item in rendered for item in forbidden):
        raise OCRDirectVisualGraceGateError("gate_error:evaluation")
    return value


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1 or type(arguments[0]) is not str:
        print(_error_json("gate_error:type"))
        return 2
    try:
        result = evaluate_file(arguments[0])
    except OCRDirectVisualGraceGateError as exc:
        print(_error_json(exc.code))
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return 0 if result["passed"] else 1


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


def _validated_target_record(
    payload: dict[str, Any],
    event: dict[str, Any],
) -> tuple[float, str, str, str, str, str, int] | None:
    timestamp = _timestamp_seconds(payload.get("ts"))
    status = _enum(event.get("status"), _STATUSES)
    decision = _enum(event.get("decision"), _DECISIONS)
    reason = _enum(event.get("reason"), _REASONS)
    request_class = _enum(event.get("request_class"), _REQUEST_CLASSES)
    char_bucket = _enum(event.get("local_char_bucket"), _CHAR_BUCKETS)
    line_bucket = _enum(event.get("local_line_bucket"), _LINE_BUCKETS)
    confidence_bucket = _enum(
        event.get("local_confidence_bucket"),
        _CONFIDENCE_BUCKETS,
    )
    semantic_status = _enum(event.get("semantic_status"), _SEMANTIC_STATUSES)
    comparison = _enum(event.get("comparison"), _COMPARISONS)
    description = event.get("description_present")
    duration = event.get("duration_ms")
    values = (
        timestamp, status, decision, reason, request_class, char_bucket,
        line_bucket, confidence_bucket, semantic_status, comparison,
    )
    if any(item is None for item in values):
        return None
    if type(description) is not bool or type(duration) is not int:
        return None
    if duration < 0 or duration > 3_600_000:
        return None
    if not _policy_combination_valid(decision, reason, request_class):
        return None
    if status == "candidate":
        if semantic_status != "pending" or comparison != "pending":
            return None
        if description is not False or duration != 0:
            return None
    elif status == "completed":
        if semantic_status == "pending" or comparison == "pending":
            return None
        if decision == "eligible" and comparison == "not_eligible":
            return None
        if decision == "keep_semantic" and comparison != "not_eligible":
            return None
    else:
        if semantic_status != "error" or comparison != "semantic_error":
            return None
        if description is not False:
            return None
    return (
        timestamp,
        status,
        decision,
        reason,
        request_class,
        semantic_status,
        duration,
    )


def _policy_combination_valid(
    decision: str,
    reason: str,
    request_class: str,
) -> bool:
    if (decision == "eligible") != (reason == "eligible"):
        return False
    if reason == "visual_request":
        return request_class == "visual"
    if reason == "ambiguous_request":
        return request_class == "ambiguous"
    if reason == "eligible":
        return request_class in {"text_only", "background"}
    return True


def _eligible_visual_completion(
    decision: str,
    reason: str,
    request_class: str,
) -> bool:
    return (
        request_class == "visual"
        and decision == "keep_semantic"
        and reason in _ELIGIBLE_REASONS
    )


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


def _build_result(accumulator: _Accumulator) -> dict[str, Any]:
    eligible = accumulator.eligible_visual_completions
    capture_rate = _rate(accumulator.capture_successes, eligible)
    semantic_rate = _rate(accumulator.semantic_successes, eligible)
    lower_bound = wilson_lower_bound(accumulator.capture_successes, eligible)
    if accumulator.first_eligible_at is None or accumulator.last_eligible_at is None:
        span_seconds = 0
    else:
        span_seconds = max(
            0,
            min(
                10 * 365 * 24 * 60 * 60,
                int(accumulator.last_eligible_at - accumulator.first_eligible_at),
            ),
        )
    pairing_loss = (
        accumulator.interrupted_candidates
        + accumulator.completion_without_candidate
        + accumulator.pending
    )
    median_wait = accumulator.median_wait_ms()
    counts = {
        "lines_seen": accumulator.lines_seen,
        "bridge_starts": accumulator.bridge_starts,
        "target_records": accumulator.target_records,
        "invalid_lines": accumulator.invalid_lines,
        "invalid_target_records": accumulator.invalid_target_records,
        "candidates": accumulator.candidates,
        "completions": accumulator.completions,
        "errors": accumulator.errors,
        "eligible_visual_completions": eligible,
        "excluded_completions": accumulator.excluded_completions,
        "within_grace_completions": accumulator.within_grace_completions,
        "projected_timeouts": eligible - accumulator.within_grace_completions,
        "capture_successes": accumulator.capture_successes,
        "semantic_successes": accumulator.semantic_successes,
        "semantic_failures": eligible - accumulator.semantic_successes,
        "interrupted_candidates": accumulator.interrupted_candidates,
        "completion_without_candidate": accumulator.completion_without_candidate,
        "pending_candidates": accumulator.pending,
        "pairing_loss": pairing_loss,
    }
    gates = {
        "sample_count": eligible >= MIN_ELIGIBLE_COMPLETIONS,
        "elapsed_span": span_seconds >= MIN_SPAN_SECONDS,
        "capture_rate": capture_rate >= MIN_CAPTURE_RATE,
        "capture_wilson": lower_bound >= MIN_CAPTURE_WILSON_LOWER_BOUND,
        "semantic_success": semantic_rate >= MIN_SEMANTIC_SUCCESS_RATE,
        "projected_median_wait": median_wait <= MAX_PROJECTED_MEDIAN_WAIT_MS,
        "observer_errors_zero": accumulator.errors == 0,
        "evidence_valid": (
            accumulator.invalid_lines + accumulator.invalid_target_records == 0
        ),
        "pairing_balanced": pairing_loss == 0,
    }
    passed = all(gates.values())
    hard_failed = not all(
        gates[key]
        for key in (
            "observer_errors_zero", "evidence_valid", "pairing_balanced",
        )
    )
    if passed:
        status = "passed"
    elif not gates["evidence_valid"]:
        status = "invalid_evidence"
    elif hard_failed or (gates["sample_count"] and gates["elapsed_span"]):
        status = "gate_failed"
    else:
        status = "insufficient_evidence"
    return {
        "schema": SCHEMA,
        "status": status,
        "passed": passed,
        "content_hidden": True,
        "identifiers_hidden": True,
        "timestamps_hidden": True,
        "persistent_input_read_only": True,
        "production_unchanged": True,
        "thresholds": {
            "grace_ms": GRACE_MS,
            "minimum_eligible_completions": MIN_ELIGIBLE_COMPLETIONS,
            "minimum_span_seconds": MIN_SPAN_SECONDS,
            "minimum_capture_rate": MIN_CAPTURE_RATE,
            "minimum_capture_wilson_lower_bound": MIN_CAPTURE_WILSON_LOWER_BOUND,
            "minimum_semantic_success_rate": MIN_SEMANTIC_SUCCESS_RATE,
            "maximum_projected_median_wait_ms": MAX_PROJECTED_MEDIAN_WAIT_MS,
            "confidence_level": 0.95,
        },
        "counts": counts,
        "span": {
            "seconds": span_seconds,
            "days": round(span_seconds / 86400.0, 6),
        },
        "rates": {
            "capture": round(capture_rate, 12),
            "semantic_success": round(semantic_rate, 12),
        },
        "projected_wait": {
            "count": eligible,
            "total_ms": accumulator.wait_total_ms,
            "max_ms": accumulator.wait_max_ms,
            "median_ms": float(median_wait),
        },
        "wilson": {
            "successes": accumulator.capture_successes,
            "total": eligible,
            "lower_bound": round(lower_bound, 12),
        },
        "gates": gates,
    }


def _read_snapshot_lines(path: str) -> Iterator[bytes]:
    try:
        yield from runtime_stat_snapshot.iter_snapshot_lines(path)
    except runtime_stat_snapshot.RuntimeStatSnapshotError as exc:
        raise OCRDirectVisualGraceGateError(f"gate_error:{exc.reason}") from None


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
            "production_unchanged": True,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


if __name__ == "__main__":
    raise SystemExit(main())
