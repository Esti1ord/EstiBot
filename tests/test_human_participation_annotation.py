from __future__ import annotations

from dataclasses import replace
import math

import pytest

from qq_hermes_bridge import human_participation_annotation as annotation


def _token(prefix: str, number: int) -> str:
    return f"{prefix}_{number:032x}"


def _unit(
    number: int,
    *,
    group: int = 1,
    session: int = 1,
    partition: annotation.Partition = annotation.Partition.ONTOLOGY_PILOT,
    purpose: annotation.UnitPurpose = annotation.UnitPurpose.PILOT,
    mechanical: bool = True,
) -> annotation.AnnotationUnit:
    return annotation.AnnotationUnit(
        unit_token=_token("un", number),
        group_token=_token("gr", group),
        session_token=_token("se", session),
        partition=partition,
        purpose=purpose,
        annotation_round=1,
        randomized_display_order=number,
        timestamp_bucket=annotation.TimestampBucket.MIDDAY,
        stimulus_fingerprint_sha256=f"{number:064x}",
        mechanical_test_only=mechanical,
    )


def _label(
    unit: annotation.AnnotationUnit,
    annotator: int,
    value: annotation.OrdinalLabel,
) -> annotation.ExternalAnnotation:
    return annotation.ExternalAnnotation(
        unit_token=unit.unit_token,
        annotator_token=_token("an", annotator),
        partition=unit.partition,
        group_token=unit.group_token,
        session_token=unit.session_token,
        structural_interruption_pressure=value,
        participation_appropriateness=value,
        floor_openness=annotation.FloorOpenness.MIXED,
        perceived_norm_violation_risk=value,
        observable_rejection=annotation.TernaryCue.ABSENT,
        observable_agent_saturation=annotation.LevelCue.LOW,
        observable_speaker_concentration=annotation.LevelCue.MEDIUM,
        observable_sensitivity_conflict=annotation.TernaryCue.UNCERTAIN,
        observable_reopening=annotation.TernaryCue.PRESENT,
        confidence=annotation.Confidence.HIGH,
        reason_codes=(annotation.ReasonCode.FLOOR_OPEN,),
    )


def _bundle(
    *,
    units: tuple[annotation.AnnotationUnit, ...] | None = None,
    annotations: tuple[annotation.ExternalAnnotation, ...] | None = None,
    excluded: tuple[int, ...] = (),
    planned_annotators: tuple[int, ...] = (1, 2, 3),
    mechanical: bool = True,
) -> annotation.AnnotationBundle:
    actual_units = units or (
        _unit(1, group=1, session=1, mechanical=mechanical),
        _unit(2, group=1, session=2, mechanical=mechanical),
        _unit(3, group=2, session=3, mechanical=mechanical),
        _unit(4, group=2, session=4, mechanical=mechanical),
    )
    if annotations is None:
        values = (
            annotation.OrdinalLabel.VERY_LOW,
            annotation.OrdinalLabel.LOW,
            annotation.OrdinalLabel.HIGH,
            annotation.OrdinalLabel.VERY_HIGH,
        )
        annotations = tuple(
            _label(unit, annotator, values[index])
            for index, unit in enumerate(actual_units)
            for annotator in planned_annotators
        )
    qualification = tuple(
        annotation.QualificationAudit(
            annotator_token=_token("an", annotator),
            invented_unit_count=3,
            attention_check_count=1,
            passed=True,
        )
        for annotator in planned_annotators
    )
    exclusion_audits = tuple(
        annotation.ExclusionAudit(
            annotator_token=_token("an", annotator),
            excluded=annotator in excluded,
            reasons=(
                (annotation.ExclusionReason.PREREGISTERED_QUALITY_FAILURE,)
                if annotator in excluded
                else ()
            ),
        )
        for annotator in planned_annotators
    )
    return annotation.AnnotationBundle(
        manifest=annotation.AnnotationManifest(
            schema_version=1,
            study_token=_token("st", 1),
            bundle_token=_token("bu", 1),
            annotation_round=1,
            mechanical_test_only=mechanical,
            units=actual_units,
        ),
        annotations=annotations,
        participant_self_reports=tuple(
            annotation.ParticipantSelfReport(unit.unit_token) for unit in actual_units
        ),
        qualification_audits=qualification,
        exclusion_rules=annotation.ExclusionRuleSet(
            version=1,
            frozen_before_labels_opened=True,
            allowed_reasons=tuple(annotation.ExclusionReason),
        ),
        exclusion_audits=exclusion_audits,
    )


