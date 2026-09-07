"""Read-only cross-restart gate for local OCR empty-stage attribution."""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from datetime import datetime, timezone
import json
import math
import sys
from typing import Any

from . import ocr_local_empty_shadow as empty_shadow
from . import runtime_stat_snapshot


SCHEMA = "ocr-local-empty-stage-gate-v1"
TARGET_STAT = "ocr_local_empty_stage_shadow"
Z_95 = 1.959963984540054
MIN_BACKGROUND_SAMPLES = 30
MIN_SPAN_SECONDS = 7 * 24 * 60 * 60
MIN_DIAGNOSTIC_AVAILABILITY = 0.99
MIN_DOMINANT_RATE = 0.70
MIN_DOMINANT_WILSON_LOWER_BOUND = 0.50
MAX_FILE_BYTES = runtime_stat_snapshot.MAX_FILE_BYTES
MAX_LINE_BYTES = runtime_stat_snapshot.MAX_LINE_BYTES
ACTIONABLE_STAGES = (
    "detector_empty",
    "recognizer_empty",
    "below_confidence",
    "sanitizer_empty",
)
NEXT_EXPERIMENTS = {
    "detector_empty": "detector_input_preprocessing_offline",
    "recognizer_empty": "recognizer_input_or_model_offline",
    "below_confidence": "confidence_floor_precision_recall_offline",
    "sanitizer_empty": "sanitizer_contract_analysis",
}
_ERROR_CODES = frozenset({
    "empty_gate_error:type",
    "empty_gate_error:input_state",
    "empty_gate_error:input_size",
    "empty_gate_error:read",
    "empty_gate_error:evaluation",
})


class OCRLocalEmptyGateError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _ERROR_CODES else "empty_gate_error:evaluation"
        super().__init__(safe)
        self.code = safe


class _Accumulator:
    def __init__(self, *, target_stat: str = TARGET_STAT) -> None:
        if type(target_stat) is not str or target_stat not in {
            TARGET_STAT, empty_shadow.NATIVE_COHORT_STAT,
        }:
            raise OCRLocalEmptyGateError("empty_gate_error:type")
        self.target_stat = target_stat
        self.lines_seen = 0
        self.target_records = 0
        self.invalid_lines = 0
        self.invalid_target_records = 0
        self.routes = {
            route: {stage: 0 for stage in empty_shadow.STAGES}
            for route in empty_shadow.ROUTES
        }
        self.first_background_at: float | None = None
        self.last_background_at: float | None = None

    def process(self, raw_line: object) -> None:
        self.lines_seen += 1
        line = _exact_line_bytes(raw_line)
        if line is None:
            self.invalid_lines += 1
            return
        try:
            payload = json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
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
        if stat_name != self.target_stat:
            return
        self.target_records += 1
        validated = _validated_target_record(payload, event)
        if validated is None:
            self.invalid_target_records += 1
            return
        timestamp, route, stage = validated
        self.routes[route][stage] += 1
        if route == "background":
            self.first_background_at = (
                timestamp
                if self.first_background_at is None
                else min(self.first_background_at, timestamp)
            )
            self.last_background_at = (
                timestamp
                if self.last_background_at is None
                else max(self.last_background_at, timestamp)
            )


def wilson_lower_bound(successes: object, total: object) -> float:
    if type(successes) is not int or type(total) is not int:
        raise OCRLocalEmptyGateError("empty_gate_error:type")
    if total <= 0 or successes < 0 or successes > total:
        return 0.0
    estimate = successes / total
    z2 = Z_95 * Z_95
    denominator = 1.0 + z2 / total
    centre = estimate + z2 / (2.0 * total)
    margin = Z_95 * math.sqrt(
        estimate * (1.0 - estimate) / total
        + z2 / (4.0 * total * total)
    )
    result = (centre - margin) / denominator
    if not math.isfinite(result):
        return 0.0
    return max(0.0, min(1.0, result))


def evaluate_lines(lines: object) -> dict[str, Any]:
    return _evaluate_target_lines(lines, target_stat=TARGET_STAT)


