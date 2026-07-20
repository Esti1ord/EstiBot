from __future__ import annotations

import ast
import hashlib
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v2_selection as wrapper


SOURCE = "5a6f7e31f2c9257db8546f62dd0a2801a5a89516"
ROOT = Path(__file__).resolve().parent.parent
RECEIPT_RELATIVE = "tests/fixtures/language_mechanics_v2_selection_execution_receipt.json"
FAILURE_RELATIVE = "tests/fixtures/language_mechanics_v2_selection_failure.json"
RESULT_RELATIVE = "tests/fixtures/language_mechanics_v2_selection_result.json"
RECORD_RELATIVE = ".trellis/tasks/07-20-language-mechanics-v2/research/phase-16e-tracked-selection-execution-failure.md"
RECEIPT_SCHEMA = "language-mechanics-v2-selection-execution-receipt-v1"
FAILURE_SCHEMA = "language-mechanics-v2-selection-failure-v1"
RECEIPT_SIGNATURE_DOMAIN = "selection:language-mechanics-v2:receipt-v1"
FAILURE_SIGNATURE_DOMAIN = "selection:language-mechanics-v2:failure-v1"
RECEIPT_SIZE = 2216
FAILURE_SIZE = 2741
RECEIPT_SHA256 = "d6f0497ae53232c50e40f47c42c5f4fbb14790964997169c227a4e01b6bf02a8"
FAILURE_SHA256 = "a5193bdb5298ff963e64234f3226d83613602ed14bb023a996f6242d68bfd35d"
RECEIPT_SIGNATURE = "3c4443bc6c66d5bc8d1fb18a3dca6d0dfe4a609a9239cd05608bca800b9efaa7"
FAILURE_SIGNATURE = "6325b9f6728d8e4f53d3ada28538ad45ceb10205af23f820ee1ab811dc1b1550"

EXPECTED_ANCHORS = {
    "canonical_implementation_commit": "075976bdb1198147a293fe870ead6b4ee1ac2076",
    "canonical_owner_git_blob": "2daf5935879491bddf8496c8828d6d407d91517b",
    "conformance_artifact_git_blob": "a2f7b9f44727faa315a70943cddc77ba576a06a7",
    "conformance_owner_git_blob": "1f19640e78d6e78acde81e2b38513c1feb66676a",
    "evaluator_implementation_commit": "f80cfc4f3e0535311bf837c20158301dc5c6f72e",
    "evaluator_owner_git_blob": "f712ea6e00ef9c6a357769cdc4030e1762506d67",
    "fixture_freeze_commit": "17f08e161ccdd51fb9064fb191292c4dd2c189d4",
    "fixture_owner_git_blob": "232211a09802fdbac353b4c8d184bd9534224a35",
    "phase16c_documentation_anchor_commit": "72f862a0346c35d2730ceff72ff413e8060f1b87",
    "phase16d_documentation_anchor_commit": "bd121cdabf32aa3d78445047c0cc4fc43c9c357a",
    "phase16e_protocol_commit": "b9640dbea1289a732713a7d16557c011a518fdb7",
    "phase16e_protocol_documentation_anchor_commit": "1c450e7f30e103dab333ff79e00f7dc1279c7ebb",
    "phase16e_protocol_pre_anchor_git_blob": "a94c784074e8477fb131ef2956eade172ad347a9",
    "phase16e_wrapper_implementation_commit": "d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642",
}
EXPECTED_EXTERNAL = {
    "model_calls": 0,
    "network_calls": 0,
    "ocr_calls": 0,
    "onebot_qq_calls": 0,
    "private_input_reads": 0,
    "process_calls": 0,
    "runtime_calls": 0,
    "search_calls": 0,
    "subprocess_calls": 0,
    "thread_calls": 0,
}
EXPECTED_CLAIMS = {
    "human_preference_evidence": False,
    "model_generated_evidence": False,
    "production_improvement_evidence": False,
    "runtime_evidence": False,
}
OPERATION_SUFFIXES = (
    "accesses",
    "path_constructs",
    "stats",
    "opens",
    "reads",
    "hashes",
    "decodes",
)
EXPECTED_RECEIPT_OPERATIONS = {
    f"{prefix}_{suffix}": 0
    for prefix in ("selection", "final")
    for suffix in OPERATION_SUFFIXES
}
EXPECTED_FAILURE_OPERATIONS = {
    "canonical_conformance_accesses": 1,
    "canonical_conformance_decodes": 1,
    "canonical_conformance_hashes": 1,
    "canonical_conformance_opens": 1,
    "canonical_conformance_path_constructs": 1,
    "canonical_conformance_reads": 2,
    "canonical_conformance_stats": 4,
    "development_accesses": 1,
    "development_decodes": 1,
    "development_hashes": 1,
    "development_opens": 1,
    "development_path_constructs": 1,
    "development_reads": 4,
    "development_stats": 4,
    "final_accesses": 0,
    "final_decodes": 0,
    "final_hashes": 0,
    "final_opens": 0,
    "final_path_constructs": 0,
    "final_reads": 0,
    "final_stats": 0,
    "fixture_regenerations": 0,
    "manifest_accesses": 1,
    "manifest_decodes": 1,
    "manifest_hashes": 1,
    "manifest_opens": 1,
    "manifest_path_constructs": 1,
    "manifest_reads": 2,
    "manifest_stats": 4,
    "selection_accesses": 0,
    "selection_decodes": 0,
    "selection_hashes": 0,
    "selection_opens": 0,
    "selection_path_constructs": 0,
    "selection_reads": 0,
    "selection_stats": 0,
}
MECHANICS_RESULT_FIELDS = {
    "condition_metrics",
    "contrasts",
    "intervals",
    "orders",
    "passed",
    "selection_gates",
    "selection_evaluator_call_count",
    "selection_nested_canonical_bytes_equal",
}


