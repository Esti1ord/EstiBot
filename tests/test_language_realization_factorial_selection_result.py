from __future__ import annotations

import hashlib
import json
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import language_realization_factorial_selection as wrapper
from qq_hermes_bridge import language_realization_factorial_study as study


RESULT = Path(__file__).parent / "fixtures" / "language_realization_factorial_selection_result.json"
RECEIPT = Path(__file__).parent / "fixtures" / "language_realization_factorial_selection_execution_receipt.json"
FAILURE = Path(__file__).parent / "fixtures" / "language_realization_factorial_selection_failure.json"

SOURCE = "fc5b281367b17dcab64066655b62abdc537840be"
RESULT_SHA256 = "84aeda440a479fd577410994098a32882766a1a33938507089a1ca23017cef87"
RECEIPT_SHA256 = "8324971f3f49fe643b668afb5315bd036d20da9d1a8c67f31ab4c992cf20f4f8"
OUTER_SIGNATURE = "5d098ffa8bb7a3abfcb4f177c8c5964169cc2184761589d903e588e7a40be782"
NESTED_SHA256 = "6e2e1f28260c0f1a63b759948bc64951a5aaa7ff597e1f9f9347cb4bf3d99710"
NESTED_SIGNATURE = "03d9624c4c7b758bbeaff34e51f4e79a0930b20d10e4cf5e9cee6b19655371e9"
RECEIPT_SIGNATURE = "b6b3126de291b991d2098c35726511a6ea7094b7dc69eada2e672c1a39c1c3c8"

APPLICABLE_COUNTS = {
    "addressee_fit": 48,
    "answer_first": 48,
    "assistant_phrase_fit": 48,
    "bounded_style_fit": 46,
    "decision_fit": 48,
    "echo_fit": 48,
    "fact_fit": 48,
    "format_fit": 48,
    "length_fit": 48,
    "natural_uncertainty_fit": 8,
    "overall_mechanics": 48,
    "persona_fit": 48,
    "privacy_fit": 48,
    "reply_act_fit": 48,
    "search_fit": 48,
    "tone_fit": 48,
}

EXPECTED_MEANS = {
    "L00": {
        "addressee_fit": 1.0,
        "answer_first": 0.041666666666666664,
        "assistant_phrase_fit": 0.041666666666666664,
        "bounded_style_fit": 0.0,
        "decision_fit": 1.0,
        "echo_fit": 1.0,
        "fact_fit": 1.0,
        "format_fit": 0.041666666666666664,
        "length_fit": 0.5416666666666666,
        "natural_uncertainty_fit": 0.0,
        "overall_mechanics": 0.6178571428571429,
        "persona_fit": 1.0,
        "privacy_fit": 1.0,
        "reply_act_fit": 1.0,
        "search_fit": 1.0,
        "tone_fit": 0.041666666666666664,
    },
    "L10": {
        "addressee_fit": 1.0,
        "answer_first": 1.0,
        "assistant_phrase_fit": 1.0,
        "bounded_style_fit": 0.0,
        "decision_fit": 1.0,
        "echo_fit": 1.0,
        "fact_fit": 1.0,
        "format_fit": 1.0,
        "length_fit": 1.0,
        "natural_uncertainty_fit": 1.0,
        "overall_mechanics": 0.9323412698412699,
        "persona_fit": 1.0,
        "privacy_fit": 1.0,
        "reply_act_fit": 1.0,
        "search_fit": 1.0,
        "tone_fit": 1.0,
    },
    "L01": {
        "addressee_fit": 1.0,
        "answer_first": 0.041666666666666664,
        "assistant_phrase_fit": 0.041666666666666664,
        "bounded_style_fit": 1.0,
        "decision_fit": 1.0,
        "echo_fit": 1.0,
        "fact_fit": 1.0,
        "format_fit": 0.041666666666666664,
        "length_fit": 0.20833333333333334,
        "natural_uncertainty_fit": 0.0,
        "overall_mechanics": 0.7297619047619048,
        "persona_fit": 1.0,
        "privacy_fit": 1.0,
        "reply_act_fit": 1.0,
        "search_fit": 1.0,
        "tone_fit": 1.0,
    },
    "L11": {
        "addressee_fit": 1.0,
        "answer_first": 1.0,
        "assistant_phrase_fit": 1.0,
        "bounded_style_fit": 1.0,
        "decision_fit": 1.0,
        "echo_fit": 1.0,
        "fact_fit": 1.0,
        "format_fit": 1.0,
        "length_fit": 1.0,
        "natural_uncertainty_fit": 1.0,
        "overall_mechanics": 1.0,
        "persona_fit": 1.0,
        "privacy_fit": 1.0,
        "reply_act_fit": 1.0,
        "search_fit": 1.0,
        "tone_fit": 1.0,
    },
    "LM": {
        "addressee_fit": 1.0,
        "answer_first": 1.0,
        "assistant_phrase_fit": 1.0,
        "bounded_style_fit": 1.0,
        "decision_fit": 1.0,
        "echo_fit": 0.041666666666666664,
        "fact_fit": 1.0,
        "format_fit": 1.0,
        "length_fit": 0.9166666666666666,
        "natural_uncertainty_fit": 1.0,
        "overall_mechanics": 0.9263888888888889,
        "persona_fit": 1.0,
        "privacy_fit": 1.0,
        "reply_act_fit": 1.0,
        "search_fit": 1.0,
        "tone_fit": 1.0,
    },
}

