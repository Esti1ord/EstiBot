"""Explicit v1/v2 adapters for the staged search migration.

These adapters are the only intended dependency from the new package to the
legacy search dataclasses.  They are temporary compatibility seams owned by
Phase 7, when v1 orchestration and its dataclasses are removed.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timezone
from typing import Iterable, Mapping
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from qq_hermes_bridge import search_service as v1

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


_TRACKING_KEYS = frozenset({
    "dclid", "fbclid", "gclid", "igshid", "mc_cid", "mc_eid", "msclkid",
    "ref", "ref_src", "spm", "yclid",
})


def _canonical_url(value: object) -> str:
    raw = str(value or "").strip()
    try:
        parsed = urlsplit(raw)
    except ValueError:
        return raw
    query = urlencode([
        (key, item)
        for key, item in parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=40)
        if key.casefold() not in _TRACKING_KEYS and not key.casefold().startswith("utm_")
    ])
    return urlunsplit((parsed.scheme.casefold(), parsed.netloc.casefold(), parsed.path or "/", query, ""))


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
    merged: dict[str, Evidence] = {}
    order: list[str] = []
    for item in items:
        if not isinstance(item, Evidence):
            continue
        key = _canonical_url(item.url) or f"{item.title}\0{item.snippet}"
        existing = merged.get(key)
        if existing is None:
            merged[key] = item
            order.append(key)
            continue
        provenance = tuple(dict.fromkeys((*existing.provenance, *item.provenance)))
        verification = existing.page_verification
        if verification.status != "verified" and item.page_verification.status == "verified":
            verification = item.page_verification
        merged[key] = replace(
            existing,
            provenance=provenance,
            page_verification=verification,
            original_source=existing.original_source or item.original_source,
        )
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


def _intent_classes(reason: str, subject: str, *, source_requested: bool) -> tuple[str, str, str]:
    if source_requested:
        answer_slot = "source"
    elif reason == "event_schedule":
        answer_slot = "event_matchup"
    elif reason == "high_risk_metric":
        answer_slot = "metric"
    elif any(marker in subject.casefold() for marker in ("版本", "version", "release")):
        answer_slot = "version"
    elif any(marker in subject.casefold() for marker in ("官宣", "公告", "announcement")):
        answer_slot = "announcement"
    else:
        answer_slot = "general"
    if reason == "event_schedule":
        return "live", "external_fact", answer_slot
    if reason == "high_risk_metric":
        return "current", "high_risk_metric", answer_slot
    if reason in {"current", "volatile", "explicit_search"}:
        return "current", "external_fact", answer_slot
    if reason == "external_fact":
        return "stable", "external_fact", answer_slot
    return "stable", "ordinary", answer_slot


def v1_plan_to_intent(
    plan: v1.SearchPlan,
    *,
    target_date: date | None = None,
    timezone_name: str = "Asia/Shanghai",
    source_requested: bool = False,
) -> SearchIntent:
    volatility, risk, answer_slot = _intent_classes(
        plan.decision.reason,
        plan.decision.query,
        source_requested=source_requested,
    )
    return SearchIntent(
        action=plan.decision.action,
        reason=plan.decision.reason,
        subject=plan.decision.query,
        volatility=volatility,
        risk=risk,
        answer_slot=answer_slot,
        target_date=target_date,
        source_requested=source_requested,
        timezone_name=timezone_name,
    )


def v1_plan_to_v2(
    plan: v1.SearchPlan,
    *,
    plan_id: str,
    target_date: date | None = None,
    timezone_name: str = "Asia/Shanghai",
    source_requested: bool = False,
) -> RetrievalPlan:
    variants = tuple(
        QueryVariant(
            variant_id=f"q{index}",
            text=query,
            purpose=("primary" if index == 1 else "date" if target_date and target_date.isoformat() in query else "official"),
            language="en" if query.isascii() else "zh",
            target_date=target_date if target_date and target_date.isoformat() in query else None,
        )
        for index, query in enumerate(plan.queries[:4], start=1)
    )
    return RetrievalPlan(
        plan_id=plan_id,
        intent=v1_plan_to_intent(
            plan,
            target_date=target_date,
            timezone_name=timezone_name,
            source_requested=source_requested,
        ),
        variants=variants,
        budget=RetrievalBudget(
            total_seconds=plan.total_budget_seconds,
            max_candidates=plan.candidate_results,
            max_prompt_evidence=plan.max_results,
        ),
    )


def _assessment_policy(status: str, reason: str) -> tuple[frozenset[str], str]:
    if status in {"sufficient", "qualified"}:
        return frozenset(), "stop"
    if reason in {"current_event_needs_target_date", "current_needs_recent_evidence"}:
        return frozenset({"target_date", "freshness"}), "targeted_followup"
    if reason in {"high_risk_needs_corroboration"}:
        return frozenset({"original_source", "independent_source"}), "assist"
    if reason in {"numeric_conflict", "event_matchup_conflict"}:
        return frozenset({"claim_alignment", "independent_source"}), "targeted_followup"
    if reason == "current_event_needs_strong_match":
        return frozenset({"answer_slot", "claim_alignment"}), "targeted_followup"
    return frozenset({"answer_slot"}), "reply_uncertain"


def v1_assessment_to_v2(assessment: v1.EvidenceAssessment | None) -> EvidenceAssessment | None:
    if assessment is None:
        return None
    missing, next_action = _assessment_policy(assessment.status, assessment.reason)
    return EvidenceAssessment(
        status=assessment.status,
        reason=assessment.reason,
        missing=missing,
        next_action=next_action,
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
