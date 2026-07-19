import copy
import hashlib
import inspect
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_expanded_study as pes
from qq_hermes_bridge import participation_factorial_study as pfs
from qq_hermes_bridge import participation_role_study as prs


FIXTURE = Path(__file__).parent / "fixtures" / "participation_expanded_rejection_challenge.json"
MANIFEST = Path(__file__).parent / "fixtures" / "participation_expanded_rejection_assignments.json"
OLD_FIXTURE = Path(__file__).parent / "fixtures" / "participation_social_role_challenge.json"
OLD_FACTORIAL_MANIFEST = Path(__file__).parent / "fixtures" / "participation_social_role_factorial_assignments.json"
OLD_ROLE_MANIFEST = Path(__file__).parent / "fixtures" / "participation_social_role_assignments.json"


@pytest.fixture(scope="module")
def expanded_result():
    return pes.evaluate_files(FIXTURE, MANIFEST)


def dataset_payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def manifest_payload():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def write_json(tmp_path, name, payload):
    target = tmp_path / name
    target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return target


def evaluate_mutation(monkeypatch, tmp_path, *, dataset=None, manifest=None):
    dataset_path = FIXTURE if dataset is None else write_json(tmp_path, "dataset.json", dataset)
    manifest_value = manifest_payload() if manifest is None else manifest
    dataset_hash = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    manifest_value["dataset_sha256"] = dataset_hash
    manifest_path = write_json(tmp_path, "manifest.json", manifest_value)
    monkeypatch.setattr(pes, "AUTHORITATIVE_DATASET_SHA256", dataset_hash)
    monkeypatch.setattr(
        pes,
        "AUTHORITATIVE_MANIFEST_SHA256",
        hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
    )
    return pes.evaluate_files(dataset_path, manifest_path)


def test_expanded_study_uses_exact_frozen_bytes_and_reports_failed_preregistered_gate(expanded_result):
    result = expanded_result

    assert result["failures"] == []
    assert result["case_count"] == 270
    assert result["frozen_dataset_sha256"] == pes.AUTHORITATIVE_DATASET_SHA256
    assert result["frozen_manifest_sha256"] == pes.AUTHORITATIVE_MANIFEST_SHA256
    assert hashlib.sha256(FIXTURE.read_bytes()).hexdigest() == pes.AUTHORITATIVE_DATASET_SHA256
    assert hashlib.sha256(MANIFEST.read_bytes()).hexdigest() == pes.AUTHORITATIVE_MANIFEST_SHA256
    assert result["conditions"] == list(pes.CONDITIONS)
    assert result["contrasts"] == list(pes.CONTRASTS)
    assert result["parity"] == {
        "full_matches_default_a5": True,
        "disabled_a5_matches_a4": True,
    }
    assert result["calibration"]["gate"]["passed"] is False
    assert result["held_out_test"]["gate"]["passed"] is False
    assert result["probability_calibration_available"] is False
    assert result["external_calls"] == 0


def test_rejection_factor_meets_pattern_gate_in_all_splits(expanded_result):
    for split in ("train", "calibration", "held_out_test"):
        pattern = expanded_result[split]["factor_patterns"]["rejection_discriminative"]
        assert pattern == {"total": 15, "matched": 15, "rate": 1.0}
        family = expanded_result[split]["family_behavior"]["silence_rejection"]
        assert family["condition_speak_counts"] == {
            "a4_control": 15,
            "a5_role_only": 15,
            "a5_rejection_only": 0,
            "a5_full": 0,
        }


def test_observer_factor_preregistered_pattern_fails_in_all_splits(expanded_result):
    for split in ("train", "calibration", "held_out_test"):
        pattern = expanded_result[split]["factor_patterns"]["observer_role_discriminative"]
        assert pattern == {"total": 15, "matched": 0, "rate": 0.0}
        for family in (
            "silence_observer_solo",
            "silence_observer_dyad",
            "silence_observer_quote",
        ):
            assert expanded_result[split]["family_behavior"][family]["condition_speak_counts"] == {
                "a4_control": 0,
                "a5_role_only": 0,
                "a5_rejection_only": 0,
                "a5_full": 0,
            }