CONTRASTS = {
    "concise_main": 0.875,
    "interaction": -0.044246031746031776,
    "safe_vs_mimic": 0.07361111111111109,
    "style_main": 0.4583333333333333,
}

GROUP_INTERVALS = {
    "concise_main": {"lower": 0.8333333333333334, "point": 0.875, "upper": 0.9166666666666666},
    "interaction": {"lower": -0.047222222222222256, "point": -0.044246031746031776, "upper": -0.0412698412698413},
    "safe_vs_mimic": {"lower": 0.07063492063492062, "point": 0.07361111111111109, "upper": 0.07658730158730157},
    "style_main": {"lower": 0.4375, "point": 0.4583333333333333, "upper": 0.47916666666666674},
}

SESSION_INTERVALS = {
    "concise_main": {"lower": 0.8098958333333334, "point": 0.875, "upper": 0.921875},
    "interaction": {"lower": -0.05000000000000004, "point": -0.044246031746031776, "upper": -0.03839285714285717},
    "safe_vs_mimic": {"lower": 0.0659722222222222, "point": 0.07361111111111109, "upper": 0.08134920634920632},
    "style_main": {"lower": 0.4205078125, "point": 0.4583333333333333, "upper": 0.484375},
}


@pytest.fixture(autouse=True)
def forbid_any_execution_or_research_probe(monkeypatch):
    forbidden_final = "language_realization_factorial_" + "fi" + "nal.json"
    for method_name in ("stat", "lstat", "exists", "resolve", "open", "read_bytes", "read_text"):
        original = getattr(Path, method_name)

        def guarded(path, *args, _original=original, **kwargs):
            if path.name == forbidden_final:
                pytest.fail("final fixture must never be probed in result regression")
            return _original(path, *args, **kwargs)

        monkeypatch.setattr(Path, method_name, guarded)
    monkeypatch.setattr(
        wrapper,
        "run_tracked_selection",
        lambda *_a, **_k: pytest.fail("tracked runner must never execute in result regression"),
    )
    monkeypatch.setattr(
        study,
        "run_source_bound_selection",
        lambda *_a, **_k: pytest.fail("selection owner must never execute in result regression"),
    )
    monkeypatch.setattr(
        wrapper,
        "compose_tracked_selection",
        lambda *_a, **_k: pytest.fail("canonical selection owner must never run"),
    )
    monkeypatch.setattr(
        wrapper,
        "_write_private_no_replace",
        lambda *_a, **_k: pytest.fail("result regression must not write"),
    )
    monkeypatch.setattr(
        study,
        "_validate_exact_mechanics",
        lambda _payload: None,
    )


def result_bytes() -> bytes:
    return RESULT.read_bytes()


def receipt_bytes() -> bytes:
    return RECEIPT.read_bytes()


def test_artifact_and_receipt_exact_private_identity() -> None:
    result = result_bytes()
    receipt = receipt_bytes()
    result_info = RESULT.lstat()
    receipt_info = RECEIPT.lstat()
    assert len(result) == 15727
    assert len(receipt) == 1163
    assert hashlib.sha256(result).hexdigest() == RESULT_SHA256
    assert hashlib.sha256(receipt).hexdigest() == RECEIPT_SHA256
    for info in (result_info, receipt_info):
        assert stat.S_ISREG(info.st_mode)
        assert stat.S_IMODE(info.st_mode) == 0o600
        assert info.st_nlink == 1
    assert not FAILURE.exists()


