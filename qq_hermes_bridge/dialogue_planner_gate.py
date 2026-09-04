"""Read-only cross-restart gate for content-safe dialogue planner Shadow stats."""
from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timezone
import json
import math
import sys
from typing import Any

from . import dialogue_planner_shadow, runtime_stat_snapshot


SCHEMA = "dialogue-planner-shadow-live-gate-v1"
TARGET_STAT = "dialogue_planner_shadow"
MIN_ELIGIBLE = 100
MIN_DISTINCT_UTC_DATES = 7
MAX_ERROR_RATE = 0.01
MAX_P95_LATENCY_MS = 5.0
MIN_LOW_CONFIDENCE_FALLBACK_RATE = 0.95
MAX_FILE_BYTES = runtime_stat_snapshot.MAX_FILE_BYTES
MAX_LINE_BYTES = runtime_stat_snapshot.MAX_LINE_BYTES
_ERROR_CODES = frozenset({
    "gate_error:type",
    "gate_error:input_state",
    "gate_error:input_size",
    "gate_error:read",
    "gate_error:evaluation",
})
_ROUTES = frozenset({"direct", "proactive"})
_CONFIDENCE = frozenset(item.value for item in dialogue_planner_shadow.PlannerConfidence)
_THREAD = frozenset(item.value for item in dialogue_planner_shadow.ThreadRelation)
_REFERENCE = frozenset(item.value for item in dialogue_planner_shadow.ReferenceKind)
_SPEECH_ACT = frozenset(item.value for item in dialogue_planner_shadow.SpeechAct)
_INTENT = frozenset(item.value for item in dialogue_planner_shadow.DialogueIntent)


class DialoguePlannerGateError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _ERROR_CODES else "gate_error:evaluation"
        super().__init__(safe)
        self.code = safe


