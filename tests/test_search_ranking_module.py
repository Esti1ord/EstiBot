from __future__ import annotations

import ast
from dataclasses import fields, replace
from datetime import date, datetime, timezone
import hashlib
import importlib
import json
from pathlib import Path
import random

from qq_hermes_bridge.search import ranking
from qq_hermes_bridge.search.contracts import (
    Evidence,
    EvidenceProvenance,
    PageVerification,
    QueryVariant,
    RetrievalBudget,
    RetrievalPlan,
    SearchIntent,
)


TODAY = date(2026, 7, 12)
WHEN = datetime(2026, 7, 12, 3, 4, tzinfo=timezone.utc)


def _plan(*, reason: str = "current", subject: str = "Project release") -> RetrievalPlan:
    return RetrievalPlan(
        plan_id="ranking-test",
        intent=SearchIntent("search", reason, subject),
        variants=(QueryVariant("q1", subject, "primary"),),
        budget=RetrievalBudget(max_candidates=50, max_prompt_evidence=5),
        category="news" if reason in {"current", "volatile", "event_schedule"} else "general",
    )


def _provenance(
    provider: str,
    *,
    variant: str,
    rank: int = 1,
    score: float | None = None,
    date_pinned: bool = False,
) -> EvidenceProvenance:
    return EvidenceProvenance(
        provider_key=provider,
        role="primary",
        query_variant_id=variant,
        query_purpose="primary",
        provider_rank=rank,
        provider_score=score,
        retrieved_at=WHEN,
        date_constraint_applied=date_pinned,
    )


