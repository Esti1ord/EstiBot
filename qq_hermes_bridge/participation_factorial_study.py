"""Offline 2x2 factorial attribution study for A5 role and rejection effects."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from . import participation, participation_eval, participation_role_study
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
AUTHORITATIVE_DATASET_SHA256 = participation_role_study.AUTHORITATIVE_DATASET_SHA256
FIXED_THRESHOLD = participation_role_study.FIXED_THRESHOLD
CONDITIONS = (
    "a4_control",
    "a5_role_only",
    "a5_rejection_only",
    "a5_full",
)
CONTRASTS = (
    "role_without_rejection",
    "rejection_without_role",
    "role_given_rejection",
    "rejection_given_role",
    "full_vs_control",
)
CONTRAST_PAIRS = {
    "role_without_rejection": ("a5_role_only", "a4_control"),
    "rejection_without_role": ("a5_rejection_only", "a4_control"),
    "role_given_rejection": ("a5_full", "a5_rejection_only"),
    "rejection_given_role": ("a5_full", "a5_role_only"),
    "full_vs_control": ("a5_full", "a4_control"),
}
DELTA_METRICS = participation_role_study.DELTA_METRICS

_ROOT_FIELDS = frozenset({
    "schema_version",
    "dataset_schema_version",
    "dataset_sha256",
    "fixed_threshold",
    "conditions",
    "contrasts",
    "minimum_test_recall",
    "bootstrap",
    "assignments",
})
_BOOTSTRAP_FIELDS = frozenset({"samples", "seed", "confidence_level"})
_ASSIGNMENT_FIELDS = frozenset({"case_id", "split", "group", "session"})


@dataclass(frozen=True, slots=True)
class FactorialStudyConfig:
    minimum_test_recall: float
    bootstrap_samples: int
    bootstrap_seed: int
    confidence_level: float


@dataclass(frozen=True, slots=True)
class _Condition:
    arm: participation.AblationArm
    social_role_config: participation.SocialRolePolicyConfig


_CONDITION_SPECS = {
    "a4_control": _Condition(
        participation.AblationArm.A4_AGENT_STATE,
        participation.SocialRolePolicyConfig(False, False),
    ),
    "a5_role_only": _Condition(
        participation.AblationArm.A5_SOCIAL_ROLE,
        participation.SocialRolePolicyConfig(True, False),
    ),
    "a5_rejection_only": _Condition(
        participation.AblationArm.A5_SOCIAL_ROLE,
        participation.SocialRolePolicyConfig(False, True),
    ),
    "a5_full": _Condition(
        participation.AblationArm.A5_SOCIAL_ROLE,
        participation.SocialRolePolicyConfig(True, True),
    ),
}


def _validate_manifest(payload: object) -> tuple[FactorialStudyConfig, tuple[Mapping[str, object], ...]]:
    root = _mapping(payload, "manifest_root")
    _fields(root, _ROOT_FIELDS, "manifest_root_fields")
    if root.get("schema_version") != STUDY_SCHEMA_VERSION:
        raise _error("manifest_schema_version")
    if root.get("dataset_schema_version") != participation_eval.ROLE_SCHEMA_VERSION:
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
    minimum_recall = _finite_number(
        root.get("minimum_test_recall"),
        "minimum_test_recall",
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
    if type(assignments_raw) is not list or not assignments_raw:
        raise _error("assignments")
    assignments: list[Mapping[str, object]] = []
    for item in assignments_raw:
        assignment = _mapping(item, "assignment")
        _fields(assignment, _ASSIGNMENT_FIELDS, "assignment_fields")
        assignments.append(assignment)
    return FactorialStudyConfig(minimum_recall, samples, seed, confidence_level), tuple(assignments)


def _build_cases(
    dataset_payload: object,
    assignments: Sequence[Mapping[str, object]],
) -> tuple[participation_role_study.RoleStudyCase, ...]:
    cases = participation_role_study._build_cases(dataset_payload, assignments)
    for split in participation_role_study.SPLITS:
        selected = tuple(item for item in cases if item.split == split)
        if not any(item.candidate.recent_bot_rejection for item in selected):
            raise _error("rejection_coverage")
        roles = {
            participation.build_snapshot(item.candidate).social_role.role
            for item in selected
        }
        if participation.SocialRole.OBSERVER not in roles or len(roles) < 3:
            raise _error("factor_role_coverage")
    return cases


def _condition_decisions(
    cases: Sequence[participation_role_study.RoleStudyCase],
) -> dict[str, tuple[participation.ParticipationDecision, ...]]:
    risk_config = participation.RiskPolicyConfig(threshold=FIXED_THRESHOLD)
    snapshots = tuple(participation.build_snapshot(item.candidate) for item in cases)
    result: dict[str, tuple[participation.ParticipationDecision, ...]] = {}
    for name in CONDITIONS:
        spec = _CONDITION_SPECS[name]
        decisions: list[participation.ParticipationDecision] = []
        for item, snapshot in zip(cases, snapshots, strict=True):
            decisions.append(participation.decide(
                spec.arm,
                item.candidate,
                snapshot=snapshot,
                risk_config=risk_config,
                social_role_config=spec.social_role_config,
            ))
        result[name] = tuple(decisions)
    return result


def _observations(
    cases: Sequence[participation_role_study.RoleStudyCase],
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
    cases: Sequence[participation_role_study.RoleStudyCase],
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


def _decision_signature(value: participation.ParticipationDecision) -> tuple[object, ...]:
    return (
        value.speak,
        value.reason,
        value.helpful_score,
        value.interruption_penalty,
        value.ambiguity_penalty,
        value.cost_penalty,
        value.utility,
        value.threshold,
        value.reply_act,
        value.addressee,
    )


def _parity_checks(
    cases: Sequence[participation_role_study.RoleStudyCase],
    decisions: Mapping[str, Sequence[participation.ParticipationDecision]],
) -> dict[str, bool]:
    risk_config = participation.RiskPolicyConfig(threshold=FIXED_THRESHOLD)
    default_full: list[participation.ParticipationDecision] = []
    disabled_full: list[participation.ParticipationDecision] = []
    for item in cases:
        snapshot = participation.build_snapshot(item.candidate)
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


def _cluster_bootstrap(
    cases: Sequence[participation_role_study.RoleStudyCase],
    *,
    cluster: str,
    samples: int,
    seed: int,
    confidence_level: float,
) -> dict[str, object]:
    grouped: dict[object, list[int]] = defaultdict(list)
    for index, item in enumerate(cases):
        key: object = item.group if cluster == "group" else (item.group, item.session)
        grouped[key].append(index)
    clusters = [tuple(grouped[key]) for key in sorted(grouped)]
    if len(clusters) < 2:
        raise _error("bootstrap_clusters")
    decisions = _condition_decisions(cases)
    observations = {
        name: _observations(cases, decisions[name])
        for name in CONDITIONS
    }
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
        resampled_indices: list[int] = []
        for _cluster_index in range(len(clusters)):
            resampled_indices.extend(rng.choice(clusters))
        sample_metrics = {
            name: participation_eval.aggregate_binary_metrics(
                observations[name][index]
                for index in resampled_indices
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


def _coverage(cases: Sequence[participation_role_study.RoleStudyCase]) -> dict[str, object]:
    roles = participation_role_study._role_distribution(cases)
    return {
        "role_distribution": roles,
        "recent_rejection_count": sum(item.candidate.recent_bot_rejection for item in cases),
    }


def _gate(
    metrics: Mapping[str, Mapping[str, object]],
    parity: Mapping[str, bool],
    minimum_recall: float,
) -> dict[str, object]:
    control = metrics["a4_control"]
    treatment = metrics["a5_full"]
    checks = {
        **dict(parity),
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
    """Run the fixed-threshold role/rejection factorial study."""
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
        development_decisions = _condition_decisions(development)
        test_decisions = _condition_decisions(test)
        development_metrics = _condition_metrics(development, development_decisions)
        test_metrics = _condition_metrics(test, test_decisions)
        parity = _parity_checks(cases, _condition_decisions(cases))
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
            "failures": [f"factorial_study:{exc}"],
        }
    except Exception:
        return {
            "study_schema_version": STUDY_SCHEMA_VERSION,
            "case_count": 0,
            "probability_calibration_available": False,
            "external_calls": 0,
            "failures": ["factorial_study:execution"],
        }
    return {
        "study_schema_version": STUDY_SCHEMA_VERSION,
        "dataset_schema_version": participation_eval.ROLE_SCHEMA_VERSION,
        "case_count": len(cases),
        "fixed_threshold": FIXED_THRESHOLD,
        "conditions": list(CONDITIONS),
        "contrasts": list(CONTRASTS),
        "split_summary": participation_role_study._split_summary(cases),
        "development": {
            "metrics": development_metrics,
            "contrasts": _contrasts(development_metrics),
            "transitions_from_control": _transitions(development_decisions),
            "factor_coverage": _coverage(development),
        },
        "held_out_test": {
            "metrics": test_metrics,
            "contrasts": _contrasts(test_metrics),
            "transitions_from_control": _transitions(test_decisions),
            "factor_coverage": _coverage(test),
            "gate": _gate(test_metrics, parity, config.minimum_test_recall),
        },
        "parity": parity,
        "cluster_bootstrap": {
            "confidence_level": config.confidence_level,
            "samples": config.bootstrap_samples,
            "method": "paired_factorial_cluster_percentile",
            "group_cluster": group_bootstrap,
            "session_cluster": session_bootstrap,
        },
        "probability_calibration_available": False,
        "external_calls": 0,
        "failures": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the offline A5 role/rejection factorial study.")
    parser.add_argument(
        "dataset",
        nargs="?",
        default="tests/fixtures/participation_social_role_challenge.json",
    )
    parser.add_argument(
        "manifest",
        nargs="?",
        default="tests/fixtures/participation_social_role_factorial_assignments.json",
    )
    args = parser.parse_args(argv)
    result = evaluate_files(args.dataset, args.manifest)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    gate = (result.get("held_out_test") or {}).get("gate") if type(result.get("held_out_test")) is dict else None
    return 0 if result.get("case_count", 0) and not result.get("failures") and gate and gate.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
