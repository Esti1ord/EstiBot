"""Privacy-minimized contracts and metrics for Phase-12 human annotation.

This module is deliberately offline and standard-library-only.  It validates
label exports that contain opaque identifiers and fixed labels; it never owns
stimulus text, participant identity, consent records, recruitment, or runtime
integration.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from enum import Enum, IntEnum
import math
import re
from typing import Iterable, Mapping, Sequence


class AnnotationError(ValueError):
    """Fixed, content-free validation failure."""


def _failure(code: str) -> AnnotationError:
    return AnnotationError(f"human_annotation:{code}")


class OrdinalLabel(Enum):
    VERY_LOW = 1
    LOW = 2
    MIXED = 3
    HIGH = 4
    VERY_HIGH = 5
    INSUFFICIENT_CONTEXT = "insufficient_context"


class FloorOpenness(str, Enum):
    CLOSED_DYAD = "closed_dyad"
    MOSTLY_CLOSED = "mostly_closed"
    MIXED = "mixed"
    MOSTLY_OPEN = "mostly_open"
    OPEN_GROUP = "open_group"
    UNCERTAIN = "uncertain"


class TernaryCue(str, Enum):
    ABSENT = "absent"
    PRESENT = "present"
    UNCERTAIN = "uncertain"


class LevelCue(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNCERTAIN = "uncertain"


class Confidence(IntEnum):
    VERY_LOW = 1
    LOW = 2
    MEDIUM = 3
    HIGH = 4
    VERY_HIGH = 5


class ReasonCode(str, Enum):
    FLOOR_CLOSED = "floor_closed"
    ACTIVE_DYAD = "active_dyad"
    FLOOR_OPEN = "floor_open"
    GROUP_INVITATION = "group_invitation"
    RECENT_REJECTION = "recent_rejection"
    AGENT_SATURATION = "agent_saturation"
    SPEAKER_CONCENTRATION = "speaker_concentration"
    SENSITIVITY_CONFLICT = "sensitivity_conflict"
    REOPENING_CUE = "reopening_cue"
    INSUFFICIENT_CONTEXT = "insufficient_context"


class SelfReportStatus(str, Enum):
    NOT_COLLECTED = "not_collected"
    DECLINED = "declined"
    ANSWERED = "answered"


class Partition(str, Enum):
    QUALIFICATION = "qualification"
    ONTOLOGY_PILOT = "ontology_pilot"
    CALIBRATION = "calibration"
    SELECTION = "selection"
    UNTOUCHED_EVALUATION = "untouched_evaluation"


class UnitPurpose(str, Enum):
    QUALIFICATION = "qualification"
    PILOT = "pilot"
    EVALUATION = "evaluation"


class TimestampBucket(str, Enum):
    EARLY_DAY = "early_day"
    MIDDAY = "midday"
    LATE_DAY = "late_day"
    OVERNIGHT = "overnight"


class ExclusionReason(str, Enum):
    QUALIFICATION_NOT_PASSED = "qualification_not_passed"
    ATTENTION_CHECK_FAILED = "attention_check_failed"
    INCOMPLETE_ASSIGNMENT = "incomplete_assignment"
    PREREGISTERED_QUALITY_FAILURE = "preregistered_quality_failure"


class MetricStatus(str, Enum):
    OBSERVED = "observed"
    NOT_APPLICABLE = "not_applicable"


class NotApplicableReason(str, Enum):
    NO_COMPARABLE_RATINGS = "no_comparable_ratings"
    DEGENERATE_EXPECTED_DISAGREEMENT = "degenerate_expected_disagreement"
    NO_DEFINED_PAIRWISE_VALUES = "no_defined_pairwise_values"
    NO_BOOTSTRAP_VALUES = "no_bootstrap_values"


_TOKEN_PATTERNS = {
    "study": re.compile(r"st_[0-9a-f]{32}"),
    "bundle": re.compile(r"bu_[0-9a-f]{32}"),
    "unit": re.compile(r"un_[0-9a-f]{32}"),
    "group": re.compile(r"gr_[0-9a-f]{32}"),
    "session": re.compile(r"se_[0-9a-f]{32}"),
    "annotator": re.compile(r"an_[0-9a-f]{32}"),
}
_SHA256 = re.compile(r"[0-9a-f]{64}")


def validate_opaque_token(value: object, kind: str) -> str:
    pattern = _TOKEN_PATTERNS.get(kind) if type(kind) is str else None
    if pattern is None or type(value) is not str or pattern.fullmatch(value) is None:
        raise _failure("opaque_token")
    return value


def _validate_sha256(value: object) -> str:
    if type(value) is not str or _SHA256.fullmatch(value) is None:
        raise _failure("fingerprint")
    return value


def _exact_enum(value: object, enum_type: type[Enum], code: str) -> None:
    if type(value) is not enum_type:
        raise _failure(code)


def _exact_tuple(value: object, item_type: type[object], code: str) -> tuple[object, ...]:
    if type(value) is not tuple or any(type(item) is not item_type for item in value):
        raise _failure(code)
    return value


@dataclass(frozen=True, slots=True)
class ParticipantSelfReport:
    """Future self-report placeholder; Phase-12B permits no reported value."""

    unit_token: str
    status: SelfReportStatus = SelfReportStatus.NOT_COLLECTED
    felt_interrupted: OrdinalLabel | None = None
    felt_pressured: OrdinalLabel | None = None
    felt_disrespected: OrdinalLabel | None = None
    felt_unsafe: OrdinalLabel | None = None

    def __post_init__(self) -> None:
        validate_opaque_token(self.unit_token, "unit")
        _exact_enum(self.status, SelfReportStatus, "self_report_status")
        if self.status is not SelfReportStatus.NOT_COLLECTED or any(
            getattr(self, field.name) is not None
            for field in fields(self)
            if field.name not in {"unit_token", "status"}
        ):
            raise _failure("self_report_not_collected_only")


@dataclass(frozen=True, slots=True)
class ExternalAnnotation:
    unit_token: str
    annotator_token: str
    partition: Partition
    group_token: str
    session_token: str
    structural_interruption_pressure: OrdinalLabel
    participation_appropriateness: OrdinalLabel
    floor_openness: FloorOpenness
    perceived_norm_violation_risk: OrdinalLabel
    observable_rejection: TernaryCue
    observable_agent_saturation: LevelCue
    observable_speaker_concentration: LevelCue
    observable_sensitivity_conflict: TernaryCue
    observable_reopening: TernaryCue
    confidence: Confidence
    reason_codes: tuple[ReasonCode, ...]

    def __post_init__(self) -> None:
        validate_opaque_token(self.unit_token, "unit")
        validate_opaque_token(self.annotator_token, "annotator")
        validate_opaque_token(self.group_token, "group")
        validate_opaque_token(self.session_token, "session")
        _exact_enum(self.partition, Partition, "partition")
        for name in (
            "structural_interruption_pressure",
            "participation_appropriateness",
            "perceived_norm_violation_risk",
        ):
            _exact_enum(getattr(self, name), OrdinalLabel, "ordinal_label")
        _exact_enum(self.floor_openness, FloorOpenness, "floor_openness")
        _exact_enum(self.observable_rejection, TernaryCue, "ternary_cue")
        _exact_enum(self.observable_agent_saturation, LevelCue, "level_cue")
        _exact_enum(self.observable_speaker_concentration, LevelCue, "level_cue")
        _exact_enum(self.observable_sensitivity_conflict, TernaryCue, "ternary_cue")
        _exact_enum(self.observable_reopening, TernaryCue, "ternary_cue")
        _exact_enum(self.confidence, Confidence, "confidence")
        codes = _exact_tuple(self.reason_codes, ReasonCode, "reason_codes")
        if len(codes) != len(set(codes)):
            raise _failure("reason_codes_duplicate")
        positions = {code: index for index, code in enumerate(ReasonCode)}
        if tuple(codes) != tuple(sorted(codes, key=positions.__getitem__)):
            raise _failure("reason_codes_order")


@dataclass(frozen=True, slots=True)
class AnnotationUnit:
    unit_token: str
    group_token: str
    session_token: str
    partition: Partition
    purpose: UnitPurpose
    annotation_round: int
    randomized_display_order: int
    timestamp_bucket: TimestampBucket
    stimulus_fingerprint_sha256: str
    mechanical_test_only: bool

    def __post_init__(self) -> None:
        validate_opaque_token(self.unit_token, "unit")
        validate_opaque_token(self.group_token, "group")
        validate_opaque_token(self.session_token, "session")
        _exact_enum(self.partition, Partition, "partition")
        _exact_enum(self.purpose, UnitPurpose, "unit_purpose")
        _exact_enum(self.timestamp_bucket, TimestampBucket, "timestamp_bucket")
        _validate_sha256(self.stimulus_fingerprint_sha256)
        if type(self.annotation_round) is not int or self.annotation_round < 1:
            raise _failure("annotation_round")
        if type(self.randomized_display_order) is not int or self.randomized_display_order < 0:
            raise _failure("display_order")
        if type(self.mechanical_test_only) is not bool:
            raise _failure("mechanical_test_only")
        expected_purpose = {
            Partition.QUALIFICATION: UnitPurpose.QUALIFICATION,
            Partition.ONTOLOGY_PILOT: UnitPurpose.PILOT,
            Partition.CALIBRATION: UnitPurpose.EVALUATION,
            Partition.SELECTION: UnitPurpose.EVALUATION,
            Partition.UNTOUCHED_EVALUATION: UnitPurpose.EVALUATION,
        }[self.partition]
        if self.purpose is not expected_purpose:
            raise _failure("partition_purpose")
        if self.purpose is UnitPurpose.QUALIFICATION and not self.mechanical_test_only:
            raise _failure("qualification_invented_only")


@dataclass(frozen=True, slots=True)
class AnnotationManifest:
    schema_version: int
    study_token: str
    bundle_token: str
    annotation_round: int
    mechanical_test_only: bool
    units: tuple[AnnotationUnit, ...]

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise _failure("manifest_schema")
        validate_opaque_token(self.study_token, "study")
        validate_opaque_token(self.bundle_token, "bundle")
        if type(self.annotation_round) is not int or self.annotation_round < 1:
            raise _failure("annotation_round")
        if type(self.mechanical_test_only) is not bool:
            raise _failure("mechanical_test_only")
        units = _exact_tuple(self.units, AnnotationUnit, "manifest_units")
        if not units:
            raise _failure("manifest_units")
        try:
            for unit in units:
                unit.__post_init__()
        except AnnotationError:
            raise
        except Exception as exc:
            raise _failure("nested_contract") from exc
        if any(unit.annotation_round != self.annotation_round for unit in units):
            raise _failure("annotation_round_mismatch")
        if any(unit.mechanical_test_only is not self.mechanical_test_only for unit in units):
            raise _failure("mechanical_manifest_mismatch")


@dataclass(frozen=True, slots=True)
class QualificationAudit:
    annotator_token: str
    invented_unit_count: int
    attention_check_count: int
    passed: bool
    mechanical_test_only: bool = True

    def __post_init__(self) -> None:
        validate_opaque_token(self.annotator_token, "annotator")
        if (
            type(self.invented_unit_count) is not int
            or self.invented_unit_count < 1
            or type(self.attention_check_count) is not int
            or not 0 <= self.attention_check_count <= self.invented_unit_count
            or type(self.passed) is not bool
            or self.mechanical_test_only is not True
        ):
            raise _failure("qualification_audit")


@dataclass(frozen=True, slots=True)
class ExclusionRuleSet:
    version: int
    frozen_before_labels_opened: bool
    allowed_reasons: tuple[ExclusionReason, ...]

    def __post_init__(self) -> None:
        if type(self.version) is not int or self.version != 1:
            raise _failure("exclusion_rules")
        if self.frozen_before_labels_opened is not True:
            raise _failure("exclusion_rules_not_frozen")
        reasons = _exact_tuple(self.allowed_reasons, ExclusionReason, "exclusion_rules")
        if not reasons or len(reasons) != len(set(reasons)):
            raise _failure("exclusion_rules")
        positions = {reason: index for index, reason in enumerate(ExclusionReason)}
        if tuple(reasons) != tuple(sorted(reasons, key=positions.__getitem__)):
            raise _failure("exclusion_rules_order")


@dataclass(frozen=True, slots=True)
class ExclusionAudit:
    annotator_token: str
    excluded: bool
    reasons: tuple[ExclusionReason, ...]
    labels_retained_for_audit: bool = True

    def __post_init__(self) -> None:
        validate_opaque_token(self.annotator_token, "annotator")
        if type(self.excluded) is not bool or self.labels_retained_for_audit is not True:
            raise _failure("exclusion_audit")
        reasons = _exact_tuple(self.reasons, ExclusionReason, "exclusion_audit")
        if len(reasons) != len(set(reasons)) or self.excluded is not bool(reasons):
            raise _failure("exclusion_audit")
        positions = {reason: index for index, reason in enumerate(ExclusionReason)}
        if tuple(reasons) != tuple(sorted(reasons, key=positions.__getitem__)):
            raise _failure("exclusion_audit")


@dataclass(frozen=True, slots=True)
class AnnotationBundle:
    manifest: AnnotationManifest
    annotations: tuple[ExternalAnnotation, ...]
    participant_self_reports: tuple[ParticipantSelfReport, ...]
    qualification_audits: tuple[QualificationAudit, ...]
    exclusion_rules: ExclusionRuleSet
    exclusion_audits: tuple[ExclusionAudit, ...]

    def __post_init__(self) -> None:
        if type(self.manifest) is not AnnotationManifest:
            raise _failure("bundle_manifest")
        _exact_tuple(self.annotations, ExternalAnnotation, "bundle_annotations")
        _exact_tuple(
            self.participant_self_reports,
            ParticipantSelfReport,
            "bundle_self_reports",
        )
        _exact_tuple(self.qualification_audits, QualificationAudit, "qualification_audits")
        if type(self.exclusion_rules) is not ExclusionRuleSet:
            raise _failure("exclusion_rules")
        _exact_tuple(self.exclusion_audits, ExclusionAudit, "exclusion_audits")
        _validate_bundle(self)


@dataclass(frozen=True, slots=True)
class BundleAudit:
    unit_count: int
    evaluation_unit_count: int
    qualification_unit_count: int
    submitted_annotation_count: int
    eligible_annotation_count: int
    excluded_annotation_count: int
    annotator_count: int
    eligible_annotator_count: int
    minimum_eligible_raters_per_evaluation_unit: int
    participant_self_report_fabrication_count: int

    def __post_init__(self) -> None:
        values = tuple(getattr(self, field.name) for field in fields(self))
        if any(type(value) is not int or value < 0 for value in values):
            raise _failure("bundle_audit")
        if (
            self.evaluation_unit_count + self.qualification_unit_count != self.unit_count
            or self.eligible_annotation_count > self.submitted_annotation_count
            or self.excluded_annotation_count > self.submitted_annotation_count
            or self.eligible_annotation_count + self.excluded_annotation_count
            > self.submitted_annotation_count
            or self.eligible_annotator_count > self.annotator_count
        ):
            raise _failure("bundle_audit")


def _unique_by_token(values: Iterable[object], attribute: str, code: str) -> dict[str, object]:
    indexed: dict[str, object] = {}
    for value in values:
        token = getattr(value, attribute)
        if token in indexed:
            raise _failure(code)
        indexed[token] = value
    return indexed


def _validate_bundle(bundle: AnnotationBundle) -> None:
    try:
        bundle.manifest.__post_init__()
        bundle.exclusion_rules.__post_init__()
        for value in bundle.manifest.units:
            value.__post_init__()
        for value in bundle.annotations:
            value.__post_init__()
        for value in bundle.participant_self_reports:
            value.__post_init__()
        for value in bundle.qualification_audits:
            value.__post_init__()
        for value in bundle.exclusion_audits:
            value.__post_init__()
    except AnnotationError:
        raise
    except Exception as exc:
        raise _failure("nested_contract") from exc
    units = _unique_by_token(bundle.manifest.units, "unit_token", "duplicate_unit")
    fingerprints: set[str] = set()
    group_partition: dict[str, Partition] = {}
    session_owner: dict[str, tuple[str, Partition]] = {}
    display_orders: set[tuple[Partition, int]] = set()
    for value in bundle.manifest.units:
        if value.stimulus_fingerprint_sha256 in fingerprints:
            raise _failure("duplicate_stimulus")
        fingerprints.add(value.stimulus_fingerprint_sha256)
        previous_partition = group_partition.setdefault(value.group_token, value.partition)
        if previous_partition is not value.partition:
            raise _failure("group_partition_isolation")
        owner = (value.group_token, value.partition)
        previous_owner = session_owner.setdefault(value.session_token, owner)
        if previous_owner != owner:
            raise _failure("session_isolation")
        display_key = (value.partition, value.randomized_display_order)
        if display_key in display_orders:
            raise _failure("display_order_duplicate")
        display_orders.add(display_key)

    qualification = _unique_by_token(
        bundle.qualification_audits,
        "annotator_token",
        "duplicate_qualification_audit",
    )
    exclusions = _unique_by_token(
        bundle.exclusion_audits,
        "annotator_token",
        "duplicate_exclusion_audit",
    )
    allowed_reasons = set(bundle.exclusion_rules.allowed_reasons)
    for audit in bundle.exclusion_audits:
        if not set(audit.reasons).issubset(allowed_reasons):
            raise _failure("exclusion_rule_mismatch")

    duplicates: set[tuple[str, str]] = set()
    annotations_by_unit: dict[str, list[ExternalAnnotation]] = {token: [] for token in units}
    all_annotators: set[str] = set()
    for annotation in bundle.annotations:
        unit = units.get(annotation.unit_token)
        if type(unit) is not AnnotationUnit:
            raise _failure("unknown_annotation_unit")
        if (
            annotation.partition is not unit.partition
            or annotation.group_token != unit.group_token
            or annotation.session_token != unit.session_token
        ):
            raise _failure("annotation_unit_mismatch")
        duplicate_key = (annotation.unit_token, annotation.annotator_token)
        if duplicate_key in duplicates:
            raise _failure("duplicate_unit_annotator")
        duplicates.add(duplicate_key)
        annotations_by_unit[annotation.unit_token].append(annotation)
        all_annotators.add(annotation.annotator_token)
        exclusion = exclusions.get(annotation.annotator_token)
        if type(exclusion) is not ExclusionAudit:
            raise _failure("missing_exclusion_audit")
        if unit.purpose is not UnitPurpose.QUALIFICATION:
            qualification_audit = qualification.get(annotation.annotator_token)
            if type(qualification_audit) is not QualificationAudit or not qualification_audit.passed:
                raise _failure("evaluation_annotator_not_qualified")

    if set(exclusions) != all_annotators:
        raise _failure("exclusion_audit_population")
    if set(qualification) != all_annotators:
        raise _failure("qualification_audit_population")
    for annotator_token, qualification_audit in qualification.items():
        exclusion_audit = exclusions[annotator_token]
        assert type(qualification_audit) is QualificationAudit
        assert type(exclusion_audit) is ExclusionAudit
        qualification_reason = (
            ExclusionReason.QUALIFICATION_NOT_PASSED in exclusion_audit.reasons
        )
        if qualification_audit.passed:
            if qualification_reason:
                raise _failure("qualification_exclusion_mismatch")
        elif not exclusion_audit.excluded or not qualification_reason:
            raise _failure("qualification_exclusion_mismatch")

    reports = _unique_by_token(
        bundle.participant_self_reports,
        "unit_token",
        "duplicate_self_report",
    )
    if not set(reports).issubset(units):
        raise _failure("unknown_self_report_unit")
    if any(units[token].purpose is UnitPurpose.QUALIFICATION for token in reports):
        raise _failure("qualification_self_report")

    for unit in bundle.manifest.units:
        unit_annotations = annotations_by_unit[unit.unit_token]
        if unit.purpose is UnitPurpose.QUALIFICATION:
            if not unit.mechanical_test_only:
                raise _failure("qualification_invented_only")
            continue
        eligible = {
            annotation.annotator_token
            for annotation in unit_annotations
            if not exclusions[annotation.annotator_token].excluded
        }
        if len(eligible) < 3:
            raise _failure("minimum_raters")


def audit_bundle(bundle: AnnotationBundle) -> BundleAudit:
    if type(bundle) is not AnnotationBundle:
        raise _failure("bundle_type")
    bundle.__post_init__()
    excluded_tokens = {
        audit.annotator_token for audit in bundle.exclusion_audits if audit.excluded
    }
    evaluation_units = tuple(
        unit for unit in bundle.manifest.units if unit.purpose is not UnitPurpose.QUALIFICATION
    )
    evaluation_tokens = {unit.unit_token for unit in evaluation_units}
    relevant = tuple(
        annotation for annotation in bundle.annotations if annotation.unit_token in evaluation_tokens
    )
    eligible = tuple(
        annotation for annotation in relevant if annotation.annotator_token not in excluded_tokens
    )
    per_unit = {
        token: len({item.annotator_token for item in eligible if item.unit_token == token})
        for token in evaluation_tokens
    }
    return BundleAudit(
        unit_count=len(bundle.manifest.units),
        evaluation_unit_count=len(evaluation_units),
        qualification_unit_count=len(bundle.manifest.units) - len(evaluation_units),
        submitted_annotation_count=len(bundle.annotations),
        eligible_annotation_count=len(eligible),
        excluded_annotation_count=len(relevant) - len(eligible),
        annotator_count=len({item.annotator_token for item in bundle.annotations}),
        eligible_annotator_count=len({item.annotator_token for item in eligible}),
        minimum_eligible_raters_per_evaluation_unit=min(per_unit.values()) if per_unit else 0,
        participant_self_report_fabrication_count=0,
    )


@dataclass(frozen=True, slots=True)
class MetricValue:
    status: MetricStatus
    value: float | None
    reason: NotApplicableReason | None

    def __post_init__(self) -> None:
        _exact_enum(self.status, MetricStatus, "metric_status")
        if self.status is MetricStatus.OBSERVED:
            if type(self.value) is not float or not math.isfinite(self.value) or self.reason is not None:
                raise _failure("metric_value")
        elif self.value is not None or type(self.reason) is not NotApplicableReason:
            raise _failure("metric_value")


@dataclass(frozen=True, slots=True)
class MetricSummary:
    status: MetricStatus
    defined_count: int
    total_count: int
    mean: float | None
    median: float | None
    minimum: float | None
    maximum: float | None
    reason: NotApplicableReason | None

    def __post_init__(self) -> None:
        _exact_enum(self.status, MetricStatus, "metric_status")
        if (
            type(self.defined_count) is not int
            or type(self.total_count) is not int
            or not 0 <= self.defined_count <= self.total_count
        ):
            raise _failure("metric_summary")
        values = (self.mean, self.median, self.minimum, self.maximum)
        if self.status is MetricStatus.OBSERVED:
            if self.defined_count < 1 or self.reason is not None or any(
                type(value) is not float or not math.isfinite(value) for value in values
            ):
                raise _failure("metric_summary")
            assert self.mean is not None
            assert self.median is not None
            assert self.minimum is not None
            assert self.maximum is not None
            if not (
                self.minimum <= self.mean <= self.maximum
                and self.minimum <= self.median <= self.maximum
            ):
                raise _failure("metric_summary")
        elif (
            self.defined_count != 0
            or any(value is not None for value in values)
            or type(self.reason) is not NotApplicableReason
        ):
            raise _failure("metric_summary")


@dataclass(frozen=True, slots=True)
class OrdinalAgreementMetrics:
    observed_agreement: MetricValue
    krippendorff_alpha_ordinal: MetricValue
    pairwise_quadratic_weighted_kappa: MetricSummary
    label_distribution: tuple[int, int, int, int, int]
    insufficient_context_count: int
    missingness_rate: float
    disagreement_matrix: tuple[tuple[int, int, int, int, int], ...]
    unit_count: int
    annotator_count: int
    rating_count: int
    nonmissing_rating_count: int
    comparable_pair_count: int

    def __post_init__(self) -> None:
        try:
            if type(self.observed_agreement) is MetricValue:
                self.observed_agreement.__post_init__()
            if type(self.krippendorff_alpha_ordinal) is MetricValue:
                self.krippendorff_alpha_ordinal.__post_init__()
            if type(self.pairwise_quadratic_weighted_kappa) is MetricSummary:
                self.pairwise_quadratic_weighted_kappa.__post_init__()
        except AnnotationError:
            raise
        except Exception as exc:
            raise _failure("nested_contract") from exc
        if (
            type(self.observed_agreement) is not MetricValue
            or type(self.krippendorff_alpha_ordinal) is not MetricValue
            or type(self.pairwise_quadratic_weighted_kappa) is not MetricSummary
            or type(self.label_distribution) is not tuple
            or len(self.label_distribution) != 5
            or any(type(value) is not int or value < 0 for value in self.label_distribution)
            or type(self.disagreement_matrix) is not tuple
            or len(self.disagreement_matrix) != 5
            or any(
                type(row) is not tuple
                or len(row) != 5
                or any(type(value) is not int or value < 0 for value in row)
                for row in self.disagreement_matrix
            )
            or type(self.missingness_rate) is not float
            or not math.isfinite(self.missingness_rate)
            or not 0.0 <= self.missingness_rate <= 1.0
            or any(
                type(value) is not int or value < 0
                for value in (
                    self.insufficient_context_count,
                    self.unit_count,
                    self.annotator_count,
                    self.rating_count,
                    self.nonmissing_rating_count,
                    self.comparable_pair_count,
                )
            )
            or sum(self.label_distribution) != self.nonmissing_rating_count
            or self.nonmissing_rating_count + self.insufficient_context_count
            != self.rating_count
            or sum(sum(row) for row in self.disagreement_matrix)
            != 2 * self.comparable_pair_count
            or self.missingness_rate
            != (
                self.insufficient_context_count / self.rating_count
                if self.rating_count
                else 0.0
            )
        ):
            raise _failure("agreement_metrics")
        diagonal = sum(
            self.disagreement_matrix[index][index] for index in range(5)
        )
        if diagonal % 2 != 0:
            raise _failure("agreement_metrics")
        if self.comparable_pair_count == 0:
            if (
                self.observed_agreement.status is not MetricStatus.NOT_APPLICABLE
                or self.observed_agreement.reason
                is not NotApplicableReason.NO_COMPARABLE_RATINGS
            ):
                raise _failure("agreement_metrics")
        elif (
            self.observed_agreement.status is not MetricStatus.OBSERVED
            or self.observed_agreement.value
            != diagonal / (2 * self.comparable_pair_count)
        ):
            raise _failure("agreement_metrics")


def _metric(value: float) -> MetricValue:
    return MetricValue(MetricStatus.OBSERVED, float(value), None)


def _na(reason: NotApplicableReason) -> MetricValue:
    return MetricValue(MetricStatus.NOT_APPLICABLE, None, reason)


def _ordinal_value(value: OrdinalLabel) -> int | None:
    if type(value) is not OrdinalLabel:
        raise _failure("ordinal_label")
    return value.value if type(value.value) is int else None


def _eligible_evaluation_annotations(bundle: AnnotationBundle) -> tuple[ExternalAnnotation, ...]:
    excluded = {item.annotator_token for item in bundle.exclusion_audits if item.excluded}
    unit_purpose = {item.unit_token: item.purpose for item in bundle.manifest.units}
    return tuple(
        item
        for item in bundle.annotations
        if unit_purpose[item.unit_token] is not UnitPurpose.QUALIFICATION
        and item.annotator_token not in excluded
    )


def ordinal_rows(
    bundle: AnnotationBundle,
    field_name: str = "structural_interruption_pressure",
) -> tuple[tuple[str, str, int | None], ...]:
    if type(bundle) is not AnnotationBundle or field_name not in {
        "structural_interruption_pressure",
        "participation_appropriateness",
        "perceived_norm_violation_risk",
    }:
        raise _failure("ordinal_field")
    bundle.__post_init__()
    return tuple(
        (item.unit_token, item.annotator_token, _ordinal_value(getattr(item, field_name)))
        for item in _eligible_evaluation_annotations(bundle)
    )


def _group_ratings(
    rows: Sequence[tuple[str, str, int | None]],
) -> tuple[dict[str, list[tuple[str, int | None]]], set[str]]:
    by_unit: dict[str, list[tuple[str, int | None]]] = {}
    annotators: set[str] = set()
    seen: set[tuple[str, str]] = set()
    for row in rows:
        if (
            type(row) is not tuple
            or len(row) != 3
            or type(row[0]) is not str
            or type(row[1]) is not str
            or (row[2] is not None and (type(row[2]) is not int or not 1 <= row[2] <= 5))
        ):
            raise _failure("ordinal_rows")
        key = (row[0], row[1])
        if key in seen:
            raise _failure("duplicate_unit_annotator")
        seen.add(key)
        by_unit.setdefault(row[0], []).append((row[1], row[2]))
        annotators.add(row[1])
    return by_unit, annotators


def _krippendorff_alpha(by_unit: Mapping[str, Sequence[tuple[str, int | None]]]) -> MetricValue:
    coincidence = [[0.0 for _ in range(5)] for _ in range(5)]
    for unit_ratings in by_unit.values():
        values = [value for _annotator, value in unit_ratings if value is not None]
        count = len(values)
        if count < 2:
            continue
        for left_index, left in enumerate(values):
            for right_index, right in enumerate(values):
                if left_index != right_index:
                    coincidence[left - 1][right - 1] += 1.0 / (count - 1)
    total = sum(sum(row) for row in coincidence)
    if total <= 1.0:
        return _na(NotApplicableReason.NO_COMPARABLE_RATINGS)
    marginals = [sum(row) for row in coincidence]

    # Krippendorff's ordinal difference uses the observed category marginals,
    # not the numeric 1--5 spacing used by quadratic-weighted kappa.
    distance: list[list[float]] = []
    for left in range(5):
        distance_row: list[float] = []
        for right in range(5):
            if left == right:
                distance_row.append(0.0)
                continue
            low, high = sorted((left, right))
            cumulative_rank = (
                sum(marginals[low : high + 1])
                - (marginals[low] + marginals[high]) / 2.0
            )
            distance_row.append(cumulative_rank * cumulative_rank)
        distance.append(distance_row)
    observed = sum(
        coincidence[left][right] * distance[left][right]
        for left in range(5)
        for right in range(5)
    ) / total
    expected_numerator = sum(
        marginals[left] * marginals[right] * distance[left][right]
        for left in range(5)
        for right in range(5)
    )
    expected = expected_numerator / (total * (total - 1.0))
    if expected <= 0.0:
        return _na(NotApplicableReason.DEGENERATE_EXPECTED_DISAGREEMENT)
    return _metric(1.0 - observed / expected)


def _quadratic_weighted_kappa(pairs: Sequence[tuple[int, int]]) -> float | None:
    if not pairs:
        return None
    observed = [[0 for _ in range(5)] for _ in range(5)]
    for left, right in pairs:
        observed[left - 1][right - 1] += 1
    count = len(pairs)
    left_marginal = [sum(row) for row in observed]
    right_marginal = [sum(observed[row][column] for row in range(5)) for column in range(5)]
    observed_disagreement = sum(
        observed[left][right] * ((left - right) / 4.0) ** 2
        for left in range(5)
        for right in range(5)
    ) / count
    expected_disagreement = sum(
        left_marginal[left]
        * right_marginal[right]
        / count
        * ((left - right) / 4.0) ** 2
        for left in range(5)
        for right in range(5)
    ) / count
    if expected_disagreement <= 0.0:
        return None
    return 1.0 - observed_disagreement / expected_disagreement


def _pairwise_kappa(
    by_unit: Mapping[str, Sequence[tuple[str, int | None]]],
    annotators: set[str],
) -> MetricSummary:
    ordered_annotators = sorted(annotators)
    values: list[float] = []
    total_pairs = 0
    for left_index, left in enumerate(ordered_annotators):
        for right in ordered_annotators[left_index + 1 :]:
            total_pairs += 1
            shared: list[tuple[int, int]] = []
            for ratings in by_unit.values():
                indexed = dict(ratings)
                left_value = indexed.get(left)
                right_value = indexed.get(right)
                if left_value is not None and right_value is not None:
                    shared.append((left_value, right_value))
            value = _quadratic_weighted_kappa(shared)
            if value is not None:
                values.append(value)
    if not values:
        return MetricSummary(
            MetricStatus.NOT_APPLICABLE,
            0,
            total_pairs,
            None,
            None,
            None,
            None,
            NotApplicableReason.NO_DEFINED_PAIRWISE_VALUES,
        )
    ordered = sorted(values)
    middle = len(ordered) // 2
    median = (
        ordered[middle]
        if len(ordered) % 2
        else (ordered[middle - 1] + ordered[middle]) / 2.0
    )
    return MetricSummary(
        MetricStatus.OBSERVED,
        len(values),
        total_pairs,
        float(sum(values) / len(values)),
        float(median),
        float(ordered[0]),
        float(ordered[-1]),
        None,
    )


def compute_ordinal_agreement(
    rows: Sequence[tuple[str, str, int | None]],
) -> OrdinalAgreementMetrics:
    by_unit, annotators = _group_ratings(rows)
    distribution = [0, 0, 0, 0, 0]
    missing = 0
    rating_count = 0
    agreeing = 0
    comparable = 0
    matrix = [[0 for _ in range(5)] for _ in range(5)]
    for ratings in by_unit.values():
        values = [value for _annotator, value in ratings]
        rating_count += len(values)
        for value in values:
            if value is None:
                missing += 1
            else:
                distribution[value - 1] += 1
        present = [value for value in values if value is not None]
        for left_index, left in enumerate(present):
            for right in present[left_index + 1 :]:
                comparable += 1
                if left == right:
                    agreeing += 1
                matrix[left - 1][right - 1] += 1
                matrix[right - 1][left - 1] += 1
    observed = (
        _metric(agreeing / comparable)
        if comparable
        else _na(NotApplicableReason.NO_COMPARABLE_RATINGS)
    )
    return OrdinalAgreementMetrics(
        observed_agreement=observed,
        krippendorff_alpha_ordinal=_krippendorff_alpha(by_unit),
        pairwise_quadratic_weighted_kappa=_pairwise_kappa(by_unit, annotators),
        label_distribution=tuple(distribution),  # type: ignore[arg-type]
        insufficient_context_count=missing,
        missingness_rate=float(missing / rating_count) if rating_count else 0.0,
        disagreement_matrix=tuple(tuple(row) for row in matrix),
        unit_count=len(by_unit),
        annotator_count=len(annotators),
        rating_count=rating_count,
        nonmissing_rating_count=rating_count - missing,
        comparable_pair_count=comparable,
    )


def compute_bundle_ordinal_agreement(
    bundle: AnnotationBundle,
    field_name: str = "structural_interruption_pressure",
) -> OrdinalAgreementMetrics:
    return compute_ordinal_agreement(ordinal_rows(bundle, field_name))


__all__ = [
    "AnnotationBundle",
    "AnnotationError",
    "AnnotationManifest",
    "AnnotationUnit",
    "BundleAudit",
    "Confidence",
    "ExclusionAudit",
    "ExclusionReason",
    "ExclusionRuleSet",
    "ExternalAnnotation",
    "FloorOpenness",
    "LevelCue",
    "MetricStatus",
    "MetricSummary",
    "MetricValue",
    "NotApplicableReason",
    "OrdinalAgreementMetrics",
    "OrdinalLabel",
    "ParticipantSelfReport",
    "Partition",
    "QualificationAudit",
    "ReasonCode",
    "SelfReportStatus",
    "TernaryCue",
    "TimestampBucket",
    "UnitPurpose",
    "audit_bundle",
    "compute_bundle_ordinal_agreement",
    "compute_ordinal_agreement",
    "ordinal_rows",
    "validate_opaque_token",
]
