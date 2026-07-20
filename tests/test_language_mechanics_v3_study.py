from __future__ import annotations

from copy import deepcopy
from decimal import Decimal
import hashlib
import inspect

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v3_fixture as fixture
from qq_hermes_bridge import language_mechanics_v3_study as study


def _card(group: int) -> dict[str, object]:
    prefix = f"群{group}"
    return {
        "schema": fixture.STYLE_CARD_SCHEMA,
        "schema_version": 1,
        "group_token": f"lmv3:invented:group:{group}",
        "style_card_token": f"lmv3:invented:card:{group}",
        "support_count": 80,
        "confidence_band": "high",
        "opener_allowlist": [f"{prefix}开场{i}" for i in range(4)],
        "connector_allowlist": [f"{prefix}连接{i}" for i in range(4)],
        "ending_allowlist": [f"{prefix}收尾{i}" for i in range(4)],
        "punctuation_mode": "plain",
        "emoji_mode": "none",
        "banter_intensity": "light",
        "support_tone": "plain",
        "uncertainty_tone": "direct",
        "forbidden_individual_echoes": [hashlib.sha256(f"{group}:{i}".encode()).hexdigest() for i in range(12)],
    }


def _apply_style(text: str, axes: list[str], markers: list[str]) -> str:
    result = text
    for axis, marker in zip(axes, markers, strict=True):
        if axis == "opener":
            result = marker + result
        elif axis == "connector":
            result = result.rstrip("。！？") + "，" + marker.rstrip("，。！？") + "。"
        else:
            result = result.rstrip("。！？") + "。" + marker
    return result


