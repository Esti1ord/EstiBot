import copy
import hashlib
import inspect
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import participation_eval as pe
from qq_hermes_bridge import participation_study as ps


FIXTURE = Path(__file__).parent / "fixtures" / "participation_ablation_baseline.json"
MANIFEST = Path(__file__).parent / "fixtures" / "participation_study_assignments.json"


def manifest_payload():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def write_manifest(tmp_path, payload):
    tmp_path.mkdir(parents=True, exist_ok=True)
    target = tmp_path / "manifest.json"
    target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return target


def test_authoritative_study_selects_on_calibration_and_evaluates_held_out_test():
    result = ps.evaluate_files(FIXTURE, MANIFEST)

    assert result["failures"] == []
    assert result["case_count"] == 43
    assert result["external_calls"] == 0
    assert result["probability_calibration_available"] is False
    assert result["split_summary"]["train"]["case_count"] == 17
    assert result["split_summary"]["calibration"]["case_count"] == 14
    assert result["split_summary"]["test"]["case_count"] == 12
    assert result["selection"]["source_split"] == "calibration"
    assert result["selection"]["selected_threshold"] == 16.0
    assert result["selection"]["selected_metrics"]["recall"] >= 0.75
    assert result["held_out_test"] == {
        "threshold": 16.0,
        "metrics": {
            "precision": 1.0,
            "recall": 1.0,
            "f0_5": 1.0,
            "coverage": 0.5,
            "high_risk_false_speak_rate": 0.0,
            "ambiguous_abstention_rate": 0.5,
            "useful_opportunity_miss_rate": 0.0,
            "confusion": {"tp": 5, "fp": 0, "tn": 5, "fn": 0},
        },
    }


def test_study_output_and_cluster_bootstrap_are_byte_deterministic_and_bounded():
    first = ps.evaluate_files(FIXTURE, MANIFEST)
    second = ps.evaluate_files(FIXTURE, MANIFEST)

    assert json.dumps(first, ensure_ascii=False, sort_keys=True) == json.dumps(
        second,
        ensure_ascii=False,
        sort_keys=True,
    )
    bootstrap = first["cluster_bootstrap"]
    assert bootstrap["samples"] == 500
    assert bootstrap["group_cluster"]["cluster_count"] == 3
    assert bootstrap["session_cluster"]["cluster_count"] == 6
    for cluster_name in ("group_cluster", "session_cluster"):
        for interval in bootstrap[cluster_name]["intervals"].values():
            assert 0.0 <= interval["lower"] <= interval["upper"] <= 1.0
            assert 0.0 <= interval["point"] <= 1.0


def test_threshold_selection_receives_calibration_cases_only(monkeypatch):
    original = ps._select_threshold
    observed = []

    def capture(cases, thresholds, minimum_recall):
        observed.extend(item.split for item in cases)
        return original(cases, thresholds, minimum_recall)

    monkeypatch.setattr(ps, "_select_threshold", capture)
    result = ps.evaluate_files(FIXTURE, MANIFEST)

    assert result["failures"] == []
    assert observed
    assert set(observed) == {"calibration"}


def test_fixture_hash_is_exactly_pinned_and_mismatch_fails_content_free(tmp_path):
    assert hashlib.sha256(FIXTURE.read_bytes()).hexdigest() == ps.AUTHORITATIVE_DATASET_SHA256
    changed = tmp_path / "dataset.json"
    changed.write_bytes(FIXTURE.read_bytes() + b"\n")

    result = ps.evaluate_files(changed, MANIFEST)

    assert result["failures"] == ["study:dataset_hash_mismatch"]
    assert result["case_count"] == 0
    assert str(changed) not in repr(result)


def test_manifest_cannot_repoint_the_study_to_another_dataset_hash(tmp_path):
    payload = manifest_payload()
    payload["dataset_sha256"] = "0" * 64

    result = ps.evaluate_files(FIXTURE, write_manifest(tmp_path, payload))

    assert result["failures"] == ["study:dataset_hash_pin"]


def test_selection_fails_when_threshold_grid_cannot_meet_recall_floor(tmp_path):
    payload = manifest_payload()
    payload["thresholds"] = [48, 56, 64]

    result = ps.evaluate_files(FIXTURE, write_manifest(tmp_path, payload))

    assert result["failures"] == ["study:selection_no_candidate"]


