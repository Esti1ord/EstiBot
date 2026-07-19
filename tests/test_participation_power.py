from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import participation_power as power


def small_protocol() -> power.PowerProtocol:
    return power.PowerProtocol(
        group_counts=(2, 3),
        sessions_per_group=2,
        windows_per_session=12,
        simulation_replicates=6,
        bootstrap_draws=12,
    )


def test_canonical_protocol_and_scenarios_are_exact() -> None:
    protocol = power.PowerProtocol()
    assert protocol.is_canonical
    assert protocol.group_counts == (4, 6, 8, 10, 12, 16, 20)
    assert protocol.simulation_replicates == 400
    assert protocol.bootstrap_draws == 300
    assert tuple(item.condition_id for item in power.CANONICAL_SCENARIOS) == power.CONDITION_ORDER
    assert power.CANONICAL_SCENARIOS[5].challenger_recall == 0.0
    assert power.CANONICAL_SCENARIOS[6].challenger_false_positive_rate == 0.20


@pytest.mark.parametrize(
    "factory",
    (
        lambda: power.PowerProtocol(group_counts=(True,)),
        lambda: power.PowerProtocol(simulation_replicates=True),
        lambda: power.PowerProtocol(bootstrap_draws=0),
        lambda: power.PowerProtocol(lower_quantile=0.975, upper_quantile=0.025),
        lambda: power.PlanningScenario("P0", True, 0.35, 0.78, 0.20, 0.76, 0.12, 0.08, 0.04),
        lambda: replace(power.CANONICAL_SCENARIOS[0], condition_id="P7"),
        lambda: replace(power.CANONICAL_SCENARIOS[0], group_icc=1.0),
    ),
)
def test_contracts_reject_invalid_or_bool_values(factory) -> None:
    with pytest.raises(power.ParticipationPowerError):
        factory()


def test_metric_contracts_keep_undefined_typed() -> None:
    empty = power.MethodCounts()
    assert power.precision(empty) == power.MetricValue(
        power.MetricStatus.NOT_APPLICABLE, None, 0, 0, "no_predicted_speak"
    )
    assert power.recall(empty).reason == "no_gold_speak"
    assert power.high_risk_false_speak_rate(empty).reason == "no_high_risk_silence"

    observed = power.MethodCounts(
        true_positive=8,
        false_positive=2,
        false_negative=2,
        true_negative=8,
        high_risk_false_positive=1,
        high_risk_negative=4,
    )
    assert power.precision(observed).value == 0.8
    assert power.recall(observed).value == 0.8
    assert power.high_risk_false_speak_rate(observed).value == 0.25


def test_percentile_uses_frozen_linear_interpolation() -> None:
    assert power._percentile([0.0, 1.0], 0.25) == 0.25
    assert power._percentile([0.0, 1.0, 2.0], 0.5) == 1.0


def test_beta_rate_and_seed_are_deterministic() -> None:
    assert power._derived_seed(7, "P0", 4, 0) == power._derived_seed(7, "P0", 4, 0)
    assert power._derived_seed(7, "P0", 4, 0) != power._derived_seed(7, "P0", 4, 1)
    rng_a = power.random.Random(123)
    rng_b = power.random.Random(123)
    assert power._beta_cluster_rate(0.35, 0.08, rng_a) == power._beta_cluster_rate(0.35, 0.08, rng_b)
    assert power._beta_cluster_rate(0.35, 0.0, rng_a) == 0.35


def test_paired_flip_preserves_equal_rate_and_extremes() -> None:
    rng = power.random.Random(1)
    assert power._paired_challenger_decision(True, 0.7, 0.7, rng) is True
    assert power._paired_challenger_decision(False, 0.7, 0.7, rng) is False
    assert power._paired_challenger_decision(True, 0.7, 0.0, rng) is False
    assert power._paired_challenger_decision(False, 0.7, 1.0, rng) is True


