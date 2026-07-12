"""Explicit v1/v2 adapters for the staged search migration.

These adapters are the only intended dependency from the new package to the
legacy search dataclasses.  They are temporary compatibility seams owned by
Phase 7, when v1 orchestration and its dataclasses are removed.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from typing import Iterable, Mapping

from qq_hermes_bridge import search_service as v1

from . import assessment as canonical_assessment
from . import planner, policy, ranking
from .contracts import (
    Evidence,
    EvidenceAssessment,
    EvidenceProvenance,
    PageVerification,
    QueryVariant,
    RetrievalBudget,
    RetrievalPlan,
    SearchExecutionSummary,
    SearchIntent,
    SearchOutcome,
    SearchRequest,
    SearchResponse,
)


def _role_for_provider(provider_key: str, role_by_provider: Mapping[str, str] | None) -> str:
    role = str((role_by_provider or {}).get(provider_key, "primary") or "primary")
    return role if role in {"primary", "assist", "fallback"} else "primary"


def v1_request_to_v2(request: v1.SearchRequest, *, variant_id: str = "", purpose: str = "primary") -> SearchRequest:
    return SearchRequest(
        query=request.query,
        max_results=request.max_results,
        category=request.category,
        timeout_seconds=request.timeout_seconds,
        query_variant_id=variant_id,
        query_purpose=purpose,
    )


def v2_request_to_v1(request: SearchRequest) -> v1.SearchRequest:
    return v1.SearchRequest(
        query=request.query,
        max_results=request.max_results,
        category=request.category,
        timeout_seconds=request.timeout_seconds,
    )


def v1_evidence_to_v2(
    item: v1.SearchEvidence,
    *,
    provider_keys: Iterable[str] = (),
    role_by_provider: Mapping[str, str] | None = None,
    query_variant_id: str = "",
    query_purpose: str = "primary",
    retrieved_at: datetime | None = None,
    cached: bool = False,
    date_constraint_applied: bool = False,
    domain_constraint_applied: bool = False,
    trust_bridge_metadata: bool = False,
) -> Evidence:
    """Convert one legacy item while rejecting provider-authored trust flags.

    Callers at a bridge-owned post-orchestration boundary may explicitly set
    ``trust_bridge_metadata``.  Provider adapters must leave it false and supply
    their bridge-computed provider/query metadata separately.
    """
    keys = tuple(dict.fromkeys(
        str(key or "unknown")[:64]
        for key in (
            tuple(provider_keys)
            or (tuple(item.provider_ids) if trust_bridge_metadata else ("unknown",))
        )
    ))[:16]
    when = retrieved_at or datetime.now(timezone.utc)
    rank = item.provider_rank if trust_bridge_metadata else 0
    provenance = tuple(
        EvidenceProvenance(
            provider_key=key,
            role=_role_for_provider(key, role_by_provider),
            query_variant_id=query_variant_id,
            query_purpose=query_purpose,
            provider_rank=rank,
            provider_score=None,
            retrieved_at=when,
            date_constraint_applied=(
                bool(item.date_pinned_retrieval)
                if trust_bridge_metadata
                else bool(date_constraint_applied)
            ),
            domain_constraint_applied=bool(domain_constraint_applied),
            cached=bool(cached),
        )
        for key in keys
    )
    verification = PageVerification(
        status="verified" if trust_bridge_metadata and item.page_fetched else "not_attempted",
        excerpt=item.page_excerpt if trust_bridge_metadata else "",
        published_at=item.published_at if trust_bridge_metadata else "",
        verified_at=when if trust_bridge_metadata and item.page_fetched else None,
    )
    return Evidence(
        title=item.title,
        url=item.url,
        snippet=item.snippet,
        source=item.source,
        published_at=item.published_at,
        provenance=provenance,
        page_verification=verification,
        original_source=bool(item.original_source) if trust_bridge_metadata else False,
    )


def v2_evidence_to_v1(item: Evidence) -> v1.SearchEvidence:
    ranks = tuple(record.provider_rank for record in item.provenance if record.provider_rank > 0)
    verification = item.page_verification
    return v1.SearchEvidence(
        title=item.title,
        url=item.url,
        snippet=item.snippet,
        source=item.source,
        published_at=item.published_at,
        provider_ids=tuple(dict.fromkeys(record.provider_key for record in item.provenance)),
        provider_rank=min(ranks) if ranks else 0,
        page_excerpt=verification.excerpt,
        page_fetched=verification.status == "verified",
        date_pinned_retrieval=any(record.date_constraint_applied for record in item.provenance),
        original_source=item.original_source,
    )


def merge_evidence(items: Iterable[Evidence]) -> tuple[Evidence, ...]:
    """Deduplicate evidence while retaining every independent retrieval path."""
    merged: dict[tuple[str, ...], Evidence] = {}
    order: list[tuple[str, ...]] = []
    for item in items:
        if not isinstance(item, Evidence):
            continue
        key = ranking.evidence_dedupe_key(item)
        existing = merged.get(key)
        if existing is None:
            merged[key] = item
            order.append(key)
            continue
        merged[key] = ranking.prefer_duplicate(existing, item)
    return tuple(merged[key] for key in order)


def v1_response_to_v2(
    response: v1.SearchResponse,
    *,
    role_by_provider: Mapping[str, str] | None = None,
    retrieved_at: datetime | None = None,
    trust_bridge_metadata: bool = False,
) -> SearchResponse:
    evidence = tuple(
        v1_evidence_to_v2(
            item,
            role_by_provider=role_by_provider,
            retrieved_at=retrieved_at,
            cached=response.cached,
            trust_bridge_metadata=trust_bridge_metadata,
        )
        for item in response.results
        if isinstance(item, v1.SearchEvidence)
    )
    return SearchResponse(
        ok=response.ok,
        results=merge_evidence(evidence),
        error_type=response.error_type,
        cached=response.cached,
        execution_summary=v1_summary_to_v2(response.stage_summary),
    )


def v2_response_to_v1(
    response: SearchResponse,
    *,
    stage_summary: v1.SearchStageSummary | None = None,
) -> v1.SearchResponse:
    return v1.SearchResponse(
        ok=response.ok,
        results=tuple(v2_evidence_to_v1(item) for item in response.results),
        error_type=response.error_type,
        cached=response.cached,
        stage_summary=stage_summary or v2_summary_to_v1(response.execution_summary),
    )


def v1_plan_to_intent(
    plan: v1.SearchPlan,
    *,
    target_date: date | None = None,
    operational_date: date | None = None,
    timezone_name: str = "Asia/Shanghai",
    source_requested: bool | None = None,
    raw_text: object = "",
) -> SearchIntent:
    """Phase 7 projection through the canonical typed intent policy."""
    intent = policy.intent_from_decision(
        plan.decision.action,
        plan.decision.reason,
        plan.decision.query,
        raw_text=raw_text if isinstance(raw_text, str) and raw_text else plan.decision.query,
        operational_date=operational_date,
        timezone_name=timezone_name,
        source_requested=source_requested,
    )
    return replace(intent, target_date=target_date, date_range=None) if target_date is not None else intent


def v1_plan_to_v2(
    plan: v1.SearchPlan,
    *,
    plan_id: str,
    target_date: date | None = None,
    operational_date: date | None = None,
    timezone_name: str = "Asia/Shanghai",
    source_requested: bool | None = None,
    raw_text: object = "",
) -> RetrievalPlan:
    intent = v1_plan_to_intent(
        plan,
        target_date=target_date,
        operational_date=operational_date,
        timezone_name=timezone_name,
        source_requested=source_requested,
        raw_text=raw_text,
    )
    canonical = planner.build_retrieval_plan(
        intent,
        options=planner.PlannerOptions(
            max_results=plan.max_results,
            candidate_results=plan.candidate_results,
            total_budget_seconds=plan.total_budget_seconds,
        ),
        plan_id_factory=lambda: plan_id,
    )
    canonical_by_text = {variant.text: variant for variant in canonical.variants}
    variants: list[QueryVariant] = []
    for index, query in enumerate(plan.queries[:4], start=1):
        text = query if isinstance(query, str) else ""
        if not text or any(item.text.casefold() == text.casefold() for item in variants):
            continue
        metadata = canonical_by_text.get(text)
        variants.append(QueryVariant(
            variant_id=f"q{index}",
            text=text,
            purpose=metadata.purpose if metadata is not None else "primary",
            language=metadata.language if metadata is not None else ("en" if text.isascii() else "zh"),
            target_date=metadata.target_date if metadata is not None else None,
            preferred_domains=metadata.preferred_domains if metadata is not None else (),
        ))
    return RetrievalPlan(
        plan_id=canonical.plan_id,
        intent=intent,
        variants=tuple(variants),
        budget=canonical.budget,
        max_followups=canonical.max_followups,
        category=plan.category,
    )


def v2_plan_to_v1(plan: RetrievalPlan) -> v1.SearchPlan:
    """Losslessly project a canonical typed plan into the Phase 7 v1 shape."""
    return v1.SearchPlan(
        decision=v1.SearchDecision(
            action=plan.intent.action,
            reason=plan.intent.reason,
            query=plan.intent.subject,
        ),
        queries=tuple(variant.text for variant in plan.variants),
        max_results=plan.budget.max_prompt_evidence,
        candidate_results=plan.budget.max_candidates,
        category=plan.category,
        total_budget_seconds=plan.budget.total_seconds,
    )


def v1_plan_to_ranking_plan(plan: v1.SearchPlan) -> RetrievalPlan:
    """Project already-decided v1 ranking inputs without reclassification."""
    intent = SearchIntent(
        action=plan.decision.action,
        reason=plan.decision.reason,
        subject=plan.decision.query,
    )
    variants = tuple(
        QueryVariant(
            variant_id=f"q{index}",
            text=query,
            purpose="primary",
            language="en" if query.isascii() else "zh",
        )
        for index, query in enumerate(plan.queries, start=1)
        if isinstance(query, str) and query
    )
    return RetrievalPlan(
        plan_id="v1-ranking",
        intent=intent,
        variants=variants,
        budget=RetrievalBudget(
            total_seconds=plan.total_budget_seconds,
            max_candidates=plan.candidate_results,
            max_prompt_evidence=plan.max_results,
        ),
        category=plan.category,
    )


def v1_plan_to_assessment_plan(
    plan: v1.SearchPlan,
    *,
    today: date | None = None,
) -> RetrievalPlan:
    """Project an already-decided v1 plan into typed assessment semantics."""
    current_date = today if type(today) is date else date.today()
    intent = v1_plan_to_intent(
        plan,
        operational_date=current_date,
        raw_text=plan.decision.query,
    )
    if intent.reason == "event_schedule" and intent.target_date is None:
        # Named Phase 7 compatibility behavior: the old assessment treated a
        # date-less event as today. Canonical typed assessment never does.
        intent = replace(intent, target_date=current_date)
    # The five-field v1 assessment never enforced an explicit-source answer
    # slot. Keep that historical exception isolated to this Phase 7 wrapper.
    if intent.source_requested or intent.answer_slot == "source":
        intent = replace(intent, source_requested=False, answer_slot="general")
    variants = tuple(
        QueryVariant(
            variant_id=f"q{index}",
            text=query,
            purpose="primary",
            language="en" if query.isascii() else "zh",
            target_date=intent.target_date if intent.reason == "event_schedule" else None,
        )
        for index, query in enumerate(plan.queries, start=1)
        if isinstance(query, str) and query
    )
    return RetrievalPlan(
        plan_id="v1-assessment",
        intent=intent,
        variants=variants,
        budget=RetrievalBudget(
            total_seconds=plan.total_budget_seconds,
            max_candidates=plan.candidate_results,
            max_prompt_evidence=plan.max_results,
        ),
        category=plan.category,
    )


def assess_v1_evidence(
    evidence: Iterable[v1.SearchEvidence],
    plan: v1.SearchPlan,
    *,
    today: date | None = None,
) -> v1.EvidenceAssessment:
    """Phase 7 lossless wrapper around canonical typed assessment."""
    compatibility_today = today if type(today) is date else date.today()
    typed_items: list[Evidence] = []
    try:
        for index, item in enumerate(evidence):
            if index >= 200:
                break
            if isinstance(item, v1.SearchEvidence):
                typed_items.append(_v1_evidence_to_ranking_evidence(item))
    except Exception:
        typed_items = []
    assessed = canonical_assessment.assess_evidence(
        tuple(typed_items),
        v1_plan_to_assessment_plan(plan, today=compatibility_today),
        today=compatibility_today,
        trust_bridge_metadata=True,
        legacy_empty_relevance_compatibility=True,
    )
    projected = v2_assessment_to_v1(assessed)
    assert projected is not None
    return projected


def build_v1_targeted_followup_query(
    plan: v1.SearchPlan,
    assessment: v1.EvidenceAssessment,
    *,
    today: date | None = None,
) -> str:
    """Preserve exact historical text while delegating construction to v2."""
    typed_plan = v1_plan_to_assessment_plan(plan, today=today)
    typed_assessment = v1_assessment_to_v2(assessment)
    if typed_assessment is None or assessment.status in {"sufficient", "qualified"}:
        return ""
    if assessment.status == "conflicting":
        missing = frozenset({"claim_alignment", "independent_source"})
    elif plan.decision.reason == "high_risk_metric":
        missing = frozenset({"original_source", "independent_source"})
    elif ranking.is_time_sensitive(typed_plan):
        missing = frozenset({"freshness"})
        compatibility_date = today if type(today) is date else date.today()
        typed_plan = replace(
            typed_plan,
            intent=replace(typed_plan.intent, target_date=compatibility_date),
        )
    else:
        missing = frozenset({"original_source"})
    followup = canonical_assessment.build_targeted_followup(
        typed_plan,
        replace(
            typed_assessment,
            missing=missing,
            next_action="targeted_followup",
        ),
        today=today,
    )
    if followup is None:
        return ""
    existing = {
        query.casefold()
        for query in plan.queries
        if isinstance(query, str)
    }
    return "" if followup.text.casefold() in existing else followup.text


_RANKING_PROJECTION_TIME = datetime(1970, 1, 1, tzinfo=timezone.utc)
_RANKING_METADATA_PROVIDER = "__qq_hermes_v1_ranking_metadata__"


@dataclass(frozen=True, repr=False)
class _LegacyRankingMetadata(EvidenceProvenance):
    """Type-tagged, non-rendering metadata used only inside the v1 wrapper."""


def v1_evidence_to_ranking_evidence(item: v1.SearchEvidence) -> Evidence:
    """Project bridge-owned v1 evidence without inventing public provenance."""
    return v1_evidence_to_v2(
        item,
        provider_keys=item.provider_ids,
        retrieved_at=_RANKING_PROJECTION_TIME,
        trust_bridge_metadata=True,
    )


def _v1_evidence_to_ranking_evidence(item: v1.SearchEvidence) -> Evidence:
    """Lossless internal projection, including provider-less legacy metadata."""
    projected = v1_evidence_to_ranking_evidence(item)
    if item.provider_ids or not (item.provider_rank > 0 or item.date_pinned_retrieval):
        return projected
    metadata = _LegacyRankingMetadata(
        provider_key=_RANKING_METADATA_PROVIDER,
        role="primary",
        query_variant_id="",
        query_purpose="primary",
        provider_rank=item.provider_rank,
        provider_score=None,
        retrieved_at=_RANKING_PROJECTION_TIME,
        date_constraint_applied=item.date_pinned_retrieval,
    )
    return replace(projected, provenance=(metadata,))


def ranking_evidence_to_v1(item: Evidence) -> v1.SearchEvidence:
    """Project canonical ranking output to the exact legacy shape."""
    projected = v2_evidence_to_v1(item)
    return replace(
        projected,
        provider_ids=tuple(
            record.provider_key
            for record in item.provenance
            if not isinstance(record, _LegacyRankingMetadata)
        ),
    )


def _prefer_v1_duplicate(
    left: v1.SearchEvidence,
    right: v1.SearchEvidence,
) -> v1.SearchEvidence:
    """Preserve the historical provider-rank tie rule only at the v1 seam."""
    left_typed = _v1_evidence_to_ranking_evidence(left)
    right_typed = _v1_evidence_to_ranking_evidence(right)
    left_quality = (ranking.completeness_score(left_typed), -max(0, left.provider_rank))
    right_quality = (ranking.completeness_score(right_typed), -max(0, right.provider_rank))
    if right_quality != left_quality:
        winner = right if right_quality > left_quality else left
    else:
        winner = min(
            (left, right),
            key=lambda item: (
                item.title.casefold(),
                item.snippet.casefold(),
                item.url.casefold(),
            ),
        )
    providers = tuple(dict.fromkeys((*left.provider_ids, *right.provider_ids)))
    ranks = [rank for rank in (left.provider_rank, right.provider_rank) if rank > 0]
    return replace(
        winner,
        provider_ids=providers,
        provider_rank=min(ranks) if ranks else 0,
        date_pinned_retrieval=(
            left.date_pinned_retrieval or right.date_pinned_retrieval
        ),
    )


def rank_v1_evidence(
    evidence: Iterable[v1.SearchEvidence],
    plan: v1.SearchPlan,
    *,
    today: date | None = None,
) -> tuple[v1.SearchEvidence, ...]:
    """Phase 7 lossless wrapper around canonical typed ranking."""
    deduplicated: dict[tuple[str, ...], v1.SearchEvidence] = {}
    try:
        for index, item in enumerate(evidence):
            if index >= 200:
                break
            if isinstance(item, v1.SearchEvidence):
                key = ranking.evidence_dedupe_key(_v1_evidence_to_ranking_evidence(item))
                if key in deduplicated:
                    deduplicated[key] = _prefer_v1_duplicate(deduplicated[key], item)
                else:
                    deduplicated[key] = item
    except Exception:
        return ()
    typed = tuple(_v1_evidence_to_ranking_evidence(item) for item in deduplicated.values())
    legacy_by_key = {
        ranking.evidence_dedupe_key(typed_item): legacy_item
        for typed_item, legacy_item in zip(typed, deduplicated.values())
    }
    ranked = ranking.rank_evidence(
        typed,
        v1_plan_to_ranking_plan(plan),
        today=today,
        trust_bridge_metadata=True,
    )
    return tuple(
        replace(legacy_by_key[ranking.evidence_dedupe_key(item)], original_source=item.original_source)
        for item in ranked
    )


def v1_assessment_to_v2(assessment: v1.EvidenceAssessment | None) -> EvidenceAssessment | None:
    """Lossy Phase 7 projection for callers that only retained the v1 shape.

    Canonical assessment callers keep the authoritative missing dimensions and
    next action directly.  This adapter cannot reconstruct them from a legacy
    reason string, so it uses one fixed fail-closed policy.
    """
    if assessment is None:
        return None
    stopped = assessment.status in {"sufficient", "qualified"}
    return EvidenceAssessment(
        status=assessment.status,
        reason=assessment.reason,
        missing=frozenset() if stopped else frozenset({"answer_slot"}),
        next_action="stop" if stopped else "reply_uncertain",
        independent_source_count=assessment.independent_source_count,
        recent_source_count=assessment.recent_source_count,
        original_source_count=assessment.original_source_count,
    )


def v2_assessment_to_v1(assessment: EvidenceAssessment | None) -> v1.EvidenceAssessment | None:
    if assessment is None:
        return None
    return v1.EvidenceAssessment(
        status=assessment.status,
        reason=assessment.reason,
        independent_source_count=assessment.independent_source_count,
        recent_source_count=assessment.recent_source_count,
        original_source_count=assessment.original_source_count,
    )


def v1_summary_to_v2(summary: v1.SearchStageSummary) -> SearchExecutionSummary:
    return SearchExecutionSummary(**{
        name: getattr(summary, name)
        for name in SearchExecutionSummary.__dataclass_fields__
    })


def v2_summary_to_v1(summary: SearchExecutionSummary) -> v1.SearchStageSummary:
    return v1.SearchStageSummary(**{
        name: getattr(summary, name)
        for name in v1.SearchStageSummary.__dataclass_fields__
    })


def outcome_to_v1_result(outcome: SearchOutcome) -> dict[str, object]:
    response = (
        v2_response_to_v1(outcome.response, stage_summary=v2_summary_to_v1(outcome.execution_summary))
        if outcome.response is not None
        else None
    )
    return {
        "decision": v1.SearchDecision(
            action=outcome.intent.action,
            reason=outcome.intent.reason,
            query=outcome.intent.subject,
        ),
        "response": response,
        "status": outcome.status,
        "assessment": v2_assessment_to_v1(outcome.assessment),
        "followup_attempted": outcome.followup_attempted,
        "context": outcome.rendered_context,
        "duration_ms": outcome.duration_ms,
    }