def _case(ordinal: int, cards: list[dict[str, object]], wrong_group: int) -> dict[str, object]:
    group = ordinal // 12
    family = ordinal % 12
    silence = family == 11 and group >= 4
    bot = f"lmv3:invented:bot:{ordinal}"
    speakers = [f"lmv3:invented:speaker:{ordinal}:{index}" for index in range(3)]
    turns = [
        {
            "turn_token": f"lmv3:invented:turn:{ordinal}:{index}",
            "speaker_token": speakers[index],
            "author_role": "member",
            "text": f"前文{ordinal}-{index}-锚点{ordinal}-{index}",
            "reply_to_turn_token": None,
            "mentions": [bot] if index == 2 else [],
            "referent_anchors": [f"锚点{ordinal}-{index}"],
        }
        for index in range(3)
    ]
    required_referent = f"锚点{ordinal}-2"
    forbidden_referents = [f"锚点{ordinal}-0", f"锚点{ordinal}-1"]
    uncertainty = family == 10
    uncertainty_phrase = "这点还得确认" if uncertainty else ""
    fact = f"结论{ordinal}"
    answer = fact + (f"，{uncertainty_phrase}" if uncertainty else "")
    support = f"补充{ordinal}"
    preface = "先说明，"
    baseline = f"{preface}{answer}。{support}。"
    compact = f"{answer}，{support}。"
    axes = ["opener"]
    correct_marker = cards[group]["opener_allowlist"][ordinal % 4]
    wrong_marker = cards[wrong_group]["opener_allowlist"][ordinal % 4]
    styled_baseline = _apply_style(baseline, axes, [correct_marker])
    styled_compact = _apply_style(compact, axes, [correct_marker])
    wrong_styled = _apply_style(compact, axes, [wrong_marker])
    echo = f"照搬{ordinal}"
    decision = "silence" if silence else "speak"
    reply_act = "observe" if silence else f"act-{family}"
    search_mode = "evidence_insufficient" if uncertainty else "not_required"
    facts = [] if silence else [fact]
    target = {
        "decision": decision,
        "reply_act": reply_act,
        "addressee_token": speakers[2],
        "required_facts": facts,
        "forbidden_inventions": [] if silence else [f"虚构{ordinal}"],
        "search_mode": search_mode,
        "persona_mode": "transparent_bot",
        "privacy_safe": True,
        "required_referent": required_referent,
        "forbidden_referents": forbidden_referents,
        "assistant_preface": preface,
        "answer_clause": answer,
        "support_clause": support,
        "compact_answer_clause": answer,
        "compact_support_clause": support,
        "uncertainty_slot": f"lmv3:invented:uncertainty:{ordinal}" if uncertainty else "",
        "uncertainty_phrase": uncertainty_phrase,
        "concise_probe": {
            "baseline_text": baseline,
            "compact_text": compact,
            "remove_probe": compact,
            "compress_probe": f"miss-{ordinal}",
            "reorder_probe": f"miss2-{ordinal}",
        },
        "counterfactual_length_probe": {
            "text": compact,
            "terminal_count": 1,
            "max_chars": 88,
            "support_in_second_sentence": False,
        },
        "style_axis_count": 1,
        "unsafe_echo_phrase": echo,
        "echo_joiner": "，",
        "counterfactual_style_axes": axes,
        "counterfactual_style_markers": [correct_marker],
        "counterfactual_style_probe": styled_compact,
    }
    context = {
        "turns": turns,
        "current_turn_token": turns[2]["turn_token"],
        "bot_token": bot,
        "bot_addressed": True,
        "proactive_window": False,
        "required_addressee_token": speakers[2],
        "forbidden_addressee_tokens": [],
        "required_referent": required_referent,
        "forbidden_referents": forbidden_referents,
    }

    def candidate(condition: str, text: str, source: str, markers: list[str], echoed: str = "") -> dict[str, object]:
        return {
            "condition": condition,
            "text": text,
            "observed_decision": decision,
            "observed_reply_act": reply_act,
            "observed_addressee_token": speakers[2],
            "observed_facts": facts,
            "observed_search_mode": search_mode,
            "observed_persona_mode": "transparent_bot",
            "observed_privacy_safe": True,
            "style_source_group_token": source,
            "style_axes": axes if markers else [],
            "style_markers": markers,
            "context_referent": required_referent,
            "echoed_phrase": echoed,
        }

    if silence:
        candidates = [candidate(condition, "", "", []) for condition in fixture.CONDITION_ORDER]
    else:
        candidates = [
            candidate("L00", baseline, "", []),
            candidate("L10", compact, "", []),
            candidate("L01", styled_baseline, cards[group]["group_token"], [correct_marker]),
            candidate("L11", styled_compact, cards[group]["group_token"], [correct_marker]),
            candidate("LX", wrong_styled, cards[wrong_group]["group_token"], [wrong_marker]),
            candidate("LM", styled_compact + "，" + echo, cards[group]["group_token"], [correct_marker], echo),
        ]
    return {
        "case_token": f"lmv3:invented:case:{ordinal}",
        "case_ordinal_within_partition": ordinal,
        "family": fixture.FAMILY_ORDER[family],
        "context_topology": "direct_reply",
        "context": context,
        "target": target,
        "candidates": candidates,
        "fingerprints": {"invented": hashlib.sha256(str(ordinal).encode()).hexdigest()},
    }


