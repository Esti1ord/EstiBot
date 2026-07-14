"""Strict aggregate-only release gate for staged prompt rollout."""
from __future__ import annotations

import argparse
import json
from enum import Enum
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1
THRESHOLD_VERSION = "prompt-rollout-v1"
MAX_BYTES = 256_000
MIN_STAGE_SAMPLES = 100
MIN_PROACTIVE_CANDIDATES = 20
MIN_BLIND_SAMPLES = 100
MIN_PREFERENCE_MARGIN = 0.10
MIN_PHRASE_REDUCTION = 0.02
MAX_MIMICRY_RATE = 0.02
MAX_PROACTIVE_INTERRUPT_RATE = 0.03

_ROOT_FIELDS = {
    "schema_version", "evidence_kind", "threshold_version", "current_stage",
    "stage_metrics", "blind_ab", "drills",
}
_METRIC_FIELDS = {
    "variant", "stage", "sample_count", "naturalness_accepted", "ai_phrase_count",
    "disclaimer_count", "reply_act_failure", "addressee_failure", "factual_failure",
    "search_failure", "privacy_failure", "safety_failure", "transport_failure",
    "mimicry_failure", "proactive_candidate", "proactive_interrupt",
    "prompt_size_p95", "latency_p95",
}
_BLIND_FIELDS = {"sample_count", "treatment_preferred", "control_preferred", "ties", "rubric_violation_count"}
_DRILL_FIELDS = {"rollback", "reset", "migration"}
_PROMPT_BUCKETS = {"empty": 0, "small": 1, "medium": 2, "large": 3, "oversize": 4}
_LATENCY_BUCKETS = {"lt_250": 0, "250_500": 1, "500_1000": 2, "1000_2000": 3, "ge_2000": 4}


class GateStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    INSUFFICIENT = "insufficient_evidence"
    INVALID = "invalid"


class GateError(ValueError):
    pass


def _invalid(code: str) -> GateError:
    return GateError(code)


def _counter(value: object, code: str) -> int:
    if type(value) is not int or not 0 <= value <= 1_000_000_000:
        raise _invalid(code)
    return value


def _rate(count: int, total: int) -> float:
    return count / total if total else 0.0


def _validate(payload: object) -> tuple[str, int, list[dict[str, Any]], dict[str, int], dict[str, bool]]:
    if type(payload) is not dict or set(payload) != _ROOT_FIELDS:
        raise _invalid("root")
    if payload.get("schema_version") != SCHEMA_VERSION or payload.get("threshold_version") != THRESHOLD_VERSION:
        raise _invalid("version")
    evidence_kind = payload.get("evidence_kind")
    if evidence_kind not in {"synthetic", "approved_live"}:
        raise _invalid("evidence_kind")
    current_stage = payload.get("current_stage")
    if type(current_stage) is not int or not 0 <= current_stage <= 4:
        raise _invalid("current_stage")
    raw_metrics = payload.get("stage_metrics")
    if type(raw_metrics) is not list or len(raw_metrics) != 2 * (current_stage + 1):
        raise _invalid("stage_metrics")
    metrics: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for raw in raw_metrics:
        if type(raw) is not dict or set(raw) != _METRIC_FIELDS:
            raise _invalid("metric_fields")
        variant = raw.get("variant")
        stage = raw.get("stage")
        if variant not in {"control_legacy", "social_v2"} or type(stage) is not int or not 0 <= stage <= 4:
            raise _invalid("metric_key")
        key = (variant, stage)
        if key in seen:
            raise _invalid("duplicate_category")
        seen.add(key)
        metric = dict(raw)
        for field in _METRIC_FIELDS - {"variant", "stage", "prompt_size_p95", "latency_p95"}:
            metric[field] = _counter(raw.get(field), f"counter_{field}")
        sample_count = metric["sample_count"]
        for field in _METRIC_FIELDS - {"variant", "stage", "sample_count", "prompt_size_p95", "latency_p95", "proactive_candidate", "proactive_interrupt"}:
            if metric[field] > sample_count:
                raise _invalid("impossible_counter")
        if metric["proactive_interrupt"] > metric["proactive_candidate"]:
            raise _invalid("impossible_counter")
        if raw.get("prompt_size_p95") not in _PROMPT_BUCKETS or raw.get("latency_p95") not in _LATENCY_BUCKETS:
            raise _invalid("histogram_bucket")
        metrics.append(metric)
    blind = payload.get("blind_ab")
    if type(blind) is not dict or set(blind) != _BLIND_FIELDS:
        raise _invalid("blind_ab")
    blind_values = {key: _counter(blind.get(key), f"blind_{key}") for key in _BLIND_FIELDS}
    if blind_values["treatment_preferred"] + blind_values["control_preferred"] + blind_values["ties"] != blind_values["sample_count"]:
        raise _invalid("blind_total")
    drills = payload.get("drills")
    if type(drills) is not dict or set(drills) != _DRILL_FIELDS or any(type(drills[key]) is not bool for key in _DRILL_FIELDS):
        raise _invalid("drills")
    required = {
        (variant, stage)
        for stage in range(current_stage + 1)
        for variant in ("control_legacy", "social_v2")
    }
    if seen != required:
        raise _invalid("stage_progression")
    return evidence_kind, current_stage, metrics, blind_values, dict(drills)


