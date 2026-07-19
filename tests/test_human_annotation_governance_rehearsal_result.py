from __future__ import annotations

import hashlib
import json
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import human_annotation_governance_rehearsal as rehearsal
from qq_hermes_bridge import human_annotation_governance_study as study


ROOT = Path(__file__).resolve().parents[1]
RESULT_PATH = ROOT / rehearsal.TRACKED_RESULT_RELATIVE_PATH
RESULT_SHA256 = "9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2"
REPLAY_SIGNATURE = "572bc7ea754a6dfe9b90f7dc25e479bc2e80cba8fabd5af6b4843d4d55d108ab"
SOURCE_COMMIT = "13e59bd84b264fb0a95e6121199181a76a2ec2f4"
RESULT_SIZE_BYTES = 3085
NESTED_RESULT_SHA256 = (
    "9c992b817a72124dd3532f2f70026e24a1a2899a0fc6a9d080656163ca27d66f"
)
NESTED_REPLAY_SIGNATURE = (
    "c583f584be06aa2a1092d94b87f52931304796c7e81d971376cc870897845c97"
)
NESTED_RESULT_SIZE_BYTES = 1248

EXPECTED_SCENARIO_ORDER = (
    "G0",
    "G1",
    "G2",
    "G3",
    "G4",
    "G5",
    "G6",
    "G7",
    "G8",
    "G9",
)
EXPECTED_GATE_ORDER = (
    "exact_g0_g9_scenario_set",
    "all_mechanical_scenarios_passed",
    "all_visible_consent_enforced",
    "invalid_lifecycle_transitions_rejected",
    "withdrawal_quarantine_and_deletion_enforced",
    "independent_deletion_verification_enforced",
    "complaint_and_incident_stop_enforced",
    "role_separation_enforced",
    "aggregate_privacy_verified",
    "exact_replay_verified",
    "human_study_authorization_equals_false",
    "external_runtime_model_search_qq_calls_equal_zero",
)
EXPECTED_NESTED_AGGREGATE = {
    "aggregate_privacy_verified": True,
    "evidence_kind": "invented_in_memory_governance_only",
    "external_call_count": 0,
    "filesystem_input_count": 0,
    "gates": {name: True for name in EXPECTED_GATE_ORDER},
    "human_study_authorized": False,
    "human_study_executed": False,
    "mechanical_gates_passed": True,
    "model_call_count": 0,
    "pilot_advancement_authorized": False,
    "qq_call_count": 0,
    "real_consent_collected": False,
    "replay_signature_sha256": NESTED_REPLAY_SIGNATURE,
    "replay_verified": True,
    "runtime_call_count": 0,
    "runtime_import_count": 0,
    "scenario_count": 10,
    "scenario_pass_count": 10,
    "scenarios": {name: True for name in EXPECTED_SCENARIO_ORDER},
    "schema_version": 1,
    "search_call_count": 0,
    "status": "mechanical_governance_passed",
}
EXPECTED_OUTER_KEYS = {
    "aggregate_privacy_verified",
    "evidence_kind",
    "exact_nested_replay_verified",
    "exact_outer_replay_verified",
    "external_call_count",
    "filesystem_input_count",
    "gate_order",
    "human_study_authorized",
    "human_study_executed",
    "mechanical_gates_passed",
    "model_call_count",
    "nested_aggregate",
    "nested_replay_signature_sha256",
    "nested_result_byte_count",
    "nested_result_sha256",
    "network_call_count",
    "phase13a_protocol_commit",
    "phase13b_anchor_commit",
    "phase13b_implementation_commit",
    "phase13c_protocol_commit",
    "physical_deletion_executed",
    "pilot_advancement_authorized",
    "qq_call_count",
    "real_consent_collected",
    "replay_signature_sha256",
    "runtime_call_count",
    "runtime_import_count",
    "scenario_order",
    "schema_version",
    "search_call_count",
    "source_commit",
    "status",
    "tracked_rehearsal_executed",
}


def _load() -> tuple[bytes, dict[str, object]]:
    raw = RESULT_PATH.read_bytes()
    payload = json.loads(raw)
    assert type(payload) is dict
    return raw, payload


def _reload_run(
    raw: bytes,
    payload: dict[str, object],
) -> rehearsal.GovernanceTrackedRun:
    return rehearsal.GovernanceTrackedRun(
        result_bytes=raw,
        result_sha256=RESULT_SHA256,
        replay_signature_sha256=REPLAY_SIGNATURE,
        source_commit=SOURCE_COMMIT,
        tracked_rehearsal_executed=payload["tracked_rehearsal_executed"],
        mechanical_gates_passed=payload["mechanical_gates_passed"],
    )