def test_exact_enum_range_and_opaque_token_contracts_fail_closed() -> None:
    with pytest.raises(annotation.AnnotationError, match="human_annotation:opaque_token"):
        annotation.validate_opaque_token("123456789", "unit")
    with pytest.raises(annotation.AnnotationError, match="human_annotation:opaque_token"):
        annotation.validate_opaque_token("https://example.invalid", "unit")
    with pytest.raises(annotation.AnnotationError, match="human_annotation:opaque_token"):
        annotation.validate_opaque_token(_token("an", 1), "unit")
    unit = _unit(1)
    valid = _label(unit, 1, annotation.OrdinalLabel.MIXED)
    with pytest.raises(annotation.AnnotationError, match="human_annotation:ordinal_label"):
        replace(valid, structural_interruption_pressure=3)  # type: ignore[arg-type]
    with pytest.raises(annotation.AnnotationError, match="human_annotation:confidence"):
        replace(valid, confidence=4)  # type: ignore[arg-type]
    with pytest.raises(annotation.AnnotationError, match="human_annotation:reason_codes_order"):
        replace(
            valid,
            reason_codes=(
                annotation.ReasonCode.REOPENING_CUE,
                annotation.ReasonCode.FLOOR_CLOSED,
            ),
        )

    forged_unit = object.__new__(annotation.AnnotationUnit)
    for name in annotation.AnnotationUnit.__dataclass_fields__:
        object.__setattr__(forged_unit, name, getattr(unit, name))
    object.__setattr__(forged_unit, "group_token", "not-an-opaque-token")
    with pytest.raises(annotation.AnnotationError, match="human_annotation:opaque_token"):
        annotation.AnnotationManifest(
            schema_version=1,
            study_token=_token("st", 1),
            bundle_token=_token("bu", 1),
            annotation_round=1,
            mechanical_test_only=True,
            units=(forged_unit,),
        )


def test_insufficient_context_is_missing_not_midpoint() -> None:
    rows = (
        ("u1", "a1", 3),
        ("u1", "a2", None),
        ("u1", "a3", 3),
    )
    metrics = annotation.compute_ordinal_agreement(rows)
    assert metrics.label_distribution == (0, 0, 2, 0, 0)
    assert metrics.insufficient_context_count == 1
    assert metrics.nonmissing_rating_count == 2
    assert metrics.missingness_rate == pytest.approx(1 / 3)
    assert metrics.observed_agreement.value == 1.0


def test_participant_self_report_is_isolated_and_not_collectable() -> None:
    report = annotation.ParticipantSelfReport(_token("un", 1))
    assert report.status is annotation.SelfReportStatus.NOT_COLLECTED
    assert report.felt_interrupted is None
    with pytest.raises(
        annotation.AnnotationError,
        match="human_annotation:self_report_not_collected_only",
    ):
        replace(report, status=annotation.SelfReportStatus.DECLINED)
    with pytest.raises(
        annotation.AnnotationError,
        match="human_annotation:self_report_not_collected_only",
    ):
        replace(report, felt_interrupted=annotation.OrdinalLabel.HIGH)
    assert "participant" not in {field.name for field in annotation.ExternalAnnotation.__dataclass_fields__.values()}


def test_duplicate_annotation_and_minimum_three_valid_raters_are_rejected() -> None:
    base = _bundle()
    with pytest.raises(
        annotation.AnnotationError,
        match="human_annotation:duplicate_unit_annotator",
    ):
        replace(base, annotations=(*base.annotations, base.annotations[0]))
    with pytest.raises(annotation.AnnotationError, match="human_annotation:minimum_raters"):
        _bundle(excluded=(3,))


def test_partition_group_session_and_annotation_links_are_isolated() -> None:
    base = _bundle()
    broken = replace(base.annotations[0], partition=annotation.Partition.CALIBRATION)
    with pytest.raises(annotation.AnnotationError, match="human_annotation:annotation_unit_mismatch"):
        replace(base, annotations=(broken, *base.annotations[1:]))

    units = list(base.manifest.units)
    units[1] = replace(
        units[1],
        partition=annotation.Partition.CALIBRATION,
        purpose=annotation.UnitPurpose.EVALUATION,
    )
    rewritten = tuple(
        replace(item, partition=annotation.Partition.CALIBRATION)
        if item.unit_token == units[1].unit_token
        else item
        for item in base.annotations
    )
    with pytest.raises(annotation.AnnotationError, match="human_annotation:group_partition_isolation"):
        _bundle(units=tuple(units), annotations=rewritten)

    units = list(base.manifest.units)
    units[2] = replace(units[2], session_token=units[0].session_token)
    rewritten = tuple(
        replace(item, session_token=units[0].session_token)
        if item.unit_token == units[2].unit_token
        else item
        for item in base.annotations
    )
    with pytest.raises(annotation.AnnotationError, match="human_annotation:session_isolation"):
        _bundle(units=tuple(units), annotations=rewritten)


