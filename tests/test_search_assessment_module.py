from __future__ import annotations

import ast
from dataclasses import replace
from datetime import date, datetime, timezone
from hashlib import sha256
import importlib
import json
from pathlib import Path
import subprocess
import sys

from qq_hermes_bridge import search_service
from qq_hermes_bridge.search import assessment, contracts


TODAY = date(2026, 7, 12)
ORACLE_SOURCE_COMMIT = "957946b64cbb9717fb0fabcf374d3446f9f1d5bd"
ORACLE_DIGEST = "302e6febbce7939de6cba2ce34ac37204ec9f62de8eb9c24e702d6d59e27d251"


def intent(
    reason: str = "external_fact",
    subject: str = "Acme public facts",
    *,
    target_date: date | None = None,
    risk: str = "external_fact",
    volatility: str = "stable",
    answer_slot: str = "general",
) -> contracts.SearchIntent:
    return contracts.SearchIntent(
        "search",
        reason,
        subject,
        volatility=volatility,
        risk=risk,
        answer_slot=answer_slot,
        target_date=target_date,
    )


def plan_for(value: contracts.SearchIntent, *queries: contracts.QueryVariant) -> contracts.RetrievalPlan:
    variants = queries or (contracts.QueryVariant("q1", value.subject, "primary"),)
    return contracts.RetrievalPlan("assessment-test", value, variants)


def evidence(
    domain: str = "alpha.cn",
    *,
    title: str = "Acme public facts",
    snippet: str = "Acme public facts detailed public information",
    published_at: str = "2026-07-12",
    path: str = "/article",
    provenance: tuple[contracts.EvidenceProvenance, ...] = (),
    verification: contracts.PageVerification | None = None,
    original_source: bool = False,
) -> contracts.Evidence:
    return contracts.Evidence(
        title,
        f"https://{domain}{path}",
        snippet,
        published_at=published_at,
        provenance=provenance,
        page_verification=verification or contracts.PageVerification(),
        original_source=original_source,
    )


def provenance(*, pinned: bool = False, provider_rank: int = 1, provider_score: float = 1.0):
    return contracts.EvidenceProvenance(
        "provider-secret-label",
        "primary",
        "q1",
        "date" if pinned else "primary",
        provider_rank,
        provider_score,
        datetime(2026, 7, 12, tzinfo=timezone.utc),
        date_constraint_applied=pinned,
    )


def assessment_tuple(value):
    return (
        value.status,
        value.reason,
        value.independent_source_count,
        value.recent_source_count,
        value.original_source_count,
    )


def test_assessment_module_has_a_pure_import_boundary():
    source_path = Path(assessment.__file__)
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    imports = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    from_imports = {
        node.module or ""
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }
    forbidden = (
        "runtime", "provider", "cache", "prompt", "search_service",
        "subprocess", "requests", "httpx", "urllib.request",
    )
    joined = " ".join((*imports, *from_imports))
    assert not any(marker in joined for marker in forbidden)


def test_no_evidence_is_bounded_and_requests_fallback():
    result = assessment.assess_evidence((), plan_for(intent()), today=TODAY)
    assert assessment_tuple(result) == ("insufficient", "no_evidence", 0, 0, 0)
    assert result.missing == frozenset({"answer_slot"})
    assert result.next_action == "fallback"


def test_nonempty_but_irrelevant_evidence_is_an_answer_slot_gap_not_success():
    target = plan_for(intent("external_fact", "Acme founding date"))
    unrelated = evidence(
        title="Completely different weather report",
        snippet="Local weather forecast and unrelated public information",
    )

    result = assessment.assess_evidence((unrelated,), target, today=TODAY)

    assert result.status == "insufficient"
    assert result.reason == "answer_slot_mismatch"
    assert result.missing == frozenset({"answer_slot"})
    assert result.next_action == "assist"


