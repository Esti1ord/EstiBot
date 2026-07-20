from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import language_realization_factorial_final as final
from qq_hermes_bridge import language_realization_factorial_fixture as fixture
from qq_hermes_bridge import language_realization_factorial_selection as selection


ROOT = Path(__file__).resolve().parent.parent
RECEIPT = ROOT / final.FIXED_EXECUTION_RECEIPT_RELATIVE
FAILURE = ROOT / final.FIXED_FAILURE_RELATIVE
RESULT = ROOT / final.FIXED_RESULT_RELATIVE
REAL_FINAL_BASENAME = "language_realization_factorial_" + "fi" + "nal.json"
REAL_FINAL_PARENT = str(ROOT / "tests" / "fixtures")
REAL_FINAL_RELATIVE = "/".join(("tests", "fixtures", REAL_FINAL_BASENAME))
PROTECTED_EVIDENCE = (RECEIPT, FAILURE)

SOURCE = "deeea78ce59aca47a3ff1c793bdb279b002a0d35"
RECEIPT_SHA256 = "b8665a06add4220cceb3ca88e05521c95755ff7f7ed3f65bda0e6168a907787d"
FAILURE_SHA256 = "5d64c25601d3573b6721a5f7eb26230073f02adacea1a73b8ca08330202e5674"
RECEIPT_SIGNATURE = "53063a769c02d8123c2780d1f3e5208a424c03d296030611de022e6f5970afd6"
FAILURE_SIGNATURE = "b6b1397b78c88b04383edf2c1d5af0130ab4854f7a664f9a2deaa357771d3c83"

ZERO_CALLS = {
    "external_calls": 0,
    "runtime_calls": 0,
    "model_calls": 0,
    "search_calls": 0,
    "qq_calls": 0,
    "network_calls": 0,
    "thread_calls": 0,
    "process_calls": 0,
    "subprocess_calls": 0,
}
PREOPEN_COUNTS = {name: 0 for name in final._ALL_ACCESS_FIELDS}
FAILURE_COUNTS = {
    **{name: 1 for name in final._AUTHORIZED_COUNT_FIELDS},
    **{name: 0 for name in final._TARGET_PROBE_ZERO_FIELDS},
    **{name: 0 for name in final._BYPASS_ZERO_FIELDS},
}


@pytest.fixture(autouse=True)
def forbid_any_final_execution_or_write(monkeypatch):
    forbidden_final_owners = {
        "run_tracked_final": "final runner",
        "_load_authorized_final_from_dirfd": "final loader",
        "compose_final_result": "final composer",
        "_score_final_payload": "final scorer",
        "_build_result_payload": "final result builder",
        "_authorized_final_locator": "final locator",
        "_open_final_parent_directory": "final parent opener",
        "_write_private_no_replace": "private artifact writer",
    }
    for owner, label in forbidden_final_owners.items():
        monkeypatch.setattr(
            final,
            owner,
            lambda *_a, _label=label, **_k: pytest.fail(
                f"{_label} must never execute in failure regression"
            ),
        )

    for method_name in ("stat", "lstat", "exists", "resolve", "open", "read_bytes", "read_text"):
        original = getattr(Path, method_name)

        def guarded_probe(path, *args, _original=original, **kwargs):
            if path.name == REAL_FINAL_BASENAME:
                pytest.fail("repository real final Path probe is forbidden")
            return _original(path, *args, **kwargs)

        monkeypatch.setattr(Path, method_name, guarded_probe)

    original_open = os.open

    def guarded_open(path, *args, **kwargs):
        rendered = os.fsdecode(os.fspath(path))
        if (
            rendered == REAL_FINAL_BASENAME
            or rendered == REAL_FINAL_PARENT
            or rendered.endswith("/" + REAL_FINAL_BASENAME)
        ):
            pytest.fail("repository real final os.open is forbidden")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(os, "open", guarded_open)

    original_blob = selection._head_mode_and_blob

    def guarded_blob(relative, source):
        if relative == REAL_FINAL_RELATIVE:
            pytest.fail("repository real final HEAD blob lookup is forbidden")
        return original_blob(relative, source)

    monkeypatch.setattr(selection, "_head_mode_and_blob", guarded_blob)

    for method_name in ("unlink", "write_bytes", "write_text", "replace", "rename"):
        original = getattr(Path, method_name)

        def guarded_mutation(path, *args, _original=original, _method=method_name, **kwargs):
            destination = args[0] if _method in ("replace", "rename") and args else None
            protected_source = Path(path) in PROTECTED_EVIDENCE
            protected_destination = (
                destination is not None and Path(destination) in PROTECTED_EVIDENCE
            )
            if protected_source or protected_destination:
                pytest.fail("retained receipt/failure artifacts are immutable")
            return _original(path, *args, **kwargs)

        monkeypatch.setattr(Path, method_name, guarded_mutation)


