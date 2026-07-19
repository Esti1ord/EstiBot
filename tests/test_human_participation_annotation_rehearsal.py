from __future__ import annotations

import ast
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import human_participation_annotation as annotation
from qq_hermes_bridge import human_participation_annotation_rehearsal as rehearsal
from qq_hermes_bridge import human_participation_annotation_study as study


def _primary(view: study.MechanicalEligibilityView) -> dict[tuple[str, str], object]:
    return {
        (item.unit_token, item.annotator_token): item.structural_interruption_pressure
        for item in view.bundle.annotations
    }


def test_exact_topology_and_only_preregistered_condition_differences() -> None:
    views = rehearsal.build_condition_views()
    assert tuple(views) == rehearsal.CONDITION_ORDER
    reference = views[rehearsal.CONDITION_ORDER[0]]
    evaluation = tuple(
        item
        for item in reference.bundle.manifest.units
        if item.purpose is annotation.UnitPurpose.EVALUATION
    )
    qualification = tuple(
        item
        for item in reference.bundle.manifest.units
        if item.purpose is annotation.UnitPurpose.QUALIFICATION
    )
    assert len(evaluation) == 24
    assert len(qualification) == 6
    assert len({item.group_token for item in evaluation}) == 6
    assert len({item.session_token for item in evaluation}) == 12
    assert all(
        sum(item.session_token == session for item in evaluation) == 2
        for session in {item.session_token for item in evaluation}
    )
    assert all(
        sum(item.group_token == group for item in evaluation) == 4
        for group in {item.group_token for item in evaluation}
    )
    assert len(reference.bundle.annotations) == 72
    assert len({item.annotator_token for item in reference.bundle.annotations}) == 3
    assert all(item.status is annotation.SelfReportStatus.NOT_COLLECTED for item in reference.bundle.participant_self_reports)

    for view in views.values():
        assert view.bundle.manifest.units == reference.bundle.manifest.units
        assert len(view.bundle.annotations) == 72
        for current, baseline in zip(view.bundle.annotations, reference.bundle.annotations):
            assert current.participation_appropriateness is baseline.participation_appropriateness
            assert current.perceived_norm_violation_risk is baseline.perceived_norm_violation_risk
            assert current.floor_openness is baseline.floor_openness
            assert current.reason_codes == baseline.reason_codes

    m0 = _primary(views["m0_clean_unanimous"])
    m1 = _primary(views["m1_adjacent_disagreement"])
    m2 = _primary(views["m2_extreme_disagreement"])
    m3 = _primary(views["m3_typed_missing"])
    m4 = _primary(views["m4_qualification_exclusion"])
    third = f"an_{3:032x}"
    adjacent = {1: 2, 2: 3, 3: 4, 4: 3, 5: 4}
    reverse = {1: 5, 2: 4, 3: 3, 4: 2, 5: 1}
    for unit_index, unit in enumerate(evaluation):
        for annotator_index in (1, 2, 3):
            annotator = f"an_{annotator_index:032x}"
            key = (unit.unit_token, annotator)
            base = m0[key]
            assert m4[key] is base
            if annotator != third:
                assert m1[key] is base
                assert m2[key] is base
                assert m3[key] is base
            else:
                assert m1[key].value == adjacent[base.value]
                assert m2[key].value == reverse[base.value]
                assert m3[key] is (
                    annotation.OrdinalLabel.INSUFFICIENT_CONTEXT
                    if unit_index < 12
                    else base
                )

    m4_view = views["m4_qualification_exclusion"]
    assert [item.annotator_token for item in m4_view.qualification_audits if not item.passed] == [third]
    excluded = [item for item in m4_view.exclusion_audits if item.excluded]
    assert len(excluded) == 1
    assert excluded[0].annotator_token == third
    assert excluded[0].reasons == (
        annotation.ExclusionReason.QUALIFICATION_NOT_PASSED,
    )


