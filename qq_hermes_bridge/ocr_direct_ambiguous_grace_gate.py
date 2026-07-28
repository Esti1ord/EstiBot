"""No-effect gate for ambiguous direct requests with missing local OCR."""
from __future__ import annotations

from collections.abc import Iterable, Iterator
import json
import math
import sys
from typing import Any

from . import ocr_direct_visual_grace_gate as visual_gate
from . import runtime_stat_snapshot


SCHEMA = "ocr-direct-ambiguous-local-miss-semantic-grace-gate-v1"
TARGET_STAT = visual_gate.TARGET_STAT
START_STAT = visual_gate.START_STAT
GRACE_MS = visual_gate.GRACE_MS
MIN_ELIGIBLE_COMPLETIONS = visual_gate.MIN_ELIGIBLE_COMPLETIONS
MIN_SPAN_SECONDS = visual_gate.MIN_SPAN_SECONDS
MIN_CAPTURE_RATE = visual_gate.MIN_CAPTURE_RATE
MIN_CAPTURE_WILSON_LOWER_BOUND = visual_gate.MIN_CAPTURE_WILSON_LOWER_BOUND
MIN_SEMANTIC_SUCCESS_RATE = visual_gate.MIN_SEMANTIC_SUCCESS_RATE
MAX_PROJECTED_MEDIAN_WAIT_MS = visual_gate.MAX_PROJECTED_MEDIAN_WAIT_MS
MAX_FILE_BYTES = runtime_stat_snapshot.MAX_FILE_BYTES
MAX_LINE_BYTES = runtime_stat_snapshot.MAX_LINE_BYTES

_ERROR_CODES = frozenset({
    "gate_error:type",
    "gate_error:input_state",
    "gate_error:input_size",
    "gate_error:read",
    "gate_error:evaluation",
})
_AMBIGUOUS_REASONS = frozenset({
    "ambiguous_request",
    "not_local",
    "local_unusable",
    "local_too_short",
    "local_low_confidence",
})
_GLOBAL_COUNT_KEYS = (
    "lines_seen",
    "bridge_starts",
    "target_records",
    "invalid_lines",
    "invalid_target_records",
    "candidates",
    "completions",
    "errors",
    "interrupted_candidates",
    "completion_without_candidate",
    "pending_candidates",
    "pairing_loss",
)
_ARM_NAMES = ("visual_reference", "ambiguous_treatment")
_QUALITY_GATE_KEYS = (
    "sample_count",
    "elapsed_span",
    "capture_rate",
    "capture_wilson",
    "semantic_success",
    "projected_median_wait",
)


class OCRDirectAmbiguousGraceGateError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _ERROR_CODES else "gate_error:evaluation"
        super().__init__(safe)
        self.code = safe


def evaluate_lines(lines: object) -> dict[str, Any]:
    if not isinstance(lines, Iterable) or isinstance(lines, (str, bytes, bytearray)):
        raise OCRDirectAmbiguousGraceGateError("gate_error:type")
    visual = visual_gate._Accumulator()
    ambiguous = visual_gate._Accumulator(eligibility=_eligible_ambiguous_completion)
    try:
        for line in lines:
            visual.process(line)
            ambiguous.process(line)
    except OCRDirectAmbiguousGraceGateError:
        raise
    except Exception:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation") from None
    try:
        visual_result = visual_gate._build_result(visual)
        ambiguous_result = visual_gate._build_result(ambiguous)
        visual_gate.validate_result(visual_result)
        visual_gate.validate_result(ambiguous_result)
    except Exception:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation") from None
    result = _build_result(visual_result, ambiguous_result)
    validate_result(result)
    return result


def evaluate_file(path: object) -> dict[str, Any]:
    if type(path) is not str or not path:
        raise OCRDirectAmbiguousGraceGateError("gate_error:type")
    return evaluate_lines(_read_snapshot_lines(path))