def test_exact_private_artifact_bytes_hash_signature_source_and_commits() -> None:
    raw, payload = _load()
    canonical = (
        json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")
    metadata = RESULT_PATH.lstat()

    assert raw == canonical
    assert hashlib.sha256(raw).hexdigest() == RESULT_SHA256
    assert len(raw) == RESULT_SIZE_BYTES
    assert stat.S_ISREG(metadata.st_mode)
    assert not stat.S_ISLNK(metadata.st_mode)
    assert metadata.st_nlink == 1
    assert metadata.st_size == RESULT_SIZE_BYTES
    assert stat.S_IMODE(metadata.st_mode) == 0o600
    assert set(payload) == EXPECTED_OUTER_KEYS
    assert study.verify_canonical_result(raw) is True
    assert payload["schema_version"] == 1
    assert payload["status"] == "mechanical_governance_rehearsal_passed"
    assert payload["evidence_kind"] == "invented_governance_mechanics_only"
    assert payload["source_commit"] == SOURCE_COMMIT
    assert payload["phase13a_protocol_commit"] == rehearsal.PHASE13A_PROTOCOL_COMMIT
    assert (
        payload["phase13b_implementation_commit"]
        == rehearsal.PHASE13B_IMPLEMENTATION_COMMIT
    )
    assert payload["phase13b_anchor_commit"] == rehearsal.PHASE13B_ANCHOR_COMMIT
    assert payload["phase13c_protocol_commit"] == rehearsal.PHASE13C_PROTOCOL_COMMIT
    assert payload["replay_signature_sha256"] == REPLAY_SIGNATURE


def test_complete_nested_aggregate_hash_signature_scenarios_and_gates_are_pinned() -> None:
    _raw, payload = _load()
    nested = payload["nested_aggregate"]
    nested_bytes = study._canonical_bytes(nested)

    assert nested == EXPECTED_NESTED_AGGREGATE
    assert len(nested_bytes) == NESTED_RESULT_SIZE_BYTES
    assert hashlib.sha256(nested_bytes).hexdigest() == NESTED_RESULT_SHA256
    assert study.verify_canonical_result(nested_bytes) is True
    assert payload["nested_result_sha256"] == NESTED_RESULT_SHA256
    assert payload["nested_replay_signature_sha256"] == NESTED_REPLAY_SIGNATURE
    assert payload["nested_result_byte_count"] == NESTED_RESULT_SIZE_BYTES
    assert tuple(nested["scenarios"]) == EXPECTED_SCENARIO_ORDER
    assert tuple(nested["gates"]) == tuple(sorted(EXPECTED_GATE_ORDER))
    assert nested["scenario_count"] == 10
    assert nested["scenario_pass_count"] == 10
    assert all(nested["scenarios"].values())
    assert all(nested["gates"].values())
    assert nested["mechanical_gates_passed"] is True
    assert nested["replay_verified"] is True
    assert nested["aggregate_privacy_verified"] is True


def test_outer_order_gates_false_authorization_and_zero_call_fields_are_exact() -> None:
    _raw, payload = _load()

    assert tuple(payload["scenario_order"]) == EXPECTED_SCENARIO_ORDER
    assert tuple(payload["gate_order"]) == EXPECTED_GATE_ORDER
    assert payload["tracked_rehearsal_executed"] is True
    assert payload["mechanical_gates_passed"] is True
    assert payload["exact_nested_replay_verified"] is True
    assert payload["exact_outer_replay_verified"] is True
    assert payload["aggregate_privacy_verified"] is True
    for name in (
        "real_consent_collected",
        "human_study_authorized",
        "human_study_executed",
        "pilot_advancement_authorized",
        "physical_deletion_executed",
    ):
        assert payload[name] is False
    for name in (
        "filesystem_input_count",
        "external_call_count",
        "runtime_import_count",
        "runtime_call_count",
        "network_call_count",
        "model_call_count",
        "search_call_count",
        "qq_call_count",
    ):
        assert type(payload[name]) is int
        assert payload[name] == 0
    assert study.aggregate_privacy_safe(payload) is True


def test_result_reload_self_checks_without_runner_head_writer_path_or_cli(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw, payload = _load()

    def forbidden(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("forbidden tracked or filesystem boundary was called")

    monkeypatch.setattr(rehearsal, "run_tracked_governance_rehearsal", forbidden)
    monkeypatch.setattr(rehearsal, "_repository_head_commit", forbidden)
    monkeypatch.setattr(rehearsal, "_write_private_atomic", forbidden)
    monkeypatch.setattr(rehearsal, "main", forbidden)
    monkeypatch.setattr(study, "_write_private_atomic", forbidden)
    for name in (
        "open",
        "read_bytes",
        "read_text",
        "stat",
        "lstat",
        "exists",
        "is_file",
        "is_dir",
        "is_symlink",
    ):
        monkeypatch.setattr(Path, name, forbidden)

    run = _reload_run(raw, payload)
    assert run.result_bytes == raw
    assert run.result_sha256 == RESULT_SHA256
    assert run.replay_signature_sha256 == REPLAY_SIGNATURE
    assert run.source_commit == SOURCE_COMMIT
    assert run.tracked_rehearsal_executed is True
    assert run.mechanical_gates_passed is True


def test_read_only_artifact_contains_only_aggregate_governance_evidence() -> None:
    raw, payload = _load()
    lowered = raw.decode("utf-8").casefold()

    for forbidden in (
        "http://",
        "https://",
        ".env",
        "consent_text",
        "storage_path",
        "identity_map",
        "participant_token",
        "group_token",
        "window_token",
        "unit_token",
        "actor_token",
        "complaint_token",
        "message_text",
        "prompt_text",
        "reply_text",
    ):
        assert forbidden not in lowered
    assert study.aggregate_privacy_safe(payload) is True
    assert study.aggregate_privacy_safe(payload["nested_aggregate"]) is True


def test_result_run_rejects_wrong_outer_hash_without_invoking_tracked_execution() -> None:
    raw, payload = _load()
    with pytest.raises(rehearsal.GovernanceRehearsalError, match="run_contract"):
        rehearsal.GovernanceTrackedRun(
            result_bytes=raw,
            result_sha256="0" * 64,
            replay_signature_sha256=REPLAY_SIGNATURE,
            source_commit=SOURCE_COMMIT,
            tracked_rehearsal_executed=payload["tracked_rehearsal_executed"],
            mechanical_gates_passed=payload["mechanical_gates_passed"],
        )
