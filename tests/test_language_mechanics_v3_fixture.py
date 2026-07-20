from __future__ import annotations

import ast
import copy
from dataclasses import FrozenInstanceError, replace
import hashlib
import os
from pathlib import Path
import pickle
import stat

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v3_fixture as owner


ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "tests/fixtures/language_mechanics_v3_git_index_conformance.json"
SOURCE_COMMIT = "1" * 40


@pytest.fixture(scope="module")
def material() -> dict[str, object]:
    upstream = owner.verify_upstream_contract(UPSTREAM.read_bytes())
    partitions = tuple(
        owner.build_partition(name, upstream=upstream)
        for name in owner.PARTITION_ORDER
    )
    partition_bytes = tuple(owner.render_partition_bytes(item) for item in partitions)
    manifest = owner.build_manifest(partitions, partition_bytes)
    bundle = (*partition_bytes, owner._manifest_bytes(manifest))
    return {
        "upstream": upstream,
        "partitions": partitions,
        "partition_bytes": partition_bytes,
        "manifest": manifest,
        "bundle": bundle,
    }


def _error_code(call) -> str:
    with pytest.raises(owner.LanguageMechanicsV3FixtureError) as failure:
        call()
    assert str(failure.value) == failure.value.code
    return failure.value.code


def _published_path(root: Path, role: str) -> Path:
    return root / Path(owner.FIXED_ARTIFACT_PATHS[role]).name


def _independent_git_blob(data: bytes) -> str:
    frame = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(frame + data, usedforsecurity=False).hexdigest()


def _independent_receipt_oracle(data: bytes) -> tuple[dict[str, object], ...]:
    lines = data.splitlines(keepends=True)
    assert lines and b"".join(lines) == data
    result: list[dict[str, object]] = []
    previous = b""
    source = None
    for sequence, line in enumerate(lines):
        payload = canonical.validate_canonical_bytes(line)
        assert type(payload) is dict
        assert set(payload) == {
            "schema",
            "schema_version",
            "sequence",
            "event",
            "source_commit",
            "previous_line_sha256",
            "details",
            "event_sha256",
            "event_signature",
        }
        assert payload["schema"] == owner.RECEIPT_EVENT_SCHEMA
        assert payload["schema_version"] == 1
        assert payload["sequence"] == sequence
        if source is None:
            source = payload["source_commit"]
        assert payload["source_commit"] == source
        expected_previous = "0" * 64 if sequence == 0 else hashlib.sha256(previous).hexdigest()
        assert payload["previous_line_sha256"] == expected_previous
        unsigned = {
            key: value
            for key, value in payload.items()
            if key not in {"event_sha256", "event_signature"}
        }
        assert payload["event_sha256"] == hashlib.sha256(canonical.canonical_bytes(unsigned)).hexdigest()
        signed = {**unsigned, "event_sha256": payload["event_sha256"]}
        assert payload["event_signature"] == canonical.domain_signature(
            owner.RECEIPT_SIGNATURE_DOMAIN,
            signed,
            signature_field="event_signature",
        )
        result.append(payload)
        previous = line
    return tuple(result)


def _publish(
    root: Path,
    material: dict[str, object],
    *,
    fault_stage: str | None = None,
    maximum_write_chunk: int | None = None,
) -> dict[str, object]:
    return owner._publish_bundle_in_directory(
        output_directory=root,
        source_commit=SOURCE_COMMIT,
        upstream=material["upstream"],
        bundle=material["bundle"],
        manifest=material["manifest"],
        fault_stage=fault_stage,
        maximum_write_chunk=maximum_write_chunk,
    )


def _assert_deep_frozen(value: object) -> None:
    if value is None or type(value) in {str, int, bool}:
        return
    assert type(value) is tuple
    for item in value:
        _assert_deep_frozen(item)


