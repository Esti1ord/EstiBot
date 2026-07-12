from __future__ import annotations

import dataclasses
import importlib.util
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from qq_hermes_bridge.search import contracts
from qq_hermes_bridge.search.providers.base import SearchProvider
from qq_hermes_bridge.search.runtime import SearchRuntime


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_search_v2_under_test", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _provenance(provider: str, role: str, variant: str) -> contracts.EvidenceProvenance:
    return contracts.EvidenceProvenance(
        provider_key=provider,
        role=role,
        query_variant_id=variant,
        query_purpose="corroboration" if role == "assist" else "primary",
        provider_rank=1,
        provider_score=0.8,
        retrieved_at=datetime(2026, 7, 12, 12, 0, tzinfo=timezone.utc),
        date_constraint_applied=True,
        domain_constraint_applied=False,
        cached=False,
    )


def test_contracts_are_frozen_bounded_repr_hidden_and_runtime_independent():
    mutable_range = [date(2026, 7, 13), date(2026, 7, 12)]
    intent = contracts.SearchIntent(
        action="search",
        reason="event_schedule",
        subject="private-query-needle" * 30,
        volatility="live",
        risk="external_fact",
        answer_slot="event_matchup",
        target_date=date(2026, 7, 12),
        date_range=mutable_range,
        timezone_name="Asia/Shanghai",
    )
    variant = contracts.QueryVariant(
        variant_id="opaque-plan-fragment",
        text="private-query-needle",
        purpose="date",
        preferred_domains=tuple(f"site-{index}.org" for index in range(20)),
    )
    plan = contracts.RetrievalPlan(
        plan_id="opaque-plan-id",
        intent=intent,
        variants=(variant,) * 8,
        budget=contracts.RetrievalBudget(total_seconds=999, max_prompt_evidence=999),
        max_followups=9,
    )
    evidence = contracts.Evidence(
        title="private-title",
        url="https://private-url.example/item",
        snippet="private-snippet",
        provenance=(_provenance("private-provider", "primary", "private-variant"),),
    )
    request = contracts.SearchRequest("private-query-needle", query_variant_id="private-variant")
    response = contracts.SearchResponse(ok=True, results=(evidence,))
    turn = contracts.SearchTurn(
        "private-query-needle",
        "direct",
        datetime(2026, 7, 12, tzinfo=timezone.utc),
        group_key="private-group-key",
        user_key="private-user-key",
    )
    outcome = contracts.SearchOutcome(
        "ok",
        intent,
        response,
        contracts.EvidenceAssessment("sufficient", "adequate_evidence"),
        "private-rendered-context",
    )

    assert len(intent.subject) == 200
    assert intent.date_range == (date(2026, 7, 12), date(2026, 7, 13))
    mutable_range[0] = date(2030, 1, 1)
    assert intent.date_range == (date(2026, 7, 12), date(2026, 7, 13))
    assert len(variant.preferred_domains) == 8
    assert len(plan.variants) == 1
    assert plan.budget.total_seconds == 60.0
    assert plan.budget.max_prompt_evidence == 10
    assert plan.max_followups == 1
    combined_repr = repr((intent, variant, plan, evidence, request, response, turn, outcome))
    for unsafe in (
        "private-query-needle", "opaque-plan-id", "private-url", "private-provider",
        "private-group-key", "private-user-key", "private-rendered-context",
    ):
        assert unsafe not in combined_repr
    with pytest.raises(dataclasses.FrozenInstanceError):
        intent.subject = "changed"
    assert "qq_hermes_bridge.runtime" not in contracts.__dict__
    assert "search_provider" not in contracts.__dict__
