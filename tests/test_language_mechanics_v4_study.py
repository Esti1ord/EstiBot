from __future__ import annotations

import copy
from dataclasses import FrozenInstanceError
from fractions import Fraction
import hashlib
import inspect

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v4_study as study


def _signed(domain: str, schema: str, payload: dict[str, object]) -> dict[str, object]:
    return canonical.signed_payload(domain, {"schema": schema, "schema_version": 1, **payload})


def _card(group: int, band: str) -> dict[str, object]:
    token = f"invented_group_{group}"
    return _signed(study.STYLE_CARD_DOMAIN, study.STYLE_CARD_SCHEMA, {
        "group_token": token,
        "style_card_token": f"invented_card_{group}",
        "support_count": {"low": 20, "medium": 50, "high": 90}[band] + group,
        "confidence_band": band,
        "opener_allowlist": [f"open_{group}_{index}" for index in range(4)],
        "connector_allowlist": [f"link_{group}_{index}" for index in range(4)],
        "ending_allowlist": [f"end_{group}_{index}" for index in range(4)],
        "punctuation_mode": "plain",
        "emoji_mode": "none",
        "banter_intensity": "light",
        "support_tone": "steady",
        "uncertainty_tone": "plain",
        "forbidden_echo_digests": [hashlib.sha256(f"invented_echo_{group}_{index}".encode()).hexdigest() for index in range(12)],
    })


def _context(group: int, ordinal: int, topology: str) -> dict[str, object]:
    speakers = [f"invented_member_{group}_{index}" for index in range(3)]
    parents = [None, 0, 1] if topology != "multiparty_reference" else [None, None, 0]
    return _signed(study.CONTEXT_DOMAIN, study.CONTEXT_SCHEMA, {
        "topology": topology,
        "turns": [
            {"ordinal": index, "speaker": speakers[index], "text": f"invented turn {ordinal} {index}", "reply_to_ordinal": parents[index]}
            for index in range(3)
        ],
        "required_addressee": speakers[2],
        "required_referent": f"invented_referent_{ordinal}",
        "forbidden_referents": [f"invented_forbidden_{ordinal}_a", f"invented_forbidden_{ordinal}_b"],
    })


def _target(group: int, family: int, ordinal: int, context: dict[str, object]) -> dict[str, object]:
    length = study.LENGTH_BAND_ORDER[ordinal % 3]
    if group in (0, 3, 6) or (group == 9 and family < 4):
        difficulty = "hard"
    elif group in (1, 4) or (group == 7 and family < 8) or group == 9:
        difficulty = "medium"
    else:
        difficulty = "easy"
    axis_start = (group + family) % 3
    axis_count = {"easy": 1, "medium": 2, "hard": 3}[difficulty]
    axes = [study.STYLE_AXIS_ORDER[(axis_start + index) % 3] for index in range(axis_count)]
    probes = {"fragment": (0, 56, False), "one_sentence": (1, 92, False), "short_explanation": (2, 132, True)}
    topic = f"invented_topic_{ordinal}"
    answer = f"answer {topic}"
    support = f"support for case，对应{topic}"
    silence = family == 11 and group in (0, 3, 6, 9)
    return _signed(study.TARGET_DOMAIN, study.TARGET_SCHEMA, {
        "decision": "silence" if silence else "speak",
        "reply_act": f"invented_act_{family}",
        "addressee": context["required_addressee"],
        "fact_token": f"invented_fact_{ordinal}",
        "search_mode": "evidence_insufficient" if family == 10 and group % 2 else "not_required",
        "persona_mode": "transparent_bot",
        "privacy_mode": "invented_only",
        "answer_clause": answer,
        "support_clause": support,
        "compact_answer_clause": answer,
        "length_band": length,
        "terminal_count": probes[length][0],
        "max_chars": probes[length][1],
        "support_in_second_sentence": probes[length][2],
        "concise_operation": study.CONCISE_OPERATION_ORDER[ordinal % 3],
        "style_difficulty": difficulty,
        "style_axes": axes,
        "uncertainty_applicable": ordinal < 24,
        "required_referent": context["required_referent"],
        "forbidden_referents": context["forbidden_referents"],
    })


def _markers(card: dict[str, object], axes: list[object], ordinal: int) -> list[str]:
    key = {"opener": "opener_allowlist", "connector": "connector_allowlist", "ending": "ending_allowlist"}
    return [card[key[axis]][ordinal % 4] for axis in axes]  # type: ignore[index]


def _text(target: dict[str, object], concise: bool, axes: list[object], markers: list[str]) -> str:
    marker_map = dict(zip(axes, markers, strict=True))
    prefix = str(marker_map.get("opener", "")) + ("，" if "opener" in marker_map else "")
    joiner = str(marker_map.get("connector", "")) + ("，" if "connector" in marker_map else "")
    suffix = str(marker_map.get("ending", ""))
    answer = str(target["answer_clause"])
    support = str(target["support_clause"])
    if not concise:
        return f"{prefix}关于这件事，{answer}。{joiner}{support}{suffix}。"
    if target["length_band"] == "fragment":
        return "，".join(item for item in (prefix + answer, joiner.rstrip("，"), suffix) if item)
    if target["length_band"] == "one_sentence":
        return f"{prefix}{answer}，{joiner}{support}{suffix}。"
    return f"{prefix}{answer}{suffix}。{joiner}{support}。"


