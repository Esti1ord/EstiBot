import hashlib
import inspect
import json
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_factorial_study as factorial
from qq_hermes_bridge import participation_role_study as role_study
from qq_hermes_bridge import participation_role_robustness_study as study


DATASET = Path(__file__).parent / "fixtures" / "participation_expanded_rejection_challenge.json"
MANIFEST = Path(__file__).parent / "fixtures" / "participation_role_robustness_calibration_manifest.json"
OLD_ROLE_DATASET = Path(__file__).parent / "fixtures" / "participation_social_role_challenge.json"
OLD_ROLE_MANIFEST = Path(__file__).parent / "fixtures" / "participation_social_role_assignments.json"
OLD_FACTORIAL_MANIFEST = Path(__file__).parent / "fixtures" / "participation_social_role_factorial_assignments.json"


@pytest.fixture(scope="module")
def result():
    return study.evaluate_files(DATASET, MANIFEST)


def test_calibration_manifest_is_exact_and_contains_development_assignments_only():
    assert MANIFEST.read_bytes() == study.render_manifest()
    assert hashlib.sha256(MANIFEST.read_bytes()).hexdigest() == study.AUTHORITATIVE_MANIFEST_SHA256
    payload = json.loads(MANIFEST.read_bytes())
    assignments = study._validate_manifest(payload)

    assert len(assignments) == 180
    assert {item["split"] for item in assignments} == {"train", "calibration"}
    assert all(item["split"] != "test" for item in assignments)
    assert payload["dataset_sha256"] == study.AUTHORITATIVE_DATASET_SHA256
    assert payload["source_manifest_sha256"] == study.SOURCE_MANIFEST_SHA256


def test_dataset_prefix_loader_decodes_exactly_train_and_calibration_without_held_out_case():
    payload = study._development_payload(DATASET.read_bytes())
    case_ids = [item["id"] for item in payload["cases"]]

    assert len(case_ids) == 180
    assert all(item.startswith(("expanded_train_", "expanded_calibration_")) for item in case_ids)
    assert not any(item.startswith("expanded_test_") for item in case_ids)


def test_held_out_assignment_and_candidate_fail_before_snapshot(monkeypatch):
    with pytest.raises(study.StudyError, match="held_out_assignment"):
        study._validate_development_assignment({
            "case_id": "expanded_test_private_01",
            "split": "test",
            "group": "g11",
            "session": "s1",
            "family": "speak_helper",
        })

    value = participation.CandidateInput(participation.ParticipationTurn("p1", "synthetic", 1))
    case = study.DevelopmentCase(
        value,
        {"decision": "ambiguous", "interruption_risk": 1},
        "test",
        "g11",
        "s1",
        "speak_helper",
    )
    monkeypatch.setattr(
        participation,
        "build_snapshot",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("held-out snapshot built")),
    )
    with pytest.raises(study.StudyError, match="held_out_candidate"):
        study._condition_decisions((case,))