def test_exact_metrics_gate_pattern_missing_and_exclusion_counts() -> None:
    run = rehearsal.compose_mechanical_rehearsal("0" * 40)
    payload = json.loads(run.result_bytes)
    assert run.directional_gates_passed is True
    assert payload["cross_gate_order"] == list(rehearsal.CROSS_GATE_ORDER)
    assert all(payload["cross_condition_directional_gates"].values())
    assert payload["human_evidence_available"] is False
    assert payload["human_study_executed"] is False
    assert payload["pilot_advancement_authorized"] is False
    assert payload["tracked_rehearsal_executed"] is False
    assert all(payload[name] == 0 for name in (
        "participant_self_report_fabrication_count",
        "external_call_count",
        "runtime_import_count",
        "runtime_call_count",
        "network_call_count",
        "model_call_count",
        "search_call_count",
        "qq_call_count",
    ))

    conditions = {
        name: entry["aggregate"] for name, entry in payload["conditions"].items()
    }
    m0 = conditions["m0_clean_unanimous"]
    m1 = conditions["m1_adjacent_disagreement"]
    m2 = conditions["m2_extreme_disagreement"]
    m3 = conditions["m3_typed_missing"]
    m4 = conditions["m4_qualification_exclusion"]
    assert m0["mechanical_gates_passed"] is True
    assert all(m0["pilot_gate_rehearsal"].values())
    assert m1["mechanical_gates_passed"] is True
    assert m1["primary_ordinal_metrics"]["observed_agreement"]["value"] == pytest.approx(1 / 3)
    assert m2["mechanical_gates_passed"] is False
    assert m2["primary_ordinal_metrics"]["krippendorff_alpha_ordinal"]["value"] <= m1["primary_ordinal_metrics"]["krippendorff_alpha_ordinal"]["value"]
    assert m2["primary_ordinal_metrics"]["pairwise_quadratic_weighted_kappa"]["mean"] <= m1["primary_ordinal_metrics"]["pairwise_quadratic_weighted_kappa"]["mean"]

    assert m3["primary_ordinal_metrics"]["insufficient_context_count"] == 12
    assert m3["primary_ordinal_metrics"]["rating_count"] == 72
    assert m3["primary_ordinal_metrics"]["nonmissing_rating_count"] == 60
    assert m3["primary_ordinal_metrics"]["missingness_rate"] == pytest.approx(1 / 6)
    assert sum(m3["primary_ordinal_metrics"]["label_distribution"]) == 60
    assert m3["primary_ordinal_metrics"]["label_distribution"][2] == 13
    assert {
        key
        for key in study.GATE_ORDER
        if m0["pilot_gate_rehearsal"][key] is not m3["pilot_gate_rehearsal"][key]
    } == {"primary_missingness_at_most_threshold"}

    assert m4["counts"]["submitted_annotation_count"] == 72
    assert m4["counts"]["eligible_annotation_count"] == 48
    assert m4["counts"]["excluded_annotation_count"] == 24
    assert m4["counts"]["eligible_annotator_count"] == 2
    assert m4["counts"]["excluded_annotator_count"] == 1
    assert m4["counts"]["minimum_eligible_raters_per_evaluation_unit"] == 2
    assert m4["completion_rate"] == pytest.approx(2 / 3)
    assert {
        key
        for key in study.GATE_ORDER
        if m0["pilot_gate_rehearsal"][key] is not m4["pilot_gate_rehearsal"][key]
    } == {"completion_at_least_threshold", "minimum_valid_raters_met"}
    assert m4["primary_ordinal_metrics"]["observed_agreement"]["value"] == 1.0

    with pytest.raises(TypeError):
        rehearsal.compose_mechanical_rehearsal(  # type: ignore[call-arg]
            "0" * 40,
            tracked_rehearsal_executed=True,
        )


def test_mechanical_view_cannot_drop_below_the_frozen_two_rater_condition() -> None:
    view = rehearsal.build_condition_views()["m4_qualification_exclusion"]
    second = f"an_{2:032x}"
    qualification = tuple(
        replace(item, passed=False) if item.annotator_token == second else item
        for item in view.qualification_audits
    )
    exclusions = tuple(
        replace(
            item,
            excluded=True,
            reasons=(annotation.ExclusionReason.QUALIFICATION_NOT_PASSED,),
        )
        if item.annotator_token == second
        else item
        for item in view.exclusion_audits
    )
    one_rater_view = study.mechanical_eligibility_view(
        view.bundle,
        qualification_audits=qualification,
        exclusion_audits=exclusions,
    )
    with pytest.raises(
        study.AnnotationStudyError,
        match="human_annotation_study:eligibility_view_minimum_raters",
    ):
        study.run_in_memory_rehearsal_view(one_rater_view, study.StudyManifest())


