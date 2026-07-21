from __future__ import annotations

import copy
from dataclasses import astuple
import hashlib
import inspect

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v4_fixture as fixture


@pytest.fixture(scope="module")
def artifacts() -> dict[str, bytes]:
    return fixture.render_artifacts()


@pytest.fixture(scope="module")
def bundle(artifacts: dict[str, bytes]) -> dict[str, object]:
    return fixture.validate_artifact_bundle(artifacts)


def _cases(partition: dict[str, object]) -> list[dict[str, object]]:
    value = partition["cases"]
    assert type(value) is list
    return value


def _cards(partition: dict[str, object]) -> list[dict[str, object]]:
    value = partition["style_cards"]
    assert type(value) is list
    return value


def test_protocol_identities_public_api_and_error_order() -> None:
    assert fixture.PROTOCOL_COMMIT == "4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d"
    assert fixture.PROTOCOL_GIT_BLOB == "e215d893ec2bcbbceb872c997cbcf2e3a01dd569"
    assert fixture.PROTOCOL_ANCHOR_COMMIT == "116eeacbf337356ea85bd632a12c90ebc1a87566"
    assert fixture.PROTOCOL_ANCHOR_GIT_BLOB == "f2c5976b3bae70e8ca64f05a0eb8b08b2065f4ea"
    assert fixture.CORRECTION_COMMIT == "3fc5b119688a5091c132d3576eeca3546f7cdccb"
    assert fixture.CORRECTION_GIT_BLOB == "ae79e775ce09ae25987db0be3a36c867b362e3ad"
    assert fixture.CORRECTION_ANCHOR_COMMIT == "cf21ea2248e913395216329048fea317a0d0125d"
    assert fixture.CORRECTION_ANCHOR_GIT_BLOB == "fb6b101935b4117a80bc92307e22df54a87ddd63"
    assert fixture.INDEX_CONFORMANCE_SHA256 == "250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a"
    assert fixture.INDEX_CONFORMANCE_GIT_BLOB == "9f754a4b144dded086cda74367e625279500c79e"
    assert fixture.AUTHORING_SEED == 2026072801
    assert fixture.FIXED_PUBLICATION_AUTHORIZED is False
    assert fixture._implementation_identity_state() in {
        "implementation_pending",
        "implementation_frozen",
    }
    assert fixture.__all__ == (
        "LanguageMechanicsV4FixtureError",
        "VerifiedUpstreamContract",
        "GroupStyleCard",
        "ConversationContext",
        "TargetContract",
        "Candidate",
        "FixtureCase",
        "FixturePartition",
        "verify_upstream_contract",
        "build_partition",
        "validate_partition",
        "render_partition_bytes",
        "build_manifest",
        "validate_manifest",
        "render_artifacts",
        "validate_artifact_bundle",
    )
    assert fixture.ERROR_CODE_ORDER == (
        "fixture_v4:type",
        "fixture_v4:upstream",
        "fixture_v4:schema",
        "fixture_v4:canonical",
        "fixture_v4:token",
        "fixture_v4:topology",
        "fixture_v4:context",
        "fixture_v4:schedule",
        "fixture_v4:style",
        "fixture_v4:condition_isolation",
        "fixture_v4:partition_isolation",
        "fixture_v4:freshness",
        "fixture_v4:privacy",
        "fixture_v4:manifest",
        "fixture_v4:bytes_mismatch",
    )


def test_source_has_no_filesystem_cli_runtime_or_predecessor_fixture_capability() -> None:
    source = inspect.getsource(fixture)
    forbidden = (
        "from pathlib",
        "import os",
        "import argparse",
        "import subprocess",
        "import socket",
        "Path(",
        "open(",
        "def main(",
        "tests/fixtures",
        "language_mechanics_v3_fixture",
        "language_mechanics_v2_fixture",
        "language_realization_factorial_fixture",
    )
    assert all(item not in source for item in forbidden)


def test_sha256_rank_is_a_deterministic_full_permutation() -> None:
    for partition in fixture.PARTITIONS:
        first = fixture._ranked_ordinals(partition, "length_band")
        second = fixture._ranked_ordinals(partition, "length_band")
        assert first == second
        assert len(first) == 120
        assert set(first) == set(range(120))
        assert first != fixture._ranked_ordinals(partition, "context_topology")