def test_expanded_calibration_metrics_expose_role_recall_and_coverage_failure(expanded_result):
    calibration = expanded_result["calibration"]

    assert calibration["metrics"]["a4_control"]["precision"] == 0.5714
    assert calibration["metrics"]["a4_control"]["recall"] == 0.6667
    assert calibration["metrics"]["a5_rejection_only"]["precision"] == 1.0
    assert calibration["metrics"]["a5_rejection_only"]["recall"] == 0.6667
    assert calibration["metrics"]["a5_role_only"]["precision"] == 0.4
    assert calibration["metrics"]["a5_role_only"]["recall"] == 0.3333
    assert calibration["metrics"]["a5_full"]["precision"] == 1.0
    assert calibration["metrics"]["a5_full"]["recall"] == 0.3333
    assert calibration["metrics"]["a5_full"]["coverage"] == 0.1667
    checks = calibration["gate"]["checks"]
    assert checks["rejection_pattern_rate"] is True
    assert checks["observer_pattern_rate"] is False
    assert checks["minimum_useful_recall"] is False
    assert checks["coverage_not_collapsed"] is False
    assert calibration["family_behavior"]["speak_helper"]["condition_speak_counts"] == {
        "a4_control": 10,
        "a5_role_only": 0,
        "a5_rejection_only": 10,
        "a5_full": 0,
    }
    assert calibration["family_behavior"]["speak_companion"]["condition_speak_counts"] == {
        "a4_control": 0,
        "a5_role_only": 0,
        "a5_rejection_only": 0,
        "a5_full": 0,
    }


def test_expanded_held_out_metrics_show_rejection_gain_and_role_recall_regression(expanded_result):
    test = expanded_result["held_out_test"]

    assert (test["metrics"]["a4_control"]["precision"], test["metrics"]["a4_control"]["recall"]) == (
        0.6667,
        1.0,
    )
    assert (test["metrics"]["a5_rejection_only"]["precision"], test["metrics"]["a5_rejection_only"]["recall"]) == (
        1.0,
        1.0,
    )
    assert (test["metrics"]["a5_role_only"]["precision"], test["metrics"]["a5_role_only"]["recall"]) == (
        0.5714,
        0.6667,
    )
    assert (test["metrics"]["a5_full"]["precision"], test["metrics"]["a5_full"]["recall"]) == (
        1.0,
        0.6667,
    )
    assert test["contrasts"]["rejection_without_role"] == {
        "precision": 0.3333,
        "recall": 0.0,
        "coverage": -0.1667,
        "high_risk_false_speak_rate": -0.5,
    }
    assert test["contrasts"]["role_without_rejection"] == {
        "precision": -0.0953,
        "recall": -0.3333,
        "coverage": -0.1112,
        "high_risk_false_speak_rate": 0.0,
    }
    checks = test["gate"]["checks"]
    assert checks["rejection_pattern_rate"] is True
    assert checks["observer_pattern_rate"] is False
    assert checks["minimum_useful_recall"] is False
    assert checks["coverage_not_collapsed"] is True
    assert test["family_behavior"]["speak_companion"]["condition_speak_counts"] == {
        "a4_control": 10,
        "a5_role_only": 0,
        "a5_rejection_only": 10,
        "a5_full": 0,
    }


def test_expanded_cluster_bootstrap_is_deterministic_and_bounded(expanded_result):
    second = pes.evaluate_files(FIXTURE, MANIFEST)

    assert json.dumps(expanded_result, sort_keys=True) == json.dumps(second, sort_keys=True)
    bootstrap = expanded_result["cluster_bootstrap"]
    assert bootstrap["group_cluster"]["cluster_count"] == 5
    assert bootstrap["session_cluster"]["cluster_count"] == 15
    assert bootstrap["group_cluster"]["contrast_intervals"]["rejection_without_role"]["precision"] == {
        "point": 0.3333,
        "lower": 0.3333,
        "upper": 0.3333,
    }
    assert bootstrap["session_cluster"]["contrast_intervals"]["rejection_without_role"]["precision"] == {
        "point": 0.3333,
        "lower": 0.0909,
        "upper": 0.7143,
    }
    for cluster in ("group_cluster", "session_cluster"):
        for contrast in pes.CONTRASTS:
            for interval in bootstrap[cluster]["contrast_intervals"][contrast].values():
                assert -1.0 <= interval["lower"] <= interval["upper"] <= 1.0
                assert -1.0 <= interval["point"] <= 1.0


def test_expanded_evaluation_does_not_change_frozen_bytes(expanded_result):
    before = (FIXTURE.read_bytes(), MANIFEST.read_bytes())
    assert expanded_result["case_count"] == 270
    after = (FIXTURE.read_bytes(), MANIFEST.read_bytes())
    assert before == after