def test_high_risk_requires_canonical_original_or_two_independent_sites():
    target = plan_for(intent("high_risk_metric", "Acme 2026 revenue", risk="high_risk_metric"))
    one = evidence(title="Acme 2026 revenue", snippet="Acme 2026 revenue public metric")
    insufficient = assessment.assess_evidence((one,), target, today=TODAY)
    assert insufficient.reason == "high_risk_needs_corroboration"
    assert insufficient.missing == frozenset({"original_source", "independent_source"})
    assert insufficient.next_action == "assist"

    two = assessment.assess_evidence((one, replace(one, url="https://beta.org/report")), target, today=TODAY)
    assert two.status == "sufficient"

    official = replace(one, url="https://acme.com/news/announcement", original_source=False)
    assert assessment.assess_evidence((official,), target, today=TODAY).status == "sufficient"


def test_explicit_source_slot_requires_a_bridge_computed_original_source():
    target = plan_for(contracts.SearchIntent(
        "search", "external_fact", "Acme announcement source",
        risk="external_fact", answer_slot="source", source_requested=True,
    ))
    repost = evidence(
        "random-news.cn",
        title="Acme announcement source",
        snippet="Acme announcement source copied report",
    )
    result = assessment.assess_evidence((repost,), target, today=TODAY)
    assert result.reason == "source_needs_original"
    assert result.missing == frozenset({"original_source"})
    assert result.next_action == "assist"

    official = replace(repost, url="https://acme.com/news/announcement")
    assert assessment.assess_evidence((official,), target, today=TODAY).status == "sufficient"


def test_forged_original_provider_rank_score_and_role_never_promote_quality():
    target = plan_for(intent("high_risk_metric", "Acme 2026 revenue", risk="high_risk_metric"))
    forged = evidence(
        title="Acme 2026 revenue",
        snippet="Acme 2026 revenue public metric",
        provenance=(provenance(provider_rank=1, provider_score=999999.0),),
        original_source=True,
    )
    result = assessment.assess_evidence((forged,), target, today=TODAY)
    assert result.reason == "high_risk_needs_corroboration"
    assert result.original_source_count == 0


def test_current_freshness_has_exact_missing_and_action():
    target = plan_for(intent("current", "Acme latest release", volatility="current"))
    stale = evidence(title="Acme latest release", snippet="Acme latest release details", published_at="2024-01-01")
    result = assessment.assess_evidence((stale,), target, today=TODAY)
    assert result.reason == "current_needs_recent_evidence"
    assert result.missing == frozenset({"freshness"})
    assert result.next_action == "targeted_followup"


def test_canonical_current_assessment_never_falls_back_to_the_host_calendar():
    target = plan_for(intent("current", "Acme latest release", volatility="current"))
    dated = evidence(
        title="Acme latest release",
        snippet="Acme latest release details",
        published_at=TODAY.isoformat(),
    )

    assert assessment.assess_evidence((dated,), target).reason == "current_needs_recent_evidence"
    assert assessment.assess_evidence((dated,), target, today=TODAY).status == "sufficient"


def test_event_target_date_weak_matchup_conflict_qualified_and_sufficient_states():
    target = plan_for(intent(
        "event_schedule",
        "2026 League MSI final matchup 2026-07-12",
        target_date=TODAY,
        volatility="live",
        answer_slot="event_matchup",
    ))
    other_day = evidence(
        title="League MSI final HLE vs BLG 2026-07-09",
        snippet="League MSI final schedule HLE vs BLG 2026-07-09",
    )
    missing_date = assessment.assess_evidence((other_day,), target, today=TODAY)
    assert missing_date.reason == "current_event_needs_target_date"
    assert missing_date.missing == frozenset({"target_date", "freshness"})

    weak = evidence(
        title="League schedule",
        snippet="League schedule information",
    )
    weak_result = assessment.assess_evidence((weak,), target, today=TODAY)
    assert weak_result.reason == "current_event_needs_strong_match"
    assert weak_result.missing == frozenset({"answer_slot", "claim_alignment"})

    first = evidence(
        "alpha.cn",
        title="League MSI final HLE vs BLG 2026-07-12",
        snippet="League MSI final schedule HLE vs BLG 2026-07-12",
    )
    second = evidence(
        "beta.org",
        title="League MSI final T1 vs GEN 2026-07-12",
        snippet="League MSI final schedule T1 vs GEN 2026-07-12",
    )
    conflict = assessment.assess_evidence((first, second), target, today=TODAY)
    assert conflict.reason == "event_matchup_conflict"
    assert conflict.missing == frozenset({"claim_alignment", "independent_source"})

    qualified = assessment.assess_evidence((first,), target, today=TODAY)
    assert qualified.status == "qualified"
    assert qualified.missing == frozenset({"original_source", "independent_source"})
    assert qualified.next_action == "stop"

    sufficient = assessment.assess_evidence(
        (first, replace(first, url="https://beta.org/schedule")), target, today=TODAY,
    )
    assert sufficient.status == "sufficient"
    assert sufficient.missing == frozenset()


