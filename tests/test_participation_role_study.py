import copy
import hashlib
import inspect
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_eval as pe
from qq_hermes_bridge import participation_role_study as prs
from qq_hermes_bridge import participation_study as ps


FIXTURE = Path(__file__).parent / "fixtures" / "participation_social_role_challenge.json"
MANIFEST = Path(__file__).parent / "fixtures" / "participation_social_role_assignments.json"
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


def test_authoritative_role_study_improves_fixed_threshold_held_out_metrics():
    result = prs.evaluate_files(FIXTURE, MANIFEST)
    test = result["held_out_test"]

    assert result["failures"] == []
    assert result["case_count"] == 30
    assert result["fixed_threshold"] == 16.0
    assert result["conditions"] == ["a4_agent_state", "a5_social_role"]
    assert result["external_calls"] == 0
    assert result["probability_calibration_available"] is False
    assert result["split_summary"]["development"]["case_count"] == 15
    assert result["split_summary"]["test"]["case_count"] == 15
    assert test["metrics"]["a4_agent_state"]["precision"] == 0.8333
    assert test["metrics"]["a4_agent_state"]["recall"] == 1.0
    assert test["metrics"]["a4_agent_state"]["high_risk_false_speak_rate"] == 0.1667
    assert test["metrics"]["a5_social_role"]["precision"] == 1.0
    assert test["metrics"]["a5_social_role"]["recall"] == 1.0
    assert test["metrics"]["a5_social_role"]["high_risk_false_speak_rate"] == 0.0
    assert test["paired_delta"] == {
        "precision": 0.1667,
        "recall": 0.0,
        "coverage": -0.0667,
        "high_risk_false_speak_rate": -0.1667,
    }
    assert test["gate"]["passed"] is True
    assert all(test["gate"]["checks"].values())


def test_role_distribution_and_paired_cluster_bootstrap_are_deterministic():
    first = prs.evaluate_files(FIXTURE, MANIFEST)
    second = prs.evaluate_files(FIXTURE, MANIFEST)

    assert json.dumps(first, ensure_ascii=False, sort_keys=True) == json.dumps(
        second,
        ensure_ascii=False,
        sort_keys=True,
    )
    assert first["held_out_test"]["role_distribution"] == {
        "helper": 3,
        "banter_peer": 3,
        "companion": 1,
        "observer": 3,
        "unclear": 5,
    }
    bootstrap = first["cluster_bootstrap"]
    assert bootstrap["group_cluster"]["cluster_count"] == 3
    assert bootstrap["session_cluster"]["cluster_count"] == 9
    for cluster in ("group_cluster", "session_cluster"):
        for interval in bootstrap[cluster]["delta_intervals"].values():
            assert -1.0 <= interval["lower"] <= interval["upper"] <= 1.0
            assert -1.0 <= interval["point"] <= 1.0


def test_schema_v2_fixture_is_new_and_schema_v1_results_remain_stable():
    current = fixture_payload()
    legacy = json.loads(LEGACY_FIXTURE.read_text(encoding="utf-8"))

    assert current["schema_version"] == pe.ROLE_SCHEMA_VERSION
    assert set(item["id"] for item in current["cases"]).isdisjoint(
        item["id"] for item in legacy["cases"]
    )
    assert set(item["category"] for item in current["cases"]).isdisjoint(
        item["category"] for item in legacy["cases"]
    )
    current_windows = {
        json.dumps(
            {key: value for key, value in item.items() if key not in {"id", "category"}},
            ensure_ascii=False,
            sort_keys=True,
        )
        for item in current["cases"]
    }
    legacy_windows = {
        json.dumps(
            {key: value for key, value in item.items() if key not in {"id", "category"}},
            ensure_ascii=False,
            sort_keys=True,
        )
        for item in legacy["cases"]
    }
    assert current_windows.isdisjoint(legacy_windows)

    legacy_eval = pe.evaluate_file(LEGACY_FIXTURE)
    legacy_study = ps.evaluate_files(LEGACY_FIXTURE, LEGACY_MANIFEST)
    assert legacy_eval["case_count"] == 43
    assert legacy_eval["arm_count"] == 8
    assert "a5_social_role" not in legacy_eval["arms"]
    assert legacy_eval["arms"]["a4_agent_state"]["precision"] == 0.9412
    assert legacy_study["failures"] == []
    assert legacy_study["selection"]["selected_threshold"] == 16.0


