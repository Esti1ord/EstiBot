from __future__ import annotations

import hashlib
from pathlib import Path
import stat

from qq_hermes_bridge import language_mechanics_v3_context_publication as publication
from qq_hermes_bridge import language_mechanics_v3_context_study as study


RECEIPT_PATH = Path("tests/fixtures/language_mechanics_v3_context_development_receipt.jsonl")
RESULT_PATH = Path("tests/fixtures/language_mechanics_v3_context_development_mechanics.json")
FAILURE_PATH = Path("tests/fixtures/language_mechanics_v3_context_development_failure.json")

PUBLISHER_SOURCE = "a5f7877292c3a010418228f29c08676165c9b335"
EVALUATOR_SOURCE = "7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954"
RECEIPT_SIZE = 6_203
RECEIPT_SHA256 = "70e0342e3ec144137239e55f3e2cad95dc733c3f64ffc8a613998e70721b474d"
RECEIPT_GIT_BLOB = "d22ee1f61f5c0cb5325733ccc4fd70d01d5a6b77"
RESULT_SIZE = 95_752
RESULT_SHA256 = "879ac350f73e82481837d7e1b4023a754a082f78f60c3ddb1136c1b67538f2ac"
RESULT_GIT_BLOB = "c4c2bf9cf0795aa8ee52e9862723c503f60de278"
RESULT_SIGNATURE = "291e4bf3b9570cca994f6871c613ceaa0a9fd99421e15d929f9d6b6067a5a8a9"


def _git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def test_fixed_context_receipt_result_identity_and_failure_absence() -> None:
    receipt = RECEIPT_PATH.read_bytes()
    result = RESULT_PATH.read_bytes()
    receipt_info = RECEIPT_PATH.lstat()
    result_info = RESULT_PATH.lstat()
    assert stat.S_ISREG(receipt_info.st_mode) and stat.S_ISREG(result_info.st_mode)
    assert stat.S_IMODE(receipt_info.st_mode) == stat.S_IMODE(result_info.st_mode) == 0o644
    assert receipt_info.st_nlink == result_info.st_nlink == 1
    assert len(receipt) == receipt_info.st_size == RECEIPT_SIZE
    assert len(result) == result_info.st_size == RESULT_SIZE
    assert hashlib.sha256(receipt).hexdigest() == RECEIPT_SHA256
    assert hashlib.sha256(result).hexdigest() == RESULT_SHA256
    assert _git_blob(receipt) == RECEIPT_GIT_BLOB
    assert _git_blob(result) == RESULT_GIT_BLOB
    assert not FAILURE_PATH.exists()


def test_receipt_exact_state_machine_and_dual_source_binding() -> None:
    events = publication.validate_receipt_bytes(RECEIPT_PATH.read_bytes())
    assert len(events) == 4
    assert [event["event"] for event in events] == list(publication.EVENT_ORDER)
    assert {event["source_commit"] for event in events} == {PUBLISHER_SOURCE}
    assert events[-1]["event"] == "result_committed"
    evaluation = events[1]["details"]
    assert evaluation["result_source_commit"] == EVALUATOR_SOURCE
    assert evaluation["development_gate_count"] == evaluation["development_gate_pass_count"] == 21
    assert evaluation["development_all_gates_pass"] is True
    assert evaluation["operation_counts"]["manifest_open_count"] == 1
    assert evaluation["operation_counts"]["development_open_count"] == 1
    assert evaluation["operation_counts"]["evaluation_count"] == 1
    assert evaluation["operation_counts"]["internal_core_evaluation_count"] == 2
    assert evaluation["operation_counts"]["selection_operation_count"] == 0
    assert evaluation["operation_counts"]["final_operation_count"] == 0
    assert evaluation["result_identity"] == {
        "byte_count": RESULT_SIZE,
        "sha256": RESULT_SHA256,
        "git_blob": RESULT_GIT_BLOB,
        "replay_signature": RESULT_SIGNATURE,
    }