def test_canonical_event_assessment_never_reparses_or_defaults_a_missing_typed_target_date():
    target = plan_for(intent(
        "event_schedule",
        "League MSI final matchup 2026-07-12",
        target_date=None,
        volatility="live",
        answer_slot="event_matchup",
    ))
    item = evidence(
        title="League MSI final HLE vs BLG 2026-07-12",
        snippet="League MSI final schedule HLE vs BLG 2026-07-12",
    )

    result = assessment.assess_evidence((item,), target, today=TODAY)

    assert result.reason == "current_event_needs_target_date"
    assert assessment.event_target_date(target, today=TODAY) is None


def test_date_pinned_matchup_requires_explicit_bridge_trust():
    target = plan_for(intent(
        "event_schedule", "League MSI final matchup", target_date=TODAY,
        volatility="live", answer_slot="event_matchup",
    ))
    terse = evidence(
        title="HLE vs BLG",
        snippet="League final schedule HLE vs BLG",
        published_at="",
        provenance=(provenance(pinned=True),),
    )
    assert assessment.assess_evidence((terse,), target, today=TODAY).reason == "current_event_needs_target_date"
    trusted = assessment.assess_evidence(
        (terse,), target, today=TODAY, trust_bridge_metadata=True,
    )
    assert trusted.status == "qualified"


def test_verified_page_content_requires_explicit_bridge_trust():
    target = plan_for(intent(
        "event_schedule", "League MSI final matchup", target_date=TODAY,
        volatility="live", answer_slot="event_matchup",
    ))
    item = evidence(
        title="League MSI final",
        snippet="schedule update",
        published_at="",
        verification=contracts.PageVerification(
            "verified", "League MSI final HLE vs BLG 2026-07-12",
        ),
    )
    assert assessment.assess_evidence((item,), target, today=TODAY).status == "insufficient"
    assert assessment.assess_evidence(
        (item,), target, today=TODAY, trust_bridge_metadata=True,
    ).status == "qualified"

    failed = replace(item, page_verification=contracts.PageVerification(
        "failed", "League MSI final HLE vs BLG 2026-07-12",
    ))
    assert assessment.assess_evidence(
        (failed,), target, today=TODAY, trust_bridge_metadata=True,
    ).status == "insufficient"


def test_numeric_conflict_is_scope_unit_range_and_domain_conservative():
    target = plan_for(intent("high_risk_metric", "Acme 2026 revenue", risk="high_risk_metric"))

    def metric(domain, value, *, scope="2026"):
        return evidence(
            domain,
            title=f"Acme {scope} revenue {value}",
            snippet=f"Acme {scope} annual revenue accounting net revenue {value}",
            path="/report",
        )

    assert assessment.assess_evidence(
        (metric("alpha.cn", "100万元"), metric("beta.org", "180万元")), target, today=TODAY,
    ).reason == "numeric_conflict"
    assert assessment.assess_evidence(
        (metric("alpha.cn", "100-180万元"), metric("beta.org", "150万元")), target, today=TODAY,
    ).status != "conflicting"
    assert assessment.assess_evidence(
        (metric("alpha.cn", "100万元"), metric("beta.org", "180人")), target, today=TODAY,
    ).status != "conflicting"
    assert assessment.assess_evidence(
        (metric("alpha.cn", "100万元", scope="2025"), metric("beta.org", "180万元")), target, today=TODAY,
    ).status != "conflicting"
    assert assessment.assess_evidence(
        (metric("www.alpha.cn", "100万元"), metric("news.alpha.cn", "180万元")), target, today=TODAY,
    ).status != "conflicting"