def test_schema_v2_requires_recent_rejection_and_accepts_numeric_baseline_commit(tmp_path):
    payload = fixture_payload()
    payload["cases"][0]["state"].pop("recent_bot_rejection")

    result = pe.evaluate_payload(payload)

    assert result["failures"] == ["schema:state_fields"]
    assert "31cc12634931" not in repr(result)


def test_role_fixture_and_manifest_hashes_are_exactly_pinned(tmp_path):
    assert hashlib.sha256(FIXTURE.read_bytes()).hexdigest() == prs.AUTHORITATIVE_DATASET_SHA256
    changed = tmp_path / "changed.json"
    changed.write_bytes(FIXTURE.read_bytes() + b"\n")

    result = prs.evaluate_files(changed, MANIFEST)
    manifest = manifest_payload()
    manifest["dataset_sha256"] = "0" * 64
    manifest_result = prs.evaluate_files(FIXTURE, write_json(tmp_path, "manifest.json", manifest))

    assert result["failures"] == ["role_study:dataset_hash_mismatch"]
    assert manifest_result["failures"] == ["role_study:dataset_hash_pin"]


@pytest.mark.parametrize(
    ("mutation", "failure"),
    [
        ("missing", "role_study:assignment_missing"),
        ("duplicate", "role_study:assignment_duplicate"),
        ("unknown", "role_study:assignment_unknown"),
    ],
)
def test_assignment_mutations_fail_with_fixed_codes(tmp_path, mutation, failure):
    payload = manifest_payload()
    if mutation == "missing":
        payload["assignments"].pop()
    elif mutation == "duplicate":
        payload["assignments"].append(copy.deepcopy(payload["assignments"][0]))
    else:
        payload["assignments"][0]["case_id"] = "unknown_role_case"

    result = prs.evaluate_files(FIXTURE, write_json(tmp_path, "manifest.json", payload))

    assert result["failures"] == [failure]
    assert "unknown_role_case" not in repr(result)


def test_group_and_session_leakage_fail_separately(tmp_path):
    group_leak = manifest_payload()
    group_leak["assignments"][-1]["group"] = "g1"
    group_leak["assignments"][-1]["session"] = "s9"
    group_result = prs.evaluate_files(FIXTURE, write_json(tmp_path, "group.json", group_leak))

    session_leak = manifest_payload()
    session_leak["assignments"][-1]["group"] = "g1"
    session_leak["assignments"][-1]["session"] = "s1"
    session_result = prs.evaluate_files(FIXTURE, write_json(tmp_path, "session.json", session_leak))

    assert group_result["failures"] == ["role_study:group_split_leakage"]
    assert session_result["failures"] == ["role_study:session_split_leakage"]


@pytest.mark.parametrize(
    ("mutate", "failure"),
    [
        (lambda value: value.update(fixed_threshold=17), "role_study:fixed_threshold"),
        (lambda value: value.update(conditions=["a5_social_role", "a4_agent_state"]), "role_study:conditions"),
        (lambda value: value.update(minimum_test_recall=float("nan")), "role_study:minimum_test_recall"),
        (lambda value: value["assignments"][0].update(group="private_group"), "role_study:assignment_group"),
    ],
)
def test_fixed_design_and_unsafe_manifest_values_fail_closed(tmp_path, mutate, failure):
    payload = manifest_payload()
    mutate(payload)

    result = prs.evaluate_files(FIXTURE, write_json(tmp_path, "manifest.json", payload))

    assert result["failures"] == [failure]
    assert "private_group" not in repr(result)


def test_output_is_aggregate_only_and_has_no_fixture_or_assignment_content():
    result = prs.evaluate_files(FIXTURE, MANIFEST)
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
    for forbidden in ("brier", "ece", "nll", "reliability", "calibrated_probability", "http://", "https://"):
        assert forbidden not in lowered


def test_role_modules_have_no_runtime_network_model_or_storage_imports():
    source = inspect.getsource(participation) + inspect.getsource(prs)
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