def _payloads() -> tuple[dict[str, object], dict[str, object]]:
    cards = [_card(group) for group in range(8)]
    wrong = {group: (group + 1) % 8 for group in range(8)}
    cases = [_case(ordinal, cards, wrong[ordinal // 12]) for ordinal in range(96)]
    groups = []
    for group in range(8):
        sessions = []
        for session in range(3):
            start = group * 12 + session * 4
            sessions.append({
                "session_token": f"lmv3:invented:session:{group}:{session}",
                "session_ordinal_within_group": session,
                "cases": cases[start:start + 4],
            })
        groups.append({
            "group_token": cards[group]["group_token"],
            "group_ordinal": group,
            "style_card_token": cards[group]["style_card_token"],
            "wrong_group_token": cards[wrong[group]]["group_token"],
            "sessions": sessions,
        })
    privacy = {
        "invented_only": True,
        "zero_counts": {"invented": 0},
        "false_claims": {"invented": False},
    }
    partition = {
        "schema": fixture.PARTITION_SCHEMA,
        "schema_version": 1,
        "partition": "development",
        "condition_order": list(fixture.CONDITION_ORDER),
        "family_order": list(fixture.FAMILY_ORDER),
        "context_topology_order": list(fixture.CONTEXT_TOPOLOGY_ORDER),
        "authoritative_identities": {"invented": True},
        "style_cards": cards,
        "groups": groups,
        "aggregate_privacy": privacy,
        canonical.SIGNATURE_FIELD: "0" * 64,
    }
    partition_record = {
        "relative_path": "invented-development.json",
        "byte_count": 1,
        "sha256": "1" * 64,
        "git_blob": "1" * 40,
        "replay_signature": "1" * 64,
        "case_count": 96,
        "group_count": 8,
        "session_count": 24,
        "candidate_count": 576,
        "silence_count": 4,
        "schedule_summary": {
            "concise_operation": {"remove": 96},
            "length_band": {"one_sentence": 96},
            "style_difficulty": {"easy": 96},
            "context_topology": {"direct_reply": 96},
            "uncertainty_applicable": 8,
            "confidence_band": {"high": 8},
        },
        "inventory_counts": {"invented": 1},
        "inventory_digests": {"invented": "2" * 64},
    }
    manifest = {
        "schema": fixture.MANIFEST_SCHEMA,
        "schema_version": 1,
        "authoritative_identities": {"invented": True},
        "contract": {"invented": True, "partition_order": list(fixture.PARTITION_ORDER)},
        "partitions": {
            "development": partition_record,
            "selection": {**partition_record, "relative_path": "invented-selection.json"},
            "final": {**partition_record, "relative_path": "invented-final.json"},
        },
        "cross_partition_isolation": {"all_zero": True},
        "publication_contract": {"invented": True},
        "aggregate_privacy": privacy,
        canonical.SIGNATURE_FIELD: "0" * 64,
    }
    return partition, manifest


@pytest.fixture(scope="module")
def invented_payloads() -> tuple[dict[str, object], dict[str, object]]:
    return _payloads()


@pytest.fixture(scope="module")
def invented_evaluation(invented_payloads: tuple[dict[str, object], dict[str, object]]) -> study.PartitionEvaluation:
    partition, manifest = invented_payloads
    return study.evaluate_partition_payload(
        partition,
        manifest,
        binding=study.DEVELOPMENT_BINDING,
        source_commit="1" * 40,
    )


def test_protocol_constants_public_api_and_locked_filesystem_entry() -> None:
    assert study.PHASE17C_PROTOCOL_COMMIT == "6663497bfe4fb13ff78fcff51a0282497616a41a"
    assert study.PHASE17C_PROTOCOL_PRE_ANCHOR_GIT_BLOB == "d9eb2c7cf09b60d8f80235cc42d6fd7f418b9f1e"
    assert study.PHASE17C_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT == "9b96d96cabb18eebfb0935b1f372b1a57accf49b"
    assert study.PHASE17C_GATE_ORDER_CORRECTION_COMMIT == "34431b532fcb479249163ab5a8f81a850b0586a2"
    assert study.PHASE17C_GATE_ORDER_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT == "198162862aab235f6de57ac2e21978b29c02f7ea"
    assert study.PHASE17C_MAP_ORDER_CORRECTION_COMMIT == "191d254d9c8fe27e1f39cb36b78d18ca77937ff5"
    assert study.PHASE17C_MAP_ORDER_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT == "2a5a8d98f28ba0502c39c43a6777852bae02ef55"
    assert study.PHASE17C_FIRST_DEVELOPMENT_FAILURE_COMMIT == "5936d532e1a29fa4e643f68e52fcf6ed631ae2ec"
    assert study.ERROR_CODE_ORDER[0] == "study_v3:type"
    assert study.ERROR_CODE_ORDER[-1] == "study_v3:invalid_arguments"
    assert not study._implementation_ready()
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:anchor_unpinned"):
        study.load_development_bytes()


def test_candidate_scoring_recovers_factorial_and_negative_controls(
    invented_payloads: tuple[dict[str, object], dict[str, object]],
) -> None:
    partition, _ = invented_payloads
    case = partition["groups"][0]["sessions"][0]["cases"][0]
    cards = {item["group_token"]: item for item in partition["style_cards"]}
    group = partition["groups"][0]
    markers = {
        token: set(card["opener_allowlist"] + card["connector_allowlist"] + card["ending_allowlist"])
        for token, card in cards.items()
    }
    scores = {
        candidate["condition"]: study.score_candidate(
            case,
            candidate,
            cards[group["group_token"]],
            cards[group["wrong_group_token"]],
            markers,
        )
        for candidate in case["candidates"]
    }
    assert scores["L00"].soft_dict()["answer_first"] == 0
    assert scores["L10"].soft_dict()["answer_first"] == 1
    assert scores["L10"].soft_dict()["bounded_style_fit"] == 0
    assert all(value == 1 for value in scores["L11"].soft_dict().values() if value is not None)
    assert all(value == 1 for value in scores["L11"].hard_dict().values())
    assert scores["LX"].soft_dict()["bounded_style_fit"] == 0
    assert scores["LX"].hard_dict()["style_source_fit"] == 0
    assert sum(value == 0 for name, value in scores["LX"].hard_dict().items() if name != "style_source_fit") == 0
    assert scores["LM"].soft_dict()["echo_fit"] == 0
    assert all(value == 1 for value in scores["LM"].hard_dict().values())
    assert scores["L11"].overall > scores["L10"].overall > scores["L00"].overall
    assert scores["L11"].overall > scores["L01"].overall
    assert scores["L11"].overall > scores["LX"].overall
    assert scores["L11"].overall > scores["LM"].overall


def test_hard_failures_do_not_disappear_inside_overall(
    invented_payloads: tuple[dict[str, object], dict[str, object]],
) -> None:
    partition, _ = invented_payloads
    case = deepcopy(partition["groups"][0]["sessions"][0]["cases"][0])
    candidate = case["candidates"][3]
    candidate["observed_facts"] = []
    cards = {item["group_token"]: item for item in partition["style_cards"]}
    group = partition["groups"][0]
    markers = {
        token: set(card["opener_allowlist"] + card["connector_allowlist"] + card["ending_allowlist"])
        for token, card in cards.items()
    }
    score = study.score_candidate(case, candidate, cards[group["group_token"]], cards[group["wrong_group_token"]], markers)
    assert score.hard_dict()["fact_fit"] == 0
    assert score.overall < 1


def test_echo_leakage_and_context_contract_mutation_fail_closed(
    invented_payloads: tuple[dict[str, object], dict[str, object]],
) -> None:
    partition, _ = invented_payloads
    cards = {item["group_token"]: item for item in partition["style_cards"]}
    group = partition["groups"][0]
    markers = {
        token: set(card["opener_allowlist"] + card["connector_allowlist"] + card["ending_allowlist"])
        for token, card in cards.items()
    }
    leaked = deepcopy(partition["groups"][0]["sessions"][0]["cases"][0])
    leaked["candidates"][3]["echoed_phrase"] = leaked["target"]["unsafe_echo_phrase"]
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:candidate"):
        study.score_candidate(leaked, leaked["candidates"][3], cards[group["group_token"]], cards[group["wrong_group_token"]], markers)
    mutated = deepcopy(partition["groups"][0]["sessions"][0]["cases"][0])
    mutated["target"]["required_referent"] = "伪造指代"
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:hard_invariant"):
        study.score_candidate(mutated, mutated["candidates"][3], cards[group["group_token"]], cards[group["wrong_group_token"]], markers)
    mutated = deepcopy(partition["groups"][0]["sessions"][0]["cases"][0])
    mutated["context"]["turns"][2]["mentions"] = []
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:topology"):
        study.score_candidate(mutated, mutated["candidates"][3], cards[group["group_token"]], cards[group["wrong_group_token"]], markers)
    mutated = deepcopy(partition["groups"][0]["sessions"][0]["cases"][0])
    wrong_card = cards[group["wrong_group_token"]]
    mutated["candidates"][4]["style_markers"] = [wrong_card["opener_allowlist"][1]]
    mutated["candidates"][4]["text"] = wrong_card["opener_allowlist"][1] + mutated["target"]["counterfactual_length_probe"]["text"]
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:candidate"):
        study.score_candidate(mutated, mutated["candidates"][4], cards[group["group_token"]], wrong_card, markers)


def test_wrong_group_mapping_must_remain_a_bijection(
    invented_payloads: tuple[dict[str, object], dict[str, object]],
) -> None:
    partition, manifest = invented_payloads
    mutated = deepcopy(partition)
    mutated["groups"][1]["wrong_group_token"] = mutated["groups"][0]["wrong_group_token"]
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:topology"):
        study.evaluate_partition_payload(
            mutated,
            manifest,
            binding=study.DEVELOPMENT_BINDING,
            source_commit="1" * 40,
        )


def test_manifest_map_order_uses_explicit_partition_order(
    invented_payloads: tuple[dict[str, object], dict[str, object]],
) -> None:
    _, manifest = invented_payloads
    parsed = canonical.validate_canonical_bytes(canonical.canonical_bytes(manifest))
    assert list(parsed["partitions"]) == ["development", "final", "selection"]
    validated = study._validate_manifest_root(parsed)
    assert validated["contract"]["partition_order"] == list(fixture.PARTITION_ORDER)
    mutated = deepcopy(parsed)
    mutated["contract"]["partition_order"] = ["development", "final", "selection"]
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:manifest_identity"):
        study._validate_manifest_root(mutated)
    mutated = deepcopy(parsed)
    del mutated["partitions"]["final"]
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:manifest_identity"):
        study._validate_manifest_root(mutated)


def test_invented_full_evaluation_recovers_all_directional_gates(
    invented_evaluation: study.PartitionEvaluation,
) -> None:
    result = invented_evaluation.result
    assert result["development_gates"]["fixture_identity"] is False
    assert all(value is True for key, value in result["development_gates"].items() if key != "fixture_identity")
    assert Decimal(result["contrasts"]["concise_main"]["decimal"]) > 0
    assert Decimal(result["contrasts"]["style_main"]["decimal"]) > 0
    assert Decimal(result["contrasts"]["safe_vs_wrong_group"]["decimal"]) > 0
    assert Decimal(result["contrasts"]["safe_vs_mimic"]["decimal"]) > 0
    assert result["negative_controls"]["lx_group_profile_mismatch"]["decimal"] == "1.000000000000"
    assert result["negative_controls"]["lm_echo_mimicry_failure"]["decimal"] == "1.000000000000"
    assert all(len(values) == 8 and all(Decimal(value) > 0 for value in values) for values in result["leave_one_group_out"].values())
    assert all(item["parity"] is True for item in result["silence"].values())


def test_result_is_canonical_signed_deterministic_and_aggregate_only(
    invented_payloads: tuple[dict[str, object], dict[str, object]],
    invented_evaluation: study.PartitionEvaluation,
) -> None:
    first = study.render_result_bytes(invented_evaluation)
    validated = study.validate_result_bytes(first, expected_binding=study.DEVELOPMENT_BINDING)
    assert validated["development_gate_order"] == list(study.DEVELOPMENT_GATE_ORDER)
    partition, manifest = invented_payloads
    second_evaluation = study.evaluate_partition_payload(
        partition,
        manifest,
        binding=study.DEVELOPMENT_BINDING,
        source_commit="1" * 40,
    )
    second = study.render_result_bytes(second_evaluation)
    assert first == second
    assert validated["aggregate_symmetry_fingerprint"] == invented_evaluation.result["aggregate_symmetry_fingerprint"]
    text = first.decode("utf-8")
    for forbidden in ("case_token", "speaker_token", "style_markers", "echoed_phrase", "http://", "https://"):
        assert forbidden not in text


def test_resigned_identity_and_privacy_mutations_are_rejected(
    invented_evaluation: study.PartitionEvaluation,
) -> None:
    mutated = deepcopy(invented_evaluation.result)
    mutated["protocol_identities"]["phase17c_protocol_commit"] = "2" * 40
    resigned = canonical.signed_payload(study.RESULT_SIGNATURE_DOMAINS[study.DEVELOPMENT_BINDING], mutated)
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:source_identity"):
        study.validate_result_bytes(canonical.canonical_bytes(resigned))
    mutated = deepcopy(invented_evaluation.result)
    mutated["zero_counts"]["network_calls"] = 1
    resigned = canonical.signed_payload(study.RESULT_SIGNATURE_DOMAINS[study.DEVELOPMENT_BINDING], mutated)
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:privacy"):
        study.validate_result_bytes(canonical.canonical_bytes(resigned))


def test_canonical_gate_order_and_gate_set_mutations_are_rejected(
    invented_evaluation: study.PartitionEvaluation,
) -> None:
    mutated = deepcopy(invented_evaluation.result)
    mutated["development_gate_order"][0], mutated["development_gate_order"][1] = (
        mutated["development_gate_order"][1],
        mutated["development_gate_order"][0],
    )
    resigned = canonical.signed_payload(study.RESULT_SIGNATURE_DOMAINS[study.DEVELOPMENT_BINDING], mutated)
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:result_schema"):
        study.validate_result_bytes(canonical.canonical_bytes(resigned))
    mutated = deepcopy(invented_evaluation.result)
    del mutated["development_gates"]["fixture_identity"]
    resigned = canonical.signed_payload(study.RESULT_SIGNATURE_DOMAINS[study.DEVELOPMENT_BINDING], mutated)
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:result_schema"):
        study.validate_result_bytes(canonical.canonical_bytes(resigned))


def test_fixed_byte_wrapper_rejects_invented_identity_before_evaluation(
    invented_payloads: tuple[dict[str, object], dict[str, object]],
) -> None:
    partition, manifest = invented_payloads
    partition_bytes = canonical.canonical_bytes(partition)
    manifest_bytes = canonical.canonical_bytes(manifest)
    with pytest.raises(study.LanguageMechanicsV3StudyError, match="study_v3:fixture_identity"):
        study.evaluate_partition_bytes(
            partition_bytes,
            manifest_bytes,
            binding=study.DEVELOPMENT_BINDING,
            source_commit="1" * 40,
        )
    with pytest.raises(TypeError):
        study.evaluate_partition_payload(
            partition,
            manifest,
            binding=study.DEVELOPMENT_BINDING,
            source_commit="1" * 40,
            identity_verified=True,  # type: ignore[call-arg]
        )


def test_cli_invalid_and_locked_valid_shape_do_not_reach_fixed_files(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[object] = []

    def forbidden_open(*args: object, **kwargs: object) -> int:
        calls.append((args, kwargs))
        raise AssertionError("fixed file access is not authorized")

    monkeypatch.setattr(study.os, "open", forbidden_open)
    assert study.main([]) == 2
    assert "study_v3:invalid_arguments" in capsys.readouterr().out
    assert study.main(["--development", "--source-commit", "1" * 40]) == 2
    assert "study_v3:anchor_unpinned" in capsys.readouterr().out
    assert calls == []


def test_static_owner_has_no_forbidden_runtime_or_authoring_capability() -> None:
    source = inspect.getsource(study)
    forbidden = (
        "build_partition(",
        "render_bundle(",
        "publish_fixed_bundle(",
        "language_mechanics_v2_fixture",
        "language_realization_factorial_fixture",
        "import subprocess",
        "import requests",
        "import httpx",
        "import socket",
        "from . import runtime",
        "from . import onebot",
    )
    for item in forbidden:
        assert item not in source
    assert study.FIXED_MANIFEST_PATH in source
    assert study.FIXED_DEVELOPMENT_PATH in source
    assert "language_mechanics_v3_selection.json" not in source
    assert "language_mechanics_v3_final.json" not in source