def test_numeric_conflict_does_not_align_different_same_unit_claims_on_multi_metric_pages():
    target = plan_for(intent("high_risk_metric", "Acme 2026 revenue", risk="high_risk_metric"))
    first = evidence(
        "alpha.cn",
        title="Acme 2026 revenue 100万元 and profit 50万元",
        snippet="Acme 2026 annual revenue 100万元; annual profit 50万元.",
    )
    second = evidence(
        "beta.org",
        title="Acme 2026 revenue 100万元 and profit 60万元",
        snippet="Acme 2026 annual revenue 100万元; annual profit 60万元.",
    )

    assert assessment.assess_evidence((first, second), target, today=TODAY).status != "conflicting"


def test_unrelated_numeric_disagreement_cannot_create_a_conflict():
    target = plan_for(intent("external_fact", "Acme founding date"))
    first = evidence(
        "alpha.cn", title="OtherCo annual revenue 100万元",
        snippet="OtherCo 2026 annual revenue accounting net revenue 100万元",
    )
    second = evidence(
        "beta.org", title="OtherCo annual revenue 180万元",
        snippet="OtherCo 2026 annual revenue accounting net revenue 180万元",
    )

    result = assessment.assess_evidence((first, second), target, today=TODAY)
    assert result.reason == "answer_slot_mismatch"
    assert result.status == "insufficient"


def test_matchup_dates_are_bound_to_the_local_claim_not_another_match_day():
    target = plan_for(intent(
        "event_schedule", "League final", target_date=TODAY,
        volatility="live", answer_slot="event_matchup",
    ))
    mixed = evidence(
        "alpha.cn",
        title="League 决赛赛程",
        snippet="7月9日 HLE vs BLG，7月12日 T1 vs GEN。",
    )
    agreeing = evidence(
        "beta.org",
        title="League 决赛赛程",
        snippet="7月12日 T1 vs GEN。",
    )
    disagreeing = replace(agreeing, snippet="7月12日 HLE vs BLG。")

    assert assessment.assess_evidence((mixed, agreeing), target, today=TODAY).status == "sufficient"
    assert assessment.assess_evidence((mixed, disagreeing), target, today=TODAY).reason == "event_matchup_conflict"


def test_event_conflict_does_not_treat_versions_or_numeric_ranges_as_teams():
    target = plan_for(intent(
        "event_schedule", "League final", target_date=TODAY,
        volatility="live", answer_slot="event_matchup",
    ))
    first = evidence(
        "alpha.cn", title="League 决赛赛程 2026-07-12",
        snippet="2026-07-12 version v1.2 vs v1.3; score range 3-2 vs 2-3.",
    )
    second = evidence(
        "beta.org", title="League 决赛赛程 2026-07-12",
        snippet="2026-07-12 version v2.0 vs v2.1; score range 2-1 vs 1-2.",
    )

    assert assessment.assess_evidence((first, second), target, today=TODAY).status != "conflicting"


def test_assessment_is_order_neutral_and_duplicate_paths_do_not_add_independence():
    target = plan_for(intent("high_risk_metric", "Acme 2026 revenue", risk="high_risk_metric"))
    first = evidence(
        "alpha.cn", title="Acme 2026 revenue 100万元",
        snippet="Acme 2026 annual revenue accounting net revenue 100万元",
    )
    second = evidence(
        "beta.org", title="Acme 2026 revenue 180万元",
        snippet="Acme 2026 annual revenue accounting net revenue 180万元",
    )
    assert assessment.assess_evidence((first, second), target, today=TODAY) == assessment.assess_evidence(
        (second, first), target, today=TODAY,
    )

    duplicate_paths = replace(
        first,
        provenance=(
            provenance(provider_rank=1),
            replace(provenance(provider_rank=2), provider_key="another-provider"),
        ),
    )
    result = assessment.assess_evidence(
        (duplicate_paths,), target, today=TODAY, trust_bridge_metadata=True,
    )
    assert result.independent_source_count == 1
    assert result.reason == "high_risk_needs_corroboration"