@pytest.mark.parametrize(
    ("mutation", "failure"),
    [
        ("missing", "study:assignment_missing"),
        ("duplicate", "study:assignment_duplicate"),
        ("unknown", "study:assignment_unknown"),
    ],
)
def test_assignment_completeness_mutations_fail_with_fixed_codes(tmp_path, mutation, failure):
    payload = manifest_payload()
    if mutation == "missing":
        payload["assignments"].pop()
    elif mutation == "duplicate":
        payload["assignments"].append(copy.deepcopy(payload["assignments"][0]))
    else:
        payload["assignments"][0]["case_id"] = "unknown_synthetic_case"

    result = ps.evaluate_files(FIXTURE, write_manifest(tmp_path, payload))

    assert result["failures"] == [failure]
    assert "unknown_synthetic_case" not in repr(result)


def test_group_and_nested_session_split_leakage_are_rejected_separately(tmp_path):
    group_leak = manifest_payload()
    group_leak["assignments"][-1]["group"] = "g4"
    group_leak["assignments"][-1]["session"] = "s9"
    group_result = ps.evaluate_files(FIXTURE, write_manifest(tmp_path, group_leak))

    session_leak = manifest_payload()
    session_leak["assignments"][-1]["group"] = "g4"
    session_leak["assignments"][-1]["session"] = "s1"
    session_result = ps.evaluate_files(
        FIXTURE,
        write_manifest(tmp_path / "session", session_leak),
    )

    assert group_result["failures"] == ["study:group_split_leakage"]
    assert session_result["failures"] == ["study:session_split_leakage"]


@pytest.mark.parametrize(
    ("mutate", "failure"),
    [
        (lambda payload: payload["assignments"][0].update(group="real_group"), "study:assignment_group"),
        (lambda payload: payload["assignments"][0].update(session="private_session"), "study:assignment_session"),
        (lambda payload: payload["thresholds"].__setitem__(0, float("nan")), "study:threshold"),
        (lambda payload: payload.update(minimum_calibration_recall=float("inf")), "study:minimum_calibration_recall"),
    ],
)
def test_unsafe_labels_and_nonfinite_settings_fail_closed(tmp_path, mutate, failure):
    payload = manifest_payload()
    mutate(payload)

    result = ps.evaluate_files(FIXTURE, write_manifest(tmp_path, payload))

    assert result["failures"] == [failure]
    assert "real_group" not in repr(result)
    assert "private_session" not in repr(result)


def test_output_is_aggregate_only_and_contains_no_assignment_or_fixture_content():
    result = ps.evaluate_files(FIXTURE, MANIFEST)
    rendered = json.dumps(result, ensure_ascii=False, sort_keys=True)
    manifest = manifest_payload()

    for assignment in manifest["assignments"]:
        assert json.dumps(assignment["case_id"], ensure_ascii=False) not in rendered
        assert json.dumps(assignment["group"], ensure_ascii=False) not in rendered
        assert json.dumps(assignment["session"], ensure_ascii=False) not in rendered
    for forbidden in ("有没有人懂", "私聊", "技术问题", "群友", "http://", "https://"):
        assert forbidden not in rendered
    assert "probability_calibration_available" in result
    assert result["probability_calibration_available"] is False
    lowered = rendered.lower()
    for unavailable in ("brier", "ece", "nll", "reliability", "calibrated_probability"):
        assert unavailable not in lowered


def test_shared_binary_metrics_preserve_existing_schema_v1_evaluator_results():
    result = pe.evaluate_file(FIXTURE)

    assert result["schema_version"] == 1
    assert result["calibration_metrics_available"] is False
    assert result["arms"]["b2_current_heuristic"]["precision"] == 0.9167
    assert result["arms"]["b2_current_heuristic"]["recall"] == 0.6111
    assert result["arms"]["a4_agent_state"]["precision"] == 0.9412
    assert result["arms"]["a4_agent_state"]["recall"] == 0.8889
    assert result["arms"]["a4_agent_state"]["confusion"] == {
        "tp": 16,
        "fp": 1,
        "tn": 17,
        "fn": 2,
    }


def test_study_module_has_no_runtime_network_model_or_storage_imports():
    source = inspect.getsource(ps)
    forbidden = (
        "import runtime",
        "from .runtime",
        "import socket",
        "import requests",
        "import httpx",
        "import sqlite3",
        "import asyncio",
        "import threading",
        "import subprocess",
        "os.getenv",
        "import search",
        "import model",
    )
    assert not any(item in source for item in forbidden)