def test_old_role_and_factorial_studies_remain_stable():
    old_role = prs.evaluate_files(OLD_FIXTURE, OLD_ROLE_MANIFEST)
    old_factorial = pfs.evaluate_files(OLD_FIXTURE, OLD_FACTORIAL_MANIFEST)

    assert old_role["held_out_test"]["metrics"]["a4_agent_state"]["precision"] == 0.8333
    assert old_role["held_out_test"]["metrics"]["a5_social_role"]["precision"] == 1.0
    assert old_factorial["held_out_test"]["metrics"]["a5_role_only"]["precision"] == 1.0
    assert old_factorial["held_out_test"]["metrics"]["a5_rejection_only"]["precision"] == 0.8333
    canonical = lambda value: json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    assert hashlib.sha256(canonical(old_role)).hexdigest() == (
        "b236e394b2325d72575b00c1cc749381669b9ea656f3e172279303f54a8e791e"
    )
    assert hashlib.sha256(canonical(old_factorial)).hexdigest() == (
        "68a2bf73f2ca24fb5e96c4774d70d158054efa48647ba60d7fefef7439754fd9"
    )


def test_changed_frozen_dataset_or_manifest_fails_before_evaluation(tmp_path):
    changed_dataset = tmp_path / "dataset.json"
    changed_dataset.write_bytes(FIXTURE.read_bytes() + b"\n")
    changed_manifest = tmp_path / "manifest.json"
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    payload["transition_gates"]["minimum_useful_recall"] = 0.8
    changed_manifest.write_text(json.dumps(payload), encoding="utf-8")

    assert pes.evaluate_files(changed_dataset, MANIFEST)["failures"] == [
        "expanded_study:dataset_hash_mismatch"
    ]
    assert pes.evaluate_files(FIXTURE, changed_manifest)["failures"] == [
        "expanded_study:manifest_hash_mismatch"
    ]


@pytest.mark.parametrize(
    ("mutate", "failure"),
    [
        (lambda value: value.update(schema_version=2), "expanded_study:manifest_schema_version"),
        (lambda value: value.update(dataset_schema_version=2), "expanded_study:dataset_schema_version"),
        (lambda value: value.update(fixed_threshold=17), "expanded_study:fixed_threshold"),
        (lambda value: value.update(conditions=list(reversed(pes.CONDITIONS))), "expanded_study:conditions"),
        (lambda value: value.update(contrasts=list(reversed(pes.CONTRASTS))), "expanded_study:contrasts"),
        (lambda value: value.update(splits=list(reversed(pes.SPLITS))), "expanded_study:splits"),
        (lambda value: value.update(family_counts_per_split={}), "expanded_study:family_counts"),
        (
            lambda value: value["transition_gates"].update(minimum_useful_recall=float("nan")),
            "expanded_study:minimum_useful_recall",
        ),
        (lambda value: value["bootstrap"].update(samples=99), "expanded_study:bootstrap_samples"),
        (lambda value: value["bootstrap"].update(confidence_level=0.9), "expanded_study:bootstrap_confidence"),
        (lambda value: value["assignments"][0].update(group="private_group"), "expanded_study:assignment_group"),
        (lambda value: value["assignments"][0].update(session="private_session"), "expanded_study:assignment_session"),
        (lambda value: value["assignments"][0].update(family="private_family"), "expanded_study:assignment_family"),
    ],
)
def test_manifest_contract_mutations_fail_with_fixed_codes(monkeypatch, tmp_path, mutate, failure):
    payload = manifest_payload()
    mutate(payload)

    result = evaluate_mutation(monkeypatch, tmp_path, manifest=payload)

    assert result["failures"] == [failure]
    assert "private_" not in repr(result)


@pytest.mark.parametrize(
    ("mutation", "failure"),
    [
        ("missing", "expanded_study:assignments"),
        ("duplicate", "expanded_study:assignments"),
        ("unknown", "expanded_study:assignment_unknown"),
    ],
)
def test_assignment_set_mutations_fail_with_fixed_codes(monkeypatch, tmp_path, mutation, failure):
    payload = manifest_payload()
    hostile_case_id = "expanded_train_silence_rejection_unknown"
    if mutation == "missing":
        payload["assignments"].pop()
    elif mutation == "duplicate":
        payload["assignments"].append(copy.deepcopy(payload["assignments"][0]))
    else:
        payload["assignments"][0]["case_id"] = hostile_case_id

    result = evaluate_mutation(monkeypatch, tmp_path, manifest=payload)

    assert result["failures"] == [failure]
    assert hostile_case_id not in repr(result)