def test_conflict_candidate_bound_is_deterministic_beyond_eight_arrivals():
    target = plan_for(intent("high_risk_metric", "Acme 2026 revenue", risk="high_risk_metric"))
    conflict = (
        evidence(
            "a.cn", title="Acme 2026 revenue 100万元",
            snippet="Acme 2026 annual revenue accounting net revenue 100万元",
        ),
        evidence(
            "b.cn", title="Acme 2026 revenue 180万元",
            snippet="Acme 2026 annual revenue accounting net revenue 180万元",
        ),
    )
    neutral = tuple(
        evidence(
            f"z{index}.cn", title="Acme 2026 revenue report",
            snippet="Acme 2026 annual revenue report without a numeric claim",
        )
        for index in range(7)
    )
    items = (*neutral, *conflict)

    forward = assessment.assess_evidence(items, target, today=TODAY)
    reverse = assessment.assess_evidence(tuple(reversed(items)), target, today=TODAY)

    assert forward == reverse
    assert forward.reason == "numeric_conflict"


def test_followup_is_unique_bounded_non_recursive_and_dimension_driven():
    target = plan_for(intent(
        "event_schedule", "League MSI final matchup", target_date=TODAY,
        volatility="live", answer_slot="event_matchup",
    ))
    date_gap = contracts.EvidenceAssessment(
        "insufficient", "current_event_needs_target_date",
        frozenset({"target_date", "freshness"}), "targeted_followup",
    )
    followup = assessment.build_targeted_followup(target, date_gap, today=TODAY)
    assert followup is not None
    assert followup.variant_id == "followup"
    assert followup.purpose == "date"
    assert followup.target_date == TODAY
    assert len(followup.text) <= 200

    duplicate = replace(target, variants=(*target.variants, followup))
    assert assessment.build_targeted_followup(duplicate, date_gap, today=TODAY) is None

    conflict = contracts.EvidenceAssessment(
        "conflicting", "event_matchup_conflict",
        frozenset({"claim_alignment", "independent_source"}), "targeted_followup",
    )
    assert assessment.build_targeted_followup(target, conflict, today=TODAY).purpose == "conflict_resolution"

    official = contracts.EvidenceAssessment(
        "insufficient", "high_risk_needs_corroboration",
        frozenset({"original_source"}), "targeted_followup",
    )
    high_risk_plan = plan_for(intent("high_risk_metric", "Acme revenue", risk="high_risk_metric"))
    assert assessment.build_targeted_followup(high_risk_plan, official, today=TODAY).purpose == "official"

    corroboration = replace(official, missing=frozenset({"independent_source"}))
    assert assessment.build_targeted_followup(high_risk_plan, corroboration, today=TODAY).purpose == "corroboration"


def test_followup_does_not_invent_today_and_rejects_sanitized_text_duplicates():
    target = plan_for(intent("current", "Acme latest release", volatility="current"))
    freshness = contracts.EvidenceAssessment(
        "insufficient", "current_needs_recent_evidence",
        frozenset({"freshness"}), "targeted_followup",
    )

    followup = assessment.build_targeted_followup(target, freshness, today=TODAY)

    assert followup is not None
    assert followup.target_date is None
    assert TODAY.isoformat() not in followup.text
    duplicate = replace(
        target,
        variants=(*target.variants, replace(followup, variant_id="q2", text=followup.text.replace(" ", "  "))),
    )
    assert assessment.build_targeted_followup(duplicate, freshness, today=TODAY) is None