def _timestamp(value: object) -> datetime | None:
    if type(value) is not str or not value or len(value) > 64:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    try:
        return parsed.astimezone(timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def _exact_bool(value: object) -> bool | None:
    return value if type(value) is bool else None


def _duration(value: object) -> float | None:
    if type(value) not in {int, float}:
        return None
    result = float(value)
    if not math.isfinite(result) or not 0.0 <= result <= dialogue_planner_shadow.MAX_LATENCY_MS:
        return None
    return result


def _valid_enum(value: object, allowed: frozenset[str]) -> str | None:
    return value if type(value) is str and value in allowed else None


def _validated_observation(payload: dict[str, object], event: dict[str, object]) -> dict[str, object] | None:
    timestamp = _timestamp(payload.get("ts"))
    status = event.get("status")
    if timestamp is None or status not in {"observed", "error"}:
        return None
    if status == "error":
        return {"status": "error", "timestamp": timestamp}
    route = _valid_enum(event.get("route"), _ROUTES)
    confidence = _valid_enum(event.get("confidence"), _CONFIDENCE)
    thread = _valid_enum(event.get("thread_relation"), _THREAD)
    reference = _valid_enum(event.get("reference_kind"), _REFERENCE)
    speech_act = _valid_enum(event.get("speech_act"), _SPEECH_ACT)
    intent = _valid_enum(event.get("intent"), _INTENT)
    duration = _duration(event.get("duration_ms"))
    booleans = {
        key: _exact_bool(event.get(key))
        for key in (
            "eligible",
            "thread_match",
            "reference_match",
            "addressee_match",
            "intent_match",
            "projected_fallback",
        )
    }
    if (
        None in {route, confidence, thread, reference, speech_act, intent, duration}
        or any(value is None for value in booleans.values())
    ):
        return None
    return {
        "status": "observed",
        "timestamp": timestamp,
        "route": route,
        "confidence": confidence,
        "duration_ms": duration,
        **booleans,
    }


class _Accumulator:
    def __init__(self) -> None:
        self.lines_seen = 0
        self.target_records = 0
        self.invalid_lines = 0
        self.invalid_target_records = 0
        self.observations = 0
        self.errors = 0
        self.eligible = 0
        self.routes = {"direct": 0, "proactive": 0}
        self.matches = {
            "thread": 0,
            "reference": 0,
            "addressee": 0,
            "intent": 0,
        }
        self.low_confidence = 0
        self.low_confidence_fallbacks = 0
        self.eligible_latencies: list[float] = []
        self.dates: set[str] = set()

    def process(self, raw_line: object) -> None:
        self.lines_seen += 1
        if type(raw_line) is not bytes or not raw_line.endswith(b"\n"):
            self.invalid_lines += 1
            return
        try:
            payload = json.loads(raw_line)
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
        stat = event.get("stat")
        if type(stat) is not str:
            self.invalid_lines += 1
            return
        if stat != TARGET_STAT:
            return
        self.target_records += 1
        value = _validated_observation(payload, event)
        if value is None:
            self.invalid_target_records += 1
            return
        if value["status"] == "error":
            self.errors += 1
            return
        self.observations += 1
        route = value["route"]
        self.routes[route] += 1
        if not value["eligible"]:
            return
        self.eligible += 1
        timestamp = value["timestamp"]
        self.dates.add(timestamp.date().isoformat())
        self.eligible_latencies.append(value["duration_ms"])
        for key in self.matches:
            if value[f"{key}_match"]:
                self.matches[key] += 1
        if value["confidence"] == "low":
            self.low_confidence += 1
            if value["projected_fallback"]:
                self.low_confidence_fallbacks += 1


def _p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return ordered[rank]


def evaluate_lines(lines: object) -> dict[str, Any]:
    if not isinstance(lines, Iterable) or isinstance(lines, (str, bytes, bytearray)):
        raise DialoguePlannerGateError("gate_error:type")
    accumulator = _Accumulator()
    try:
        for line in lines:
            accumulator.process(line)
    except runtime_stat_snapshot.RuntimeStatSnapshotError as exc:
        raise DialoguePlannerGateError(f"gate_error:{exc.reason}") from None
    except Exception:
        raise DialoguePlannerGateError("gate_error:evaluation") from None
    total_outcomes = accumulator.observations + accumulator.errors
    error_rate = accumulator.errors / total_outcomes if total_outcomes else 0.0
    fallback_rate = (
        accumulator.low_confidence_fallbacks / accumulator.low_confidence
        if accumulator.low_confidence
        else 1.0
    )
    p95 = _p95(accumulator.eligible_latencies)
    gates = {
        "sample_count": accumulator.eligible >= MIN_ELIGIBLE,
        "distinct_utc_dates": len(accumulator.dates) >= MIN_DISTINCT_UTC_DATES,
        "error_rate": error_rate <= MAX_ERROR_RATE,
        "p95_latency": p95 <= MAX_P95_LATENCY_MS,
        "low_confidence_fallback": (
            fallback_rate >= MIN_LOW_CONFIDENCE_FALLBACK_RATE
        ),
        "evidence_valid": (
            accumulator.invalid_lines == 0
            and accumulator.invalid_target_records == 0
        ),
    }
    passed = all(gates.values())
    enough_sample = gates["sample_count"] and gates["distinct_utc_dates"]
    status = (
        "passed"
        if passed
        else "invalid_evidence"
        if not gates["evidence_valid"]
        else "gate_failed"
        if enough_sample
        else "insufficient_evidence"
    )
    result = {
        "schema": SCHEMA,
        "status": status,
        "passed": passed,
        "content_hidden": True,
        "identifiers_hidden": True,
        "timestamps_hidden": True,
        "persistent_input_read_only": True,
        "production_unchanged": True,
        "remote_calls": 0,
        "thresholds": {
            "minimum_eligible": MIN_ELIGIBLE,
            "minimum_distinct_utc_dates": MIN_DISTINCT_UTC_DATES,
            "maximum_error_rate": MAX_ERROR_RATE,
            "maximum_p95_latency_ms": MAX_P95_LATENCY_MS,
            "minimum_low_confidence_fallback_rate": (
                MIN_LOW_CONFIDENCE_FALLBACK_RATE
            ),
        },
        "counts": {
            "lines_seen": accumulator.lines_seen,
            "target_records": accumulator.target_records,
            "invalid_lines": accumulator.invalid_lines,
            "invalid_target_records": accumulator.invalid_target_records,
            "observations": accumulator.observations,
            "errors": accumulator.errors,
            "eligible": accumulator.eligible,
            "direct": accumulator.routes["direct"],
            "proactive": accumulator.routes["proactive"],
            "low_confidence": accumulator.low_confidence,
            "low_confidence_fallbacks": accumulator.low_confidence_fallbacks,
            "thread_matches": accumulator.matches["thread"],
            "reference_matches": accumulator.matches["reference"],
            "addressee_matches": accumulator.matches["addressee"],
            "intent_matches": accumulator.matches["intent"],
        },
        "cross_time": {
            "distinct_utc_dates": len(accumulator.dates),
        },
        "rates": {
            "error": round(error_rate, 6),
            "low_confidence_fallback": round(fallback_rate, 6),
        },
        "latency_ms": {
            "eligible_count": len(accumulator.eligible_latencies),
            "p95": round(p95, 3),
            "max": round(max(accumulator.eligible_latencies, default=0.0), 3),
        },
        "gates": gates,
    }
    validate_result(result)
    return result


def evaluate_file(path: object) -> dict[str, Any]:
    if type(path) is not str or not path:
        raise DialoguePlannerGateError("gate_error:type")
    try:
        return evaluate_lines(runtime_stat_snapshot.iter_snapshot_lines(path))
    except runtime_stat_snapshot.RuntimeStatSnapshotError as exc:
        raise DialoguePlannerGateError(f"gate_error:{exc.reason}") from None


def validate_result(value: object) -> dict[str, Any]:
    if type(value) is not dict:
        raise DialoguePlannerGateError("gate_error:evaluation")
    required = {
        "schema", "status", "passed", "content_hidden", "identifiers_hidden",
        "timestamps_hidden", "persistent_input_read_only", "production_unchanged",
        "remote_calls", "thresholds", "counts", "cross_time", "rates",
        "latency_ms", "gates",
    }
    if set(value) != required or value.get("schema") != SCHEMA:
        raise DialoguePlannerGateError("gate_error:evaluation")
    for key in (
        "content_hidden", "identifiers_hidden", "timestamps_hidden",
        "persistent_input_read_only", "production_unchanged",
    ):
        if value.get(key) is not True:
            raise DialoguePlannerGateError("gate_error:evaluation")
    if type(value.get("remote_calls")) is not int or value["remote_calls"] != 0:
        raise DialoguePlannerGateError("gate_error:evaluation")
    if type(value.get("passed")) is not bool:
        raise DialoguePlannerGateError("gate_error:evaluation")
    if value.get("status") not in {
        "passed", "insufficient_evidence", "gate_failed", "invalid_evidence",
    }:
        raise DialoguePlannerGateError("gate_error:evaluation")
    if value.get("thresholds") != {
        "minimum_eligible": MIN_ELIGIBLE,
        "minimum_distinct_utc_dates": MIN_DISTINCT_UTC_DATES,
        "maximum_error_rate": MAX_ERROR_RATE,
        "maximum_p95_latency_ms": MAX_P95_LATENCY_MS,
        "minimum_low_confidence_fallback_rate": (
            MIN_LOW_CONFIDENCE_FALLBACK_RATE
        ),
    }:
        raise DialoguePlannerGateError("gate_error:evaluation")
    count_keys = {
        "lines_seen", "target_records", "invalid_lines",
        "invalid_target_records", "observations", "errors", "eligible",
        "direct", "proactive", "low_confidence",
        "low_confidence_fallbacks", "thread_matches", "reference_matches",
        "addressee_matches", "intent_matches",
    }
    counts = value.get("counts")
    if (
        type(counts) is not dict
        or set(counts) != count_keys
        or any(type(item) is not int or item < 0 for item in counts.values())
    ):
        raise DialoguePlannerGateError("gate_error:evaluation")
    if counts["target_records"] != (
        counts["observations"]
        + counts["errors"]
        + counts["invalid_target_records"]
    ):
        raise DialoguePlannerGateError("gate_error:evaluation")
    if counts["target_records"] + counts["invalid_lines"] > counts["lines_seen"]:
        raise DialoguePlannerGateError("gate_error:evaluation")
    if counts["direct"] + counts["proactive"] != counts["observations"]:
        raise DialoguePlannerGateError("gate_error:evaluation")
    if not 0 <= counts["eligible"] <= counts["observations"]:
        raise DialoguePlannerGateError("gate_error:evaluation")
    if any(
        not 0 <= counts[key] <= counts["eligible"]
        for key in (
            "low_confidence", "thread_matches", "reference_matches",
            "addressee_matches", "intent_matches",
        )
    ):
        raise DialoguePlannerGateError("gate_error:evaluation")
    if not 0 <= counts["low_confidence_fallbacks"] <= counts["low_confidence"]:
        raise DialoguePlannerGateError("gate_error:evaluation")
    cross_time = value.get("cross_time")
    if (
        type(cross_time) is not dict
        or set(cross_time) != {"distinct_utc_dates"}
        or type(cross_time.get("distinct_utc_dates")) is not int
        or not 0 <= cross_time["distinct_utc_dates"] <= counts["eligible"]
    ):
        raise DialoguePlannerGateError("gate_error:evaluation")
    total_outcomes = counts["observations"] + counts["errors"]
    error_rate = counts["errors"] / total_outcomes if total_outcomes else 0.0
    fallback_rate = (
        counts["low_confidence_fallbacks"] / counts["low_confidence"]
        if counts["low_confidence"]
        else 1.0
    )
    expected_rates = {
        "error": round(error_rate, 6),
        "low_confidence_fallback": round(fallback_rate, 6),
    }
    rates = value.get("rates")
    if (
        type(rates) is not dict
        or set(rates) != set(expected_rates)
        or any(type(item) is not float for item in rates.values())
        or rates != expected_rates
    ):
        raise DialoguePlannerGateError("gate_error:evaluation")
    latency = value.get("latency_ms")
    if (
        type(latency) is not dict
        or set(latency) != {"eligible_count", "p95", "max"}
        or type(latency.get("eligible_count")) is not int
        or latency["eligible_count"] != counts["eligible"]
        or type(latency.get("p95")) is not float
        or type(latency.get("max")) is not float
        or not math.isfinite(latency["p95"])
        or not math.isfinite(latency["max"])
        or not 0.0 <= latency["p95"] <= latency["max"] <= (
            dialogue_planner_shadow.MAX_LATENCY_MS
        )
        or (
            counts["eligible"] == 0
            and (latency["p95"] != 0.0 or latency["max"] != 0.0)
        )
    ):
        raise DialoguePlannerGateError("gate_error:evaluation")
    expected_gates = {
        "sample_count": counts["eligible"] >= MIN_ELIGIBLE,
        "distinct_utc_dates": (
            cross_time["distinct_utc_dates"] >= MIN_DISTINCT_UTC_DATES
        ),
        "error_rate": error_rate <= MAX_ERROR_RATE,
        "p95_latency": latency["p95"] <= MAX_P95_LATENCY_MS,
        "low_confidence_fallback": (
            fallback_rate >= MIN_LOW_CONFIDENCE_FALLBACK_RATE
        ),
        "evidence_valid": (
            counts["invalid_lines"] == 0
            and counts["invalid_target_records"] == 0
        ),
    }
    gates = value.get("gates")
    if (
        type(gates) is not dict
        or gates != expected_gates
        or any(type(item) is not bool for item in gates.values())
    ):
        raise DialoguePlannerGateError("gate_error:evaluation")
    passed = all(gates.values())
    enough_sample = gates["sample_count"] and gates["distinct_utc_dates"]
    expected_status = (
        "passed"
        if passed
        else "invalid_evidence"
        if not gates["evidence_valid"]
        else "gate_failed"
        if enough_sample
        else "insufficient_evidence"
    )
    if value["passed"] is not passed or value["status"] != expected_status:
        raise DialoguePlannerGateError("gate_error:evaluation")
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    forbidden = (
        "group_id", "user_id", "message_id", "speaker", "current_text",
        "reply_context", "prompt", "provider", "model", "input_path",
        "first_timestamp", "last_timestamp",
    )
    if any(item in rendered for item in forbidden):
        raise DialoguePlannerGateError("gate_error:evaluation")
    return value


def _error_json(code: str) -> str:
    safe = code if code in _ERROR_CODES else "gate_error:evaluation"
    return json.dumps(
        {
            "schema": SCHEMA,
            "status": "error",
            "passed": False,
            "error": safe,
            "content_hidden": True,
            "identifiers_hidden": True,
        },
        sort_keys=True,
        separators=(",", ":"),
    )


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1 or type(arguments[0]) is not str:
        print(_error_json("gate_error:type"))
        return 2
    try:
        result = evaluate_file(arguments[0])
    except DialoguePlannerGateError as exc:
        print(_error_json(exc.code))
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