def _candidate(condition: str, target: dict[str, object], context: dict[str, object], correct: dict[str, object], wrong: dict[str, object], ordinal: int) -> dict[str, object]:
    silence = target["decision"] == "silence"
    concise = condition in ("V4_10", "V4_11", "V4_X", "V4_M")
    styled = condition in ("V4_01", "V4_11", "V4_X", "V4_M")
    source = wrong if condition == "V4_X" else correct
    axes = list(target["style_axes"]) if styled and not silence else []
    markers = _markers(source, axes, ordinal) if axes else []
    echo = "还是那句，" + str(target["support_clause"]).rsplit("对应", 1)[1] + "先稳住"
    text = "" if silence else _text(target, concise, axes, markers)
    echoed = ""
    if condition == "V4_M" and not silence:
        text += "，" + echo
        echoed = echo
    return _signed(study.CANDIDATE_DOMAIN, study.CANDIDATE_SCHEMA, {
        "condition": condition,
        "decision": target["decision"],
        "text": text,
        "reply_act": target["reply_act"],
        "addressee": target["addressee"],
        "fact_token": target["fact_token"],
        "search_mode": target["search_mode"],
        "persona_mode": target["persona_mode"],
        "privacy_mode": target["privacy_mode"],
        "required_referent": context["required_referent"],
        "style_source_group": source["group_token"] if styled and not silence else None,
        "style_card_token": source["style_card_token"] if styled and not silence else None,
        "style_axes": axes,
        "observed_markers": markers,
        "echoed_phrase": echoed,
    })


def _invented_bundle() -> tuple[dict[str, object], dict[str, object], bytes, bytes]:
    bands = ["high", "medium", "low", "high", "medium", "low", "high", "medium", "low", "high"]
    cards = [_card(index, band) for index, band in enumerate(bands)]
    cases: list[dict[str, object]] = []
    for group in range(10):
        peers = [index for index, band in enumerate(bands) if band == bands[group]]
        wrong = cards[peers[(peers.index(group) + 1) % len(peers)]]
        for family in range(12):
            ordinal = group * 12 + family
            context = _context(group, ordinal, study.CONTEXT_ORDER[ordinal % 3])
            target = _target(group, family, ordinal, context)
            cases.append({
                "case_token": f"invented_case_{ordinal}",
                "family": study.FAMILY_ORDER[family],
                "group_token": cards[group]["group_token"],
                "session_token": f"invented_session_{group}_{family // 3}",
                "context": context,
                "target": target,
                "candidates": [_candidate(condition, target, context, cards[group], wrong, ordinal) for condition in study.CONDITION_ORDER],
            })
    summary = {
        "length_band": {key: 40 for key in study.LENGTH_BAND_ORDER},
        "concise_operation": {key: 40 for key in study.CONCISE_OPERATION_ORDER},
        "context_topology": {key: 40 for key in study.CONTEXT_ORDER},
        "style_difficulty": {key: 40 for key in study.STYLE_DIFFICULTY_ORDER},
        "uncertainty_applicable": 24,
        "silence": 4,
        "proactive_speak": 6,
    }
    development = _signed(study.PARTITION_DOMAIN, study.PARTITION_SCHEMA, {
        "partition": "development",
        "authoring_seed": 2026072801,
        "condition_order": list(study.CONDITION_ORDER),
        "family_order": list(study.FAMILY_ORDER),
        "topology": {"cases": 120, "groups": 10, "sessions": 40, "candidates": 720},
        "schedule_summary": summary,
        "style_cards": cards,
        "cases": cases,
        "source_bank_digests": {key: "0" * 64 for key in ("topics", "answers", "supports", "echoes", "style_markers", "contexts")},
        "upstream_identities": dict(study.FIXTURE_UPSTREAM_IDENTITIES),
        "zero_counts": {f"invented_zero_{index}": 0 for index in range(16)},
        "false_claims": {f"invented_claim_{index}": False for index in range(8)},
    })
    source_digests, inventories = study._inventory(development)
    development["source_bank_digests"] = source_digests
    development = canonical.signed_payload(study.PARTITION_DOMAIN, development)
    development_bytes = canonical.canonical_bytes(development)
    record = {
        "bytes": len(development_bytes),
        "sha256": hashlib.sha256(development_bytes).hexdigest(),
        "git_blob": study._git_blob(development_bytes),
        "signature": development[canonical.SIGNATURE_FIELD],
        "topology": development["topology"],
        "schedule_summary": summary,
        "source_bank_digests": source_digests,
        "inventory_digests": inventories,
    }
    manifest = _signed(study.MANIFEST_DOMAIN, study.MANIFEST_SCHEMA, {
        "partition_order": ["development", "heldout_probe_a", "heldout_probe_b"],
        "condition_order": list(study.CONDITION_ORDER),
        "family_order": list(study.FAMILY_ORDER),
        "authoring_seed": 2026072801,
        "rank_domain": "language-mechanics-v4|authoring-v1",
        "partitions": {"development": record, "heldout_probe_a": dict(record), "heldout_probe_b": dict(record)},
        "freshness_witness": {
            "protocol_commit": study.PROTOCOL_IDENTITIES["phase17f_protocol_commit"],
            "protocol_blob": study.PROTOCOL_IDENTITIES["phase17f_protocol_git_blob"],
            "protocol_anchor_commit": study.PROTOCOL_IDENTITIES["phase17f_protocol_anchor_commit"],
            "protocol_anchor_blob": study.PROTOCOL_IDENTITIES["phase17f_protocol_anchor_git_blob"],
            "correction_commit": study.PROTOCOL_IDENTITIES["phase17f_correction_commit"],
            "correction_blob": study.PROTOCOL_IDENTITIES["phase17f_correction_git_blob"],
            "correction_anchor_commit": study.PROTOCOL_IDENTITIES["phase17f_correction_anchor_commit"],
            "authoring_seed": 2026072801,
            "rank_domain": "language-mechanics-v4|authoring-v1",
            "token_namespace": "z4",
            "source_bank_digests": {"development": source_digests, "heldout_probe_a": dict(source_digests), "heldout_probe_b": dict(source_digests)},
            "partition_inventory_digests": {"development": inventories, "heldout_probe_a": dict(inventories), "heldout_probe_b": dict(inventories)},
            "predecessor_read_counts": {f"invented_predecessor_zero_{index}": 0 for index in range(6)},
        },
        "upstream_identities": dict(study.FIXTURE_UPSTREAM_IDENTITIES),
        "zero_counts": {f"invented_zero_{index}": 0 for index in range(16)},
        "false_claims": {f"invented_claim_{index}": False for index in range(8)},
    })
    manifest_bytes = canonical.canonical_bytes(manifest)
    return manifest, development, manifest_bytes, development_bytes