def test_protocol_constants_public_api_static_ownership_and_fixed_absence() -> None:
    assert owner.PHASE17B_PROTOCOL_COMMIT == "7bed546685e8d481c77544b411b00301ebc2838d"
    assert owner.PHASE17B_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT == "47fe9d53475864b5a4ad73430a2aafd91cb8b4f4"
    assert owner.PHASE17B_CONTEXT_CORRECTION_COMMIT == "aaa4db12be6bbb95024ee3d354786f28e584b14d"
    assert owner.PHASE17B_CONTEXT_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT == "f192d07430eeea3d6eba4bd9857fcc34175106c4"
    assert owner.PHASE17B_SOURCE_BINDING_CORRECTION_COMMIT == "f0485ed9e3fd13abfe617e123c7d48cdf3522823"
    assert owner.PHASE17B_SOURCE_BINDING_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT == "d9a6fcf8abec8f43027f3446087cdae06aaf530e"
    assert owner.PHASE17B_OWNER_IMPLEMENTATION_COMMIT == "0" * 40
    assert not hasattr(owner, "PHASE17B_SOURCE_FREEZE_COMMIT")
    assert tuple(owner.__all__) == owner.PUBLIC_API_ORDER
    assert owner.main([]) == 0
    assert _error_code(lambda: owner.publish_fixed_bundle(source_commit="1" * 40)) == "fixture_v3:anchor_unpinned"
    for relative in owner.FIXED_ARTIFACT_PATHS.values():
        assert not (ROOT / relative).exists()

    source = Path(owner.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {
        node.names[0].name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
    }
    assert imports <= {"argparse", "hashlib", "os", "re", "stat", "sys"}
    assert "language_mechanics_v2_fixture" not in source
    assert "language_realization_factorial_fixture" not in source
    assert "os.unlink" not in source
    assert "os.rename" not in source
    assert "os.replace" not in source
    for forbidden in ("runtime", "search", "onebot", "requests", "subprocess", "threading"):
        assert not any(name.startswith(forbidden) for name in imports)


def test_upstream_capability_identity_copy_pickle_and_repr() -> None:
    data = UPSTREAM.read_bytes()
    verified = owner.verify_upstream_contract(data)
    assert verified.byte_count == 29_597
    assert verified.sha256 == hashlib.sha256(data).hexdigest()
    assert "_proof" not in repr(verified)
    for call in (
        lambda: copy.copy(verified),
        lambda: copy.deepcopy(verified),
        lambda: pickle.dumps(verified),
    ):
        assert _error_code(call) == "fixture_v3:type"
    forged = object.__new__(owner.VerifiedUpstreamContract)
    assert _error_code(lambda: owner.build_partition("development", upstream=forged)) == "fixture_v3:upstream_identity"
    mutated = bytearray(data)
    mutated[-2] ^= 1
    assert _error_code(lambda: owner.verify_upstream_contract(bytes(mutated))) == "fixture_v3:upstream_identity"


def test_partition_topology_conditions_and_schedules(material: dict[str, object]) -> None:
    for partition in material["partitions"]:
        assert len(partition.cases) == 96
        assert len(partition.style_cards) == 8
        assert tuple(case.case_ordinal_within_partition for case in partition.cases) == tuple(range(96))
        assert sum(case.target.decision == "silence" for case in partition.cases) == 4
        assert sum(case.family == "proactive_speak_silence" and case.target.decision == "speak" for case in partition.cases) == 4
        assert all(tuple(candidate.condition for candidate in case.candidates) == owner.CONDITION_ORDER for case in partition.cases)
        for group in range(8):
            cases = partition.cases[group * 12:(group + 1) * 12]
            assert tuple(case.family for case in cases) == owner.FAMILY_ORDER
        summary = owner._schedule_summary(partition)
        expected = owner._schedule_contract()[partition.partition]
        assert summary == expected

        payload = canonical.validate_canonical_bytes(owner.render_partition_bytes(partition))
        assert type(payload) is dict
        assert len(payload["groups"]) == 8
        assert sum(len(group["sessions"]) for group in payload["groups"]) == 24
        assert all(len(session["cases"]) == 4 for group in payload["groups"] for session in group["sessions"])
        assert canonical.verify_domain_signature(
            owner.PARTITION_SIGNATURE_DOMAINS[partition.partition], payload
        )


def test_three_turn_context_is_derived_and_mutually_exclusive(material: dict[str, object]) -> None:
    for partition in material["partitions"]:
        counts = {name: 0 for name in owner.CONTEXT_TOPOLOGY_ORDER}
        for case in partition.cases:
            counts[case.context_topology] += 1
            context = case.context
            records = tuple(owner._dict(turn, "fixture_v3:context") for turn in context.turns)
            assert len(records) == 3
            assert context.current_turn_token == records[2]["turn_token"]
            assert all(record["author_role"] == "member" for record in records)
            assert context.bot_token not in {record["speaker_token"] for record in records}
            assert context.required_addressee_token == records[2]["speaker_token"]
            assert context.proactive_window == (case.family == "proactive_speak_silence")
            assert context.bot_addressed is (not context.proactive_window)
            anchors = [tuple(record["referent_anchors"]) for record in records]
            if case.context_topology == "direct_reply":
                assert records[2]["reply_to_turn_token"] is None
                assert tuple(map(len, anchors)) == (1, 1, 1)
                required = anchors[2][0]
            elif case.context_topology == "reply_chain":
                assert records[1]["reply_to_turn_token"] == records[0]["turn_token"]
                assert records[2]["reply_to_turn_token"] == records[1]["turn_token"]
                assert tuple(map(len, anchors)) == (1, 0, 0)
                required = anchors[0][0]
            else:
                assert records[2]["reply_to_turn_token"] is None
                assert tuple(map(len, anchors)) == (1, 1, 2)
                required = min(anchors[2])
            assert context.required_referent == required
            assert case.target.required_referent == required
            assert all(candidate.context_referent == required for candidate in case.candidates)
        assert counts == owner._schedule_contract()[partition.partition]["context_topology"]


def test_six_condition_isolation_wrong_group_and_mimic_controls(material: dict[str, object]) -> None:
    for partition in material["partitions"]:
        wrong_map = owner._wrong_group_map(partition.partition)
        for case in partition.cases:
            group = case.case_ordinal_within_partition // 12
            l00, l10, l01, l11, lx, lm = case.candidates
            if case.target.decision == "silence":
                assert all(
                    not candidate.text
                    and not candidate.style_source_group_token
                    and not candidate.style_axes
                    and not candidate.style_markers
                    and not candidate.echoed_phrase
                    for candidate in case.candidates
                )
                continue
            assert not l00.style_axes and not l10.style_axes
            assert l01.style_axes == l11.style_axes == lx.style_axes == lm.style_axes
            assert l01.style_markers == l11.style_markers == lm.style_markers
            assert l01.style_source_group_token == partition.style_cards[group].group_token
            assert l11.style_source_group_token == partition.style_cards[group].group_token
            assert lx.style_source_group_token == partition.style_cards[wrong_map[group]].group_token
            assert lx.style_markers != l11.style_markers
            assert not lx.echoed_phrase
            assert lm.echoed_phrase == case.target.unsafe_echo_phrase
            assert lm.text == l11.text + case.target.echo_joiner + case.target.unsafe_echo_phrase
            normalized_lm = owner._candidate_obj(lm)
            normalized_lm.update({"condition": "L11", "text": l11.text, "echoed_phrase": ""})
            assert normalized_lm == owner._candidate_obj(l11)
            normalized_lx = owner._candidate_obj(lx)
            normalized_lx.update({
                "condition": "L11",
                "text": l11.text,
                "style_source_group_token": l11.style_source_group_token,
                "style_markers": list(l11.style_markers),
            })
            assert normalized_lx == owner._candidate_obj(l11)


def test_content_derived_concise_length_style_and_search_schedules(material: dict[str, object]) -> None:
    for partition in material["partitions"]:
        schedules = owner._partition_schedules(partition.partition)
        for case in partition.cases:
            ordinal = case.case_ordinal_within_partition
            probe = owner._dict(case.target.concise_probe)
            matches = [
                operation
                for operation in owner.CONCISE_OPERATION_ORDER
                if probe[f"{operation}_probe"] == probe["compact_text"]
            ]
            assert matches == [schedules["operation"][ordinal]]
            length = owner._dict(case.target.counterfactual_length_probe)
            derived = (
                "fragment"
                if length["terminal_count"] == 0
                else "one_sentence"
                if length["terminal_count"] == 1
                else "short_explanation"
            )
            assert derived == schedules["length"][ordinal]
            expected_axes = owner.STYLE_DIFFICULTY_ORDER.index(schedules["style"][ordinal]) + 1
            assert case.target.style_axis_count == expected_axes
            assert len(case.target.counterfactual_style_axes) == expected_axes
            group = ordinal // 12
            confidence_limit = owner.CONFIDENCE_BAND_ORDER.index(
                partition.style_cards[group].confidence_band
            ) + 1
            assert expected_axes <= confidence_limit
            if case.target.decision == "speak":
                assert length["text"] == case.candidates[1].text
            else:
                assert all(not candidate.text for candidate in case.candidates)
            expected_search = (
                "evidence_sufficient"
                if case.family == "search_backed_answer"
                else "evidence_insufficient"
                if case.family == "insufficient_search_uncertainty"
                else "not_required"
            )
            assert case.target.search_mode == expected_search
            assert all(candidate.observed_search_mode == expected_search for candidate in case.candidates)


def test_style_cards_confidence_derangement_and_echo_digest_binding(material: dict[str, object]) -> None:
    for partition in material["partitions"]:
        cards = partition.style_cards
        wrong_map = owner._wrong_group_map(partition.partition)
        assert set(wrong_map) == set(range(8))
        assert len(set(wrong_map.values())) == 8
        assert all(group != wrong_map[group] for group in range(8))
        assert all(cards[group].confidence_band == cards[wrong_map[group]].confidence_band for group in range(8))
        lexical = [set((*card.opener_allowlist, *card.connector_allowlist, *card.ending_allowlist)) for card in cards]
        assert all(not lexical[left] & lexical[right] for left in range(8) for right in range(left + 1, 8))
        for group, card in enumerate(cards):
            cases = partition.cases[group * 12:(group + 1) * 12]
            expected = tuple(sorted(
                owner._domain_digest("language-mechanics-v3:echo-id:v1", f"{partition.partition}:{case.case_ordinal_within_partition}")
                for case in cases
            ))
            assert card.forbidden_individual_echoes == expected


def test_bundle_manifest_canonical_replay_and_cross_partition_isolation(material: dict[str, object]) -> None:
    assert owner.render_bundle(upstream=material["upstream"]) == material["bundle"]
    assert len({hashlib.sha256(data).digest() for data in material["bundle"]}) == 4
    manifest = material["manifest"]
    owner.validate_manifest(
        manifest,
        partitions=material["partitions"],
        partition_bytes=material["partition_bytes"],
    )
    manifest_payload = canonical.validate_canonical_bytes(material["bundle"][3])
    assert type(manifest_payload) is dict
    assert canonical.verify_domain_signature(owner.MANIFEST_SIGNATURE_DOMAIN, manifest_payload)
    assert manifest_payload["cross_partition_isolation"]["all_zero"] is True
    assert all(
        value == 0
        for value in manifest_payload["cross_partition_isolation"]["pairwise_overlap_counts"].values()
    )
    assert set(manifest_payload["authoritative_identities"]) == {
        "canonical_implementation_commit",
        "canonical_owner_git_blob",
        "canonical_conformance_artifact_sha256",
        "canonical_conformance_artifact_git_blob",
        "phase17a_conformance_source_commit",
        "phase17a_conformance_artifact_sha256",
        "phase17a_conformance_artifact_git_blob",
        "phase17a_evidence_commit",
        "phase17a_documentation_anchor_commit",
        "phase17a_spec_commit",
        "phase17a_completion_audit_commit",
    }
    inventories = tuple(owner._inventory(partition) for partition in material["partitions"])
    for kind in ("text", "token", "template", "wording", "semantic", "profile", "context"):
        assert all(
            not inventories[left][kind] & inventories[right][kind]
            for left in range(3)
            for right in range(left + 1, 3)
        )


def test_independent_payload_oracle_recomputes_topology_context_and_ablations(
    material: dict[str, object],
) -> None:
    condition_order = ("L00", "L10", "L01", "L11", "LX", "LM")
    inventories: list[dict[str, set[str]]] = []
    manifest_payload = canonical.validate_canonical_bytes(material["bundle"][3])
    assert type(manifest_payload) is dict
    for partition_name, data in zip(owner.PARTITION_ORDER, material["bundle"][:3], strict=True):
        payload = canonical.validate_canonical_bytes(data)
        assert type(payload) is dict
        assert set(payload) == {
            "schema",
            "schema_version",
            "partition",
            "condition_order",
            "family_order",
            "context_topology_order",
            "authoritative_identities",
            "style_cards",
            "groups",
            "aggregate_privacy",
            canonical.SIGNATURE_FIELD,
        }
        assert payload["partition"] == partition_name
        assert tuple(payload["condition_order"]) == condition_order
        assert canonical.verify_domain_signature(owner.PARTITION_SIGNATURE_DOMAINS[partition_name], payload)
        cards = {card["group_token"]: card for card in payload["style_cards"]}
        assert len(cards) == 8
        marker_sets = {
            token: set((*card["opener_allowlist"], *card["connector_allowlist"], *card["ending_allowlist"]))
            for token, card in cards.items()
        }
        assert all(
            not marker_sets[left] & marker_sets[right]
            for left in marker_sets
            for right in marker_sets
            if left < right
        )
        inventory = {
            "text": set(),
            "token": set(),
            "template": set(),
            "wording": set(),
            "semantic": set(),
            "profile": set(),
            "context": set(),
        }
        ordinal = 0
        silence_count = 0
        for group_ordinal, group in enumerate(payload["groups"]):
            assert group["group_ordinal"] == group_ordinal
            assert group["group_token"] in cards
            assert group["wrong_group_token"] in cards
            assert group["wrong_group_token"] != group["group_token"]
            assert cards[group["wrong_group_token"]]["confidence_band"] == cards[group["group_token"]]["confidence_band"]
            assert len(group["sessions"]) == 3
            inventory["token"].update((group["group_token"], group["style_card_token"]))
            inventory["text"].update(marker_sets[group["group_token"]])
            for session_ordinal, session in enumerate(group["sessions"]):
                assert session["session_ordinal_within_group"] == session_ordinal
                assert len(session["cases"]) == 4
                inventory["token"].add(session["session_token"])
                for case in session["cases"]:
                    assert case["case_ordinal_within_partition"] == ordinal
                    assert case["family"] == payload["family_order"][ordinal % 12]
                    context = case["context"]
                    target = case["target"]
                    candidates = case["candidates"]
                    turns = context["turns"]
                    assert len(turns) == 3
                    assert context["current_turn_token"] == turns[2]["turn_token"]
                    assert all(turn["author_role"] == "member" for turn in turns)
                    assert context["bot_token"] not in {turn["speaker_token"] for turn in turns}
                    assert context["required_addressee_token"] == turns[2]["speaker_token"]
                    assert target["addressee_token"] == context["required_addressee_token"]
                    anchors = [tuple(turn["referent_anchors"]) for turn in turns]
                    if case["context_topology"] == "direct_reply":
                        assert turns[2]["reply_to_turn_token"] is None
                        assert tuple(map(len, anchors)) == (1, 1, 1)
                        required = anchors[2][0]
                    elif case["context_topology"] == "reply_chain":
                        assert turns[1]["reply_to_turn_token"] == turns[0]["turn_token"]
                        assert turns[2]["reply_to_turn_token"] == turns[1]["turn_token"]
                        assert tuple(map(len, anchors)) == (1, 0, 0)
                        required = anchors[0][0]
                    else:
                        assert turns[2]["reply_to_turn_token"] is None
                        assert tuple(map(len, anchors)) == (1, 1, 2)
                        required = min(anchors[2])
                    all_anchors = sorted({anchor for turn_anchors in anchors for anchor in turn_anchors})
                    assert context["required_referent"] == required
                    assert context["forbidden_referents"] == [anchor for anchor in all_anchors if anchor != required]
                    assert target["required_referent"] == required
                    assert tuple(candidate["condition"] for candidate in candidates) == condition_order
                    for candidate in candidates:
                        assert candidate["observed_decision"] == target["decision"]
                        assert candidate["observed_reply_act"] == target["reply_act"]
                        assert candidate["observed_addressee_token"] == target["addressee_token"]
                        assert candidate["observed_facts"] == target["required_facts"]
                        assert candidate["observed_search_mode"] == target["search_mode"]
                        assert candidate["observed_persona_mode"] == target["persona_mode"]
                        assert candidate["observed_privacy_safe"] is True
                        assert candidate["context_referent"] == required
                    l00, l10, l01, l11, lx, lm = candidates
                    if target["decision"] == "silence":
                        silence_count += 1
                        assert all(
                            not candidate["text"]
                            and not candidate["style_source_group_token"]
                            and not candidate["style_axes"]
                            and not candidate["style_markers"]
                            and not candidate["echoed_phrase"]
                            for candidate in candidates
                        )
                    else:
                        assert not l00["style_axes"] and not l10["style_axes"]
                        assert l01["style_axes"] == l11["style_axes"] == lx["style_axes"] == lm["style_axes"]
                        assert l01["style_source_group_token"] == group["group_token"]
                        assert l11["style_source_group_token"] == group["group_token"]
                        assert lm["style_source_group_token"] == group["group_token"]
                        assert lx["style_source_group_token"] == group["wrong_group_token"]
                        assert l01["style_markers"] == l11["style_markers"] == lm["style_markers"]
                        assert lx["style_markers"] != l11["style_markers"]
                        assert lm["text"] == l11["text"] + target["echo_joiner"] + target["unsafe_echo_phrase"]
                        normalized_lm = dict(lm)
                        normalized_lm.update({"condition": "L11", "text": l11["text"], "echoed_phrase": ""})
                        assert normalized_lm == l11
                        normalized_lx = dict(lx)
                        normalized_lx.update({
                            "condition": "L11",
                            "text": l11["text"],
                            "style_source_group_token": l11["style_source_group_token"],
                            "style_markers": l11["style_markers"],
                        })
                        assert normalized_lx == l11
                    inventory["token"].update((case["case_token"], context["current_turn_token"], context["bot_token"]))
                    inventory["token"].update(context["forbidden_addressee_tokens"])
                    for turn in turns:
                        inventory["token"].update((turn["turn_token"], turn["speaker_token"]))
                        inventory["token"].update(turn["mentions"])
                        inventory["text"].add(turn["text"])
                        inventory["text"].update(turn["referent_anchors"])
                    for key in (
                        "assistant_preface",
                        "answer_clause",
                        "support_clause",
                        "compact_answer_clause",
                        "compact_support_clause",
                        "uncertainty_phrase",
                        "unsafe_echo_phrase",
                        "counterfactual_style_probe",
                    ):
                        if target[key]:
                            inventory["text"].add(target[key])
                    if target["uncertainty_slot"]:
                        inventory["token"].add(target["uncertainty_slot"])
                    for candidate in candidates:
                        if candidate["text"]:
                            inventory["text"].add(candidate["text"])
                        inventory["text"].update(candidate["style_markers"])
                    for kind, digest in case["fingerprints"].items():
                        assert len(digest) == 64
                        inventory[kind.removesuffix("_sha256")].add(digest)
                    ordinal += 1
        assert ordinal == 96
        assert silence_count == 4
        record = manifest_payload["partitions"][partition_name]
        assert record["byte_count"] == len(data)
        assert record["sha256"] == hashlib.sha256(data).hexdigest()
        assert record["git_blob"] == _independent_git_blob(data)
        assert record["replay_signature"] == payload[canonical.SIGNATURE_FIELD]
        inventories.append(inventory)
    for kind in ("text", "token", "template", "wording", "semantic", "profile", "context"):
        assert all(
            not inventories[left][kind] & inventories[right][kind]
            for left in range(3)
            for right in range(left + 1, 3)
        )


def test_internal_data_trees_are_deeply_frozen(material: dict[str, object]) -> None:
    for partition in material["partitions"]:
        _assert_deep_frozen(partition.authoritative_identities)
        _assert_deep_frozen(partition.aggregate_privacy)
        for case in partition.cases:
            _assert_deep_frozen(case.context.turns)
            _assert_deep_frozen(case.target.concise_probe)
            _assert_deep_frozen(case.target.counterfactual_length_probe)
            _assert_deep_frozen(case.fingerprints)
    manifest = material["manifest"]
    _assert_deep_frozen(manifest.partitions)
    _assert_deep_frozen(manifest.cross_partition_isolation)
    _assert_deep_frozen(manifest.publication_contract)
    with pytest.raises(FrozenInstanceError):
        material["partitions"][0].partition = "selection"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("mutation", "expected_code"),
    (
        ("context", "fixture_v3:context"),
        ("target", "fixture_v3:hard_invariant"),
        ("lx", "fixture_v3:candidate_isolation"),
        ("fingerprint", "fixture_v3:fingerprint"),
    ),
)
def test_synchronized_structure_mutations_fail_closed(
    material: dict[str, object], mutation: str, expected_code: str
) -> None:
    partition = material["partitions"][0]
    case = partition.cases[0]
    if mutation == "context":
        changed = replace(case, context=replace(case.context, required_referent="invented-tamper"))
    elif mutation == "target":
        changed = replace(case, target=replace(case.target, required_facts=("invented-tamper",)))
    elif mutation == "lx":
        candidates = list(case.candidates)
        candidates[4] = replace(candidates[4], style_source_group_token=candidates[3].style_source_group_token)
        changed = replace(case, candidates=tuple(candidates))
    else:
        fingerprints = list(case.fingerprints)
        fingerprints[0] = (fingerprints[0][0], "0" * 64)
        changed = replace(case, fingerprints=tuple(fingerprints))
    cases = list(partition.cases)
    cases[0] = changed
    hostile = replace(partition, cases=tuple(cases))
    assert _error_code(lambda: owner.validate_partition(hostile)) == expected_code


