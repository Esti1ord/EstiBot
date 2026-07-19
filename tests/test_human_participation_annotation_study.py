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

import pytest

from qq_hermes_bridge import human_participation_annotation as annotation
from qq_hermes_bridge import human_participation_annotation_study as study
from tests.test_human_participation_annotation import _bundle, _label, _token, _unit


def _rehearsal_bundle(
    *,
    missing: bool = False,
    variable: bool = False,
) -> annotation.AnnotationBundle:
    units = (
        _unit(1, group=1, session=1),
        _unit(2, group=1, session=2),
        _unit(3, group=2, session=3),
        _unit(4, group=2, session=4),
    )
    base_values = (
        annotation.OrdinalLabel.VERY_LOW,
        annotation.OrdinalLabel.LOW,
        annotation.OrdinalLabel.HIGH,
        annotation.OrdinalLabel.VERY_HIGH,
    )
    labels: list[annotation.ExternalAnnotation] = []
    for index, unit in enumerate(units):
        for annotator in (1, 2, 3):
            value = base_values[index]
            if variable and annotator == 3 and index % 2 == 0:
                value = annotation.OrdinalLabel.LOW
            if missing and annotator == 3 and index == 0:
                value = annotation.OrdinalLabel.INSUFFICIENT_CONTEXT
            labels.append(_label(unit, annotator, value))
    return _bundle(units=units, annotations=tuple(labels))


def test_group_and_nested_session_bootstrap_is_deterministic_and_unit_atomic() -> None:
    bundle = _rehearsal_bundle(variable=True)
    left = study.build_bootstrap_draws(
        bundle,
        samples=23,
        complete_group_seed=41,
        hierarchical_nested_session_seed=43,
    )
    right = study.build_bootstrap_draws(
        bundle,
        samples=23,
        complete_group_seed=41,
        hierarchical_nested_session_seed=43,
    )
    assert left == right
    assert left.samples == 23
    assert all(len(draw) == 4 for draw in left.complete_group)
    assert all(len(draw) == 4 for draw in left.hierarchical_nested_session)
    assert all(index in {0, 1, 2, 3} for draw in left.complete_group for index in draw)
    assert any(draw[:2] == draw[2:] for draw in left.complete_group)
    assert all(
        tuple(draw[offset : offset + 2]) in {(0, 1), (2, 3)}
        for draw in left.complete_group
        for offset in (0, 2)
    )
    assert all(
        set(draw[offset : offset + 2]) <= {0, 1}
        or set(draw[offset : offset + 2]) <= {2, 3}
        for draw in left.hierarchical_nested_session
        for offset in (0, 2)
    )
    # Unit rows are never split: every sampled occurrence has all three raters.
    unit_rows = study._unit_rows(bundle)
    sampled = study._sample_rows(unit_rows, left.complete_group[0])
    occurrence_counts: dict[str, int] = {}
    for occurrence, _annotator, _value in sampled:
        occurrence_counts[occurrence] = occurrence_counts.get(occurrence, 0) + 1
    assert set(occurrence_counts.values()) == {3}


def test_percentile_interpolation_and_typed_na_bootstrap_interval() -> None:
    assert study.percentile([0.0, 10.0, 20.0, 30.0, 40.0], 0.025) == 1.0
    assert study.percentile([0.0, 10.0, 20.0, 30.0, 40.0], 0.975) == 39.0
    with pytest.raises(study.AnnotationStudyError, match="human_annotation_study:percentile_input"):
        study.percentile([0.0, float("nan")], 0.5)

    degenerate = _rehearsal_bundle()
    draws = study.build_bootstrap_draws(
        degenerate,
        samples=7,
        complete_group_seed=11,
        hierarchical_nested_session_seed=13,
    )
    intervals = study.bootstrap_intervals(degenerate, draws, confidence_level=0.95)
    for cluster in intervals.values():
        assert cluster["krippendorff_alpha_ordinal"].status is annotation.MetricStatus.OBSERVED
        assert cluster["observed_agreement"].lower == 1.0

    all_same_units = tuple(_unit(index, group=1, session=index) for index in range(1, 3))
    all_same_labels = tuple(
        _label(unit, annotator, annotation.OrdinalLabel.MIXED)
        for unit in all_same_units
        for annotator in (1, 2, 3)
    )
    all_same = _bundle(units=all_same_units, annotations=all_same_labels)
    draws = study.build_bootstrap_draws(
        all_same,
        samples=5,
        complete_group_seed=17,
        hierarchical_nested_session_seed=19,
    )
    intervals = study.bootstrap_intervals(all_same, draws, confidence_level=0.95)
    for cluster in intervals.values():
        alpha = cluster["krippendorff_alpha_ordinal"]
        assert alpha.status is annotation.MetricStatus.NOT_APPLICABLE
        assert alpha.reason is annotation.NotApplicableReason.NO_BOOTSTRAP_VALUES