def test_bootstrap_contract_is_fixed_reused_and_deterministic() -> None:
    views = rehearsal.build_condition_views()
    manifest = study.StudyManifest()
    first = study.build_bootstrap_draws(
        views[rehearsal.CONDITION_ORDER[0]].bundle,
        samples=manifest.bootstrap_samples,
        complete_group_seed=manifest.complete_group_seed,
        hierarchical_nested_session_seed=manifest.hierarchical_nested_session_seed,
    )
    assert first.samples == 500
    assert all(len(draw) == 24 for draw in first.complete_group)
    assert all(len(draw) == 24 for draw in first.hierarchical_nested_session)
    for view in views.values():
        assert study.build_bootstrap_draws(
            view.bundle,
            samples=500,
            complete_group_seed=20260901,
            hierarchical_nested_session_seed=20260902,
        ) == first

    left = rehearsal.compose_mechanical_rehearsal("1" * 40)
    right = rehearsal.compose_mechanical_rehearsal("1" * 40)
    assert left == right
    payload = json.loads(left.result_bytes)
    for entry in payload["conditions"].values():
        aggregate = entry["aggregate"]
        assert aggregate["manifest"]["bootstrap_samples"] == 500
        assert aggregate["manifest"]["complete_group_seed"] == 20260901
        assert aggregate["manifest"]["hierarchical_nested_session_seed"] == 20260902
        assert aggregate["bootstrap"]["fixed_draws_reused_across_metrics"] is True
        assert aggregate["bootstrap"]["unit_atomic_with_all_rater_labels"] is True


def test_canonical_self_check_and_resigned_forgery_rejection() -> None:
    run = rehearsal.compose_mechanical_rehearsal("2" * 40)
    assert study.verify_canonical_result(run.result_bytes) is True
    assert hashlib.sha256(run.result_bytes).hexdigest() == run.result_sha256
    decoded = run.result_bytes.decode("utf-8")
    assert re.search(r"(?:st|bu|un|gr|se|an)_[0-9a-f]{32}", decoded) is None
    assert "majority" not in decoded

    for mutate in (
        lambda value: value["cross_condition_directional_gates"].__setitem__(
            "m0_agreement_perfect", False
        ),
        lambda value: value["conditions"]["m3_typed_missing"]["aggregate"][
            "primary_ordinal_metrics"
        ].__setitem__("insufficient_context_count", 0),
        lambda value: value.__setitem__("unexpected_safe_field", 1),
        lambda value: value.__setitem__("human_evidence_available", True),
    ):
        payload = json.loads(run.result_bytes)
        payload.pop("replay_signature_sha256")
        mutate(payload)
        resigned, signature = study._signed_result_bytes(payload)
        with pytest.raises(
            rehearsal.MechanicalRehearsalError,
            match="human_annotation_rehearsal:run_contract",
        ):
            rehearsal.MechanicalRehearsalRun(
                result_bytes=resigned,
                result_sha256=hashlib.sha256(resigned).hexdigest(),
                replay_signature_sha256=signature,
                source_commit=run.source_commit,
                tracked_rehearsal_executed=False,
                directional_gates_passed=True,
            )

    payload = json.loads(run.result_bytes)
    nested = payload["conditions"]["m1_adjacent_disagreement"]
    nested_unsigned = nested["aggregate"]
    nested_unsigned.pop("replay_signature_sha256")
    nested_unsigned["primary_ordinal_metrics"]["krippendorff_alpha_ordinal"][
        "value"
    ] = 0.75
    nested_bytes, _nested_signature = study._signed_result_bytes(nested_unsigned)
    nested["aggregate"] = json.loads(nested_bytes)
    nested["result_sha256"] = hashlib.sha256(nested_bytes).hexdigest()
    payload.pop("replay_signature_sha256")
    resigned, signature = study._signed_result_bytes(payload)
    with pytest.raises(
        rehearsal.MechanicalRehearsalError,
        match="human_annotation_rehearsal:run_contract",
    ):
        rehearsal.MechanicalRehearsalRun(
            result_bytes=resigned,
            result_sha256=hashlib.sha256(resigned).hexdigest(),
            replay_signature_sha256=signature,
            source_commit=run.source_commit,
            tracked_rehearsal_executed=False,
            directional_gates_passed=True,
        )