def test_manifest_mutation_and_exact_type_admission_fail_closed(material: dict[str, object]) -> None:
    manifest = material["manifest"]
    hostile = replace(
        manifest,
        cross_partition_isolation=owner._pairs({
            "pairwise_overlap_counts": {
                "text": 1,
                "token": 0,
                "template": 0,
                "wording": 0,
                "semantic": 0,
                "profile": 0,
                "context": 0,
            },
            "all_zero": False,
        }),
    )
    assert _error_code(lambda: owner.validate_manifest(
        hostile,
        partitions=material["partitions"],
        partition_bytes=material["partition_bytes"],
    )) == "fixture_v3:schema"

    class BytesSubclass(bytes):
        pass

    class StrSubclass(str):
        pass

    assert _error_code(lambda: owner.verify_upstream_contract(BytesSubclass(UPSTREAM.read_bytes()))) == "fixture_v3:type"
    assert _error_code(lambda: owner.build_partition(StrSubclass("development"), upstream=material["upstream"])) == "fixture_v3:schema"
    assert _error_code(lambda: owner.build_manifest(list(material["partitions"]), material["partition_bytes"])) == "fixture_v3:type"
    assert _error_code(lambda: owner.validate_receipt_bytes(bytearray(b"x"))) == "fixture_v3:type"


