from __future__ import annotations

import dataclasses
from datetime import datetime, timezone

import pytest

from qq_hermes_bridge.search import contracts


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
    intent = contracts.SearchIntent(
        action="search",
        reason="unknown",
        subject="private-query-needle" * 30,
        timezone_name="Asia/Shanghai",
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
        "private-rendered-context",
    )

    assert len(intent.subject) == 200
    combined_repr = repr((intent, evidence, request, response, turn, outcome))
    for unsafe in (
        "private-query-needle", "private-url", "private-provider",
        "private-group-key", "private-user-key", "private-rendered-context",
    ):
        assert unsafe not in combined_repr
    with pytest.raises(dataclasses.FrozenInstanceError):
        intent.subject = "changed"
    assert "qq_hermes_bridge.runtime" not in contracts.__dict__
    assert "search_provider" not in contracts.__dict__