def validate_result(value: object) -> dict[str, Any]:
    if type(value) is not dict:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    expected = {
        "schema",
        "status",
        "treatment_authorized",
        "content_hidden",
        "identifiers_hidden",
        "timestamps_hidden",
        "persistent_input_read_only",
        "production_unchanged",
        "thresholds",
        "counts",
        "arms",
        "global_gates",
    }
    if set(value) != expected or value.get("schema") != SCHEMA:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if value.get("status") not in {
        "passed",
        "insufficient_evidence",
        "gate_failed",
        "invalid_evidence",
    }:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if type(value.get("treatment_authorized")) is not bool:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    for key in (
        "content_hidden",
        "identifiers_hidden",
        "timestamps_hidden",
        "persistent_input_read_only",
        "production_unchanged",
    ):
        if value.get(key) is not True:
            raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if value.get("thresholds") != _thresholds():
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")

    counts = value.get("counts")
    expected_count_keys = set(_GLOBAL_COUNT_KEYS) | {
        "visual_reference_completions",
        "ambiguous_treatment_completions",
        "excluded_from_both_completions",
    }
    if (
        type(counts) is not dict
        or set(counts) != expected_count_keys
        or any(type(item) is not int or item < 0 for item in counts.values())
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if counts["target_records"] != (
        counts["candidates"]
        + counts["completions"]
        + counts["errors"]
        + counts["invalid_target_records"]
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if counts["completions"] != (
        counts["visual_reference_completions"]
        + counts["ambiguous_treatment_completions"]
        + counts["excluded_from_both_completions"]
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if counts["pairing_loss"] != (
        counts["interrupted_candidates"]
        + counts["completion_without_candidate"]
        + counts["pending_candidates"]
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")

    arms = value.get("arms")
    if type(arms) is not dict or tuple(arms) != _ARM_NAMES:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    for name in _ARM_NAMES:
        _validate_arm(arms.get(name))
    if counts["visual_reference_completions"] != (
        arms["visual_reference"]["counts"]["eligible_completions"]
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if counts["ambiguous_treatment_completions"] != (
        arms["ambiguous_treatment"]["counts"]["eligible_completions"]
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")

    global_gates = value.get("global_gates")
    expected_global = {
        "observer_errors_zero": counts["errors"] == 0,
        "evidence_valid": (
            counts["invalid_lines"] + counts["invalid_target_records"] == 0
        ),
        "pairing_balanced": counts["pairing_loss"] == 0,
    }
    if global_gates != expected_global:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    treatment_gates = arms["ambiguous_treatment"]["gates"]
    authorized = all(expected_global.values()) and all(treatment_gates.values())
    mature = treatment_gates["sample_count"] and treatment_gates["elapsed_span"]
    expected_status = (
        "passed"
        if authorized
        else "invalid_evidence"
        if not all(expected_global.values())
        else "gate_failed"
        if mature
        else "insufficient_evidence"
    )
    if (
        value["treatment_authorized"] is not authorized
        or value["status"] != expected_status
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    forbidden = (
        "group_id",
        "user_id",
        "message_id",
        "image_url",
        "provider",
        "endpoint",
        "credential",
        "prompt",
        "request_text",
        "local_text",
        "semantic_text",
        "first_eligible_at",
        "last_eligible_at",
        "input_path",
    )
    if any(item in rendered for item in forbidden):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    return value


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1 or type(arguments[0]) is not str:
        print(_error_json("gate_error:type"))
        return 2
    try:
        result = evaluate_file(arguments[0])
    except OCRDirectAmbiguousGraceGateError as exc:
        print(_error_json(exc.code))
        return 2
    print(
        json.dumps(
            result,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0 if result["treatment_authorized"] else 1


def _eligible_ambiguous_completion(
    decision: str,
    reason: str,
    request_class: str,
) -> bool:
    return (
        request_class == "ambiguous"
        and decision == "keep_semantic"
        and reason in _AMBIGUOUS_REASONS
    )


def _thresholds() -> dict[str, object]:
    return {
        "grace_ms": GRACE_MS,
        "minimum_eligible_completions": MIN_ELIGIBLE_COMPLETIONS,
        "minimum_span_seconds": MIN_SPAN_SECONDS,
        "minimum_capture_rate": MIN_CAPTURE_RATE,
        "minimum_capture_wilson_lower_bound": MIN_CAPTURE_WILSON_LOWER_BOUND,
        "minimum_semantic_success_rate": MIN_SEMANTIC_SUCCESS_RATE,
        "maximum_projected_median_wait_ms": MAX_PROJECTED_MEDIAN_WAIT_MS,
        "confidence_level": 0.95,
    }


def _arm_result(source: dict[str, Any]) -> dict[str, object]:
    counts = source["counts"]
    return {
        "counts": {
            "eligible_completions": counts["eligible_visual_completions"],
            "within_grace_completions": counts["within_grace_completions"],
            "projected_timeouts": counts["projected_timeouts"],
            "capture_successes": counts["capture_successes"],
            "semantic_successes": counts["semantic_successes"],
            "semantic_failures": counts["semantic_failures"],
        },
        "span": dict(source["span"]),
        "rates": dict(source["rates"]),
        "projected_wait": dict(source["projected_wait"]),
        "wilson": dict(source["wilson"]),
        "gates": {
            key: source["gates"][key]
            for key in _QUALITY_GATE_KEYS
        },
    }


def _validate_arm(value: object) -> None:
    if type(value) is not dict or set(value) != {
        "counts",
        "span",
        "rates",
        "projected_wait",
        "wilson",
        "gates",
    }:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    counts = value.get("counts")
    count_keys = {
        "eligible_completions",
        "within_grace_completions",
        "projected_timeouts",
        "capture_successes",
        "semantic_successes",
        "semantic_failures",
    }
    if (
        type(counts) is not dict
        or set(counts) != count_keys
        or any(type(item) is not int or item < 0 for item in counts.values())
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    eligible = counts["eligible_completions"]
    if counts["projected_timeouts"] != (
        eligible - counts["within_grace_completions"]
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if counts["semantic_failures"] != eligible - counts["semantic_successes"]:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if not (
        counts["capture_successes"]
        <= counts["within_grace_completions"]
        <= eligible
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    if not (
        counts["capture_successes"] <= counts["semantic_successes"] <= eligible
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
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
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    capture_rate = _rate(counts["capture_successes"], eligible)
    semantic_rate = _rate(counts["semantic_successes"], eligible)
    if value.get("rates") != {
        "capture": round(capture_rate, 12),
        "semantic_success": round(semantic_rate, 12),
    }:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    waits = value.get("projected_wait")
    if (
        type(waits) is not dict
        or set(waits) != {"count", "total_ms", "max_ms", "median_ms"}
        or waits.get("count") != eligible
        or type(waits.get("total_ms")) is not int
        or not 0 <= waits["total_ms"] <= eligible * GRACE_MS
        or type(waits.get("max_ms")) is not int
        or not 0 <= waits["max_ms"] <= GRACE_MS
        or type(waits.get("median_ms")) is not float
        or not math.isfinite(waits["median_ms"])
        or not 0 <= waits["median_ms"] <= waits["max_ms"]
    ):
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    lower = round(
        visual_gate.wilson_lower_bound(counts["capture_successes"], eligible),
        12,
    )
    if value.get("wilson") != {
        "successes": counts["capture_successes"],
        "total": eligible,
        "lower_bound": lower,
    }:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    expected_gates = {
        "sample_count": eligible >= MIN_ELIGIBLE_COMPLETIONS,
        "elapsed_span": span["seconds"] >= MIN_SPAN_SECONDS,
        "capture_rate": capture_rate >= MIN_CAPTURE_RATE,
        "capture_wilson": lower >= MIN_CAPTURE_WILSON_LOWER_BOUND,
        "semantic_success": semantic_rate >= MIN_SEMANTIC_SUCCESS_RATE,
        "projected_median_wait": (
            waits["median_ms"] <= MAX_PROJECTED_MEDIAN_WAIT_MS
        ),
    }
    if value.get("gates") != expected_gates:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")


def _rate(successes: int, total: int) -> float:
    if total <= 0:
        return 0.0
    result = successes / total
    return result if math.isfinite(result) else 0.0


def _build_result(
    visual: dict[str, Any],
    ambiguous: dict[str, Any],
) -> dict[str, Any]:
    for key in _GLOBAL_COUNT_KEYS:
        if visual["counts"][key] != ambiguous["counts"][key]:
            raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    visual_eligible = visual["counts"]["eligible_visual_completions"]
    ambiguous_eligible = ambiguous["counts"]["eligible_visual_completions"]
    excluded = visual["counts"]["completions"] - visual_eligible - ambiguous_eligible
    if excluded < 0:
        raise OCRDirectAmbiguousGraceGateError("gate_error:evaluation")
    counts = {
        key: visual["counts"][key]
        for key in _GLOBAL_COUNT_KEYS
    }
    counts.update(
        visual_reference_completions=visual_eligible,
        ambiguous_treatment_completions=ambiguous_eligible,
        excluded_from_both_completions=excluded,
    )
    arms = {
        "visual_reference": _arm_result(visual),
        "ambiguous_treatment": _arm_result(ambiguous),
    }
    global_gates = {
        "observer_errors_zero": counts["errors"] == 0,
        "evidence_valid": (
            counts["invalid_lines"] + counts["invalid_target_records"] == 0
        ),
        "pairing_balanced": counts["pairing_loss"] == 0,
    }
    treatment_gates = arms["ambiguous_treatment"]["gates"]
    authorized = all(global_gates.values()) and all(treatment_gates.values())
    mature = treatment_gates["sample_count"] and treatment_gates["elapsed_span"]
    status = (
        "passed"
        if authorized
        else "invalid_evidence"
        if not all(global_gates.values())
        else "gate_failed"
        if mature
        else "insufficient_evidence"
    )
    return {
        "schema": SCHEMA,
        "status": status,
        "treatment_authorized": authorized,
        "content_hidden": True,
        "identifiers_hidden": True,
        "timestamps_hidden": True,
        "persistent_input_read_only": True,
        "production_unchanged": True,
        "thresholds": _thresholds(),
        "counts": counts,
        "arms": arms,
        "global_gates": global_gates,
    }


def _read_snapshot_lines(path: str) -> Iterator[bytes]:
    try:
        yield from runtime_stat_snapshot.iter_snapshot_lines(path)
    except runtime_stat_snapshot.RuntimeStatSnapshotError as exc:
        raise OCRDirectAmbiguousGraceGateError(
            f"gate_error:{exc.reason}"
        ) from None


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