def _forbidden(name: str):
    def fail(*_args, **_kwargs):
        pytest.fail(f"forbidden retained-evidence call: {name}")

    return fail


def _guard_active_owners(monkeypatch: pytest.MonkeyPatch, *, guard_index: bool = True) -> None:
    for name in (
        "run_tracked_selection",
        "main",
        "_validate_pre_receipt",
        "_repository_head_commit",
        "_pre_receipt_snapshot",
        "_read_regular_once",
        "_validate_related_index",
        "_validate_pre_inputs",
        "_read_selection_after_receipt",
        "_evaluate_development",
        "_evaluate_selection_twice",
        "compose_tracked_selection",
        "_require_artifacts_absent",
        "_write_private_no_replace",
    ):
        monkeypatch.setattr(wrapper, name, _forbidden(name))
    if guard_index:
        monkeypatch.setattr(wrapper, "_index_entries", _forbidden("_index_entries"))


def _read_retained(relative: str, *, size: int, sha256: str) -> tuple[bytes, dict[str, object]]:
    path = ROOT / relative
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode)
    assert not stat.S_ISLNK(before.st_mode)
    assert before.st_nlink == 1
    assert stat.S_IMODE(before.st_mode) == 0o600
    assert before.st_size == size
    data = path.read_bytes()
    after = path.lstat()
    assert (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns) == (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
    )
    assert len(data) == size
    assert hashlib.sha256(data).hexdigest() == sha256
    payload = canonical.validate_canonical_bytes(data)
    assert type(payload) is dict
    assert canonical.canonical_bytes(payload) == data
    assert canonical.canonical_sha256(data) == sha256
    return data, payload