def test_simulated_group_and_replicate_are_exactly_replayable() -> None:
    protocol = small_protocol()
    scenario = power.CANONICAL_SCENARIOS[0]
    first = power.simulate_group(
        scenario,
        protocol,
        condition_group_count=2,
        replicate_index=0,
        group_index=0,
    )
    second = power.simulate_group(
        scenario,
        protocol,
        condition_group_count=2,
        replicate_index=0,
        group_index=0,
    )
    assert first == second
    assert sum(first.baseline.as_tuple()[:4]) == 24
    assert sum(first.challenger.as_tuple()[:4]) == 24
    replicate = power.simulate_replicate(scenario, protocol, group_count=2, replicate_index=0)
    assert len(replicate) == 2
    assert replicate[0] == first


def test_bootstrap_resamples_complete_group_aggregates(monkeypatch) -> None:
    protocol = replace(small_protocol(), bootstrap_draws=5)
    groups = (
        power.PairedGroupCounts(
            power.MethodCounts(8, 2, 2, 12, 1, 5),
            power.MethodCounts(8, 1, 2, 13, 0, 5),
        ),
        power.PairedGroupCounts(
            power.MethodCounts(4, 4, 6, 10, 2, 5),
            power.MethodCounts(4, 2, 6, 12, 1, 5),
        ),
    )
    seen_sizes: list[int] = []
    original = power.aggregate_groups

    def recording(items):
        items = tuple(items)
        seen_sizes.append(len(items))
        return original(items)

    monkeypatch.setattr(power, "aggregate_groups", recording)
    result = power.bootstrap_group_intervals(
        groups,
        protocol,
        scenario_id="P0",
        group_count=2,
        replicate_index=0,
    )
    assert result.precision_delta.status is power.MetricStatus.OBSERVED
    assert result.recall_delta.status is power.MetricStatus.OBSERVED
    assert seen_sizes == [2] * 5


def test_partial_undefined_bootstrap_draws_fail_closed_as_typed_missing() -> None:
    protocol = replace(small_protocol(), bootstrap_draws=50)
    empty = power.PairedGroupCounts(
        power.MethodCounts(true_negative=24),
        power.MethodCounts(true_negative=24),
    )
    defined = power.PairedGroupCounts(
        power.MethodCounts(8, 2, 2, 12, 1, 5),
        power.MethodCounts(8, 1, 2, 13, 0, 5),
    )
    result = power.bootstrap_group_intervals(
        (empty, defined),
        protocol,
        scenario_id="P0",
        group_count=2,
        replicate_index=0,
    )
    assert result.precision_delta.status is power.MetricStatus.NOT_APPLICABLE
    assert 0 < result.precision_delta.defined_draws < result.precision_delta.total_draws
    assert result.recall_delta.status is power.MetricStatus.NOT_APPLICABLE


def test_always_silent_fails_recall_and_defined_precision_gates() -> None:
    protocol = small_protocol()
    groups = power.simulate_replicate(
        power.CANONICAL_SCENARIOS[5], protocol, group_count=3, replicate_index=0
    )
    intervals = power.bootstrap_group_intervals(
        groups, protocol, scenario_id="P5", group_count=3, replicate_index=0
    )
    result = power.evaluate_replicate(groups, intervals, protocol)
    assert result.gates["challenger_recall_floor"] is False
    assert result.gates["defined_precision_denominators"] is False
    assert result.advancement_passed is False


def test_null_scenario_keeps_paired_decisions_identical() -> None:
    protocol = small_protocol()
    groups = power.simulate_replicate(
        power.CANONICAL_SCENARIOS[6], protocol, group_count=3, replicate_index=2
    )
    assert all(group.baseline == group.challenger for group in groups)
    intervals = power.bootstrap_group_intervals(
        groups, protocol, scenario_id="P6", group_count=3, replicate_index=2
    )
    result = power.evaluate_replicate(groups, intervals, protocol)
    assert result.precision_delta == 0.0
    assert result.advancement_passed is False


def test_small_condition_summary_is_aggregate_only_and_deterministic() -> None:
    protocol = small_protocol()
    first = power.simulate_condition_group_count(
        power.CANONICAL_SCENARIOS[0], protocol, group_count=2
    )
    second = power.simulate_condition_group_count(
        power.CANONICAL_SCENARIOS[0], protocol, group_count=2
    )
    assert first == second
    assert first["planned_window_count"] == 48
    assert first["replicate_count"] == 6
    rendered = json.dumps(first, sort_keys=True)
    for forbidden in ("message", "participant", "window_id", "group_id", "prompt", "reply"):
        assert forbidden not in rendered


