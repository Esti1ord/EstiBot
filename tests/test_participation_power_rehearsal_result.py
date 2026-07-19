from __future__ import annotations

import hashlib
import json
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import participation_power as power
from qq_hermes_bridge import participation_power_rehearsal as rehearsal


ROOT = Path(__file__).resolve().parent.parent
RESULT = ROOT / rehearsal.TRACKED_RESULT_RELATIVE_PATH
OUTER_SHA256 = "1c84b52aa2c2080a526f50654b2115d9f7dfcdb6f2711e7600cf5a546af7727e"
OUTER_SIGNATURE = "acd4ed726ae5c467c40b2ee0697f6fbd79ead618822ab83bdc66b587fe5297b4"
NESTED_SHA256 = "cf8eef629ec791fe5836832369300f511a5157c82d530790fab6a2b5e81937c8"
NESTED_SIGNATURE = "36e2c59f6b1f2ec64a496d9df9b3630d15af057edf0a5de386c6778071e79b79"
SOURCE_COMMIT = "6d6585205359c4e0a64ae86e8e991fab4ef945ec"


@pytest.fixture(scope="module")
def retained() -> tuple[bytes, dict[str, object]]:
    result_bytes = RESULT.read_bytes()
    return result_bytes, json.loads(result_bytes)


def test_retained_artifact_identity_and_private_mode(retained) -> None:
    result_bytes, payload = retained
    info = RESULT.lstat()
    assert stat.S_ISREG(info.st_mode)
    assert not RESULT.is_symlink()
    assert info.st_nlink == 1
    assert stat.S_IMODE(info.st_mode) == 0o600
    assert len(result_bytes) == 73584
    assert hashlib.sha256(result_bytes).hexdigest() == OUTER_SHA256
    assert payload["replay_signature_sha256"] == OUTER_SIGNATURE
    assert payload["nested_result_sha256"] == NESTED_SHA256
    assert payload["nested_replay_signature_sha256"] == NESTED_SIGNATURE
    assert payload["nested_result_byte_count"] == 71266


def test_retained_source_commits_and_execution_state(retained) -> None:
    _, payload = retained
    assert payload["source_commit"] == SOURCE_COMMIT
    assert payload["phase14a_protocol_commit"] == rehearsal.PHASE14A_PROTOCOL_COMMIT
    assert payload["phase14b_implementation_commit"] == rehearsal.PHASE14B_IMPLEMENTATION_COMMIT
    assert payload["phase14c_protocol_commit"] == rehearsal.PHASE14C_PROTOCOL_COMMIT
    assert payload["phase14d_implementation_commit"] == rehearsal.PHASE14D_IMPLEMENTATION_COMMIT
    assert payload["tracked_rehearsal_executed"] is True
    assert payload["status"] == "tracked_invented_power_rehearsal_passed"
    assert payload["mechanical_gates_passed"] is True


def test_all_mechanical_gates_and_negative_controls_pass(retained) -> None:
    _, payload = retained
    nested = payload["nested_aggregate"]
    assert nested["mechanical_gates_passed"] is True
    assert nested["mechanical_gates"] == {name: True for name in power.GATE_ORDER}
    by_id = {item["condition_id"]: item for item in nested["conditions"]}
    assert all(row["joint_advancement_power"] == 0.0 for row in by_id["P4"]["group_results"])
    assert all(row["joint_advancement_power"] == 0.0 for row in by_id["P5"]["group_results"])
    assert all(row["joint_advancement_power"] == 0.0 for row in by_id["P6"]["group_results"])


def test_exact_joint_power_curves_and_recommendations(retained) -> None:
    _, payload = retained
    nested = payload["nested_aggregate"]
    expected = {
        "P0": [0.2575, 0.395, 0.415, 0.4525, 0.5275, 0.545, 0.5725],
        "P1": [0.02, 0.02, 0.0025, 0.0025, 0.0, 0.0, 0.0],
        "P2": [0.0925, 0.095, 0.1125, 0.105, 0.13, 0.095, 0.055],
        "P3": [0.315, 0.35, 0.445, 0.48, 0.535, 0.605, 0.685],
        "P4": [0.0] * 7,
        "P5": [0.0] * 7,
        "P6": [0.0] * 7,
    }
    for condition in nested["conditions"]:
        assert [row["group_count"] for row in condition["group_results"]] == list(power.GROUP_COUNTS)
        assert [row["joint_advancement_power"] for row in condition["group_results"]] == expected[condition["condition_id"]]
        assert condition["recommendation"] == {"status": "not_reached", "group_count": None}
    assert payload["recommendations"] == [
        {"condition_id": condition_id, "status": "not_reached", "group_count": None}
        for condition_id in power.CONDITION_ORDER
    ]


