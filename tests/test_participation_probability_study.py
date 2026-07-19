import builtins
import json
import os
from pathlib import Path

import pytest

from qq_hermes_bridge import participation_probability as pp
from qq_hermes_bridge import participation_probability_final_study as final_study
from qq_hermes_bridge import participation_probability_study as study


def _candidate(index: int):
    from qq_hermes_bridge import participation

    texts = (
        "大家帮忙看看下一步怎么办？",
        "你继续按原顺序试试",
        "两种方向看起来都差不多",
    )
    return participation.CandidateInput(
        current=participation.ParticipationTurn(f"p{index % 4 + 1}", texts[index % 3], 10),
        recent=(
            participation.ParticipationTurn("p1", "先检查配置", 1),
            participation.ParticipationTurn("p2", "现象仍在", 5),
        ),
        explicit_group_address=index % 3 == 0,
        recent_bot_rejection=index % 7 == 0,
    )


def _case(index: int, group: str, session: str):
    from qq_hermes_bridge import participation

    candidate = _candidate(index)
    snapshot = participation.build_snapshot(candidate)
    example = pp.TrainingExample(
        pp.extract_features(snapshot), index % 3, index % 2, group, session, index
    )
    return study.StudyCase(example, candidate, snapshot, f"family_{index % 3}", f"stratum_{index % 2}")


def _tiny_selection_data():
    train = tuple(_case(index, f"g{index // 3 + 1}", f"g{index // 3 + 1}_s{index % 3 + 1}") for index in range(12))
    calibration = tuple(_case(100 + index, f"c{index // 3 + 1}", f"c{index // 3 + 1}_s{index % 3 + 1}") for index in range(6))
    selection = tuple(_case(200 + index, f"s{index // 3 + 1}", f"s{index // 3 + 1}_s{index % 3 + 1}") for index in range(6))
    conditions = [
        "c0_deterministic_control", "c1_raw_component_baseline",
        "c2_structural_uncalibrated", "c3_structural_calibrated",
        "c4_no_ambiguity_head", "c5_no_risk_head",
        "c6_no_social_hard_gates", "c7_full",
    ]
    contrast_rows = [
        ("full_vs_raw_components", "c7_full", "c1_raw_component_baseline"),
        ("calibrated_vs_uncalibrated", "c3_structural_calibrated", "c2_structural_uncalibrated"),
        ("full_vs_no_ambiguity", "c7_full", "c4_no_ambiguity_head"),
        ("full_vs_no_risk_head", "c7_full", "c5_no_risk_head"),
        ("full_vs_no_hard_gates", "c7_full", "c6_no_social_hard_gates"),
        ("full_vs_deterministic_control", "c7_full", "c0_deterministic_control"),
    ]
    action_grid = {
        "ambiguity_floor": [0.25], "confidence_gap": [0.0], "risk_cap": [0.5],
        "high_risk_override_floor": [0.8], "override_utility": [0.4],
        "silence_floor": [0.5], "speak_utility_floor": [0.2],
        "lambda_risk": [0.5], "lambda_ambiguous": [0.25], "fixed_cost": [0.0],
        "binary_speak_floor": [0.5, 0.6], "binary_non_speak_floor": [0.5, 0.6],
    }
    manifest = {
        "model_boundary": {
            "train_group_cv_folds": [["g1", "g2"], ["g3", "g4"]],
            "l2_grid": [0.0, 0.1],
            "optimizer": {"learning_rate": 0.02, "iterations": 2},
        },
        "calibrator_contract": {
            "class_temperature": {"learning_rate": 0.01, "iterations": 2},
            "binary_platt": {"learning_rate": 0.01, "iterations": 2},
        },
        "action_grid": action_grid,
        "risk_coverage": {
            "confidence_floors": [0.0, 0.8], "risk_caps": [1.0, 0.5],
            "weak_dominance_tolerance": 1e-12, "maximum_coverage_drop": 0.02,
        },
        "bootstrap": {
            "samples": 3, "confidence_level": 0.95,
            "selection_group_seed": 11, "selection_session_seed": 12,
        },
        "phase09_parity": {"canonical_result_sha256": pp.PHASE09_CANONICAL_RESULT_SHA256},
        "conditions": [{"id": value} for value in conditions],
        "contrasts": [
            {"id": identifier, "treatment": treatment, "control": control}
            for identifier, treatment, control in contrast_rows
        ],
    }
    return study.SelectionData(manifest, train, calibration, selection)


