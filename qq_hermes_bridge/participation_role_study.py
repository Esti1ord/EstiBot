"""Fixed-threshold offline A4/A5 social-role participation comparison."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from . import participation, participation_eval
from .participation_study import (
    MAX_MANIFEST_BYTES,
    StudyError,
    _error,
    _fields,
    _finite_number,
    _integer,
    _json_bytes,
    _mapping,
    _percentile_interval,
    _safe_file,
)


STUDY_SCHEMA_VERSION = 1
AUTHORITATIVE_DATASET_SHA256 = "c3ce6197deb8455d8a319c28da099f071ed907d7b26c05175ecf80aa67be700d"
FIXED_THRESHOLD = 16.0
CONDITIONS = (
    participation.AblationArm.A4_AGENT_STATE,
    participation.AblationArm.A5_SOCIAL_ROLE,
)
SPLITS = ("development", "test")
DELTA_METRICS = (
    "precision",
    "recall",
    "coverage",
    "high_risk_false_speak_rate",
)

_ROOT_FIELDS = frozenset({
    "schema_version",
    "dataset_schema_version",
    "dataset_sha256",
    "fixed_threshold",
    "conditions",
    "minimum_test_recall",
    "bootstrap",
    "assignments",
})
_BOOTSTRAP_FIELDS = frozenset({"samples", "seed", "confidence_level"})
_ASSIGNMENT_FIELDS = frozenset({"case_id", "split", "group", "session"})
_GROUP_RE = re.compile(r"g[1-9][0-9]{0,2}\Z")
_SESSION_RE = re.compile(r"s[1-9][0-9]{0,2}\Z")
_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")


@dataclass(frozen=True, slots=True, repr=False)
class RoleStudyCase:
    candidate: participation.CandidateInput
    gold: Mapping[str, object]
    split: str
    group: str
    session: str


@dataclass(frozen=True, slots=True)
class RoleStudyConfig:
    minimum_test_recall: float
    bootstrap_samples: int
    bootstrap_seed: int
    confidence_level: float


def _validate_manifest(payload: object) -> tuple[RoleStudyConfig, tuple[Mapping[str, object], ...]]:
    root = _mapping(payload, "manifest_root")
    _fields(root, _ROOT_FIELDS, "manifest_root_fields")
    if root.get("schema_version") != STUDY_SCHEMA_VERSION:
        raise _error("manifest_schema_version")
    if root.get("dataset_schema_version") != participation_eval.ROLE_SCHEMA_VERSION:
        raise _error("dataset_schema_version")
    dataset_hash = root.get("dataset_sha256")
    if type(dataset_hash) is not str or not _SHA256_RE.fullmatch(dataset_hash):
        raise _error("dataset_hash")
    if dataset_hash != AUTHORITATIVE_DATASET_SHA256:
        raise _error("dataset_hash_pin")
    threshold = _finite_number(root.get("fixed_threshold"), "fixed_threshold", minimum=0.0, maximum=100.0)
    if threshold != FIXED_THRESHOLD:
        raise _error("fixed_threshold")
    conditions = root.get("conditions")
    if type(conditions) is not list or tuple(conditions) != tuple(item.value for item in CONDITIONS):
        raise _error("conditions")
    minimum_recall = _finite_number(
        root.get("minimum_test_recall"),
        "minimum_test_recall",
        minimum=0.01,
        maximum=1.0,
    )
    bootstrap = _mapping(root.get("bootstrap"), "bootstrap")
    _fields(bootstrap, _BOOTSTRAP_FIELDS, "bootstrap_fields")
    samples = _integer(bootstrap.get("samples"), "bootstrap_samples", minimum=100, maximum=10_000)
    seed = _integer(bootstrap.get("seed"), "bootstrap_seed", minimum=0, maximum=2_147_483_647)
    confidence_level = _finite_number(
        bootstrap.get("confidence_level"),
        "bootstrap_confidence",
        minimum=0.8,
        maximum=0.99,
    )
    if confidence_level != 0.95:
        raise _error("bootstrap_confidence")
    assignments_raw = root.get("assignments")
    if type(assignments_raw) is not list or not assignments_raw:
        raise _error("assignments")
    assignments: list[Mapping[str, object]] = []
    for item in assignments_raw:
        assignment = _mapping(item, "assignment")
        _fields(assignment, _ASSIGNMENT_FIELDS, "assignment_fields")
        assignments.append(assignment)
    return RoleStudyConfig(minimum_recall, samples, seed, confidence_level), tuple(assignments)


def _build_cases(
    dataset_payload: object,
    assignments: Sequence[Mapping[str, object]],
) -> tuple[RoleStudyCase, ...]:
    root = _mapping(dataset_payload, "dataset_root")
    if root.get("schema_version") != participation_eval.ROLE_SCHEMA_VERSION:
        raise _error("dataset_schema_version")
    try:
        _heuristic_config, validated = participation_eval.validate_dataset(dataset_payload)
    except participation_eval.DatasetError as exc:
        raise _error("dataset_schema") from exc
    raw_cases = root.get("cases")
    if type(raw_cases) is not list or len(raw_cases) != len(validated):
        raise _error("dataset_cases")
    ids = tuple(item.get("id") for item in raw_cases if type(item) is dict)
    if len(ids) != len(validated) or any(type(item) is not str for item in ids):
        raise _error("dataset_case_id")
    known = set(ids)
    by_case: dict[str, tuple[str, str, str]] = {}
    group_splits: dict[str, str] = {}
    session_splits: dict[tuple[str, str], str] = {}
    for assignment in assignments:
        case_id = assignment.get("case_id")
        split = assignment.get("split")
        group = assignment.get("group")
        session = assignment.get("session")
        if type(case_id) is not str or not participation_eval._CASE_NAME_RE.fullmatch(case_id):
            raise _error("assignment_case_id")
        if case_id not in known:
            raise _error("assignment_unknown")
        if case_id in by_case:
            raise _error("assignment_duplicate")
        if split not in SPLITS:
            raise _error("assignment_split")
        if type(group) is not str or not _GROUP_RE.fullmatch(group):
            raise _error("assignment_group")
        if type(session) is not str or not _SESSION_RE.fullmatch(session):
            raise _error("assignment_session")
        session_key = (group, session)
        if session_splits.setdefault(session_key, split) != split:
            raise _error("session_split_leakage")
        if group_splits.setdefault(group, split) != split:
            raise _error("group_split_leakage")
        by_case[case_id] = (split, group, session)
    if set(by_case) != known:
        raise _error("assignment_missing")

    cases: list[RoleStudyCase] = []
    for case_id, (candidate, gold, _stratum) in zip(ids, validated, strict=True):
        split, group, session = by_case[case_id]
        cases.append(RoleStudyCase(candidate, gold, split, group, session))
    for split in SPLITS:
        selected = tuple(item for item in cases if item.split == split)
        if len(selected) < 15:
            raise _error("split_coverage")
        if len({item.group for item in selected}) < 3:
            raise _error("group_coverage")
        if len({(item.group, item.session) for item in selected}) < 6:
            raise _error("session_coverage")
        decisions = Counter(str(item.gold["decision"]) for item in selected)
        if any(decisions[name] < 5 for name in participation_eval._DECISIONS):
            raise _error("label_coverage")
        if not any(int(item.gold["interruption_risk"]) >= 4 for item in selected):
            raise _error("risk_coverage")
    test_roles = {
        participation.build_snapshot(item.candidate).social_role.role
        for item in cases
        if item.split == "test"
    }
    if test_roles != set(participation.SocialRole):
        raise _error("role_coverage")
    return tuple(cases)


def _observations(
    cases: Sequence[RoleStudyCase],
    arm: participation.AblationArm,
) -> tuple[participation_eval.BinaryObservation, ...]:
    config = participation.RiskPolicyConfig(threshold=FIXED_THRESHOLD)
    observations: list[participation_eval.BinaryObservation] = []
    for item in cases:
        snapshot = participation.build_snapshot(item.candidate)
        decision = participation.decide(arm, item.candidate, snapshot=snapshot, risk_config=config)
        observations.append(participation_eval.BinaryObservation(
            speak=decision.speak,
            gold_decision=str(item.gold["decision"]),
            interruption_risk=int(item.gold["interruption_risk"]),
        ))
    return tuple(observations)


def _condition_metrics(cases: Sequence[RoleStudyCase]) -> dict[str, dict[str, object]]:
    return {
        arm.value: participation_eval.aggregate_binary_metrics(_observations(cases, arm))
        for arm in CONDITIONS
    }


def _deltas(metrics: Mapping[str, Mapping[str, object]]) -> dict[str, float]:
    control = metrics[participation.AblationArm.A4_AGENT_STATE.value]
    treatment = metrics[participation.AblationArm.A5_SOCIAL_ROLE.value]
    return {
        name: round(float(treatment[name]) - float(control[name]), 4)
        for name in DELTA_METRICS
    }


def _cluster_bootstrap(
    cases: Sequence[RoleStudyCase],
    *,
    cluster: str,
    samples: int,
    seed: int,
    confidence_level: float,
) -> dict[str, object]:
    grouped: dict[object, list[RoleStudyCase]] = defaultdict(list)
    for item in cases:
        key: object = item.group if cluster == "group" else (item.group, item.session)
        grouped[key].append(item)
    clusters = [tuple(grouped[key]) for key in sorted(grouped)]
    if len(clusters) < 2:
        raise _error("bootstrap_clusters")
    point = _deltas(_condition_metrics(cases))
    sampled = {name: [] for name in DELTA_METRICS}
    rng = random.Random(seed)
    for _index in range(samples):
        resampled: list[RoleStudyCase] = []
        for _cluster_index in range(len(clusters)):
            resampled.extend(rng.choice(clusters))
        delta = _deltas(_condition_metrics(resampled))
        for name in DELTA_METRICS:
            sampled[name].append(delta[name])
    intervals: dict[str, object] = {}
    for name in DELTA_METRICS:
        lower, upper = _percentile_interval(sampled[name], confidence_level)
        intervals[name] = {"point": point[name], "lower": lower, "upper": upper}
    return {"cluster_count": len(clusters), "delta_intervals": intervals}


def _split_summary(cases: Sequence[RoleStudyCase]) -> dict[str, object]:
    result: dict[str, object] = {}
    for split in SPLITS:
        selected = tuple(item for item in cases if item.split == split)
        result[split] = {
            "case_count": len(selected),
            "group_count": len({item.group for item in selected}),
            "session_count": len({(item.group, item.session) for item in selected}),
            "decision_counts": dict(sorted(Counter(str(item.gold["decision"]) for item in selected).items())),
        }
    return result


def _role_distribution(cases: Sequence[RoleStudyCase]) -> dict[str, int]:
    counts = Counter(
        participation.build_snapshot(item.candidate).social_role.role.value
        for item in cases
    )
    return {role.value: counts[role.value] for role in participation.SocialRole}


def _gate(metrics: Mapping[str, Mapping[str, object]], minimum_recall: float) -> dict[str, object]:
    control = metrics[participation.AblationArm.A4_AGENT_STATE.value]
    treatment = metrics[participation.AblationArm.A5_SOCIAL_ROLE.value]
    checks = {
        "precision_noninferior": float(treatment["precision"]) >= float(control["precision"]),
        "recall_noninferior": float(treatment["recall"]) >= float(control["recall"]),
        "minimum_recall": float(treatment["recall"]) >= minimum_recall,
        "high_risk_nonincrease": (
            float(treatment["high_risk_false_speak_rate"])
            <= float(control["high_risk_false_speak_rate"])
        ),
        "coverage_not_collapsed": float(treatment["coverage"]) >= 0.2,
    }
    return {"passed": all(checks.values()), "checks": checks}


def evaluate_files(dataset_path: str | Path, manifest_path: str | Path) -> dict[str, object]:
    """Run the fixed-threshold paired role study with aggregate-only output."""
    try:
        manifest_bytes = _safe_file(manifest_path, maximum=MAX_MANIFEST_BYTES, code="manifest_read")
        config, assignments = _validate_manifest(_json_bytes(manifest_bytes, "manifest_json"))
        dataset_bytes = _safe_file(
            dataset_path,
            maximum=participation_eval.MAX_DATASET_BYTES,
            code="dataset_read",
        )
        if hashlib.sha256(dataset_bytes).hexdigest() != AUTHORITATIVE_DATASET_SHA256:
            raise _error("dataset_hash_mismatch")
        cases = _build_cases(_json_bytes(dataset_bytes, "dataset_json"), assignments)
        development = tuple(item for item in cases if item.split == "development")
        test = tuple(item for item in cases if item.split == "test")
        development_metrics = _condition_metrics(development)
        test_metrics = _condition_metrics(test)
        group_bootstrap = _cluster_bootstrap(
            test,
            cluster="group",
            samples=config.bootstrap_samples,
            seed=config.bootstrap_seed,
            confidence_level=config.confidence_level,
        )
        session_bootstrap = _cluster_bootstrap(
            test,
            cluster="session",
            samples=config.bootstrap_samples,
            seed=config.bootstrap_seed + 1,
            confidence_level=config.confidence_level,
        )
    except StudyError as exc:
        return {
            "study_schema_version": STUDY_SCHEMA_VERSION,
            "case_count": 0,
            "probability_calibration_available": False,
            "external_calls": 0,
            "failures": [f"role_study:{exc}"],
        }
    except Exception:
        return {
            "study_schema_version": STUDY_SCHEMA_VERSION,
            "case_count": 0,
            "probability_calibration_available": False,
            "external_calls": 0,
            "failures": ["role_study:execution"],
        }
    return {
        "study_schema_version": STUDY_SCHEMA_VERSION,
        "dataset_schema_version": participation_eval.ROLE_SCHEMA_VERSION,
        "case_count": len(cases),
        "fixed_threshold": FIXED_THRESHOLD,
        "conditions": [item.value for item in CONDITIONS],
        "split_summary": _split_summary(cases),
        "development": {
            "metrics": development_metrics,
            "paired_delta": _deltas(development_metrics),
        },
        "held_out_test": {
            "metrics": test_metrics,
            "paired_delta": _deltas(test_metrics),
            "role_distribution": _role_distribution(test),
            "gate": _gate(test_metrics, config.minimum_test_recall),
        },
        "cluster_bootstrap": {
            "confidence_level": config.confidence_level,
            "samples": config.bootstrap_samples,
            "method": "paired_cluster_percentile",
            "group_cluster": group_bootstrap,
            "session_cluster": session_bootstrap,
        },
        "probability_calibration_available": False,
        "external_calls": 0,
        "failures": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the offline A4/A5 social-role study.")
    parser.add_argument(
        "dataset",
        nargs="?",
        default="tests/fixtures/participation_social_role_challenge.json",
    )
    parser.add_argument(
        "manifest",
        nargs="?",
        default="tests/fixtures/participation_social_role_assignments.json",
    )
    args = parser.parse_args(argv)
    result = evaluate_files(args.dataset, args.manifest)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    gate = (result.get("held_out_test") or {}).get("gate") if type(result.get("held_out_test")) is dict else None
    return 0 if result.get("case_count", 0) and not result.get("failures") and gate and gate.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
