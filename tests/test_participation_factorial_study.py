import copy
import hashlib
import inspect
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_eval as pe
from qq_hermes_bridge import participation_factorial_study as pfs
from qq_hermes_bridge import participation_role_study as prs
from qq_hermes_bridge import participation_study as ps


FIXTURE = Path(__file__).parent / "fixtures" / "participation_social_role_challenge.json"
MANIFEST = Path(__file__).parent / "fixtures" / "participation_social_role_factorial_assignments.json"
ROLE_MANIFEST = Path(__file__).parent / "fixtures" / "participation_social_role_assignments.json"
LEGACY_FIXTURE = Path(__file__).parent / "fixtures" / "participation_ablation_baseline.json"
LEGACY_MANIFEST = Path(__file__).parent / "fixtures" / "participation_study_assignments.json"


def fixture_payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def manifest_payload():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def write_json(tmp_path, name, payload):
    tmp_path.mkdir(parents=True, exist_ok=True)
    target = tmp_path / name
    target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return target


@pytest.fixture(scope="module")
def factorial_result():
    return pfs.evaluate_files(FIXTURE, MANIFEST)


def test_authoritative_factorial_study_attributes_held_out_gain_to_role_factor(factorial_result):
    result = factorial_result
    test = result["held_out_test"]

    assert result["failures"] == []
    assert result["case_count"] == 30
    assert result["fixed_threshold"] == 16.0
    assert result["conditions"] == list(pfs.CONDITIONS)
    assert result["contrasts"] == list(pfs.CONTRASTS)
    assert result["external_calls"] == 0
    assert result["probability_calibration_available"] is False
    assert result["parity"] == {
        "full_matches_default_a5": True,
        "disabled_a5_matches_a4": True,
    }

    control = test["metrics"]["a4_control"]
    role_only = test["metrics"]["a5_role_only"]
    rejection_only = test["metrics"]["a5_rejection_only"]
    full = test["metrics"]["a5_full"]
    assert (control["precision"], control["recall"], control["high_risk_false_speak_rate"]) == (
        0.8333,
        1.0,
        0.1667,
    )
    assert (role_only["precision"], role_only["recall"], role_only["high_risk_false_speak_rate"]) == (
        1.0,
        1.0,
        0.0,
    )
    assert rejection_only == control
    assert full == role_only
    assert test["contrasts"]["role_without_rejection"] == {
        "precision": 0.1667,
        "recall": 0.0,
        "coverage": -0.0667,
        "high_risk_false_speak_rate": -0.1667,
    }
    assert test["contrasts"]["rejection_without_role"] == {
        "precision": 0.0,
        "recall": 0.0,
        "coverage": 0.0,
        "high_risk_false_speak_rate": 0.0,
    }
    assert test["contrasts"]["role_given_rejection"] == test["contrasts"]["full_vs_control"]
    assert test["contrasts"]["rejection_given_role"] == test["contrasts"]["rejection_without_role"]
    assert test["gate"]["passed"] is True
    assert all(test["gate"]["checks"].values())


def test_development_split_exercises_distinct_role_and_rejection_corrections(factorial_result):
    development = factorial_result["development"]

    assert development["metrics"]["a4_control"]["precision"] == 0.7143
    assert development["metrics"]["a5_role_only"]["precision"] == 0.8333
    assert development["metrics"]["a5_rejection_only"]["precision"] == 0.8333
    assert development["metrics"]["a5_full"]["precision"] == 1.0
    assert development["transitions_from_control"]["a5_role_only"]["speak_to_silence"] == 1
    assert development["transitions_from_control"]["a5_rejection_only"]["speak_to_silence"] == 1
    assert development["transitions_from_control"]["a5_full"]["speak_to_silence"] == 2
    assert development["factor_coverage"]["recent_rejection_count"] == 1
    assert development["factor_coverage"]["role_distribution"] == {
        "helper": 4,
        "banter_peer": 1,
        "companion": 1,
        "observer": 4,
        "unclear": 5,
    }


def test_held_out_transitions_show_rejection_factor_has_no_marginal_challenge(factorial_result):
    test = factorial_result["held_out_test"]

    assert test["transitions_from_control"]["a5_role_only"]["speak_to_silence"] == 1
    assert test["transitions_from_control"]["a5_rejection_only"]["speak_to_silence"] == 0
    assert test["transitions_from_control"]["a5_full"]["speak_to_silence"] == 1
    assert test["factor_coverage"]["recent_rejection_count"] == 1
    assert test["factor_coverage"]["role_distribution"] == {
        "helper": 3,
        "banter_peer": 3,
        "companion": 1,
        "observer": 3,
        "unclear": 5,
    }


def test_factorial_cluster_bootstrap_is_deterministic_and_bounded(factorial_result):
    first = factorial_result
    second = pfs.evaluate_files(FIXTURE, MANIFEST)

    assert json.dumps(first, ensure_ascii=False, sort_keys=True) == json.dumps(
        second,
        ensure_ascii=False,
        sort_keys=True,
    )
    bootstrap = first["cluster_bootstrap"]
    assert bootstrap["group_cluster"]["cluster_count"] == 3
    assert bootstrap["session_cluster"]["cluster_count"] == 9
    assert bootstrap["group_cluster"]["contrast_intervals"]["full_vs_control"]["precision"] == {
        "point": 0.1667,
        "lower": 0.0,
        "upper": 0.3333,
    }
    assert bootstrap["session_cluster"]["contrast_intervals"]["full_vs_control"]["precision"] == {
        "point": 0.1667,
        "lower": 0.0,
        "upper": 0.4,
    }
    for cluster in ("group_cluster", "session_cluster"):
        for contrast in pfs.CONTRASTS:
            for interval in bootstrap[cluster]["contrast_intervals"][contrast].values():
                assert -1.0 <= interval["lower"] <= interval["upper"] <= 1.0
                assert -1.0 <= interval["point"] <= 1.0