def test_run_contract_detects_payload_forgery() -> None:
    protocol = replace(
        small_protocol(), group_counts=(2,), simulation_replicates=2, bootstrap_draws=3
    )
    run = power.run_invented_power_rehearsal(protocol)
    original = json.loads(run.result_bytes)
    assert original["canonical_configuration"] is False
    assert original["development_override"] is True
    assert original["evidence_kind"] == "invented_development_override_only"
    payload = json.loads(run.result_bytes)
    payload["human_evidence_available"] = True
    forged = power._canonical_bytes(payload)
    with pytest.raises(power.ParticipationPowerError):
        power.PowerPlanningRun(
            forged,
            power.hashlib.sha256(forged).hexdigest(),
            run.replay_signature_sha256,
            run.mechanical_gates_passed,
        )


def test_run_contract_rejects_resigned_numeric_inconsistency() -> None:
    protocol = replace(
        small_protocol(), group_counts=(2,), simulation_replicates=2, bootstrap_draws=3
    )
    run = power.run_invented_power_rehearsal(protocol)
    payload = json.loads(run.result_bytes)
    payload["conditions"][0]["group_results"][0]["joint_advancement_count"] = 1
    payload["replay_signature_sha256"] = power._replay_signature(payload)
    forged = power._canonical_bytes(payload)
    with pytest.raises(power.ParticipationPowerError):
        power.PowerPlanningRun(
            forged,
            power.hashlib.sha256(forged).hexdigest(),
            payload["replay_signature_sha256"],
            run.mechanical_gates_passed,
        )


def test_mechanical_gates_bind_exact_scenario_assumptions() -> None:
    protocol = power.PowerProtocol()
    conditions = [
        {
            "condition_id": scenario.condition_id,
            "assumptions": power._scenario_payload(scenario),
            "group_results": [
                {"group_count": group_count, "joint_advancement_power": 0.0}
                for group_count in protocol.group_counts
            ],
            "recommendation": {"status": "not_reached", "group_count": None},
        }
        for scenario in power.CANONICAL_SCENARIOS
    ]
    assert power._mechanical_gates(protocol, conditions)["exact_condition_and_group_grid"] is True
    conditions[0]["assumptions"]["speak_prevalence"] = 0.36
    assert power._mechanical_gates(protocol, conditions)[
        "exact_condition_and_group_grid"
    ] is False


def test_private_atomic_output_is_0600_and_rejects_symlink(tmp_path: Path) -> None:
    output = tmp_path / "result.json"
    power._write_private_atomic(output, b"{}\n")
    assert output.read_bytes() == b"{}\n"
    assert stat.S_IMODE(output.stat().st_mode) == 0o600

    target = tmp_path / "target.json"
    target.write_text("safe")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    with pytest.raises(power.ParticipationPowerError):
        power._write_private_atomic(link, b"{}\n")
    assert target.read_text() == "safe"


def test_cli_is_inert_before_execute_and_does_not_run_simulation(monkeypatch, capsys) -> None:
    def forbidden(*_args, **_kwargs):
        raise AssertionError("simulation must not run")

    monkeypatch.setattr(power, "run_invented_power_rehearsal", forbidden)
    assert power.main([]) == 2
    assert json.loads(capsys.readouterr().out) == {"status": "invented_planning_not_executed"}
    assert power.main(["--execute-invented-planning", "--output", "never.json"]) == 2
    assert json.loads(capsys.readouterr().out) == {"status": "canonical_rehearsal_not_authorized"}


def test_module_has_no_runtime_or_external_owner_imports() -> None:
    source = Path(power.__file__).read_text()
    for forbidden in (
        "qq_hermes_bridge.runtime",
        "bridge",
        "requests",
        "httpx",
        "tavily",
        "anysearch",
        "onebot",
    ):
        assert forbidden not in source.lower()