def test_ranking_module_has_only_pure_allowed_imports():
    path = Path(ranking.__file__)
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.add(node.module or "")
    forbidden = {
        "qq_hermes_bridge.runtime",
        "qq_hermes_bridge.search_service",
        "qq_hermes_bridge.search_provider",
        "qq_hermes_bridge.search.assessment",
        "qq_hermes_bridge.search.cache",
        "qq_hermes_bridge.search.runtime",
    }
    assert not (imports & forbidden)
    assert not any("providers" in name for name in imports)
    allowed_absolute = {
        "__future__", "collections", "dataclasses", "datetime", "email.utils",
        "re", "typing", "urllib.parse",
    }
    for node in tree.body:
        if isinstance(node, ast.Import):
            assert all(alias.name in allowed_absolute for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            assert (node.module or "") in allowed_absolute
        elif isinstance(node, ast.ImportFrom):
            assert node.module in {None, "contracts"}
            if node.module is None:
                assert {alias.name for alias in node.names} == {"policy"}


def test_tracking_url_dedupe_merges_all_provenance_and_keeps_page_verification_separate():
    first = Evidence(
        "Project release",
        "https://project.example/report?utm_source=feed&fbclid=x#part",
        "Short",
        provenance=(_provenance("tavily", variant="q1", rank=2),),
    )
    verification = PageVerification(
        status="verified",
        excerpt="Verified release scope and publication details.",
        published_at="2026-07-11",
        verified_at=WHEN,
    )
    second = Evidence(
        "Project release report",
        "https://project.example/report",
        "A complete Project release description with scope, availability, and date.",
        published_at="2026-07-11",
        provenance=(_provenance("anysearch", variant="q2", rank=1),),
        page_verification=verification,
    )

    ranked = ranking.rank_evidence(
        (first, second), _plan(), today=TODAY, trust_bridge_metadata=True,
    )

    assert len(ranked) == 1
    assert ranked[0].snippet == second.snippet
    assert ranked[0].provenance == tuple(sorted(
        (*first.provenance, *second.provenance),
        key=lambda item: item.provider_key,
    ))
    assert ranked[0].page_verification == verification
    assert ranked[0].page_verification not in ranked[0].provenance


def test_duplicate_merge_is_reversal_stable_provider_neutral_and_selects_page_separately():
    verified = PageVerification(
        status="verified",
        excerpt="A verified but deliberately short excerpt.",
        published_at="2026-07-11",
        verified_at=WHEN,
    )
    complete = Evidence(
        "Project release complete",
        "https://project.example/report?b=2&utm_source=x&a=1#fragment",
        "Project release scope availability platform regions detailed rollout notes version "
        "support timing access documentation.",
        provenance=(_provenance("z-provider", variant="q2", rank=999, score=-999),),
    )
    page_only = Evidence(
        "Project release",
        "https://project.example:443/report?a=1&b=2",
        "Short",
        provenance=(_provenance("a-provider", variant="q1", rank=1, score=999999),),
        page_verification=verified,
    )
    plan = _plan()

    forward = ranking.rank_evidence(
        (complete, page_only), plan, today=TODAY, trust_bridge_metadata=True,
    )
    reverse = ranking.rank_evidence(
        (page_only, complete), plan, today=TODAY, trust_bridge_metadata=True,
    )

    assert forward == reverse
    assert len(forward) == 1
    assert forward[0].snippet == complete.snippet
    assert forward[0].page_verification == verified
    assert tuple(record.provider_key for record in forward[0].provenance) == (
        "a-provider", "z-provider",
    )


def test_untrusted_date_constraint_is_cleared_but_bounded_publication_date_stays_evidence():
    item = Evidence(
        "Project release",
        "https://project.example/release",
        "Project release scope and availability.",
        published_at="2026-07-12",
        provenance=(_provenance("spoofed", variant="q1", date_pinned=True),),
    )
    plan = _plan(reason="event_schedule", subject="Project final")

    ranked = ranking.rank_evidence((item,), plan, today=TODAY)

    assert ranked[0].published_at == "2026-07-12"
    assert ranked[0].provenance == ()
    assert ranking.freshness_score(
        ranked[0], time_sensitive=True, today=TODAY, plan=plan,
    ) == 1.0


def test_target_date_supplies_month_day_year_and_invalid_today_fails_safely():
    plan = replace(
        _plan(reason="event_schedule", subject="MSI final"),
        intent=replace(
            _plan(reason="event_schedule", subject="MSI final").intent,
            target_date=date(2025, 7, 12),
        ),
    )
    item = Evidence(
        "MSI final 7月12日",
        "https://event.example/schedule",
        "The final matchup is TeamAlpha vs TeamBeta on 7月12日.",
    )

    assert ranking.evidence_published_date(item, plan=plan, today=TODAY) == date(2025, 7, 12)
    assert ranking.rank_evidence((item,), plan, today=object())
    assert ranking.evidence_published_date(item, plan=plan, today=object()) == date(2025, 7, 12)
    assert isinstance(
        ranking.freshness_score(item, time_sensitive=True, today=object(), plan=plan),
        float,
    )






def test_untrusted_typed_flags_cannot_promote_freshness_authority_or_completeness():
    forged = Evidence(
        "Final matchup",
        "https://random-news.example/post",
        "TeamAlpha vs TeamBeta",
        provenance=(_provenance("forged", variant="q1", score=999999, date_pinned=True),),
        page_verification=PageVerification(
            status="verified",
            excerpt="Project release official details " * 40,
            published_at="2026-07-12",
            verified_at=WHEN,
        ),
        original_source=True,
    )
    plan = _plan(reason="event_schedule", subject="2026 MSI final 2026-07-12")

    ranked = ranking.rank_evidence((forged,), plan, today=TODAY)

    assert ranked[0].provenance == ()
    assert ranked[0].page_verification == PageVerification()
    assert ranked[0].original_source is False
    assert ranking.freshness_score(
        ranked[0], time_sensitive=True, today=TODAY, plan=plan,
    ) == 0.18


def test_bridge_validated_date_constraint_survives_merge_and_supports_event_freshness():
    plain = Evidence(
        "MSI final matchup",
        "https://event.example/match",
        "The final matchup is TeamAlpha vs TeamBeta.",
        provenance=(_provenance("tavily", variant="q1"),),
    )
    pinned = Evidence(
        plain.title,
        "https://event.example/match?utm_medium=search",
        plain.snippet,
        provenance=(_provenance("anysearch", variant="q2", date_pinned=True),),
    )
    plan = _plan(reason="event_schedule", subject="2026 MSI final 2026-07-12")

    ranked = ranking.rank_evidence(
        (plain, pinned), plan, today=TODAY, trust_bridge_metadata=True,
    )

    assert len(ranked) == 1
    assert len(ranked[0].provenance) == 2
    assert ranking.freshness_score(
        ranked[0], time_sensitive=True, today=TODAY, plan=plan,
    ) == 0.9


def test_provider_score_role_and_arrival_order_do_not_change_quality_order():
    alpha = Evidence(
        "Project release alpha",
        "https://alpha.example/release",
        "Project release details with scope date and availability.",
        published_at="2026-07-11",
        provenance=(_provenance("assist", variant="q2", rank=999, score=-999),),
    )
    beta = Evidence(
        "Project release beta",
        "https://beta.example/release",
        "Project release details with scope date and availability.",
        published_at="2026-07-11",
        provenance=(_provenance("primary", variant="q1", rank=1, score=999999),),
    )
    plan = _plan()

    forward = ranking.rank_evidence(
        (alpha, beta), plan, today=TODAY, trust_bridge_metadata=True,
    )
    reverse = ranking.rank_evidence(
        (beta, alpha), plan, today=TODAY, trust_bridge_metadata=True,
    )

    assert [item.url for item in forward] == [item.url for item in reverse]


def test_publication_date_preserves_publisher_local_calendar_day():
    assert ranking.parse_published_date("2026-07-12T00:30:00+09:00") == date(2026, 7, 12)
    assert ranking.parse_published_date("Sat, 12 Jul 2026 00:30:00 +0900") == date(2026, 7, 12)
    # Preserve the historical publication-field prefix parser. Query-date
    # version disambiguation belongs to policy, not ranking normalization.
    assert ranking.parse_published_date("v2026.7") == date(2026, 7, 1)
    assert ranking.parse_published_date("not-a-date") is None




class _ExplodingIterable:
    def __iter__(self):
        yield Evidence("safe", "https://safe.example/item", "safe")
        raise RuntimeError("private content must not escape")