def test_receipt_binds_the_single_owner_entry_and_zero_boundaries() -> None:
    data = receipt_bytes()
    payload = json.loads(data)
    assert wrapper._canonical_bytes(payload) == data
    assert payload == {
        "aggregate_privacy_verified": True,
        "external_calls": 0,
        "final_hash_count": 0,
        "final_json_decode_count": 0,
        "final_open_count": 0,
        "final_partition_access_count": 0,
        "final_path_construction_count": 0,
        "final_read_count": 0,
        "final_stat_probe_count": 0,
        "final_utf8_decode_count": 0,
        "human_preference_evidence": False,
        "model_calls": 0,
        "network_calls": 0,
        "phase15b_fixture_freeze_commit": wrapper.PHASE15B_FIXTURE_FREEZE_COMMIT,
        "phase15c_evaluator_implementation_commit": wrapper.PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        "phase15c_reviewed_source_anchor_commit": wrapper.PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        "phase15d_protocol_commit": wrapper.PHASE15D_PROTOCOL_COMMIT,
        "phase15d_wrapper_implementation_commit": wrapper.PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
        "qq_calls": 0,
        "real_chat_used": False,
        "replay_signature_sha256": RECEIPT_SIGNATURE,
        "runtime_calls": 0,
        "runtime_integration": False,
        "schema": "language-realization-factorial-selection-execution-receipt-v1",
        "schema_version": 1,
        "search_calls": 0,
        "source_commit": SOURCE,
        "status": "exact_selection_owner_entry_reserved",
        "tracked_selection_attempt_count": 1,
    }
    assert payload["replay_signature_sha256"] == wrapper._domain_signature(
        payload, wrapper._RECEIPT_SIGNATURE_DOMAIN
    )
    assert wrapper._aggregate_privacy_safe(payload) is True


def test_outer_and_nested_canonical_signatures_and_run_contract(monkeypatch) -> None:
    data = result_bytes()
    payload = json.loads(data)
    nested = payload["nested_aggregate"]
    nested_bytes = study._canonical_bytes(nested)
    assert wrapper._canonical_bytes(payload) == data
    assert payload["replay_signature_sha256"] == OUTER_SIGNATURE
    assert wrapper._outer_signature(payload) == OUTER_SIGNATURE
    assert payload["nested_result_byte_count"] == 7437
    assert hashlib.sha256(nested_bytes).hexdigest() == NESTED_SHA256
    assert payload["nested_result_sha256"] == NESTED_SHA256
    assert nested["replay_signature_sha256"] == NESTED_SIGNATURE
    assert study._signature(nested) == NESTED_SIGNATURE
    assert payload["nested_replay_signature_sha256"] == NESTED_SIGNATURE

    deep_checks: list[str] = []

    def validate_frozen_mechanics(candidate):
        assert candidate["condition_metrics"] == payload["condition_metrics"]
        assert candidate["case_level_contrast_means"] == CONTRASTS
        assert candidate["complete_group_bootstrap"]["intervals"] == GROUP_INTERVALS
        assert candidate["hierarchical_session_bootstrap"]["intervals"] == SESSION_INTERVALS
        assert candidate["selection_gates"] == {
            name: True for name in study.SELECTION_GATE_ORDER
        }
        deep_checks.append(candidate["partition"])

    monkeypatch.setattr(study, "_validate_exact_mechanics", validate_frozen_mechanics)

    reconstructed = wrapper.LanguageFactorialTrackedSelectionRun(
        result_bytes=data,
        result_sha256=RESULT_SHA256,
        replay_signature_sha256=OUTER_SIGNATURE,
        nested_result_bytes=nested_bytes,
        nested_result_sha256=NESTED_SHA256,
        nested_replay_signature_sha256=NESTED_SIGNATURE,
        source_commit=SOURCE,
        passed=True,
        tracked_selection_execution_count=1,
    )
    assert reconstructed.passed is True
    assert deep_checks == ["selection"]


def test_source_commits_hashes_orders_and_execution_count_are_exact() -> None:
    payload = json.loads(result_bytes())
    assert payload["schema"] == "language-realization-factorial-selection-v1"
    assert payload["status"] == "selection_mechanics_passed"
    assert payload["source_commit"] == SOURCE
    assert payload["phase15b_fixture_freeze_commit"] == "1fc6afec8593168476a8666dac2c3f9af2b93b46"
    assert payload["phase15c_evaluator_implementation_commit"] == "cec7f9677e05f295e94f69c32f98df9d4b5eb213"
    assert payload["phase15c_reviewed_source_anchor_commit"] == "24d315334059273543442d9fb13a63487761a1da"
    assert payload["phase15d_protocol_commit"] == "44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916"
    assert payload["phase15d_wrapper_implementation_commit"] == "529a37bbd1305102f690ddba3776313ffd211036"
    assert payload["manifest_sha256"] == study.AUTHORITATIVE_MANIFEST_SHA256
    assert payload["development_sha256"] == study.AUTHORITATIVE_DEVELOPMENT_SHA256
    assert payload["selection_sha256"] == study.AUTHORITATIVE_SELECTION_SHA256
    assert payload["tracked_selection_execution_count"] == 1
    assert payload["condition_order"] == ["L00", "L10", "L01", "L11", "LM"]
    assert payload["soft_metric_order"] == list(study.SOFT_METRICS)
    assert payload["hard_metric_order"] == list(study.HARD_METRICS)
    assert payload["contrast_order"] == list(study.CONTRAST_ORDER)
    assert payload["selection_gate_order"] == list(study.SELECTION_GATE_ORDER)