def test_tracked_loader_verifies_only_manifest_amendment_train_calibration_and_selection_structure():
    inputs = study.load_development_inputs()
    assert [name for name, _payload in inputs.datasets] == ["train", "calibration_fit", "selection"]
    assert len(inputs.dataset("train")["cases"]) == 300
    assert len(inputs.dataset("calibration_fit")["cases"]) == 150
    assert len(inputs.dataset("selection")["cases"]) == 150
    assert inputs.amendment["feature_schema"]["feature_order"] == list(pp.FEATURE_ORDER)
    assert study.tracked_selection_is_not_an_import_side_effect() is True


def test_loader_schema_guards_reject_mutated_manifest_and_amendment_without_io():
    inputs = study.load_development_inputs()
    bad_manifest = dict(inputs.manifest)
    bad_manifest["action_grid"] = {}
    assert study._manifest_schema_valid(bad_manifest) is False
    bad_amendment = dict(inputs.amendment)
    bad_amendment["feature_schema"] = {"feature_count": 75, "feature_order": []}
    assert study._amendment_schema_valid(bad_amendment) is False


def test_final_schema_v4_and_nonallowlisted_paths_fail_before_every_filesystem_probe(monkeypatch, tmp_path):
    calls = []

    def forbidden(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("filesystem probe reached")

    monkeypatch.setattr(Path, "stat", forbidden)
    monkeypatch.setattr(Path, "open", forbidden)
    monkeypatch.setattr(Path, "read_bytes", forbidden)
    monkeypatch.setattr(Path, "read_text", forbidden)
    monkeypatch.setattr(builtins, "open", forbidden)
    monkeypatch.setattr(os, "open", forbidden)

    for path in (
        "tests/fixtures/participation_probability_final.json",
        "tests/fixtures/schema_v4.json",
        str(tmp_path / "not_allowlisted.json"),
    ):
        with pytest.raises(study.StudyError):
            study.read_allowed_bytes("selection", path)
    assert calls == []


def test_manifest_grid_has_exact_82944_candidates_without_executing_selection():
    inputs = study.load_development_inputs()
    assert pp.manifest_c7_grid_count(inputs.manifest["action_grid"]) == 82944


def test_final_evaluator_is_parameter_unpinned_before_any_final_path_access(monkeypatch):
    calls = []

    def forbidden(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("final path accessed")

    monkeypatch.setattr(Path, "stat", forbidden)
    monkeypatch.setattr(Path, "open", forbidden)
    monkeypatch.setattr(Path, "read_bytes", forbidden)
    monkeypatch.setattr(Path, "read_text", forbidden)
    monkeypatch.setattr(builtins, "open", forbidden)
    monkeypatch.setattr(os, "open", forbidden)

    result = final_study.evaluate_files(
        "tests/fixtures/participation_probability_final.json",
        "tests/fixtures/participation_probability_manifest.json",
        "tests/fixtures/participation_probability_phase10b_protocol.json",
        "tests/fixtures/participation_probability_selected_parameters.json",
    )
    assert result == {
        "status": "blocked",
        "failures": ["probability_final_study:parameter_unpinned"],
        "final_accessed": False,
        "external_calls": 0,
    }
    assert calls == []
    assert final_study.AUTHORITATIVE_PARAMETER_HASH is None


def test_in_memory_runner_executes_full_orchestration_reloads_parameters_and_writes_only_explicit_paths(tmp_path, monkeypatch):
    data = _tiny_selection_data()
    bootstrap_calls = []
    canonical_selection_calls = []
    original_bootstrap = pp.paired_bootstrap_interval
    original_select = study.select_action_values

    def counted_bootstrap(*args, **kwargs):
        bootstrap_calls.append((kwargs["metric"], kwargs["hierarchical_sessions"]))
        return original_bootstrap(*args, **kwargs)

    def inspect_canonical(prepared, pipeline, cache):
        numeric_values = [
            *pipeline.heads.normalizer.mean,
            *pipeline.heads.normalizer.scale,
            *(value for row in pipeline.heads.class_model.coefficients for value in row),
            *pipeline.heads.class_model.intercepts,
            *pipeline.heads.binary_model.coefficients,
            pipeline.heads.binary_model.intercept,
            *pipeline.heads.risk_model.coefficients,
            pipeline.heads.risk_model.intercept,
            pipeline.calibrators.class_temperature.log_temperature,
            pipeline.calibrators.binary_class_platt.positive_slope,
            pipeline.calibrators.binary_class_platt.intercept,
            pipeline.calibrators.risk_platt.positive_slope,
            pipeline.calibrators.risk_platt.intercept,
        ]
        assert all(value == round(value, pp.SERIALIZATION_ROUND_DIGITS) for value in numeric_values)
        canonical_selection_calls.append(True)
        return original_select(prepared, pipeline, cache)

    monkeypatch.setattr(pp, "paired_bootstrap_interval", counted_bootstrap)
    monkeypatch.setattr(study, "select_action_values", inspect_canonical)
    run = study.run_selection(
        "a" * 40,
        data=data,
        optimizer_overrides={"iterations": 2, "calibrator_iterations": 2},
        bootstrap_overrides={"samples": 3},
    )
    result = json.loads(run.result_bytes)
    parameter = pp.reload_parameter_payload(run.parameter_bytes)
    assert result["selection_executed"] is True
    assert result["final_accessed"] is False
    assert result["external_calls"] == 0
    assert result["selection_search"] == {
        "bootstrap_inside_candidate_loop": False,
        "c4_candidates": 4,
        "c7_candidates": 1,
        "fixed_probability_metrics_computed_once": True,
    }
    assert len(result["conditions"]) == 8
    assert len(result["contrasts"]) == 6
    assert set(result["diagnostics"]) == {"family", "strata", "subtype", "risk_stratum"}
    assert set(result["selected_action_values"]) == {"c7", "c4", "parameter_merged"}
    assert result["reload_recompute_verified"] is True
    assert parameter["source_commit"] == "a" * 40
    assert "binary_coefficients" in parameter
    assert list(tmp_path.iterdir()) == []
    assert len(bootstrap_calls) == 60
    assert canonical_selection_calls == [True]

    parameter_path = tmp_path / "parameters.json"
    result_path = tmp_path / "selection.json"
    written = study.run_selection(
        "b" * 40,
        study.OutputPaths(parameter_path, result_path),
        data=data,
        optimizer_overrides={"iterations": 2, "calibrator_iterations": 2},
        bootstrap_overrides={"samples": 2},
    )
    assert parameter_path.read_bytes() == written.parameter_bytes
    assert result_path.read_bytes() == written.result_bytes
    assert len(bootstrap_calls) == 120
    assert canonical_selection_calls == [True, True]
    assert not list(tmp_path.glob(".*.tmp"))
    assert oct(parameter_path.stat().st_mode & 0o777) == "0o600"
    with pytest.raises(study.StudyError, match="duplicate_output_path"):
        study.run_selection(
            "c" * 40,
            study.OutputPaths(parameter_path, parameter_path),
            data=data,
            optimizer_overrides={"iterations": 2, "calibrator_iterations": 2},
            bootstrap_overrides={"samples": 1},
        )


def test_replay_core_is_exact_excludes_bootstrap_and_reports_only_safe_first_difference():
    values = pp.ActionValues()
    report = {
        "conditions": {"c7_full": {"action": {"precision": 1.0}}},
        "selection_gates": {"minimum_coverage": True},
        "selection_passed": True,
        "bootstrap_intervals": {"ignored": {"lower": 0.1}},
    }
    changed_bootstrap = {**report, "bootstrap_intervals": {"ignored": {"lower": 0.9}}}
    assert study.selection_signature(report, values, values) == study.selection_signature(changed_bootstrap, values, values)
    left = study.selection_replay_core(report, values, values)
    assert study.first_replay_difference(left, study.selection_replay_core(report, values, values)) is None

    mutated = study.selection_replay_core(
        {**report, "selection_gates": {"minimum_coverage": False}}, values, values
    )
    difference = study.first_replay_difference(left, mutated)
    assert difference["path"].startswith("selection_core.key_")
    assert "report" not in difference["path"]
    assert "selection_gates" not in difference["path"]
    assert "minimum_coverage" not in difference["path"]
    assert set(difference) == {"path", "left_sha256", "right_sha256"}
    assert all(len(difference[key]) == 64 for key in ("left_sha256", "right_sha256"))


def test_near_round_boundary_pipeline_is_canonicalized_before_selection_evidence():
    data = _tiny_selection_data()
    width = len(pp.FEATURE_ORDER)
    first_row = (0.1234567890126,) + (0.0,) * (width - 1)
    heads = pp.FittedHeads(
        normalizer=pp.Normalizer((0.0000000000016,) + (0.0,) * (width - 1), (1.0000000000006,) * width),
        class_model=pp.MultinomialModel((first_row, (0.0,) * width, (0.0,) * width), (0.1234567890126, 0.0, 0.0)),
        binary_model=pp.BinaryModel(first_row, 0.1234567890126),
        risk_model=pp.BinaryModel(first_row, -0.1234567890126),
        selected_l2=0.1000000000006,
    )
    calibrators = study.FittedCalibrators(
        pp.TemperatureCalibrator(0.1234567890126),
        pp.PlattCalibrator(1.1234567890126, 0.1234567890126),
        pp.PlattCalibrator(0.9234567890126, -0.1234567890126),
    )
    pipeline = study.Pipeline(
        pp.CrossValidationResult(0.1, ((0.1, 1.0),), (((0.0,) * width),)),
        heads,
        calibrators,
        {"not": "canonical"},
    )
    canonical = study.canonicalize_pipeline(data, pipeline)
    assert canonical.heads.class_model.coefficients[0][0] == 0.123456789013
    assert canonical.heads.class_model.intercepts[0] == 0.123456789013
    assert canonical.heads.normalizer.mean[0] == 0.000000000002
    assert canonical.heads.normalizer.scale[0] == 1.000000000001
    assert canonical.calibrators.class_temperature.log_temperature == 0.123456789013
    assert canonical.calibration_evidence != {"not": "canonical"}


def test_cli_is_disabled_without_explicit_execute_and_gate_failure_returns_nonzero(monkeypatch, capsys):
    monkeypatch.setattr(study, "run_selection", lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("selection ran")))
    assert study.main([]) == 2
    assert json.loads(capsys.readouterr().out)["selection_executed"] is False

    fake = study.SelectionRun(b"{}", b"{}", "c" * 64, "d" * 64, False)
    monkeypatch.setattr(study, "run_selection", lambda *_args, **_kwargs: fake)
    assert study.main([
        "--execute", "--source-commit", "a" * 40,
        "--parameter-output", "parameter.json", "--result-output", "result.json",
    ]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "selection_failed"


def test_tracked_runner_rejects_non_head_source_commit_before_preparing_data(monkeypatch):
    monkeypatch.setattr(study, "_repository_head_commit", lambda: "b" * 40)
    monkeypatch.setattr(study, "prepare_selection_data", lambda: (_ for _ in ()).throw(AssertionError("tracked data prepared")))
    with pytest.raises(study.StudyError, match="source_commit_mismatch"):
        study.run_selection("a" * 40)