def test_implementation_identity_pending_frozen_and_hostile_states(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    names = (
        "FIXTURE_IMPLEMENTATION_COMMIT",
        "FIXTURE_IMPLEMENTATION_OWNER_GIT_BLOB",
        "FIXTURE_IMPLEMENTATION_TEST_GIT_BLOB",
        "FIXTURE_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT",
    )
    current = tuple(getattr(fixture, name) for name in names)
    state = fixture._implementation_identity_state()
    if all(value == "0" * 40 for value in current):
        assert state == "implementation_pending"
    else:
        assert state == "implementation_frozen"

    for index, name in enumerate(names):
        monkeypatch.setattr(fixture, name, f"{index + 1:x}" * 40)
    assert fixture._implementation_identity_state() == "implementation_frozen"
    assert fixture.verify_upstream_contract().implementation_identity_state == "implementation_frozen"

    monkeypatch.setattr(fixture, names[0], "0" * 40)
    with pytest.raises(fixture.LanguageMechanicsV4FixtureError, match="upstream"):
        fixture._implementation_identity_state()

    monkeypatch.setattr(fixture, names[0], "A" * 40)
    with pytest.raises(fixture.LanguageMechanicsV4FixtureError, match="upstream"):
        fixture._implementation_identity_state()

    class Text(str):
        pass

    monkeypatch.setattr(fixture, names[0], Text("1" * 40))
    with pytest.raises(fixture.LanguageMechanicsV4FixtureError, match="upstream"):
        fixture._implementation_identity_state()

    monkeypatch.setattr(fixture, names[0], "1" * 40)
    monkeypatch.setattr(fixture, "FIXED_PUBLICATION_AUTHORIZED", True)
    with pytest.raises(fixture.LanguageMechanicsV4FixtureError, match="upstream"):
        fixture._implementation_identity_state()


def test_pending_and_frozen_render_change_only_upstream_identity_projection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    names = (
        "FIXTURE_IMPLEMENTATION_COMMIT",
        "FIXTURE_IMPLEMENTATION_OWNER_GIT_BLOB",
        "FIXTURE_IMPLEMENTATION_TEST_GIT_BLOB",
        "FIXTURE_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT",
    )
    for name in names:
        monkeypatch.setattr(fixture, name, "0" * 40)
    pending = fixture.render_artifacts()
    for index, name in enumerate(names):
        monkeypatch.setattr(fixture, name, f"{index + 1:x}" * 40)
    frozen = fixture.render_artifacts()
    assert pending != frozen

    for partition in fixture.PARTITIONS:
        pending_payload = canonical.validate_canonical_bytes(pending[partition])
        frozen_payload = canonical.validate_canonical_bytes(frozen[partition])
        assert type(pending_payload) is dict and type(frozen_payload) is dict
        pending_projection = copy.deepcopy(pending_payload)
        frozen_projection = copy.deepcopy(frozen_payload)
        for projection in (pending_projection, frozen_projection):
            del projection["upstream_identities"]
            del projection[canonical.SIGNATURE_FIELD]
        assert pending_projection == frozen_projection

    frozen_manifest = canonical.validate_canonical_bytes(frozen["manifest"])
    assert type(frozen_manifest) is dict
    assert frozen_manifest["upstream_identities"]["implementation_identity_state"] == "implementation_frozen"
    assert frozen_manifest["upstream_identities"]["fixed_publication_authorized"] is False


def test_exact_schedule_counts_capacity_and_axes() -> None:
    capacity = {"low": 1, "medium": 2, "high": 3}
    for partition in fixture.PARTITIONS:
        schedules = fixture._schedule_map(partition)
        spec = fixture.PARTITION_SCHEDULES[partition]
        for order, field in (
            (fixture.LENGTH_ORDER, "length_band"),
            (fixture.CONCISE_OPERATION_ORDER, "concise_operation"),
            (fixture.CONTEXT_ORDER, "context_topology"),
            (fixture.STYLE_DIFFICULTY_ORDER, "style_difficulty"),
        ):
            assert tuple(schedules[field].count(label) for label in order) == spec[field]
        assert sum(schedules["uncertainty_applicable"]) == spec["uncertainty_applicable"]
        for ordinal, difficulty in enumerate(schedules["style_difficulty"]):
            group = ordinal // 12
            axes = fixture._style_axes(partition, group, ordinal % 12, difficulty)
            assert len(axes) == {"easy": 1, "medium": 2, "hard": 3}[difficulty]
            assert len(axes) <= capacity[fixture._confidence_band(partition, group)]


@pytest.mark.parametrize("partition", fixture.PARTITIONS)
def test_partition_exact_topology_and_schedule(partition: str) -> None:
    payload = fixture.build_partition(partition)
    assert payload["schema"] == fixture.PARTITION_SCHEMA
    assert payload["partition"] == partition
    assert payload["condition_order"] == list(fixture.CONDITION_ORDER)
    assert payload["family_order"] == list(fixture.FAMILY_ORDER)
    assert payload["topology"] == {"cases": 120, "groups": 10, "sessions": 40, "candidates": 720}
    assert len(_cases(payload)) == 120
    assert len(_cards(payload)) == 10
    assert payload["schedule_summary"]["silence"] == 4
    assert payload["schedule_summary"]["proactive_speak"] == 6
    assert fixture.validate_partition(payload, expected_partition=partition) is payload


def test_group_family_session_and_token_topology(bundle: dict[str, object]) -> None:
    for partition_name, partition in bundle["partitions"].items():
        cases = _cases(partition)
        groups: dict[str, list[dict[str, object]]] = {}
        sessions: dict[str, list[dict[str, object]]] = {}
        for case in cases:
            groups.setdefault(case["group_token"], []).append(case)
            sessions.setdefault(case["session_token"], []).append(case)
            assert case["case_token"].startswith(f"z4c_{fixture.PARTITION_CODES[partition_name]}_")
            assert len(case["candidates"]) == 6
            assert [candidate["condition"] for candidate in case["candidates"]] == list(fixture.CONDITION_ORDER)
        assert len(groups) == 10
        assert all(len(items) == 12 for items in groups.values())
        assert all({item["family"] for item in items} == set(fixture.FAMILY_ORDER) for items in groups.values())
        assert len(sessions) == 40
        assert all(len(items) == 3 for items in sessions.values())


def test_silence_search_and_confidence_assignments(bundle: dict[str, object]) -> None:
    for partition_name, partition in bundle["partitions"].items():
        cases = _cases(partition)
        silence_groups = {
            int(case["group_token"].rsplit("_", 1)[1])
            for case in cases
            if case["family"] == "proactive_boundary" and case["target"]["decision"] == "silence"
        }
        assert silence_groups == set(fixture.SILENCE_GROUPS[partition_name])
        search_cases = [case for case in cases if case["family"] == "search_evidence_answer"]
        assert len(search_cases) == 10
        for case in search_cases:
            group = int(case["group_token"].rsplit("_", 1)[1])
            expected = (
                "evidence_sufficient"
                if (group + fixture.PARTITION_OFFSETS[partition_name]) % 2 == 0
                else "evidence_insufficient"
            )
            assert case["target"]["search_mode"] == expected
        for group, card in enumerate(_cards(partition)):
            assert card["confidence_band"] == fixture._confidence_band(partition_name, group)
            assert card["support_count"] == fixture._support_count(partition_name, group)


def test_context_is_three_turns_and_matches_frozen_topology(bundle: dict[str, object]) -> None:
    for partition in bundle["partitions"].values():
        counts = {name: 0 for name in fixture.CONTEXT_ORDER}
        for case in _cases(partition):
            context = case["context"]
            counts[context["topology"]] += 1
            assert len(context["turns"]) == 3
            assert [turn["ordinal"] for turn in context["turns"]] == [0, 1, 2]
            assert context["required_addressee"] == case["target"]["addressee"]
            assert context["required_referent"] == case["target"]["required_referent"]
            assert context["forbidden_referents"] == case["target"]["forbidden_referents"]
        expected = fixture.PARTITION_SCHEDULES[partition["partition"]]["context_topology"]
        assert tuple(counts[name] for name in fixture.CONTEXT_ORDER) == expected


def test_condition_isolation_wrong_group_and_mimicry(bundle: dict[str, object]) -> None:
    for partition in bundle["partitions"].values():
        cards = {card["group_token"]: card for card in _cards(partition)}
        for case in _cases(partition):
            candidates = {candidate["condition"]: candidate for candidate in case["candidates"]}
            target = case["target"]
            if target["decision"] == "silence":
                assert all(candidate["text"] == "" for candidate in candidates.values())
                assert all(candidate["observed_markers"] == [] for candidate in candidates.values())
                continue
            assert candidates["V4_00"]["style_source_group"] is None
            assert candidates["V4_10"]["style_source_group"] is None
            assert candidates["V4_11"]["style_source_group"] == case["group_token"]
            assert candidates["V4_X"]["style_source_group"] != case["group_token"]
            assert cards[candidates["V4_X"]["style_source_group"]]["confidence_band"] == cards[case["group_token"]]["confidence_band"]
            assert candidates["V4_X"]["style_axes"] == candidates["V4_11"]["style_axes"]
            assert len(candidates["V4_X"]["observed_markers"]) == len(candidates["V4_11"]["observed_markers"])
            assert candidates["V4_M"]["echoed_phrase"]
            assert candidates["V4_M"]["text"].endswith(candidates["V4_M"]["echoed_phrase"])
            normalized_m = copy.deepcopy(candidates["V4_M"])
            normalized_11 = copy.deepcopy(candidates["V4_11"])
            normalized_m["condition"] = "V4_11"
            normalized_m["text"] = normalized_11["text"]
            normalized_m["echoed_phrase"] = ""
            normalized_m[canonical.SIGNATURE_FIELD] = normalized_11[canonical.SIGNATURE_FIELD]
            assert normalized_m == normalized_11


def test_length_and_typed_support_contract_is_observable(bundle: dict[str, object]) -> None:
    for partition in bundle["partitions"].values():
        for case in _cases(partition):
            target = case["target"]
            if target["decision"] == "silence":
                continue
            candidates = {candidate["condition"]: candidate for candidate in case["candidates"]}
            answer = target["answer_clause"]
            support = target["support_clause"]
            for condition in fixture.CONDITION_ORDER:
                text = candidates[condition]["text"]
                assert answer in text
                if condition in {"V4_00", "V4_01"}:
                    assert support in text
                elif target["length_band"] == "fragment":
                    assert support not in text
                else:
                    assert text.count(support) == 1
            concise = candidates["V4_10"]["text"]
            assert sum(concise.count(mark) for mark in "。！？!?") == target["terminal_count"]
            assert len(concise) <= target["max_chars"]


def test_partition_source_banks_and_inventories_are_disjoint(bundle: dict[str, object]) -> None:
    partitions = bundle["partitions"]
    for field in ("topics", "answers", "supports", "echoes", "style_markers", "contexts"):
        assert len({partition["source_bank_digests"][field] for partition in partitions.values()}) == 3
    for field in ("text", "token", "context", "profile", "semantic"):
        values = {
            name: set(fixture._inventory_values(partition, field))
            for name, partition in partitions.items()
        }
        for left_index, left in enumerate(fixture.PARTITIONS):
            for right in fixture.PARTITIONS[left_index + 1 :]:
                assert values[left].isdisjoint(values[right])
        inventories = bundle["manifest"]["freshness_witness"]["partition_inventory_digests"]
        assert len({inventories[name][field] for name in fixture.PARTITIONS}) == 3


def test_manifest_freshness_witness_and_zero_claims(bundle: dict[str, object]) -> None:
    manifest = bundle["manifest"]
    witness = manifest["freshness_witness"]
    assert list(witness) == sorted(witness)
    assert witness["protocol_commit"] == fixture.PROTOCOL_COMMIT
    assert witness["protocol_blob"] == fixture.PROTOCOL_GIT_BLOB
    assert witness["protocol_anchor_commit"] == fixture.PROTOCOL_ANCHOR_COMMIT
    assert witness["correction_commit"] == fixture.CORRECTION_COMMIT
    assert witness["correction_blob"] == fixture.CORRECTION_GIT_BLOB
    assert witness["correction_anchor_commit"] == fixture.CORRECTION_ANCHOR_COMMIT
    assert witness["authoring_seed"] == 2026072801
    assert witness["rank_domain"] == fixture.RANK_DOMAIN
    assert witness["predecessor_read_counts"] == {
        "old_fixture_imports": 0,
        "old_fixture_paths": 0,
        "old_fixture_reads": 0,
        "old_source_bank_reads": 0,
        "old_selection_reads": 0,
        "old_final_reads": 0,
    }
    assert manifest["zero_counts"] == {key: 0 for key in fixture.ZERO_COUNT_KEYS}
    assert manifest["false_claims"] == {key: False for key in fixture.FALSE_CLAIM_KEYS}


def test_render_is_deterministic_and_bundle_is_aggregate_safe(artifacts: dict[str, bytes]) -> None:
    second = fixture.render_artifacts()
    assert second == artifacts
    assert set(artifacts) == {"manifest", "development", "selection", "final"}
    for data in artifacts.values():
        assert data.endswith(b"\n")
        assert not data.endswith(b"\n\n")
        assert canonical.canonical_bytes(canonical.validate_canonical_bytes(data)) == data


def test_v4_artifact_hashes_do_not_reuse_disclosed_v3_identities(
    artifacts: dict[str, bytes],
) -> None:
    predecessor_hashes = {
        "7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4",
        "6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab",
        "4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23",
        "9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1",
    }
    current = {hashlib.sha256(data).hexdigest() for data in artifacts.values()}
    assert current.isdisjoint(predecessor_hashes)


def test_hostile_partition_and_synchronized_schedule_mutations_fail(bundle: dict[str, object]) -> None:
    original = bundle["partitions"]["development"]
    mutations: list[dict[str, object]] = []
    wrong_topology = copy.deepcopy(original)
    wrong_topology["topology"]["cases"] = 119
    mutations.append(wrong_topology)
    wrong_schedule = copy.deepcopy(original)
    wrong_schedule["cases"][0]["target"]["length_band"] = "one_sentence"
    wrong_schedule["schedule_summary"]["length_band"]["fragment"] -= 1
    wrong_schedule["schedule_summary"]["length_band"]["one_sentence"] += 1
    mutations.append(wrong_schedule)
    wrong_condition = copy.deepcopy(original)
    wrong_condition["cases"][0]["candidates"][0]["condition"] = "V4_10"
    mutations.append(wrong_condition)
    private = copy.deepcopy(original)
    private["zero_counts"]["old_selection_reads"] = 1
    mutations.append(private)
    for mutation in mutations:
        mutation = canonical.signed_payload(fixture.PARTITION_DOMAINS["development"], mutation)
        with pytest.raises(fixture.LanguageMechanicsV4FixtureError, match="bytes_mismatch"):
            fixture.validate_partition(mutation, expected_partition="development")


def test_forged_upstream_and_wrong_partition_fail_closed() -> None:
    upstream = fixture.verify_upstream_contract()
    forged = fixture.VerifiedUpstreamContract(
        *("0" * 40 if index == 0 else value for index, value in enumerate(astuple(upstream)))
    )
    with pytest.raises(fixture.LanguageMechanicsV4FixtureError, match="upstream"):
        fixture.build_partition("development", upstream=forged)
    with pytest.raises(fixture.LanguageMechanicsV4FixtureError, match="type"):
        fixture.build_partition("unknown")


def test_artifact_bundle_tamper_and_schema_fail_closed(artifacts: dict[str, bytes]) -> None:
    tampered = dict(artifacts)
    tampered["development"] = artifacts["development"][:-2] + b"x\n"
    with pytest.raises(fixture.LanguageMechanicsV4FixtureError):
        fixture.validate_artifact_bundle(tampered)
    missing = dict(artifacts)
    del missing["final"]
    with pytest.raises(fixture.LanguageMechanicsV4FixtureError, match="type"):
        fixture.validate_artifact_bundle(missing)


def test_fixture_contains_no_mechanics_or_advancement_output(bundle: dict[str, object]) -> None:
    forbidden = {
        "condition_metrics",
        "contrasts",
        "bootstrap",
        "development_gates",
        "selection_gates",
        "overall_mechanics",
        "human_preference",
        "production_effect",
    }

    def walk(value: object) -> None:
        if type(value) is dict:
            assert forbidden.isdisjoint(value)
            for child in value.values():
                walk(child)
        elif type(value) is list:
            for child in value:
                walk(child)

    walk(bundle)
