from __future__ import annotations

import hashlib
from pathlib import Path
import stat

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v3_fixture as owner


ROOT = Path(__file__).resolve().parent.parent
SOURCE_COMMIT = "8276976b8b07524b0c143e87486a65398c9c1bd2"

IDENTITIES = {
    "receipt": (11084, "f7ed071bbefeb8416f9d378e9230ade69b2a2b5d650cc26335ea4cd29ee90f79", "91b68d7dc342d6442eb7f1bd05a6b19e32165a36"),
    "development": (724479, "6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab", "892718012dcc2ca3079842e74aeb0004f66c5769"),
    "selection": (733530, "4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23", "d6e7f85cf54236a4ed0ec9bf40948bc71110fe9a"),
    "final": (720985, "9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1", "f025f8b660b04382151e2c18709b09c3ba3eaa52"),
    "manifest": (11106, "7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4", "3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8"),
    "result": (4739, "e979bf280288c196c4bcb8aa3f68a9b840a7ef928eb9718b2a3357b8904a4e8e", "72fb5ce7ba1747a49c8c5eeeae9fe088800f49d6"),
}

SIGNATURES = {
    "development": "594ca60f045d659a6f7a1cdaaf4b3a04d3e070647360777830d40cc06998d3ab",
    "selection": "c8b76591059493455ba8a6468de1ffe4e9cb4d9ab0847d9c13d5b6d05011edf4",
    "final": "8cf24568a15768457a69964b98df7d494fbd9b0dbb7c1c068d085060304904ae",
    "manifest": "b2d5e46250d46b3966d948e092144e476b9425ab7abad7cd102f61de58f00fb7",
    "result": "c608f2042eb7351459bec0107d5cccf00d3816ca5ab85a3d36d200e7215f243d",
}


def _path(role: str) -> Path:
    return ROOT / owner.FIXED_ARTIFACT_PATHS[role]


def _git_blob(data: bytes) -> str:
    frame = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(frame + data, usedforsecurity=False).hexdigest()


def _canonical(role: str) -> tuple[bytes, dict[str, object]]:
    data = _path(role).read_bytes()
    payload = canonical.validate_canonical_bytes(data)
    assert type(payload) is dict
    return data, payload


def test_exact_fixed_file_identities_modes_links_and_failure_absence() -> None:
    assert not _path("failure").exists()
    assert not _path("failure").is_symlink()
    for role, (size, digest, blob) in IDENTITIES.items():
        path = _path(role)
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode)
        assert not stat.S_ISLNK(info.st_mode)
        assert stat.S_IMODE(info.st_mode) == 0o644
        assert info.st_nlink == 1
        assert info.st_size == size
        data = path.read_bytes()
        assert len(data) == size
        assert hashlib.sha256(data).hexdigest() == digest
        assert _git_blob(data) == blob


def test_receipt_exact_chain_source_and_terminal_commit() -> None:
    data = _path("receipt").read_bytes()
    events = owner.validate_receipt_bytes(data)
    assert len(events) == 11
    assert [event["event"] for event in events] == [
        "attempt_started",
        "target_intent", "target_published",
        "target_intent", "target_published",
        "target_intent", "target_published",
        "target_intent", "target_published",
        "result_intent",
        "result_committed",
    ]
    assert all(event["source_commit"] == SOURCE_COMMIT for event in events)
    assert events[0]["event_sha256"] == "1798154d81ff3920b705db0c12b60d16bd40bd24759aadb33db9c7b926bc14b9"
    assert events[-1]["event_sha256"] == "03ebb3aba11df41f169ff36214021908a4c8ce94b84e09f7922a3e35425d446e"
    assert events[-1]["event_signature"] == "77e4ab3e53a00fb5d4410c21012f88f62c30f2c52aa422287c9885d6face6156"
    assert events[-2]["sequence"] == 9
    assert events[-2]["details"]["receipt_prefix_before_intent_sha256"] == "044127f90835dcdfdf2330bf9300e0a2855bb07ceca78f03275a5805c141c98c"
    assert events[-1]["details"]["fsync_succeeded"] is True