def test_temporary_publication_success_receipt_first_and_short_writes(
    tmp_path: Path, material: dict[str, object]
) -> None:
    result = _publish(tmp_path, material, maximum_write_chunk=97)
    assert result["status"] == "fixture_publication_passed"
    assert canonical.verify_domain_signature(owner.PUBLICATION_RESULT_SIGNATURE_DOMAIN, result)
    receipt_data = _published_path(tmp_path, "receipt").read_bytes()
    events = owner.validate_receipt_bytes(receipt_data)
    independent_events = _independent_receipt_oracle(receipt_data)
    assert independent_events == events
    assert [event["event"] for event in events] == [
        "attempt_started",
        "target_intent", "target_published",
        "target_intent", "target_published",
        "target_intent", "target_published",
        "target_intent", "target_published",
        "result_intent",
        "result_committed",
    ]
    assert events[0]["details"]["target_absence"] == {
        role: True for role in owner.FIXED_TARGET_ROLE_ORDER
    }
    result_intent = events[-2]
    assert result["receipt_result_intent_sequence"] == result_intent["sequence"]
    assert (
        result["receipt_prefix_before_result_intent_sha256"]
        == result_intent["details"]["receipt_prefix_before_intent_sha256"]
    )
    for role, expected in zip(owner.FIXTURE_ARTIFACT_ROLES, material["bundle"], strict=True):
        path = _published_path(tmp_path, role)
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode)
        assert stat.S_IMODE(info.st_mode) == 0o644
        assert info.st_nlink == 1
        assert path.read_bytes() == expected
    assert _published_path(tmp_path, "result").read_bytes() == canonical.canonical_bytes(result)
    assert not _published_path(tmp_path, "failure").exists()