def test_qualification_and_exclusion_audits_are_fail_closed_and_retained() -> None:
    base = _bundle(planned_annotators=(1, 2, 3, 4), excluded=(4,))
    audit = annotation.audit_bundle(base)
    assert audit.eligible_annotation_count == 12
    assert audit.excluded_annotation_count == 4
    assert audit.minimum_eligible_raters_per_evaluation_unit == 3
    assert audit.participant_self_report_fabrication_count == 0

    bad_qualification = tuple(
        replace(item, passed=False) if item.annotator_token == _token("an", 1) else item
        for item in base.qualification_audits
    )
    with pytest.raises(
        annotation.AnnotationError,
        match="human_annotation:evaluation_annotator_not_qualified",
    ):
        replace(base, qualification_audits=bad_qualification)
    with pytest.raises(annotation.AnnotationError, match="human_annotation:exclusion_rules_not_frozen"):
        replace(base.exclusion_rules, frozen_before_labels_opened=False)
    narrowed_rules = annotation.ExclusionRuleSet(
        version=1,
        frozen_before_labels_opened=True,
        allowed_reasons=(annotation.ExclusionReason.ATTENTION_CHECK_FAILED,),
    )
    with pytest.raises(annotation.AnnotationError, match="human_annotation:exclusion_rule_mismatch"):
        replace(base, exclusion_rules=narrowed_rules)

    contradictory_exclusions = tuple(
        replace(
            item,
            excluded=True,
            reasons=(annotation.ExclusionReason.QUALIFICATION_NOT_PASSED,),
        )
        if item.annotator_token == _token("an", 4)
        else item
        for item in base.exclusion_audits
    )
    with pytest.raises(
        annotation.AnnotationError,
        match="human_annotation:qualification_exclusion_mismatch",
    ):
        replace(base, exclusion_audits=contradictory_exclusions)


def test_qualification_units_never_enter_evaluation_metrics() -> None:
    evaluation = _bundle()
    qualification_unit = _unit(
        90,
        group=90,
        session=90,
        partition=annotation.Partition.QUALIFICATION,
        purpose=annotation.UnitPurpose.QUALIFICATION,
    )
    qualification_labels = tuple(
        _label(qualification_unit, annotator, annotation.OrdinalLabel.VERY_HIGH)
        for annotator in (1, 2, 3)
    )
    with_qualification = replace(
        evaluation,
        manifest=replace(
            evaluation.manifest,
            units=(*evaluation.manifest.units, qualification_unit),
        ),
        annotations=(*evaluation.annotations, *qualification_labels),
    )
    assert annotation.compute_bundle_ordinal_agreement(with_qualification) == (
        annotation.compute_bundle_ordinal_agreement(evaluation)
    )


def test_known_observed_agreement_alpha_and_weighted_kappa_examples() -> None:
    perfect = tuple(
        (unit, annotator, value)
        for unit, value in (("u1", 1), ("u2", 5))
        for annotator in ("a1", "a2", "a3")
    )
    metrics = annotation.compute_ordinal_agreement(perfect)
    assert metrics.observed_agreement.value == 1.0
    assert metrics.krippendorff_alpha_ordinal.value == 1.0
    assert metrics.pairwise_quadratic_weighted_kappa.mean == 1.0

    reverse = tuple(
        (f"u{index}", annotator, value)
        for index, (left, right) in enumerate(zip(range(1, 6), range(5, 0, -1)), start=1)
        for annotator, value in (("a1", left), ("a2", right))
    )
    reversed_metrics = annotation.compute_ordinal_agreement(reverse)
    assert reversed_metrics.observed_agreement.value == pytest.approx(0.2)
    assert reversed_metrics.pairwise_quadratic_weighted_kappa.mean == pytest.approx(-1.0)
    assert reversed_metrics.disagreement_matrix[0][4] == 2
    assert reversed_metrics.disagreement_matrix[4][0] == 2

    repeated_disagreement = annotation.compute_ordinal_agreement(
        (
            ("u1", "a1", 1),
            ("u1", "a2", 2),
            ("u2", "a1", 1),
            ("u2", "a2", 2),
        )
    )
    assert repeated_disagreement.krippendorff_alpha_ordinal.value == pytest.approx(-0.5)


def test_degenerate_metrics_return_typed_not_applicable_without_majority_gold() -> None:
    metrics = annotation.compute_ordinal_agreement(
        (("u1", "a1", 3), ("u1", "a2", 3), ("u1", "a3", None))
    )
    assert metrics.krippendorff_alpha_ordinal.status is annotation.MetricStatus.NOT_APPLICABLE
    assert metrics.krippendorff_alpha_ordinal.reason is annotation.NotApplicableReason.DEGENERATE_EXPECTED_DISAGREEMENT
    assert metrics.pairwise_quadratic_weighted_kappa.status is annotation.MetricStatus.NOT_APPLICABLE
    assert not hasattr(metrics, "majority_gold")
    assert all(math.isfinite(value) for value in (metrics.missingness_rate,))
