import builtins
import os
from pathlib import Path

import pytest

from qq_hermes_bridge import participation_probability as pp
from qq_hermes_bridge import participation_probability_final_study as final_study
from qq_hermes_bridge import participation_probability_study as study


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