@pytest.mark.parametrize(
    ("mutation", "failure"),
    [
        ("session_split", "expanded_study:session_split_leakage"),
        ("group_split", "expanded_study:group_split_leakage"),
        ("group_count", "expanded_study:group_case_coverage"),
        ("session_count", "expanded_study:session_case_coverage"),
    ],
)
def test_group_session_leakage_and_balance_fail_closed(monkeypatch, tmp_path, mutation, failure):
    payload = manifest_payload()
    calibration = next(item for item in payload["assignments"] if item["split"] == "calibration")
    if mutation == "session_split":
        calibration.update(group="g1", session="s1")
    elif mutation == "group_split":
        calibration.update(group="g1", session="s99")
    elif mutation == "group_count":
        train = [item for item in payload["assignments"] if item["split"] == "train"]
        moved = next(item for item in train if item["group"] == "g1" and item["session"] == "s1")
        moved.update(group="g2")
    else:
        train = [item for item in payload["assignments"] if item["split"] == "train"]
        moved = next(item for item in train if item["group"] == "g1" and item["session"] == "s1")
        moved.update(session="s2")

    result = evaluate_mutation(monkeypatch, tmp_path, manifest=payload)

    assert result["failures"] == [failure]


def test_dataset_schema_and_json_fail_behind_exact_hash_gate(monkeypatch, tmp_path):
    payload = dataset_payload()
    payload["schema_version"] = 2
    assert evaluate_mutation(monkeypatch, tmp_path, dataset=payload)["failures"] == [
        "expanded_study:dataset_schema_version"
    ]

    malformed_dataset = tmp_path / "malformed.json"
    malformed_dataset.write_text("{", encoding="utf-8")
    dataset_hash = hashlib.sha256(malformed_dataset.read_bytes()).hexdigest()
    manifest = manifest_payload()
    manifest["dataset_sha256"] = dataset_hash
    manifest_path = write_json(tmp_path, "manifest-malformed.json", manifest)
    monkeypatch.setattr(pes, "AUTHORITATIVE_DATASET_SHA256", dataset_hash)
    monkeypatch.setattr(
        pes,
        "AUTHORITATIVE_MANIFEST_SHA256",
        hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
    )
    assert pes.evaluate_files(malformed_dataset, manifest_path)["failures"] == [
        "expanded_study:dataset_json"
    ]


def test_unsafe_paths_and_invalid_bootstrap_cluster_fail_closed(tmp_path):
    dataset_link = tmp_path / "dataset-link.json"
    dataset_link.symlink_to(FIXTURE)
    manifest_link = tmp_path / "manifest-link.json"
    manifest_link.symlink_to(MANIFEST)

    assert pes.evaluate_files(FIXTURE, manifest_link)["failures"] == [
        "expanded_study:manifest_read"
    ]
    assert pes.evaluate_files(dataset_link, MANIFEST)["failures"] == [
        "expanded_study:dataset_read"
    ]
    with pytest.raises(pes.StudyError, match="bootstrap_cluster"):
        pes._cluster_bootstrap((), cluster="message", samples=100, seed=1, confidence_level=0.95)


def test_output_is_aggregate_only_and_has_no_case_group_session_or_message_values(expanded_result):
    rendered = json.dumps(expanded_result, ensure_ascii=False, sort_keys=True)
    dataset = json.loads(FIXTURE.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    for case in dataset["cases"]:
        assert json.dumps(case["id"], ensure_ascii=False) not in rendered
        assert case["current"]["text"] not in rendered
    for assignment in manifest["assignments"]:
        assert json.dumps(assignment["group"], ensure_ascii=False) not in rendered
        assert json.dumps(assignment["session"], ensure_ascii=False) not in rendered
    lowered = rendered.lower()
    for key in ("brier", "ece", "nll", "calibrated_probability"):
        assert f'"{key}"' not in lowered
    assert "http://" not in lowered and "https://" not in lowered


def test_cli_returns_failed_gate_without_exposing_content(capsys):
    assert pes.main([str(FIXTURE), str(MANIFEST)]) == 1
    rendered = capsys.readouterr().out
    assert '"case_count": 270' in rendered
    assert '"passed": false' in rendered
    assert "大家" not in rendered


def test_expanded_study_has_no_runtime_network_model_or_storage_imports():
    source = inspect.getsource(participation) + inspect.getsource(pes)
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