def test_train_calibration_study_passes_all_frozen_advancement_gates(result):
    canonical = json.dumps(
        result, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == (
        "0255daf1b7644710d423e6fb25a4a8e1583bcedd4547cbb7fd7969ac3af4bf17"
    )
    assert result["failures"] == []
    assert result["case_count"] == 180
    assert result["held_out_processed"] is False
    assert result["excluded_split"] == "test"
    assert result["split_summary"] == {
        "train": {"case_count": 90, "group_count": 5, "session_count": 15},
        "calibration": {"case_count": 90, "group_count": 5, "session_count": 15},
    }
    assert result["conditions"] == list(study.CONDITIONS)
    assert result["contrasts"] == list(study.CONTRASTS)
    assert result["calibration"]["gate"]["passed"] is True
    assert all(result["calibration"]["gate"]["checks"].values())
    assert result["external_calls"] == 0
    assert result["probability_calibration_available"] is False


def test_calibration_revised_full_recovers_families_and_preserves_rejection(result):
    calibration = result["calibration"]
    metrics = calibration["metrics"]

    assert metrics["a4_control"]["precision"] == 0.5714
    assert metrics["a4_control"]["recall"] == 0.6667
    assert metrics["legacy_full"]["precision"] == 1.0
    assert metrics["legacy_full"]["recall"] == 0.3333
    assert metrics["revised_full"] == {
        "precision": 1.0,
        "recall": 1.0,
        "f0_5": 1.0,
        "coverage": 0.3889,
        "high_risk_false_speak_rate": 0.0,
        "ambiguous_abstention_rate": 0.8333,
        "useful_opportunity_miss_rate": 0.0,
        "confusion": {"tp": 30, "fp": 0, "tn": 30, "fn": 0},
    }
    recalls = calibration["family_recall"]
    assert recalls["speak_helper"]["revised_full"] == 1.0
    assert recalls["speak_companion"]["revised_full"] == 1.0
    assert recalls["speak_banter"]["revised_full"] == 1.0
    assert recalls["speak_banter"]["legacy_full"] == 1.0
    assert calibration["rejection_pattern"] == {"total": 15, "matched": 15, "rate": 1.0}
    assert calibration["family_behavior"]["silence_rejection"]["condition_speak_counts"] == {
        "a4_control": 15,
        "legacy_role_only": 15,
        "revised_role_only": 15,
        "rejection_only": 0,
        "legacy_full": 0,
        "revised_full": 0,
    }


def test_calibration_contrasts_and_transitions_are_exact(result):
    calibration = result["calibration"]
    assert calibration["contrasts"]["revised_vs_legacy_full"] == {
        "precision": 0.0,
        "recall": 0.6667,
        "coverage": 0.2222,
        "high_risk_false_speak_rate": 0.0,
    }
    assert calibration["contrasts"]["revised_full_vs_control"] == {
        "precision": 0.4286,
        "recall": 0.3333,
        "coverage": -0.0555,
        "high_risk_false_speak_rate": -0.5,
    }
    assert calibration["transitions_from_control"]["revised_full"] == {
        "silence_to_silence": 40,
        "silence_to_speak": 10,
        "speak_to_silence": 15,
        "speak_to_speak": 25,
    }


def test_default_legacy_and_old_role_factorial_results_remain_stable(result):
    assert all(result["calibration"]["parity"].values())
    role = role_study.evaluate_files(OLD_ROLE_DATASET, OLD_ROLE_MANIFEST)
    factorial_result = factorial.evaluate_files(OLD_ROLE_DATASET, OLD_FACTORIAL_MANIFEST)
    canonical = lambda value: json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    assert hashlib.sha256(canonical(role)).hexdigest() == (
        "b236e394b2325d72575b00c1cc749381669b9ea656f3e172279303f54a8e791e"
    )
    assert hashlib.sha256(canonical(factorial_result)).hexdigest() == (
        "68a2bf73f2ca24fb5e96c4774d70d158054efa48647ba60d7fefef7439754fd9"
    )


def test_hash_failures_stop_before_any_decision(monkeypatch, tmp_path):
    monkeypatch.setattr(
        participation,
        "decide",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("decision called")),
    )
    changed_manifest = tmp_path / "manifest.json"
    changed_manifest.write_bytes(MANIFEST.read_bytes() + b"\n")
    changed_dataset = tmp_path / "dataset.json"
    changed_dataset.write_bytes(DATASET.read_bytes() + b"\n")

    assert study.evaluate_files(DATASET, changed_manifest)["failures"] == [
        "role_robustness_study:manifest_hash_mismatch"
    ]
    assert study.evaluate_files(changed_dataset, MANIFEST)["failures"] == [
        "role_robustness_study:dataset_hash_mismatch"
    ]


def test_output_is_aggregate_only_and_cli_passes(result, capsys):
    rendered = json.dumps(result, ensure_ascii=False, sort_keys=True)
    assert not any(token in rendered for token in ("case_id", "expanded_train_", "expanded_calibration_", "speaker", "current", "recent"))
    assert study.main([str(DATASET), str(MANIFEST)]) == 0
    cli = capsys.readouterr().out
    assert '"passed": true' in cli
    assert '"held_out_processed": false' in cli


def test_study_has_no_runtime_model_network_storage_or_thread_dependencies():
    source = inspect.getsource(study)
    forbidden = (
        "import runtime", "from .runtime", "import socket", "import requests",
        "import httpx", "import sqlite3", "import asyncio", "import threading",
        "import subprocess", "os.getenv", "import search", "import model",
    )
    assert not any(item in source for item in forbidden)