def test_result_schema_signature_source_and_receipt_linkage() -> None:
    data, payload = _canonical("result")
    assert payload["schema"] == owner.PUBLICATION_RESULT_SCHEMA
    assert payload["schema_version"] == 1
    assert payload["status"] == "fixture_publication_passed"
    assert payload["source_commit"] == SOURCE_COMMIT
    assert payload[canonical.SIGNATURE_FIELD] == SIGNATURES["result"]
    assert canonical.verify_domain_signature(owner.PUBLICATION_RESULT_SIGNATURE_DOMAIN, payload)
    assert owner._validate_publication_result_bytes(data) == payload
    assert payload["receipt_result_intent_sequence"] == 9
    assert payload["receipt_prefix_before_result_intent_sha256"] == "044127f90835dcdfdf2330bf9300e0a2855bb07ceca78f03275a5805c141c98c"
    assert "phase17b_source_freeze_commit" not in payload["protocol_identities"]
    assert all(value == 0 for value in payload["zero_counts"].values())
    assert all(value is False for value in payload["false_claims"].values())


def test_artifact_records_partition_manifest_signatures_and_topology() -> None:
    _result_data, result = _canonical("result")
    for role in owner.FIXTURE_ARTIFACT_ROLES:
        data, payload = _canonical(role)
        assert payload[canonical.SIGNATURE_FIELD] == SIGNATURES[role]
        domain = owner.MANIFEST_SIGNATURE_DOMAIN if role == "manifest" else owner.PARTITION_SIGNATURE_DOMAINS[role]
        assert canonical.verify_domain_signature(domain, payload)
        record = result["artifact_identities"][role]
        assert record == {
            "byte_count": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "git_blob": _git_blob(data),
            "replay_signature": SIGNATURES[role],
            "mode": 0o644,
            "link_count": 1,
        }
    assert result["topology"]["total"] == owner.TOTAL_COUNTS
    assert all(result["topology"][name] == owner.PARTITION_COUNTS for name in owner.PARTITION_ORDER)


def test_owner_replay_is_byte_identical_to_all_fixed_artifacts() -> None:
    upstream = owner.verify_upstream_contract(
        (ROOT / "tests/fixtures/language_mechanics_v3_git_index_conformance.json").read_bytes()
    )
    expected = owner.render_bundle(upstream=upstream)
    for role, data in zip(owner.FIXTURE_ARTIFACT_ROLES, expected, strict=True):
        assert _path(role).read_bytes() == data


def test_manifest_exact_contract_isolation_schedules_and_privacy() -> None:
    _data, manifest = _canonical("manifest")
    assert manifest["schema"] == owner.MANIFEST_SCHEMA
    assert manifest["schema_version"] == 1
    assert manifest["contract"] == owner._manifest_contract()
    assert manifest["cross_partition_isolation"]["all_zero"] is True
    assert all(value == 0 for value in manifest["cross_partition_isolation"]["pairwise_overlap_counts"].values())
    assert manifest["aggregate_privacy"] == owner._aggregate_privacy()
    assert set(manifest["partitions"]) == set(owner.PARTITION_ORDER)
    assert tuple(manifest["contract"]["partition_order"]) == owner.PARTITION_ORDER
    assert all(manifest["partitions"][name]["schedule_summary"] == owner._schedule_contract()[name] for name in owner.PARTITION_ORDER)


def test_receipt_and_result_are_aggregate_only() -> None:
    aggregate = _path("receipt").read_bytes() + _path("result").read_bytes()
    for forbidden in (
        b"lmv3:",
        "晨组".encode(),
        "午组".encode(),
        "夜组".encode(),
        b'"candidate_text"',
        b'"speaker_token"',
        b'"context_referent"',
        b"http://",
        b"https://",
    ):
        assert forbidden not in aggregate