def test_sufficient_qualified_assist_and_zero_budget_never_generate_followup():
    target = plan_for(intent())
    sufficient = contracts.EvidenceAssessment("sufficient", "adequate_evidence")
    qualified = contracts.EvidenceAssessment("qualified", "current_event_single_source")
    assist = contracts.EvidenceAssessment(
        "insufficient", "high_risk_needs_corroboration",
        frozenset({"independent_source"}), "assist",
    )
    assert assessment.build_targeted_followup(target, sufficient, today=TODAY) is None
    assert assessment.build_targeted_followup(target, qualified, today=TODAY) is None
    assert assessment.build_targeted_followup(target, assist, today=TODAY) is None
    assert assessment.build_targeted_followup(replace(target, max_followups=0), replace(assist, next_action="targeted_followup"), today=TODAY) is None


def test_hostile_inputs_fail_closed_without_content_in_output():
    class HostileIterable:
        def __iter__(self):
            yield evidence()
            raise RuntimeError("https://private.example/query?token=secret")

    result = assessment.assess_evidence(HostileIterable(), plan_for(intent()), today=TODAY)
    assert result.reason == "no_evidence"
    rendered = repr(result)
    assert "private" not in rendered
    assert "secret" not in rendered
    assert assessment.assess_evidence((), object(), today=TODAY).reason == "no_evidence"

    hostile_missing = contracts.EvidenceAssessment(
        "insufficient", "no_evidence", object(), "targeted_followup",
    )
    assert hostile_missing.missing == frozenset()


def test_forged_malformed_typed_objects_fail_closed_instead_of_raising():
    target = plan_for(intent())
    followup_state = contracts.EvidenceAssessment(
        "insufficient", "no_evidence", frozenset({"answer_slot"}), "targeted_followup",
    )
    for field, value in (
        ("intent", object()),
        ("variants", object()),
        ("max_followups", object()),
    ):
        malformed = object.__new__(contracts.RetrievalPlan)
        for name in ("plan_id", "intent", "variants", "budget", "max_followups", "category"):
            object.__setattr__(malformed, name, getattr(target, name))
        object.__setattr__(malformed, field, value)
        result = assessment.assess_evidence((), malformed, today=TODAY)
        assert result.reason == "no_evidence"
        assert assessment.build_targeted_followup(malformed, followup_state, today=TODAY) is None

    malformed_item = object.__new__(contracts.Evidence)
    valid_item = evidence()
    for name in (
        "title", "url", "snippet", "source", "published_at", "provenance",
        "page_verification", "original_source",
    ):
        object.__setattr__(malformed_item, name, getattr(valid_item, name))
    object.__setattr__(malformed_item, "snippet", object())
    assert assessment.assess_evidence((malformed_item,), target, today=TODAY).reason == "no_evidence"

    malformed_state = object.__new__(contracts.EvidenceAssessment)
    for name in (
        "status", "reason", "missing", "next_action", "independent_source_count",
        "recent_source_count", "original_source_count",
    ):
        object.__setattr__(malformed_state, name, getattr(followup_state, name))
    object.__setattr__(malformed_state, "missing", object())
    assert assessment.build_targeted_followup(target, malformed_state, today=TODAY) is None


def test_assessment_and_followup_repr_do_not_expose_content_or_provider_identity():
    target = plan_for(intent(subject="private query words"))
    result = assessment.assess_evidence((evidence(),), target, today=TODAY)
    followup = assessment.build_targeted_followup(
        target,
        contracts.EvidenceAssessment(
            "insufficient", "current_needs_recent_evidence",
            frozenset({"freshness"}), "targeted_followup",
        ),
        today=TODAY,
    )
    assert "private query words" not in repr(target)
    assert followup is not None and "private query words" not in repr(followup)
    assert "provider-secret-label" not in repr(result)