def test_reference_and_sensitivity_g20_means_are_pinned(retained) -> None:
    _, payload = retained
    by_id = {item["condition_id"]: item for item in payload["nested_aggregate"]["conditions"]}
    expected = {
        "P0": (
            0.6757628939138705, 0.7606541550298792, 0.08489126111600859,
            0.7802697025499177, 0.7601562755219412, -0.020113427027976413,
            0.3649972007123557,
        ),
        "P1": (
            0.6746489116413783, 0.7161471502282498, 0.041498238586871655,
            0.7825000178046828, 0.7724896219426821, -0.010010395862000594,
            0.19372798399622262,
        ),
        "P2": (
            0.6816395107624175, 0.7429522918989657, 0.0613127811365483,
            0.7806686609243773, 0.7601196412338233, -0.020549019690553873,
            0.29276970402108327,
        ),
        "P3": (
            0.4063981891396986, 0.5113630775311901, 0.10496488839149151,
            0.7769508721286261, 0.7560401874798695, -0.020910684648756755,
            0.3696341914670552,
        ),
        "P4": (
            0.6765792365477608, 0.7406209800344166, 0.06404174348665598,
            0.778267298314544, 0.6787729576570307, -0.09949434065751328,
            0.36403500296972957,
        ),
        "P5": (
            0.6703211730290264, None, None, 0.7802747548506896, 0.0,
            -0.7802747548506896, 1.0,
        ),
        "P6": (
            0.6761132539982337, 0.6761132539982337, 0.0, 0.7805693439342405,
            0.7805693439342405, 0.0, 0.0,
        ),
    }
    for condition_id, values in expected.items():
        means = by_id[condition_id]["group_results"][-1]["mean_metrics"]
        assert (
            means["baseline_precision"],
            means["challenger_precision"],
            means["precision_delta"],
            means["baseline_recall"],
            means["challenger_recall"],
            means["recall_delta"],
            means["high_risk_relative_reduction"],
        ) == values
    p5 = by_id["P5"]["group_results"][-1]["mean_metrics"]
    assert p5["challenger_precision"] is None
    assert p5["challenger_recall"] == 0.0
    p5_row = by_id["P5"]["group_results"][-1]
    assert p5_row["defined_metric_counts"]["challenger_precision"] == 0
    assert p5_row["defined_metric_counts"]["precision_delta"] == 0
    assert p5_row["undefined_metric_count"] == 800


def test_false_authorization_and_zero_call_boundaries(retained) -> None:
    _, payload = retained
    assert payload["real_pilot_parameters_available"] is False
    assert payload["human_evidence_available"] is False
    assert payload["human_study_authorized"] is False
    assert payload["runtime_integration"] is False
    assert all(payload[name] == 0 for name in power.ZERO_FIELDS)
    nested = payload["nested_aggregate"]
    assert nested["real_pilot_parameters_available"] is False
    assert nested["human_evidence_available"] is False
    assert nested["human_study_authorized"] is False
    assert nested["runtime_integration"] is False
    assert all(nested[name] == 0 for name in power.ZERO_FIELDS)


def test_read_only_outer_self_check_never_reruns_canonical(monkeypatch, retained) -> None:
    result_bytes, payload = retained

    def forbidden(*_args, **_kwargs):
        raise AssertionError("tracked/canonical execution is forbidden in result regression")

    monkeypatch.setattr(power, "run_invented_power_rehearsal", forbidden)
    monkeypatch.setattr(rehearsal, "_canonical_nested_evidence", forbidden)
    monkeypatch.setattr(rehearsal, "run_tracked_power_rehearsal", forbidden)
    monkeypatch.setattr(rehearsal, "_repository_head_commit", forbidden)
    monkeypatch.setattr(rehearsal, "_repository_source_is_clean", forbidden)
    monkeypatch.setattr(rehearsal, "_repository_commit_anchors_are_ancestors", forbidden)
    monkeypatch.setattr(power, "_write_private_atomic", forbidden)

    rebuilt = rehearsal.PowerTrackedRun(
        result_bytes=result_bytes,
        result_sha256=OUTER_SHA256,
        replay_signature_sha256=OUTER_SIGNATURE,
        source_commit=SOURCE_COMMIT,
        tracked_rehearsal_executed=True,
        mechanical_gates_passed=True,
    )
    assert rebuilt.result_sha256 == OUTER_SHA256
    assert hashlib.sha256(RESULT.read_bytes()).hexdigest() == OUTER_SHA256