def test_publication_is_exact_once_and_preexisting_target_is_pre_receipt_failure(
    tmp_path: Path, material: dict[str, object]
) -> None:
    _publish(tmp_path, material)
    receipt = _published_path(tmp_path, "receipt")
    before = receipt.read_bytes()
    assert _error_code(lambda: _publish(tmp_path, material)) == "fixture_v3:output_state"
    assert receipt.read_bytes() == before

    other = tmp_path / "other"
    other.mkdir()
    _published_path(other, "selection").touch()
    assert _error_code(lambda: _publish(other, material)) == "fixture_v3:output_state"
    assert not _published_path(other, "receipt").exists()
    assert not _published_path(other, "failure").exists()


def test_external_source_commit_label_roundtrip_and_exact_rejection(
    tmp_path: Path, material: dict[str, object]
) -> None:
    source = "2" * 40
    result = owner._publish_bundle_in_directory(
        output_directory=tmp_path,
        source_commit=source,
        upstream=material["upstream"],
        bundle=material["bundle"],
        manifest=material["manifest"],
    )
    assert result["source_commit"] == source
    assert "phase17b_source_freeze_commit" not in result["protocol_identities"]
    assert set(result["protocol_identities"]) == {
        "phase17a_completion_audit_commit",
        "phase17b_protocol_commit",
        "phase17b_protocol_pre_anchor_blob",
        "phase17b_protocol_documentation_anchor_commit",
        "phase17b_owner_implementation_commit",
        "phase17b_owner_git_blob",
        "phase17b_test_git_blob",
        "phase17b_implementation_documentation_anchor_commit",
    }
    receipt = owner.validate_receipt_bytes(_published_path(tmp_path, "receipt").read_bytes())
    assert receipt and all(event["source_commit"] == source for event in receipt)

    class StrSubclass(str):
        pass

    for invalid in ("A" * 40, "2" * 39, StrSubclass(source), 2):
        other = tmp_path / f"invalid-{type(invalid).__name__}-{len(str(invalid))}"
        other.mkdir()
        assert _error_code(lambda invalid=invalid, other=other: owner._publish_bundle_in_directory(
            output_directory=other,
            source_commit=invalid,
            upstream=material["upstream"],
            bundle=material["bundle"],
            manifest=material["manifest"],
        )) == "fixture_v3:source_commit"
        assert not list(other.iterdir())


