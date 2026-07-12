from __future__ import annotations

import ast
from dataclasses import fields, replace
from datetime import date, datetime, timezone
import hashlib
import importlib
import json
from pathlib import Path
import random

from qq_hermes_bridge import search_service
from qq_hermes_bridge.search import compat, ranking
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


def test_invalid_urls_fail_safely_without_changing_legacy_site_semantics():
    query_terms = ranking.search_terms("Project release")
    for url in (
        "https://project.example:bad/release",
        "https://project.example:/release",
        "https://user:password@project.example/release",
        "ftp://project.example/release",
        "project.example/release",
    ):
        item = Evidence("Project release", url, "Project release details")
        assert isinstance(ranking.site_key(url), str)
        assert isinstance(ranking.authority_score(item, query_terms), float)
        assert isinstance(ranking.evidence_dedupe_key(item), tuple)


def test_internal_legacy_metadata_never_projects_as_a_provider_or_collides_by_name():
    legacy_plan = search_service.SearchPlan(
        search_service.SearchDecision("search", "event_schedule", "MSI final"),
        ("MSI final",),
    )
    providerless = search_service.SearchEvidence(
        "MSI final",
        "https://event.example/match",
        "The final matchup is TeamAlpha vs TeamBeta.",
        provider_rank=7,
        date_pinned_retrieval=True,
    )
    same_text_real_provider = search_service.SearchEvidence(
        "Other",
        "https://other.example/item",
        "Other evidence",
        provider_ids=("__qq_hermes_v1_ranking_metadata__",),
        provider_rank=3,
    )

    ranked = search_service.rank_search_evidence(
        (providerless, same_text_real_provider), legacy_plan, today=TODAY,
    )

    projected_providerless = next(item for item in ranked if item.url == providerless.url)
    projected_real = next(item for item in ranked if item.url == same_text_real_provider.url)
    assert projected_providerless.provider_ids == ()
    assert projected_providerless.provider_rank == 7
    assert projected_providerless.date_pinned_retrieval is True
    assert projected_real.provider_ids == ("__qq_hermes_v1_ranking_metadata__",)
    assert "qq_hermes_v1_ranking_metadata" not in repr(projected_providerless)
    internal = compat._v1_evidence_to_ranking_evidence(providerless)
    assert "qq_hermes_v1_ranking_metadata" not in repr(internal)
    assert compat.ranking_evidence_to_v1(internal).provider_ids == ()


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


def test_canonical_ranking_stable_ties_and_domain_diversity_match_v1_projection():
    legacy_plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "current", "Project release availability"),
        queries=("Project release availability", "Project official release"),
        max_results=5,
        category="news",
    )
    legacy = (
        search_service.SearchEvidence(
            "Project release availability",
            "https://project.com/release/version",
            "Project release availability, supported regions, rollout date, and version details.",
            published_at="2026-07-11",
            provider_ids=("tavily",),
            provider_rank=2,
        ),
        search_service.SearchEvidence(
            "Project release region availability",
            "https://project.com/docs/availability",
            "Project release region availability and rollout scope from official documentation.",
            published_at="2026-07-11",
            provider_ids=("anysearch",),
            provider_rank=1,
        ),
        search_service.SearchEvidence(
            "Technology digest",
            "https://digest.example/topic/project",
            "A general technology digest briefly mentions an unspecified release.",
            published_at="2026-07-11",
        ),
    )
    canonical = tuple(compat.v1_evidence_to_ranking_evidence(item) for item in legacy)

    typed_ranked = ranking.rank_evidence(
        canonical,
        compat.v1_plan_to_ranking_plan(legacy_plan),
        today=TODAY,
        trust_bridge_metadata=True,
    )
    projected = tuple(compat.ranking_evidence_to_v1(item) for item in typed_ranked)
    wrapped = search_service.rank_search_evidence(legacy, legacy_plan, today=TODAY)

    assert projected == wrapped
    for left, right in zip(projected, wrapped):
        assert {field.name: getattr(left, field.name) for field in fields(left)} == {
            field.name: getattr(right, field.name) for field in fields(right)
        }


class _ExplodingIterable:
    def __iter__(self):
        yield Evidence("safe", "https://safe.example/item", "safe")
        raise RuntimeError("private content must not escape")