def test_retained_source_index_failure_is_exact_and_read_only(monkeypatch: pytest.MonkeyPatch) -> None:
    _guard_active_owners(monkeypatch)
    result = ROOT / RESULT_RELATIVE
    with pytest.raises(FileNotFoundError):
        result.lstat()

    _receipt_bytes, receipt = _read_retained(
        RECEIPT_RELATIVE,
        size=RECEIPT_SIZE,
        sha256=RECEIPT_SHA256,
    )
    _failure_bytes, failure = _read_retained(
        FAILURE_RELATIVE,
        size=FAILURE_SIZE,
        sha256=FAILURE_SHA256,
    )

    assert set(receipt) == {
        "aggregate_privacy_verified",
        "anchors",
        "evidence_claims",
        "external_and_private_counts",
        "operation_counts",
        "publication_stage",
        "replay_signature_sha256",
        "schema",
        "schema_version",
        "selection_access_authorized",
        "source_commit",
        "status",
        "tracked_selection_attempt_count",
        "tracked_selection_execution_count",
    }
    assert receipt["schema"] == RECEIPT_SCHEMA
    assert receipt["schema_version"] == 1
    assert receipt["status"] == "selection_attempt_started"
    assert receipt["publication_stage"] == "before_selection_locator"
    assert receipt["source_commit"] == SOURCE
    assert receipt["anchors"] == EXPECTED_ANCHORS
    assert receipt["tracked_selection_attempt_count"] == 1
    assert receipt["tracked_selection_execution_count"] == 1
    assert receipt["selection_access_authorized"] is True
    assert receipt["operation_counts"] == EXPECTED_RECEIPT_OPERATIONS
    assert receipt["external_and_private_counts"] == EXPECTED_EXTERNAL
    assert receipt["evidence_claims"] == EXPECTED_CLAIMS
    assert receipt["aggregate_privacy_verified"] is True
    assert receipt["replay_signature_sha256"] == RECEIPT_SIGNATURE
    assert canonical.verify_domain_signature(RECEIPT_SIGNATURE_DOMAIN, receipt)
    assert not MECHANICS_RESULT_FIELDS & set(receipt)

    assert set(failure) == {
        "aggregate_privacy_verified",
        "anchors",
        "evidence_claims",
        "external_and_private_counts",
        "failure_stage",
        "operation_counts",
        "replay_signature_sha256",
        "schema",
        "schema_version",
        "source_commit",
        "status",
        "tracked_selection_attempt_count",
        "tracked_selection_execution_count",
    }
    assert failure["schema"] == FAILURE_SCHEMA
    assert failure["schema_version"] == 1
    assert failure["status"] == "selection_execution_failed"
    assert failure["failure_stage"] == "source_index"
    assert failure["source_commit"] == SOURCE
    assert failure["anchors"] == EXPECTED_ANCHORS
    assert failure["tracked_selection_attempt_count"] == 1
    assert failure["tracked_selection_execution_count"] == 1
    assert failure["operation_counts"] == EXPECTED_FAILURE_OPERATIONS
    assert all(failure["operation_counts"][f"selection_{suffix}"] == 0 for suffix in OPERATION_SUFFIXES)
    assert all(failure["operation_counts"][f"final_{suffix}"] == 0 for suffix in OPERATION_SUFFIXES)
    assert failure["external_and_private_counts"] == EXPECTED_EXTERNAL
    assert failure["evidence_claims"] == EXPECTED_CLAIMS
    assert failure["aggregate_privacy_verified"] is True
    assert failure["replay_signature_sha256"] == FAILURE_SIGNATURE
    assert canonical.verify_domain_signature(FAILURE_SIGNATURE_DOMAIN, failure)
    assert not MECHANICS_RESULT_FIELDS & set(failure)


def test_synchronized_resign_cannot_match_retained_exact_identity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _guard_active_owners(monkeypatch)
    receipt_bytes, receipt = _read_retained(
        RECEIPT_RELATIVE,
        size=RECEIPT_SIZE,
        sha256=RECEIPT_SHA256,
    )
    failure_bytes, failure = _read_retained(
        FAILURE_RELATIVE,
        size=FAILURE_SIZE,
        sha256=FAILURE_SHA256,
    )

    changed_receipt = dict(receipt)
    changed_receipt["tracked_selection_attempt_count"] = 2
    resigned_receipt = canonical.signed_payload(RECEIPT_SIGNATURE_DOMAIN, changed_receipt)
    resigned_receipt_bytes = canonical.canonical_bytes(resigned_receipt)
    assert canonical.verify_domain_signature(RECEIPT_SIGNATURE_DOMAIN, resigned_receipt)
    assert resigned_receipt["replay_signature_sha256"] != RECEIPT_SIGNATURE
    assert resigned_receipt_bytes != receipt_bytes
    assert hashlib.sha256(resigned_receipt_bytes).hexdigest() != RECEIPT_SHA256

    changed_failure = dict(failure)
    changed_failure["failure_stage"] = "selection_load"
    resigned_failure = canonical.signed_payload(FAILURE_SIGNATURE_DOMAIN, changed_failure)
    resigned_failure_bytes = canonical.canonical_bytes(resigned_failure)
    assert canonical.verify_domain_signature(FAILURE_SIGNATURE_DOMAIN, resigned_failure)
    assert resigned_failure["replay_signature_sha256"] != FAILURE_SIGNATURE
    assert resigned_failure_bytes != failure_bytes
    assert hashlib.sha256(resigned_failure_bytes).hexdigest() != FAILURE_SHA256
    assert not canonical.verify_domain_signature(FAILURE_SIGNATURE_DOMAIN, receipt)
    assert not canonical.verify_domain_signature(RECEIPT_SIGNATURE_DOMAIN, failure)