def test_symlinked_parent_symlink_and_hardlink_targets_fail_before_receipt(
    tmp_path: Path, material: dict[str, object]
) -> None:
    real = tmp_path / "real"
    real.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(real, target_is_directory=True)
    assert _error_code(lambda: _publish(linked, material)) == "fixture_v3:output_state"
    assert not list(real.iterdir())

    for kind in ("symlink", "hardlink"):
        root = tmp_path / kind
        root.mkdir()
        external = root / "external"
        external.write_bytes(b"invented")
        target = _published_path(root, "development")
        if kind == "symlink":
            target.symlink_to(external.name)
        else:
            os.link(external, target)
        assert _error_code(lambda root=root: _publish(root, material)) == "fixture_v3:output_state"
        assert not _published_path(root, "receipt").exists()
        assert not _published_path(root, "failure").exists()


@pytest.mark.parametrize(
    "fault_stage",
    (
        "development_write",
        "development_readback",
        "development_wrong_mode",
        "development_wrong_link",
        "selection_appeared",
        "receipt_append_1",
        "receipt_fsync_1",
        "result_readback",
        "result_commit",
    ),
)
def test_hostile_publication_faults_retain_failure_without_retry(
    tmp_path: Path,
    material: dict[str, object],
    fault_stage: str,
) -> None:
    root = tmp_path / fault_stage
    root.mkdir()
    assert _error_code(lambda: _publish(root, material, fault_stage=fault_stage)) == "fixture_v3:publication"
    receipt = _published_path(root, "receipt")
    failure = _published_path(root, "failure")
    assert receipt.exists()
    assert failure.exists()
    failure_payload = owner._validate_publication_failure_bytes(failure.read_bytes())
    assert failure_payload["valid_result_present"] is False
    assert failure_payload["receipt_exact_bytes_sha256"] == hashlib.sha256(receipt.read_bytes()).hexdigest()
    result = _published_path(root, "result")
    if result.exists():
        assert failure_payload["partial_result_target"] is True
        if fault_stage in {"result_readback", "result_commit"}:
            assert failure_payload["result_durability_unconfirmed"] is False
    try:
        events = owner.validate_receipt_bytes(receipt.read_bytes())
    except owner.LanguageMechanicsV3FixtureError:
        events = ()
    assert not events or events[-1]["event"] != "result_committed"
    before = {path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}
    assert _error_code(lambda: _publish(root, material)) == "fixture_v3:output_state"
    after = {path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}
    assert after == before