def test_invalid_plan_containers_and_adversarial_iterables_fail_closed():
    assert ranking.rank_evidence(None, _plan()) == ()
    assert ranking.rank_evidence(_ExplodingIterable(), _plan()) == ()
    assert ranking.rank_evidence((Evidence("x", "x", "x"),), object()) == ()
    item = Evidence("t" * 1000, "u" * 5000, "s" * 5000)
    assert len(item.title) == 300
    assert len(item.url) == 1200
    assert len(item.snippet) == 2000
    assert "safe.example" not in repr(Evidence("secret", "https://safe.example", "body"))
    malformed = Evidence(
        "safe",
        "https://safe.example/item",
        "safe",
        provenance=object(),
        page_verification=object(),
    )
    assert malformed.provenance == ()
    assert malformed.page_verification == PageVerification()
    invalid_time = EvidenceProvenance(
        provider_key="provider",
        role="primary",
        query_variant_id="q1",
        query_purpose="primary",
        provider_rank=1,
        provider_score=None,
        retrieved_at=object(),
    )
    assert invalid_time.retrieved_at == datetime(1970, 1, 1)
    bounded = tuple(
        Evidence(f"item {index}", f"https://d{index}.example/item", "safe")
        for index in range(220)
    )
    assert len(ranking.rank_evidence(bounded, _plan())) == 200
    legacy_plan = search_service.SearchPlan(
        search_service.SearchDecision("search", "external_fact", "safe"),
        ("safe",),
    )
    legacy_bounded = tuple(
        search_service.SearchEvidence(
            f"item {index}", f"https://legacy-{index}.example/item", "safe",
        )
        for index in range(220)
    )
    assert len(search_service.rank_search_evidence(legacy_bounded, legacy_plan)) == 200
    assert search_service.rank_search_evidence(_ExplodingIterable(), legacy_plan) == ()


def _random_cases(seed: int = 731903, count: int = 2048):
    rng = random.Random(seed)
    reasons = ("current", "volatile", "event_schedule", "external_fact", "high_risk_metric")
    subjects = (
        "OpenAI latest release", "2026 MSI 决赛对阵 2026-07-12", "Project 营收",
        "上海今天暴雨预警", "Package current version",
    )
    words = ("Project", "release", "official", "matchup", "scope", "details", "上海", "暴雨", "营收")
    dates = ("", "2026-07-12", "2026-07-10", "2025-01-01", "2099-01-01", "July 12, 2026")
    for case_index in range(count):
        reason = rng.choice(reasons)
        subject = rng.choice(subjects)
        queries = tuple(
            f"{subject} {suffix}"
            for suffix in rng.sample(("official", "date", "news", "source"), rng.randint(1, 4))
        )
        plan = search_service.SearchPlan(
            decision=search_service.SearchDecision("search", reason, subject),
            queries=queries,
            max_results=rng.randint(1, 10),
            candidate_results=rng.randint(10, 50),
            category="news" if rng.random() < 0.5 else "general",
            total_budget_seconds=8.0,
        )
        rows: list[search_service.SearchEvidence] = []
        base_urls: list[str] = []
        for item_index in range(rng.randint(0, 9)):
            if base_urls and rng.random() < 0.28:
                base = rng.choice(base_urls)
                url = f"{base}?utm_source={case_index}&fbclid={item_index}#part"
            else:
                domain = rng.choice(("project.com", "alpha.example", "beta.example", "news.example", "openai.com"))
                path = rng.choice(("/release", "/report/item", "/topic/item", "/docs/item", "/post"))
                base = f"https://{domain}{path}/{case_index}-{item_index}"
                base_urls.append(base)
                url = base
            title = " ".join(rng.sample(words, rng.randint(1, 4)))
            snippet = " ".join(rng.choice(words) for _ in range(rng.randint(1, 18)))
            providers = tuple(rng.sample(("tavily", "anysearch", "searxng"), rng.randint(0, 3)))
            rows.append(search_service.SearchEvidence(
                title,
                url,
                snippet,
                source=rng.choice(("", "display", "official-looking")),
                published_at=rng.choice(dates),
                provider_ids=providers,
                provider_rank=rng.randint(0, 20),
                page_excerpt=" ".join(rng.choice(words) for _ in range(rng.randint(0, 8))),
                page_fetched=rng.random() < 0.35,
                date_pinned_retrieval=rng.random() < 0.3,
                original_source=rng.random() < 0.5,
            ))
        yield plan, tuple(rows)


def _ranking_digest(rank_fn) -> str:
    digest = hashlib.sha256()
    for plan, rows in _random_cases():
        ranked = rank_fn(rows, plan, today=TODAY)
        payload = [
            [getattr(item, field.name) for field in fields(item)]
            for item in ranked
        ]
        digest.update(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


def test_large_seeded_ranking_matches_frozen_pre_extraction_oracle_digest():
    # Generated from commit cee5b20's monolithic rank_search_evidence before
    # ranking.py existed. It is intentionally not computed by another live path.
    assert _ranking_digest(search_service.rank_search_evidence) == (
        "d3c3259d715b9742413623c9b6fb1dc15901b0da6fdfcf064b89b01defbfb269"
    )


def test_ranking_import_order_is_stable():
    assert importlib.reload(ranking).rank_evidence
    assert importlib.reload(compat).rank_v1_evidence
