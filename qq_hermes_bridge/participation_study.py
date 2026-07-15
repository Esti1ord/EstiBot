"""Hash-pinned offline threshold selection and held-out participation study."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from . import participation, participation_eval


STUDY_SCHEMA_VERSION = 1
AUTHORITATIVE_DATASET_SHA256 = "352e438814cbde468e02a9e0addb550c9d1a54b17506186c32f7ccdd961ab928"
MAX_MANIFEST_BYTES = 128_000
SPLITS = ("train", "calibration", "test")
SELECTION_ENDPOINT = "precision_at_minimum_recall"
TIE_BREAK = (
    "lower_high_risk_false_speak_rate",
    "higher_recall",
    "higher_threshold",
)
BOOTSTRAP_METRICS = (
    "precision",
    "recall",
    "high_risk_false_speak_rate",
)

_ROOT_FIELDS = frozenset({
    "schema_version",
    "dataset_schema_version",
    "dataset_sha256",
    "arm",
    "thresholds",
    "minimum_calibration_recall",
    "selection",
    "bootstrap",
    "assignments",
})
_SELECTION_FIELDS = frozenset({"endpoint", "tie_break"})
_BOOTSTRAP_FIELDS = frozenset({"samples", "seed", "confidence_level"})
_ASSIGNMENT_FIELDS = frozenset({"case_id", "split", "group", "session"})
_LOCAL_GROUP_RE = re.compile(r"g[1-9][0-9]{0,2}\Z")
_LOCAL_SESSION_RE = re.compile(r"s[1-9][0-9]{0,2}\Z")
_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")


class StudyError(ValueError):
    """Content-free study validation failure."""


def _error(code: str) -> StudyError:
    return StudyError(code)


def _mapping(value: object, code: str) -> Mapping[str, object]:
    if type(value) is not dict:
        raise _error(code)
    return value


def _fields(value: Mapping[str, object], expected: frozenset[str], code: str) -> None:
    if set(value) != expected:
        raise _error(code)


def _finite_number(value: object, code: str, *, minimum: float, maximum: float) -> float:
    if type(value) not in {int, float}:
        raise _error(code)
    number = float(value)
    if not math.isfinite(number) or not minimum <= number <= maximum:
        raise _error(code)
    return number


def _integer(value: object, code: str, *, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise _error(code)
    return value


def _safe_file(path: str | Path, *, maximum: int, code: str) -> bytes:
    target = Path(path)
    try:
        if (
            target.is_symlink()
            or not target.is_file()
            or any(parent.is_symlink() for parent in target.parents)
            or target.stat().st_size > maximum
        ):
            raise OSError
        return target.read_bytes()
    except Exception as exc:
        raise _error(code) from exc


def _json_bytes(data: bytes, code: str) -> object:
    try:
        return json.loads(data.decode("utf-8"))
    except Exception as exc:
        raise _error(code) from exc


@dataclass(frozen=True, slots=True, repr=False)
class StudyCase:
    case_id: str
    candidate: participation.CandidateInput
    gold: Mapping[str, object]
    split: str
    group: str
    session: str


@dataclass(frozen=True, slots=True)
class StudyConfig:
    thresholds: tuple[float, ...]
    minimum_calibration_recall: float
    bootstrap_samples: int
    bootstrap_seed: int
    confidence_level: float


def _validate_manifest(payload: object) -> tuple[StudyConfig, tuple[Mapping[str, object], ...]]:
    root = _mapping(payload, "manifest_root")
    _fields(root, _ROOT_FIELDS, "manifest_root_fields")
    if root.get("schema_version") != STUDY_SCHEMA_VERSION:
        raise _error("manifest_schema_version")
    if root.get("dataset_schema_version") != participation_eval.SCHEMA_VERSION:
        raise _error("dataset_schema_version")
    dataset_hash = root.get("dataset_sha256")
    if type(dataset_hash) is not str or not _SHA256_RE.fullmatch(dataset_hash):
        raise _error("dataset_hash")
    if dataset_hash != AUTHORITATIVE_DATASET_SHA256:
        raise _error("dataset_hash_pin")
    if root.get("arm") != participation.AblationArm.A4_AGENT_STATE.value:
        raise _error("arm")

    thresholds_raw = root.get("thresholds")
    if type(thresholds_raw) is not list or not 2 <= len(thresholds_raw) <= 64:
        raise _error("thresholds")
    thresholds = tuple(
        _finite_number(item, "threshold", minimum=0.0, maximum=100.0)
        for item in thresholds_raw
    )
    if tuple(sorted(set(thresholds))) != thresholds:
        raise _error("threshold_order")
    recall_floor = _finite_number(
        root.get("minimum_calibration_recall"),
        "minimum_calibration_recall",
        minimum=0.01,
        maximum=1.0,
    )

    selection = _mapping(root.get("selection"), "selection")
    _fields(selection, _SELECTION_FIELDS, "selection_fields")
    if selection.get("endpoint") != SELECTION_ENDPOINT:
        raise _error("selection_endpoint")
    tie_break = selection.get("tie_break")
    if type(tie_break) is not list or tuple(tie_break) != TIE_BREAK:
        raise _error("selection_tie_break")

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
    return (
        StudyConfig(
            thresholds=thresholds,
            minimum_calibration_recall=recall_floor,
            bootstrap_samples=samples,
            bootstrap_seed=seed,
            confidence_level=confidence_level,
        ),
        tuple(assignments),
    )


def _build_study_cases(
    dataset_payload: object,
    assignments: Sequence[Mapping[str, object]],
) -> tuple[StudyCase, ...]:
    try:
        _heuristic_config, validated_cases = participation_eval.validate_dataset(dataset_payload)
    except participation_eval.DatasetError as exc:
        raise _error("dataset_schema") from exc
    root = _mapping(dataset_payload, "dataset_root")
    raw_cases = root.get("cases")
    if type(raw_cases) is not list or len(raw_cases) != len(validated_cases):
        raise _error("dataset_cases")
    dataset_ids = tuple(item.get("id") for item in raw_cases if type(item) is dict)
    if len(dataset_ids) != len(validated_cases) or any(type(item) is not str for item in dataset_ids):
        raise _error("dataset_case_id")
    known_ids = set(dataset_ids)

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
        if case_id not in known_ids:
            raise _error("assignment_unknown")
        if case_id in by_case:
            raise _error("assignment_duplicate")
        if split not in SPLITS:
            raise _error("assignment_split")
        if type(group) is not str or not _LOCAL_GROUP_RE.fullmatch(group):
            raise _error("assignment_group")
        if type(session) is not str or not _LOCAL_SESSION_RE.fullmatch(session):
            raise _error("assignment_session")
        session_key = (group, session)
        previous_session_split = session_splits.setdefault(session_key, split)
        if previous_session_split != split:
            raise _error("session_split_leakage")
        previous_group_split = group_splits.setdefault(group, split)
        if previous_group_split != split:
            raise _error("group_split_leakage")
        by_case[case_id] = (split, group, session)
    if set(by_case) != known_ids:
        raise _error("assignment_missing")

    cases: list[StudyCase] = []
    for case_id, (candidate, gold, _stratum) in zip(dataset_ids, validated_cases, strict=True):
        split, group, session = by_case[case_id]
        cases.append(StudyCase(case_id, candidate, gold, split, group, session))

    split_counts = Counter(item.split for item in cases)
    if set(split_counts) != set(SPLITS) or any(split_counts[name] < 4 for name in SPLITS):
        raise _error("split_coverage")
    group_counts = {name: len({item.group for item in cases if item.split == name}) for name in SPLITS}
    if group_counts["train"] < 1 or group_counts["calibration"] < 2 or group_counts["test"] < 2:
        raise _error("group_coverage")
    session_counts = {
        name: len({(item.group, item.session) for item in cases if item.split == name})
        for name in SPLITS
    }
    if any(session_counts[name] < 2 for name in SPLITS):
        raise _error("session_coverage")
    for split in SPLITS:
        decisions = {str(item.gold["decision"]) for item in cases if item.split == split}
        if decisions != set(participation_eval._DECISIONS):
            raise _error("label_coverage")
        if not any(int(item.gold["interruption_risk"]) >= 4 for item in cases if item.split == split):
            raise _error("risk_coverage")
    return tuple(cases)


def _observations(cases: Sequence[StudyCase], threshold: float) -> tuple[participation_eval.BinaryObservation, ...]:
    config = participation.RiskPolicyConfig(threshold=threshold)
    observations: list[participation_eval.BinaryObservation] = []
    for item in cases:
        snapshot = participation.build_snapshot(item.candidate)
        decision = participation.decide(
            participation.AblationArm.A4_AGENT_STATE,
            item.candidate,
            snapshot=snapshot,
            risk_config=config,
        )
        observations.append(participation_eval.BinaryObservation(
            speak=decision.speak,
            gold_decision=str(item.gold["decision"]),
            interruption_risk=int(item.gold["interruption_risk"]),
        ))
    return tuple(observations)


def _risk_coverage(cases: Sequence[StudyCase], thresholds: Sequence[float]) -> tuple[dict[str, object], ...]:
    points: list[dict[str, object]] = []
    for threshold in thresholds:
        metrics = participation_eval.aggregate_binary_metrics(_observations(cases, threshold))
        points.append({"threshold": threshold, **metrics})
    return tuple(points)


def _select_threshold(
    calibration_cases: Sequence[StudyCase],
    thresholds: Sequence[float],
    minimum_recall: float,
) -> tuple[float, dict[str, object], tuple[dict[str, object], ...]]:
    curve = _risk_coverage(calibration_cases, thresholds)
    eligible = [point for point in curve if float(point["recall"]) >= minimum_recall]
    if not eligible:
        raise _error("selection_no_candidate")
    selected = max(
        eligible,
        key=lambda point: (
            float(point["precision"]),
            -float(point["high_risk_false_speak_rate"]),
            float(point["recall"]),
            float(point["threshold"]),
        ),
    )
    return float(selected["threshold"]), dict(selected), curve


def _percentile_interval(values: Sequence[float], confidence_level: float) -> tuple[float, float]:
    ordered = sorted(values)
    if not ordered:
        raise _error("bootstrap_empty")
    tail = (1.0 - confidence_level) / 2.0
    lower_index = max(0, math.floor((len(ordered) - 1) * tail))
    upper_index = min(len(ordered) - 1, math.ceil((len(ordered) - 1) * (1.0 - tail)))
    return round(ordered[lower_index], 4), round(ordered[upper_index], 4)


def _cluster_bootstrap(
    cases: Sequence[StudyCase],
    *,
    threshold: float,
    cluster: str,
    samples: int,
    seed: int,
    confidence_level: float,
) -> dict[str, object]:
    grouped: dict[object, list[StudyCase]] = defaultdict(list)
    for item in cases:
        key: object = item.group if cluster == "group" else (item.group, item.session)
        grouped[key].append(item)
    cluster_cases = [tuple(grouped[key]) for key in sorted(grouped)]
    if len(cluster_cases) < 2:
        raise _error("bootstrap_clusters")
    point = participation_eval.aggregate_binary_metrics(_observations(cases, threshold))
    rng = random.Random(seed)
    sampled_metrics = {name: [] for name in BOOTSTRAP_METRICS}
    for _index in range(samples):
        resampled: list[StudyCase] = []
        for _cluster_index in range(len(cluster_cases)):
            resampled.extend(rng.choice(cluster_cases))
        metrics = participation_eval.aggregate_binary_metrics(_observations(resampled, threshold))
        for name in BOOTSTRAP_METRICS:
            sampled_metrics[name].append(float(metrics[name]))
    intervals: dict[str, object] = {}
    for name in BOOTSTRAP_METRICS:
        lower, upper = _percentile_interval(sampled_metrics[name], confidence_level)
        intervals[name] = {
            "point": point[name],
            "lower": lower,
            "upper": upper,
        }
    return {
        "cluster_count": len(cluster_cases),
        "intervals": intervals,
    }


def _split_summary(cases: Sequence[StudyCase]) -> dict[str, object]:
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


def evaluate_files(
    dataset_path: str | Path,
    manifest_path: str | Path,
) -> dict[str, object]:
    """Run the pinned study and return a deterministic aggregate-only result."""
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
        cases = _build_study_cases(_json_bytes(dataset_bytes, "dataset_json"), assignments)
        calibration_cases = tuple(item for item in cases if item.split == "calibration")
        test_cases = tuple(item for item in cases if item.split == "test")
        selected_threshold, selection_metrics, calibration_curve = _select_threshold(
            calibration_cases,
            config.thresholds,
            config.minimum_calibration_recall,
        )
        test_curve = _risk_coverage(test_cases, config.thresholds)
        held_out_metrics = participation_eval.aggregate_binary_metrics(
            _observations(test_cases, selected_threshold)
        )
        group_bootstrap = _cluster_bootstrap(
            test_cases,
            threshold=selected_threshold,
            cluster="group",
            samples=config.bootstrap_samples,
            seed=config.bootstrap_seed,
            confidence_level=config.confidence_level,
        )
        session_bootstrap = _cluster_bootstrap(
            test_cases,
            threshold=selected_threshold,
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
            "failures": [f"study:{exc}"],
        }
    except Exception:
        return {
            "study_schema_version": STUDY_SCHEMA_VERSION,
            "case_count": 0,
            "probability_calibration_available": False,
            "external_calls": 0,
            "failures": ["study:execution"],
        }
    return {
        "study_schema_version": STUDY_SCHEMA_VERSION,
        "dataset_schema_version": participation_eval.SCHEMA_VERSION,
        "case_count": len(cases),
        "arm": participation.AblationArm.A4_AGENT_STATE.value,
        "split_summary": _split_summary(cases),
        "selection": {
            "source_split": "calibration",
            "endpoint": SELECTION_ENDPOINT,
            "minimum_recall": config.minimum_calibration_recall,
            "tie_break": list(TIE_BREAK),
            "selected_threshold": selected_threshold,
            "selected_metrics": selection_metrics,
        },
        "risk_coverage": {
            "calibration": list(calibration_curve),
            "test": list(test_curve),
        },
        "held_out_test": {
            "threshold": selected_threshold,
            "metrics": held_out_metrics,
        },
        "cluster_bootstrap": {
            "confidence_level": config.confidence_level,
            "samples": config.bootstrap_samples,
            "method": "cluster_percentile",
            "group_cluster": group_bootstrap,
            "session_cluster": session_bootstrap,
        },
        "probability_calibration_available": False,
        "external_calls": 0,
        "failures": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the offline participation threshold study.")
    parser.add_argument(
        "dataset",
        nargs="?",
        default="tests/fixtures/participation_ablation_baseline.json",
    )
    parser.add_argument(
        "manifest",
        nargs="?",
        default="tests/fixtures/participation_study_assignments.json",
    )
    args = parser.parse_args(argv)
    result = evaluate_files(args.dataset, args.manifest)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("case_count", 0) and not result.get("failures") else 1


if __name__ == "__main__":
    raise SystemExit(main())