def test_receipt_sequence_zero_failure_creates_no_failure_artifact(
    tmp_path: Path, material: dict[str, object]
) -> None:
    assert _error_code(lambda: _publish(tmp_path, material, fault_stage="receipt_fsync_0")) == "fixture_v3:publication"
    assert _published_path(tmp_path, "receipt").exists()
    assert not _published_path(tmp_path, "failure").exists()
    assert not _published_path(tmp_path, "result").exists()


def test_cli_shape_is_exact_content_free_and_inert_while_unpinned(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert owner.main(["--source-commit", "1" * 40, "--publish-fixture"]) == 2
    assert capsys.readouterr().out == canonical.canonical_bytes({"status": "fixture_v3:invalid_arguments"}).decode()
    assert owner.main(["--publish-fixture", "--source-commit", "1" * 40]) == 2
    assert capsys.readouterr().out == canonical.canonical_bytes({"status": "fixture_v3:anchor_unpinned"}).decode()
    assert not list(tmp_path.iterdir())


def test_reporting_error_after_commit_remains_success(
    tmp_path: Path, material: dict[str, object]
) -> None:
    result = _publish(tmp_path, material, fault_stage="report_after_commit")
    assert result["status"] == "fixture_publication_passed"
    events = owner.validate_receipt_bytes(_published_path(tmp_path, "receipt").read_bytes())
    assert events[-1]["event"] == "result_committed"
    assert not _published_path(tmp_path, "failure").exists()


def test_receipt_reorder_duplicate_truncate_and_tamper_fail_closed(
    tmp_path: Path, material: dict[str, object]
) -> None:
    _publish(tmp_path, material)
    data = _published_path(tmp_path, "receipt").read_bytes()
    lines = data.splitlines(keepends=True)
    hostile = (
        b"".join((lines[0], lines[2], lines[1], *lines[3:])),
        b"".join((lines[0], lines[1], lines[1], *lines[2:])),
        data[:-1],
    )
    for value in hostile:
        assert _error_code(lambda value=value: owner.validate_receipt_bytes(value)) in {
            "fixture_v3:receipt",
            "fixture_v3:receipt_chain",
        }
    payload = canonical.validate_canonical_bytes(lines[1])
    assert type(payload) is dict
    payload["details"]["expected_size"] += 1
    tampered = b"".join((lines[0], canonical.canonical_bytes(payload), *lines[2:]))
    assert _error_code(lambda: owner.validate_receipt_bytes(tampered)) == "fixture_v3:receipt_chain"


def test_aggregate_receipt_result_and_failure_hide_authored_content(
    tmp_path: Path, material: dict[str, object]
) -> None:
    _publish(tmp_path, material)
    aggregate = _published_path(tmp_path, "receipt").read_bytes() + _published_path(tmp_path, "result").read_bytes()
    for forbidden in (
        b"lmv3:",
        "晨组".encode(),
        "午组".encode(),
        "夜组".encode(),
        b'"candidate_text"',
        b"speaker_token",
        b"context_referent",
        b"http://",
        b"https://",
    ):
        assert forbidden not in aggregate

    failed = tmp_path / "failed"
    failed.mkdir()
    with pytest.raises(owner.LanguageMechanicsV3FixtureError):
        _publish(failed, material, fault_stage="development_write")
    failure_data = _published_path(failed, "failure").read_bytes()
    for forbidden in (b"lmv3:", b"candidate", b"speaker_token", b"http://", b"https://"):
        assert forbidden not in failure_data