def _legacy_oracle_rows():
    reasons = (
        "event_schedule", "high_risk_metric", "current", "volatile",
        "external_fact", "explicit_search",
    )
    rows = []
    for number in range(2048):
        reason = reasons[number % len(reasons)]
        scenario = (number // len(reasons)) % 16
        nonce = (number // (len(reasons) * 16)) % 4
        query = {
            "event_schedule": "2026英雄联盟MSI决赛对阵 2026-07-12",
            "high_risk_metric": "Acme 2026 收入",
            "current": "Acme 最新版本",
            "volatile": "Acme 最新消息",
            "external_fact": "Acme 成立时间",
            "explicit_search": "搜索 Acme 资料",
        }[reason]
        legacy_plan = search_service.SearchPlan(
            search_service.SearchDecision("search", reason, query),
            (query, f"{query} 官方"),
            category="news" if number & 1 else "general",
        )

        def item(domain, title, snippet, published="2026-07-12", path="/article", pinned=False, original=False):
            return search_service.SearchEvidence(
                title,
                f"https://{domain}{path}/{nonce}",
                snippet,
                published_at=published,
                date_pinned_retrieval=pinned,
                original_source=original,
                provider_ids=("forged",),
                provider_rank=1,
            )

        def generic(domain="alpha.cn", published="2026-07-12", path="/article", original=False):
            return item(domain, f"Acme {query}", f"Acme {query} 公开资料详细说明", published, path, original=original)

        def event(domain, pair, day="2026-07-12", pinned=False):
            return item(
                domain, f"MSI 决赛 {pair} {day}",
                f"英雄联盟 MSI 决赛赛程 {pair} {day}", day,
                path="/schedule", pinned=pinned,
            )

        def metric(domain, value, scope="2026"):
            return item(
                domain, f"Acme {scope} 收入 {value}",
                f"Acme {scope} 年度收入统计口径 净收入 {value}", path="/report",
            )

        scenarios = {
            0: (),
            1: (generic(),),
            2: (generic("acme.com", path="/news/announcement"),),
            3: (generic("alpha.cn"), generic("beta.org")),
            4: (generic(published="2024-01-01"),),
            5: (event("alpha.cn", "HLE vs BLG", "2026-07-09"),),
            6: (event("alpha.cn", "HLE vs BLG"),),
            7: (event("alpha.cn", "HLE vs BLG"), event("beta.org", "T1 vs GEN")),
            8: (metric("alpha.cn", "100万元"), metric("beta.org", "180万元")),
            9: (metric("alpha.cn", "100-180万元"), metric("beta.org", "150万元")),
            10: (metric("alpha.cn", "100万元"), metric("beta.org", "180人")),
            11: (metric("alpha.cn", "100万元", "2025"), metric("beta.org", "180万元")),
            12: (generic(original=True),),
            13: (event("alpha.cn", "HLE vs BLG", day="", pinned=True),),
            14: (generic("bad url"),),
            15: (generic("www.alpha.cn"), generic("news.alpha.cn")),
        }
        assessed = search_service.assess_search_evidence(
            scenarios[scenario], legacy_plan, today=TODAY,
        )
        rows.append((
            assessed.status,
            assessed.reason,
            assessed.independent_source_count,
            assessed.recent_source_count,
            assessed.original_source_count,
            search_service.build_targeted_followup_query(
                legacy_plan, assessed, today=TODAY,
            ),
        ))
    return rows


def test_detached_pre_extraction_legacy_oracle_digest_is_exact():
    assert len(ORACLE_SOURCE_COMMIT) == 40
    payload = json.dumps(
        _legacy_oracle_rows(), ensure_ascii=False, separators=(",", ":"),
    ).encode()
    assert sha256(payload).hexdigest() == ORACLE_DIGEST


def test_module_import_is_deterministic_and_side_effect_free():
    before = set(sys.modules)
    imported = importlib.reload(assessment)
    after = set(sys.modules)
    assert imported is assessment
    assert not any(name.startswith("qq_hermes_bridge.runtime") for name in after - before)


def test_isolated_import_does_not_load_runtime_provider_or_legacy_service():
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys; import qq_hermes_bridge.search.assessment; "
                "blocked=('qq_hermes_bridge.runtime','qq_hermes_bridge.search_provider',"
                "'qq_hermes_bridge.search_service'); "
                "raise SystemExit(1 if any(name in sys.modules for name in blocked) else 0)"
            ),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert completed.returncode == 0
    assert completed.stdout == ""
    assert completed.stderr == ""