def _evaluate_target_lines(lines: object, *, target_stat: str) -> dict[str, Any]:
    if not isinstance(lines, Iterable) or isinstance(
        lines, (str, bytes, bytearray)
    ):
        raise OCRLocalEmptyGateError("empty_gate_error:type")
    accumulator = _Accumulator(target_stat=target_stat)
    try:
        for line in lines:
            accumulator.process(line)
    except OCRLocalEmptyGateError:
        raise
    except Exception:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation") from None
    result = _build_result(accumulator)
    validate_result(result)
    return result


def evaluate_file(path: object) -> dict[str, Any]:
    if type(path) is not str or not path:
        raise OCRLocalEmptyGateError("empty_gate_error:type")
    return evaluate_lines(_read_snapshot_lines(path))


def validate_result(value: object) -> dict[str, Any]:
    if type(value) is not dict:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    expected_keys = {
        "schema", "status", "passed", "next_experiment", "content_hidden",
        "identifiers_hidden", "timestamps_hidden", "persistent_input_read_only",
        "production_unchanged", "thresholds", "counts", "routes", "span",
        "availability", "dominance", "wilson", "gates",
    }
    if set(value) != expected_keys or value.get("schema") != SCHEMA:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    if value.get("status") not in {
        "passed", "insufficient_evidence", "gate_failed", "invalid_evidence"
    }:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    if type(value.get("passed")) is not bool:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    if value.get("next_experiment") not in {"none", *NEXT_EXPERIMENTS.values()}:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    for key in (
        "content_hidden", "identifiers_hidden", "timestamps_hidden",
        "persistent_input_read_only", "production_unchanged",
    ):
        if value.get(key) is not True:
            raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    if value.get("thresholds") != {
        "minimum_background_samples": MIN_BACKGROUND_SAMPLES,
        "minimum_span_seconds": MIN_SPAN_SECONDS,
        "minimum_diagnostic_availability": MIN_DIAGNOSTIC_AVAILABILITY,
        "minimum_dominant_rate": MIN_DOMINANT_RATE,
        "minimum_dominant_wilson_lower_bound": MIN_DOMINANT_WILSON_LOWER_BOUND,
        "confidence_level": 0.95,
    }:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    counts = value.get("counts")
    count_keys = {
        "lines_seen", "target_records", "invalid_lines",
        "invalid_target_records", "observations", "background", "direct",
        "unknown_route", "diagnostic_available", "diagnostic_unavailable",
        "observer_errors",
    }
    if (
        type(counts) is not dict
        or set(counts) != count_keys
        or any(type(item) is not int or item < 0 for item in counts.values())
        or counts["target_records"]
        != counts["observations"] + counts["invalid_target_records"]
        or counts["observations"]
        != counts["background"] + counts["direct"] + counts["unknown_route"]
        or counts["observations"]
        != counts["diagnostic_available"] + counts["diagnostic_unavailable"]
        or counts["observer_errors"] != counts["diagnostic_unavailable"]
    ):
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    routes = value.get("routes")
    if type(routes) is not dict or set(routes) != set(empty_shadow.ROUTES):
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    for route in empty_shadow.ROUTES:
        route_counts = routes.get(route)
        if (
            type(route_counts) is not dict
            or set(route_counts) != set(empty_shadow.STAGES)
            or any(type(item) is not int or item < 0 for item in route_counts.values())
        ):
            raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    if (
        sum(routes["background"].values()) != counts["background"]
        or sum(routes["direct"].values()) != counts["direct"]
        or sum(routes["unknown"].values()) != counts["unknown_route"]
        or sum(
            routes[route]["diagnostic_unavailable"]
            for route in empty_shadow.ROUTES
        ) != counts["diagnostic_unavailable"]
    ):
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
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
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    available_background = counts["background"] - routes["background"][
        "diagnostic_unavailable"
    ]
    availability = value.get("availability")
    expected_availability_rate = round(
        counts["diagnostic_available"] / counts["observations"], 12
    ) if counts["observations"] else 0.0
    if availability != {
        "successes": counts["diagnostic_available"],
        "total": counts["observations"],
        "rate": expected_availability_rate,
    }:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    dominant_stage, dominant_count = _dominant_background_stage(routes)
    expected_dominant_rate = round(
        dominant_count / available_background, 12
    ) if available_background else 0.0
    dominance = value.get("dominance")
    if dominance != {
        "stage": dominant_stage,
        "count": dominant_count,
        "total": available_background,
        "rate": expected_dominant_rate,
    }:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    expected_lower = round(
        wilson_lower_bound(dominant_count, available_background), 12
    )
    if value.get("wilson") != {
        "successes": dominant_count,
        "total": available_background,
        "lower_bound": expected_lower,
    }:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    expected_gates = {
        "sample_count": counts["background"] >= MIN_BACKGROUND_SAMPLES,
        "elapsed_span": span["seconds"] >= MIN_SPAN_SECONDS,
        "diagnostic_availability": (
            expected_availability_rate >= MIN_DIAGNOSTIC_AVAILABILITY
        ),
        "dominant_rate": expected_dominant_rate >= MIN_DOMINANT_RATE,
        "dominant_wilson": (
            expected_lower >= MIN_DOMINANT_WILSON_LOWER_BOUND
        ),
        "observer_errors_zero": counts["observer_errors"] == 0,
        "evidence_valid": (
            counts["invalid_lines"] + counts["invalid_target_records"] == 0
        ),
    }
    if value.get("gates") != expected_gates:
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    passed = all(expected_gates.values()) and dominant_stage in NEXT_EXPERIMENTS
    mature = expected_gates["sample_count"] and expected_gates["elapsed_span"]
    expected_status = (
        "passed"
        if passed
        else "invalid_evidence"
        if not expected_gates["evidence_valid"]
        else "gate_failed"
        if mature or not expected_gates["observer_errors_zero"]
        else "insufficient_evidence"
    )
    expected_next = NEXT_EXPERIMENTS.get(dominant_stage, "none") if passed else "none"
    if (
        value["passed"] is not passed
        or value["status"] != expected_status
        or value["next_experiment"] != expected_next
    ):
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    forbidden = (
        "group_id", "user_id", "message_id", "image", "ocr_text", "text",
        "coordinate", "confidence_value", "provider", "endpoint", "credential",
        "prompt", "input_path", "first_background_at", "last_background_at",
    )
    if any(item in rendered for item in forbidden):
        raise OCRLocalEmptyGateError("empty_gate_error:evaluation")
    return value


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1 or type(arguments[0]) is not str:
        print(_error_json("empty_gate_error:type"))
        return 2
    try:
        result = evaluate_file(arguments[0])
    except OCRLocalEmptyGateError as exc:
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
) -> tuple[float, str, str] | None:
    expected_event_keys = {
        "type", "stat", "route", "stage", "diagnostic_available",
        "production_result_unchanged",
    }
    event_keys = set(event)
    if (
        event_keys not in {frozenset(expected_event_keys), frozenset({
            *expected_event_keys, "uptime_s",
        })}
        or event.get("type") != "runtime_stat"
        or (
            "uptime_s" in event
            and (
                type(event["uptime_s"]) is not int
                or event["uptime_s"] < 0
            )
        )
    ):
        return None
    timestamp = _timestamp_seconds(payload.get("ts"))
    route = _enum(event.get("route"), set(empty_shadow.ROUTES))
    stage = _enum(event.get("stage"), set(empty_shadow.STAGES))
    available = event.get("diagnostic_available")
    unchanged = event.get("production_result_unchanged")
    if (
        timestamp is None
        or route is None
        or stage is None
        or type(available) is not bool
        or unchanged is not True
        or available is (stage == "diagnostic_unavailable")
    ):
        return None
    return timestamp, route, stage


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


