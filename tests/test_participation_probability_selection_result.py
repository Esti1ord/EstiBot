import hashlib
import json
import os
from pathlib import Path

from qq_hermes_bridge import participation_probability as probability
from qq_hermes_bridge import participation_probability_final_study as final_study


ROOT = Path(__file__).parent / "fixtures"
PARAMETER_PATH = ROOT / "participation_probability_parameters.json"
RESULT_PATH = ROOT / "participation_probability_selection_result.json"
PARAMETER_SHA256 = "ed06731acd2d7998241cfaaf75a1319b399d985ca61a5e7713122edd77ba53d8"
RESULT_SHA256 = "dface29de1a589b06ce0cf807aab4f6c2ffc677ee3c4b1b3798ef370f14030ff"
SOURCE_COMMIT = "da93d5c74fdd408cbb61ade3c52e8998aff907fc"
SELECTION_SIGNATURE = "0da557ef05b7f0ad9f64ddef0dfd005db4c03ecbc786dcf5e570e98ba2ec3830"


def _payloads():
    parameter_raw = PARAMETER_PATH.read_bytes()
    result_raw = RESULT_PATH.read_bytes()
    return parameter_raw, json.loads(parameter_raw), result_raw, json.loads(result_raw)


def _walk_floats(value):
    if type(value) is float:
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _walk_floats(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_floats(item)


def _walk_keys(value):
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _walk_keys(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_keys(item)


def test_negative_selection_parameter_and_result_bytes_hashes_and_anchors_are_exact():
    parameter_raw, parameter, result_raw, result = _payloads()

    assert hashlib.sha256(parameter_raw).hexdigest() == PARAMETER_SHA256
    assert hashlib.sha256(result_raw).hexdigest() == RESULT_SHA256
    assert result["status"] == "selection_failed"
    assert result["selection_passed"] is False
    assert result["source_commit"] == SOURCE_COMMIT
    assert parameter["source_commit"] == SOURCE_COMMIT
    assert result["parameter_sha256"] == PARAMETER_SHA256
    assert result["selection_signature"] == SELECTION_SIGNATURE
    assert result["reload_recompute_verified"] is True
    assert result["selection_executed"] is True
    assert result["final_accessed"] is False
    assert result["external_calls"] == 0


def test_parameter_is_canonical_12_digit_binary_extended_and_roundtrips_without_change():
    parameter_raw, parameter, _result_raw, _result = _payloads()

    assert probability.reload_parameter_payload(parameter_raw) == parameter
    assert json.dumps(parameter, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() == parameter_raw
    assert all(value == round(value, probability.SERIALIZATION_ROUND_DIGITS) for value in _walk_floats(parameter))
    assert parameter["selected_l2"] == 0.0
    assert len(parameter["feature_order"]) == 75
    assert "binary_coefficients" in parameter
    assert "binary_intercept" in parameter
    assert "binary_class_calibrator" in parameter


def test_all_selection_gates_and_key_negative_metrics_are_pinned():
    _parameter_raw, _parameter, _result_raw, result = _payloads()

    assert result["selection_gates"] == {
        "brier_and_nll_noninferior_to_c2": True,
        "c7_risk_coverage_weakly_dominates_c1": False,
        "high_risk_false_speak_nonincrease_vs_c0": True,
        "maximum_high_risk_ece": False,
        "maximum_multiclass_top_label_ece": True,
        "maximum_precision_recall_drop_vs_c0": True,
        "minimum_ambiguous_abstention": True,
        "minimum_coverage": True,
        "minimum_speak_brier_gain_vs_c1": True,
        "minimum_useful_recall": True,
        "phase09_hash_legacy_runtime_parity": True,
        "probability_head_nondegeneracy": False,
    }
    c7 = result["conditions"]["c7_full"]
    assert c7["action"] == {
        "ambiguous_abstention": 1.0,
        "confusion": {"ambiguous->abstain": 50, "silence->silence": 50, "speak->speak": 50},
        "coverage": 0.666667,
        "f0_5": 1.0,
        "high_risk_false_speak": 0.0,
        "precision": 1.0,
        "recall": 1.0,
        "selective_error": 0.0,
        "useful_miss": 0.0,
    }
    assert c7["probability"]["class"]["top_label_ece"] == 0.005245
    assert c7["probability"]["class"]["multiclass_brier"] == 0.000102
    assert c7["probability"]["class"]["nll"] == 0.005274
    assert c7["probability"]["risk"] == {
        "auprc": 0.348847,
        "brier": 0.276438,
        "ece": 0.105016,
        "mce": 0.771702,
        "nll": 0.822835,
        "reliability": c7["probability"]["risk"]["reliability"],
    }
    assert result["risk_coverage"]["c7_weakly_dominates_c1"] is False
    assert result["hard_gate_claim"] == {
        "recall_loss_within_0_02": True,
        "strictly_lower_high_risk_false_speak_than_c6": False,
    }


def test_eight_conditions_six_contrasts_diagnostics_bootstrap_and_aggregate_privacy_are_frozen():
    _parameter_raw, parameter, _result_raw, result = _payloads()

    assert len(result["conditions"]) == 8
    assert [item["id"] for item in result["contrasts"]] == [
        "full_vs_raw_components", "calibrated_vs_uncalibrated",
        "full_vs_no_ambiguity", "full_vs_no_risk_head",
        "full_vs_no_hard_gates", "full_vs_deterministic_control",
    ]
    assert set(result["diagnostics"]) == {"family", "strata", "subtype", "risk_stratum"}
    assert set(result["bootstrap_intervals"]) == {item["id"] for item in result["contrasts"]}
    assert result["conditions"]["c6_no_social_hard_gates"]["action"]["coverage"] == 0.333333
    assert result["conditions"]["c6_no_social_hard_gates"]["action"]["high_risk_false_speak"] == 0.0
    assert result["diagnostics"]["family"]["rejection"]["c7_full:silence"] == 10
    assert result["diagnostics"]["family"]["rejection"]["c6_no_social_hard_gates:abstain"] == 10
    forbidden_keys = {"case_id", "speaker", "session", "template_id", "semantic_fingerprint", "raw_text", "message", "prompt", "url"}
    assert forbidden_keys.isdisjoint(_walk_keys(result))
    assert forbidden_keys.isdisjoint(_walk_keys(parameter))


def test_phase10c_remains_parameter_unpinned_before_any_final_access(monkeypatch):
    calls = []

    def forbidden(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("final path accessed")

    monkeypatch.setattr(Path, "stat", forbidden)
    monkeypatch.setattr(Path, "open", forbidden)
    monkeypatch.setattr(Path, "read_bytes", forbidden)
    monkeypatch.setattr(Path, "read_text", forbidden)
    monkeypatch.setattr(os, "open", forbidden)
    assert final_study.AUTHORITATIVE_PARAMETER_HASH is None
    result = final_study.evaluate_files("forbidden-final", "manifest", "amendment", "parameters")
    assert result["failures"] == ["probability_final_study:parameter_unpinned"]
    assert result["final_accessed"] is False
    assert calls == []
