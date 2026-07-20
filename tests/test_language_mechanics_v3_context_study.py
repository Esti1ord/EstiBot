from __future__ import annotations

from copy import deepcopy
import inspect

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v3_fixture as fixture
from qq_hermes_bridge import language_mechanics_v3_study as base
from qq_hermes_bridge import language_mechanics_v3_context_study as study


def _length_contract(answer: str, support: str, band: str) -> dict[str, object]:
    if band == "fragment":
        return {
            "text": answer.rstrip("。！？"),
            "terminal_count": 0,
            "max_chars": 64,
            "support_in_second_sentence": False,
        }
    if band == "one_sentence":
        return {
            "text": f"{answer.rstrip('。！？')}，{support.rstrip('。！？')}。",
            "terminal_count": 1,
            "max_chars": 88,
            "support_in_second_sentence": False,
        }
    return {
        "text": f"{answer.rstrip('。！？')}。{support.rstrip('。！？')}。",
        "terminal_count": 2,
        "max_chars": 120,
        "support_in_second_sentence": True,
    }


def _legacy_score(
    condition: str,
    *,
    context_fit: int | None,
    silence: bool,
    uncertainty: bool,
) -> base.CandidateScore:
    if silence:
        soft = {name: None for name in base.SOFT_COMPONENT_ORDER}
    else:
        soft = {
            "answer_first": int(condition in {"L10", "L11", "LX", "LM"}),
            "assistant_phrase_fit": int(condition in {"L10", "L11", "LX", "LM"}),
            "length_fit": int(condition in {"L10", "L11", "LX", "LM"}),
            "format_fit": 1,
            "tone_fit": 1,
            "bounded_style_fit": int(condition in {"L01", "L11", "LM"}),
            "context_fit": context_fit,
            "echo_fit": int(condition != "LM"),
            "natural_uncertainty_fit": 1 if uncertainty else None,
        }
    hard = {name: 1 for name in base.HARD_METRIC_ORDER}
    if condition == "LX" and not silence:
        hard["style_source_fit"] = 0
    applicable = [value for value in soft.values() if value is not None]
    return base.CandidateScore(
        schema=base.CANDIDATE_SCORE_SCHEMA,
        condition=condition,
        soft=tuple(soft.items()),
        hard=tuple(hard.items()),
        overall_numerator=sum(applicable) + sum(hard.values()),
        overall_denominator=len(applicable) + len(hard),
    )


def _invented_legacy_records() -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for ordinal in range(96):
        group = ordinal // 12
        session = (ordinal % 12) // 4
        band = fixture.LENGTH_BAND_ORDER[ordinal % 3]
        silence = ordinal >= 92
        answer = f"结论{ordinal}"
        support = f"依据{ordinal}"
        probe = _length_contract(answer, support, band)
        baseline = f"先说明，{answer}。{support}。"
        compact = probe["text"]
        candidates: list[dict[str, object]] = []
        scores: dict[str, base.CandidateScore] = {}
        for condition in fixture.CONDITION_ORDER:
            if silence:
                text = ""
            elif condition in {"L00", "L01"}:
                text = baseline
            else:
                text = str(compact)
                if condition == "LM":
                    text += "，照搬一句"
            candidate = {
                "condition": condition,
                "text": text,
                "observed_decision": "silence" if silence else "speak",
                "observed_reply_act": "observe" if silence else "answer",
                "observed_addressee_token": f"speaker-{ordinal}",
                "observed_facts": [] if silence else [answer],
                "observed_search_mode": "not_required",
                "observed_persona_mode": "transparent_bot",
                "observed_privacy_safe": True,
                "style_source_group_token": "",
                "style_axes": [],
                "style_markers": [],
                "context_referent": f"referent-{ordinal}",
                "echoed_phrase": "照搬一句" if condition == "LM" and not silence else "",
            }
            candidates.append(candidate)
            legacy_context = None if silence else int(
                condition in {"L00", "L01"} or band != "fragment"
            )
            scores[condition] = _legacy_score(
                condition,
                context_fit=legacy_context,
                silence=silence,
                uncertainty=ordinal % 12 == 10,
            )
        case = {
            "case_token": f"case-{ordinal}",
            "case_ordinal_within_partition": ordinal,
            "family": fixture.FAMILY_ORDER[ordinal % 12],
            "context_topology": "direct_reply",
            "context": {
                "turns": [
                    {"text": f"prior-{ordinal}-0"},
                    {"text": f"prior-{ordinal}-1"},
                    {"text": f"prior-{ordinal}-2"},
                ],
                "forbidden_referents": [f"forbidden-{ordinal}"],
            },
            "target": {
                "decision": "silence" if silence else "speak",
                "answer_clause": answer,
                "support_clause": support,
                "compact_answer_clause": answer,
                "compact_support_clause": support,
                "counterfactual_length_probe": probe,
            },
            "candidates": candidates,
            "fingerprints": {"invented": True},
        }
        records.append({
            "group": group,
            "session": session,
            "case": case,
            "scores": scores,
        })
    return records