def test_rehearsal_gates_are_manifest_fixed_but_never_human_evidence() -> None:
    with pytest.raises(
        study.AnnotationStudyError,
        match="human_annotation_study:manifest_contract",
    ):
        study.StudyManifest(primary_alpha_threshold=0.66)
    manifest = study.StudyManifest(bootstrap_samples=17)
    run = study.run_in_memory_rehearsal(_rehearsal_bundle(), manifest)
    assert run.mechanical_gates_passed is True
    original_payload = json.loads(run.result_bytes)
    payload = dict(original_payload)
    assert payload["status"] == "mechanical_rehearsal_passed"
    assert payload["evidence_kind"] == "invented_mechanical_test_only"
    assert payload["human_evidence_available"] is False
    assert payload["human_study_executed"] is False
    assert payload["pilot_advancement_authorized"] is False
    assert payload["manifest"]["primary_alpha_threshold"] == 0.67
    assert payload["manifest"]["primary_missingness_threshold"] == 0.15
    assert payload["manifest"]["completion_threshold"] == 0.8
    assert payload["manifest"]["minimum_valid_raters_per_unit"] == 3
    assert payload["manifest"]["gate_order"] == list(study.GATE_ORDER)
    assert all(payload["pilot_gate_rehearsal"].values())
    assert "majority" not in run.result_bytes.decode("utf-8")

    failed = study.run_in_memory_rehearsal(
        _rehearsal_bundle(),
        study.StudyManifest(bootstrap_samples=5, planned_raters_per_unit=4),
    )
    failed_payload = json.loads(failed.result_bytes)
    assert failed.mechanical_gates_passed is False
    assert failed_payload["pilot_gate_rehearsal"]["completion_at_least_threshold"] is False
    assert failed_payload["status"] == "mechanical_rehearsal_failed"
    assert failed_payload["human_evidence_available"] is False
    assert failed_payload["pilot_advancement_authorized"] is False

    with pytest.raises(
        study.AnnotationStudyError,
        match="human_annotation_study:planned_rater_overflow",
    ):
        study.run_in_memory_rehearsal(
            _bundle(planned_annotators=(1, 2, 3, 4)),
            study.StudyManifest(bootstrap_samples=3),
        )
    with pytest.raises(study.AnnotationStudyError, match="human_annotation_study:manifest_contract"):
        study.StudyManifest(planned_raters_per_unit=65)