def test_source_binding_fixed_output_and_cli_are_preprobe_and_disabled(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[str] = []

    def fail(*_args: object, **_kwargs: object) -> object:
        calls.append("probe")
        raise AssertionError("output/composition probe occurred")

    monkeypatch.setattr(rehearsal, "_repository_head_commit", lambda: "1" * 40)
    monkeypatch.setattr(rehearsal, "_write_private_atomic", fail)
    monkeypatch.setattr(rehearsal, "compose_mechanical_rehearsal", fail)
    with pytest.raises(
        rehearsal.MechanicalRehearsalError,
        match="human_annotation_rehearsal:source_commit_mismatch",
    ):
        rehearsal.run_tracked_rehearsal(
            "0" * 40,
            rehearsal.TRACKED_RESULT_RELATIVE_PATH,
        )
    assert calls == []

    with pytest.raises(
        rehearsal.MechanicalRehearsalError,
        match="human_annotation_rehearsal:unsafe_output",
    ):
        rehearsal.run_tracked_rehearsal("1" * 40, "result.json")
    assert calls == []

    assert rehearsal.main([]) == 2
    assert json.loads(capsys.readouterr().out) == {
        "status": "disabled",
        "tracked_rehearsal_executed": False,
        "human_evidence_available": False,
    }
    assert rehearsal.main(["--execute"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "invalid_arguments"

    monkeypatch.setattr(
        rehearsal,
        "run_tracked_rehearsal",
        lambda *_args: SimpleNamespace(
            directional_gates_passed=True,
            result_sha256="3" * 64,
        ),
    )
    assert rehearsal.main(
        [
            "--execute",
            "--source-commit",
            "1" * 40,
            "--output",
            rehearsal.TRACKED_RESULT_RELATIVE_PATH,
        ]
    ) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "mechanical_directional_rehearsal_passed"
    monkeypatch.setattr(
        rehearsal,
        "run_tracked_rehearsal",
        lambda *_args: SimpleNamespace(
            directional_gates_passed=False,
            result_sha256="4" * 64,
        ),
    )
    assert rehearsal.main(
        [
            "--execute",
            "--source-commit",
            "1" * 40,
            "--output",
            rehearsal.TRACKED_RESULT_RELATIVE_PATH,
        ]
    ) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "mechanical_directional_rehearsal_failed"


def test_private_atomic_delegate_is_0600_and_rejects_unsafe_or_short_writes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = tmp_path / "aggregate.json"
    rehearsal._write_private_atomic(output, b"invented aggregate only\n")
    assert output.read_bytes() == b"invented aggregate only\n"
    assert output.stat().st_mode & 0o777 == 0o600

    target = tmp_path / "target.json"
    target.write_text("preserve", encoding="utf-8")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    with pytest.raises(
        rehearsal.MechanicalRehearsalError,
        match="human_annotation_rehearsal:unsafe_output",
    ):
        rehearsal._write_private_atomic(link, b"replacement\n")
    assert target.read_text(encoding="utf-8") == "preserve"

    preserved = tmp_path / "preserved.json"
    preserved.write_text("previous", encoding="utf-8")
    monkeypatch.setattr(os, "write", lambda *_args, **_kwargs: 0)
    with pytest.raises(
        rehearsal.MechanicalRehearsalError,
        match="human_annotation_rehearsal:output_write",
    ):
        rehearsal._write_private_atomic(preserved, b"replacement\n")
    assert preserved.read_text(encoding="utf-8") == "previous"
    assert not list(tmp_path.glob(".*.tmp"))


def test_import_and_in_memory_composition_are_offline_and_do_not_mutate_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = Path(__file__).resolve().parents[1]
    result_path = (
        root
        / "tests"
        / "fixtures"
        / "human_participation_annotation_mechanical_rehearsal_result.json"
    )
    result_before = result_path.read_bytes()
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "import qq_hermes_bridge.human_participation_annotation_rehearsal",
        ],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    assert completed.stdout == ""
    assert completed.stderr == ""

    source = root / "qq_hermes_bridge" / "human_participation_annotation_rehearsal.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imports = {
        node.module or ""
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    } | {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    forbidden = (
        "runtime",
        "search",
        "provider",
        "onebot",
        "sqlite",
        "participation_risk_construct",
        "requests",
        "httpx",
        "socket",
    )
    assert not any(
        fragment in imported.casefold()
        for imported in imports
        for fragment in forbidden
        if imported != "qq_hermes_bridge"
    )

    def fail(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("filesystem probe occurred during in-memory composition")

    with monkeypatch.context() as scoped:
        scoped.setattr(Path, "open", fail)
        scoped.setattr(Path, "read_bytes", fail)
        scoped.setattr(Path, "read_text", fail)
        scoped.setattr(Path, "stat", fail)
        scoped.setattr(Path, "lstat", fail)
        scoped.setattr(Path, "exists", fail)
        scoped.setattr(Path, "is_symlink", fail)
        run = rehearsal.compose_mechanical_rehearsal("5" * 40)
    assert run.directional_gates_passed is True
    assert result_path.read_bytes() == result_before
