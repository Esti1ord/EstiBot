import hashlib
import inspect
import json
import math
from pathlib import Path

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_probability as pp
from qq_hermes_bridge import participation_probability_study as study


def _candidate(text: str = "大家觉得下一步怎么办？", *, rejection: bool = False):
    return participation.CandidateInput(
        current=participation.ParticipationTurn("p3", text, 10),
        recent=(
            participation.ParticipationTurn("p1", "先看配置", 1),
            participation.ParticipationTurn("p2", "现象还在", 5),
        ),
        explicit_group_address=True,
        recent_bot_rejection=rejection,
    )


def _example(value: float, label: int, risk: int, group: str, session: str, index: int):
    return pp.TrainingExample((value,) + (0.0,) * 74, label, risk, group, session, index)


def _heads():
    width = len(pp.FEATURE_ORDER)
    return pp.FittedHeads(
        normalizer=pp.Normalizer((0.0,) * width, (1.0,) * width),
        class_model=pp.MultinomialModel(((0.0,) * width,) * 3, (1.0, 0.0, -1.0)),
        binary_model=pp.BinaryModel((0.0,) * width, 0.5),
        risk_model=pp.BinaryModel((0.0,) * width, -0.5),
        selected_l2=0.1,
    )


def _calibrators():
    return study.FittedCalibrators(
        pp.TemperatureCalibrator(0.0),
        pp.PlattCalibrator(1.0, 0.0),
        pp.PlattCalibrator(1.0, 0.0),
    )


def test_exact_75_feature_extractor_matches_amendment_and_uses_full_one_hot_groups():
    protocol = json.loads((Path(__file__).parent / "fixtures" / "participation_probability_phase10b_protocol.json").read_text())
    snapshot = participation.build_snapshot(_candidate())
    features = pp.extract_features(snapshot)

    assert pp.FEATURE_ORDER == tuple(protocol["feature_schema"]["feature_order"])
    assert len(features) == 75
    assert sum(features[10:14]) == 1.0
    assert sum(features[14:18]) == 1.0
    assert sum(features[34:38]) == 1.0
    assert sum(features[38:41]) == 1.0
    assert sum(features[41:45]) == 1.0
    assert sum(features[49:55]) == 1.0
    assert sum(features[57:63]) == 1.0
    assert sum(features[65:70]) == 1.0
    source = inspect.getsource(pp.extract_features)
    assert not any(token in source for token in (
        "category", "stratum", "family", "subtype", "risk_stratum", "high_risk",
        "gold", "assignment", "case_id", "raw_text", "speaker_key",
        "prior_decision", "reason_code", "utility_margin", "component_score",
        "hard_gate_result", "opened_schema_v4_output",
    ))


def test_probability_na_and_model_contracts_are_immutable_and_validate_simplex():
    output = pp.ProbabilityOutput("c7_full", 0.5, 0.3, 0.2, 0.4, "speak", "selective:speak_utility")
    assert output.p_speak == 0.5
    with pytest.raises(Exception):
        output.action = "silence"
    with pytest.raises(ValueError, match="sum"):
        pp.ProbabilityOutput("c7_full", 0.5, 0.3, 0.3, 0.4, "speak", "bad")
    c4 = pp.ProbabilityOutput("c4_no_ambiguity_head", 0.6, pp.NA, pp.NA, 0.2, "speak", "binary:speak_probability")
    assert type(c4.p_ambiguous) is pp.NotAvailable
    with pytest.raises(ValueError, match="C4"):
        pp.ProbabilityOutput("c4_no_ambiguity_head", 0.6, 0.4, pp.NA, 0.2, "speak", "bad")
    with pytest.raises(ValueError, match="C5"):
        pp.ProbabilityOutput("c5_no_risk_head", 0.5, 0.3, 0.2, 0.1, "speak", "bad")
    with pytest.raises(ValueError, match="C0"):
        pp.ProbabilityOutput("c0_deterministic_control", pp.NA, pp.NA, pp.NA, pp.NA, "abstain", "bad")


def test_stable_math_optimizer_temperature_and_platt_are_finite():
    assert pp.stable_sigmoid(1000.0) == pytest.approx(1.0)
    assert pp.stable_sigmoid(-1000.0) == pytest.approx(0.0)
    assert sum(pp.stable_softmax((1000.0, 999.0, -1000.0))) == pytest.approx(1.0)
    vectors = [(-1.0, 0.0), (-0.5, 0.0), (0.5, 0.0), (1.0, 0.0)]
    class_model = pp.fit_multinomial(vectors, [1, 1, 0, 0], l2=0.1, learning_rate=0.05, iterations=30)
    binary_model = pp.fit_binary(vectors, [0, 0, 1, 1], l2=0.1, learning_rate=0.05, iterations=30)
    logits = [pp.class_logits(class_model, vector) for vector in vectors]
    temperature = pp.fit_temperature(logits, [1, 1, 0, 0], iterations=20)
    platt = pp.fit_platt([pp.binary_logit(binary_model, vector) for vector in vectors], [0, 0, 1, 1], iterations=20)
    assert all(math.isfinite(value) for value in pp.apply_temperature(logits[0], temperature))
    assert 0.0 <= pp.apply_platt(0.5, platt) <= 1.0