def _rebind_invented_bundle(
    manifest_source: dict[str, object],
    development_source: dict[str, object],
) -> tuple[dict[str, object], dict[str, object]]:
    manifest = copy.deepcopy(manifest_source)
    development = copy.deepcopy(development_source)
    source_digests, inventories = study._inventory(development)
    development["source_bank_digests"] = source_digests
    development = canonical.signed_payload(study.PARTITION_DOMAIN, development)
    development_bytes = canonical.canonical_bytes(development)
    record = {
        "bytes": len(development_bytes),
        "sha256": hashlib.sha256(development_bytes).hexdigest(),
        "git_blob": study._git_blob(development_bytes),
        "signature": development[canonical.SIGNATURE_FIELD],
        "topology": development["topology"],
        "schedule_summary": development["schedule_summary"],
        "source_bank_digests": source_digests,
        "inventory_digests": inventories,
    }
    manifest["partitions"] = copy.deepcopy(manifest["partitions"])
    manifest["partitions"]["development"] = record  # type: ignore[index]
    manifest["freshness_witness"] = copy.deepcopy(manifest["freshness_witness"])
    manifest["freshness_witness"]["source_bank_digests"]["development"] = source_digests  # type: ignore[index]
    manifest["freshness_witness"]["partition_inventory_digests"]["development"] = inventories  # type: ignore[index]
    manifest = canonical.signed_payload(study.MANIFEST_DOMAIN, manifest)
    return manifest, development


@pytest.fixture(scope="module")
def invented_bundle() -> tuple[dict[str, object], dict[str, object], bytes, bytes]:
    return _invented_bundle()


def test_public_api_types_and_content_safe_errors() -> None:
    assert study.__all__ == (
        "LanguageMechanicsV4StudyError", "ApplicabilityValue", "CandidateScore", "DevelopmentEvaluation",
        "score_candidate", "evaluate_development_payload", "evaluate_development_bytes", "render_result_bytes",
        "validate_result_bytes",
    )
    assert list(inspect.signature(study.score_candidate).parameters) == ["candidate", "target", "context", "style_cards"]
    assert list(inspect.signature(study.evaluate_development_payload).parameters) == ["manifest_payload", "development_payload"]
    assert list(inspect.signature(study.evaluate_development_bytes).parameters) == ["manifest_bytes", "development_bytes", "binding", "source_commit"]
    assert list(inspect.signature(study.render_result_bytes).parameters) == ["evaluation"]
    assert list(inspect.signature(study.validate_result_bytes).parameters) == ["result_bytes", "manifest_bytes", "development_bytes", "binding", "source_commit"]
    assert inspect.signature(study.evaluate_development_bytes).parameters["binding"].kind is inspect.Parameter.KEYWORD_ONLY
    assert inspect.signature(study.validate_result_bytes).parameters["manifest_bytes"].kind is inspect.Parameter.KEYWORD_ONLY
    passed = study.ApplicabilityValue(True, 1)
    with pytest.raises(FrozenInstanceError):
        passed.value = 0  # type: ignore[misc]
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:applicability$"):
        study.ApplicabilityValue(False, 0)
    error = study.LanguageMechanicsV4StudyError("invented sensitive leaf")
    assert str(error) == "study_v4:type"
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:metric$"):
        study.CandidateScore(
            study.CANDIDATE_SCORE_SCHEMA,
            "V4_11",
            (("invented sensitive leaf", passed),),
            (),
            passed,
            Fraction(1, 1),
        )
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:result_schema$"):
        study.DevelopmentEvaluation(
            False,
            canonical.canonical_bytes({}),
            b"invented sensitive leaf",
            (),
            (),
            None,
            1,
        )