def test_recorded_real_index_diagnosis_arithmetic_only() -> None:
    version = 2
    declared_entries = 953
    payload_limit = 133862
    parsed_entries_end = 124652
    trailing_extension_bytes = 9210
    first_extension_signature = b"TREE"

    assert version == 2
    assert declared_entries == 953
    assert payload_limit - parsed_entries_end == trailing_extension_bytes
    assert parsed_entries_end + trailing_extension_bytes == payload_limit
    assert first_extension_signature == b"TREE"
    record = (ROOT / RECORD_RELATIVE).read_text(encoding="utf-8")
    for statement in (
        "- version: `2`;",
        "- declared entries: `953`;",
        "- payload limit before checksum: `133862`;",
        "- parsed entry end: `124652`;",
        "- remaining extension bytes: `9210`;",
        "- first extension signature: `TREE`.",
    ):
        assert statement in record


def _invented_index(*, extension: bytes = b"") -> tuple[bytes, int]:
    name = b"invented/owner.py"
    entry = bytearray(62)
    entry[24:28] = (0o100644).to_bytes(4, "big")
    entry[40:60] = bytes.fromhex("1" * 40)
    entry[60:62] = len(name).to_bytes(2, "big")
    entry.extend(name + b"\0")
    entry.extend(b"\0" * ((8 - (len(entry) % 8)) % 8))
    entries_end = 12 + len(entry)
    body = b"DIRC" + (2).to_bytes(4, "big") + (1).to_bytes(4, "big") + bytes(entry) + extension
    return body + hashlib.sha1(body, usedforsecurity=False).digest(), entries_end


def test_invented_valid_v2_tree_extension_reproduces_fixed_source_index(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _guard_active_owners(monkeypatch, guard_index=False)
    git = tmp_path / "invented-git"
    git.mkdir()
    tree_payload = b"invented-cache-tree-payload"
    extension = b"TREE" + len(tree_payload).to_bytes(4, "big") + tree_payload
    data, entries_end = _invented_index(extension=extension)
    (git / "index").write_bytes(data)
    monkeypatch.setattr(wrapper, "_git_directory", lambda: git)

    assert data[:4] == b"DIRC"
    assert int.from_bytes(data[4:8], "big") == 2
    assert int.from_bytes(data[8:12], "big") == 1
    assert hashlib.sha1(data[:-20], usedforsecurity=False).digest() == data[-20:]
    assert data[entries_end:entries_end + 4] == b"TREE"
    assert len(data) - 20 - entries_end == len(extension)

    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError) as failure:
        wrapper._index_entries()
    assert failure.value.code == "selection:source_index"

    without_extension, _entries_end = _invented_index()
    (git / "index").write_bytes(without_extension)
    assert wrapper._index_entries() == {"invented/owner.py": (0o100644, "1" * 40)}


def test_regression_source_has_no_active_owner_or_research_input_path() -> None:
    source = Path(__file__).read_text(encoding="utf-8")
    forbidden_final = "language_mechanics_v2_" + "fi" + "nal.json"
    assert forbidden_final not in source
    assert "run_tracked_" + "selection(" not in source
    assert ".ma" + "in(" not in source
    assert "_repository_head_" + "commit(" not in source
    assert "_validate_pre_" + "receipt(" not in source
    assert "_read_regular_" + "once(" not in source
    assert "_read_selection_after_" + "receipt(" not in source
    assert "_evaluate_selection_" + "twice(" not in source
    assert "compose_tracked_" + "selection(" not in source
    assert "_require_artifacts_" + "absent(" not in source
    assert "_write_private_no_" + "replace(" not in source
    assert "language_mechanics_v2_" + "selection.json" not in source
    assert "os." + "system" not in source
    imported: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert "sub" + "process" not in imported