def test_fixed_draws_are_built_twice_only_for_exact_replay(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0
    original = study.build_bootstrap_draws

    def counted(*args: object, **kwargs: object) -> study.BootstrapDraws:
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(study, "build_bootstrap_draws", counted)
    run = study.run_in_memory_rehearsal(
        _rehearsal_bundle(variable=True),
        study.StudyManifest(bootstrap_samples=9),
    )
    assert calls == 2
    payload = json.loads(run.result_bytes)
    assert payload["bootstrap"]["fixed_draws_reused_across_metrics"] is True
    assert payload["replay_verified"] is True


def test_nonmechanical_bundle_cannot_produce_a_result() -> None:
    bundle = _rehearsal_bundle()
    forged_manifest = object.__new__(annotation.AnnotationManifest)
    for name in annotation.AnnotationManifest.__dataclass_fields__:
        object.__setattr__(forged_manifest, name, getattr(bundle.manifest, name))
    object.__setattr__(forged_manifest, "mechanical_test_only", False)
    forged_bundle = object.__new__(annotation.AnnotationBundle)
    for name in annotation.AnnotationBundle.__dataclass_fields__:
        object.__setattr__(forged_bundle, name, getattr(bundle, name))
    object.__setattr__(forged_bundle, "manifest", forged_manifest)
    with pytest.raises(
        study.AnnotationStudyError,
        match="human_annotation_study:human_result_forbidden",
    ):
        study.run_in_memory_rehearsal(forged_bundle, study.StudyManifest(bootstrap_samples=3))


def test_canonical_signature_run_contract_and_privacy_reject_forgery() -> None:
    run = study.run_in_memory_rehearsal(
        _rehearsal_bundle(variable=True),
        study.StudyManifest(bootstrap_samples=7),
    )
    assert study.verify_canonical_result(run.result_bytes) is True
    original_payload = json.loads(run.result_bytes)
    payload = dict(original_payload)
    payload["human_evidence_available"] = True
    tampered = study._canonical_bytes(payload)
    assert study.verify_canonical_result(tampered) is False
    unsigned = dict(original_payload)
    unsigned.pop("replay_signature_sha256")
    unsigned["completion_rate"] = 0.0
    resigned, resigned_signature = study._signed_result_bytes(unsigned)
    with pytest.raises(study.AnnotationStudyError, match="human_annotation_study:run_contract"):
        study.StudyRun(
            resigned,
            hashlib.sha256(resigned).hexdigest(),
            resigned_signature,
            run.mechanical_gates_passed,
        )
    for mutate in (
        lambda value: value.__setitem__("unexpected_safe_field", 1),
        lambda value: value["primary_ordinal_metrics"]["observed_agreement"].__setitem__(
            "value", 0.123
        ),
        lambda value: value.__setitem__("completion_rate", 0.99),
        lambda value: value["bootstrap"]["intervals"]["complete_group"].__setitem__(
            "unexpected_metric", {}
        ),
    ):
        unsigned = json.loads(run.result_bytes)
        unsigned.pop("replay_signature_sha256")
        mutate(unsigned)
        resigned, resigned_signature = study._signed_result_bytes(unsigned)
        with pytest.raises(
            study.AnnotationStudyError,
            match="human_annotation_study:run_contract",
        ):
            study.StudyRun(
                resigned,
                hashlib.sha256(resigned).hexdigest(),
                resigned_signature,
                run.mechanical_gates_passed,
            )
    with pytest.raises(study.AnnotationStudyError, match="human_annotation_study:run_contract"):
        study.StudyRun(
            run.result_bytes,
            "0" * 64,
            run.replay_signature_sha256,
            run.mechanical_gates_passed,
        )
    with pytest.raises(study.AnnotationStudyError, match="human_annotation_study:run_contract"):
        study.StudyRun(
            run.result_bytes,
            run.result_sha256,
            run.replay_signature_sha256,
            not run.mechanical_gates_passed,
        )
    for hostile in (
        {"unit_token": _token("un", 1)},
        {"safe": _token("an", 1)},
        {"safe": "https://example.invalid"},
        {"free_text": "content"},
        {"safe": float("nan")},
    ):
        assert study.aggregate_privacy_safe(hostile) is False
    decoded = run.result_bytes.decode("utf-8")
    assert re.search(r"(?:un|gr|se|an)_[0-9a-f]{32}", decoded) is None


def test_private_atomic_output_is_0600_and_rejects_symlink_components(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest = study.StudyManifest(bootstrap_samples=5)
    bundle = _rehearsal_bundle()
    output = tmp_path / "result.json"
    run = study.run_in_memory_rehearsal(bundle, manifest, output_path=output)
    assert output.read_bytes() == run.result_bytes
    assert output.stat().st_mode & 0o777 == 0o600
    assert not list(tmp_path.glob(".*.tmp"))

    target = tmp_path / "target.json"
    target.write_text("preserve", encoding="utf-8")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    with pytest.raises(study.AnnotationStudyError, match="human_annotation_study:unsafe_output"):
        study.run_in_memory_rehearsal(bundle, manifest, output_path=link)
    assert target.read_text(encoding="utf-8") == "preserve"

    real_parent = tmp_path / "real"
    real_parent.mkdir()
    linked_parent = tmp_path / "linked"
    linked_parent.symlink_to(real_parent, target_is_directory=True)
    with pytest.raises(study.AnnotationStudyError, match="human_annotation_study:unsafe_output"):
        study.run_in_memory_rehearsal(
            bundle,
            manifest,
            output_path=linked_parent / "result.json",
        )

    partial = tmp_path / "partial.json"
    original_write = os.write
    first_write = True

    def write_partially(descriptor: int, data: object) -> int:
        nonlocal first_write
        if first_write:
            first_write = False
            view = memoryview(data)  # type: ignore[arg-type]
            return original_write(descriptor, view[: max(1, len(view) // 2)])
        return original_write(descriptor, data)  # type: ignore[arg-type]

    monkeypatch.setattr(os, "write", write_partially)
    study._write_private_atomic(partial, b"complete replacement\n")
    assert partial.read_bytes() == b"complete replacement\n"
    assert partial.stat().st_mode & 0o777 == 0o600

    preserved = tmp_path / "preserved.json"
    preserved.write_text("previous", encoding="utf-8")
    monkeypatch.setattr(os, "write", lambda *_args, **_kwargs: 0)
    with pytest.raises(study.AnnotationStudyError, match="human_annotation_study:output_write"):
        study._write_private_atomic(preserved, b"replacement\n")
    assert preserved.read_text(encoding="utf-8") == "previous"
    assert not list(tmp_path.glob(".*.tmp"))


def test_execute_cli_rejects_before_any_input_or_output_probe(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[str] = []
    loads = json.loads

    def fail(*_args: object, **_kwargs: object) -> object:
        calls.append("probe")
        raise AssertionError("input/output probe occurred")

    monkeypatch.setattr(Path, "open", fail)
    monkeypatch.setattr(Path, "read_bytes", fail)
    monkeypatch.setattr(Path, "read_text", fail)
    monkeypatch.setattr(Path, "stat", fail)
    monkeypatch.setattr(Path, "lstat", fail)
    monkeypatch.setattr(Path, "exists", fail)
    monkeypatch.setattr(Path, "is_symlink", fail)
    monkeypatch.setattr(os, "open", fail)
    monkeypatch.setattr(hashlib, "sha256", fail)
    monkeypatch.setattr(json, "loads", fail)
    monkeypatch.setattr(study, "_output_path", fail)
    monkeypatch.setattr(study, "_compose_rehearsal", fail)
    assert study.main(
        ["--execute", "--input", "/does/not/exist", "--output", "/does/not/exist"]
    ) == 2
    assert loads(capsys.readouterr().out) == {
        "status": "human_study_not_authorized",
        "human_study_executed": False,
        "human_evidence_available": False,
    }
    assert calls == []

    assert study.main([]) == 2
    assert loads(capsys.readouterr().out)["status"] == "disabled"
    assert calls == []


def test_import_is_inert_and_dependency_surface_is_offline_standard_library() -> None:
    root = Path(__file__).resolve().parents[1]
    completed = subprocess.run(
        [sys.executable, "-c", "import qq_hermes_bridge.human_participation_annotation_study"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    assert completed.stdout == ""
    assert completed.stderr == ""

    for relative in (
        "qq_hermes_bridge/human_participation_annotation.py",
        "qq_hermes_bridge/human_participation_annotation_study.py",
    ):
        tree = ast.parse((root / relative).read_text(encoding="utf-8"))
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
            "qq",
            "sqlite",
            "participation_risk_construct",
            "requests",
            "httpx",
        )
        assert not any(
            fragment in imported.casefold()
            for imported in imports
            for fragment in forbidden
            if imported != "qq_hermes_bridge"
        )


def test_phase11_authoritative_aggregate_is_unchanged() -> None:
    path = Path(__file__).parent / "fixtures" / "participation_risk_construct_final_result.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73"
    )