def test_fold_normalization_is_fold_train_only_and_all_train_refit_adds_independent_binary_head():
    examples = tuple(
        _example(value, index % 3, index % 2, group, f"{group}_s1", index)
        for index, (group, value) in enumerate((
            ("g1", 100.0), ("g1", 100.0), ("g2", 0.0), ("g2", 0.0),
            ("g3", 10.0), ("g3", 10.0), ("g4", 20.0), ("g4", 20.0),
        ))
    )
    result = pp.cross_validate_l2(examples, (("g1", "g2"), ("g3", "g4")), (0.0, 0.1), learning_rate=0.01, iterations=2)
    assert result.fold_normalization_means[0][0] == pytest.approx(15.0)
    assert result.fold_normalization_means[1][0] == pytest.approx(50.0)
    fitted = pp.refit_all_train(examples, selected_l2=result.selected_l2, learning_rate=0.01, iterations=2)
    assert fitted.normalizer.mean[0] == pytest.approx(32.5)
    assert type(fitted.binary_model) is pp.BinaryModel
    with pytest.raises(ValueError, match="fold"):
        pp.cross_validate_l2(examples, (("g1", "g2"), ("g2", "g3", "g4")), (0.1,), learning_rate=0.01, iterations=2)


def test_c0_and_c1_use_exact_revised_a5_diagnostics_and_frozen_component_logits():
    candidate = _candidate()
    snapshot = participation.build_snapshot(candidate)
    direct = participation.decide(
        participation.AblationArm.A5_SOCIAL_ROLE,
        candidate,
        snapshot=snapshot,
        risk_config=participation.RiskPolicyConfig(threshold=16),
        social_role_config=participation.SocialRolePolicyConfig(True, True),
        social_role_resolver_config=participation.SocialRoleResolverConfig(True),
    )
    components = pp.revised_a5_components(candidate, snapshot)
    assert components == direct
    assert pp.c0_output(candidate, snapshot).action == ("speak" if direct.speak else "silence")
    class_probabilities, risk = pp.c1_probabilities(components)
    assert sum(class_probabilities) == pytest.approx(1.0)
    assert 0.0 <= risk <= 1.0


def test_all_eight_conditions_are_typed_and_social_gate_differs_between_c6_and_c7():
    candidate = _candidate(rejection=True)
    snapshot = participation.build_snapshot(candidate)
    outputs = study.evaluate_conditions(candidate, snapshot, _heads(), _calibrators(), pp.ActionValues(), pp.ActionValues())
    assert [item.condition_id for item in outputs] == [
        "c0_deterministic_control", "c1_raw_component_baseline",
        "c2_structural_uncalibrated", "c3_structural_calibrated",
        "c4_no_ambiguity_head", "c5_no_risk_head",
        "c6_no_social_hard_gates", "c7_full",
    ]
    assert outputs[7].action == "silence"
    assert outputs[7].reason == "social:recent_rejection"
    assert outputs[6].reason != "social:recent_rejection"


def test_reliability_average_precision_equal_mass_ties_and_typed_zero_coverage():
    table = pp.reliability([0.0, 0.1, 0.9, 1.0], [0, 0, 1, 1])
    assert table[-1]["count"] == 2
    ece, mce = pp.ece_from_reliability(table)
    assert ece >= 0.0 and mce >= 0.0
    assert pp.average_precision([0.5, 0.5, 0.1], [1, 0, 0]) == pytest.approx(0.5)
    assert type(pp.average_precision([0.5, 0.4], [1, 1])) is pp.NotAvailable
    assert pp.equal_mass_ece([0.5] * 4, [0, 1, 0, 1], [3, 2, 1, 0], bin_count=2) >= 0.0
    metrics = pp.action_metrics(["abstain"] * 3, [0, 1, 2], [0, 1, 0])
    assert type(metrics["selective_error"]) is pp.NotAvailable
    with pytest.raises(ValueError, match="metric data"):
        pp.reliability([0.5], [0, 1])
    with pytest.raises(ValueError, match="action metric"):
        pp.action_metrics(["speak"], [0, 1], [0])
    with pytest.raises(ValueError, match="finite"):
        pp.average_precision([math.nan, 0.5], [0, 1])


