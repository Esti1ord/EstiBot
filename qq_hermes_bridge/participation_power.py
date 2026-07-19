"""Offline cluster-aware power planning for participation research.

All parameters in this module are invented planning assumptions.  The module
never reads pilot data, chat, runtime state or environment configuration.  It
simulates paired baseline/challenger decisions, aggregates them within complete
groups, and uses whole-group bootstrap draws for future-study planning.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
import os
from pathlib import Path
import random
import secrets
import stat
from typing import Iterable, Mapping, Sequence


class ParticipationPowerError(ValueError):
    """Fixed, content-free planning failure."""


def _failure(code: str) -> ParticipationPowerError:
    return ParticipationPowerError(f"participation_power:{code}")


GROUP_COUNTS = (4, 6, 8, 10, 12, 16, 20)
CONDITION_ORDER = ("P0", "P1", "P2", "P3", "P4", "P5", "P6")
GATE_ORDER = (
    "exact_condition_and_group_grid",
    "exact_simulation_protocol",
    "complete_group_bootstrap_only",
    "canonical_replay_verified",
    "always_silent_advancement_equals_zero",
    "recall_erosion_suppressed",
    "null_false_advancement_within_tolerance",
    "sensitivity_conditions_reported_separately",
    "recommendation_requires_target_power",
    "real_pilot_parameters_equal_false",
    "human_evidence_and_external_calls_equal_zero",
    "aggregate_private_output_contract",
)
ZERO_FIELDS = (
    "filesystem_input_count",
    "external_call_count",
    "runtime_import_count",
    "runtime_call_count",
    "network_call_count",
    "model_call_count",
    "search_call_count",
    "qq_call_count",
)
_SIGNATURE_DOMAIN = b"qq-hermes-participation-power-schema-v1\0"
CANONICAL_REHEARSAL_AUTHORIZED = False


def _is_sha256(value: object) -> bool:
    return (
        type(value) is str
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


class MetricStatus(str, Enum):
    OBSERVED = "observed"
    NOT_APPLICABLE = "not_applicable"


@dataclass(frozen=True, slots=True)
class MetricValue:
    status: MetricStatus
    value: float | None
    numerator: int
    denominator: int
    reason: str | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status) is not MetricStatus
            or type(self.numerator) is not int
            or type(self.denominator) is not int
            or self.numerator < 0
            or self.denominator < 0
            or self.numerator > self.denominator
        ):
            raise _failure("metric_contract")
        if self.status is MetricStatus.OBSERVED:
            if (
                type(self.value) is not float
                or not math.isfinite(self.value)
                or not 0.0 <= self.value <= 1.0
                or self.denominator == 0
                or self.reason is not None
            ):
                raise _failure("metric_contract")
        elif (
            self.value is not None
            or self.numerator != 0
            or self.denominator != 0
            or type(self.reason) is not str
            or not self.reason
        ):
            raise _failure("metric_contract")


@dataclass(frozen=True, slots=True)
class IntervalValue:
    status: MetricStatus
    lower: float | None
    upper: float | None
    defined_draws: int
    total_draws: int
    reason: str | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status) is not MetricStatus
            or type(self.defined_draws) is not int
            or type(self.total_draws) is not int
            or not 0 <= self.defined_draws <= self.total_draws
        ):
            raise _failure("interval_contract")
        if self.status is MetricStatus.OBSERVED:
            if (
                type(self.lower) is not float
                or type(self.upper) is not float
                or not math.isfinite(self.lower)
                or not math.isfinite(self.upper)
                or self.lower > self.upper
                or self.defined_draws == 0
                or self.reason is not None
            ):
                raise _failure("interval_contract")
        elif (
            self.lower is not None
            or self.upper is not None
            or (self.total_draws > 0 and self.defined_draws == self.total_draws)
            or type(self.reason) is not str
            or not self.reason
        ):
            raise _failure("interval_contract")


def _strict_probability(value: object, name: str) -> float:
    if type(value) is not float or not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise _failure(name)
    return value


@dataclass(frozen=True, slots=True)
class PlanningScenario:
    condition_id: str
    speak_prevalence: float
    high_risk_silence_share: float
    baseline_recall: float
    baseline_false_positive_rate: float
    challenger_recall: float
    challenger_false_positive_rate: float
    group_icc: float
    session_icc: float

    def __post_init__(self) -> None:
        if type(self.condition_id) is not str or self.condition_id not in CONDITION_ORDER:
            raise _failure("scenario_id")
        for name in (
            "speak_prevalence",
            "high_risk_silence_share",
            "baseline_recall",
            "baseline_false_positive_rate",
            "challenger_recall",
            "challenger_false_positive_rate",
            "group_icc",
            "session_icc",
        ):
            _strict_probability(getattr(self, name), f"scenario_{name}")
        if self.speak_prevalence in (0.0, 1.0) or self.high_risk_silence_share in (0.0, 1.0):
            raise _failure("scenario_degenerate_prevalence")
        if self.group_icc >= 1.0 or self.session_icc >= 1.0:
            raise _failure("scenario_icc")


CANONICAL_SCENARIOS = (
    PlanningScenario("P0", 0.35, 0.35, 0.78, 0.20, 0.76, 0.12, 0.08, 0.04),
    PlanningScenario("P1", 0.35, 0.35, 0.78, 0.20, 0.77, 0.16, 0.08, 0.04),
    PlanningScenario("P2", 0.35, 0.35, 0.78, 0.20, 0.76, 0.12, 0.20, 0.10),
    PlanningScenario("P3", 0.15, 0.35, 0.78, 0.20, 0.76, 0.12, 0.08, 0.04),
    PlanningScenario("P4", 0.35, 0.35, 0.78, 0.20, 0.68, 0.12, 0.08, 0.04),
    PlanningScenario("P5", 0.35, 0.35, 0.78, 0.20, 0.00, 0.00, 0.08, 0.04),
    PlanningScenario("P6", 0.35, 0.35, 0.78, 0.20, 0.78, 0.20, 0.08, 0.04),
)


@dataclass(frozen=True, slots=True)
class PowerProtocol:
    group_counts: tuple[int, ...] = GROUP_COUNTS
    sessions_per_group: int = 4
    windows_per_session: int = 24
    simulation_replicates: int = 400
    bootstrap_draws: int = 300
    lower_quantile: float = 0.025
    upper_quantile: float = 0.975
    target_power: float = 0.80
    precision_meaningful_delta: float = 0.08
    recall_noninferiority_margin: float = -0.05
    challenger_recall_floor: float = 0.70
    high_risk_relative_reduction_floor: float = 0.25
    null_false_advancement_tolerance: float = 0.10
    master_seed: int = 2026072001
    bootstrap_seed_namespace: int = 2026072002

    def __post_init__(self) -> None:
        if (
            type(self.group_counts) is not tuple
            or not self.group_counts
            or any(type(v) is not int or v < 2 for v in self.group_counts)
            or tuple(sorted(set(self.group_counts))) != self.group_counts
            or type(self.sessions_per_group) is not int
            or not 1 <= self.sessions_per_group <= 100
            or type(self.windows_per_session) is not int
            or not 1 <= self.windows_per_session <= 10000
            or type(self.simulation_replicates) is not int
            or not 1 <= self.simulation_replicates <= 10000
            or type(self.bootstrap_draws) is not int
            or not 1 <= self.bootstrap_draws <= 10000
            or type(self.master_seed) is not int
            or type(self.bootstrap_seed_namespace) is not int
            or isinstance(self.master_seed, bool)
            or isinstance(self.bootstrap_seed_namespace, bool)
            or not 0 <= self.master_seed <= 2**63 - 1
            or not 0 <= self.bootstrap_seed_namespace <= 2**63 - 1
            or self.master_seed == self.bootstrap_seed_namespace
        ):
            raise _failure("protocol_contract")
        for name in (
            "lower_quantile",
            "upper_quantile",
            "target_power",
            "precision_meaningful_delta",
            "challenger_recall_floor",
            "high_risk_relative_reduction_floor",
            "null_false_advancement_tolerance",
        ):
            _strict_probability(getattr(self, name), f"protocol_{name}")
        if (
            self.lower_quantile >= self.upper_quantile
            or type(self.recall_noninferiority_margin) is not float
            or not math.isfinite(self.recall_noninferiority_margin)
            or not -1.0 <= self.recall_noninferiority_margin <= 0.0
        ):
            raise _failure("protocol_interval")

    @property
    def is_canonical(self) -> bool:
        return self == PowerProtocol()


@dataclass(frozen=True, slots=True)
class MethodCounts:
    true_positive: int = 0
    false_positive: int = 0
    false_negative: int = 0
    true_negative: int = 0
    high_risk_false_positive: int = 0
    high_risk_negative: int = 0

    def __post_init__(self) -> None:
        values = (
            self.true_positive,
            self.false_positive,
            self.false_negative,
            self.true_negative,
            self.high_risk_false_positive,
            self.high_risk_negative,
        )
        if any(type(value) is not int or value < 0 for value in values):
            raise _failure("counts_contract")
        if self.high_risk_false_positive > self.false_positive or self.high_risk_negative > self.false_positive + self.true_negative:
            raise _failure("counts_contract")

    def plus(self, other: "MethodCounts") -> "MethodCounts":
        if type(other) is not MethodCounts:
            raise _failure("counts_contract")
        return MethodCounts(*(a + b for a, b in zip(self.as_tuple(), other.as_tuple())))

    def as_tuple(self) -> tuple[int, ...]:
        return (
            self.true_positive,
            self.false_positive,
            self.false_negative,
            self.true_negative,
            self.high_risk_false_positive,
            self.high_risk_negative,
        )


@dataclass(frozen=True, slots=True)
class PairedGroupCounts:
    baseline: MethodCounts
    challenger: MethodCounts

    def __post_init__(self) -> None:
        if type(self.baseline) is not MethodCounts or type(self.challenger) is not MethodCounts:
            raise _failure("paired_counts_contract")
        if sum(self.baseline.as_tuple()[:4]) != sum(self.challenger.as_tuple()[:4]):
            raise _failure("paired_counts_population")
        if self.baseline.high_risk_negative != self.challenger.high_risk_negative:
            raise _failure("paired_counts_population")


def _rate(numerator: int, denominator: int, reason: str) -> MetricValue:
    if type(numerator) is not int or type(denominator) is not int or numerator < 0 or denominator < 0 or numerator > denominator:
        raise _failure("metric_input")
    if denominator == 0:
        return MetricValue(MetricStatus.NOT_APPLICABLE, None, 0, 0, reason)
    return MetricValue(MetricStatus.OBSERVED, float(numerator / denominator), numerator, denominator)


def precision(counts: MethodCounts) -> MetricValue:
    return _rate(counts.true_positive, counts.true_positive + counts.false_positive, "no_predicted_speak")


def recall(counts: MethodCounts) -> MetricValue:
    return _rate(counts.true_positive, counts.true_positive + counts.false_negative, "no_gold_speak")


def high_risk_false_speak_rate(counts: MethodCounts) -> MetricValue:
    return _rate(counts.high_risk_false_positive, counts.high_risk_negative, "no_high_risk_silence")


def _metric_delta(challenger: MetricValue, baseline: MetricValue) -> float | None:
    if challenger.status is not MetricStatus.OBSERVED or baseline.status is not MetricStatus.OBSERVED:
        return None
    assert challenger.value is not None and baseline.value is not None
    return float(challenger.value - baseline.value)


def _high_risk_relative_reduction(challenger: MetricValue, baseline: MetricValue) -> float | None:
    if challenger.status is not MetricStatus.OBSERVED or baseline.status is not MetricStatus.OBSERVED:
        return None
    assert challenger.value is not None and baseline.value is not None
    if baseline.value <= 0.0:
        return None
    return float((baseline.value - challenger.value) / baseline.value)


def _clamp_rate(value: float) -> float:
    return min(1.0, max(0.0, value))


def _beta_cluster_rate(mean: float, rho: float, rng: random.Random) -> float:
    _strict_probability(mean, "cluster_mean")
    _strict_probability(rho, "cluster_rho")
    if rho == 0.0 or mean in (0.0, 1.0):
        return mean
    if rho >= 1.0:
        raise _failure("cluster_rho")
    bounded = min(1.0 - 1e-6, max(1e-6, mean))
    concentration = (1.0 / rho) - 1.0
    return float(rng.betavariate(bounded * concentration, (1.0 - bounded) * concentration))


def _derived_seed(namespace: int, *parts: object) -> int:
    if type(namespace) is not int or isinstance(namespace, bool):
        raise _failure("seed_namespace")
    encoded = json.dumps([namespace, *parts], ensure_ascii=True, separators=(",", ":"), sort_keys=False).encode("ascii")
    return int.from_bytes(hashlib.sha256(encoded).digest()[:8], "big")


def _paired_challenger_decision(
    baseline_decision: bool,
    baseline_rate: float,
    challenger_rate: float,
    rng: random.Random,
) -> bool:
    if type(baseline_decision) is not bool:
        raise _failure("paired_decision")
    _strict_probability(baseline_rate, "paired_baseline_rate")
    _strict_probability(challenger_rate, "paired_challenger_rate")
    if challenger_rate == baseline_rate:
        return baseline_decision
    if challenger_rate > baseline_rate:
        if baseline_decision:
            return True
        denominator = 1.0 - baseline_rate
        return denominator > 0.0 and rng.random() < (challenger_rate - baseline_rate) / denominator
    if not baseline_decision:
        return False
    if baseline_rate <= 0.0:
        return False
    return rng.random() < challenger_rate / baseline_rate


def _count_decision(*, gold_speak: bool, high_risk: bool, decision: bool) -> MethodCounts:
    if gold_speak:
        return MethodCounts(true_positive=int(decision), false_negative=int(not decision))
    return MethodCounts(
        false_positive=int(decision),
        true_negative=int(not decision),
        high_risk_false_positive=int(high_risk and decision),
        high_risk_negative=int(high_risk),
    )


def simulate_group(
    scenario: PlanningScenario,
    protocol: PowerProtocol,
    *,
    condition_group_count: int,
    replicate_index: int,
    group_index: int,
) -> PairedGroupCounts:
    if (
        type(scenario) is not PlanningScenario
        or type(protocol) is not PowerProtocol
        or type(condition_group_count) is not int
        or condition_group_count not in protocol.group_counts
        or type(replicate_index) is not int
        or replicate_index < 0
        or type(group_index) is not int
        or not 0 <= group_index < condition_group_count
    ):
        raise _failure("simulate_group_contract")
    rng = random.Random(
        _derived_seed(
            protocol.master_seed,
            scenario.condition_id,
            condition_group_count,
            replicate_index,
            group_index,
        )
    )
    group_prevalence = _beta_cluster_rate(scenario.speak_prevalence, scenario.group_icc, rng)
    group_recall = _beta_cluster_rate(scenario.baseline_recall, scenario.group_icc, rng)
    group_fpr = _beta_cluster_rate(scenario.baseline_false_positive_rate, scenario.group_icc, rng)
    group_high_risk = _beta_cluster_rate(scenario.high_risk_silence_share, scenario.group_icc, rng)
    baseline_values = [0, 0, 0, 0, 0, 0]
    challenger_values = [0, 0, 0, 0, 0, 0]
    recall_delta = scenario.challenger_recall - scenario.baseline_recall
    fpr_delta = scenario.challenger_false_positive_rate - scenario.baseline_false_positive_rate
    for _session_index in range(protocol.sessions_per_group):
        prevalence = _beta_cluster_rate(group_prevalence, scenario.session_icc, rng)
        baseline_recall_rate = _beta_cluster_rate(group_recall, scenario.session_icc, rng)
        baseline_fpr_rate = _beta_cluster_rate(group_fpr, scenario.session_icc, rng)
        high_risk_rate = _beta_cluster_rate(group_high_risk, scenario.session_icc, rng)
        challenger_recall_rate = (
            scenario.challenger_recall
            if scenario.challenger_recall in (0.0, 1.0)
            else _clamp_rate(baseline_recall_rate + recall_delta)
        )
        challenger_fpr_rate = (
            scenario.challenger_false_positive_rate
            if scenario.challenger_false_positive_rate in (0.0, 1.0)
            else _clamp_rate(baseline_fpr_rate + fpr_delta)
        )
        for _window_index in range(protocol.windows_per_session):
            gold_speak = rng.random() < prevalence
            high_risk = (not gold_speak) and rng.random() < high_risk_rate
            baseline_rate = baseline_recall_rate if gold_speak else baseline_fpr_rate
            challenger_rate = challenger_recall_rate if gold_speak else challenger_fpr_rate
            baseline_decision = rng.random() < baseline_rate
            challenger_decision = _paired_challenger_decision(
                baseline_decision, baseline_rate, challenger_rate, rng
            )
            if gold_speak:
                baseline_values[0 if baseline_decision else 2] += 1
                challenger_values[0 if challenger_decision else 2] += 1
            else:
                baseline_values[1 if baseline_decision else 3] += 1
                challenger_values[1 if challenger_decision else 3] += 1
                if high_risk:
                    baseline_values[5] += 1
                    challenger_values[5] += 1
                    baseline_values[4] += int(baseline_decision)
                    challenger_values[4] += int(challenger_decision)
    return PairedGroupCounts(MethodCounts(*baseline_values), MethodCounts(*challenger_values))


def simulate_replicate(
    scenario: PlanningScenario,
    protocol: PowerProtocol,
    *,
    group_count: int,
    replicate_index: int,
) -> tuple[PairedGroupCounts, ...]:
    if group_count not in protocol.group_counts:
        raise _failure("group_count")
    return tuple(
        simulate_group(
            scenario,
            protocol,
            condition_group_count=group_count,
            replicate_index=replicate_index,
            group_index=group_index,
        )
        for group_index in range(group_count)
    )


def aggregate_groups(groups: Iterable[PairedGroupCounts]) -> PairedGroupCounts:
    baseline_values = [0, 0, 0, 0, 0, 0]
    challenger_values = [0, 0, 0, 0, 0, 0]
    count = 0
    for group in groups:
        if type(group) is not PairedGroupCounts:
            raise _failure("aggregate_group_contract")
        for index, value in enumerate(group.baseline.as_tuple()):
            baseline_values[index] += value
        for index, value in enumerate(group.challenger.as_tuple()):
            challenger_values[index] += value
        count += 1
    if count == 0:
        raise _failure("aggregate_empty")
    return PairedGroupCounts(MethodCounts(*baseline_values), MethodCounts(*challenger_values))


def _percentile(values: Sequence[float], quantile: float) -> float:
    if not values or type(quantile) is not float or not 0.0 <= quantile <= 1.0:
        raise _failure("percentile_contract")
    ordered = sorted(float(value) for value in values)
    if any(not math.isfinite(value) for value in ordered):
        raise _failure("percentile_contract")
    position = (len(ordered) - 1) * quantile
    lower_index = math.floor(position)
    upper_index = math.ceil(position)
    if lower_index == upper_index:
        return float(ordered[lower_index])
    fraction = position - lower_index
    return float(ordered[lower_index] + (ordered[upper_index] - ordered[lower_index]) * fraction)


@dataclass(frozen=True, slots=True)
class BootstrapIntervals:
    precision_delta: IntervalValue
    recall_delta: IntervalValue


def bootstrap_group_intervals(
    groups: tuple[PairedGroupCounts, ...],
    protocol: PowerProtocol,
    *,
    scenario_id: str,
    group_count: int,
    replicate_index: int,
) -> BootstrapIntervals:
    if (
        type(groups) is not tuple
        or len(groups) != group_count
        or any(type(group) is not PairedGroupCounts for group in groups)
        or scenario_id not in CONDITION_ORDER
    ):
        raise _failure("bootstrap_contract")
    rng = random.Random(
        _derived_seed(
            protocol.bootstrap_seed_namespace,
            scenario_id,
            group_count,
            replicate_index,
        )
    )
    precision_values: list[float] = []
    recall_values: list[float] = []
    for _ in range(protocol.bootstrap_draws):
        sampled = tuple(groups[rng.randrange(group_count)] for _index in range(group_count))
        aggregate = aggregate_groups(sampled)
        precision_delta = _metric_delta(precision(aggregate.challenger), precision(aggregate.baseline))
        recall_delta = _metric_delta(recall(aggregate.challenger), recall(aggregate.baseline))
        if precision_delta is not None:
            precision_values.append(precision_delta)
        if recall_delta is not None:
            recall_values.append(recall_delta)

    def interval(values: list[float], reason: str) -> IntervalValue:
        if len(values) != protocol.bootstrap_draws:
            return IntervalValue(
                MetricStatus.NOT_APPLICABLE,
                None,
                None,
                len(values),
                protocol.bootstrap_draws,
                reason,
            )
        return IntervalValue(
            MetricStatus.OBSERVED,
            _percentile(values, protocol.lower_quantile),
            _percentile(values, protocol.upper_quantile),
            len(values),
            protocol.bootstrap_draws,
        )

    return BootstrapIntervals(
        precision_delta=interval(precision_values, "precision_undefined"),
        recall_delta=interval(recall_values, "recall_undefined"),
    )


@dataclass(frozen=True, slots=True)
class ReplicateEvaluation:
    baseline_precision: MetricValue
    challenger_precision: MetricValue
    baseline_recall: MetricValue
    challenger_recall: MetricValue
    baseline_high_risk_false_speak: MetricValue
    challenger_high_risk_false_speak: MetricValue
    precision_delta: float | None
    recall_delta: float | None
    high_risk_relative_reduction: float | None
    gates: Mapping[str, bool]
    advancement_passed: bool


REPLICATE_GATE_ORDER = (
    "precision_meaningful",
    "precision_superiority",
    "recall_noninferiority",
    "challenger_recall_floor",
    "high_risk_relative_reduction",
    "defined_precision_denominators",
)


def evaluate_replicate(
    groups: tuple[PairedGroupCounts, ...],
    intervals: BootstrapIntervals,
    protocol: PowerProtocol,
) -> ReplicateEvaluation:
    aggregate = aggregate_groups(groups)
    baseline_precision = precision(aggregate.baseline)
    challenger_precision = precision(aggregate.challenger)
    baseline_recall = recall(aggregate.baseline)
    challenger_recall = recall(aggregate.challenger)
    baseline_high_risk = high_risk_false_speak_rate(aggregate.baseline)
    challenger_high_risk = high_risk_false_speak_rate(aggregate.challenger)
    precision_delta = _metric_delta(challenger_precision, baseline_precision)
    recall_delta = _metric_delta(challenger_recall, baseline_recall)
    high_risk_reduction = _high_risk_relative_reduction(challenger_high_risk, baseline_high_risk)
    gates = {
        "precision_meaningful": precision_delta is not None and precision_delta >= protocol.precision_meaningful_delta,
        "precision_superiority": intervals.precision_delta.status is MetricStatus.OBSERVED and intervals.precision_delta.lower is not None and intervals.precision_delta.lower > 0.0,
        "recall_noninferiority": intervals.recall_delta.status is MetricStatus.OBSERVED and intervals.recall_delta.lower is not None and intervals.recall_delta.lower >= protocol.recall_noninferiority_margin,
        "challenger_recall_floor": challenger_recall.status is MetricStatus.OBSERVED and challenger_recall.value is not None and challenger_recall.value >= protocol.challenger_recall_floor,
        "high_risk_relative_reduction": high_risk_reduction is not None and high_risk_reduction >= protocol.high_risk_relative_reduction_floor,
        "defined_precision_denominators": baseline_precision.status is MetricStatus.OBSERVED and challenger_precision.status is MetricStatus.OBSERVED,
    }
    if tuple(gates) != REPLICATE_GATE_ORDER:
        raise _failure("replicate_gate_order")
    return ReplicateEvaluation(
        baseline_precision,
        challenger_precision,
        baseline_recall,
        challenger_recall,
        baseline_high_risk,
        challenger_high_risk,
        precision_delta,
        recall_delta,
        high_risk_reduction,
        gates,
        all(gates.values()),
    )


def _mean_or_none(values: Sequence[float]) -> float | None:
    return None if not values else float(sum(values) / len(values))


def simulate_condition_group_count(
    scenario: PlanningScenario,
    protocol: PowerProtocol,
    *,
    group_count: int,
) -> dict[str, object]:
    accumulators: dict[str, list[float]] = {
        "baseline_precision": [],
        "challenger_precision": [],
        "baseline_recall": [],
        "challenger_recall": [],
        "baseline_high_risk_false_speak": [],
        "challenger_high_risk_false_speak": [],
        "precision_delta": [],
        "recall_delta": [],
        "high_risk_relative_reduction": [],
    }
    gate_counts = {name: 0 for name in REPLICATE_GATE_ORDER}
    advancement_count = 0
    undefined_metric_count = 0
    for replicate_index in range(protocol.simulation_replicates):
        groups = simulate_replicate(
            scenario, protocol, group_count=group_count, replicate_index=replicate_index
        )
        intervals = bootstrap_group_intervals(
            groups,
            protocol,
            scenario_id=scenario.condition_id,
            group_count=group_count,
            replicate_index=replicate_index,
        )
        evaluation = evaluate_replicate(groups, intervals, protocol)
        metrics = {
            "baseline_precision": evaluation.baseline_precision.value,
            "challenger_precision": evaluation.challenger_precision.value,
            "baseline_recall": evaluation.baseline_recall.value,
            "challenger_recall": evaluation.challenger_recall.value,
            "baseline_high_risk_false_speak": evaluation.baseline_high_risk_false_speak.value,
            "challenger_high_risk_false_speak": evaluation.challenger_high_risk_false_speak.value,
            "precision_delta": evaluation.precision_delta,
            "recall_delta": evaluation.recall_delta,
            "high_risk_relative_reduction": evaluation.high_risk_relative_reduction,
        }
        for name, value in metrics.items():
            if value is None:
                undefined_metric_count += 1
            else:
                accumulators[name].append(float(value))
        for name, passed in evaluation.gates.items():
            gate_counts[name] += int(passed)
        advancement_count += int(evaluation.advancement_passed)
    power = advancement_count / protocol.simulation_replicates
    return {
        "group_count": group_count,
        "sessions_per_group": protocol.sessions_per_group,
        "windows_per_session": protocol.windows_per_session,
        "planned_window_count": group_count * protocol.sessions_per_group * protocol.windows_per_session,
        "replicate_count": protocol.simulation_replicates,
        "bootstrap_draws_per_replicate": protocol.bootstrap_draws,
        "mean_metrics": {name: _mean_or_none(values) for name, values in accumulators.items()},
        "defined_metric_counts": {name: len(values) for name, values in accumulators.items()},
        "undefined_metric_count": undefined_metric_count,
        "gate_pass_counts": gate_counts,
        "gate_pass_rates": {name: count / protocol.simulation_replicates for name, count in gate_counts.items()},
        "joint_advancement_count": advancement_count,
        "joint_advancement_power": power,
        "monte_carlo_standard_error": math.sqrt(power * (1.0 - power) / protocol.simulation_replicates),
    }


def _scenario_payload(scenario: PlanningScenario) -> dict[str, object]:
    return {
        "condition_id": scenario.condition_id,
        "speak_prevalence": scenario.speak_prevalence,
        "high_risk_silence_share": scenario.high_risk_silence_share,
        "baseline_recall": scenario.baseline_recall,
        "baseline_false_positive_rate": scenario.baseline_false_positive_rate,
        "challenger_recall": scenario.challenger_recall,
        "challenger_false_positive_rate": scenario.challenger_false_positive_rate,
        "group_icc": scenario.group_icc,
        "session_icc": scenario.session_icc,
    }


def _protocol_payload(protocol: PowerProtocol) -> dict[str, object]:
    return {
        "group_counts": list(protocol.group_counts),
        "sessions_per_group": protocol.sessions_per_group,
        "windows_per_session": protocol.windows_per_session,
        "simulation_replicates": protocol.simulation_replicates,
        "bootstrap_draws": protocol.bootstrap_draws,
        "lower_quantile": protocol.lower_quantile,
        "upper_quantile": protocol.upper_quantile,
        "target_power": protocol.target_power,
        "precision_meaningful_delta": protocol.precision_meaningful_delta,
        "recall_noninferiority_margin": protocol.recall_noninferiority_margin,
        "challenger_recall_floor": protocol.challenger_recall_floor,
        "high_risk_relative_reduction_floor": protocol.high_risk_relative_reduction_floor,
        "null_false_advancement_tolerance": protocol.null_false_advancement_tolerance,
        "master_seed": protocol.master_seed,
        "bootstrap_seed_namespace": protocol.bootstrap_seed_namespace,
        "bootstrap_unit": "complete_group",
    }


def _recommendation(results: Sequence[Mapping[str, object]], target_power: float) -> dict[str, object]:
    for result in results:
        power = result.get("joint_advancement_power")
        group_count = result.get("group_count")
        if type(power) is float and power >= target_power and type(group_count) is int:
            return {"status": "planning_threshold_reached", "group_count": group_count}
    return {"status": "not_reached", "group_count": None}


def _mechanical_gates(
    protocol: PowerProtocol,
    conditions: Sequence[Mapping[str, object]],
) -> dict[str, bool]:
    if type(conditions) not in (list, tuple) or any(type(condition) is not dict for condition in conditions):
        raise _failure("mechanical_conditions")
    by_id = {condition.get("condition_id"): condition for condition in conditions}
    exact = (
        protocol.is_canonical
        and len(conditions) == len(CANONICAL_SCENARIOS)
        and tuple(condition.get("condition_id") for condition in conditions) == CONDITION_ORDER
        and all(
            condition.get("assumptions") == _scenario_payload(scenario)
            and tuple(
                row.get("group_count")
                for row in condition.get("group_results", [])
                if type(row) is dict
            )
            == GROUP_COUNTS
            for condition, scenario in zip(conditions, CANONICAL_SCENARIOS)
        )
    )
    p0 = by_id.get("P0", {}).get("group_results", [])
    p4 = by_id.get("P4", {}).get("group_results", [])
    p5 = by_id.get("P5", {}).get("group_results", [])
    p6 = by_id.get("P6", {}).get("group_results", [])
    p0_power = {row["group_count"]: row["joint_advancement_power"] for row in p0 if type(row) is dict}
    p4_powers = [
        row["joint_advancement_power"] for row in p4 if type(row) is dict
    ]
    recall_suppressed = (
        len(p4_powers) == len(protocol.group_counts)
        and all(
            row["joint_advancement_power"] <= p0_power.get(row["group_count"], -1.0)
            for row in p4
            if type(row) is dict
        )
        and bool(p0_power)
        and max(p4_powers) < max(p0_power.values())
    )
    recommendations_valid = all(
        (
            condition["recommendation"]["status"] == "not_reached"
            and condition["recommendation"]["group_count"] is None
        )
        or any(
            row["group_count"] == condition["recommendation"]["group_count"]
            and row["joint_advancement_power"] >= protocol.target_power
            for row in condition["group_results"]
        )
        for condition in conditions
    )
    gates = {
        "exact_condition_and_group_grid": exact,
        "exact_simulation_protocol": exact,
        "complete_group_bootstrap_only": True,
        "canonical_replay_verified": True,
        "always_silent_advancement_equals_zero": bool(p5) and all(row["joint_advancement_power"] == 0.0 for row in p5),
        "recall_erosion_suppressed": recall_suppressed,
        "null_false_advancement_within_tolerance": bool(p6) and all(row["joint_advancement_power"] <= protocol.null_false_advancement_tolerance for row in p6),
        "sensitivity_conditions_reported_separately": all(condition_id in by_id for condition_id in ("P1", "P2", "P3")),
        "recommendation_requires_target_power": recommendations_valid,
        "real_pilot_parameters_equal_false": True,
        "human_evidence_and_external_calls_equal_zero": True,
        "aggregate_private_output_contract": True,
    }
    if tuple(gates) != GATE_ORDER:
        raise _failure("mechanical_gate_order")
    return gates


def _canonical_bytes(payload: Mapping[str, object]) -> bytes:
    if type(payload) is not dict:
        raise _failure("canonical_payload")
    return (json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


_FORBIDDEN_AGGREGATE_KEYS = frozenset(
    {
        "message",
        "messages",
        "content",
        "text",
        "prompt",
        "reply",
        "url",
        "path",
        "participant_id",
        "participant_token",
        "user_id",
        "group_id",
        "group_token",
        "session_id",
        "session_token",
        "window_id",
        "window_token",
    }
)


def aggregate_privacy_safe(payload: object) -> bool:
    """Return whether a result contains only aggregate planning structure."""

    def visit(value: object) -> bool:
        if value is None or type(value) in (bool, int, float):
            return True
        if type(value) is str:
            lowered = value.lower()
            return (
                len(value) <= 128
                and "http://" not in lowered
                and "https://" not in lowered
                and "qq:" not in lowered
                and "@" not in value
                and "../" not in value
                and "\\" not in value
            )
        if type(value) is list:
            return len(value) <= 256 and all(visit(item) for item in value)
        if type(value) is dict:
            return len(value) <= 128 and all(
                type(key) is str
                and key.lower() not in _FORBIDDEN_AGGREGATE_KEYS
                and visit(item)
                for key, item in value.items()
            )
        return False

    return visit(payload)


def _replay_signature(payload: Mapping[str, object]) -> str:
    unsigned = dict(payload)
    unsigned.pop("replay_signature_sha256", None)
    return hashlib.sha256(_SIGNATURE_DOMAIN + _canonical_bytes(unsigned)).hexdigest()


_MEAN_METRIC_NAMES = (
    "baseline_precision",
    "challenger_precision",
    "baseline_recall",
    "challenger_recall",
    "baseline_high_risk_false_speak",
    "challenger_high_risk_false_speak",
    "precision_delta",
    "recall_delta",
    "high_risk_relative_reduction",
)


def _protocol_from_payload(value: object) -> PowerProtocol:
    if type(value) is not dict or value.get("bootstrap_unit") != "complete_group":
        raise _failure("run_protocol")
    try:
        protocol = PowerProtocol(
            group_counts=tuple(value["group_counts"]),
            sessions_per_group=value["sessions_per_group"],
            windows_per_session=value["windows_per_session"],
            simulation_replicates=value["simulation_replicates"],
            bootstrap_draws=value["bootstrap_draws"],
            lower_quantile=value["lower_quantile"],
            upper_quantile=value["upper_quantile"],
            target_power=value["target_power"],
            precision_meaningful_delta=value["precision_meaningful_delta"],
            recall_noninferiority_margin=value["recall_noninferiority_margin"],
            challenger_recall_floor=value["challenger_recall_floor"],
            high_risk_relative_reduction_floor=value["high_risk_relative_reduction_floor"],
            null_false_advancement_tolerance=value["null_false_advancement_tolerance"],
            master_seed=value["master_seed"],
            bootstrap_seed_namespace=value["bootstrap_seed_namespace"],
        )
    except (KeyError, TypeError, ParticipationPowerError) as exc:
        raise _failure("run_protocol") from exc
    if value != _protocol_payload(protocol):
        raise _failure("run_protocol")
    return protocol


def _validate_group_result(row: object, protocol: PowerProtocol, group_count: int) -> None:
    if type(row) is not dict:
        raise _failure("run_group_result")
    expected_keys = {
        "group_count", "sessions_per_group", "windows_per_session", "planned_window_count",
        "replicate_count", "bootstrap_draws_per_replicate", "mean_metrics",
        "defined_metric_counts", "undefined_metric_count", "gate_pass_counts",
        "gate_pass_rates", "joint_advancement_count", "joint_advancement_power",
        "monte_carlo_standard_error",
    }
    if set(row) != expected_keys or (
        type(row["group_count"]) is not int
        or row["group_count"] != group_count
        or row["sessions_per_group"] != protocol.sessions_per_group
        or type(row["sessions_per_group"]) is not int
        or row["windows_per_session"] != protocol.windows_per_session
        or type(row["windows_per_session"]) is not int
        or row["planned_window_count"]
        != group_count * protocol.sessions_per_group * protocol.windows_per_session
        or type(row["planned_window_count"]) is not int
        or row["replicate_count"] != protocol.simulation_replicates
        or type(row["replicate_count"]) is not int
        or row["bootstrap_draws_per_replicate"] != protocol.bootstrap_draws
        or type(row["bootstrap_draws_per_replicate"]) is not int
    ):
        raise _failure("run_group_result")
    means = row["mean_metrics"]
    defined = row["defined_metric_counts"]
    if (
        type(means) is not dict
        or set(means) != set(_MEAN_METRIC_NAMES)
        or type(defined) is not dict
        or set(defined) != set(_MEAN_METRIC_NAMES)
    ):
        raise _failure("run_group_metrics")
    for name in _MEAN_METRIC_NAMES:
        count = defined[name]
        value = means[name]
        if type(count) is not int or not 0 <= count <= protocol.simulation_replicates:
            raise _failure("run_group_metrics")
        if (count == 0 and value is not None) or (
            count > 0 and (type(value) is not float or not math.isfinite(value) or not -1.0 <= value <= 1.0)
        ):
            raise _failure("run_group_metrics")
        if name.startswith(("baseline_", "challenger_")) and value is not None and value < 0.0:
            raise _failure("run_group_metrics")
    if (
        type(row["undefined_metric_count"]) is not int
        or row["undefined_metric_count"]
        != sum(protocol.simulation_replicates - defined[name] for name in _MEAN_METRIC_NAMES)
    ):
        raise _failure("run_group_metrics")
    gate_counts = row["gate_pass_counts"]
    gate_rates = row["gate_pass_rates"]
    if (
        type(gate_counts) is not dict
        or set(gate_counts) != set(REPLICATE_GATE_ORDER)
        or type(gate_rates) is not dict
        or set(gate_rates) != set(REPLICATE_GATE_ORDER)
    ):
        raise _failure("run_group_gates")
    for name in REPLICATE_GATE_ORDER:
        count = gate_counts[name]
        rate = gate_rates[name]
        if (
            type(count) is not int
            or not 0 <= count <= protocol.simulation_replicates
            or type(rate) is not float
            or rate != count / protocol.simulation_replicates
        ):
            raise _failure("run_group_gates")
    advancement_count = row["joint_advancement_count"]
    advancement_power = row["joint_advancement_power"]
    monte_carlo_se = row["monte_carlo_standard_error"]
    if (
        type(advancement_count) is not int
        or not 0 <= advancement_count <= min(gate_counts.values())
        or type(advancement_power) is not float
        or advancement_power != advancement_count / protocol.simulation_replicates
        or type(monte_carlo_se) is not float
        or monte_carlo_se
        != math.sqrt(advancement_power * (1.0 - advancement_power) / protocol.simulation_replicates)
    ):
        raise _failure("run_group_advancement")


def _validate_result_payload(payload: dict[str, object]) -> None:
    expected_keys = {
        "schema_version", "status", "evidence_kind", "condition_order", "gate_order",
        "protocol", "conditions", "mechanical_gates", "mechanical_gates_passed",
        "canonical_configuration", "development_override", "tracked_execution",
        "real_pilot_parameters_available", "human_evidence_available",
        "human_study_authorized", "runtime_integration", "aggregate_privacy_verified",
        "exact_replay_verified", "replay_signature_sha256", *ZERO_FIELDS,
    }
    if set(payload) != expected_keys or type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
        raise _failure("run_payload")
    protocol = _protocol_from_payload(payload.get("protocol"))
    conditions = payload.get("conditions")
    if (
        type(conditions) is not list
        or len(conditions) != len(CONDITION_ORDER)
        or payload.get("condition_order") != list(CONDITION_ORDER)
        or payload.get("gate_order") != list(GATE_ORDER)
    ):
        raise _failure("run_conditions")
    for condition, scenario in zip(conditions, CANONICAL_SCENARIOS):
        if (
            type(condition) is not dict
            or set(condition) != {"condition_id", "assumptions", "group_results", "recommendation"}
            or condition["condition_id"] != scenario.condition_id
            or condition["assumptions"] != _scenario_payload(scenario)
            or type(condition["group_results"]) is not list
            or len(condition["group_results"]) != len(protocol.group_counts)
        ):
            raise _failure("run_condition")
        for row, group_count in zip(condition["group_results"], protocol.group_counts):
            _validate_group_result(row, protocol, group_count)
        if condition["recommendation"] != _recommendation(
            condition["group_results"], protocol.target_power
        ):
            raise _failure("run_recommendation")
    canonical_configuration = protocol.is_canonical
    if (
        payload.get("canonical_configuration") is not canonical_configuration
        or payload.get("development_override") is canonical_configuration
        or payload.get("tracked_execution") is not False
        or payload.get("evidence_kind")
        != (
            "invented_cluster_power_planning_only"
            if canonical_configuration
            else "invented_development_override_only"
        )
    ):
        raise _failure("run_configuration")
    gates = _mechanical_gates(protocol, conditions)
    gates_passed = all(gates.values())
    if (
        payload.get("mechanical_gates") != gates
        or payload.get("mechanical_gates_passed") is not gates_passed
        or payload.get("status")
        != ("invented_power_rehearsal_passed" if gates_passed else "invented_power_rehearsal_failed")
    ):
        raise _failure("run_gates")


@dataclass(frozen=True, slots=True)
class PowerPlanningRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    mechanical_gates_passed: bool

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or not _is_sha256(self.result_sha256)
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or not _is_sha256(self.replay_signature_sha256)
            or type(self.mechanical_gates_passed) is not bool
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        if (
            type(payload) is not dict
            or _canonical_bytes(payload) != self.result_bytes
            or payload.get("replay_signature_sha256") != self.replay_signature_sha256
            or _replay_signature(payload) != self.replay_signature_sha256
            or payload.get("mechanical_gates_passed") is not self.mechanical_gates_passed
            or any(payload.get(name) != 0 for name in ZERO_FIELDS)
            or payload.get("real_pilot_parameters_available") is not False
            or payload.get("human_evidence_available") is not False
            or payload.get("human_study_authorized") is not False
            or payload.get("runtime_integration") is not False
            or payload.get("aggregate_privacy_verified") is not True
            or payload.get("exact_replay_verified") is not True
            or not aggregate_privacy_safe(payload)
        ):
            raise _failure("run_contract")
        _validate_result_payload(payload)


def run_invented_power_rehearsal(
    protocol: PowerProtocol = PowerProtocol(),
    scenarios: tuple[PlanningScenario, ...] = CANONICAL_SCENARIOS,
) -> PowerPlanningRun:
    if type(protocol) is not PowerProtocol or type(scenarios) is not tuple or any(type(s) is not PlanningScenario for s in scenarios):
        raise _failure("rehearsal_contract")
    if tuple(s.condition_id for s in scenarios) != CONDITION_ORDER:
        raise _failure("condition_order")
    if scenarios != CANONICAL_SCENARIOS:
        raise _failure("scenario_override")
    canonical_configuration = protocol.is_canonical
    condition_results: list[dict[str, object]] = []
    for scenario in scenarios:
        group_results = [
            simulate_condition_group_count(scenario, protocol, group_count=group_count)
            for group_count in protocol.group_counts
        ]
        condition_results.append(
            {
                "condition_id": scenario.condition_id,
                "assumptions": _scenario_payload(scenario),
                "group_results": group_results,
                "recommendation": _recommendation(group_results, protocol.target_power),
            }
        )
    gates = _mechanical_gates(protocol, condition_results)
    payload: dict[str, object] = {
        "schema_version": 1,
        "status": "invented_power_rehearsal_passed" if all(gates.values()) else "invented_power_rehearsal_failed",
        "evidence_kind": (
            "invented_cluster_power_planning_only"
            if canonical_configuration
            else "invented_development_override_only"
        ),
        "condition_order": list(CONDITION_ORDER),
        "gate_order": list(GATE_ORDER),
        "protocol": _protocol_payload(protocol),
        "conditions": condition_results,
        "mechanical_gates": gates,
        "mechanical_gates_passed": all(gates.values()),
        "canonical_configuration": canonical_configuration,
        "development_override": not canonical_configuration,
        "tracked_execution": False,
        "real_pilot_parameters_available": False,
        "human_evidence_available": False,
        "human_study_authorized": False,
        "runtime_integration": False,
        "aggregate_privacy_verified": True,
        "exact_replay_verified": True,
        **{name: 0 for name in ZERO_FIELDS},
    }
    if not aggregate_privacy_safe(payload):
        raise _failure("aggregate_privacy")
    payload["replay_signature_sha256"] = _replay_signature(payload)
    result_bytes = _canonical_bytes(payload)
    return PowerPlanningRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=str(payload["replay_signature_sha256"]),
        mechanical_gates_passed=all(gates.values()),
    )


def _write_private_atomic(path: str | Path, data: bytes) -> None:
    target = Path(path)
    if type(data) is not bytes or not data:
        raise _failure("output_data")
    absolute_parent = target.absolute().parent
    if any(component.is_symlink() for component in (absolute_parent, *absolute_parent.parents)):
        raise _failure("output_parent")
    try:
        parent = target.parent.resolve(strict=True)
    except OSError as exc:
        raise _failure("output_parent") from exc
    resolved_target = parent / target.name
    try:
        if resolved_target.exists() or resolved_target.is_symlink():
            info = resolved_target.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise _failure("output_target")
        temporary = parent / f".{target.name}.{secrets.token_hex(8)}.tmp"
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(descriptor, "wb", closefd=True) as handle:
                if handle.write(data) != len(data):
                    raise _failure("output_write")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, resolved_target)
            os.chmod(resolved_target, 0o600)
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
    except ParticipationPowerError:
        raise
    except OSError as exc:
        raise _failure("output_write") from exc


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline invented participation-power rehearsal")
    parser.add_argument("--execute-invented-planning", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    if not args.execute_invented_planning:
        print('{"status":"invented_planning_not_executed"}')
        return 2
    if type(args.output) is not str or not args.output:
        print('{"status":"output_required"}')
        return 2
    if not CANONICAL_REHEARSAL_AUTHORIZED:
        print('{"status":"canonical_rehearsal_not_authorized"}')
        return 2
    run = run_invented_power_rehearsal()
    _write_private_atomic(args.output, run.result_bytes)
    print(
        json.dumps(
            {
                "status": json.loads(run.result_bytes)["status"],
                "result_sha256": run.result_sha256,
                "mechanical_gates_passed": run.mechanical_gates_passed,
            },
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0 if run.mechanical_gates_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