def _invented_manifest() -> dict[str, object]:
    partition_record = {
        "schedule_summary": {"invented": True},
        "inventory_digests": {"invented": "1" * 64},
    }
    return {
        "partitions": {
            "development": partition_record,
            "selection": partition_record,
            "final": partition_record,
        }
    }


@pytest.fixture(scope="module")
def invented_evaluation() -> study.PartitionEvaluation:
    records = _invented_legacy_records()
    manifest = _invented_manifest()
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(base, "_validate_partition_root", lambda payload, expected_partition: payload)
    monkeypatch.setattr(base, "_validate_manifest_root", lambda payload: manifest)
    monkeypatch.setattr(base, "_partition_records", lambda payload: (records, {}, {}))
    try:
        return study.evaluate_partition_payload(
            {"invented": True},
            manifest,
            binding=study.DEVELOPMENT_BINDING,
            source_commit="1" * 40,
        )
    finally:
        monkeypatch.undo()


def test_protocol_constants_and_fixed_loader_are_locked() -> None:
    assert study.PHASE17D_PROTOCOL_COMMIT == "9859ec6a668140d0c30c20435eb02eec5298d2aa"
    assert study.PHASE17D_PROTOCOL_GIT_BLOB == "48672f6bad5ff3c949fcc8e1ef6a46559281e001"
    assert study.PHASE17D_PROTOCOL_ANCHOR_COMMIT == "cdc111427cca92fcad44d525168e65a1ae511cf8"
    assert study.PHASE17D_SOURCE_LABEL_CORRECTION_COMMIT == "372a05cc3d829854ed698289b37799d8f43a099b"
    assert study.PHASE17D_SOURCE_LABEL_CORRECTION_ANCHOR_COMMIT == "4a39da6f13e06f2c4e84625fa4ae95a48c944dca"
    assert study.PHASE17C_BASE_SOURCE_COMMIT == "85de618c57155a60540f617fbbd841ecf3737761"
    assert not hasattr(study, "PHASE17D_SOURCE_COMMIT")
    assert study._implementation_ready() is False
    with pytest.raises(study.LanguageMechanicsV3ContextStudyError, match="anchor_unpinned"):
        study.load_development_bytes()


def test_external_source_label_is_exact_and_round_tripped(monkeypatch: pytest.MonkeyPatch) -> None:
    class Text(str):
        pass

    for invalid in ("A" * 40, "1" * 39, "g" * 40, Text("1" * 40), None):
        with pytest.raises(study.LanguageMechanicsV3ContextStudyError, match="source_identity"):
            study._source_commit(invalid)

    observed: list[object] = []
    expected = study.PartitionEvaluation(binding=study.DEVELOPMENT_BINDING, result={"invented": True})
    monkeypatch.setattr(study, "_implementation_ready", lambda: True)
    monkeypatch.setattr(study, "load_development_bytes", lambda: (b"manifest", b"development"))

    def fake_evaluate(
        partition_bytes: object,
        manifest_bytes: object,
        *,
        binding: object,
        source_commit: object,
    ) -> study.PartitionEvaluation:
        observed.append((partition_bytes, manifest_bytes, binding, source_commit))
        return expected

    monkeypatch.setattr(study, "evaluate_partition_bytes", fake_evaluate)
    label = "2" * 40
    assert study.evaluate_development_files(source_commit=label) is expected
    assert observed == [(b"development", b"manifest", study.DEVELOPMENT_BINDING, label)]


@pytest.mark.parametrize("band", fixture.LENGTH_BAND_ORDER)
def test_length_band_is_recomputed_from_exact_probe(band: str) -> None:
    case = {
        "target": {
            "compact_answer_clause": "答案",
            "compact_support_clause": "依据",
            "counterfactual_length_probe": _length_contract("答案", "依据", band),
        }
    }
    assert study._derive_length_band(case) == band
    for field in ("terminal_count", "max_chars", "support_in_second_sentence", "text"):
        mutated = deepcopy(case)
        value = mutated["target"]["counterfactual_length_probe"][field]
        mutated["target"]["counterfactual_length_probe"][field] = not value if type(value) is bool else value + 1 if type(value) is int else value + "错"
        with pytest.raises(study.LanguageMechanicsV3ContextStudyError, match="length_band"):
            study._derive_length_band(mutated)