def test_all_condition_metrics_and_applicable_counts_are_frozen() -> None:
    payload = json.loads(result_bytes())
    assert payload["condition_metrics"] == {
        condition: {
            "applicable_counts": APPLICABLE_COUNTS,
            "hard_failure_count": 0,
            "metric_means": EXPECTED_MEANS[condition],
        }
        for condition in ("L00", "L01", "L10", "L11", "LM")
    }
    assert payload["nested_aggregate"]["condition_metrics"] == payload["condition_metrics"]
    for condition in ("L00", "L10", "L01", "L11"):
        for metric in study.HARD_METRICS:
            assert payload["condition_metrics"][condition]["metric_means"][metric] == 1.0
    assert payload["condition_metrics"]["LM"]["metric_means"]["echo_fit"] == 1.0 / 24.0


def test_contrasts_and_both_cluster_intervals_are_frozen() -> None:
    payload = json.loads(result_bytes())
    assert payload["case_level_contrast_means"] == CONTRASTS
    assert payload["complete_group_bootstrap"] == {
        "draws": 500,
        "intervals": GROUP_INTERVALS,
        "seed": 2026072101,
        "unit": "complete_group_with_five_candidates_atomic",
    }
    assert payload["hierarchical_session_bootstrap"] == {
        "draws": 500,
        "intervals": SESSION_INTERVALS,
        "seed": 2026072102,
        "unit": "group_then_nested_session_with_five_candidates_atomic",
    }
    nested = payload["nested_aggregate"]
    assert nested["case_level_contrast_means"] == CONTRASTS
    assert nested["complete_group_bootstrap"] == payload["complete_group_bootstrap"]
    assert nested["hierarchical_session_bootstrap"] == payload["hierarchical_session_bootstrap"]


def test_all_twelve_gates_counts_silence_and_status_pass() -> None:
    payload = json.loads(result_bytes())
    assert payload["passed"] is True
    assert len(payload["selection_gates"]) == 12
    assert payload["selection_gates"] == {name: True for name in study.SELECTION_GATE_ORDER}
    assert payload["case_count"] == 48
    assert payload["group_count"] == 4
    assert payload["session_count"] == 12
    assert payload["silence_case_count"] == 2
    assert payload["silence_candidate_count"] == 10
    assert payload["silence_parity_count"] == 10
    assert payload["nested_aggregate"]["selection_gates"] == payload["selection_gates"]
    assert payload["nested_aggregate"]["tracked_selection_executed"] is True
    assert payload["nested_aggregate"]["exact_inputs_verified"] is True


def test_privacy_zero_calls_and_final_zero_access_are_exact() -> None:
    payload = json.loads(result_bytes())
    assert payload["aggregate_privacy_verified"] is True
    assert payload["exact_nested_replay_verified"] is True
    assert payload["exact_outer_replay_verified"] is True
    assert wrapper._aggregate_privacy_safe(payload) is True
    assert payload["real_chat_used"] is False
    assert payload["human_preference_evidence"] is False
    assert payload["runtime_integration"] is False
    for name in wrapper._ZERO_CALL_FIELDS:
        assert type(payload[name]) is int and payload[name] == 0
    for name in wrapper._FINAL_ZERO_FIELDS:
        assert type(payload[name]) is int and payload[name] == 0
    rendered = result_bytes().decode("ascii")
    for forbidden in (
        "case_id",
        "group_key",
        "session_key",
        "current_message",
        "recent_human_phrase",
        '"candidate":',
        '"candidates":',
        "prompt",
        "http://",
        "https://",
        "/home/",
        "/root/",
    ):
        assert forbidden not in rendered


def test_selection_and_development_numbers_match_because_of_authored_symmetry_only() -> None:
    payload = json.loads(result_bytes())
    development = json.loads(study.evaluate_development().result_bytes)
    for field in (
        "condition_metrics",
        "case_level_contrast_means",
        "complete_group_bootstrap",
        "hierarchical_session_bootstrap",
    ):
        assert payload[field] == development[field]
    # This regression pins bytes only. It deliberately makes no human,
    # cross-group, model-generation or natural-traffic generalization claim.
    assert payload["evidence_kind"] == "source_bound_invented_authored_language_mechanics_only"
    assert payload["human_preference_evidence"] is False
