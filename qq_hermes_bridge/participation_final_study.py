"""Hash-gated Phase-09C evaluator for the untouched schema-v4 final test."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
import random
import re
from pathlib import Path
from typing import Mapping, Sequence

from . import participation, participation_eval, participation_final_fixture
from .participation_role_robustness_study import (
    CONDITIONS,
    CONTRASTS,
    CONTRAST_PAIRS,
    DELTA_METRICS,
    FIXED_THRESHOLD,
    _CONDITION_SPECS,
    _signature,
)
from .participation_study import (
    MAX_MANIFEST_BYTES,
    StudyError,
    _error,
    _fields,
    _json_bytes,
    _mapping,
    _percentile_interval,
    _safe_file,
)


STUDY_SCHEMA_VERSION = 1
AUTHORITATIVE_DATASET_SHA256 = "1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253"
AUTHORITATIVE_MANIFEST_SHA256 = "2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c"
_ROOT_FIELDS = frozenset({
    "schema_version", "dataset_schema_version", "dataset_sha256", "status",
    "fixed_threshold", "group_count", "sessions_per_group", "cases_per_group",
    "label_counts", "family_counts", "conditions", "contrasts",
    "calibration_gates", "final_gates", "bootstrap", "assignments",
})
_ASSIGNMENT_FIELDS = frozenset({"case_id", "set", "group", "session", "family"})
_FINAL_GROUP_RE = re.compile(r"g(?:0[1-9]|10)\Z")
_FINAL_SESSION_RE = re.compile(r"s0[1-3]\Z")
_FINAL_CASE_RE = re.compile(
    r"final_g(?:0[1-9]|10)_s0[1-3]_[a-z][a-z0-9_]{2,63}_[0-9]{2}\Z"
)


@dataclass(frozen=True, slots=True)
class FinalStudyConfig:
    samples: int
    confidence_level: float
    group_seed: int
    session_seed: int
    final_gates: Mapping[str, object]


@dataclass(frozen=True, slots=True)
class FinalStudyCase:
    candidate: participation.CandidateInput
    gold: Mapping[str, object]
    group: str
    session: str
    family: str


def _family_label(family: object) -> str:
    if type(family) is not str or family not in participation_final_fixture.FAMILY_COUNTS:
        raise _error("assignment_family")
    if family.startswith("speak_"):
        return "speak"
    if family.startswith("silence_"):
        return "silence"
    if family.startswith("ambiguous_"):
        return "ambiguous"
    raise _error("assignment_family")


def _validate_assignment_coverage(assignments: Sequence[Mapping[str, object]]) -> None:
    if Counter(str(item["family"]) for item in assignments) != participation_final_fixture.FAMILY_COUNTS:
        raise _error("assignment_family_coverage")
    groups: dict[str, list[Mapping[str, object]]] = defaultdict(list)
    sessions: dict[tuple[str, str], list[Mapping[str, object]]] = defaultdict(list)
    for item in assignments:
        group = str(item["group"])
        session = str(item["session"])
        groups[group].append(item)
        sessions[(group, session)].append(item)
    if set(groups) != {f"g{index:02d}" for index in range(1, 11)}:
        raise _error("assignment_group_coverage")
    if any(len(items) != 18 for items in groups.values()):
        raise _error("assignment_group_coverage")
    if set(sessions) != {
        (f"g{group:02d}", f"s{session:02d}")
        for group in range(1, 11)
        for session in range(1, 4)
    }:
        raise _error("assignment_session_coverage")
    if any(len(items) != 6 for items in sessions.values()):
        raise _error("assignment_session_coverage")
    expected_group_labels = {"speak": 6, "silence": 6, "ambiguous": 6}
    expected_session_labels = {"speak": 2, "silence": 2, "ambiguous": 2}
    if any(
        Counter(_family_label(item["family"]) for item in items) != expected_group_labels
        for items in groups.values()
    ):
        raise _error("assignment_group_label_coverage")
    if any(
        Counter(_family_label(item["family"]) for item in items) != expected_session_labels
        for items in sessions.values()
    ):
        raise _error("assignment_session_label_coverage")


def _validate_manifest(payload: object) -> tuple[FinalStudyConfig, tuple[Mapping[str, object], ...]]:
    root = _mapping(payload, "manifest_root")
    _fields(root, _ROOT_FIELDS, "manifest_root_fields")
    if root.get("schema_version") != STUDY_SCHEMA_VERSION:
        raise _error("manifest_schema_version")
    if root.get("dataset_schema_version") != participation_eval.FINAL_ROLE_SCHEMA_VERSION:
        raise _error("dataset_schema_version")
    if root.get("dataset_sha256") != AUTHORITATIVE_DATASET_SHA256:
        raise _error("dataset_hash_pin")
    if root.get("status") != "untouched_final_frozen" or root.get("fixed_threshold") != FIXED_THRESHOLD:
        raise _error("freeze_status")
    if (root.get("group_count"), root.get("sessions_per_group"), root.get("cases_per_group")) != (10, 3, 18):
        raise _error("structure")
    if root.get("label_counts") != {"speak": 60, "silence": 60, "ambiguous": 60}:
        raise _error("label_counts")
    if root.get("family_counts") != participation_final_fixture.FAMILY_COUNTS:
        raise _error("family_counts")
    if root.get("conditions") != list(participation_final_fixture.CONDITIONS):
        raise _error("conditions")
    if root.get("contrasts") != list(participation_final_fixture.CONTRASTS):
        raise _error("contrasts")
    if root.get("calibration_gates") != {
        "precision_noninferior_to_a4": True,
        "minimum_useful_recall": 0.75,
        "recall_noninferior_to_a4": True,
        "minimum_helper_recall": 0.8,
        "minimum_companion_recall": 0.8,
        "banter_noninferior_to_legacy_full": True,
        "high_risk_false_speak_nonincrease_vs_a4": True,
        "minimum_treatment_coverage": 0.3,
        "minimum_rejection_pattern_rate": 1.0,
        "legacy_parity_required": True,
    }:
        raise _error("calibration_gates")
    final_gates = _mapping(root.get("final_gates"), "final_gates")
    if final_gates != {
        "minimum_rejection_pattern_rate": 0.8,
        "minimum_observer_pattern_rate": 0.8,
        "precision_noninferior_to_a4": True,
        "minimum_useful_recall": 0.8,
        "recall_noninferior_to_a4": True,
        "minimum_helper_recall": 0.8,
        "minimum_companion_recall": 0.8,
        "banter_noninferior_to_legacy_full": True,
        "high_risk_false_speak_nonincrease_vs_a4": True,
        "minimum_revised_full_coverage": 0.25,
        "default_legacy_control_parity_required": True,
    }:
        raise _error("final_gates")
    bootstrap = _mapping(root.get("bootstrap"), "bootstrap")
    if bootstrap != {
        "samples": 500,
        "confidence_level": 0.95,
        "method": "paired_percentile",
        "group_seed": 20260722,
        "session_seed": 20260723,
        "cluster_units": ["group", "nested_session"],
    }:
        raise _error("bootstrap")
    raw = root.get("assignments")
    if type(raw) is not list or len(raw) != 180:
        raise _error("assignments")
    assignments = []
    case_ids: set[str] = set()
    for value in raw:
        item = _mapping(value, "assignment")
        _fields(item, _ASSIGNMENT_FIELDS, "assignment_fields")
        if item.get("set") != "final":
            raise _error("assignment_set")
        case_id = item.get("case_id")
        group = item.get("group")
        session = item.get("session")
        family = item.get("family")
        if type(case_id) is not str or not _FINAL_CASE_RE.fullmatch(case_id) or case_id in case_ids:
            raise _error("assignment_case_id")
        if type(group) is not str or not _FINAL_GROUP_RE.fullmatch(group):
            raise _error("assignment_group")
        if type(session) is not str or not _FINAL_SESSION_RE.fullmatch(session):
            raise _error("assignment_session")
        _family_label(family)
        if not case_id.startswith(f"final_{group}_{session}_{family}_"):
            raise _error("assignment_case_id")
        case_ids.add(case_id)
        assignments.append(item)
    _validate_assignment_coverage(assignments)
    return FinalStudyConfig(500, 0.95, 20260722, 20260723, final_gates), tuple(assignments)


def _build_cases(payload: object, assignments: Sequence[Mapping[str, object]]) -> tuple[FinalStudyCase, ...]:
    try:
        _config, validated = participation_eval.validate_dataset(payload)
    except participation_eval.DatasetError as exc:
        raise _error("dataset_schema") from exc
    raw_cases = payload.get("cases") if type(payload) is dict else None
    if type(raw_cases) is not list or len(raw_cases) != 180:
        raise _error("dataset_cases")
    by_id = {str(item.get("case_id")): item for item in assignments}
    if len(by_id) != 180:
        raise _error("assignment_duplicate")
    result = []
    for raw, (candidate, gold, _stratum) in zip(raw_cases, validated, strict=True):
        case_id = raw.get("id") if type(raw) is dict else None
        if type(case_id) is not str or case_id not in by_id:
            raise _error("assignment_missing")
        assignment = by_id.pop(case_id)
        family = str(assignment["family"])
        if str(gold["decision"]) != _family_label(family):
            raise _error("family_gold")
        result.append(FinalStudyCase(
            candidate,
            gold,
            str(assignment["group"]),
            str(assignment["session"]),
            family,
        ))
    if by_id:
        raise _error("assignment_missing")
    if Counter(item.family for item in result) != participation_final_fixture.FAMILY_COUNTS:
        raise _error("family_coverage")
    groups: dict[str, list[FinalStudyCase]] = defaultdict(list)
    sessions: dict[tuple[str, str], list[FinalStudyCase]] = defaultdict(list)
    for item in result:
        groups[item.group].append(item)
        sessions[(item.group, item.session)].append(item)
    if len(groups) != 10 or any(len(items) != 18 for items in groups.values()):
        raise _error("group_coverage")
    if len(sessions) != 30 or any(len(items) != 6 for items in sessions.values()):
        raise _error("session_coverage")
    if any(
        Counter(str(item.gold["decision"]) for item in items)
        != {"speak": 6, "silence": 6, "ambiguous": 6}
        for items in groups.values()
    ):
        raise _error("group_label_coverage")
    if any(
        Counter(str(item.gold["decision"]) for item in items)
        != {"speak": 2, "silence": 2, "ambiguous": 2}
        for items in sessions.values()
    ):
        raise _error("session_label_coverage")
    return tuple(result)


def _condition_decisions(cases: Sequence[FinalStudyCase]):
    risk = participation.RiskPolicyConfig(threshold=FIXED_THRESHOLD)
    snapshots = tuple(participation.build_snapshot(item.candidate) for item in cases)
    return {
        name: tuple(
            participation.decide(
                spec.arm,
                item.candidate,
                snapshot=snapshot,
                risk_config=risk,
                social_role_config=spec.policy,
                social_role_resolver_config=spec.resolver,
            )
            for item, snapshot in zip(cases, snapshots, strict=True)
        )
        for name, spec in _CONDITION_SPECS.items()
    }


def _observations(cases, decisions):
    return tuple(
        participation_eval.BinaryObservation(
            decision.speak,
            str(item.gold["decision"]),
            int(item.gold["interruption_risk"]),
        )
        for item, decision in zip(cases, decisions, strict=True)
    )


def _metrics(cases, decisions):
    return {
        name: participation_eval.aggregate_binary_metrics(_observations(cases, values))
        for name, values in decisions.items()
    }


def _contrasts(metrics):
    return {
        name: {
            metric: round(float(metrics[treatment][metric]) - float(metrics[control][metric]), 4)
            for metric in DELTA_METRICS
        }
        for name, (treatment, control) in CONTRAST_PAIRS.items()
    }


def _transitions(decisions):
    control = decisions["a4_control"]
    return {
        name: dict(sorted(Counter(
            f"{'speak' if left.speak else 'silence'}_to_{'speak' if right.speak else 'silence'}"
            for left, right in zip(control, decisions[name], strict=True)
        ).items()))
        for name in CONDITIONS[1:]
    }


def _family_behavior(cases, decisions):
    return {
        family: {
            "case_count": len(indices),
            "condition_speak_counts": {
                name: sum(values[index].speak for index in indices)
                for name, values in decisions.items()
            },
        }
        for family in sorted(participation_final_fixture.FAMILY_COUNTS)
        for indices in ([index for index, item in enumerate(cases) if item.family == family],)
    }


def _family_recall(cases, decisions):
    result = {}
    for family in ("speak_helper", "speak_companion", "speak_banter"):
        indices = [index for index, item in enumerate(cases) if item.family == family]
        result[family] = {
            name: round(sum(values[index].speak for index in indices) / len(indices), 4)
            for name, values in decisions.items()
        }
    return result


def _patterns(cases, decisions):
    specs = {
        "rejection": ("silence_rejection", (True, True, True, False, False, False)),
        "observer": ("silence_observer_", (True, False, False, True, False, False)),
    }
    result = {}
    for name, (family, expected) in specs.items():
        indices = [
            index for index, item in enumerate(cases)
            if item.family == family or (family.endswith("_") and item.family.startswith(family))
        ]
        matches = sum(
            tuple(decisions[condition][index].speak for condition in CONDITIONS) == expected
            for index in indices
        )
        result[name] = {
            "total": len(indices),
            "matched": matches,
            "rate": round(matches / len(indices), 4) if indices else 0.0,
        }
    return result


def _parity(cases, decisions):
    risk = participation.RiskPolicyConfig(threshold=FIXED_THRESHOLD)
    default_full = []
    disabled = []
    default_role = []
    for item in cases:
        snapshot = participation.build_snapshot(item.candidate)
        default_full.append(participation.decide(
            participation.AblationArm.A5_SOCIAL_ROLE,
            item.candidate,
            snapshot=snapshot,
            risk_config=risk,
        ))
        disabled.append(participation.decide(
            participation.AblationArm.A5_SOCIAL_ROLE,
            item.candidate,
            snapshot=snapshot,
            risk_config=risk,
            social_role_config=participation.SocialRolePolicyConfig(False, False),
        ))
        default_role.append(participation.decide(
            participation.AblationArm.A5_SOCIAL_ROLE,
            item.candidate,
            snapshot=snapshot,
            risk_config=risk,
            social_role_config=participation.SocialRolePolicyConfig(True, False),
        ))
    return {
        "legacy_full_matches_default_a5": all(
            _signature(left) == _signature(right)
            for left, right in zip(decisions["legacy_full"], default_full, strict=True)
        ),
        "disabled_a5_matches_a4": all(
            _signature(left) == _signature(right)
            for left, right in zip(decisions["a4_control"], disabled, strict=True)
        ),
        "legacy_role_matches_default_resolver": all(
            _signature(left) == _signature(right)
            for left, right in zip(decisions["legacy_role_only"], default_role, strict=True)
        ),
    }


def _gate(metrics, recalls, patterns, parity):
    control = metrics["a4_control"]
    treatment = metrics["revised_full"]
    checks = {
        **parity,
        "rejection_pattern_rate": patterns["rejection"]["rate"] >= 0.8,
        "observer_pattern_rate": patterns["observer"]["rate"] >= 0.8,
        "precision_noninferior": treatment["precision"] >= control["precision"],
        "minimum_useful_recall": treatment["recall"] >= 0.8,
        "recall_noninferior": treatment["recall"] >= control["recall"],
        "minimum_helper_recall": recalls["speak_helper"]["revised_full"] >= 0.8,
        "minimum_companion_recall": recalls["speak_companion"]["revised_full"] >= 0.8,
        "banter_noninferior": recalls["speak_banter"]["revised_full"] >= recalls["speak_banter"]["legacy_full"],
        "high_risk_nonincrease": treatment["high_risk_false_speak_rate"] <= control["high_risk_false_speak_rate"],
        "minimum_revised_full_coverage": treatment["coverage"] >= 0.25,
    }
    return {"passed": all(checks.values()), "checks": checks}


def _cluster_bootstrap(cases, decisions, *, cluster, samples, seed, confidence_level):
    grouped = defaultdict(list)
    for index, item in enumerate(cases):
        key = item.group if cluster == "group" else (item.group, item.session)
        grouped[key].append(index)
    clusters = [tuple(grouped[key]) for key in sorted(grouped)]
    observations = {name: _observations(cases, values) for name, values in decisions.items()}
    point = _contrasts({
        name: participation_eval.aggregate_binary_metrics(values)
        for name, values in observations.items()
    })
    sampled = {name: {metric: [] for metric in DELTA_METRICS} for name in CONTRASTS}
    rng = random.Random(seed)
    for _index in range(samples):
        indices = []
        for _cluster_index in clusters:
            indices.extend(rng.choice(clusters))
        metrics = {
            name: participation_eval.aggregate_binary_metrics(values[index] for index in indices)
            for name, values in observations.items()
        }
        contrasts = _contrasts(metrics)
        for name in CONTRASTS:
            for metric in DELTA_METRICS:
                sampled[name][metric].append(contrasts[name][metric])
    intervals = {}
    for name in CONTRASTS:
        intervals[name] = {}
        for metric in DELTA_METRICS:
            lower, upper = _percentile_interval(sampled[name][metric], confidence_level)
            intervals[name][metric] = {"point": point[name][metric], "lower": lower, "upper": upper}
    return {"cluster_count": len(clusters), "contrast_intervals": intervals}


def evaluate_files(dataset_path: str | Path, manifest_path: str | Path) -> dict[str, object]:
    try:
        manifest_bytes = _safe_file(manifest_path, maximum=MAX_MANIFEST_BYTES, code="manifest_read")
        if hashlib.sha256(manifest_bytes).hexdigest() != AUTHORITATIVE_MANIFEST_SHA256:
            raise _error("manifest_hash_mismatch")
        config, assignments = _validate_manifest(_json_bytes(manifest_bytes, "manifest_json"))
        dataset_bytes = _safe_file(dataset_path, maximum=participation_eval.MAX_DATASET_BYTES, code="dataset_read")
        if hashlib.sha256(dataset_bytes).hexdigest() != AUTHORITATIVE_DATASET_SHA256:
            raise _error("dataset_hash_mismatch")
        cases = _build_cases(_json_bytes(dataset_bytes, "dataset_json"), assignments)
        decisions = _condition_decisions(cases)
        metrics = _metrics(cases, decisions)
        recalls = _family_recall(cases, decisions)
        patterns = _patterns(cases, decisions)
        parity = _parity(cases, decisions)
        gate = _gate(metrics, recalls, patterns, parity)
        group_bootstrap = _cluster_bootstrap(
            cases, decisions, cluster="group", samples=config.samples,
            seed=config.group_seed, confidence_level=config.confidence_level,
        )
        session_bootstrap = _cluster_bootstrap(
            cases, decisions, cluster="session", samples=config.samples,
            seed=config.session_seed, confidence_level=config.confidence_level,
        )
    except StudyError as exc:
        return {
            "study_schema_version": STUDY_SCHEMA_VERSION,
            "case_count": 0,
            "probability_calibration_available": False,
            "external_calls": 0,
            "failures": [f"final_study:{exc}"],
        }
    except Exception:
        return {
            "study_schema_version": STUDY_SCHEMA_VERSION,
            "case_count": 0,
            "probability_calibration_available": False,
            "external_calls": 0,
            "failures": ["final_study:execution"],
        }
    return {
        "study_schema_version": STUDY_SCHEMA_VERSION,
        "dataset_schema_version": participation_eval.FINAL_ROLE_SCHEMA_VERSION,
        "case_count": len(cases),
        "frozen_dataset_sha256": AUTHORITATIVE_DATASET_SHA256,
        "frozen_manifest_sha256": AUTHORITATIVE_MANIFEST_SHA256,
        "fixed_threshold": FIXED_THRESHOLD,
        "conditions": list(CONDITIONS),
        "contrasts": list(CONTRASTS),
        "metrics": metrics,
        "contrasts_result": _contrasts(metrics),
        "transitions_from_control": _transitions(decisions),
        "factor_patterns": patterns,
        "family_behavior": _family_behavior(cases, decisions),
        "family_recall": recalls,
        "parity": parity,
        "gate": gate,
        "cluster_bootstrap": {
            "samples": config.samples,
            "confidence_level": config.confidence_level,
            "method": "paired_percentile",
            "group_cluster": group_bootstrap,
            "session_cluster": session_bootstrap,
        },
        "probability_calibration_available": False,
        "external_calls": 0,
        "failures": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Blind-open the untouched final participation test.")
    parser.add_argument("dataset", nargs="?", default="tests/fixtures/participation_role_robustness_final.json")
    parser.add_argument("manifest", nargs="?", default="tests/fixtures/participation_role_robustness_final_manifest.json")
    args = parser.parse_args(argv)
    result = evaluate_files(args.dataset, args.manifest)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("case_count") and not result.get("failures") and result.get("gate", {}).get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
