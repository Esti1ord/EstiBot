"""Cross-restart aggregate gate for the Phase-16 OCR confidence Shadow.

The evaluator reads only content-safe runtime-stat JSONL, streams a fixed
aggregate, and can never return a production dispatch decision.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from datetime import datetime, timezone
from pathlib import Path
import json
import math
import os
import stat as stat_module
import sys
from typing import Any

from . import ocr_background_confidence_shadow as confidence_shadow
from . import ocr_dispatch_shadow


SCHEMA = "ocr-background-confidence-live-gate-v1"
TARGET_STAT = "ocr_background_confidence_shadow"
START_STAT = "bridge_start"
Z_95 = 1.959963984540054
MIN_SUCCESSFUL_TREATMENT_ONLY = 100
MIN_SPAN_SECONDS = 7 * 24 * 60 * 60
MIN_WILSON_LOWER_BOUND = 0.95
MAX_FILE_BYTES = 2 * 1024 * 1024 * 1024
MAX_LINE_BYTES = 64 * 1024

_ERROR_CODES = frozenset({
    "gate_error:type",
    "gate_error:input_state",
    "gate_error:input_size",
    "gate_error:read",
    "gate_error:evaluation",
})
_ERROR_STAGES = frozenset({"candidate_owner", "completion_owner", "unknown"})
_ELIGIBILITY_PAIRS = frozenset((*confidence_shadow.ELIGIBILITY_PAIRS, "unknown"))
_REASONS = frozenset((*ocr_dispatch_shadow.REASONS, "unknown"))
_CHAR_BUCKETS = frozenset((*ocr_dispatch_shadow.CHAR_BUCKETS, "unknown"))
_LINE_BUCKETS = frozenset((*ocr_dispatch_shadow.LINE_BUCKETS, "unknown"))
_CONFIDENCE_BUCKETS = frozenset((*ocr_dispatch_shadow.CONFIDENCE_BUCKETS, "unknown"))
_SEMANTIC_STATUSES = frozenset(
    (*ocr_dispatch_shadow.SEMANTIC_STATUSES, "pending", "unknown")
)
_COMPARISONS = frozenset((*ocr_dispatch_shadow.COMPARISONS, "pending", "unknown"))


class OCRBackgroundConfidenceGateError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _ERROR_CODES else "gate_error:evaluation"
        super().__init__(safe)
        self.code = safe


class _Accumulator:
    __slots__ = (
        "lines_seen",
        "bridge_starts",
        "phase16_records",
        "invalid_lines",
        "invalid_target_records",
        "candidates",
        "completions",
        "errors",
        "pending",
        "interrupted_candidates",
        "completion_without_candidate",
        "pairs",
        "treatment_only_semantic_successes",
        "agreement_successes",
        "first_success_at",
        "last_success_at",
    )

    def __init__(self) -> None:
        self.lines_seen = 0
        self.bridge_starts = 0
        self.phase16_records = 0
        self.invalid_lines = 0
        self.invalid_target_records = 0
        self.candidates = 0
        self.completions = 0
        self.errors = 0
        self.pending = 0
        self.interrupted_candidates = 0
        self.completion_without_candidate = 0
        self.pairs = {key: 0 for key in confidence_shadow.ELIGIBILITY_PAIRS}
        self.treatment_only_semantic_successes = 0
        self.agreement_successes = 0
        self.first_success_at: float | None = None
        self.last_success_at: float | None = None

    def process(self, raw_line: object) -> None:
        self.lines_seen += 1
        line = _exact_line_bytes(raw_line)
        if line is None:
            self.invalid_lines += 1
            return
        try:
            payload = json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError):
            self.invalid_lines += 1
            return
        if type(payload) is not dict:
            self.invalid_lines += 1
            return
        event = payload.get("event")
        if type(event) is not dict:
            self.invalid_lines += 1
            return
        stat_name = event.get("stat")
        if type(stat_name) is not str:
            self.invalid_lines += 1
            return
        if stat_name == START_STAT:
            self.bridge_starts += 1
            if self.pending:
                self.interrupted_candidates += self.pending
                self.pending = 0
            return
        if stat_name != TARGET_STAT:
            return
        self.phase16_records += 1
        validated = _validated_target_record(payload, event)
        if validated is None:
            self.invalid_target_records += 1
            return
        timestamp, status, pair, semantic_status, comparison, error_stage = validated
        if status == "candidate":
            self.candidates += 1
            self.pending += 1
            if pair in self.pairs:
                self.pairs[pair] += 1
            return
        if status == "completed":
            self.completions += 1
            self._consume_pending()
            if pair == "treatment_only" and semantic_status == "ok":
                self.treatment_only_semantic_successes += 1
                if comparison in {"exact", "high"}:
                    self.agreement_successes += 1
                self.first_success_at = (
                    timestamp
                    if self.first_success_at is None
                    else min(self.first_success_at, timestamp)
                )
                self.last_success_at = (
                    timestamp
                    if self.last_success_at is None
                    else max(self.last_success_at, timestamp)
                )
            return
        self.errors += 1
        if error_stage == "completion_owner":
            self._consume_pending()

    def _consume_pending(self) -> None:
        if self.pending > 0:
            self.pending -= 1
        else:
            self.completion_without_candidate += 1


def wilson_lower_bound(successes: object, total: object) -> float:
    if type(successes) is not int or type(total) is not int:
        raise OCRBackgroundConfidenceGateError("gate_error:type")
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
        raise OCRBackgroundConfidenceGateError("gate_error:type")
    accumulator = _Accumulator()
    try:
        for line in lines:
            accumulator.process(line)
    except OCRBackgroundConfidenceGateError:
        raise
    except Exception:
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation") from None
    result = _build_result(accumulator)
    validate_result(result)
    return result


def evaluate_file(path: object) -> dict[str, Any]:
    if type(path) is not str or not path:
        raise OCRBackgroundConfidenceGateError("gate_error:type")
    return evaluate_lines(_read_snapshot_lines(path))


def validate_result(value: object) -> dict[str, Any]:
    if type(value) is not dict:
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    expected = {
        "schema", "status", "passed", "content_hidden", "identifiers_hidden",
        "timestamps_hidden", "persistent_input_read_only", "production_unchanged",
        "thresholds", "counts", "span", "wilson", "gates",
    }
    if set(value) != expected:
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    if value.get("schema") != SCHEMA or type(value.get("passed")) is not bool:
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    if value.get("status") not in {
        "passed", "insufficient_evidence", "gate_failed", "invalid_evidence"
    }:
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    for key in (
        "content_hidden", "identifiers_hidden", "timestamps_hidden",
        "persistent_input_read_only", "production_unchanged",
    ):
        if value.get(key) is not True:
            raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    thresholds = value.get("thresholds")
    if thresholds != {
        "minimum_successful_treatment_only": MIN_SUCCESSFUL_TREATMENT_ONLY,
        "minimum_span_seconds": MIN_SPAN_SECONDS,
        "minimum_wilson_lower_bound": MIN_WILSON_LOWER_BOUND,
        "confidence_level": 0.95,
    }:
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    count_keys = {
        "lines_seen", "bridge_starts", "phase16_records", "invalid_lines",
        "invalid_target_records", "candidates", "completions", "errors",
        "both_keep_candidates", "treatment_only_candidates",
        "both_eligible_candidates", "control_only_candidates",
        "treatment_only_semantic_successes", "agreement_successes",
        "interrupted_candidates", "completion_without_candidate",
        "pending_candidates", "pairing_loss",
    }
    counts = value.get("counts")
    if (
        type(counts) is not dict
        or set(counts) != count_keys
        or any(type(item) is not int or item < 0 for item in counts.values())
    ):
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    if counts["phase16_records"] != (
        counts["candidates"] + counts["completions"] + counts["errors"]
        + counts["invalid_target_records"]
    ):
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    if counts["candidates"] != sum(
        counts[key]
        for key in (
            "both_keep_candidates", "treatment_only_candidates",
            "both_eligible_candidates", "control_only_candidates",
        )
    ):
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    if counts["pairing_loss"] != (
        counts["interrupted_candidates"]
        + counts["completion_without_candidate"]
        + counts["pending_candidates"]
    ):
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    if not (
        counts["agreement_successes"]
        <= counts["treatment_only_semantic_successes"]
        <= counts["completions"]
    ):
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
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
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    wilson = value.get("wilson")
    expected_lower = round(
        wilson_lower_bound(
            counts["agreement_successes"],
            counts["treatment_only_semantic_successes"],
        ),
        12,
    )
    if (
        type(wilson) is not dict
        or set(wilson) != {"successes", "total", "lower_bound"}
        or wilson.get("successes") != counts["agreement_successes"]
        or wilson.get("total") != counts["treatment_only_semantic_successes"]
        or type(wilson.get("lower_bound")) is not float
        or wilson["lower_bound"] != expected_lower
    ):
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    expected_gates = {
        "sample_count": counts["treatment_only_semantic_successes"]
        >= MIN_SUCCESSFUL_TREATMENT_ONLY,
        "elapsed_span": span["seconds"] >= MIN_SPAN_SECONDS,
        "wilson_agreement": expected_lower >= MIN_WILSON_LOWER_BOUND,
        "control_only_zero": counts["control_only_candidates"] == 0,
        "observer_errors_zero": counts["errors"] == 0,
        "evidence_valid": (
            counts["invalid_lines"] + counts["invalid_target_records"] == 0
        ),
        "pairing_balanced": counts["pairing_loss"] == 0,
    }
    gates = value.get("gates")
    if gates != expected_gates or any(type(item) is not bool for item in gates.values()):
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    passed = all(gates.values())
    hard_failed = not all(
        gates[key]
        for key in (
            "control_only_zero", "observer_errors_zero", "evidence_valid",
            "pairing_balanced",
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
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    forbidden = (
        "group_id", "user_id", "message_id", "image_url", "provider",
        "endpoint", "credential", "prompt", "local_text", "semantic_text",
        "first_success_at", "last_success_at", "input_path",
    )
    if any(item in rendered for item in forbidden):
        raise OCRBackgroundConfidenceGateError("gate_error:evaluation")
    return value


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1 or type(arguments[0]) is not str:
        print(_error_json("gate_error:type"))
        return 2
    try:
        result = evaluate_file(arguments[0])
    except OCRBackgroundConfidenceGateError as exc:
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
) -> tuple[float, str, str, str, str, str] | None:
    timestamp = _timestamp_seconds(payload.get("ts"))
    status = _enum(event.get("status"), {"candidate", "completed", "error"})
    pair = _enum(event.get("eligibility_pair"), _ELIGIBILITY_PAIRS)
    control_reason = _enum(event.get("control_reason"), _REASONS)
    treatment_reason = _enum(event.get("treatment_reason"), _REASONS)
    char_bucket = _enum(event.get("local_char_bucket"), _CHAR_BUCKETS)
    line_bucket = _enum(event.get("local_line_bucket"), _LINE_BUCKETS)
    confidence_bucket = _enum(
        event.get("local_confidence_bucket"), _CONFIDENCE_BUCKETS
    )
    semantic_status = _enum(event.get("semantic_status"), _SEMANTIC_STATUSES)
    comparison = _enum(event.get("comparison"), _COMPARISONS)
    description = event.get("description_present")
    duration = event.get("duration_ms")
    error_stage = _enum(event.get("error_stage", "unknown"), _ERROR_STAGES)
    values = (
        timestamp, status, pair, control_reason, treatment_reason, char_bucket,
        line_bucket, confidence_bucket, semantic_status, comparison, error_stage,
    )
    if any(item is None for item in values):
        return None
    if type(description) is not bool or type(duration) is not int:
        return None
    if duration < 0 or duration > 3_600_000:
        return None
    if status == "candidate":
        if semantic_status != "pending" or comparison != "pending" or duration != 0:
            return None
        if pair == "unknown":
            return None
    elif status == "completed":
        if semantic_status in {"pending", "unknown"}:
            return None
        if comparison in {"pending", "unknown"} or pair == "unknown":
            return None
    else:
        if semantic_status != "error" or comparison != "semantic_error":
            return None
        if error_stage == "unknown":
            return None
    return timestamp, status, pair, semantic_status, comparison, error_stage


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
    if not math.isfinite(result):
        return None
    return result


def _enum(value: object, allowed: frozenset[str] | set[str]) -> str | None:
    return value if type(value) is str and value in allowed else None


def _build_result(accumulator: _Accumulator) -> dict[str, Any]:
    total = accumulator.treatment_only_semantic_successes
    successes = accumulator.agreement_successes
    lower_bound = wilson_lower_bound(successes, total)
    if accumulator.first_success_at is None or accumulator.last_success_at is None:
        span_seconds = 0
    else:
        span_seconds = max(
            0,
            min(
                10 * 365 * 24 * 60 * 60,
                int(accumulator.last_success_at - accumulator.first_success_at),
            ),
        )
    malformed = accumulator.invalid_lines + accumulator.invalid_target_records
    pairing_loss = (
        accumulator.interrupted_candidates
        + accumulator.completion_without_candidate
        + accumulator.pending
    )
    gates = {
        "sample_count": total >= MIN_SUCCESSFUL_TREATMENT_ONLY,
        "elapsed_span": span_seconds >= MIN_SPAN_SECONDS,
        "wilson_agreement": lower_bound >= MIN_WILSON_LOWER_BOUND,
        "control_only_zero": accumulator.pairs["control_only"] == 0,
        "observer_errors_zero": accumulator.errors == 0,
        "evidence_valid": malformed == 0,
        "pairing_balanced": pairing_loss == 0,
    }
    passed = all(gates.values())
    hard_failed = not all(
        gates[key]
        for key in (
            "control_only_zero", "observer_errors_zero", "evidence_valid",
            "pairing_balanced",
        )
    )
    if passed:
        status = "passed"
    elif malformed:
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
            "minimum_successful_treatment_only": MIN_SUCCESSFUL_TREATMENT_ONLY,
            "minimum_span_seconds": MIN_SPAN_SECONDS,
            "minimum_wilson_lower_bound": MIN_WILSON_LOWER_BOUND,
            "confidence_level": 0.95,
        },
        "counts": {
            "lines_seen": accumulator.lines_seen,
            "bridge_starts": accumulator.bridge_starts,
            "phase16_records": accumulator.phase16_records,
            "invalid_lines": accumulator.invalid_lines,
            "invalid_target_records": accumulator.invalid_target_records,
            "candidates": accumulator.candidates,
            "completions": accumulator.completions,
            "errors": accumulator.errors,
            "both_keep_candidates": accumulator.pairs["both_keep"],
            "treatment_only_candidates": accumulator.pairs["treatment_only"],
            "both_eligible_candidates": accumulator.pairs["both_eligible"],
            "control_only_candidates": accumulator.pairs["control_only"],
            "treatment_only_semantic_successes": total,
            "agreement_successes": successes,
            "interrupted_candidates": accumulator.interrupted_candidates,
            "completion_without_candidate": accumulator.completion_without_candidate,
            "pending_candidates": accumulator.pending,
            "pairing_loss": pairing_loss,
        },
        "span": {
            "seconds": span_seconds,
            "days": round(span_seconds / 86400.0, 6),
        },
        "wilson": {
            "successes": successes,
            "total": total,
            "lower_bound": round(lower_bound, 12),
        },
        "gates": gates,
    }


def _read_snapshot_lines(path: str) -> Iterator[bytes]:
    if not _parent_chain_is_safe(path):
        raise OCRBackgroundConfidenceGateError("gate_error:input_state")
    try:
        before = os.lstat(path)
    except OSError:
        raise OCRBackgroundConfidenceGateError("gate_error:input_state") from None
    if (
        not stat_module.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or before.st_size < 0
    ):
        raise OCRBackgroundConfidenceGateError("gate_error:input_state")
    if before.st_size > MAX_FILE_BYTES:
        raise OCRBackgroundConfidenceGateError("gate_error:input_size")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError:
        raise OCRBackgroundConfidenceGateError("gate_error:input_state") from None
    try:
        opened = os.fstat(descriptor)
        if (
            opened.st_dev != before.st_dev
            or opened.st_ino != before.st_ino
            or opened.st_nlink != 1
            or not stat_module.S_ISREG(opened.st_mode)
            or opened.st_size != before.st_size
        ):
            raise OCRBackgroundConfidenceGateError("gate_error:input_state")
        remaining = opened.st_size
        buffered = b""
        while remaining:
            try:
                chunk = os.read(descriptor, min(64 * 1024, remaining))
            except OSError:
                raise OCRBackgroundConfidenceGateError("gate_error:read") from None
            if not chunk:
                raise OCRBackgroundConfidenceGateError("gate_error:read")
            remaining -= len(chunk)
            buffered += chunk
            while True:
                boundary = buffered.find(b"\n")
                if boundary < 0:
                    if len(buffered) > MAX_LINE_BYTES:
                        raise OCRBackgroundConfidenceGateError("gate_error:input_size")
                    break
                line = buffered[: boundary + 1]
                buffered = buffered[boundary + 1 :]
                if len(line) > MAX_LINE_BYTES:
                    raise OCRBackgroundConfidenceGateError("gate_error:input_size")
                yield line
        if buffered:
            raise OCRBackgroundConfidenceGateError("gate_error:read")
        after = os.fstat(descriptor)
        if (
            after.st_dev != opened.st_dev
            or after.st_ino != opened.st_ino
            or after.st_nlink != 1
            or after.st_size < opened.st_size
        ):
            raise OCRBackgroundConfidenceGateError("gate_error:input_state")
    finally:
        os.close(descriptor)


def _parent_chain_is_safe(path: str) -> bool:
    try:
        parent = Path(os.path.abspath(path)).parent
        chain = tuple(reversed((parent, *parent.parents)))
        for item in chain:
            value = os.lstat(item)
            if stat_module.S_ISLNK(value.st_mode) or not stat_module.S_ISDIR(value.st_mode):
                return False
    except (OSError, RuntimeError, ValueError):
        return False
    return True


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