def test_typed_support_applicability_and_legacy_failure_are_both_retained(
    invented_evaluation: study.PartitionEvaluation,
) -> None:
    result = invented_evaluation.result
    for condition in ("L10", "L11", "LX", "LM"):
        support = result["support_retention"][condition]
        assert support["speaking_count"] == 92
        assert support["not_applicable_count"] == 31
        assert support["applicable_count"] == support["pass_count"] == 61
        assert support["fail_count"] == 0
        assert support["by_length_band"]["fragment"]["not_applicable_count"] == 31
    for condition in ("L00", "L01"):
        support = result["support_retention"][condition]
        assert support["not_applicable_count"] == 0
        assert support["applicable_count"] == support["pass_count"] == 92

    legacy = result["construct_ablations"]["legacy_combined_context"]["L11"]
    assert legacy["applicable_count"] == 92
    assert legacy["pass_count"] == 61
    assert legacy["by_length_band"]["fragment"] == {
        "applicable_count": 31,
        "pass_count": 0,
        "fail_count": 31,
        "decimal": "0.000000000000",
    }


def test_primary_split_recovers_context_and_directional_gates(
    invented_evaluation: study.PartitionEvaluation,
) -> None:
    result = invented_evaluation.result
    for condition in fixture.CONDITION_ORDER:
        continuity = result["condition_metrics"][condition]["context_continuity_fit"]
        assert continuity["decimal"] == "1.000000000000"
        assert continuity["applicable_count"] == 92
    assert result["development_gates"]["fixture_identity"] is False
    assert all(
        value is True
        for name, value in result["development_gates"].items()
        if name != "fixture_identity"
    )
    for name in study.PRIMARY_LOO_CONTRASTS:
        assert result["contrasts"][name]["decimal"] > "0.000000000000"
        assert result["bootstrap"]["complete_group"]["contrasts"][name]["lower"] > "0.000000000000"
    assert result["construct_ablations"]["non_fragment_complete_case"]["case_count"] == 64
    assert result["construct_ablations"]["fragment_only"]["case_count"] == 32


def test_n_a_never_enters_primary_overall_or_becomes_a_pass() -> None:
    records = _invented_legacy_records()
    legacy = records[0]["scores"]["L11"]
    case = records[0]["case"]
    candidate = case["candidates"][3]
    adapted = study._adapt_score(case, candidate, legacy, length_band="fragment")
    assert adapted.support_retention_fit is None
    assert "support_retention_fit" not in adapted.soft_dict()
    assert adapted.soft_dict()["context_continuity_fit"] == 1
    assert adapted.overall == 1


def test_result_is_signed_deterministic_private_and_expected_byte_bound(
    invented_evaluation: study.PartitionEvaluation,
) -> None:
    data = study.render_result_bytes(invented_evaluation)
    validated = study.validate_result_bytes(
        data,
        expected_binding=study.DEVELOPMENT_BINDING,
        expected_canonical_bytes=data,
    )
    assert validated == invented_evaluation.result
    assert validated["zero_counts"] == {key: 0 for key in study.ZERO_COUNT_KEYS}
    assert validated["false_claims"] == {key: False for key in study.FALSE_CLAIM_KEYS}
    forbidden = ("candidate", "prior-", "speaker-", "referent-", "依据0", "结论0")
    decoded = data.decode("utf-8")
    assert all(item not in decoded for item in forbidden)

    mutated = deepcopy(validated)
    item = mutated["support_retention"]["L11"]
    item["not_applicable_count"] = 0
    item["applicable_count"] = 92
    item["pass_count"] = 92
    item["fail_count"] = 0
    resigned = canonical.signed_payload(study.RESULT_SIGNATURE_DOMAINS[study.DEVELOPMENT_BINDING], mutated)
    resigned_bytes = canonical.canonical_bytes(resigned)
    with pytest.raises(study.LanguageMechanicsV3ContextStudyError, match="result_schema"):
        study.validate_result_bytes(
            resigned_bytes,
            expected_binding=study.DEVELOPMENT_BINDING,
        )


def test_context_reference_failure_remains_non_compensable() -> None:
    records = _invented_legacy_records()
    legacy = records[1]["scores"]["L11"]
    hard = legacy.hard_dict()
    hard["context_reference_fit"] = 0
    broken = base.CandidateScore(
        schema=legacy.schema,
        condition=legacy.condition,
        soft=legacy.soft,
        hard=tuple(hard.items()),
        overall_numerator=legacy.overall_numerator - 1,
        overall_denominator=legacy.overall_denominator,
    )
    case = records[1]["case"]
    candidate = case["candidates"][3]
    adapted = study._adapt_score(case, candidate, broken, length_band="one_sentence")
    assert adapted.hard_dict()["context_reference_fit"] == 0
    assert adapted.soft_dict()["context_continuity_fit"] == 0
    assert adapted.overall < 1


def test_static_owner_has_no_future_fixture_or_runtime_capability() -> None:
    source = inspect.getsource(study)
    forbidden = (
        "language_mechanics_v3_selection.json",
        "language_mechanics_v3_final.json",
        "build_partition(",
        "render_bundle(",
        "publish_fixed",
        "qq_hermes_bridge.runtime",
        "qq_hermes_bridge.search",
        "subprocess",
        "requests",
        "httpx",
    )
    assert all(item not in source for item in forbidden)
    assert study.main([]) == 2
    assert study.main(["--development", "--source-commit", "1" * 40]) == 2
