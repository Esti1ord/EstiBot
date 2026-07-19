"""Aggregate-only Phase-12B mechanical annotation rehearsal tooling.

No human-study execution path exists in this phase.  The public in-memory API
accepts only invented bundles, while the CLI rejects ``--execute`` before any
input or output path can be inspected.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import secrets
import stat
from typing import Mapping, Sequence

from qq_hermes_bridge import human_participation_annotation as annotation


class AnnotationStudyError(ValueError):
    """Fixed, content-free study failure."""


def _failure(code: str) -> AnnotationStudyError:
    return AnnotationStudyError(f"human_annotation_study:{code}")


GATE_ORDER = (
    "primary_ordinal_alpha_at_least_threshold",
    "primary_missingness_at_most_threshold",
    "completion_at_least_threshold",
    "minimum_valid_raters_met",
    "participant_self_report_fabrication_count_equals_zero",
    "aggregate_privacy_verified",
    "exact_replay_verified",
    "external_call_count_equals_zero",
    "runtime_import_and_call_count_equals_zero",
)


@dataclass(frozen=True, slots=True)
class StudyManifest:
    schema_version: int = 1
    mechanical_test_only: bool = True
    human_study_authorized: bool = False
    primary_alpha_threshold: float = 0.67
    primary_missingness_threshold: float = 0.15
    completion_threshold: float = 0.80
    minimum_valid_raters_per_unit: int = 3
    planned_raters_per_unit: int = 3
    bootstrap_samples: int = 500
    complete_group_seed: int = 20260901
    hierarchical_nested_session_seed: int = 20260902
    confidence_level: float = 0.95

    def __post_init__(self) -> None:
        if (
            type(self.schema_version) is not int
            or self.schema_version != 1
            or self.mechanical_test_only is not True
            or self.human_study_authorized is not False
            or type(self.primary_alpha_threshold) is not float
            or self.primary_alpha_threshold != 0.67
            or type(self.primary_missingness_threshold) is not float
            or self.primary_missingness_threshold != 0.15
            or type(self.completion_threshold) is not float
            or self.completion_threshold != 0.80
            or type(self.minimum_valid_raters_per_unit) is not int
            or self.minimum_valid_raters_per_unit != 3
            or type(self.planned_raters_per_unit) is not int
            or not self.minimum_valid_raters_per_unit
            <= self.planned_raters_per_unit
            <= 64
            or type(self.bootstrap_samples) is not int
            or not 1 <= self.bootstrap_samples <= 10000
            or type(self.complete_group_seed) is not int
            or type(self.hierarchical_nested_session_seed) is not int
            or not 0 <= self.complete_group_seed <= 2**63 - 1
            or not 0 <= self.hierarchical_nested_session_seed <= 2**63 - 1
            or self.complete_group_seed == self.hierarchical_nested_session_seed
            or type(self.confidence_level) is not float
            or self.confidence_level != 0.95
        ):
            raise _failure("manifest_contract")


@dataclass(frozen=True, slots=True)
class BootstrapDraws:
    samples: int
    complete_group: tuple[tuple[int, ...], ...]
    hierarchical_nested_session: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        if (
            type(self.samples) is not int
            or self.samples < 1
            or type(self.complete_group) is not tuple
            or type(self.hierarchical_nested_session) is not tuple
            or len(self.complete_group) != self.samples
            or len(self.hierarchical_nested_session) != self.samples
            or any(
                type(draw) is not tuple
                or not draw
                or any(type(index) is not int or index < 0 for index in draw)
                for draw in (*self.complete_group, *self.hierarchical_nested_session)
            )
        ):
            raise _failure("bootstrap_draw_contract")


@dataclass(frozen=True, slots=True)
class MechanicalEligibilityView:
    """Mechanical-only eligibility audit layered over a valid base bundle.

    ``AnnotationBundle`` continues to reject fewer than three eligible raters.
    This separate view exists only so a preregistered invented rehearsal can
    prove that completion and minimum-rater gates fail after an exclusion.  It
    never relaxes the bundle contract used for future human-label exports.
    """

    bundle: annotation.AnnotationBundle
    qualification_audits: tuple[annotation.QualificationAudit, ...]
    exclusion_audits: tuple[annotation.ExclusionAudit, ...]

    def __post_init__(self) -> None:
        bundle = _require_mechanical_bundle(self.bundle)
        if (
            type(self.qualification_audits) is not tuple
            or any(
                type(item) is not annotation.QualificationAudit
                for item in self.qualification_audits
            )
            or type(self.exclusion_audits) is not tuple
            or any(
                type(item) is not annotation.ExclusionAudit
                for item in self.exclusion_audits
            )
        ):
            raise _failure("eligibility_view_contract")
        try:
            for item in self.qualification_audits:
                item.__post_init__()
            for item in self.exclusion_audits:
                item.__post_init__()
        except annotation.AnnotationError:
            raise
        except Exception as exc:
            raise _failure("eligibility_view_contract") from exc

        annotators = {item.annotator_token for item in bundle.annotations}
        qualification = {item.annotator_token: item for item in self.qualification_audits}
        exclusions = {item.annotator_token: item for item in self.exclusion_audits}
        base_qualification = {
            item.annotator_token: item for item in bundle.qualification_audits
        }
        base_exclusions = {
            item.annotator_token: item for item in bundle.exclusion_audits
        }
        if (
            len(qualification) != len(self.qualification_audits)
            or len(exclusions) != len(self.exclusion_audits)
            or set(qualification) != annotators
            or set(exclusions) != annotators
        ):
            raise _failure("eligibility_view_population")
        allowed = set(bundle.exclusion_rules.allowed_reasons)
        for annotator_token in sorted(annotators):
            qualification_audit = qualification[annotator_token]
            exclusion_audit = exclusions[annotator_token]
            original_qualification = base_qualification[annotator_token]
            original_exclusion = base_exclusions[annotator_token]
            if (
                qualification_audit.annotator_token
                != original_qualification.annotator_token
                or qualification_audit.invented_unit_count
                != original_qualification.invented_unit_count
                or qualification_audit.attention_check_count
                != original_qualification.attention_check_count
                or qualification_audit.mechanical_test_only
                is not original_qualification.mechanical_test_only
                or (not original_qualification.passed and qualification_audit.passed)
                or (original_exclusion.excluded and not exclusion_audit.excluded)
                or not set(original_exclusion.reasons).issubset(exclusion_audit.reasons)
            ):
                raise _failure("eligibility_view_override")
            if not set(exclusion_audit.reasons).issubset(allowed):
                raise _failure("eligibility_view_exclusion_rule")
            qualification_reason = (
                annotation.ExclusionReason.QUALIFICATION_NOT_PASSED
                in exclusion_audit.reasons
            )
            if qualification_audit.passed:
                if qualification_reason:
                    raise _failure("eligibility_view_qualification")
            elif not exclusion_audit.excluded or not qualification_reason:
                raise _failure("eligibility_view_qualification")


def mechanical_eligibility_view(
    bundle: annotation.AnnotationBundle,
    *,
    qualification_audits: tuple[annotation.QualificationAudit, ...] | None = None,
    exclusion_audits: tuple[annotation.ExclusionAudit, ...] | None = None,
) -> MechanicalEligibilityView:
    """Build an exact mechanical view without weakening ``AnnotationBundle``."""

    bundle = _require_mechanical_bundle(bundle)
    return MechanicalEligibilityView(
        bundle=bundle,
        qualification_audits=(
            bundle.qualification_audits
            if qualification_audits is None
            else qualification_audits
        ),
        exclusion_audits=(
            bundle.exclusion_audits if exclusion_audits is None else exclusion_audits
        ),
    )


@dataclass(frozen=True, slots=True)
class IntervalValue:
    status: annotation.MetricStatus
    lower: float | None
    upper: float | None
    defined_samples: int
    total_samples: int
    reason: annotation.NotApplicableReason | None

    def __post_init__(self) -> None:
        if (
            type(self.status) is not annotation.MetricStatus
            or type(self.defined_samples) is not int
            or type(self.total_samples) is not int
            or not 0 <= self.defined_samples <= self.total_samples
        ):
            raise _failure("interval_contract")
        if self.status is annotation.MetricStatus.OBSERVED:
            if (
                self.defined_samples < 1
                or type(self.lower) is not float
                or type(self.upper) is not float
                or not math.isfinite(self.lower)
                or not math.isfinite(self.upper)
                or self.lower > self.upper
                or self.reason is not None
            ):
                raise _failure("interval_contract")
        elif (
            self.defined_samples != 0
            or self.lower is not None
            or self.upper is not None
            or type(self.reason) is not annotation.NotApplicableReason
        ):
            raise _failure("interval_contract")


def _evaluation_units(
    bundle: annotation.AnnotationBundle,
) -> tuple[annotation.AnnotationUnit, ...]:
    return tuple(
        unit
        for unit in bundle.manifest.units
        if unit.purpose is not annotation.UnitPurpose.QUALIFICATION
    )


def _require_mechanical_bundle(bundle: object) -> annotation.AnnotationBundle:
    if type(bundle) is not annotation.AnnotationBundle:
        raise _failure("bundle_type")
    try:
        if not bundle.manifest.mechanical_test_only or any(
            not unit.mechanical_test_only for unit in bundle.manifest.units
        ):
            raise _failure("human_result_forbidden")
        bundle.__post_init__()
    except (AnnotationStudyError, annotation.AnnotationError):
        raise
    except Exception as exc:
        raise _failure("input_contract") from exc
    return bundle


def _require_mechanical_view(value: object) -> MechanicalEligibilityView:
    if type(value) is not MechanicalEligibilityView:
        raise _failure("eligibility_view_type")
    try:
        value.__post_init__()
    except (AnnotationStudyError, annotation.AnnotationError):
        raise
    except Exception as exc:
        raise _failure("eligibility_view_contract") from exc
    return value


def _view_excluded_tokens(view: MechanicalEligibilityView) -> frozenset[str]:
    return frozenset(
        item.annotator_token for item in view.exclusion_audits if item.excluded
    )


def mechanical_ordinal_rows(
    view: MechanicalEligibilityView,
) -> tuple[tuple[str, str, int | None], ...]:
    """Return eligible primary rows for an invented eligibility view."""

    view = _require_mechanical_view(view)
    excluded = _view_excluded_tokens(view)
    evaluation_tokens = {
        unit.unit_token for unit in _evaluation_units(view.bundle)
    }
    return tuple(
        (
            item.unit_token,
            item.annotator_token,
            (
                item.structural_interruption_pressure.value
                if type(item.structural_interruption_pressure.value) is int
                else None
            ),
        )
        for item in view.bundle.annotations
        if item.unit_token in evaluation_tokens
        and item.annotator_token not in excluded
    )


def audit_mechanical_eligibility_view(
    view: MechanicalEligibilityView,
) -> annotation.BundleAudit:
    """Audit exclusions while retaining every invented raw submission."""

    view = _require_mechanical_view(view)
    bundle = view.bundle
    excluded = _view_excluded_tokens(view)
    units = _evaluation_units(bundle)
    evaluation_tokens = {unit.unit_token for unit in units}
    relevant = tuple(
        item for item in bundle.annotations if item.unit_token in evaluation_tokens
    )
    eligible = tuple(item for item in relevant if item.annotator_token not in excluded)
    per_unit = {
        unit.unit_token: len(
            {
                item.annotator_token
                for item in eligible
                if item.unit_token == unit.unit_token
            }
        )
        for unit in units
    }
    minimum = min(per_unit.values()) if per_unit else 0
    if units and minimum < 2:
        raise _failure("eligibility_view_minimum_raters")
    return annotation.BundleAudit(
        unit_count=len(bundle.manifest.units),
        evaluation_unit_count=len(units),
        qualification_unit_count=len(bundle.manifest.units) - len(units),
        submitted_annotation_count=len(relevant),
        eligible_annotation_count=len(eligible),
        excluded_annotation_count=len(relevant) - len(eligible),
        annotator_count=len({item.annotator_token for item in relevant}),
        eligible_annotator_count=len({item.annotator_token for item in eligible}),
        minimum_eligible_raters_per_evaluation_unit=minimum,
        participant_self_report_fabrication_count=0,
    )


def build_bootstrap_draws(
    bundle: annotation.AnnotationBundle,
    *,
    samples: int,
    complete_group_seed: int,
    hierarchical_nested_session_seed: int,
) -> BootstrapDraws:
    bundle = _require_mechanical_bundle(bundle)
    if (
        type(samples) is not int
        or not 1 <= samples <= 10000
        or type(complete_group_seed) is not int
        or type(hierarchical_nested_session_seed) is not int
        or not 0 <= complete_group_seed <= 2**63 - 1
        or not 0 <= hierarchical_nested_session_seed <= 2**63 - 1
        or complete_group_seed == hierarchical_nested_session_seed
    ):
        raise _failure("bootstrap_settings")
    units = _evaluation_units(bundle)
    if not units:
        raise _failure("evaluation_units")
    groups: dict[str, dict[str, list[int]]] = {}
    for index, unit in enumerate(units):
        groups.setdefault(unit.group_token, {}).setdefault(unit.session_token, []).append(index)
    group_keys = tuple(sorted(groups))
    if not group_keys or any(not sessions for sessions in groups.values()):
        raise _failure("bootstrap_topology")

    group_rng = random.Random(complete_group_seed)
    group_draws: list[tuple[int, ...]] = []
    for _ in range(samples):
        indices: list[int] = []
        for _slot in group_keys:
            selected_group = group_keys[group_rng.randrange(len(group_keys))]
            for session in sorted(groups[selected_group]):
                indices.extend(groups[selected_group][session])
        group_draws.append(tuple(indices))

    nested_rng = random.Random(hierarchical_nested_session_seed)
    nested_draws: list[tuple[int, ...]] = []
    for _ in range(samples):
        indices = []
        for _slot in group_keys:
            selected_group = group_keys[nested_rng.randrange(len(group_keys))]
            session_keys = tuple(sorted(groups[selected_group]))
            for _session_slot in session_keys:
                selected_session = session_keys[nested_rng.randrange(len(session_keys))]
                indices.extend(groups[selected_group][selected_session])
        nested_draws.append(tuple(indices))
    return BootstrapDraws(samples, tuple(group_draws), tuple(nested_draws))


def percentile(values: Sequence[float], quantile: float) -> float:
    if (
        type(quantile) is not float
        or not math.isfinite(quantile)
        or not 0.0 <= quantile <= 1.0
        or not values
        or any(type(value) is not float or not math.isfinite(value) for value in values)
    ):
        raise _failure("percentile_input")
    ordered = sorted(values)
    position = (len(ordered) - 1) * quantile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return float(ordered[lower])
    fraction = position - lower
    return float(ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction)


def _interval(
    values: Sequence[float],
    *,
    total_samples: int,
    confidence_level: float,
) -> IntervalValue:
    if not values:
        return IntervalValue(
            annotation.MetricStatus.NOT_APPLICABLE,
            None,
            None,
            0,
            total_samples,
            annotation.NotApplicableReason.NO_BOOTSTRAP_VALUES,
        )
    alpha = (1.0 - confidence_level) / 2.0
    return IntervalValue(
        annotation.MetricStatus.OBSERVED,
        percentile(values, float(alpha)),
        percentile(values, float(1.0 - alpha)),
        len(values),
        total_samples,
        None,
    )


def _unit_rows(
    bundle: annotation.AnnotationBundle,
) -> tuple[tuple[tuple[str, str, int | None], ...], ...]:
    units = _evaluation_units(bundle)
    rows = annotation.ordinal_rows(bundle)
    by_unit: dict[str, list[tuple[str, str, int | None]]] = {
        unit.unit_token: [] for unit in units
    }
    for row in rows:
        by_unit[row[0]].append(row)
    return tuple(tuple(by_unit[unit.unit_token]) for unit in units)


def _view_unit_rows(
    view: MechanicalEligibilityView,
) -> tuple[tuple[tuple[str, str, int | None], ...], ...]:
    view = _require_mechanical_view(view)
    units = _evaluation_units(view.bundle)
    by_unit: dict[str, list[tuple[str, str, int | None]]] = {
        unit.unit_token: [] for unit in units
    }
    for row in mechanical_ordinal_rows(view):
        by_unit[row[0]].append(row)
    return tuple(tuple(by_unit[unit.unit_token]) for unit in units)


def _sample_rows(
    unit_rows: Sequence[Sequence[tuple[str, str, int | None]]],
    draw: Sequence[int],
) -> tuple[tuple[str, str, int | None], ...]:
    sampled: list[tuple[str, str, int | None]] = []
    for occurrence, index in enumerate(draw):
        if type(index) is not int or not 0 <= index < len(unit_rows):
            raise _failure("bootstrap_draw_index")
        # An occurrence key prevents a repeated cluster draw from collapsing
        # into the same unit while retaining all labels attached to that unit.
        for _unit, annotator_token, value in unit_rows[index]:
            sampled.append((f"occurrence-{occurrence}", annotator_token, value))
    return tuple(sampled)


def bootstrap_intervals(
    bundle: annotation.AnnotationBundle,
    draws: BootstrapDraws,
    *,
    confidence_level: float,
) -> dict[str, dict[str, IntervalValue]]:
    bundle = _require_mechanical_bundle(bundle)
    return _bootstrap_intervals_from_unit_rows(
        _unit_rows(bundle),
        draws,
        confidence_level=confidence_level,
    )


def bootstrap_intervals_for_view(
    view: MechanicalEligibilityView,
    draws: BootstrapDraws,
    *,
    confidence_level: float,
) -> dict[str, dict[str, IntervalValue]]:
    """Reuse the Phase-12B bootstrap math after mechanical exclusions."""

    view = _require_mechanical_view(view)
    return _bootstrap_intervals_from_unit_rows(
        _view_unit_rows(view),
        draws,
        confidence_level=confidence_level,
    )


def _bootstrap_intervals_from_unit_rows(
    unit_rows: Sequence[Sequence[tuple[str, str, int | None]]],
    draws: BootstrapDraws,
    *,
    confidence_level: float,
) -> dict[str, dict[str, IntervalValue]]:
    if type(draws) is not BootstrapDraws:
        raise _failure("bootstrap_draw_contract")
    draws.__post_init__()
    if type(confidence_level) is not float or confidence_level != 0.95:
        raise _failure("bootstrap_settings")
    if (
        type(unit_rows) not in {tuple, list}
        or not unit_rows
        or any(type(rows) not in {tuple, list} or not rows for rows in unit_rows)
    ):
        raise _failure("bootstrap_unit_rows")
    output: dict[str, dict[str, IntervalValue]] = {}
    for name, draw_set in (
        ("complete_group", draws.complete_group),
        ("hierarchical_nested_session", draws.hierarchical_nested_session),
    ):
        observed_values: list[float] = []
        alpha_values: list[float] = []
        kappa_values: list[float] = []
        missing_values: list[float] = []
        for draw in draw_set:
            metrics = annotation.compute_ordinal_agreement(_sample_rows(unit_rows, draw))
            if metrics.observed_agreement.status is annotation.MetricStatus.OBSERVED:
                assert metrics.observed_agreement.value is not None
                observed_values.append(metrics.observed_agreement.value)
            if metrics.krippendorff_alpha_ordinal.status is annotation.MetricStatus.OBSERVED:
                assert metrics.krippendorff_alpha_ordinal.value is not None
                alpha_values.append(metrics.krippendorff_alpha_ordinal.value)
            if (
                metrics.pairwise_quadratic_weighted_kappa.status
                is annotation.MetricStatus.OBSERVED
            ):
                assert metrics.pairwise_quadratic_weighted_kappa.mean is not None
                kappa_values.append(metrics.pairwise_quadratic_weighted_kappa.mean)
            missing_values.append(metrics.missingness_rate)
        output[name] = {
            "observed_agreement": _interval(
                observed_values,
                total_samples=draws.samples,
                confidence_level=confidence_level,
            ),
            "krippendorff_alpha_ordinal": _interval(
                alpha_values,
                total_samples=draws.samples,
                confidence_level=confidence_level,
            ),
            "pairwise_quadratic_weighted_kappa_mean": _interval(
                kappa_values,
                total_samples=draws.samples,
                confidence_level=confidence_level,
            ),
            "missingness_rate": _interval(
                missing_values,
                total_samples=draws.samples,
                confidence_level=confidence_level,
            ),
        }
    return output


def _metric_public(value: annotation.MetricValue) -> dict[str, object]:
    return {
        "status": value.status.value,
        "value": value.value,
        "reason": None if value.reason is None else value.reason.value,
    }


def _summary_public(value: annotation.MetricSummary) -> dict[str, object]:
    return {
        "status": value.status.value,
        "defined_count": value.defined_count,
        "total_count": value.total_count,
        "mean": value.mean,
        "median": value.median,
        "minimum": value.minimum,
        "maximum": value.maximum,
        "reason": None if value.reason is None else value.reason.value,
    }


def _interval_public(value: IntervalValue) -> dict[str, object]:
    return {
        "status": value.status.value,
        "lower": value.lower,
        "upper": value.upper,
        "defined_samples": value.defined_samples,
        "total_samples": value.total_samples,
        "reason": None if value.reason is None else value.reason.value,
    }


_PRIVACY_FORBIDDEN_KEYS = frozenset(
    {
        "study_token",
        "bundle_token",
        "unit_token",
        "group_token",
        "session_token",
        "annotator_token",
        "raw_text",
        "text",
        "url",
        "prompt",
        "reply",
        "free_text",
        "per_label_trace",
        "annotation_trace",
    }
)
_OPAQUE_VALUE = re.compile(r"(?:st|bu|un|gr|se|an)_[0-9a-f]{32}")


def aggregate_privacy_safe(value: object) -> bool:
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                return False
            lowered = key.casefold()
            if (
                lowered in _PRIVACY_FORBIDDEN_KEYS
                or lowered.endswith("_token")
                or any(
                    fragment in lowered
                    for fragment in (
                        "raw_text",
                        "free_text",
                        "prompt",
                        "reply",
                        "url",
                        "per_label",
                        "annotation_trace",
                    )
                )
            ):
                return False
            if not aggregate_privacy_safe(item):
                return False
        return True
    if type(value) in {list, tuple}:
        return all(aggregate_privacy_safe(item) for item in value)
    if value is None or type(value) in {bool, int}:
        return True
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is str:
        lowered = value.casefold()
        return (
            _OPAQUE_VALUE.search(lowered) is None
            and "http://" not in lowered
            and "https://" not in lowered
            and "qq" not in lowered
        )
    return False


def _manifest_public(value: StudyManifest) -> dict[str, object]:
    return {
        "schema_version": value.schema_version,
        "mechanical_test_only": value.mechanical_test_only,
        "human_study_authorized": value.human_study_authorized,
        "primary_alpha_threshold": value.primary_alpha_threshold,
        "primary_missingness_threshold": value.primary_missingness_threshold,
        "completion_threshold": value.completion_threshold,
        "minimum_valid_raters_per_unit": value.minimum_valid_raters_per_unit,
        "planned_raters_per_unit": value.planned_raters_per_unit,
        "bootstrap_samples": value.bootstrap_samples,
        "complete_group_seed": value.complete_group_seed,
        "hierarchical_nested_session_seed": value.hierarchical_nested_session_seed,
        "confidence_level": value.confidence_level,
        "gate_order": list(GATE_ORDER),
    }


def _canonical_bytes(value: object) -> bytes:
    try:
        return (
            json.dumps(
                value,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise _failure("canonical_json") from exc


def _signed_result_bytes(value: Mapping[str, object]) -> tuple[bytes, str]:
    unsigned = dict(value)
    if "replay_signature_sha256" in unsigned:
        raise _failure("signature_contract")
    first = _canonical_bytes(unsigned)
    second = _canonical_bytes(unsigned)
    if first != second:
        raise _failure("canonical_replay")
    signature = hashlib.sha256(first).hexdigest()
    return _canonical_bytes({**unsigned, "replay_signature_sha256": signature}), signature


def verify_canonical_result(raw: object) -> bool:
    if type(raw) is not bytes:
        return False
    try:
        payload = json.loads(raw)
        if type(payload) is not dict:
            return False
        signature = payload.pop("replay_signature_sha256", None)
        if type(signature) is not str or re.fullmatch(r"[0-9a-f]{64}", signature) is None:
            return False
        return (
            hashlib.sha256(_canonical_bytes(payload)).hexdigest() == signature
            and _canonical_bytes({**payload, "replay_signature_sha256": signature}) == raw
        )
    except (AnnotationStudyError, TypeError, ValueError):
        return False


def _validated_public_manifest(value: object) -> StudyManifest:
    if type(value) is not dict or set(value) != {
        "schema_version",
        "mechanical_test_only",
        "human_study_authorized",
        "primary_alpha_threshold",
        "primary_missingness_threshold",
        "completion_threshold",
        "minimum_valid_raters_per_unit",
        "planned_raters_per_unit",
        "bootstrap_samples",
        "complete_group_seed",
        "hierarchical_nested_session_seed",
        "confidence_level",
        "gate_order",
    }:
        raise _failure("run_contract")
    if value["gate_order"] != list(GATE_ORDER):
        raise _failure("run_contract")
    try:
        return StudyManifest(
            schema_version=value["schema_version"],
            mechanical_test_only=value["mechanical_test_only"],
            human_study_authorized=value["human_study_authorized"],
            primary_alpha_threshold=value["primary_alpha_threshold"],
            primary_missingness_threshold=value["primary_missingness_threshold"],
            completion_threshold=value["completion_threshold"],
            minimum_valid_raters_per_unit=value["minimum_valid_raters_per_unit"],
            planned_raters_per_unit=value["planned_raters_per_unit"],
            bootstrap_samples=value["bootstrap_samples"],
            complete_group_seed=value["complete_group_seed"],
            hierarchical_nested_session_seed=value["hierarchical_nested_session_seed"],
            confidence_level=value["confidence_level"],
        )
    except (KeyError, AnnotationStudyError, TypeError, ValueError) as exc:
        raise _failure("run_contract") from exc


def _validated_metric_public(
    value: object,
    *,
    allowed_na_reasons: frozenset[str],
    bounded_zero_one: bool,
) -> tuple[bool, float | None]:
    if type(value) is not dict or set(value) != {"status", "value", "reason"}:
        raise _failure("run_contract")
    status = value["status"]
    metric_value = value["value"]
    reason = value["reason"]
    if status == annotation.MetricStatus.OBSERVED.value:
        if (
            type(metric_value) is not float
            or not math.isfinite(metric_value)
            or metric_value > 1.0
            or (bounded_zero_one and metric_value < 0.0)
            or reason is not None
        ):
            raise _failure("run_contract")
        return True, metric_value
    if (
        status != annotation.MetricStatus.NOT_APPLICABLE.value
        or metric_value is not None
        or type(reason) is not str
        or reason not in allowed_na_reasons
    ):
        raise _failure("run_contract")
    return False, None


def _validate_summary_public(value: object, *, expected_total: int) -> None:
    expected_keys = {
        "status",
        "defined_count",
        "total_count",
        "mean",
        "median",
        "minimum",
        "maximum",
        "reason",
    }
    if type(value) is not dict or set(value) != expected_keys:
        raise _failure("run_contract")
    defined = value["defined_count"]
    total = value["total_count"]
    if (
        type(defined) is not int
        or type(total) is not int
        or total != expected_total
        or not 0 <= defined <= total
    ):
        raise _failure("run_contract")
    numbers = tuple(value[name] for name in ("mean", "median", "minimum", "maximum"))
    if value["status"] == annotation.MetricStatus.OBSERVED.value:
        if (
            defined < 1
            or value["reason"] is not None
            or any(type(item) is not float or not math.isfinite(item) for item in numbers)
        ):
            raise _failure("run_contract")
        mean, median, minimum, maximum = numbers
        assert type(mean) is float
        assert type(median) is float
        assert type(minimum) is float
        assert type(maximum) is float
        if not minimum <= mean <= maximum or not minimum <= median <= maximum or maximum > 1.0:
            raise _failure("run_contract")
    elif (
        value["status"] != annotation.MetricStatus.NOT_APPLICABLE.value
        or defined != 0
        or any(item is not None for item in numbers)
        or value["reason"]
        != annotation.NotApplicableReason.NO_DEFINED_PAIRWISE_VALUES.value
    ):
        raise _failure("run_contract")


def _validate_interval_public(
    value: object,
    *,
    samples: int,
    bounded_zero_one: bool,
) -> None:
    expected_keys = {
        "status",
        "lower",
        "upper",
        "defined_samples",
        "total_samples",
        "reason",
    }
    if type(value) is not dict or set(value) != expected_keys:
        raise _failure("run_contract")
    defined = value["defined_samples"]
    total = value["total_samples"]
    if (
        type(defined) is not int
        or type(total) is not int
        or total != samples
        or not 0 <= defined <= total
    ):
        raise _failure("run_contract")
    if value["status"] == annotation.MetricStatus.OBSERVED.value:
        lower = value["lower"]
        upper = value["upper"]
        if (
            defined < 1
            or type(lower) is not float
            or type(upper) is not float
            or not math.isfinite(lower)
            or not math.isfinite(upper)
            or lower > upper
            or upper > 1.0
            or (bounded_zero_one and lower < 0.0)
            or value["reason"] is not None
        ):
            raise _failure("run_contract")
    elif (
        value["status"] != annotation.MetricStatus.NOT_APPLICABLE.value
        or defined != 0
        or value["lower"] is not None
        or value["upper"] is not None
        or value["reason"] != annotation.NotApplicableReason.NO_BOOTSTRAP_VALUES.value
    ):
        raise _failure("run_contract")


def _validated_primary_metrics(
    value: object,
    *,
    evaluation_unit_count: int,
    eligible_annotation_count: int,
    eligible_annotator_count: int,
    minimum_eligible_raters_per_evaluation_unit: int,
) -> tuple[bool, float | None, float]:
    expected_keys = {
        "observed_agreement",
        "krippendorff_alpha_ordinal",
        "pairwise_quadratic_weighted_kappa",
        "label_distribution",
        "insufficient_context_count",
        "missingness_rate",
        "disagreement_matrix",
        "rating_count",
        "nonmissing_rating_count",
        "comparable_pair_count",
    }
    if type(value) is not dict or set(value) != expected_keys:
        raise _failure("run_contract")
    distribution = value["label_distribution"]
    matrix = value["disagreement_matrix"]
    integer_names = (
        "insufficient_context_count",
        "rating_count",
        "nonmissing_rating_count",
        "comparable_pair_count",
    )
    if (
        type(distribution) is not list
        or len(distribution) != 5
        or any(type(item) is not int or item < 0 for item in distribution)
        or type(matrix) is not list
        or len(matrix) != 5
        or any(
            type(row) is not list
            or len(row) != 5
            or any(type(item) is not int or item < 0 for item in row)
            for row in matrix
        )
        or any(type(value[name]) is not int or value[name] < 0 for name in integer_names)
        or type(value["missingness_rate"]) is not float
        or not math.isfinite(value["missingness_rate"])
        or not 0.0 <= value["missingness_rate"] <= 1.0
    ):
        raise _failure("run_contract")
    rating_count = value["rating_count"]
    nonmissing = value["nonmissing_rating_count"]
    missing = value["insufficient_context_count"]
    comparable = value["comparable_pair_count"]
    missingness = value["missingness_rate"]
    if (
        rating_count != eligible_annotation_count
        or rating_count
        < evaluation_unit_count * minimum_eligible_raters_per_evaluation_unit
        or nonmissing + missing != rating_count
        or sum(distribution) != nonmissing
        or missingness != (missing / rating_count if rating_count else 0.0)
        or any(matrix[row][column] != matrix[column][row] for row in range(5) for column in range(5))
        or sum(sum(row) for row in matrix) != 2 * comparable
    ):
        raise _failure("run_contract")
    observed_defined, observed_value = _validated_metric_public(
        value["observed_agreement"],
        allowed_na_reasons=frozenset(
            {annotation.NotApplicableReason.NO_COMPARABLE_RATINGS.value}
        ),
        bounded_zero_one=True,
    )
    diagonal = sum(matrix[index][index] for index in range(5))
    if diagonal % 2 != 0:
        raise _failure("run_contract")
    if comparable:
        if not observed_defined or observed_value != diagonal / (2 * comparable):
            raise _failure("run_contract")
    elif observed_defined:
        raise _failure("run_contract")
    alpha_defined, alpha_value = _validated_metric_public(
        value["krippendorff_alpha_ordinal"],
        allowed_na_reasons=frozenset(
            {
                annotation.NotApplicableReason.NO_COMPARABLE_RATINGS.value,
                annotation.NotApplicableReason.DEGENERATE_EXPECTED_DISAGREEMENT.value,
            }
        ),
        bounded_zero_one=False,
    )
    alpha_reason = value["krippendorff_alpha_ordinal"]["reason"]
    if (comparable == 0) != (
        not alpha_defined
        and alpha_reason == annotation.NotApplicableReason.NO_COMPARABLE_RATINGS.value
    ):
        raise _failure("run_contract")
    _validate_summary_public(
        value["pairwise_quadratic_weighted_kappa"],
        expected_total=eligible_annotator_count * (eligible_annotator_count - 1) // 2,
    )
    return alpha_defined, alpha_value, missingness


def _validate_bootstrap_public(value: object, manifest: StudyManifest) -> None:
    expected_keys = {
        "method",
        "unit_atomic_with_all_rater_labels",
        "fixed_draws_reused_across_metrics",
        "samples",
        "confidence_level",
        "complete_group_seed",
        "hierarchical_nested_session_seed",
        "intervals",
    }
    if (
        type(value) is not dict
        or set(value) != expected_keys
        or value["method"] != "complete_group_and_group_nested_session_percentile"
        or value["unit_atomic_with_all_rater_labels"] is not True
        or value["fixed_draws_reused_across_metrics"] is not True
        or value["samples"] != manifest.bootstrap_samples
        or value["confidence_level"] != manifest.confidence_level
        or value["complete_group_seed"] != manifest.complete_group_seed
        or value["hierarchical_nested_session_seed"]
        != manifest.hierarchical_nested_session_seed
        or type(value["intervals"]) is not dict
        or set(value["intervals"])
        != {"complete_group", "hierarchical_nested_session"}
    ):
        raise _failure("run_contract")
    expected_metrics = {
        "observed_agreement",
        "krippendorff_alpha_ordinal",
        "pairwise_quadratic_weighted_kappa_mean",
        "missingness_rate",
    }
    for intervals in value["intervals"].values():
        if type(intervals) is not dict or set(intervals) != expected_metrics:
            raise _failure("run_contract")
        for name, interval in intervals.items():
            _validate_interval_public(
                interval,
                samples=manifest.bootstrap_samples,
                bounded_zero_one=name in {"observed_agreement", "missingness_rate"},
            )


_RESULT_KEYS = frozenset(
    {
        "schema_version",
        "status",
        "evidence_kind",
        "human_evidence_available",
        "human_study_executed",
        "pilot_advancement_authorized",
        "manifest",
        "counts",
        "completion_rate",
        "primary_ordinal_metrics",
        "bootstrap",
        "pilot_gate_rehearsal",
        "mechanical_gates_passed",
        "replay_verified",
        "aggregate_privacy_verified",
        "external_call_count",
        "runtime_import_count",
        "runtime_call_count",
        "replay_signature_sha256",
    }
)


def _validate_payload_consistency(payload: Mapping[str, object]) -> bool:
    if type(payload) is not dict or set(payload) != _RESULT_KEYS:
        raise _failure("run_contract")
    manifest = _validated_public_manifest(payload["manifest"])
    counts = payload["counts"]
    gates = payload["pilot_gate_rehearsal"]
    if (
        type(counts) is not dict
        or set(counts)
        != {
            "evaluation_unit_count",
            "qualification_unit_count",
            "group_count",
            "nested_session_count",
            "submitted_annotation_count",
            "eligible_annotation_count",
            "excluded_annotation_count",
            "annotator_count",
            "eligible_annotator_count",
            "excluded_annotator_count",
            "minimum_eligible_raters_per_evaluation_unit",
            "participant_self_report_fabrication_count",
        }
        or any(type(item) is not int or item < 0 for item in counts.values())
        or type(gates) is not dict
        or set(gates) != set(GATE_ORDER)
        or any(type(item) is not bool for item in gates.values())
    ):
        raise _failure("run_contract")
    evaluation_units = counts["evaluation_unit_count"]
    groups = counts["group_count"]
    sessions = counts["nested_session_count"]
    submitted = counts["submitted_annotation_count"]
    eligible = counts["eligible_annotation_count"]
    excluded = counts["excluded_annotation_count"]
    annotators = counts["annotator_count"]
    eligible_annotators = counts["eligible_annotator_count"]
    excluded_annotators = counts["excluded_annotator_count"]
    minimum_raters = counts["minimum_eligible_raters_per_evaluation_unit"]
    if (
        evaluation_units < 1
        or not 1 <= groups <= sessions <= evaluation_units
        or eligible + excluded > submitted
        or not 1 <= eligible_annotators <= annotators
        or eligible_annotators + excluded_annotators > annotators
        or minimum_raters < 2
        or minimum_raters > eligible_annotators
        or counts["participant_self_report_fabrication_count"] != 0
    ):
        raise _failure("run_contract")
    expected_ratings = evaluation_units * manifest.planned_raters_per_unit
    if eligible > expected_ratings:
        raise _failure("run_contract")
    completion = payload["completion_rate"]
    if (
        type(completion) is not float
        or not math.isfinite(completion)
        or completion != eligible / expected_ratings
    ):
        raise _failure("run_contract")
    alpha_defined, alpha_value, missingness = _validated_primary_metrics(
        payload["primary_ordinal_metrics"],
        evaluation_unit_count=evaluation_units,
        eligible_annotation_count=eligible,
        eligible_annotator_count=eligible_annotators,
        minimum_eligible_raters_per_evaluation_unit=minimum_raters,
    )
    _validate_bootstrap_public(payload["bootstrap"], manifest)
    if (
        payload["aggregate_privacy_verified"] is not True
        or payload["external_call_count"] != 0
        or type(payload["external_call_count"]) is not int
        or payload["runtime_import_count"] != 0
        or type(payload["runtime_import_count"]) is not int
        or payload["runtime_call_count"] != 0
        or type(payload["runtime_call_count"]) is not int
        or type(payload["replay_verified"]) is not bool
    ):
        raise _failure("run_contract")
    expected_gates = {
        "primary_ordinal_alpha_at_least_threshold": (
            alpha_defined
            and type(alpha_value) is float
            and alpha_value >= manifest.primary_alpha_threshold
        ),
        "primary_missingness_at_most_threshold": (
            missingness <= manifest.primary_missingness_threshold
        ),
        "completion_at_least_threshold": completion >= manifest.completion_threshold,
        "minimum_valid_raters_met": (
            minimum_raters >= manifest.minimum_valid_raters_per_unit
        ),
        "participant_self_report_fabrication_count_equals_zero": True,
        "aggregate_privacy_verified": True,
        "exact_replay_verified": payload["replay_verified"],
        "external_call_count_equals_zero": True,
        "runtime_import_and_call_count_equals_zero": True,
    }
    if gates != expected_gates:
        raise _failure("run_contract")
    return all(expected_gates.values())


@dataclass(frozen=True, slots=True)
class StudyRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    mechanical_gates_passed: bool

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or type(self.result_sha256) is not str
            or re.fullmatch(r"[0-9a-f]{64}", self.result_sha256) is None
            or type(self.replay_signature_sha256) is not str
            or re.fullmatch(r"[0-9a-f]{64}", self.replay_signature_sha256) is None
            or type(self.mechanical_gates_passed) is not bool
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or not verify_canonical_result(self.result_bytes)
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        gates = payload.get("pilot_gate_rehearsal") if type(payload) is dict else None
        consistent_passed = _validate_payload_consistency(payload)
        if (
            type(gates) is not dict
            or set(gates) != set(GATE_ORDER)
            or any(type(value) is not bool for value in gates.values())
            or self.mechanical_gates_passed is not all(gates.values())
            or self.mechanical_gates_passed is not consistent_passed
            or payload.get("mechanical_gates_passed") is not self.mechanical_gates_passed
            or payload.get("status")
            != (
                "mechanical_rehearsal_passed"
                if self.mechanical_gates_passed
                else "mechanical_rehearsal_failed"
            )
            or payload.get("replay_signature_sha256") != self.replay_signature_sha256
            or payload.get("human_evidence_available") is not False
            or payload.get("pilot_advancement_authorized") is not False
            or payload.get("human_study_executed") is not False
            or payload.get("schema_version") != 1
            or payload.get("evidence_kind") != "invented_mechanical_test_only"
            or not aggregate_privacy_safe(payload)
        ):
            raise _failure("run_contract")


def _compose_rehearsal(
    bundle: annotation.AnnotationBundle,
    manifest: StudyManifest,
) -> StudyRun:
    if type(bundle) is not annotation.AnnotationBundle:
        raise _failure("input_contract")
    return _compose_rehearsal_view(mechanical_eligibility_view(bundle), manifest)


def _compose_rehearsal_view(
    view: MechanicalEligibilityView,
    manifest: StudyManifest,
) -> StudyRun:
    if type(view) is not MechanicalEligibilityView or type(manifest) is not StudyManifest:
        raise _failure("input_contract")
    manifest.__post_init__()
    view = _require_mechanical_view(view)
    bundle = view.bundle
    units = _evaluation_units(bundle)
    if not units:
        raise _failure("evaluation_units")
    audit = audit_mechanical_eligibility_view(view)
    rows = mechanical_ordinal_rows(view)
    metrics = annotation.compute_ordinal_agreement(rows)
    draws = build_bootstrap_draws(
        bundle,
        samples=manifest.bootstrap_samples,
        complete_group_seed=manifest.complete_group_seed,
        hierarchical_nested_session_seed=manifest.hierarchical_nested_session_seed,
    )
    intervals = bootstrap_intervals_for_view(
        view,
        draws,
        confidence_level=manifest.confidence_level,
    )
    second_metrics = annotation.compute_ordinal_agreement(mechanical_ordinal_rows(view))
    second_draws = build_bootstrap_draws(
        bundle,
        samples=manifest.bootstrap_samples,
        complete_group_seed=manifest.complete_group_seed,
        hierarchical_nested_session_seed=manifest.hierarchical_nested_session_seed,
    )
    second_intervals = bootstrap_intervals_for_view(
        view,
        second_draws,
        confidence_level=manifest.confidence_level,
    )
    replay_verified = (
        metrics == second_metrics and draws == second_draws and intervals == second_intervals
    )
    expected = len(units) * manifest.planned_raters_per_unit
    rows_per_unit: dict[str, int] = {unit.unit_token: 0 for unit in units}
    for unit_token, _annotator_token, _value in rows:
        rows_per_unit[unit_token] += 1
    if audit.eligible_annotation_count > expected or any(
        count > manifest.planned_raters_per_unit for count in rows_per_unit.values()
    ):
        raise _failure("planned_rater_overflow")
    completion = audit.eligible_annotation_count / expected
    alpha = metrics.krippendorff_alpha_ordinal
    gates = {
        "primary_ordinal_alpha_at_least_threshold": (
            alpha.status is annotation.MetricStatus.OBSERVED
            and alpha.value is not None
            and alpha.value >= manifest.primary_alpha_threshold
        ),
        "primary_missingness_at_most_threshold": (
            metrics.missingness_rate <= manifest.primary_missingness_threshold
        ),
        "completion_at_least_threshold": completion >= manifest.completion_threshold,
        "minimum_valid_raters_met": (
            audit.minimum_eligible_raters_per_evaluation_unit
            >= manifest.minimum_valid_raters_per_unit
        ),
        "participant_self_report_fabrication_count_equals_zero": (
            audit.participant_self_report_fabrication_count == 0
        ),
        "aggregate_privacy_verified": True,
        "exact_replay_verified": replay_verified,
        "external_call_count_equals_zero": True,
        "runtime_import_and_call_count_equals_zero": True,
    }
    passed = all(gates.values())
    report = {
        "schema_version": 1,
        "status": "mechanical_rehearsal_passed" if passed else "mechanical_rehearsal_failed",
        "evidence_kind": "invented_mechanical_test_only",
        "human_evidence_available": False,
        "human_study_executed": False,
        "pilot_advancement_authorized": False,
        "manifest": _manifest_public(manifest),
        "counts": {
            "evaluation_unit_count": audit.evaluation_unit_count,
            "qualification_unit_count": audit.qualification_unit_count,
            "group_count": len({unit.group_token for unit in units}),
            "nested_session_count": len({unit.session_token for unit in units}),
            "submitted_annotation_count": audit.submitted_annotation_count,
            "eligible_annotation_count": audit.eligible_annotation_count,
            "excluded_annotation_count": audit.excluded_annotation_count,
            "annotator_count": audit.annotator_count,
            "eligible_annotator_count": audit.eligible_annotator_count,
            "excluded_annotator_count": sum(
                1 for item in view.exclusion_audits if item.excluded
            ),
            "minimum_eligible_raters_per_evaluation_unit": (
                audit.minimum_eligible_raters_per_evaluation_unit
            ),
            "participant_self_report_fabrication_count": (
                audit.participant_self_report_fabrication_count
            ),
        },
        "completion_rate": completion,
        "primary_ordinal_metrics": {
            "observed_agreement": _metric_public(metrics.observed_agreement),
            "krippendorff_alpha_ordinal": _metric_public(
                metrics.krippendorff_alpha_ordinal
            ),
            "pairwise_quadratic_weighted_kappa": _summary_public(
                metrics.pairwise_quadratic_weighted_kappa
            ),
            "label_distribution": list(metrics.label_distribution),
            "insufficient_context_count": metrics.insufficient_context_count,
            "missingness_rate": metrics.missingness_rate,
            "disagreement_matrix": [list(row) for row in metrics.disagreement_matrix],
            "rating_count": metrics.rating_count,
            "nonmissing_rating_count": metrics.nonmissing_rating_count,
            "comparable_pair_count": metrics.comparable_pair_count,
        },
        "bootstrap": {
            "method": "complete_group_and_group_nested_session_percentile",
            "unit_atomic_with_all_rater_labels": True,
            "fixed_draws_reused_across_metrics": True,
            "samples": manifest.bootstrap_samples,
            "confidence_level": manifest.confidence_level,
            "complete_group_seed": manifest.complete_group_seed,
            "hierarchical_nested_session_seed": manifest.hierarchical_nested_session_seed,
            "intervals": {
                cluster: {
                    metric: _interval_public(interval)
                    for metric, interval in cluster_intervals.items()
                }
                for cluster, cluster_intervals in intervals.items()
            },
        },
        "pilot_gate_rehearsal": gates,
        "mechanical_gates_passed": passed,
        "replay_verified": replay_verified,
        "aggregate_privacy_verified": True,
        "external_call_count": 0,
        "runtime_import_count": 0,
        "runtime_call_count": 0,
    }
    if not aggregate_privacy_safe(report):
        raise _failure("aggregate_privacy")
    result_bytes, signature = _signed_result_bytes(report)
    return StudyRun(
        result_bytes,
        hashlib.sha256(result_bytes).hexdigest(),
        signature,
        passed,
    )


def _output_path(value: object) -> Path:
    try:
        raw = os.fspath(value)
    except TypeError as exc:
        raise _failure("output_path") from exc
    if type(raw) is not str or not raw or "\x00" in raw:
        raise _failure("output_path")
    return Path(os.path.abspath(os.path.normpath(raw)))


def _assert_no_symlink_components(path: Path) -> None:
    current = Path(path.anchor)
    for part in path.parts[1:-1]:
        current = current / part
        try:
            mode = current.lstat().st_mode
        except OSError as exc:
            raise _failure("unsafe_output") from exc
        if stat.S_ISLNK(mode):
            raise _failure("unsafe_output")


def _write_private_atomic(path_value: object, data: bytes) -> None:
    path = _output_path(path_value)
    if type(data) is not bytes:
        raise _failure("output_data")
    _assert_no_symlink_components(path)
    try:
        parent_mode = path.parent.lstat().st_mode
    except OSError as exc:
        raise _failure("unsafe_output") from exc
    if not stat.S_ISDIR(parent_mode) or path.is_symlink():
        raise _failure("unsafe_output")
    if path.exists():
        target_stat = path.lstat()
        if not stat.S_ISREG(target_stat.st_mode) or target_stat.st_nlink != 1:
            raise _failure("unsafe_output")
    temporary = path.parent / f".{path.name}.{secrets.token_hex(12)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = -1
    try:
        descriptor = os.open(temporary, flags, 0o600)
        view = memoryview(data)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("short write")
            view = view[written:]
        os.fchmod(descriptor, 0o600)
        os.fsync(descriptor)
        os.close(descriptor)
        descriptor = -1
        os.replace(temporary, path)
    except Exception as exc:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            temporary.unlink(missing_ok=True)
        except Exception:
            pass
        if isinstance(exc, AnnotationStudyError):
            raise
        raise _failure("output_write") from exc
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except Exception:
            pass


def run_in_memory_rehearsal(
    bundle: annotation.AnnotationBundle,
    manifest: StudyManifest,
    *,
    output_path: object | None = None,
) -> StudyRun:
    """Run invented mechanical labels only; never produce human evidence."""
    run = _compose_rehearsal(bundle, manifest)
    if output_path is not None:
        _write_private_atomic(output_path, run.result_bytes)
    return run


def run_in_memory_rehearsal_view(
    view: MechanicalEligibilityView,
    manifest: StudyManifest,
    *,
    output_path: object | None = None,
) -> StudyRun:
    """Run a typed invented exclusion view; never authorize human evidence."""

    run = _compose_rehearsal_view(view, manifest)
    if output_path is not None:
        _write_private_atomic(output_path, run.result_bytes)
    return run


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phase-12B offline annotation contract tooling (human study disabled)."
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--input")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    if args.execute:
        print(
            json.dumps(
                {
                    "status": "human_study_not_authorized",
                    "human_study_executed": False,
                    "human_evidence_available": False,
                },
                sort_keys=True,
            )
        )
        return 2
    print(
        json.dumps(
            {
                "status": "disabled",
                "human_study_executed": False,
                "human_evidence_available": False,
            },
            sort_keys=True,
        )
    )
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


__all__ = [
    "AnnotationStudyError",
    "BootstrapDraws",
    "GATE_ORDER",
    "IntervalValue",
    "MechanicalEligibilityView",
    "StudyManifest",
    "StudyRun",
    "audit_mechanical_eligibility_view",
    "aggregate_privacy_safe",
    "bootstrap_intervals",
    "bootstrap_intervals_for_view",
    "build_bootstrap_draws",
    "main",
    "mechanical_eligibility_view",
    "mechanical_ordinal_rows",
    "percentile",
    "run_in_memory_rehearsal",
    "run_in_memory_rehearsal_view",
    "verify_canonical_result",
]
