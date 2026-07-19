"""Fixed-threshold evaluation of the frozen schema-v3 participation challenge."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
import random
from pathlib import Path
from typing import Mapping, Sequence

from . import (
    participation,
    participation_eval,
    participation_expanded_fixture,
    participation_factorial_study,
    participation_role_study,
)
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
AUTHORITATIVE_DATASET_SHA256 = "8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7"
AUTHORITATIVE_MANIFEST_SHA256 = "8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29"
FIXED_THRESHOLD = participation_expanded_fixture.FIXED_THRESHOLD
SPLITS = participation_expanded_fixture.SPLITS
CONDITIONS = participation_factorial_study.CONDITIONS
CONTRASTS = participation_factorial_study.CONTRASTS
CONTRAST_PAIRS = participation_factorial_study.CONTRAST_PAIRS
DELTA_METRICS = participation_factorial_study.DELTA_METRICS

_ROOT_FIELDS = frozenset({
    "schema_version",
    "dataset_schema_version",
    "dataset_sha256",
    "fixed_threshold",
    "conditions",
    "contrasts",
    "splits",
    "family_counts_per_split",
    "transition_gates",
    "bootstrap",
    "assignments",
})
_TRANSITION_GATE_FIELDS = frozenset({
    "minimum_rejection_pattern_rate",
    "minimum_observer_pattern_rate",
    "minimum_useful_recall",
    "minimum_treatment_coverage",
})
_BOOTSTRAP_FIELDS = frozenset({"samples", "seed", "confidence_level"})
_ASSIGNMENT_FIELDS = frozenset({"case_id", "split", "group", "session", "family"})


@dataclass(frozen=True, slots=True)
class ExpandedStudyConfig:
    minimum_rejection_pattern_rate: float
    minimum_observer_pattern_rate: float
    minimum_useful_recall: float
    minimum_treatment_coverage: float
    bootstrap_samples: int
    bootstrap_seed: int
    confidence_level: float

    def __post_init__(self) -> None:
        for name in (
            "minimum_rejection_pattern_rate",
            "minimum_observer_pattern_rate",
            "minimum_useful_recall",
            "minimum_treatment_coverage",
            "confidence_level",
        ):
            value = getattr(self, name)
            if type(value) is not float:
                raise TypeError("expanded study rates must be floats")
        if not 0.5 <= self.minimum_rejection_pattern_rate <= 1.0:
            raise ValueError("invalid rejection pattern rate")
        if not 0.5 <= self.minimum_observer_pattern_rate <= 1.0:
            raise ValueError("invalid observer pattern rate")
        if not 0.5 <= self.minimum_useful_recall <= 1.0:
            raise ValueError("invalid useful recall")
        if not 0.01 <= self.minimum_treatment_coverage <= 1.0:
            raise ValueError("invalid treatment coverage")
        if type(self.bootstrap_samples) is not int or not 100 <= self.bootstrap_samples <= 10_000:
            raise ValueError("invalid bootstrap samples")
        if type(self.bootstrap_seed) is not int or not 0 <= self.bootstrap_seed <= 2_147_483_647:
            raise ValueError("invalid bootstrap seed")
        if self.confidence_level != 0.95:
            raise ValueError("invalid confidence level")


@dataclass(frozen=True, slots=True, repr=False)
class ExpandedStudyCase:
    candidate: participation.CandidateInput
    gold: Mapping[str, object]
    split: str
    group: str
    session: str
    family: str


def _validate_manifest(payload: object) -> tuple[ExpandedStudyConfig, tuple[Mapping[str, object], ...]]:
    root = _mapping(payload, "manifest_root")
    _fields(root, _ROOT_FIELDS, "manifest_root_fields")
    if root.get("schema_version") != STUDY_SCHEMA_VERSION:
        raise _error("manifest_schema_version")
    if root.get("dataset_schema_version") != participation_eval.EXPANDED_ROLE_SCHEMA_VERSION:
        raise _error("dataset_schema_version")
    if root.get("dataset_sha256") != AUTHORITATIVE_DATASET_SHA256:
        raise _error("dataset_hash_pin")
    threshold = _finite_number(
        root.get("fixed_threshold"),
        "fixed_threshold",
        minimum=0.0,
        maximum=100.0,
    )
    if threshold != FIXED_THRESHOLD:
        raise _error("fixed_threshold")
    if root.get("conditions") != list(CONDITIONS):
        raise _error("conditions")
    if root.get("contrasts") != list(CONTRASTS):
        raise _error("contrasts")
    if root.get("splits") != list(SPLITS):
        raise _error("splits")
    if root.get("family_counts_per_split") != participation_expanded_fixture.FAMILY_COUNTS:
        raise _error("family_counts")
    gates = _mapping(root.get("transition_gates"), "transition_gates")
    _fields(gates, _TRANSITION_GATE_FIELDS, "transition_gate_fields")
    rejection_rate = _finite_number(
        gates.get("minimum_rejection_pattern_rate"),
        "minimum_rejection_pattern_rate",
        minimum=0.5,
        maximum=1.0,
    )
    observer_rate = _finite_number(
        gates.get("minimum_observer_pattern_rate"),
        "minimum_observer_pattern_rate",
        minimum=0.5,
        maximum=1.0,
    )
    useful_recall = _finite_number(
        gates.get("minimum_useful_recall"),
        "minimum_useful_recall",
        minimum=0.5,
        maximum=1.0,
    )
    treatment_coverage = _finite_number(
        gates.get("minimum_treatment_coverage"),
        "minimum_treatment_coverage",
        minimum=0.01,
        maximum=1.0,
    )
    bootstrap = _mapping(root.get("bootstrap"), "bootstrap")
    _fields(bootstrap, _BOOTSTRAP_FIELDS, "bootstrap_fields")
    samples = _integer(
        bootstrap.get("samples"),
        "bootstrap_samples",
        minimum=100,
        maximum=10_000,
    )
    seed = _integer(
        bootstrap.get("seed"),
        "bootstrap_seed",
        minimum=0,
        maximum=2_147_483_647,
    )
    confidence_level = _finite_number(
        bootstrap.get("confidence_level"),
        "bootstrap_confidence",
        minimum=0.8,
        maximum=0.99,
    )
    if confidence_level != 0.95:
        raise _error("bootstrap_confidence")
    assignments_raw = root.get("assignments")
    if type(assignments_raw) is not list or len(assignments_raw) != participation_expanded_fixture.CASE_COUNT:
        raise _error("assignments")
    assignments: list[Mapping[str, object]] = []
    for item in assignments_raw:
        assignment = _mapping(item, "assignment")
        _fields(assignment, _ASSIGNMENT_FIELDS, "assignment_fields")
        assignments.append(assignment)
    return ExpandedStudyConfig(
        rejection_rate,
        observer_rate,
        useful_recall,
        treatment_coverage,
        samples,
        seed,
        confidence_level,
    ), tuple(assignments)


def _build_cases(
    dataset_payload: object,
    assignments: Sequence[Mapping[str, object]],
) -> tuple[ExpandedStudyCase, ...]:
    root = _mapping(dataset_payload, "dataset_root")
    if root.get("schema_version") != participation_eval.EXPANDED_ROLE_SCHEMA_VERSION:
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
    by_case: dict[str, tuple[str, str, str, str]] = {}
    group_splits: dict[str, str] = {}
    session_splits: dict[tuple[str, str], str] = {}
    for assignment in assignments:
        case_id = assignment.get("case_id")
        split = assignment.get("split")
        group = assignment.get("group")
        session = assignment.get("session")
        family = assignment.get("family")
        if type(case_id) is not str or not participation_eval._CASE_NAME_RE.fullmatch(case_id):
            raise _error("assignment_case_id")
        if case_id not in known:
            raise _error("assignment_unknown")
        if case_id in by_case:
            raise _error("assignment_duplicate")
        if split not in SPLITS:
            raise _error("assignment_split")
        if type(group) is not str or not participation_role_study._GROUP_RE.fullmatch(group):
            raise _error("assignment_group")
        if type(session) is not str or not participation_role_study._SESSION_RE.fullmatch(session):
            raise _error("assignment_session")
        if type(family) is not str or family not in participation_expanded_fixture.FAMILY_COUNTS:
            raise _error("assignment_family")
        expected_prefix = f"expanded_{split}_{family}_"
        if not case_id.startswith(expected_prefix):
            raise _error("assignment_family_case")
        session_key = (group, session)
        if session_splits.setdefault(session_key, split) != split:
            raise _error("session_split_leakage")
        if group_splits.setdefault(group, split) != split:
            raise _error("group_split_leakage")
        by_case[case_id] = (split, group, session, family)
    if set(by_case) != known:
        raise _error("assignment_missing")

    cases: list[ExpandedStudyCase] = []
    for case_id, (candidate, gold, _stratum) in zip(ids, validated, strict=True):
        split, group, session, family = by_case[case_id]
        cases.append(ExpandedStudyCase(candidate, gold, split, group, session, family))
    for split in SPLITS:
        selected = tuple(item for item in cases if item.split == split)
        if len(selected) != 90:
            raise _error("split_coverage")
        if len({item.group for item in selected}) != 5:
            raise _error("group_coverage")
        if len({(item.group, item.session) for item in selected}) != 15:
            raise _error("session_coverage")
        if Counter(str(item.gold["decision"]) for item in selected) != {
            "speak": 30,
            "silence": 30,
            "ambiguous": 30,
        }:
            raise _error("label_coverage")
        if Counter(item.family for item in selected) != participation_expanded_fixture.FAMILY_COUNTS:
            raise _error("family_coverage")
        by_group: dict[str, list[ExpandedStudyCase]] = defaultdict(list)
        by_session: dict[tuple[str, str], list[ExpandedStudyCase]] = defaultdict(list)
        for item in selected:
            by_group[item.group].append(item)
            by_session[(item.group, item.session)].append(item)
        if any(len(group_cases) != 18 for group_cases in by_group.values()):
            raise _error("group_case_coverage")
        if any(
            len({item.session for item in group_cases}) != 3
            for group_cases in by_group.values()
        ):
            raise _error("group_session_coverage")
        if any(len(session_cases) != 6 for session_cases in by_session.values()):
            raise _error("session_case_coverage")
        if any(
            Counter(str(item.gold["decision"]) for item in group_cases)
            != {"speak": 6, "silence": 6, "ambiguous": 6}
            for group_cases in by_group.values()
        ):
            raise _error("group_label_coverage")
    return tuple(cases)


def _condition_decisions(
    cases: Sequence[ExpandedStudyCase],
) -> dict[str, tuple[participation.ParticipationDecision, ...]]:
    risk_config = participation.RiskPolicyConfig(threshold=FIXED_THRESHOLD)
    snapshots = tuple(participation.build_snapshot(item.candidate) for item in cases)
    result: dict[str, tuple[participation.ParticipationDecision, ...]] = {}
    for name in CONDITIONS:
        spec = participation_factorial_study._CONDITION_SPECS[name]
        result[name] = tuple(
            participation.decide(
                spec.arm,
                item.candidate,
                snapshot=snapshot,
                risk_config=risk_config,
                social_role_config=spec.social_role_config,
            )
            for item, snapshot in zip(cases, snapshots, strict=True)
        )
    return result


def _observations(
    cases: Sequence[ExpandedStudyCase],
    decisions: Sequence[participation.ParticipationDecision],
) -> tuple[participation_eval.BinaryObservation, ...]:
    return tuple(
        participation_eval.BinaryObservation(
            speak=decision.speak,
            gold_decision=str(item.gold["decision"]),
            interruption_risk=int(item.gold["interruption_risk"]),
        )
        for item, decision in zip(cases, decisions, strict=True)
    )


def _condition_metrics(
    cases: Sequence[ExpandedStudyCase],
    decisions: Mapping[str, Sequence[participation.ParticipationDecision]],
) -> dict[str, dict[str, object]]:
    return {
        name: participation_eval.aggregate_binary_metrics(_observations(cases, decisions[name]))
        for name in CONDITIONS
    }


def _contrast(
    metrics: Mapping[str, Mapping[str, object]],
    name: str,
) -> dict[str, float]:
    treatment_name, control_name = CONTRAST_PAIRS[name]
    treatment = metrics[treatment_name]
    control = metrics[control_name]
    return {
        metric: round(float(treatment[metric]) - float(control[metric]), 4)
        for metric in DELTA_METRICS
    }


def _contrasts(metrics: Mapping[str, Mapping[str, object]]) -> dict[str, dict[str, float]]:
    return {name: _contrast(metrics, name) for name in CONTRASTS}


def _transitions(
    decisions: Mapping[str, Sequence[participation.ParticipationDecision]],
) -> dict[str, dict[str, int]]:
    control = decisions["a4_control"]
    result: dict[str, dict[str, int]] = {}
    for name in CONDITIONS[1:]:
        counts = Counter(
            f"{'speak' if before.speak else 'silence'}_to_{'speak' if after.speak else 'silence'}"
            for before, after in zip(control, decisions[name], strict=True)
        )
        result[name] = {
            key: counts[key]
            for key in (
                "speak_to_speak",
                "speak_to_silence",
                "silence_to_speak",
                "silence_to_silence",
            )
        }
    return result


def _pattern_summary(
    cases: Sequence[ExpandedStudyCase],
    decisions: Mapping[str, Sequence[participation.ParticipationDecision]],
) -> dict[str, dict[str, object]]:
    rejection_total = rejection_matches = 0
    observer_total = observer_matches = 0
    for index, item in enumerate(cases):
        pattern = tuple(decisions[name][index].speak for name in CONDITIONS)
        if item.family == "silence_rejection":
            rejection_total += 1
            rejection_matches += int(pattern == (True, True, False, False))
        elif item.family.startswith("silence_observer_"):
            observer_total += 1
            observer_matches += int(pattern == (True, False, True, False))
    return {
        "rejection_discriminative": {
            "total": rejection_total,
            "matched": rejection_matches,
            "rate": round(rejection_matches / rejection_total, 4) if rejection_total else 0.0,
        },
        "observer_role_discriminative": {
            "total": observer_total,
            "matched": observer_matches,
            "rate": round(observer_matches / observer_total, 4) if observer_total else 0.0,
        },
    }


def _family_behavior(
    cases: Sequence[ExpandedStudyCase],
    decisions: Mapping[str, Sequence[participation.ParticipationDecision]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for family in sorted(participation_expanded_fixture.FAMILY_COUNTS):
        indices = [index for index, item in enumerate(cases) if item.family == family]
        gold_counts = Counter(str(cases[index].gold["decision"]) for index in indices)
        result[family] = {
            "case_count": len(indices),
            "gold_counts": dict(sorted(gold_counts.items())),
            "condition_speak_counts": {
                name: sum(decisions[name][index].speak for index in indices)
                for name in CONDITIONS
            },
        }
    return result


def _decision_signature(value: participation.ParticipationDecision) -> tuple[object, ...]:
    return participation_factorial_study._decision_signature(value)


def _parity_checks(
    cases: Sequence[ExpandedStudyCase],
    decisions: Mapping[str, Sequence[participation.ParticipationDecision]],
) -> dict[str, bool]:
    risk_config = participation.RiskPolicyConfig(threshold=FIXED_THRESHOLD)
    default_full: list[participation.ParticipationDecision] = []
    disabled_full: list[participation.ParticipationDecision] = []
    snapshots = tuple(participation.build_snapshot(item.candidate) for item in cases)
    for item, snapshot in zip(cases, snapshots, strict=True):
        default_full.append(participation.decide(
            participation.AblationArm.A5_SOCIAL_ROLE,
            item.candidate,
            snapshot=snapshot,
            risk_config=risk_config,
        ))
        disabled_full.append(participation.decide(
            participation.AblationArm.A5_SOCIAL_ROLE,
            item.candidate,
            snapshot=snapshot,
            risk_config=risk_config,
            social_role_config=participation.SocialRolePolicyConfig(False, False),
        ))
    return {
        "full_matches_default_a5": all(
            _decision_signature(left) == _decision_signature(right)
            for left, right in zip(decisions["a5_full"], default_full, strict=True)
        ),
        "disabled_a5_matches_a4": all(
            _decision_signature(left) == _decision_signature(right)
            for left, right in zip(decisions["a4_control"], disabled_full, strict=True)
        ),
    }


def _gate(
    metrics: Mapping[str, Mapping[str, object]],
    patterns: Mapping[str, Mapping[str, object]],
    parity: Mapping[str, bool],
    config: ExpandedStudyConfig,
) -> dict[str, object]:
    control = metrics["a4_control"]
    treatment = metrics["a5_full"]
    checks = {
        **dict(parity),
        "rejection_pattern_rate": (
            float(patterns["rejection_discriminative"]["rate"])
            >= config.minimum_rejection_pattern_rate
        ),
        "observer_pattern_rate": (
            float(patterns["observer_role_discriminative"]["rate"])
            >= config.minimum_observer_pattern_rate
        ),
        "precision_noninferior": float(treatment["precision"]) >= float(control["precision"]),
        "minimum_useful_recall": float(treatment["recall"]) >= config.minimum_useful_recall,
        "high_risk_nonincrease": (
            float(treatment["high_risk_false_speak_rate"])
            <= float(control["high_risk_false_speak_rate"])
        ),
        "coverage_not_collapsed": float(treatment["coverage"]) >= config.minimum_treatment_coverage,
    }
    return {"passed": all(checks.values()), "checks": checks}


def _cluster_bootstrap(
    cases: Sequence[ExpandedStudyCase],
    *,
    cluster: str,
    samples: int,
    seed: int,
    confidence_level: float,
) -> dict[str, object]:
    if cluster not in {"group", "session"}:
        raise _error("bootstrap_cluster")
    grouped: dict[object, list[int]] = defaultdict(list)
    for index, item in enumerate(cases):
        key: object = item.group if cluster == "group" else (item.group, item.session)
        grouped[key].append(index)
    clusters = [tuple(grouped[key]) for key in sorted(grouped)]
    if len(clusters) < 2:
        raise _error("bootstrap_clusters")
    decisions = _condition_decisions(cases)
    observations = {name: _observations(cases, decisions[name]) for name in CONDITIONS}
    point_metrics = {
        name: participation_eval.aggregate_binary_metrics(observations[name])
        for name in CONDITIONS
    }
    point = _contrasts(point_metrics)
    sampled = {
        contrast: {metric: [] for metric in DELTA_METRICS}
        for contrast in CONTRASTS
    }
    rng = random.Random(seed)
    for _index in range(samples):
        indices: list[int] = []
        for _cluster_index in range(len(clusters)):
            indices.extend(rng.choice(clusters))
        sample_metrics = {
            name: participation_eval.aggregate_binary_metrics(
                observations[name][index] for index in indices
            )
            for name in CONDITIONS
        }
        sample_contrasts = _contrasts(sample_metrics)
        for contrast in CONTRASTS:
            for metric in DELTA_METRICS:
                sampled[contrast][metric].append(sample_contrasts[contrast][metric])
    intervals: dict[str, object] = {}
    for contrast in CONTRASTS:
        metric_intervals: dict[str, object] = {}
        for metric in DELTA_METRICS:
            lower, upper = _percentile_interval(sampled[contrast][metric], confidence_level)
            metric_intervals[metric] = {
                "point": point[contrast][metric],
                "lower": lower,
                "upper": upper,
            }
        intervals[contrast] = metric_intervals
    return {"cluster_count": len(clusters), "contrast_intervals": intervals}


def _split_summary(cases: Sequence[ExpandedStudyCase]) -> dict[str, object]:
    result: dict[str, object] = {}
    for split in SPLITS:
        selected = tuple(item for item in cases if item.split == split)
        result[split] = {
            "case_count": len(selected),
            "group_count": len({item.group for item in selected}),
            "session_count": len({(item.group, item.session) for item in selected}),
            "decision_counts": dict(sorted(Counter(str(item.gold["decision"]) for item in selected).items())),
            "family_counts": dict(sorted(Counter(item.family for item in selected).items())),
        }
    return result


def _split_result(
    cases: Sequence[ExpandedStudyCase],
    config: ExpandedStudyConfig,
    parity: Mapping[str, bool],
    *,
    include_gate: bool,
) -> dict[str, object]:
    decisions = _condition_decisions(cases)
    metrics = _condition_metrics(cases, decisions)
    patterns = _pattern_summary(cases, decisions)
    result: dict[str, object] = {
        "metrics": metrics,
        "contrasts": _contrasts(metrics),
        "transitions_from_control": _transitions(decisions),
        "factor_patterns": patterns,
        "family_behavior": _family_behavior(cases, decisions),
    }
    if include_gate:
        result["gate"] = _gate(metrics, patterns, parity, config)
    return result


def evaluate_files(dataset_path: str | Path, manifest_path: str | Path) -> dict[str, object]:
    """Evaluate the frozen expanded challenge with aggregate-only output."""
    try:
        manifest_bytes = _safe_file(manifest_path, maximum=MAX_MANIFEST_BYTES, code="manifest_read")
        if hashlib.sha256(manifest_bytes).hexdigest() != AUTHORITATIVE_MANIFEST_SHA256:
            raise _error("manifest_hash_mismatch")
        config, assignments = _validate_manifest(_json_bytes(manifest_bytes, "manifest_json"))
        dataset_bytes = _safe_file(
            dataset_path,
            maximum=participation_eval.MAX_DATASET_BYTES,
            code="dataset_read",
        )
        if hashlib.sha256(dataset_bytes).hexdigest() != AUTHORITATIVE_DATASET_SHA256:
            raise _error("dataset_hash_mismatch")
        cases = _build_cases(_json_bytes(dataset_bytes, "dataset_json"), assignments)
        all_decisions = _condition_decisions(cases)
        parity = _parity_checks(cases, all_decisions)
        train = tuple(item for item in cases if item.split == "train")
        calibration = tuple(item for item in cases if item.split == "calibration")
        test = tuple(item for item in cases if item.split == "test")
        train_result = _split_result(train, config, parity, include_gate=False)
        calibration_result = _split_result(calibration, config, parity, include_gate=True)
        test_result = _split_result(test, config, parity, include_gate=True)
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
            "failures": [f"expanded_study:{exc}"],
        }
    except Exception:
        return {
            "study_schema_version": STUDY_SCHEMA_VERSION,
            "case_count": 0,
            "probability_calibration_available": False,
            "external_calls": 0,
            "failures": ["expanded_study:execution"],
        }
    return {
        "study_schema_version": STUDY_SCHEMA_VERSION,
        "dataset_schema_version": participation_eval.EXPANDED_ROLE_SCHEMA_VERSION,
        "case_count": len(cases),
        "frozen_dataset_sha256": AUTHORITATIVE_DATASET_SHA256,
        "frozen_manifest_sha256": AUTHORITATIVE_MANIFEST_SHA256,
        "fixed_threshold": FIXED_THRESHOLD,
        "conditions": list(CONDITIONS),
        "contrasts": list(CONTRASTS),
        "split_summary": _split_summary(cases),
        "train": train_result,
        "calibration": calibration_result,
        "held_out_test": test_result,
        "parity": parity,
        "cluster_bootstrap": {
            "confidence_level": config.confidence_level,
            "samples": config.bootstrap_samples,
            "method": "paired_expanded_cluster_percentile",
            "group_cluster": group_bootstrap,
            "session_cluster": session_bootstrap,
        },
        "probability_calibration_available": False,
        "external_calls": 0,
        "failures": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate the frozen expanded participation challenge.")
    parser.add_argument(
        "dataset",
        nargs="?",
        default="tests/fixtures/participation_expanded_rejection_challenge.json",
    )
    parser.add_argument(
        "manifest",
        nargs="?",
        default="tests/fixtures/participation_expanded_rejection_assignments.json",
    )
    args = parser.parse_args(argv)
    result = evaluate_files(args.dataset, args.manifest)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    calibration_gate = (result.get("calibration") or {}).get("gate") if type(result.get("calibration")) is dict else None
    test_gate = (result.get("held_out_test") or {}).get("gate") if type(result.get("held_out_test")) is dict else None
    passed = bool(
        result.get("case_count", 0)
        and not result.get("failures")
        and calibration_gate
        and calibration_gate.get("passed")
        and test_gate
        and test_gate.get("passed")
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