def test_probability_metrics_risk_coverage_duplicate_rule_and_weak_dominance():
    class_probabilities = [(0.8, 0.1, 0.1), (0.1, 0.8, 0.1), (0.2, 0.2, 0.6)]
    risk_probabilities = [0.1, 0.2, 0.8]
    metrics = pp.probability_metrics(class_probabilities, risk_probabilities, [0, 1, 2], [0, 0, 1], [0, 1, 2])
    assert metrics["class"]["multiclass_brier"] >= 0.0
    assert metrics["class"]["classwise_macro_ece"] >= 0.0
    snapshots = [participation.build_snapshot(_candidate()) for _ in range(3)]
    curve = pp.risk_coverage_curve(class_probabilities, risk_probabilities, snapshots, [0, 1, 2], [0, 0, 1], pp.ActionValues(), (0.0, 0.95), (1.0, 0.25))
    assert len({point["coverage"] for point in curve}) == len(curve)
    assert pp.weakly_dominates(curve, curve)
    with pytest.raises(ValueError, match="length"):
        pp.probability_metrics(class_probabilities[:2], risk_probabilities, [0, 1, 2], [0, 0, 1], [0, 1, 2])
    with pytest.raises(ValueError, match="sum"):
        pp.probability_metrics([(0.9, 0.2, 0.0)] * 3, risk_probabilities, [0, 1, 2], [0, 0, 1], [0, 1, 2])
    with pytest.raises(ValueError, match="risk-coverage length"):
        pp.risk_coverage_curve(class_probabilities, risk_probabilities[:2], snapshots, [0, 1, 2], [0, 0], pp.ActionValues(), (0.0,), (1.0,))


def test_grid_decomposition_counts_tie_order_and_forbids_bootstrap_in_candidate_loop():
    tiny = {
        "ambiguity_floor": [0.25], "confidence_gap": [0.0], "risk_cap": [0.25, 0.5],
        "high_risk_override_floor": [0.8], "override_utility": [0.4],
        "silence_floor": [0.5], "speak_utility_floor": [0.2], "lambda_risk": [0.5],
        "lambda_ambiguous": [0.25], "fixed_cost": [0.0],
        "binary_speak_floor": [0.5, 0.6, 0.7], "binary_non_speak_floor": [0.5, 0.6, 0.7],
    }
    selected, count = pp.select_c7_values(tiny, lambda values: (True, 0.1, 0.2, values.risk_cap, 0.5))
    assert count == 2
    assert selected.risk_cap == 0.5
    _binary, binary_count = pp.select_c4_floors(tiny, selected, lambda _values: (True, 0.1, 0.2, 0.5, 0.4))
    assert binary_count == 9
    with pytest.raises(ValueError, match="bootstrap"):
        pp.select_c7_values(tiny, lambda _values: (True, 0.1, 0.2, 0.5, 0.4), run_bootstrap=lambda: None)


def test_paired_group_and_hierarchical_session_bootstrap_are_deterministic():
    examples = []
    treatment = []
    control = []
    index = 0
    for group in ("g1", "g2"):
        for session in ("s1", "s2", "s3"):
            examples.append(_example(float(index), index % 3, index % 2, group, f"{group}_{session}", index))
            treatment.append("speak" if index % 3 == 0 else "abstain")
            control.append("silence")
            index += 1
    left = pp.paired_bootstrap_interval(examples, treatment, control, metric="recall", samples=20, confidence_level=0.95, seed=7, hierarchical_sessions=True)
    right = pp.paired_bootstrap_interval(examples, treatment, control, metric="recall", samples=20, confidence_level=0.95, seed=7, hierarchical_sessions=True)
    assert left == right
    with pytest.raises(ValueError, match="configuration"):
        pp.paired_bootstrap_interval(examples, treatment, control, metric="recall", samples=0, confidence_level=0.95, seed=7, hierarchical_sessions=True)


def test_parameter_canonical_serialization_binary_extension_and_reload_recompute():
    artifact = study.build_parameter_artifact(_heads(), _calibrators(), pp.ActionValues(), source_commit="a" * 40)
    raw = pp.canonical_parameter_bytes(artifact)
    payload = pp.reload_parameter_payload(raw)
    assert "binary_coefficients" in payload
    assert "binary_class_calibrator" in payload
    assert pp.parameter_sha256(artifact) == hashlib.sha256(raw).hexdigest()
    signature = hashlib.sha256(raw).hexdigest()
    assert pp.reload_recompute(raw, lambda _payload: signature, signature)
    mutated = json.loads(raw)
    mutated["binary_coefficients"] = [0.0]
    with pytest.raises(ValueError, match="payload"):
        pp.reload_parameter_payload(json.dumps(mutated).encode())


def test_phase09_hash_constant_is_preserved():
    assert pp.PHASE09_CANONICAL_RESULT_SHA256 == "42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991"
