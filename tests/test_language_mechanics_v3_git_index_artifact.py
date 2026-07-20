from __future__ import annotations

import hashlib
from pathlib import Path
import stat

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v3_git_index as owner


ROOT = Path(__file__).resolve().parent.parent
ARTIFACT = ROOT / "tests/fixtures/language_mechanics_v3_git_index_conformance.json"
SOURCE_COMMIT = "ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2"
BYTE_COUNT = 29_597
SHA256 = "250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a"
GIT_BLOB = "9f754a4b144dded086cda74367e625279500c79e"
SIGNATURE = "3ad28717fd48874edafd77c63c63f8f3cab0ae5159aba5c7202ed148a8fc4931"


def _git_blob(data: bytes) -> str:
    frame = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(frame + data, usedforsecurity=False).hexdigest()


def _artifact() -> tuple[bytes, dict[str, object]]:
    data = ARTIFACT.read_bytes()
    payload = canonical.validate_canonical_bytes(data)
    assert type(payload) is dict
    return data, payload


def test_exact_artifact_file_identity() -> None:
    info = ARTIFACT.lstat()
    assert stat.S_ISREG(info.st_mode)
    assert not stat.S_ISLNK(info.st_mode)
    assert stat.S_IMODE(info.st_mode) == 0o644
    assert info.st_nlink == 1
    assert info.st_size == BYTE_COUNT
    data = ARTIFACT.read_bytes()
    assert len(data) == BYTE_COUNT
    assert hashlib.sha256(data).hexdigest() == SHA256
    assert canonical.canonical_sha256(data) == SHA256
    assert _git_blob(data) == GIT_BLOB
    assert data.count(b"\n") == 1
    assert data.endswith(b"\n")


def test_exact_source_schema_signature_and_canonical_replay() -> None:
    data, payload = _artifact()
    assert payload["schema"] == owner.CONFORMANCE_RESULT_SCHEMA
    assert payload["schema_version"] == 1
    assert payload["status"] == "conformance_passed"
    assert payload["evidence_kind"] == "invented_git_index_conformance_only"
    assert payload["source_commit"] == SOURCE_COMMIT
    assert payload["replay_signature_sha256"] == SIGNATURE
    assert canonical.verify_domain_signature(owner.CONFORMANCE_SIGNATURE_DOMAIN, payload)
    assert canonical.canonical_bytes(payload) == data
    assert canonical.validate_canonical_bytes(data) == payload
    assert owner.validate_conformance_result(
        payload, expected_canonical_bytes=data
    ) == payload


def test_owner_replay_is_byte_identical() -> None:
    data, payload = _artifact()
    assert owner.conformance_bytes(source_commit=SOURCE_COMMIT) == data
    assert owner.run_conformance(source_commit=SOURCE_COMMIT) == payload


def test_exact_vector_counts_coverage_and_authoritative_identities() -> None:
    _data, payload = _artifact()
    assert payload["aggregate_counts"] == {
        "positive_vectors": 11,
        "positive_passes": 11,
        "hostile_vectors": 65,
        "hostile_passes": 65,
        "total_vectors": 76,
        "total_passes": 76,
    }
    assert len(payload["positive_vectors"]) == 11
    assert len(payload["hostile_vectors"]) == 65
    assert all(record["passed"] is True for record in payload["positive_vectors"])
    assert all(record["passed"] is True for record in payload["hostile_vectors"])
    branches = payload["coverage"]["contract_branches"]
    assert set(branches) == set(owner.CONTRACT_BRANCH_ID_ORDER)
    assert payload["contract"]["contract_branch_id_order"] == list(
        owner.CONTRACT_BRANCH_ID_ORDER
    )
    assert len(branches) == 56
    assert all(value is True for value in branches.values())
    identities = payload["authoritative_identities"]
    assert identities["provenance_source_commit"] == SOURCE_COMMIT
    assert identities["phase17a_owner_implementation_commit"] == owner.PHASE17A_OWNER_IMPLEMENTATION_COMMIT
    assert identities["phase17a_owner_implementation_git_blob"] == owner.PHASE17A_OWNER_IMPLEMENTATION_GIT_BLOB
    assert identities["phase17a_owner_test_git_blob"] == owner.PHASE17A_OWNER_TEST_GIT_BLOB
    assert identities["phase17a_implementation_documentation_anchor_commit"] == owner.PHASE17A_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT


def test_aggregate_privacy_zero_calls_and_false_claims() -> None:
    _data, payload = _artifact()
    assert payload["aggregate_privacy_verified"] is True
    assert all(
        type(value) is int and value == 0
        for value in payload["external_and_private_counts"].values()
    )
    assert all(
        type(value) is bool and value is False
        for value in payload["evidence_claims"].values()
    )
    serialized = canonical.canonical_bytes(payload).decode("utf-8")
    for forbidden in (
        '"raw_index"',
        '"private_path"',
        '"repository_path"',
        '"selection_fixture"',
        '"final_fixture"',
    ):
        assert forbidden not in serialized
    mutation_coverage = payload["coverage"]["semantic_mutation_families"]
    assert mutation_coverage["object_id"] is True
    assert payload["coverage"]["checksum_mutation_regions"]["extension_payload"] is True