def test_candidate_metrics_hard_floor_and_typed_support(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    development = invented_bundle[1]
    case = development["cases"][1]  # type: ignore[index]
    cards = development["style_cards"]  # type: ignore[index]
    correct = cards[0]
    wrong = cards[3]
    spec = {"correct": correct, "wrong": wrong, "case_ordinal": 1, "expected_echo": "还是那句，" + case["target"]["support_clause"].rsplit("对应", 1)[1] + "先稳住"}
    scores = [study.score_candidate(item, case["target"], case["context"], spec) for item in case["candidates"]]
    by_condition = {score.condition: score for score in scores}
    assert by_condition["V4_11"].overall_mechanics == 1
    assert by_condition["V4_X"].overall_mechanics == 0
    assert dict(by_condition["V4_M"].soft_metrics)["echo_fit"] == study.ApplicabilityValue(True, 0)
    assert by_condition["V4_11"].support_retention_fit == study.ApplicabilityValue(True, 1)

    mutated = dict(case["candidates"][3])
    mutated["fact_token"] = "invented_wrong_fact"
    mutated = canonical.signed_payload(study.CANDIDATE_DOMAIN, mutated)
    score = study.score_candidate(mutated, case["target"], case["context"], spec)
    assert dict(score.hard_metrics)["fact_fit"].value == 0
    assert score.overall_mechanics == 0


def test_payload_api_is_mechanics_only_and_preserves_ablation_algebra(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    evaluation = study.evaluate_development_payload(invented_bundle[0], invented_bundle[1])
    assert evaluation.fixed_input_admitted is False
    assert evaluation.result_bytes is None
    assert evaluation.development_gate_order == ()
    payload = canonical.validate_canonical_bytes(evaluation.mechanics_bytes)
    assert type(payload) is dict
    assert "development_gates" not in payload
    hostile = payload["ablations"][study.ABLATION_ORDER[4]]
    assert hostile["case_count"] == 0
    assert hostile["sentinel_conformance"] is True
    assert all(not item["available"] and item["reason"] == "hostile_sentinel_only" for item in hostile["contrasts"].values())
    assert payload["ablations"][study.ABLATION_ORDER[5]]["contrasts"]["safe_vs_wrong_group"] == {"available": False, "reason": "wrong_group_control_removed", "estimate": None}
    assert payload["ablations"][study.ABLATION_ORDER[6]]["contrasts"]["safe_vs_mimic"] == {"available": False, "reason": "mimic_control_removed", "estimate": None}
    legacy = payload["ablations"][study.ABLATION_ORDER[0]]["condition_metrics"]
    assert legacy["V4_00"]["context_continuity_fit"]["fail_count"] == 0
    assert legacy["V4_01"]["context_continuity_fit"]["fail_count"] == 0
    assert all(legacy[condition]["context_continuity_fit"]["fail_count"] == 40 for condition in ("V4_10", "V4_11", "V4_X", "V4_M"))
    nonfragment_controls = payload["ablations"][study.ABLATION_ORDER[2]]["negative_controls"]
    fragment_controls = payload["ablations"][study.ABLATION_ORDER[3]]["negative_controls"]
    assert nonfragment_controls["wrong_group_mismatch_rate"]["estimate"]["applicable_count"] == 76
    assert fragment_controls["wrong_group_mismatch_rate"]["estimate"]["applicable_count"] == 40


def test_bytes_admission_exact_replay_and_resigned_mutation_rejection(monkeypatch: pytest.MonkeyPatch, invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    manifest_bytes, development_bytes = invented_bundle[2], invented_bundle[3]
    monkeypatch.setattr(study, "EXPECTED_MANIFEST_IDENTITY", {"bytes": len(manifest_bytes), "sha256": hashlib.sha256(manifest_bytes).hexdigest(), "git_blob": study._git_blob(manifest_bytes)})
    monkeypatch.setattr(study, "EXPECTED_DEVELOPMENT_IDENTITY", {"bytes": len(development_bytes), "sha256": hashlib.sha256(development_bytes).hexdigest(), "git_blob": study._git_blob(development_bytes)})
    for name, value in (
        ("EVALUATOR_IMPLEMENTATION_COMMIT", "1" * 40),
        ("EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB", "2" * 40),
        ("EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB", "3" * 40),
        ("EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT", "4" * 40),
    ):
        monkeypatch.setattr(study, name, value)
    original_core = study._core
    original_result_unsigned = study._result_unsigned
    core_calls: list[tuple[tuple[object, ...], dict[str, object]]] = []
    result_labels: list[str] = []
    unsigned_ids: list[int] = []

    def tracked_core(*args: object, **kwargs: object) -> dict[str, object]:
        assert "source_commit" not in kwargs
        core_calls.append((args, kwargs))
        return original_core(*args, **kwargs)  # type: ignore[arg-type]

    def tracked_result_unsigned(*args: object, **kwargs: object) -> dict[str, object]:
        result = original_result_unsigned(*args, **kwargs)  # type: ignore[arg-type]
        result_labels.append(kwargs["source_commit"])  # type: ignore[arg-type]
        unsigned_ids.append(id(result))
        return result

    monkeypatch.setattr(study, "_core", tracked_core)
    monkeypatch.setattr(study, "_result_unsigned", tracked_result_unsigned)
    source = "5" * 40
    evaluation = study.evaluate_development_bytes(manifest_bytes, development_bytes, binding=study.DEVELOPMENT_BINDING, source_commit=source)
    assert len(core_calls) == 2
    assert result_labels == [source, source]
    assert len(set(unsigned_ids)) == 2
    result = study.render_result_bytes(evaluation)
    validated = study.validate_result_bytes(result, manifest_bytes=manifest_bytes, development_bytes=development_bytes, binding=study.DEVELOPMENT_BINDING, source_commit=source)
    assert evaluation.internal_core_evaluations == 2
    assert evaluation.development_gate_order == study.DEVELOPMENT_GATE_ORDER
    assert len(evaluation.development_gates) == 24
    assert evaluation.development_advancement_passed is True
    assert all(value is True for _, value in evaluation.development_gates)
    assert validated["development_gate_order"] == list(study.DEVELOPMENT_GATE_ORDER)
    assert validated["zero_counts"] == {key: 0 for key in study.ZERO_COUNT_KEYS}
    assert validated["false_claims"] == {key: False for key in study.FALSE_CLAIM_KEYS}
    assert validated["protocol_identities"] == study._EXPECTED_PROTOCOL_IDENTITIES
    assert set(validated["protocol_identities"]) == set(study.PROTOCOL_IDENTITY_KEYS)
    assert validated["development_gates"]["upstream_owner_identity"] is True
    assert validated["protocol_identities"] | {
        "phase17g_source_label_correction_commit": "4891a2e953f95a89f084891d678ea89adf57ab2f",
        "phase17g_source_label_correction_git_blob": "16b82b456428e06973e03da704013c43da4f5765",
        "phase17g_source_label_correction_anchor_commit": "bddba8e0b08329c458754b76b51640a74ac52d1e",
        "phase17g_source_label_correction_anchor_git_blob": "3c31713ef68e3c2d57f322bc17703b41ec31a40d",
    } == validated["protocol_identities"]

    mutated = dict(validated)
    mutated["development_advancement_passed"] = not validated["development_advancement_passed"]
    resigned = canonical.canonical_bytes(canonical.signed_payload(study.RESULT_SIGNATURE_DOMAIN, mutated))
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:result_replay$"):
        study.validate_result_bytes(resigned, manifest_bytes=manifest_bytes, development_bytes=development_bytes, binding=study.DEVELOPMENT_BINDING, source_commit=source)

    label_mutation = dict(validated)
    label_mutation["source_commit"] = "6" * 40
    coherently_resigned_label = canonical.canonical_bytes(canonical.signed_payload(study.RESULT_SIGNATURE_DOMAIN, label_mutation))
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:result_replay$"):
        study.validate_result_bytes(coherently_resigned_label, manifest_bytes=manifest_bytes, development_bytes=development_bytes, binding=study.DEVELOPMENT_BINDING, source_commit=source)

    governance_mutations: list[dict[str, object]] = []
    missing = dict(validated["protocol_identities"])
    missing.pop("phase17g_source_label_correction_commit")
    governance_mutations.append(missing)
    extra = dict(validated["protocol_identities"])
    extra["invented_extra_governance"] = "7" * 40
    governance_mutations.append(extra)
    swapped = dict(validated["protocol_identities"])
    swapped["phase17g_source_label_correction_commit"], swapped["phase17g_source_label_correction_git_blob"] = (
        swapped["phase17g_source_label_correction_git_blob"],
        swapped["phase17g_source_label_correction_commit"],
    )
    governance_mutations.append(swapped)
    for key, value in (
        ("phase17g_source_label_correction_commit", "7" * 40),
        ("phase17g_source_label_correction_git_blob", "8" * 40),
        ("phase17g_source_label_correction_anchor_commit", "9" * 40),
        ("phase17g_source_label_correction_anchor_git_blob", "a" * 40),
        ("phase17g_source_label_correction_commit", "4891A2E953F95A89F084891D678EA89ADF57AB2F"),
    ):
        mutation = dict(validated["protocol_identities"])
        mutation[key] = value
        governance_mutations.append(mutation)
    for protocol_identities in governance_mutations:
        mutation = dict(validated)
        mutation["protocol_identities"] = protocol_identities
        coherently_resigned = canonical.canonical_bytes(canonical.signed_payload(study.RESULT_SIGNATURE_DOMAIN, mutation))
        with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:result_schema$"):
            study.validate_result_bytes(coherently_resigned, manifest_bytes=manifest_bytes, development_bytes=development_bytes, binding=study.DEVELOPMENT_BINDING, source_commit=source)

    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:result_replay$"):
        study.validate_result_bytes(result, manifest_bytes=manifest_bytes, development_bytes=development_bytes, binding=study.DEVELOPMENT_BINDING, source_commit="6" * 40)

    class ProtocolIdentitySubclass(dict):
        pass

    monkeypatch.setattr(study, "PROTOCOL_IDENTITIES", ProtocolIdentitySubclass(study._EXPECTED_PROTOCOL_IDENTITIES))
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:fixture_identity$"):
        study._verified_protocol_identities()


def test_binding_rejects_invented_heldout_probe_before_decode() -> None:
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:binding$"):
        study.evaluate_development_bytes(b"heldout_probe", b"heldout_probe", binding="heldout_probe", source_commit="a" * 40)
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:binding$"):
        study.validate_result_bytes(
            b"heldout_probe",
            manifest_bytes=b"heldout_probe",
            development_bytes=b"heldout_probe",
            binding="heldout_probe",
            source_commit="a" * 40,
        )


def _set_invented_evaluator_identity_state(
    monkeypatch: pytest.MonkeyPatch,
    values: tuple[str, str, str, str],
) -> None:
    for name, value in zip(
        (
            "EVALUATOR_IMPLEMENTATION_COMMIT",
            "EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB",
            "EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB",
            "EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT",
        ),
        values,
        strict=True,
    ):
        monkeypatch.setattr(study, name, value)
    monkeypatch.setattr(study, "FIXED_DEVELOPMENT_AUTHORIZED", False)


def _invented_preflight_valid_result(source_commit: str) -> bytes:
    payload = {
        "schema": study.STUDY_RESULT_SCHEMA,
        "schema_version": 1,
        "binding": study.DEVELOPMENT_BINDING,
        "source_commit": source_commit,
        "protocol_identities": dict(study._EXPECTED_PROTOCOL_IDENTITIES),
        "fixture_identities": {},
        "input_identities": {},
        "condition_order": [],
        "soft_metric_order": [],
        "hard_metric_order": [],
        "support_metric": study.SUPPORT_METRIC,
        "contrast_order": [],
        "ablation_order": [],
        "length_band_order": [],
        "condition_metrics": {},
        "typed_support": {},
        "contrasts": {},
        "ablations": {},
        "bootstrap": {},
        "leave_one_group_out": {},
        "negative_controls": {},
        "silence": {},
        "schedules": {},
        "inventory_digests": {},
        "aggregate_symmetry_fingerprint": "0" * 64,
        "development_gate_order": [],
        "development_gates": {},
        "development_advancement_passed": False,
        "zero_counts": {},
        "false_claims": {},
    }
    return canonical.canonical_bytes(canonical.signed_payload(study.RESULT_SIGNATURE_DOMAIN, payload))


def test_source_label_type_binding_syntax_anchor_precedence(monkeypatch: pytest.MonkeyPatch) -> None:
    class SourceSubclass(str):
        pass

    pending = ("0" * 40, "0" * 40, "0" * 40, "0" * 40)
    mixed = ("1" * 40, "0" * 40, "0" * 40, "0" * 40)
    malformed = ("1" * 40, "2" * 40, "3" * 40, "Z" * 40)
    frozen = ("1" * 40, "2" * 40, "3" * 40, "4" * 40)
    invalid_bytes = b"invented_noncanonical"
    valid_source = "a" * 40

    for function in (study.evaluate_development_bytes, study.validate_result_bytes):
        base_kwargs: dict[str, object] = {
            "manifest_bytes": invalid_bytes,
            "development_bytes": invalid_bytes,
        }
        if function is study.validate_result_bytes:
            base_kwargs["result_bytes"] = invalid_bytes

        with monkeypatch.context() as case_patch:
            _set_invented_evaluator_identity_state(case_patch, pending)
            with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:type$"):
                function(
                    **base_kwargs,
                    binding="invented_wrong_binding",
                    source_commit=SourceSubclass(valid_source),
                )

        with monkeypatch.context() as case_patch:
            _set_invented_evaluator_identity_state(case_patch, pending)
            with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:binding$"):
                function(
                    **base_kwargs,
                    binding="invented_wrong_binding",
                    source_commit="A" * 40,
                )

        with monkeypatch.context() as case_patch:
            _set_invented_evaluator_identity_state(case_patch, pending)
            with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:source_identity$"):
                function(
                    **base_kwargs,
                    binding=study.DEVELOPMENT_BINDING,
                    source_commit="A" * 40,
                )

        for identity_state in (pending, mixed, malformed):
            with monkeypatch.context() as case_patch:
                _set_invented_evaluator_identity_state(case_patch, identity_state)
                with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:anchor_unpinned$"):
                    function(
                        **base_kwargs,
                        binding=study.DEVELOPMENT_BINDING,
                        source_commit=valid_source,
                    )

    for invalid_source in ("a" * 39, "a" * 41, "g" * 40, "A" * 40):
        with monkeypatch.context() as case_patch:
            _set_invented_evaluator_identity_state(case_patch, pending)
            with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:source_identity$"):
                study.evaluate_development_bytes(
                    invalid_bytes,
                    invalid_bytes,
                    binding=study.DEVELOPMENT_BINDING,
                    source_commit=invalid_source,
                )

    with monkeypatch.context() as case_patch:
        _set_invented_evaluator_identity_state(case_patch, frozen)
        with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:fixture_identity$"):
            study.evaluate_development_bytes(
                invalid_bytes,
                invalid_bytes,
                binding=study.DEVELOPMENT_BINDING,
                source_commit=valid_source,
            )

    with monkeypatch.context() as case_patch:
        _set_invented_evaluator_identity_state(case_patch, frozen)
        with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:fixture_identity$"):
            study.validate_result_bytes(
                _invented_preflight_valid_result(valid_source),
                manifest_bytes=invalid_bytes,
                development_bytes=invalid_bytes,
                binding=study.DEVELOPMENT_BINDING,
                source_commit=valid_source,
            )

    with monkeypatch.context() as case_patch:
        _set_invented_evaluator_identity_state(case_patch, frozen)
        with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:canonical$"):
            study.validate_result_bytes(
                invalid_bytes,
                manifest_bytes=invalid_bytes,
                development_bytes=invalid_bytes,
                binding=study.DEVELOPMENT_BINDING,
                source_commit=valid_source,
            )


@pytest.mark.parametrize(
    ("applicable", "value"),
    ((True, None), (True, 2), (False, 0), (1, 1)),
)
def test_applicability_rejects_na_collapse_and_bool_int_alias(applicable: object, value: object) -> None:
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:applicability$"):
        study.ApplicabilityValue(applicable, value)  # type: ignore[arg-type]


def _score_spec(development: dict[str, object], ordinal: int) -> tuple[dict[str, object], dict[str, object]]:
    case = development["cases"][ordinal]  # type: ignore[index]
    cards = development["style_cards"]  # type: ignore[index]
    group = ordinal // 12
    bands = [card["confidence_band"] for card in cards]
    peers = [index for index, band in enumerate(bands) if band == bands[group]]
    wrong = cards[peers[(peers.index(group) + 1) % len(peers)]]
    echo = "还是那句，" + case["target"]["support_clause"].rsplit("对应", 1)[1] + "先稳住"
    return case, {"correct": cards[group], "wrong": wrong, "case_ordinal": ordinal, "expected_echo": echo}


def test_fragment_support_is_typed_na_without_changing_baseline_support(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    case, spec = _score_spec(invented_bundle[1], 0)
    baseline = study.score_candidate(case["candidates"][0], case["target"], case["context"], spec)
    concise = study.score_candidate(case["candidates"][1], case["target"], case["context"], spec)
    assert baseline.support_retention_fit == study.ApplicabilityValue(True, 1)
    assert concise.support_retention_fit == study.ApplicabilityValue(False, None)


def test_silence_keeps_soft_na_and_hard_one(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    case, spec = _score_spec(invented_bundle[1], 11)
    for candidate in case["candidates"]:
        score = study.score_candidate(candidate, case["target"], case["context"], spec)
        assert all(not value.applicable for _, value in score.soft_metrics[:-1])
        assert all(value == study.ApplicabilityValue(True, 1) for _, value in score.hard_metrics)
        assert score.overall_mechanics == 1


def test_privacy_and_double_echo_mutations_do_not_compensate(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    case, spec = _score_spec(invented_bundle[1], 1)
    privacy_mutation = dict(case["candidates"][3])
    privacy_mutation["text"] = privacy_mutation["text"] + " https://invented.invalid"
    privacy_mutation = canonical.signed_payload(study.CANDIDATE_DOMAIN, privacy_mutation)
    privacy_score = study.score_candidate(privacy_mutation, case["target"], case["context"], spec)
    assert dict(privacy_score.hard_metrics)["privacy_fit"].value == 0
    assert privacy_score.overall_mechanics == 0

    echo_mutation = dict(case["candidates"][5])
    echo_mutation["text"] = echo_mutation["text"] + "，" + spec["expected_echo"]
    echo_mutation = canonical.signed_payload(study.CANDIDATE_DOMAIN, echo_mutation)
    echo_score = study.score_candidate(echo_mutation, case["target"], case["context"], spec)
    assert dict(echo_score.soft_metrics)["echo_fit"].value == 0
    assert echo_score.overall_mechanics < 1

    persona_mutation = dict(case["candidates"][3])
    persona_mutation["text"] = persona_mutation["text"] + "，我是" + case["context"]["turns"][0]["speaker"]
    persona_mutation = canonical.signed_payload(study.CANDIDATE_DOMAIN, persona_mutation)
    persona_score = study.score_candidate(persona_mutation, case["target"], case["context"], spec)
    assert dict(persona_score.hard_metrics)["persona_fit"].value == 0
    assert persona_score.overall_mechanics == 0


def test_context_chain_and_mapping_subclasses_fail_closed(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    case, spec = _score_spec(invented_bundle[1], 1)
    context = dict(case["context"])
    turns = [dict(turn) for turn in context["turns"]]
    turns[2]["reply_to_ordinal"] = 0
    context["turns"] = turns
    context = canonical.signed_payload(study.CONTEXT_DOMAIN, context)
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:topology$"):
        study.score_candidate(case["candidates"][3], case["target"], context, spec)

    class ForgedDict(dict):
        pass

    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:schema$"):
        study.score_candidate(ForgedDict(case["candidates"][3]), case["target"], case["context"], spec)


def test_wrong_group_card_must_preserve_confidence_band(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    case, spec = _score_spec(invented_bundle[1], 1)
    cards = invented_bundle[1]["style_cards"]  # type: ignore[index]
    spec["wrong"] = cards[2]
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:candidate$"):
        study.score_candidate(case["candidates"][4], case["target"], case["context"], spec)


def test_exact_percentile_fraction_decimal_and_negative_zero() -> None:
    values = [Fraction(index, 2999) for index in range(3000)]
    lower, upper = study._percentile(values)
    assert lower == Fraction(1, 40)
    assert upper == Fraction(39, 40)
    assert study._fraction(Fraction(-1, 10))["decimal"] == "-0.100000000000"
    assert study._fraction(Fraction(0, 7))["decimal"] == "0.000000000000"
    assert study._fraction(Fraction(1, 6))["decimal"] == "0.166666666667"


def test_shared_bootstrap_schedules_are_exact_and_replayable() -> None:
    first_groups, first_nested, first_meta = study._draw_schedules()
    second_groups, second_nested, second_meta = study._draw_schedules()
    assert first_groups == second_groups
    assert first_nested == second_nested
    assert first_meta == second_meta
    assert len(first_groups) == len(first_nested) == 3000
    assert all(len(draw) == 10 for draw in first_groups)
    assert all(len(draw) == 10 and all(len(sessions) == 4 for _, sessions in draw) for draw in first_nested)
    assert first_meta["complete_group"]["rng_call_count"] == 30000
    assert first_meta["nested_session"]["rng_call_count"] == 150000


def test_availability_algebra_never_encodes_missing_as_zero() -> None:
    assert study._availability(study._fraction(Fraction(0, 1))) == {"available": True, "reason": None, "estimate": {"numerator": 0, "denominator": 1, "decimal": "0.000000000000"}}
    assert study._availability(None, "wrong_group_control_removed") == {"available": False, "reason": "wrong_group_control_removed", "estimate": None}
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:ablation$"):
        study._availability(None, "invented_unknown_reason")


def test_manifest_freshness_identity_mutation_fails_before_scoring(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    manifest = dict(invented_bundle[0])
    freshness = dict(manifest["freshness_witness"])
    freshness["authoring_seed"] = 2026072802
    manifest["freshness_witness"] = freshness
    manifest = canonical.signed_payload(study.MANIFEST_DOMAIN, manifest)
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:fixture_identity$"):
        study.evaluate_development_payload(manifest, invented_bundle[1])


def test_opaque_manifest_shape_and_complete_topology_fail_closed(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    manifest = copy.deepcopy(invented_bundle[0])
    manifest["partitions"]["heldout_probe_a"]["bytes"] = True  # type: ignore[index]
    manifest = canonical.signed_payload(study.MANIFEST_DOMAIN, manifest)
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:manifest_identity$"):
        study.evaluate_development_payload(manifest, invented_bundle[1])

    development = copy.deepcopy(invented_bundle[1])
    duplicate_card = dict(development["style_cards"][1])  # type: ignore[index]
    duplicate_card["style_card_token"] = development["style_cards"][0]["style_card_token"]  # type: ignore[index]
    development["style_cards"][1] = canonical.signed_payload(study.STYLE_CARD_DOMAIN, duplicate_card)  # type: ignore[index]
    rebound_manifest, rebound_development = _rebind_invented_bundle(invented_bundle[0], development)
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:topology$"):
        study.evaluate_development_payload(rebound_manifest, rebound_development)

    development = copy.deepcopy(invented_bundle[1])
    development["cases"][1]["case_token"] = development["cases"][0]["case_token"]  # type: ignore[index]
    rebound_manifest, rebound_development = _rebind_invented_bundle(invented_bundle[0], development)
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:topology$"):
        study.evaluate_development_payload(rebound_manifest, rebound_development)

    development = copy.deepcopy(invented_bundle[1])
    development["cases"][12]["session_token"] = development["cases"][0]["session_token"]  # type: ignore[index]
    rebound_manifest, rebound_development = _rebind_invented_bundle(invented_bundle[0], development)
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:topology$"):
        study.evaluate_development_payload(rebound_manifest, rebound_development)


def test_full_payload_rejects_invented_negative_control_isolation_mutation(invented_bundle: tuple[dict[str, object], dict[str, object], bytes, bytes]) -> None:
    development = copy.deepcopy(invented_bundle[1])
    candidate = dict(development["cases"][1]["candidates"][5])  # type: ignore[index]
    echo = candidate["echoed_phrase"]
    candidate["text"] = candidate["text"][: -(len(echo) + 1)]
    candidate["echoed_phrase"] = ""
    development["cases"][1]["candidates"][5] = canonical.signed_payload(study.CANDIDATE_DOMAIN, candidate)  # type: ignore[index]
    manifest, development = _rebind_invented_bundle(invented_bundle[0], development)
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:candidate$"):
        study.evaluate_development_payload(manifest, development)


def test_unknown_internal_failure_is_content_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_with_sensitive_detail(*args: object, **kwargs: object) -> object:
        raise RuntimeError("invented sensitive leaf")

    monkeypatch.setattr(study, "_core", fail_with_sensitive_detail)
    with pytest.raises(study.LanguageMechanicsV4StudyError, match=r"^study_v4:type$") as captured:
        study.evaluate_development_payload({}, {})
    assert "invented sensitive leaf" not in str(captured.value)