def _enum(value: object, allowed: set[str]) -> str | None:
    return value if type(value) is str and value in allowed else None


def _dominant_background_stage(
    routes: dict[str, dict[str, int]],
) -> tuple[str, int]:
    counts = {
        stage: routes["background"][stage]
        for stage in ACTIONABLE_STAGES
    }
    maximum = max(counts.values(), default=0)
    winners = [stage for stage, count in counts.items() if count == maximum]
    if maximum <= 0 or len(winners) != 1:
        return "none", 0
    return winners[0], maximum


def _build_result(accumulator: _Accumulator) -> dict[str, Any]:
    routes = {route: dict(counts) for route, counts in accumulator.routes.items()}
    background = sum(routes["background"].values())
    direct = sum(routes["direct"].values())
    unknown_route = sum(routes["unknown"].values())
    observations = background + direct + unknown_route
    unavailable = sum(
        routes[route]["diagnostic_unavailable"]
        for route in empty_shadow.ROUTES
    )
    available = observations - unavailable
    background_available = background - routes["background"][
        "diagnostic_unavailable"
    ]
    dominant_stage, dominant_count = _dominant_background_stage(routes)
    availability_rate = available / observations if observations else 0.0
    dominant_rate = (
        dominant_count / background_available if background_available else 0.0
    )
    lower_bound = wilson_lower_bound(dominant_count, background_available)
    if (
        accumulator.first_background_at is None
        or accumulator.last_background_at is None
    ):
        span_seconds = 0
    else:
        span_seconds = max(
            0,
            min(
                10 * 365 * 24 * 60 * 60,
                int(
                    accumulator.last_background_at
                    - accumulator.first_background_at
                ),
            ),
        )
    counts = {
        "lines_seen": accumulator.lines_seen,
        "target_records": accumulator.target_records,
        "invalid_lines": accumulator.invalid_lines,
        "invalid_target_records": accumulator.invalid_target_records,
        "observations": observations,
        "background": background,
        "direct": direct,
        "unknown_route": unknown_route,
        "diagnostic_available": available,
        "diagnostic_unavailable": unavailable,
        "observer_errors": unavailable,
    }
    gates = {
        "sample_count": background >= MIN_BACKGROUND_SAMPLES,
        "elapsed_span": span_seconds >= MIN_SPAN_SECONDS,
        "diagnostic_availability": (
            availability_rate >= MIN_DIAGNOSTIC_AVAILABILITY
        ),
        "dominant_rate": dominant_rate >= MIN_DOMINANT_RATE,
        "dominant_wilson": (
            lower_bound >= MIN_DOMINANT_WILSON_LOWER_BOUND
        ),
        "observer_errors_zero": unavailable == 0,
        "evidence_valid": (
            accumulator.invalid_lines + accumulator.invalid_target_records == 0
        ),
    }
    passed = all(gates.values()) and dominant_stage in NEXT_EXPERIMENTS
    mature = gates["sample_count"] and gates["elapsed_span"]
    status = (
        "passed"
        if passed
        else "invalid_evidence"
        if not gates["evidence_valid"]
        else "gate_failed"
        if mature or not gates["observer_errors_zero"]
        else "insufficient_evidence"
    )
    return {
        "schema": SCHEMA,
        "status": status,
        "passed": passed,
        "next_experiment": (
            NEXT_EXPERIMENTS.get(dominant_stage, "none") if passed else "none"
        ),
        "content_hidden": True,
        "identifiers_hidden": True,
        "timestamps_hidden": True,
        "persistent_input_read_only": True,
        "production_unchanged": True,
        "thresholds": {
            "minimum_background_samples": MIN_BACKGROUND_SAMPLES,
            "minimum_span_seconds": MIN_SPAN_SECONDS,
            "minimum_diagnostic_availability": MIN_DIAGNOSTIC_AVAILABILITY,
            "minimum_dominant_rate": MIN_DOMINANT_RATE,
            "minimum_dominant_wilson_lower_bound": MIN_DOMINANT_WILSON_LOWER_BOUND,
            "confidence_level": 0.95,
        },
        "counts": counts,
        "routes": routes,
        "span": {
            "seconds": span_seconds,
            "days": round(span_seconds / 86400.0, 6),
        },
        "availability": {
            "successes": available,
            "total": observations,
            "rate": round(availability_rate, 12),
        },
        "dominance": {
            "stage": dominant_stage,
            "count": dominant_count,
            "total": background_available,
            "rate": round(dominant_rate, 12),
        },
        "wilson": {
            "successes": dominant_count,
            "total": background_available,
            "lower_bound": round(lower_bound, 12),
        },
        "gates": gates,
    }


def _read_snapshot_lines(path: str) -> Iterator[bytes]:
    try:
        yield from runtime_stat_snapshot.iter_snapshot_lines(path)
    except runtime_stat_snapshot.RuntimeStatSnapshotError as exc:
        raise OCRLocalEmptyGateError(
            f"empty_gate_error:{exc.reason}"
        ) from None


def _error_json(code: str) -> str:
    safe = code if code in _ERROR_CODES else "empty_gate_error:evaluation"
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