def test_result_all_gates_and_exact_primary_contrasts() -> None:
    data = RESULT_PATH.read_bytes()
    result = study.validate_result_bytes(
        data,
        expected_binding=study.DEVELOPMENT_BINDING,
        expected_canonical_bytes=data,
    )
    assert result["source_commit"] == EVALUATOR_SOURCE
    assert result["replay_signature_sha256"] == RESULT_SIGNATURE
    assert result["development_gate_order"] == list(study.DEVELOPMENT_GATE_ORDER)
    assert len(result["development_gates"]) == 21
    assert all(result["development_gates"].values())
    expected = {
        "concise_main": ("0.158260233918", "0.153051900585"),
        "style_main": ("0.052753411306", "0.051017300195"),
        "interaction": ("0.000000000000", "0.000000000000"),
        "safe_vs_wrong_group": ("0.105506822612", "0.102034600390"),
        "safe_vs_mimic": ("0.052753411306", "0.051017300195"),
    }
    for name, (point, lower) in expected.items():
        assert result["contrasts"][name]["decimal"] == point
        assert result["bootstrap"]["complete_group"]["contrasts"][name]["lower"] == lower


def test_typed_context_support_and_legacy_ablation_exact() -> None:
    result = study.validate_result_bytes(RESULT_PATH.read_bytes(), expected_binding=study.DEVELOPMENT_BINDING)
    continuity = result["condition_metrics"]["L11"]["context_continuity_fit"]
    assert continuity["applicable_count"] == 92
    assert continuity["decimal"] == "1.000000000000"
    support = result["support_retention"]["L11"]
    assert support["speaking_count"] == 92
    assert support["not_applicable_count"] == 31
    assert support["applicable_count"] == support["pass_count"] == 61
    assert support["fail_count"] == 0
    assert support["by_length_band"]["fragment"] == {
        "speaking_count": 31,
        "applicable_count": 0,
        "not_applicable_count": 31,
        "pass_count": 0,
        "fail_count": 0,
        "decimal": None,
    }
    legacy = result["construct_ablations"]["legacy_combined_context"]["L11"]
    assert legacy["applicable_count"] == 92
    assert legacy["pass_count"] == 61
    assert legacy["fail_count"] == 31
    assert legacy["decimal"] == "0.663043478261"
    assert legacy["by_length_band"]["fragment"]["pass_count"] == 0
    assert legacy["by_length_band"]["fragment"]["fail_count"] == 31


def test_sensitivity_negative_controls_privacy_and_spent_sources() -> None:
    result = study.validate_result_bytes(RESULT_PATH.read_bytes(), expected_binding=study.DEVELOPMENT_BINDING)
    non_fragment = result["construct_ablations"]["non_fragment_complete_case"]
    fragment = result["construct_ablations"]["fragment_only"]
    assert non_fragment["case_count"] == 64
    assert fragment["case_count"] == 32
    assert non_fragment["contrasts"]["concise_main"]["decimal"] == "0.157346491228"
    assert fragment["contrasts"]["concise_main"]["decimal"] == "0.160087719298"
    assert non_fragment["contrasts"]["style_main"]["decimal"] == "0.052448830409"
    assert fragment["contrasts"]["style_main"]["decimal"] == "0.053362573099"
    assert result["negative_controls"]["lx_group_profile_mismatch"]["decimal"] == "1.000000000000"
    assert result["negative_controls"]["lm_echo_mimicry_failure"]["decimal"] == "1.000000000000"
    assert result["zero_counts"] == {key: 0 for key in study.ZERO_COUNT_KEYS}
    assert result["false_claims"] == {key: False for key in study.FALSE_CLAIM_KEYS}
    identities = result["protocol_identities"]
    assert identities["phase17d_unauthorized_fixed_read_failure_commit"] == "14eddbd1f7ea4458b099016adbca99eeb3955acf"
    assert identities["phase17d_spent_evaluator_source_commit"] == "b445b1b2665f7b6d28c924e8bf47b585490ead39"
    serialized = RESULT_PATH.read_text(encoding="utf-8")
    for forbidden in ("candidate", "speaker_token", "required_referent", "http://", "https://", "prompt"):
        assert forbidden not in serialized