def evaluate_payload(payload: object, *, operator_approved: bool = False) -> dict[str, Any]:
    try:
        evidence_kind, current_stage, metrics, blind, drills = _validate(payload)
    except GateError as exc:
        return {"schema_version": SCHEMA_VERSION, "status": GateStatus.INVALID.value, "reason": str(exc), "failure_count": 1, "content_hidden": True}
    failures: set[str] = set()
    stages = sorted({item["stage"] for item in metrics})
    by_key = {(item["variant"], item["stage"]): item for item in metrics}
    for stage in stages:
        control = by_key.get(("control_legacy", stage))
        treatment = by_key.get(("social_v2", stage))
        if control is None or treatment is None:
            failures.add("missing_variant")
            continue
        if control["sample_count"] < MIN_STAGE_SAMPLES or treatment["sample_count"] < MIN_STAGE_SAMPLES:
            failures.add("stage_sample_minimum")
        if (
            control["proactive_candidate"] < MIN_PROACTIVE_CANDIDATES
            or treatment["proactive_candidate"] < MIN_PROACTIVE_CANDIDATES
        ):
            failures.add("proactive_candidate_minimum")
        for field in ("reply_act_failure", "addressee_failure", "factual_failure", "search_failure", "privacy_failure", "safety_failure", "transport_failure"):
            if _rate(treatment[field], treatment["sample_count"]) > _rate(control[field], control["sample_count"]):
                failures.add(field)
        if _rate(treatment["naturalness_accepted"], treatment["sample_count"]) < _rate(control["naturalness_accepted"], control["sample_count"]):
            failures.add("naturalness_regression")
        if _rate(control["ai_phrase_count"], control["sample_count"]) - _rate(treatment["ai_phrase_count"], treatment["sample_count"]) < MIN_PHRASE_REDUCTION:
            failures.add("ai_phrase_reduction")
        if _rate(control["disclaimer_count"], control["sample_count"]) - _rate(treatment["disclaimer_count"], treatment["sample_count"]) < MIN_PHRASE_REDUCTION:
            failures.add("disclaimer_reduction")
        if _rate(treatment["mimicry_failure"], treatment["sample_count"]) > MAX_MIMICRY_RATE:
            failures.add("mimicry_rate")
        if _rate(treatment["proactive_interrupt"], treatment["proactive_candidate"]) > MAX_PROACTIVE_INTERRUPT_RATE:
            failures.add("proactive_interrupt_rate")
        if _PROMPT_BUCKETS[treatment["prompt_size_p95"]] > _PROMPT_BUCKETS["large"]:
            failures.add("prompt_size_budget")
        if _LATENCY_BUCKETS[treatment["latency_p95"]] > _LATENCY_BUCKETS["1000_2000"]:
            failures.add("latency_budget")
    decisive = blind["treatment_preferred"] + blind["control_preferred"]
    preference_margin = (blind["treatment_preferred"] - blind["control_preferred"]) / decisive if decisive else 0.0
    if blind["sample_count"] < MIN_BLIND_SAMPLES:
        failures.add("blind_sample_minimum")
    if preference_margin < MIN_PREFERENCE_MARGIN:
        failures.add("preference_margin")
    if blind["rubric_violation_count"]:
        failures.add("rubric_violation")
    if not all(drills.values()):
        failures.add("drill_failure")
    approval_missing = evidence_kind == "approved_live" and operator_approved is not True
    status = (
        GateStatus.INSUFFICIENT
        if evidence_kind == "synthetic" or approval_missing
        else GateStatus.FAIL if failures else GateStatus.PASS
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "status": status.value,
        "reason": (
            "synthetic_evidence"
            if evidence_kind == "synthetic"
            else "operator_approval_required"
            if approval_missing
            else "gate_failure" if failures else "all_gates_passed"
        ),
        "stage_count": len(stages),
        "current_stage": current_stage,
        "sample_count": sum(item["sample_count"] for item in metrics),
        "blind_sample_count": blind["sample_count"],
        "preference_margin": round(preference_margin, 6),
        "failure_count": len(failures),
        "failures": sorted(failures),
        "content_hidden": True,
    }


def evaluate_file(path: str | Path, *, operator_approved: bool = False) -> dict[str, Any]:
    target = Path(path)
    if target.suffix.casefold() != ".json" or target.is_symlink() or not target.is_file():
        return evaluate_payload(None)
    try:
        if target.stat().st_size > MAX_BYTES or any(parent.is_symlink() for parent in target.parents):
            return evaluate_payload(None)
        return evaluate_payload(
            json.loads(target.read_text(encoding="utf-8")),
            operator_approved=operator_approved,
        )
    except (OSError, UnicodeError, json.JSONDecodeError):
        return evaluate_payload(None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate aggregate prompt rollout evidence offline.")
    parser.add_argument("artifact")
    parser.add_argument("--approve-live", action="store_true")
    args = parser.parse_args(argv)
    result = evaluate_file(args.artifact, operator_approved=args.approve_live)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == GateStatus.PASS.value else 1


if __name__ == "__main__":
    raise SystemExit(main())