def receipt_bytes() -> bytes:
    return RECEIPT.read_bytes()


def failure_bytes() -> bytes:
    return FAILURE.read_bytes()


def test_retained_failure_artifacts_have_exact_private_identity_and_result_is_absent() -> None:
    receipt = receipt_bytes()
    failure = failure_bytes()
    receipt_info = RECEIPT.lstat()
    failure_info = FAILURE.lstat()
    assert len(receipt) == 2384
    assert len(failure) == 2137
    assert hashlib.sha256(receipt).hexdigest() == RECEIPT_SHA256
    assert hashlib.sha256(failure).hexdigest() == FAILURE_SHA256
    for info in (receipt_info, failure_info):
        assert stat.S_ISREG(info.st_mode)
        assert stat.S_IMODE(info.st_mode) == 0o600
        assert info.st_nlink == 1
    assert not RESULT.exists()


def test_receipt_exact_schema_signature_source_attempt_and_preopen_counts() -> None:
    data = receipt_bytes()
    payload = json.loads(data)
    assert final._canonical_bytes(payload) == data
    assert payload["replay_signature_sha256"] == RECEIPT_SIGNATURE
    assert final._domain_signature(payload, final._RECEIPT_SIGNATURE_DOMAIN) == RECEIPT_SIGNATURE
    assert payload == {
        "aggregate_privacy_verified": True,
        "evidence_kind": "source_bound_untouched_authored_final_attempt_only",
        "expected_final_sha256": final.AUTHORITATIVE_FINAL_SHA256,
        "expected_final_size": final.AUTHORITATIVE_FINAL_SIZE,
        "final_execution_attempt_count": 1,
        "final_open_authorized": True,
        "human_preference_evidence": False,
        "phase15b_fixture_freeze_commit": final.PHASE15B_FIXTURE_FREEZE_COMMIT,
        "phase15c_evaluator_implementation_commit": final.PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        "phase15c_reviewed_source_anchor_commit": final.PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        "phase15d_protocol_commit": final.PHASE15D_PROTOCOL_COMMIT,
        "phase15d_selection_evidence_anchor_commit": final.PHASE15D_SELECTION_EVIDENCE_ANCHOR_COMMIT,
        "phase15d_selection_evidence_commit": final.PHASE15D_SELECTION_EVIDENCE_COMMIT,
        "phase15d_selection_source_commit": final.PHASE15D_SELECTION_SOURCE_COMMIT,
        "phase15d_wrapper_implementation_commit": final.PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
        "phase15e_final_implementation_commit": final.PHASE15E_FINAL_IMPLEMENTATION_COMMIT,
        "phase15e_protocol_commit": final.PHASE15E_PROTOCOL_COMMIT,
        "private_input_access_count": 0,
        "real_chat_used": False,
        "replay_signature_sha256": RECEIPT_SIGNATURE,
        "runtime_integration": False,
        "schema": "language-realization-factorial-final-execution-receipt-v1",
        "schema_version": 1,
        "selection_result_sha256": final.AUTHORITATIVE_SELECTION_RESULT_SHA256,
        "source_commit": SOURCE,
        "status": "exact_final_owner_entry_reserved",
        **ZERO_CALLS,
        **PREOPEN_COUNTS,
    }


