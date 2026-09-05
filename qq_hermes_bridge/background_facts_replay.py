"""Content-free no-send replay metrics for background retrieval."""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable

from .background_facts_contracts import BackgroundEvidenceBundle, BackgroundQuery


@dataclass(frozen=True, slots=True)
class BackgroundReplayCase:
    case_id: str
    query: BackgroundQuery = field(repr=False)
    relevant_fact_keys: frozenset[str] = field(repr=False)
    forbidden_fact_keys: frozenset[str] = field(default_factory=frozenset, repr=False)
    control_fact_keys: frozenset[str] = field(default_factory=frozenset, repr=False)

    def __post_init__(self) -> None:
        if type(self.case_id) is not str or not self.case_id or len(self.case_id) > 80:
            raise ValueError("invalid case id")
        if type(self.query) is not BackgroundQuery:
            raise TypeError("query must be BackgroundQuery")
        for values in (self.relevant_fact_keys, self.forbidden_fact_keys, self.control_fact_keys):
            if type(values) is not frozenset or len(values) > 64:
                raise ValueError("invalid replay keys")
            if any(type(item) is not str or not item or len(item) > 160 for item in values):
                raise ValueError("invalid replay key")


@dataclass(frozen=True, slots=True)
class BackgroundReplayResult:
    status: str
    case_count: int
    relevant_count: int
    control_hit_count: int
    treatment_hit_count: int
    control_false_count: int
    treatment_false_count: int
    control_recall: float
    treatment_recall: float
    p95_latency_ms: float
    max_selected_facts: int
    max_rendered_chars: int
    passed: bool


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 0.0


def _nearest_rank_p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return round(ordered[index], 3)


def evaluate_background_replay(
    cases: tuple[BackgroundReplayCase, ...],
    retrieve: Callable[[BackgroundQuery], BackgroundEvidenceBundle],
    *,
    max_p95_latency_ms: float = 25.0,
) -> BackgroundReplayResult:
    if type(cases) is not tuple or not cases or len(cases) > 10_000 or not callable(retrieve):
        raise ValueError("invalid replay")
    if type(max_p95_latency_ms) not in {int, float} or type(max_p95_latency_ms) is bool:
        raise ValueError("invalid latency gate")
    latency_limit = float(max_p95_latency_ms)
    if not math.isfinite(latency_limit) or latency_limit < 0:
        raise ValueError("invalid latency gate")
    relevant_count = control_hits = treatment_hits = 0
    control_false = treatment_false = 0
    latencies: list[float] = []
    max_selected = max_chars = 0
    for case in cases:
        if type(case) is not BackgroundReplayCase:
            raise TypeError("invalid replay case")
        started = time.perf_counter()
        bundle = retrieve(case.query)
        latencies.append(max(0.0, (time.perf_counter() - started) * 1000.0))
        if type(bundle) is not BackgroundEvidenceBundle:
            raise TypeError("invalid retrieval result")
        treatment = frozenset(item.fact_key for item in bundle.evidence)
        relevant_count += len(case.relevant_fact_keys)
        control_hits += len(case.control_fact_keys & case.relevant_fact_keys)
        treatment_hits += len(treatment & case.relevant_fact_keys)
        control_false += len(case.control_fact_keys & case.forbidden_fact_keys)
        treatment_false += len(treatment & case.forbidden_fact_keys)
        max_selected = max(max_selected, bundle.selected_count)
        max_chars = max(max_chars, bundle.rendered_chars)
    control_recall = _ratio(control_hits, relevant_count)
    treatment_recall = _ratio(treatment_hits, relevant_count)
    p95 = _nearest_rank_p95(latencies)
    passed = (
        treatment_recall > control_recall
        and treatment_false <= control_false
        and p95 <= latency_limit
        and max_selected <= 8
        and max_chars <= 1200
    )
    return BackgroundReplayResult(
        status="passed" if passed else "failed",
        case_count=len(cases), relevant_count=relevant_count,
        control_hit_count=control_hits, treatment_hit_count=treatment_hits,
        control_false_count=control_false, treatment_false_count=treatment_false,
        control_recall=control_recall, treatment_recall=treatment_recall,
        p95_latency_ms=p95, max_selected_facts=max_selected,
        max_rendered_chars=max_chars, passed=passed,
    )
