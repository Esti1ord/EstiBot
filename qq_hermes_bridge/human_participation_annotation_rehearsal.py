"""Deterministic Phase-12C invented agreement perturbation rehearsal.

The module constructs labels in memory only.  It consumes no annotation export,
stimulus, environment file, log, database, network, model, search, QQ, or
runtime owner.  Its tracked CLI is disabled by default and can write only the
one preregistered aggregate result path after binding ``source_commit`` to HEAD.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
from typing import Mapping, Sequence

from qq_hermes_bridge import human_participation_annotation as annotation
from qq_hermes_bridge import human_participation_annotation_study as study


class MechanicalRehearsalError(ValueError):
    """Fixed, content-free Phase-12C failure."""


def _failure(code: str) -> MechanicalRehearsalError:
    return MechanicalRehearsalError(f"human_annotation_rehearsal:{code}")


CONDITION_ORDER = (
    "m0_clean_unanimous",
    "m1_adjacent_disagreement",
    "m2_extreme_disagreement",
    "m3_typed_missing",
    "m4_qualification_exclusion",
)

CROSS_GATE_ORDER = (
    "m0_agreement_perfect",
    "m1_agreement_below_m0",
    "m2_extreme_no_greater_than_m1",
    "m3_typed_missing_isolated",
    "m4_coverage_gates_fail_together",
    "all_conditions_replay_privacy_zero_calls",
    "no_human_evidence_or_pilot_authorization",
    "no_participant_self_report_fabrication",
)

TRACKED_RESULT_RELATIVE_PATH = (
    "tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json"
)

_ROOT = Path(__file__).parent.parent
_SHA256 = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")


def _token(prefix: str, number: int) -> str:
    return f"{prefix}_{number:032x}"


def _fingerprint(kind: str, number: int) -> str:
    return hashlib.sha256(f"phase12c-{kind}-{number}".encode("ascii")).hexdigest()


def _evaluation_units() -> tuple[annotation.AnnotationUnit, ...]:
    units: list[annotation.AnnotationUnit] = []
    for index in range(24):
        group_index = index // 4
        session_index = index // 2
        units.append(
            annotation.AnnotationUnit(
                unit_token=_token("un", index + 1),
                group_token=_token("gr", group_index + 1),
                session_token=_token("se", session_index + 1),
                partition=annotation.Partition.CALIBRATION,
                purpose=annotation.UnitPurpose.EVALUATION,
                annotation_round=1,
                randomized_display_order=index,
                timestamp_bucket=annotation.TimestampBucket.MIDDAY,
                stimulus_fingerprint_sha256=_fingerprint("evaluation", index + 1),
                mechanical_test_only=True,
            )
        )
    return tuple(units)


def _qualification_units() -> tuple[annotation.AnnotationUnit, ...]:
    return tuple(
        annotation.AnnotationUnit(
            unit_token=_token("un", 100 + index),
            group_token=_token("gr", 100 + index),
            session_token=_token("se", 100 + index),
            partition=annotation.Partition.QUALIFICATION,
            purpose=annotation.UnitPurpose.QUALIFICATION,
            annotation_round=1,
            randomized_display_order=index,
            timestamp_bucket=annotation.TimestampBucket.MIDDAY,
            stimulus_fingerprint_sha256=_fingerprint("qualification", index + 1),
            mechanical_test_only=True,
        )
        for index in range(6)
    )


def _base_label(index: int) -> annotation.OrdinalLabel:
    return (
        annotation.OrdinalLabel.VERY_LOW,
        annotation.OrdinalLabel.LOW,
        annotation.OrdinalLabel.MIXED,
        annotation.OrdinalLabel.HIGH,
        annotation.OrdinalLabel.VERY_HIGH,
    )[index % 5]


_ADJACENT = {
    annotation.OrdinalLabel.VERY_LOW: annotation.OrdinalLabel.LOW,
    annotation.OrdinalLabel.LOW: annotation.OrdinalLabel.MIXED,
    annotation.OrdinalLabel.MIXED: annotation.OrdinalLabel.HIGH,
    annotation.OrdinalLabel.HIGH: annotation.OrdinalLabel.MIXED,
    annotation.OrdinalLabel.VERY_HIGH: annotation.OrdinalLabel.HIGH,
}

_REVERSE = {
    annotation.OrdinalLabel.VERY_LOW: annotation.OrdinalLabel.VERY_HIGH,
    annotation.OrdinalLabel.LOW: annotation.OrdinalLabel.HIGH,
    annotation.OrdinalLabel.MIXED: annotation.OrdinalLabel.MIXED,
    annotation.OrdinalLabel.HIGH: annotation.OrdinalLabel.LOW,
    annotation.OrdinalLabel.VERY_HIGH: annotation.OrdinalLabel.VERY_LOW,
}


def _annotation(
    unit: annotation.AnnotationUnit,
    annotator_index: int,
    primary: annotation.OrdinalLabel,
    base: annotation.OrdinalLabel,
) -> annotation.ExternalAnnotation:
    return annotation.ExternalAnnotation(
        unit_token=unit.unit_token,
        annotator_token=_token("an", annotator_index),
        partition=unit.partition,
        group_token=unit.group_token,
        session_token=unit.session_token,
        structural_interruption_pressure=primary,
        participation_appropriateness=base,
        floor_openness=annotation.FloorOpenness.MIXED,
        perceived_norm_violation_risk=base,
        observable_rejection=annotation.TernaryCue.ABSENT,
        observable_agent_saturation=annotation.LevelCue.LOW,
        observable_speaker_concentration=annotation.LevelCue.MEDIUM,
        observable_sensitivity_conflict=annotation.TernaryCue.ABSENT,
        observable_reopening=annotation.TernaryCue.PRESENT,
        confidence=annotation.Confidence.HIGH,
        reason_codes=(annotation.ReasonCode.FLOOR_OPEN,),
    )


def _condition_primary(
    condition: str,
    unit_index: int,
    annotator_index: int,
) -> annotation.OrdinalLabel:
    base = _base_label(unit_index)
    if annotator_index != 3 or condition in {
        "m0_clean_unanimous",
        "m4_qualification_exclusion",
    }:
        return base
    if condition == "m1_adjacent_disagreement":
        return _ADJACENT[base]
    if condition == "m2_extreme_disagreement":
        return _REVERSE[base]
    if condition == "m3_typed_missing":
        return (
            annotation.OrdinalLabel.INSUFFICIENT_CONTEXT
            if unit_index < 12
            else base
        )
    raise _failure("condition")


def _base_audits() -> tuple[
    tuple[annotation.QualificationAudit, ...],
    tuple[annotation.ExclusionAudit, ...],
]:
    qualification = tuple(
        annotation.QualificationAudit(
            annotator_token=_token("an", index),
            invented_unit_count=6,
            attention_check_count=2,
            passed=True,
        )
        for index in (1, 2, 3)
    )
    exclusions = tuple(
        annotation.ExclusionAudit(
            annotator_token=_token("an", index),
            excluded=False,
            reasons=(),
        )
        for index in (1, 2, 3)
    )
    return qualification, exclusions


def _condition_view(condition: str) -> study.MechanicalEligibilityView:
    if condition not in CONDITION_ORDER:
        raise _failure("condition")
    evaluation_units = _evaluation_units()
    all_units = (*evaluation_units, *_qualification_units())
    qualification, exclusions = _base_audits()
    labels = tuple(
        _annotation(
            unit,
            annotator_index,
            _condition_primary(condition, unit_index, annotator_index),
            _base_label(unit_index),
        )
        for unit_index, unit in enumerate(evaluation_units)
        for annotator_index in (1, 2, 3)
    )
    bundle = annotation.AnnotationBundle(
        manifest=annotation.AnnotationManifest(
            schema_version=1,
            study_token=_token("st", 1200),
            bundle_token=_token("bu", 1201),
            annotation_round=1,
            mechanical_test_only=True,
            units=tuple(all_units),
        ),
        annotations=labels,
        participant_self_reports=tuple(
            annotation.ParticipantSelfReport(unit.unit_token)
            for unit in evaluation_units
        ),
        qualification_audits=qualification,
        exclusion_rules=annotation.ExclusionRuleSet(
            version=1,
            frozen_before_labels_opened=True,
            allowed_reasons=tuple(annotation.ExclusionReason),
        ),
        exclusion_audits=exclusions,
    )
    if condition != "m4_qualification_exclusion":
        return study.mechanical_eligibility_view(bundle)
    failed_qualification = tuple(
        replace(item, passed=False)
        if item.annotator_token == _token("an", 3)
        else item
        for item in qualification
    )
    failed_exclusion = tuple(
        replace(
            item,
            excluded=True,
            reasons=(annotation.ExclusionReason.QUALIFICATION_NOT_PASSED,),
        )
        if item.annotator_token == _token("an", 3)
        else item
        for item in exclusions
    )
    return study.mechanical_eligibility_view(
        bundle,
        qualification_audits=failed_qualification,
        exclusion_audits=failed_exclusion,
    )


def build_condition_views() -> dict[str, study.MechanicalEligibilityView]:
    """Construct and validate the exact five invented conditions."""

    views = {condition: _condition_view(condition) for condition in CONDITION_ORDER}
    _validate_condition_views(views)
    return views


def _primary_by_key(
    view: study.MechanicalEligibilityView,
) -> dict[tuple[str, str], annotation.OrdinalLabel]:
    return {
        (item.unit_token, item.annotator_token): item.structural_interruption_pressure
        for item in view.bundle.annotations
    }


def _validate_condition_views(
    views: Mapping[str, study.MechanicalEligibilityView],
) -> None:
    if type(views) is not dict or tuple(views) != CONDITION_ORDER:
        raise _failure("condition_set")
    for view in views.values():
        if type(view) is not study.MechanicalEligibilityView:
            raise _failure("condition_view")
        view.__post_init__()
        units = view.bundle.manifest.units
        evaluation = tuple(
            item for item in units if item.purpose is annotation.UnitPurpose.EVALUATION
        )
        qualification = tuple(
            item for item in units if item.purpose is annotation.UnitPurpose.QUALIFICATION
        )
        if (
            len(evaluation) != 24
            or len(qualification) != 6
            or len({item.group_token for item in evaluation}) != 6
            or len({item.session_token for item in evaluation}) != 12
            or len(view.bundle.annotations) != 72
            or len({item.annotator_token for item in view.bundle.annotations}) != 3
            or any(
                sum(item.unit_token == unit.unit_token for item in view.bundle.annotations)
                != 3
                for unit in evaluation
            )
        ):
            raise _failure("topology")

    reference = views[CONDITION_ORDER[0]].bundle
    reference_units = reference.manifest.units
    for view in views.values():
        if view.bundle.manifest.units != reference_units:
            raise _failure("topology_drift")
        for current, baseline in zip(view.bundle.annotations, reference.annotations):
            if replace(
                current,
                structural_interruption_pressure=baseline.structural_interruption_pressure,
            ) != baseline:
                raise _failure("nonprimary_drift")

    m0 = _primary_by_key(views["m0_clean_unanimous"])
    m1 = _primary_by_key(views["m1_adjacent_disagreement"])
    m2 = _primary_by_key(views["m2_extreme_disagreement"])
    m3 = _primary_by_key(views["m3_typed_missing"])
    m4 = _primary_by_key(views["m4_qualification_exclusion"])
    evaluation = _evaluation_units()
    for unit_index, unit in enumerate(evaluation):
        for annotator_index in (1, 2, 3):
            key = (unit.unit_token, _token("an", annotator_index))
            base = _base_label(unit_index)
            if m0[key] is not base or m4[key] is not base:
                raise _failure("m0_m4_labels")
            expected_m1 = _ADJACENT[base] if annotator_index == 3 else base
            expected_m2 = _REVERSE[base] if annotator_index == 3 else base
            expected_m3 = (
                annotation.OrdinalLabel.INSUFFICIENT_CONTEXT
                if annotator_index == 3 and unit_index < 12
                else base
            )
            if m1[key] is not expected_m1 or m2[key] is not expected_m2 or m3[key] is not expected_m3:
                raise _failure("condition_perturbation")
    m4_view = views["m4_qualification_exclusion"]
    failed_qualification = tuple(
        item for item in m4_view.qualification_audits if not item.passed
    )
    excluded = tuple(item for item in m4_view.exclusion_audits if item.excluded)
    if (
        len(failed_qualification) != 1
        or failed_qualification[0].annotator_token != _token("an", 3)
        or len(excluded) != 1
        or excluded[0].annotator_token != _token("an", 3)
        or excluded[0].reasons
        != (annotation.ExclusionReason.QUALIFICATION_NOT_PASSED,)
    ):
        raise _failure("m4_exclusion")


@lru_cache(maxsize=1)
def _condition_result_evidence() -> tuple[tuple[str, str, bytes], ...]:
    """Compute immutable per-condition evidence once from the canonical owners."""

    manifest = study.StudyManifest()
    evidence: list[tuple[str, str, bytes]] = []
    for condition, view in build_condition_views().items():
        run = study.run_in_memory_rehearsal_view(view, manifest)
        evidence.append((condition, run.result_sha256, run.result_bytes))
    return tuple(evidence)


def _condition_payloads() -> dict[str, dict[str, object]]:
    payloads: dict[str, dict[str, object]] = {}
    for condition, result_sha256, result_bytes in _condition_result_evidence():
        payload = json.loads(result_bytes)
        if type(payload) is not dict:
            raise _failure("condition_result")
        payloads[condition] = {
            "result_sha256": result_sha256,
            "aggregate": payload,
        }
    return payloads


def _metric_value(payload: Mapping[str, object], name: str) -> float:
    primary = payload["primary_ordinal_metrics"]
    if type(primary) is not dict:
        raise _failure("condition_result")
    metric = primary[name]
    if type(metric) is not dict or type(metric.get("value")) is not float:
        raise _failure("condition_result")
    return metric["value"]


def _kappa_mean(payload: Mapping[str, object]) -> float:
    primary = payload["primary_ordinal_metrics"]
    if type(primary) is not dict:
        raise _failure("condition_result")
    summary = primary["pairwise_quadratic_weighted_kappa"]
    if type(summary) is not dict or type(summary.get("mean")) is not float:
        raise _failure("condition_result")
    return summary["mean"]


def _aggregates(
    conditions: Mapping[str, object],
) -> dict[str, dict[str, object]]:
    if type(conditions) is not dict or tuple(conditions) != CONDITION_ORDER:
        raise _failure("condition_result")
    output: dict[str, dict[str, object]] = {}
    for condition, entry in conditions.items():
        if type(entry) is not dict or set(entry) != {"result_sha256", "aggregate"}:
            raise _failure("condition_result")
        result_sha256 = entry["result_sha256"]
        aggregate = entry["aggregate"]
        if (
            type(result_sha256) is not str
            or _SHA256.fullmatch(result_sha256) is None
            or type(aggregate) is not dict
        ):
            raise _failure("condition_result")
        raw = study._canonical_bytes(aggregate)
        signature = aggregate.get("replay_signature_sha256")
        passed = aggregate.get("mechanical_gates_passed")
        if type(signature) is not str or type(passed) is not bool:
            raise _failure("condition_result")
        try:
            study.StudyRun(raw, result_sha256, signature, passed)
        except study.AnnotationStudyError as exc:
            raise _failure("condition_result") from exc
        if aggregate.get("manifest") != study._manifest_public(study.StudyManifest()):
            raise _failure("condition_manifest")
        counts = aggregate.get("counts")
        if (
            type(counts) is not dict
            or counts.get("evaluation_unit_count") != 24
            or counts.get("qualification_unit_count") != 6
            or counts.get("group_count") != 6
            or counts.get("nested_session_count") != 12
            or counts.get("submitted_annotation_count") != 72
            or counts.get("annotator_count") != 3
        ):
            raise _failure("condition_counts")
        output[condition] = aggregate
    return output


def _cross_condition_gates(
    conditions: Mapping[str, object],
) -> dict[str, bool]:
    aggregates = _aggregates(conditions)
    m0 = aggregates[CONDITION_ORDER[0]]
    m1 = aggregates[CONDITION_ORDER[1]]
    m2 = aggregates[CONDITION_ORDER[2]]
    m3 = aggregates[CONDITION_ORDER[3]]
    m4 = aggregates[CONDITION_ORDER[4]]

    m0_observed = _metric_value(m0, "observed_agreement")
    m0_alpha = _metric_value(m0, "krippendorff_alpha_ordinal")
    m0_kappa = _kappa_mean(m0)
    m1_observed = _metric_value(m1, "observed_agreement")
    m1_alpha = _metric_value(m1, "krippendorff_alpha_ordinal")
    m1_kappa = _kappa_mean(m1)
    m2_alpha = _metric_value(m2, "krippendorff_alpha_ordinal")
    m2_kappa = _kappa_mean(m2)

    m0_gates = m0["pilot_gate_rehearsal"]
    m3_gates = m3["pilot_gate_rehearsal"]
    m4_gates = m4["pilot_gate_rehearsal"]
    if not all(type(value) is dict for value in (m0_gates, m3_gates, m4_gates)):
        raise _failure("condition_gates")
    assert type(m0_gates) is dict
    assert type(m3_gates) is dict
    assert type(m4_gates) is dict
    m3_differences = {
        key for key in study.GATE_ORDER if m0_gates[key] is not m3_gates[key]
    }
    m4_differences = {
        key for key in study.GATE_ORDER if m0_gates[key] is not m4_gates[key]
    }
    m3_primary = m3["primary_ordinal_metrics"]
    m4_counts = m4["counts"]
    if type(m3_primary) is not dict or type(m4_counts) is not dict:
        raise _failure("condition_result")

    all_replay_privacy_zero = all(
        aggregate.get("replay_verified") is True
        and aggregate.get("aggregate_privacy_verified") is True
        and aggregate.get("external_call_count") == 0
        and aggregate.get("runtime_import_count") == 0
        and aggregate.get("runtime_call_count") == 0
        for aggregate in aggregates.values()
    )
    no_human = all(
        aggregate.get("human_evidence_available") is False
        and aggregate.get("human_study_executed") is False
        and aggregate.get("pilot_advancement_authorized") is False
        for aggregate in aggregates.values()
    )
    no_fabrication = all(
        type(aggregate.get("counts")) is dict
        and aggregate["counts"].get("participant_self_report_fabrication_count") == 0
        for aggregate in aggregates.values()
    )
    return {
        "m0_agreement_perfect": (
            m0_observed == 1.0 and m0_alpha == 1.0 and m0_kappa == 1.0
        ),
        "m1_agreement_below_m0": (
            m1_observed < m0_observed and m1_alpha < m0_alpha and m1_kappa < m0_kappa
        ),
        "m2_extreme_no_greater_than_m1": (
            m2_alpha <= m1_alpha and m2_kappa <= m1_kappa
        ),
        "m3_typed_missing_isolated": (
            m3_differences == {"primary_missingness_at_most_threshold"}
            and m3_gates["primary_missingness_at_most_threshold"] is False
            and m3_primary.get("insufficient_context_count") == 12
            and m3_primary.get("rating_count") == 72
            and m3_primary.get("nonmissing_rating_count") == 60
            and m3_primary.get("missingness_rate") == 1 / 6
            and type(m3_primary.get("label_distribution")) is list
            and sum(m3_primary["label_distribution"]) == 60
        ),
        "m4_coverage_gates_fail_together": (
            m4_differences
            == {"completion_at_least_threshold", "minimum_valid_raters_met"}
            and m4_gates["completion_at_least_threshold"] is False
            and m4_gates["minimum_valid_raters_met"] is False
            and m4.get("completion_rate") == 2 / 3
            and m4_counts.get("eligible_annotation_count") == 48
            and m4_counts.get("excluded_annotation_count") == 24
            and m4_counts.get("eligible_annotator_count") == 2
            and m4_counts.get("excluded_annotator_count") == 1
            and m4_counts.get("minimum_eligible_raters_per_evaluation_unit") == 2
        ),
        "all_conditions_replay_privacy_zero_calls": all_replay_privacy_zero,
        "no_human_evidence_or_pilot_authorization": no_human,
        "no_participant_self_report_fabrication": no_fabrication,
    }


_RESULT_KEYS = frozenset(
    {
        "schema_version",
        "status",
        "evidence_kind",
        "source_commit",
        "tracked_rehearsal_executed",
        "human_evidence_available",
        "human_study_executed",
        "pilot_advancement_authorized",
        "condition_order",
        "conditions",
        "cross_gate_order",
        "cross_condition_directional_gates",
        "directional_gates_passed",
        "exact_replay_verified",
        "aggregate_privacy_verified",
        "participant_self_report_fabrication_count",
        "external_call_count",
        "runtime_import_count",
        "runtime_call_count",
        "network_call_count",
        "model_call_count",
        "search_call_count",
        "qq_call_count",
        "replay_signature_sha256",
    }
)


@dataclass(frozen=True, slots=True)
class MechanicalRehearsalRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    source_commit: str
    tracked_rehearsal_executed: bool
    directional_gates_passed: bool

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or type(self.result_sha256) is not str
            or _SHA256.fullmatch(self.result_sha256) is None
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or type(self.replay_signature_sha256) is not str
            or _SHA256.fullmatch(self.replay_signature_sha256) is None
            or type(self.source_commit) is not str
            or _COMMIT.fullmatch(self.source_commit) is None
            or type(self.tracked_rehearsal_executed) is not bool
            or type(self.directional_gates_passed) is not bool
            or not study.verify_canonical_result(self.result_bytes)
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        if type(payload) is not dict or set(payload) != _RESULT_KEYS:
            raise _failure("run_contract")
        try:
            gates = _cross_condition_gates(payload["conditions"])
            condition_aggregates = _aggregates(payload["conditions"])
        except (MechanicalRehearsalError, study.AnnotationStudyError) as exc:
            raise _failure("run_contract") from exc
        if payload["conditions"] != _condition_payloads():
            raise _failure("run_contract")
        passed = all(gates.values())
        exact_replay = all(
            aggregate.get("replay_verified") is True
            for aggregate in condition_aggregates.values()
        )
        zero_fields = (
            "participant_self_report_fabrication_count",
            "external_call_count",
            "runtime_import_count",
            "runtime_call_count",
            "network_call_count",
            "model_call_count",
            "search_call_count",
            "qq_call_count",
        )
        if (
            payload["schema_version"] != 1
            or payload["status"]
            != (
                "mechanical_directional_rehearsal_passed"
                if passed
                else "mechanical_directional_rehearsal_failed"
            )
            or payload["evidence_kind"] != "invented_mechanical_test_only"
            or payload["source_commit"] != self.source_commit
            or payload["tracked_rehearsal_executed"]
            is not self.tracked_rehearsal_executed
            or payload["human_evidence_available"] is not False
            or payload["human_study_executed"] is not False
            or payload["pilot_advancement_authorized"] is not False
            or payload["condition_order"] != list(CONDITION_ORDER)
            or payload["cross_gate_order"] != list(CROSS_GATE_ORDER)
            or payload["cross_condition_directional_gates"] != gates
            or payload["directional_gates_passed"] is not passed
            or self.directional_gates_passed is not passed
            or payload["exact_replay_verified"] is not exact_replay
            or payload["aggregate_privacy_verified"] is not True
            or any(type(payload[name]) is not int or payload[name] != 0 for name in zero_fields)
            or payload["replay_signature_sha256"] != self.replay_signature_sha256
            or not study.aggregate_privacy_safe(payload)
        ):
            raise _failure("run_contract")


def _compose_mechanical_rehearsal(
    source_commit: str,
    *,
    tracked_rehearsal_executed: bool,
) -> MechanicalRehearsalRun:
    """Compose all five invented conditions in memory without filesystem input."""

    if type(source_commit) is not str or _COMMIT.fullmatch(source_commit) is None:
        raise _failure("source_commit")
    if type(tracked_rehearsal_executed) is not bool:
        raise _failure("tracked_execution")
    conditions = _condition_payloads()
    gates = _cross_condition_gates(conditions)
    passed = all(gates.values())
    exact_replay = all(
        aggregate.get("replay_verified") is True
        for aggregate in _aggregates(conditions).values()
    )
    report = {
        "schema_version": 1,
        "status": (
            "mechanical_directional_rehearsal_passed"
            if passed
            else "mechanical_directional_rehearsal_failed"
        ),
        "evidence_kind": "invented_mechanical_test_only",
        "source_commit": source_commit,
        "tracked_rehearsal_executed": tracked_rehearsal_executed,
        "human_evidence_available": False,
        "human_study_executed": False,
        "pilot_advancement_authorized": False,
        "condition_order": list(CONDITION_ORDER),
        "conditions": conditions,
        "cross_gate_order": list(CROSS_GATE_ORDER),
        "cross_condition_directional_gates": gates,
        "directional_gates_passed": passed,
        "exact_replay_verified": exact_replay,
        "aggregate_privacy_verified": True,
        "participant_self_report_fabrication_count": 0,
        "external_call_count": 0,
        "runtime_import_count": 0,
        "runtime_call_count": 0,
        "network_call_count": 0,
        "model_call_count": 0,
        "search_call_count": 0,
        "qq_call_count": 0,
    }
    if not study.aggregate_privacy_safe(report):
        raise _failure("aggregate_privacy")
    result_bytes, signature = study._signed_result_bytes(report)
    return MechanicalRehearsalRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=signature,
        source_commit=source_commit,
        tracked_rehearsal_executed=tracked_rehearsal_executed,
        directional_gates_passed=passed,
    )


def compose_mechanical_rehearsal(source_commit: str) -> MechanicalRehearsalRun:
    """Compose an untracked in-memory rehearsal without filesystem input."""

    return _compose_mechanical_rehearsal(
        source_commit,
        tracked_rehearsal_executed=False,
    )


def _repository_head_commit() -> str:
    marker = _ROOT / ".git"
    if marker.is_dir():
        git_directory = marker
    elif marker.is_file():
        try:
            text = marker.read_text(encoding="utf-8").strip()
        except Exception as exc:
            raise _failure("source_commit_repository") from exc
        if not text.startswith("gitdir: "):
            raise _failure("source_commit_repository")
        git_directory = Path(text[8:])
        if not git_directory.is_absolute():
            git_directory = (_ROOT / git_directory).resolve()
    else:
        raise _failure("source_commit_repository")
    try:
        head = (git_directory / "HEAD").read_text(encoding="ascii").strip()
    except Exception as exc:
        raise _failure("source_commit_repository") from exc
    if _COMMIT.fullmatch(head):
        return head
    if not head.startswith("ref: "):
        raise _failure("source_commit_repository")
    reference = head[5:]
    loose = git_directory / reference
    try:
        if loose.is_file():
            value = loose.read_text(encoding="ascii").strip()
            if _COMMIT.fullmatch(value):
                return value
        packed = git_directory / "packed-refs"
        if packed.is_file():
            for line in packed.read_text(encoding="ascii").splitlines():
                if line.startswith(("#", "^")):
                    continue
                value, separator, name = line.partition(" ")
                if separator and name == reference and _COMMIT.fullmatch(value):
                    return value
    except Exception as exc:
        raise _failure("source_commit_repository") from exc
    raise _failure("source_commit_repository")


def _write_private_atomic(path: object, data: bytes) -> None:
    """Delegate to the already-audited Phase-12B private atomic writer."""

    try:
        study._write_private_atomic(path, data)
    except study.AnnotationStudyError as exc:
        code = str(exc).removeprefix("human_annotation_study:")
        raise _failure(code if code else "output_write") from exc


def run_tracked_rehearsal(
    source_commit: object,
    output_path: object,
) -> MechanicalRehearsalRun:
    """Run the one future tracked rehearsal after source/target binding."""

    if type(source_commit) is not str or _COMMIT.fullmatch(source_commit) is None:
        raise _failure("source_commit")
    if source_commit != _repository_head_commit():
        raise _failure("source_commit_mismatch")
    if type(output_path) is not str or output_path != TRACKED_RESULT_RELATIVE_PATH:
        raise _failure("unsafe_output")
    run = _compose_mechanical_rehearsal(
        source_commit,
        tracked_rehearsal_executed=True,
    )
    _write_private_atomic(_ROOT / output_path, run.result_bytes)
    return run


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the explicit Phase-12C invented mechanical rehearsal."
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    if not args.execute:
        print(
            json.dumps(
                {
                    "status": "disabled",
                    "tracked_rehearsal_executed": False,
                    "human_evidence_available": False,
                },
                sort_keys=True,
            )
        )
        return 2
    if not args.source_commit or not args.output:
        print(
            json.dumps(
                {
                    "status": "invalid_arguments",
                    "tracked_rehearsal_executed": False,
                    "human_evidence_available": False,
                },
                sort_keys=True,
            )
        )
        return 2
    try:
        run = run_tracked_rehearsal(args.source_commit, args.output)
    except MechanicalRehearsalError as exc:
        print(
            json.dumps(
                {
                    "status": str(exc),
                    "tracked_rehearsal_executed": False,
                    "human_evidence_available": False,
                },
                sort_keys=True,
            )
        )
        return 2
    print(
        json.dumps(
            {
                "status": (
                    "mechanical_directional_rehearsal_passed"
                    if run.directional_gates_passed
                    else "mechanical_directional_rehearsal_failed"
                ),
                "result_sha256": run.result_sha256,
                "tracked_rehearsal_executed": True,
                "human_evidence_available": False,
            },
            sort_keys=True,
        )
    )
    return 0 if run.directional_gates_passed else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


__all__ = [
    "CONDITION_ORDER",
    "CROSS_GATE_ORDER",
    "MechanicalRehearsalError",
    "MechanicalRehearsalRun",
    "TRACKED_RESULT_RELATIVE_PATH",
    "build_condition_views",
    "compose_mechanical_rehearsal",
    "main",
    "run_tracked_rehearsal",
]