def test_failure_exact_schema_signature_stage_source_and_authorized_counts() -> None:
    data = failure_bytes()
    payload = json.loads(data)
    assert final._canonical_bytes(payload) == data
    assert payload["replay_signature_sha256"] == FAILURE_SIGNATURE
    assert final._domain_signature(payload, final._FAILURE_SIGNATURE_DOMAIN) == FAILURE_SIGNATURE
    assert payload == {
        "aggregate_privacy_verified": True,
        "expected_final_sha256": final.AUTHORITATIVE_FINAL_SHA256,
        "expected_final_size": final.AUTHORITATIVE_FINAL_SIZE,
        "failure_stage": "final_load",
        "final_execution_attempt_count": 1,
        "human_preference_evidence": False,
        "phase15b_fixture_freeze_commit": final.PHASE15B_FIXTURE_FREEZE_COMMIT,
        "phase15c_evaluator_implementation_commit": final.PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        "phase15c_reviewed_source_anchor_commit": final.PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        "phase15d_protocol_commit": final.PHASE15D_PROTOCOL_COMMIT,
        "phase15d_selection_evidence_anchor_commit": final.PHASE15D_SELECTION_EVIDENCE_ANCHOR_COMMIT,
        "phase15d_wrapper_implementation_commit": final.PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
        "phase15e_final_implementation_commit": final.PHASE15E_FINAL_IMPLEMENTATION_COMMIT,
        "phase15e_protocol_commit": final.PHASE15E_PROTOCOL_COMMIT,
        "private_input_access_count": 0,
        "real_chat_used": False,
        "replay_signature_sha256": FAILURE_SIGNATURE,
        "runtime_integration": False,
        "schema": "language-realization-factorial-final-failure-v1",
        "schema_version": 1,
        "selection_result_sha256": final.AUTHORITATIVE_SELECTION_RESULT_SHA256,
        "source_commit": SOURCE,
        "status": "final_execution_failed",
        **ZERO_CALLS,
        **FAILURE_COUNTS,
    }
    assert all(payload[name] == 1 for name in final._AUTHORIZED_COUNT_FIELDS)
    assert all(
        payload[name] == 0
        for name in (*final._TARGET_PROBE_ZERO_FIELDS, *final._BYPASS_ZERO_FIELDS)
    )


def test_retained_receipt_blocks_second_attempt_before_other_artifact_or_final_probe(monkeypatch) -> None:
    monkeypatch.setattr(final, "_fixed_execution_receipt_path", lambda: RECEIPT)
    monkeypatch.setattr(
        final,
        "_fixed_result_path",
        lambda: pytest.fail("result path must not be reached after receipt"),
    )
    monkeypatch.setattr(
        final,
        "_fixed_failure_path",
        lambda: pytest.fail("failure path must not be reached after receipt"),
    )
    monkeypatch.setattr(
        final,
        "_authorized_final_locator",
        lambda *_a, **_k: pytest.fail("final locator must not run on second attempt"),
    )
    with pytest.raises(final.LanguageFactorialFinalError, match="already_attempted"):
        final._require_execution_artifacts_absent()


def test_root_cause_is_reproducible_in_memory_as_canonical_encoding_mismatch() -> None:
    chinese_payload = {"message": "群聊自然表达", "partition": "final"}
    ascii_payload = {"message": "group chat", "partition": "final"}
    fixture_chinese = fixture._canonical_bytes(chinese_payload)
    owner_chinese = final._canonical_bytes(chinese_payload)
    fixture_ascii = fixture._canonical_bytes(ascii_payload)
    owner_ascii = final._canonical_bytes(ascii_payload)

    assert fixture_chinese != owner_chinese
    assert b"\\u7fa4" not in fixture_chinese
    assert b"\\u7fa4" in owner_chinese
    assert json.loads(fixture_chinese) == json.loads(owner_chinese) == chinese_payload
    assert fixture_ascii == owner_ascii

    source = Path(final.__file__).read_text(encoding="utf-8")
    start = source.index("def _load_authorized_final_from_dirfd")
    end = source.index("\ndef _score_final_payload", start)
    source = source[start:end]
    decode_position = source.index('counters["final_json_decode_count"] = 1')
    canonical_position = source.index("_canonical_bytes(payload) != data")
    failure_position = source.index('raise _failure("final_canonical")')
    assert decode_position < canonical_position < failure_position

    retained = json.loads(failure_bytes())
    assert retained["failure_stage"] == "final_load"
    assert retained["final_json_decode_count"] == 1
    assert all(retained[name] == 1 for name in final._AUTHORIZED_COUNT_FIELDS)
    assert not RESULT.exists()


def test_failure_is_execution_failure_not_a_twelve_gate_result() -> None:
    payload = json.loads(failure_bytes())
    assert payload["status"] == "final_execution_failed"
    assert "final_gates" not in payload
    assert "final_passed" not in payload
    assert "condition_metrics" not in payload
    assert "case_level_contrast_means" not in payload