def test_existing_role_and_legacy_studies_remain_exactly_stable(factorial_result):
    role = prs.evaluate_files(FIXTURE, ROLE_MANIFEST)
    legacy_eval = pe.evaluate_file(LEGACY_FIXTURE)
    legacy_study = ps.evaluate_files(LEGACY_FIXTURE, LEGACY_MANIFEST)

    assert role["failures"] == []
    assert role["held_out_test"]["metrics"]["a4_agent_state"] == factorial_result[
        "held_out_test"
    ]["metrics"]["a4_control"]
    assert role["held_out_test"]["metrics"]["a5_social_role"] == factorial_result[
        "held_out_test"
    ]["metrics"]["a5_full"]
    assert legacy_eval["case_count"] == 43
    assert legacy_eval["arm_count"] == 8
    assert legacy_eval["arms"]["a4_agent_state"]["precision"] == 0.9412
    assert legacy_study["selection"]["selected_threshold"] == 16.0


def test_factorial_fixture_and_manifest_are_exactly_pinned(tmp_path):
    assert hashlib.sha256(FIXTURE.read_bytes()).hexdigest() == pfs.AUTHORITATIVE_DATASET_SHA256
    changed = tmp_path / "changed.json"
    changed.write_bytes(FIXTURE.read_bytes() + b"\n")

    result = pfs.evaluate_files(changed, MANIFEST)
    manifest = manifest_payload()
    manifest["dataset_sha256"] = "0" * 64
    manifest_result = pfs.evaluate_files(FIXTURE, write_json(tmp_path, "manifest.json", manifest))

    assert result["failures"] == ["factorial_study:dataset_hash_mismatch"]
    assert manifest_result["failures"] == ["factorial_study:dataset_hash_pin"]


@pytest.mark.parametrize(
    ("mutate", "failure"),
    [
        (lambda value: value.update(fixed_threshold=17), "factorial_study:fixed_threshold"),
        (lambda value: value.update(conditions=list(reversed(pfs.CONDITIONS))), "factorial_study:conditions"),
        (lambda value: value.update(contrasts=list(reversed(pfs.CONTRASTS))), "factorial_study:contrasts"),
        (lambda value: value.update(minimum_test_recall=float("nan")), "factorial_study:minimum_test_recall"),
        (lambda value: value["bootstrap"].update(samples=99), "factorial_study:bootstrap_samples"),
        (lambda value: value["assignments"][0].update(group="private_group"), "factorial_study:assignment_group"),
    ],
)
def test_fixed_design_and_unsafe_values_fail_closed(tmp_path, mutate, failure):
    payload = manifest_payload()
    mutate(payload)

    result = pfs.evaluate_files(FIXTURE, write_json(tmp_path, "manifest.json", payload))

    assert result["failures"] == [failure]
    assert "private_group" not in repr(result)


@pytest.mark.parametrize(
    ("mutation", "failure"),
    [
        ("missing", "factorial_study:assignment_missing"),
        ("duplicate", "factorial_study:assignment_duplicate"),
        ("unknown", "factorial_study:assignment_unknown"),
    ],
)
def test_assignment_mutations_fail_with_fixed_codes(tmp_path, mutation, failure):
    payload = manifest_payload()
    if mutation == "missing":
        payload["assignments"].pop()
    elif mutation == "duplicate":
        payload["assignments"].append(copy.deepcopy(payload["assignments"][0]))
    else:
        payload["assignments"][0]["case_id"] = "unknown_factorial_case"

    result = pfs.evaluate_files(FIXTURE, write_json(tmp_path, "manifest.json", payload))

    assert result["failures"] == [failure]
    assert "unknown_factorial_case" not in repr(result)


def test_factorial_rejection_coverage_is_required_in_both_splits(tmp_path):
    payload = fixture_payload()
    for case in payload["cases"]:
        if case["id"] == "role_test_reject_banter":
            case["state"]["recent_bot_rejection"] = False
    changed = write_json(tmp_path, "dataset.json", payload)
    changed_hash = hashlib.sha256(changed.read_bytes()).hexdigest()
    manifest = manifest_payload()
    manifest["dataset_sha256"] = changed_hash

    original = pfs.AUTHORITATIVE_DATASET_SHA256
    try:
        pfs.AUTHORITATIVE_DATASET_SHA256 = changed_hash
        result = pfs.evaluate_files(changed, write_json(tmp_path, "manifest.json", manifest))
    finally:
        pfs.AUTHORITATIVE_DATASET_SHA256 = original

    assert result["failures"] == ["factorial_study:rejection_coverage"]


def test_output_is_aggregate_only_and_contains_no_fixture_or_assignment_values(factorial_result):
    result = factorial_result
    rendered = json.dumps(result, ensure_ascii=False, sort_keys=True)
    fixture = fixture_payload()
    manifest = manifest_payload()

    for case in fixture["cases"]:
        assert json.dumps(case["id"], ensure_ascii=False) not in rendered
        assert case["current"]["text"] not in rendered
    for assignment in manifest["assignments"]:
        assert json.dumps(assignment["group"], ensure_ascii=False) not in rendered
        assert json.dumps(assignment["session"], ensure_ascii=False) not in rendered
    lowered = rendered.lower()
    for forbidden_key in ("brier", "ece", "nll", "reliability", "calibrated_probability"):
        assert f'"{forbidden_key}"' not in lowered
    assert "http://" not in lowered
    assert "https://" not in lowered


def test_factorial_modules_have_no_runtime_network_model_or_storage_imports():
    source = inspect.getsource(participation) + inspect.getsource(pfs)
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
