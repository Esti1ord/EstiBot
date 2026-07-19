"""Train/calibration-only Phase-09B role-robustness study."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Mapping, Sequence

from . import participation, participation_eval, participation_expanded_fixture
from .participation_study import (
    MAX_MANIFEST_BYTES,
    StudyError,
    _error,
    _fields,
    _json_bytes,
    _mapping,
    _safe_file,
)


STUDY_SCHEMA_VERSION = 1
AUTHORITATIVE_DATASET_SHA256 = "8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7"
SOURCE_MANIFEST_SHA256 = "8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29"
AUTHORITATIVE_MANIFEST_SHA256 = "ec22c4a64ac38f7efa789cbc5554e8fbc852745b895723fd03c670fdca7221ef"
FIXED_THRESHOLD = 16
SPLITS = ("train", "calibration")
EXCLUDED_SPLIT = "test"
CONDITIONS = (
    "a4_control",
    "legacy_role_only",
    "revised_role_only",
    "rejection_only",
    "legacy_full",
    "revised_full",
)
CONTRASTS = (
    "revised_vs_legacy_role",
    "revised_vs_legacy_full",
    "rejection_only_vs_control",
    "revised_full_vs_control",
)
CONTRAST_PAIRS = {
    "revised_vs_legacy_role": ("revised_role_only", "legacy_role_only"),
    "revised_vs_legacy_full": ("revised_full", "legacy_full"),
    "rejection_only_vs_control": ("rejection_only", "a4_control"),
    "revised_full_vs_control": ("revised_full", "a4_control"),
}
DELTA_METRICS = (
    "precision",
    "recall",
    "coverage",
    "high_risk_false_speak_rate",
)
CALIBRATION_GATES = {
    "minimum_useful_recall": 0.75,
    "minimum_helper_recall": 0.8,
    "minimum_companion_recall": 0.8,
    "minimum_treatment_coverage": 0.3,
    "minimum_rejection_pattern_rate": 1.0,
}
_ROOT_FIELDS = frozenset({
    "schema_version",
    "dataset_schema_version",
    "dataset_sha256",
    "source_manifest_sha256",
    "fixed_threshold",
    "splits",
    "excluded_split",
    "conditions",
    "contrasts",
    "family_counts_per_split",
    "calibration_gates",
    "assignments",
})
_ASSIGNMENT_FIELDS = frozenset({"case_id", "split", "group", "session", "family"})


@dataclass(frozen=True, slots=True)
class DevelopmentCase:
    candidate: participation.CandidateInput
    gold: Mapping[str, object]
    split: str
    group: str
    session: str
    family: str


@dataclass(frozen=True, slots=True)
class _Condition:
    arm: participation.AblationArm
    policy: participation.SocialRolePolicyConfig
    resolver: participation.SocialRoleResolverConfig


_LEGACY_RESOLVER = participation.SocialRoleResolverConfig()
_REVISED_RESOLVER = participation.SocialRoleResolverConfig(implicit_public_floor=True)
_CONDITION_SPECS = {
    "a4_control": _Condition(
        participation.AblationArm.A4_AGENT_STATE,
        participation.SocialRolePolicyConfig(False, False),
        _LEGACY_RESOLVER,
    ),
    "legacy_role_only": _Condition(
        participation.AblationArm.A5_SOCIAL_ROLE,
        participation.SocialRolePolicyConfig(True, False),
        _LEGACY_RESOLVER,
    ),
    "revised_role_only": _Condition(
        participation.AblationArm.A5_SOCIAL_ROLE,
        participation.SocialRolePolicyConfig(True, False),
        _REVISED_RESOLVER,
    ),
    "rejection_only": _Condition(
        participation.AblationArm.A5_SOCIAL_ROLE,
        participation.SocialRolePolicyConfig(False, True),
        _LEGACY_RESOLVER,
    ),
    "legacy_full": _Condition(
        participation.AblationArm.A5_SOCIAL_ROLE,
        participation.SocialRolePolicyConfig(True, True),
        _LEGACY_RESOLVER,
    ),
    "revised_full": _Condition(
        participation.AblationArm.A5_SOCIAL_ROLE,
        participation.SocialRolePolicyConfig(True, True),
        _REVISED_RESOLVER,
    ),
}


def _development_assignments() -> list[dict[str, str]]:
    assignments: list[dict[str, str]] = []
    for split_index, split in enumerate(SPLITS):
        sequence = 0
        group_base = split_index * 5 + 1
        for family, count in participation_expanded_fixture.FAMILY_COUNTS.items():
            for ordinal in range(count):
                group = group_base + sequence % 5
                within_group = sequence // 5
                session = within_group // 6 + 1
                assignments.append({
                    "case_id": f"expanded_{split}_{family}_{ordinal + 1:02d}",
                    "split": split,
                    "group": f"g{group}",
                    "session": f"s{session}",
                    "family": family,
                })
                sequence += 1
        if sequence != 90:
            raise RuntimeError("invalid development assignment count")
    return assignments


def render_manifest() -> bytes:
    payload = {
        "schema_version": STUDY_SCHEMA_VERSION,
        "dataset_schema_version": participation_eval.EXPANDED_ROLE_SCHEMA_VERSION,
        "dataset_sha256": AUTHORITATIVE_DATASET_SHA256,
        "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
        "fixed_threshold": FIXED_THRESHOLD,
        "splits": list(SPLITS),
        "excluded_split": EXCLUDED_SPLIT,
        "conditions": list(CONDITIONS),
        "contrasts": list(CONTRASTS),
        "family_counts_per_split": dict(participation_expanded_fixture.FAMILY_COUNTS),
        "calibration_gates": dict(CALIBRATION_GATES),
        "assignments": _development_assignments(),
    }
    return (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _validate_development_assignment(value: object) -> Mapping[str, object]:
    assignment = _mapping(value, "assignment")
    _fields(assignment, _ASSIGNMENT_FIELDS, "assignment_fields")
    split = assignment.get("split")
    if split == EXCLUDED_SPLIT:
        raise _error("held_out_assignment")
    if split not in SPLITS:
        raise _error("assignment_split")
    return assignment


def _validate_manifest(payload: object) -> tuple[Mapping[str, object], ...]:
    root = _mapping(payload, "manifest_root")
    _fields(root, _ROOT_FIELDS, "manifest_root_fields")
    if root.get("schema_version") != STUDY_SCHEMA_VERSION:
        raise _error("manifest_schema_version")
    if root.get("dataset_schema_version") != participation_eval.EXPANDED_ROLE_SCHEMA_VERSION:
        raise _error("dataset_schema_version")
    if root.get("dataset_sha256") != AUTHORITATIVE_DATASET_SHA256:
        raise _error("dataset_hash_pin")
    if root.get("source_manifest_sha256") != SOURCE_MANIFEST_SHA256:
        raise _error("source_manifest_hash_pin")
    if root.get("fixed_threshold") != FIXED_THRESHOLD:
        raise _error("fixed_threshold")
    if root.get("splits") != list(SPLITS) or root.get("excluded_split") != EXCLUDED_SPLIT:
        raise _error("splits")
    if root.get("conditions") != list(CONDITIONS):
        raise _error("conditions")
    if root.get("contrasts") != list(CONTRASTS):
        raise _error("contrasts")
    if root.get("family_counts_per_split") != participation_expanded_fixture.FAMILY_COUNTS:
        raise _error("family_counts")
    if root.get("calibration_gates") != CALIBRATION_GATES:
        raise _error("calibration_gates")
    raw = root.get("assignments")
    if type(raw) is not list or len(raw) != 180:
        raise _error("assignments")
    assignments = tuple(_validate_development_assignment(item) for item in raw)
    if [dict(item) for item in assignments] != _development_assignments():
        raise _error("assignments")
    return assignments


def _skip_space(value: bytes, position: int) -> int:
    while position < len(value) and value[position] in b" \t\r\n,":
        position += 1
    return position


def _object_end(value: bytes, start: int) -> int:
    if start >= len(value) or value[start] != ord("{"):
        raise _error("dataset_prefix")
    depth = 0
    quoted = escaped = False
    for position in range(start, len(value)):
        char = value[position]
        if quoted:
            if escaped:
                escaped = False
            elif char == ord("\\"):
                escaped = True
            elif char == ord('"'):
                quoted = False
            continue
        if char == ord('"'):
            quoted = True
        elif char == ord("{"):
            depth += 1
        elif char == ord("}"):
            depth -= 1
            if depth == 0:
                return position + 1
    raise _error("dataset_prefix")


def _development_payload(dataset_bytes: bytes) -> object:
    marker = b'"cases": ['
    marker_start = dataset_bytes.find(marker)
    if marker_start < 0:
        raise _error("dataset_prefix")
    try:
        root = json.loads(dataset_bytes[:marker_start] + b'"cases": []\n}\n')
    except Exception as exc:
        raise _error("dataset_json") from exc
    position = marker_start + len(marker)
    cases: list[object] = []
    for _index in range(180):
        position = _skip_space(dataset_bytes, position)
        end = _object_end(dataset_bytes, position)
        try:
            cases.append(json.loads(dataset_bytes[position:end]))
        except Exception as exc:
            raise _error("dataset_json") from exc
        position = end
    position = _skip_space(dataset_bytes, position)
    if position >= len(dataset_bytes) or dataset_bytes[position] != ord("{"):
        raise _error("held_out_boundary")
    root["cases"] = cases
    return root


def _build_cases(
    dataset_bytes: bytes,
    assignments: Sequence[Mapping[str, object]],
) -> tuple[DevelopmentCase, ...]:
    payload = _development_payload(dataset_bytes)
    try:
        _config, validated = participation_eval.validate_expanded_development_payload(payload)
    except participation_eval.DatasetError as exc:
        raise _error("dataset_schema") from exc
    raw_cases = payload.get("cases") if type(payload) is dict else None
    if type(raw_cases) is not list or len(raw_cases) != len(validated):
        raise _error("dataset_cases")
    by_id = {str(item["case_id"]): item for item in assignments}
    cases: list[DevelopmentCase] = []
    for raw, (candidate, gold, _stratum) in zip(raw_cases, validated, strict=True):
        case_id = raw.get("id") if type(raw) is dict else None
        if type(case_id) is not str or case_id not in by_id:
            raise _error("assignment_missing")
        assignment = by_id.pop(case_id)
        split = str(assignment["split"])
        if split == EXCLUDED_SPLIT:
            raise _error("held_out_candidate")
        cases.append(DevelopmentCase(
            candidate,
            gold,
            split,
            str(assignment["group"]),
            str(assignment["session"]),
            str(assignment["family"]),
        ))
    if by_id:
        raise _error("assignment_missing")
    for split in SPLITS:
        selected = tuple(item for item in cases if item.split == split)
        if len(selected) != 90:
            raise _error("split_coverage")
        if Counter(item.family for item in selected) != participation_expanded_fixture.FAMILY_COUNTS:
            raise _error("family_coverage")
        if len({item.group for item in selected}) != 5:
            raise _error("group_coverage")
        if len({(item.group, item.session) for item in selected}) != 15:
            raise _error("session_coverage")
    return tuple(cases)


def _condition_decisions(
    cases: Sequence[DevelopmentCase],
) -> dict[str, tuple[participation.ParticipationDecision, ...]]:
    if any(item.split not in SPLITS for item in cases):
        raise _error("held_out_candidate")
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


def _observations(cases: Sequence[DevelopmentCase], decisions: Sequence[participation.ParticipationDecision]):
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
    result = {}
    for name, (treatment_name, control_name) in CONTRAST_PAIRS.items():
        treatment = metrics[treatment_name]
        control = metrics[control_name]
        result[name] = {
            metric: round(float(treatment[metric]) - float(control[metric]), 4)
            for metric in DELTA_METRICS
        }
    return result


def _transitions(decisions):
    control = decisions["a4_control"]
    result = {}
    for name in CONDITIONS[1:]:
        counts = Counter(
            f"{'speak' if left.speak else 'silence'}_to_{'speak' if right.speak else 'silence'}"
            for left, right in zip(control, decisions[name], strict=True)
        )
        result[name] = dict(sorted(counts.items()))
    return result


def _family_behavior(cases, decisions):
    result = {}
    for family in sorted(participation_expanded_fixture.FAMILY_COUNTS):
        indices = [index for index, item in enumerate(cases) if item.family == family]
        result[family] = {
            "case_count": len(indices),
            "condition_speak_counts": {
                name: sum(values[index].speak for index in indices)
                for name, values in decisions.items()
            },
        }
    return result


def _family_recall(cases, decisions):
    result = {}
    for family in ("speak_helper", "speak_companion", "speak_banter"):
        indices = [index for index, item in enumerate(cases) if item.family == family]
        result[family] = {
            name: round(sum(values[index].speak for index in indices) / len(indices), 4)
            for name, values in decisions.items()
        }
    return result


def _rejection_pattern(cases, decisions):
    indices = [index for index, item in enumerate(cases) if item.family == "silence_rejection"]
    matches = 0
    expected = (True, True, True, False, False, False)
    for index in indices:
        matches += int(tuple(decisions[name][index].speak for name in CONDITIONS) == expected)
    return {
        "total": len(indices),
        "matched": matches,
        "rate": round(matches / len(indices), 4) if indices else 0.0,
    }


def _signature(value):
    return (
        value.speak, value.reason, value.helpful_score, value.interruption_penalty,
        value.ambiguity_penalty, value.cost_penalty, value.utility, value.threshold,
        value.reply_act, value.addressee,
    )


def _parity(cases, decisions):
    risk = participation.RiskPolicyConfig(threshold=FIXED_THRESHOLD)
    default_full = []
    disabled = []
    legacy_role = []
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
        legacy_role.append(participation.decide(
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
        "legacy_role_matches_default_resolver": all(
            _signature(left) == _signature(right)
            for left, right in zip(decisions["legacy_role_only"], legacy_role, strict=True)
        ),
        "disabled_a5_matches_a4": all(
            _signature(left) == _signature(right)
            for left, right in zip(decisions["a4_control"], disabled, strict=True)
        ),
        "schema_v1_v2_v3_arms_stable": all(
            participation_eval.SCHEMA_ARMS[key]
            == tuple(item.value for item in participation.AblationArm)
            for key in (
                participation_eval.ROLE_SCHEMA_VERSION,
                participation_eval.EXPANDED_ROLE_SCHEMA_VERSION,
            )
        ) and participation.AblationArm.A5_SOCIAL_ROLE.value not in participation_eval.SCHEMA_ARMS[1],
        "expanded_hash_pins_stable": (
            AUTHORITATIVE_DATASET_SHA256
            == "8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7"
            and SOURCE_MANIFEST_SHA256
            == "8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29"
        ),
    }


def _gate(metrics, family_recall, rejection_pattern, parity):
    control = metrics["a4_control"]
    treatment = metrics["revised_full"]
    checks = {
        **parity,
        "precision_noninferior": float(treatment["precision"]) >= float(control["precision"]),
        "minimum_useful_recall": float(treatment["recall"]) >= 0.75,
        "recall_noninferior": float(treatment["recall"]) >= float(control["recall"]),
        "minimum_helper_recall": family_recall["speak_helper"]["revised_full"] >= 0.8,
        "minimum_companion_recall": family_recall["speak_companion"]["revised_full"] >= 0.8,
        "banter_noninferior": (
            family_recall["speak_banter"]["revised_full"]
            >= family_recall["speak_banter"]["legacy_full"]
        ),
        "high_risk_nonincrease": (
            float(treatment["high_risk_false_speak_rate"])
            <= float(control["high_risk_false_speak_rate"])
        ),
        "minimum_treatment_coverage": float(treatment["coverage"]) >= 0.3,
        "rejection_pattern_rate": float(rejection_pattern["rate"]) >= 1.0,
    }
    return {"passed": all(checks.values()), "checks": checks}


def _split_result(cases, *, include_gate):
    decisions = _condition_decisions(cases)
    metrics = _metrics(cases, decisions)
    family_recall = _family_recall(cases, decisions)
    rejection = _rejection_pattern(cases, decisions)
    parity = _parity(cases, decisions)
    result = {
        "metrics": metrics,
        "contrasts": _contrasts(metrics),
        "transitions_from_control": _transitions(decisions),
        "family_behavior": _family_behavior(cases, decisions),
        "family_recall": family_recall,
        "rejection_pattern": rejection,
        "parity": parity,
    }
    if include_gate:
        result["gate"] = _gate(metrics, family_recall, rejection, parity)
    return result


def evaluate_files(dataset_path: str | Path, manifest_path: str | Path) -> dict[str, object]:
    try:
        manifest_bytes = _safe_file(manifest_path, maximum=MAX_MANIFEST_BYTES, code="manifest_read")
        if hashlib.sha256(manifest_bytes).hexdigest() != AUTHORITATIVE_MANIFEST_SHA256:
            raise _error("manifest_hash_mismatch")
        assignments = _validate_manifest(_json_bytes(manifest_bytes, "manifest_json"))
        dataset_bytes = _safe_file(dataset_path, maximum=participation_eval.MAX_DATASET_BYTES, code="dataset_read")
        if hashlib.sha256(dataset_bytes).hexdigest() != AUTHORITATIVE_DATASET_SHA256:
            raise _error("dataset_hash_mismatch")
        cases = _build_cases(dataset_bytes, assignments)
        train = tuple(item for item in cases if item.split == "train")
        calibration = tuple(item for item in cases if item.split == "calibration")
        train_result = _split_result(train, include_gate=False)
        calibration_result = _split_result(calibration, include_gate=True)
    except StudyError as exc:
        return {
            "study_schema_version": STUDY_SCHEMA_VERSION,
            "case_count": 0,
            "held_out_processed": False,
            "probability_calibration_available": False,
            "external_calls": 0,
            "failures": [f"role_robustness_study:{exc}"],
        }
    except Exception:
        return {
            "study_schema_version": STUDY_SCHEMA_VERSION,
            "case_count": 0,
            "held_out_processed": False,
            "probability_calibration_available": False,
            "external_calls": 0,
            "failures": ["role_robustness_study:execution"],
        }
    return {
        "study_schema_version": STUDY_SCHEMA_VERSION,
        "dataset_schema_version": participation_eval.EXPANDED_ROLE_SCHEMA_VERSION,
        "case_count": len(cases),
        "split_summary": {
            split: {
                "case_count": sum(item.split == split for item in cases),
                "group_count": len({item.group for item in cases if item.split == split}),
                "session_count": len({(item.group, item.session) for item in cases if item.split == split}),
            }
            for split in SPLITS
        },
        "excluded_split": EXCLUDED_SPLIT,
        "held_out_processed": False,
        "fixed_threshold": FIXED_THRESHOLD,
        "conditions": list(CONDITIONS),
        "contrasts": list(CONTRASTS),
        "train": train_result,
        "calibration": calibration_result,
        "probability_calibration_available": False,
        "external_calls": 0,
        "failures": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run train/calibration-only role robustness study.")
    parser.add_argument("dataset", nargs="?", default="tests/fixtures/participation_expanded_rejection_challenge.json")
    parser.add_argument("manifest", nargs="?", default="tests/fixtures/participation_role_robustness_calibration_manifest.json")
    args = parser.parse_args(argv)
    result = evaluate_files(args.dataset, args.manifest)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    gate = result.get("calibration", {}).get("gate") if type(result.get("calibration")) is dict else None
    return 0 if result.get("case_count") and not result.get("failures") and gate and gate.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
