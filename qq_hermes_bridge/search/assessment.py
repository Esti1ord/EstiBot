"""Pure evidence sufficiency and targeted follow-up policy.

The module consumes only typed search contracts plus pure policy, planner, and
ranking helpers.  Provider transports, runtime globals, caches, prompts, chat
context, and the legacy search service are deliberately outside this boundary.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime
import math
from numbers import Real
import re
from typing import Iterable, Sequence

from . import planner, policy, ranking
from .contracts import (
    Evidence,
    EvidenceAssessment,
    EvidenceProvenance,
    PageVerification,
    QueryVariant,
    RetrievalBudget,
    RetrievalPlan,
    SearchIntent,
)


_NUMBER_WITH_UNIT_RE = re.compile(
    r"(?<![\w.])(-?\d{1,3}(?:,\d{3})*(?:\.\d+)?|-?\d+(?:\.\d+)?)\s*"
    r"(%|％|万美元|亿元|万元|人民币|美元|万|亿|元|人|户|次|台|套|家|名|位|倍)(?!\w)",
    re.IGNORECASE,
)
_NUMERIC_CONTEXT_STOPWORDS = frozenset({"最新", "官方", "数据", "显示", "目前", "现在", "大约", "约为"})
_NUMERIC_SCOPE_RE = re.compile(
    r"\b(?:19|20|21)\d{2}\b|\bq[1-4]\b|(?:版本|version|v)\s*\d+(?:\.\d+){1,3}",
    re.IGNORECASE,
)
_MATCHUP_RE = re.compile(
    r"(?i)([A-Za-z0-9][A-Za-z0-9._-]{1,20})\s*(?:vs\.?|v\.?|对阵|迎战|打)\s*"
    r"([A-Za-z0-9][A-Za-z0-9._-]{1,20})"
)
_VERSION_ENTITY_RE = re.compile(r"(?i)^v(?:ersion)?\d+(?:\.\d+)+$")
_LATIN_ENTITY_RE = re.compile(
    r"(?<![@A-Za-z0-9_])([A-Za-z][A-Za-z0-9.+_-]{1,31})(?![@A-Za-z0-9_])"
)
_LATIN_ENTITY_STOPWORDS = frozenset({
    "and", "for", "from", "latest", "look", "news", "official", "search",
    "the", "today", "up",
})
_FOLLOWUP_VARIANT_ID = "followup"


def _safe_plan(plan: object) -> RetrievalPlan | None:
    """Revalidate typed input so forged dataclass instances fail closed."""
    if not isinstance(plan, RetrievalPlan):
        return None
    try:
        intent = plan.intent
        budget = plan.budget
        raw_variants = plan.variants
        if not isinstance(intent, SearchIntent) or not isinstance(budget, RetrievalBudget):
            return None
        if not all(type(value) is str for value in (
            plan.plan_id, plan.category, intent.action, intent.reason,
            intent.subject, intent.volatility, intent.risk, intent.answer_slot,
            intent.timezone_name,
        )):
            return None
        if type(plan.max_followups) is not int or type(intent.source_requested) is not bool:
            return None
        if intent.target_date is not None and type(intent.target_date) is not date:
            return None
        if intent.date_range is not None and not (
            isinstance(intent.date_range, tuple)
            and len(intent.date_range) == 2
            and all(type(value) is date for value in intent.date_range)
        ):
            return None
        if not isinstance(intent.planning_facets, frozenset) or not all(
            type(value) is str for value in intent.planning_facets
        ):
            return None
        if not all(
            isinstance(value, Real) and not isinstance(value, bool)
            for value in (
                budget.total_seconds,
                budget.tavily_basic_request_limit,
                budget.anysearch_call_limit,
                budget.searxng_call_limit,
                budget.page_fetch_limit,
                budget.max_candidates,
                budget.max_prompt_evidence,
            )
        ):
            return None
        safe_intent = SearchIntent(
            intent.action,
            intent.reason,
            intent.subject,
            volatility=intent.volatility,
            risk=intent.risk,
            answer_slot=intent.answer_slot,
            target_date=intent.target_date,
            date_range=intent.date_range,
            source_requested=intent.source_requested,
            timezone_name=intent.timezone_name,
            planning_facets=intent.planning_facets,
        )
        if safe_intent != intent:
            return None
        if not isinstance(raw_variants, (tuple, list)):
            return None
        variants: list[QueryVariant] = []
        for item in raw_variants[:4]:
            if not isinstance(item, QueryVariant):
                return None
            if not all(type(value) is str for value in (
                item.variant_id, item.text, item.purpose, item.language,
            )):
                return None
            if item.target_date is not None and type(item.target_date) is not date:
                return None
            if not isinstance(item.preferred_domains, tuple) or not all(
                type(value) is str for value in item.preferred_domains
            ):
                return None
            safe_variant = QueryVariant(
                item.variant_id,
                item.text,
                item.purpose,
                language=item.language,
                target_date=item.target_date,
                preferred_domains=item.preferred_domains,
            )
            if safe_variant != item:
                return None
            variants.append(safe_variant)
        safe_budget = RetrievalBudget(
            total_seconds=budget.total_seconds,
            tavily_basic_request_limit=budget.tavily_basic_request_limit,
            anysearch_call_limit=budget.anysearch_call_limit,
            searxng_call_limit=budget.searxng_call_limit,
            page_fetch_limit=budget.page_fetch_limit,
            max_candidates=budget.max_candidates,
            max_prompt_evidence=budget.max_prompt_evidence,
        )
        if safe_budget != budget:
            return None
        safe_plan = RetrievalPlan(
            plan.plan_id,
            safe_intent,
            tuple(variants),
            budget=safe_budget,
            max_followups=plan.max_followups,
            category=plan.category,
        )
        return safe_plan if safe_plan == plan else None
    except Exception:
        return None


def _safe_items(evidence: Iterable[Evidence]) -> tuple[Evidence, ...]:
    try:
        iterator = iter(evidence)
    except (TypeError, ValueError):
        return ()
    items: list[Evidence] = []
    try:
        for index, item in enumerate(iterator):
            if index >= 200:
                break
            if not isinstance(item, Evidence):
                continue
            if not all(type(value) is str for value in (
                item.title, item.url, item.snippet, item.source, item.published_at,
            )):
                return ()
            if not isinstance(item.provenance, tuple):
                return ()
            if not isinstance(item.page_verification, PageVerification):
                return ()
            if type(item.original_source) is not bool:
                return ()
            for record in item.provenance:
                if not isinstance(record, EvidenceProvenance):
                    return ()
                if not all(type(value) is str for value in (
                    record.provider_key, record.role, record.query_variant_id,
                    record.query_purpose,
                )):
                    return ()
                if type(record.provider_rank) is not int or not isinstance(record.retrieved_at, datetime):
                    return ()
                if record.provider_score is not None and not (
                    isinstance(record.provider_score, Real)
                    and not isinstance(record.provider_score, bool)
                ):
                    return ()
                if not all(type(value) is bool for value in (
                    record.date_constraint_applied,
                    record.domain_constraint_applied,
                    record.cached,
                )):
                    return ()
            verification = item.page_verification
            if not all(type(value) is str for value in (
                verification.status, verification.excerpt,
                verification.published_at, verification.error_type,
            )):
                return ()
            if verification.verified_at is not None and not isinstance(
                verification.verified_at, datetime,
            ):
                return ()
            safe_item = Evidence(
                item.title,
                item.url,
                item.snippet,
                source=item.source,
                published_at=item.published_at,
                provenance=item.provenance,
                page_verification=item.page_verification,
                original_source=item.original_source,
            )
            if safe_item != item:
                return ()
            items.append(safe_item)
    except Exception:
        return ()
    return tuple(items)


def _admit(item: Evidence, *, trust_bridge_metadata: bool) -> Evidence:
    """Discard provider-spoofable trust metadata unless the bridge opts in."""
    if trust_bridge_metadata:
        return replace(item, original_source=False)
    return replace(
        item,
        provenance=(),
        page_verification=PageVerification(),
        original_source=False,
    )


def _page_excerpt(item: Evidence) -> str:
    verification = item.page_verification
    return verification.excerpt if verification.status == "verified" else ""


def _current_date(value: date | None, plan: RetrievalPlan | None = None) -> date:
    if type(value) is date:
        return value
    if plan is not None and type(plan.intent.target_date) is date:
        return plan.intent.target_date
    # Canonical policy must never consult the host calendar. ``date.min`` makes
    # freshness and yearless-date evidence fail closed when the caller omitted
    # its already-resolved operational date.
    return date.min


def _date_spans_in_text(
    text: object,
    plan: RetrievalPlan,
    today: date,
) -> tuple[tuple[int, int, date], ...]:
    try:
        raw = str(text or "")[:6000]
    except Exception:
        return ()
    found: list[tuple[int, int, date]] = []
    occupied: list[tuple[int, int]] = []
    for pattern in (policy.EXPLICIT_DAY_DATE_RE, policy.COMPACT_DAY_DATE_RE):
        for match in pattern.finditer(raw):
            try:
                parsed = date(*(int(part) for part in match.groups()))
            except (TypeError, ValueError):
                continue
            found.append((match.start(), match.end(), parsed))
            occupied.append(match.span())
    year = ranking.query_year_for_month_day(plan, today)
    if year is not None:
        for match in policy.MONTH_DAY_RE.finditer(raw):
            if any(start <= match.start() < end for start, end in occupied):
                continue
            try:
                parsed = date(
                    year,
                    int(match.group(1) or match.group(3)),
                    int(match.group(2) or match.group(4)),
                )
            except (TypeError, ValueError):
                continue
            found.append((match.start(), match.end(), parsed))
    return tuple(sorted(found, key=lambda item: (item[0], item[1], item[2])))


def _dates_in_text(text: object, plan: RetrievalPlan, today: date) -> tuple[date, ...]:
    return tuple(value for _, _, value in _date_spans_in_text(text, plan, today))


def _event_target_date(plan: RetrievalPlan) -> date | None:
    """Use the policy-resolved target only; assessment never reparses intent."""
    return plan.intent.target_date if type(plan.intent.target_date) is date else None


def dates_in_text(
    text: object,
    plan: RetrievalPlan,
    *,
    today: date | None = None,
) -> tuple[date, ...]:
    safe_plan = _safe_plan(plan)
    if safe_plan is None:
        return ()
    return _dates_in_text(text, safe_plan, _current_date(today, safe_plan))


def event_target_date(plan: RetrievalPlan, *, today: date | None = None) -> date | None:
    del today
    safe_plan = _safe_plan(plan)
    if safe_plan is None or safe_plan.intent.reason != "event_schedule":
        return None
    return _event_target_date(safe_plan)


def _claim_dates(text: str, match: re.Match[str], plan: RetrievalPlan, today: date) -> tuple[date, ...]:
    """Associate a matchup with its nearest local calendar claim."""
    left_boundaries = tuple(re.finditer(r"[\n\r，,；;。.!?！？]", text[:match.start()]))
    left = left_boundaries[-1].end() if left_boundaries else max(0, match.start() - 80)
    right_boundary = re.search(r"[\n\r，,；;。.!?！？]", text[match.end():])
    right = (
        match.end() + right_boundary.start()
        if right_boundary is not None
        else min(len(text), match.end() + 80)
    )
    local_start = left
    local_text = text[left:right]
    spans = _date_spans_in_text(local_text, plan, today)
    if not spans:
        local_start = max(0, match.start() - 80)
        local_text = text[local_start:match.end() + 80]
        spans = _date_spans_in_text(local_text, plan, today)
    dates: list[tuple[int, date]] = []
    for start, end, value in spans:
        absolute_start = local_start + start
        absolute_end = local_start + end
        distance = min(
            abs(absolute_start - match.end()),
            abs(absolute_end - match.start()),
        )
        dates.append((distance, value))
    if not dates:
        return ()
    nearest = min(distance for distance, _ in dates)
    return tuple(value for distance, value in dates if distance == nearest)


def _matchup_matches(text: str) -> tuple[re.Match[str], ...]:
    matches: list[re.Match[str]] = []
    for match in _MATCHUP_RE.finditer(text):
        sides = (match.group(1), match.group(2))
        if not all(any(character.isalpha() for character in side) for side in sides):
            continue
        if any(_VERSION_ENTITY_RE.fullmatch(side) for side in sides):
            continue
        matches.append(match)
    return tuple(matches)


def _event_evidence_matches_target(item: Evidence, plan: RetrievalPlan, today: date) -> bool:
    target = _event_target_date(plan)
    if target is None:
        return False
    claim_fields = (item.title, item.snippet, _page_excerpt(item))
    text = " ".join(claim_fields)
    matchup_claims = tuple(
        (field_text, match)
        for field_text in claim_fields
        for match in _matchup_matches(field_text)
    )
    if matchup_claims:
        local_dates = tuple(
            claim_date
            for field_text, match in matchup_claims
            for claim_date in _claim_dates(field_text, match, plan, today)
        )
        if local_dates:
            return target in local_dates
        published = ranking.parse_published_date(item.published_at)
        if published is not None:
            return published == target
        return bool(
            any(record.date_constraint_applied for record in item.provenance)
            and policy.contains_any(text, policy.EVENT_SCHEDULE_MARKERS)
        )
    content_dates = _dates_in_text(text, plan, today)
    if content_dates:
        return target in content_dates
    published = ranking.parse_published_date(item.published_at)
    if published is not None:
        return published == target
    if not any(record.date_constraint_applied for record in item.provenance):
        return False
    return bool(
        policy.contains_any(text[:3000], policy.EVENT_SCHEDULE_MARKERS)
        and _matchup_matches(text[:3000])
    )


def event_evidence_matches_target(
    item: Evidence,
    plan: RetrievalPlan,
    *,
    today: date | None = None,
    trust_bridge_metadata: bool = False,
) -> bool:
    """Expose the target-date admission predicate for the Phase 7 v1 seam."""
    safe_plan = _safe_plan(plan)
    if not isinstance(item, Evidence) or safe_plan is None:
        return False
    safe_items = _safe_items((item,))
    if not safe_items:
        return False
    admitted = _admit(safe_items[0], trust_bridge_metadata=trust_bridge_metadata)
    return _event_evidence_matches_target(admitted, safe_plan, _current_date(today, safe_plan))


def _recent_evidence_count(evidence: Sequence[Evidence], plan: RetrievalPlan, today: date) -> int:
    max_age_days = 7 if plan.intent.reason == "volatile" or plan.category == "news" else 30
    count = 0
    for item in evidence:
        published = ranking.evidence_published_date(item, plan=plan, today=today)
        if published is None:
            continue
        age = (today - published).days
        if 0 <= age <= max_age_days:
            count += 1
    return count


def _numeric_mentions(item: Evidence) -> list[tuple[float, str, set[str], frozenset[str]]]:
    text = " ".join((item.title, item.snippet, _page_excerpt(item)))[:6000]
    mentions: list[tuple[float, str, set[str], frozenset[str]]] = []
    for match in _NUMBER_WITH_UNIT_RE.finditer(text):
        before = text[max(0, match.start() - 3):match.start()]
        after = text[match.end():min(len(text), match.end() + 16)]
        if re.search(r"(?:[-~～—–至到]\s*)$", before) or re.match(
            r"\s*(?:[-~～—–至到])\s*-?\d", after,
        ):
            continue
        try:
            value = float(match.group(1).replace(",", ""))
        except ValueError:
            continue
        unit = match.group(2).replace("％", "%").casefold()
        context_text = text[max(0, match.start() - 60):min(len(text), match.end() + 60)]
        context = ranking.search_terms(context_text) - _NUMERIC_CONTEXT_STOPWORDS
        scope = frozenset(value.group(0).casefold() for value in _NUMERIC_SCOPE_RE.finditer(context_text))
        if len(context) >= 2:
            mentions.append((value, unit, context, scope))
    return mentions[:20]


def _has_numeric_conflict(evidence: Sequence[Evidence]) -> bool:
    by_site: list[tuple[str, list[tuple[float, str, set[str], frozenset[str]]]]] = []
    for item in evidence[:8]:
        site = ranking.site_key(item.url)
        mentions = _numeric_mentions(item)
        grouped: dict[tuple[str, frozenset[str]], list[tuple[float, str, set[str], frozenset[str]]]] = {}
        for mention in mentions:
            grouped.setdefault((mention[1], mention[3]), []).append(mention)
        # Multiple same-unit values in one scope are ambiguous (for example
        # revenue plus profit on one page). Prefer a false negative to aligning
        # the wrong numeric claim across documents.
        unambiguous: list[tuple[float, str, set[str], frozenset[str]]] = []
        for group in grouped.values():
            values = {mention[0] for mention in group}
            if len(values) == 1:
                unambiguous.append(max(group, key=lambda mention: len(mention[2])))
        mentions = unambiguous
        if site and mentions:
            by_site.append((site, mentions))
    for left_index, (left_site, left_mentions) in enumerate(by_site):
        for right_site, right_mentions in by_site[left_index + 1:]:
            if left_site == right_site:
                continue
            for left_value, left_unit, left_context, left_scope in left_mentions:
                for right_value, right_unit, right_context, right_scope in right_mentions:
                    if left_unit != right_unit or math.isclose(
                        left_value, right_value, rel_tol=0.005, abs_tol=0.01,
                    ):
                        continue
                    if left_scope != right_scope:
                        continue
                    shared = left_context & right_context
                    similarity = len(shared) / max(1, len(left_context | right_context))
                    if len(shared) >= 3 and similarity >= 0.65:
                        return True
    return False


def _has_matchup_conflict(evidence: Sequence[Evidence], plan: RetrievalPlan, today: date) -> bool:
    if plan.intent.reason != "event_schedule":
        return False
    target = _event_target_date(plan)
    if target is None:
        return False
    pairs_by_site: dict[str, set[tuple[str, str]]] = {}
    for item in evidence[:8]:
        site = ranking.site_key(item.url)
        if not site:
            continue
        text = " ".join((item.title, item.snippet, _page_excerpt(item)))[:3000]
        if not policy.contains_any(text, policy.EVENT_SCHEDULE_MARKERS):
            continue
        for match in _matchup_matches(text):
            local_dates = _claim_dates(text, match, plan, today)
            if local_dates and target not in local_dates:
                continue
            if not local_dates and not _event_evidence_matches_target(item, plan, today):
                continue
            pairs_by_site.setdefault(site, set()).add(
                tuple(sorted((match.group(1).casefold(), match.group(2).casefold()))),
            )
    unambiguous_pairs = {
        next(iter(pairs))
        for pairs in pairs_by_site.values()
        if len(pairs) == 1
    }
    return len(unambiguous_pairs) >= 2


def _is_strong_event_evidence(
    item: Evidence,
    plan: RetrievalPlan,
    today: date,
    primary_terms: set[str],
) -> bool:
    if ranking.relevance_score(item, primary_terms, primary_terms) >= 0.28:
        return True
    if not _event_evidence_matches_target(item, plan, today):
        return False
    text = " ".join((item.title, item.snippet, _page_excerpt(item)))[:3000]
    if not _matchup_matches(text):
        return False
    if any(record.date_constraint_applied for record in item.provenance):
        return True
    query_entities = {
        match.group(1).casefold()
        for match in _LATIN_ENTITY_RE.finditer(plan.intent.subject)
        if match.group(1).casefold() not in _LATIN_ENTITY_STOPWORDS
        and any(character.isalpha() for character in match.group(1))
    }
    evidence_entities = {
        match.group(1).casefold()
        for match in _LATIN_ENTITY_RE.finditer(text)
        if any(character.isalpha() for character in match.group(1))
    }
    if query_entities:
        return bool(query_entities & evidence_entities)
    query_cjk = {term for term in primary_terms if re.search(r"[\u3400-\u9fff]", term)}
    evidence_cjk = {term for term in ranking.search_terms(text) if re.search(r"[\u3400-\u9fff]", term)}
    return len(query_cjk & evidence_cjk) >= 2


def assess_evidence(
    evidence: Iterable[Evidence],
    plan: RetrievalPlan,
    *,
    today: date | None = None,
    trust_bridge_metadata: bool = False,
    legacy_empty_relevance_compatibility: bool = False,
) -> EvidenceAssessment:
    """Return a bounded, deterministic sufficiency decision for typed evidence."""
    safe_plan = _safe_plan(plan)
    if safe_plan is None:
        return EvidenceAssessment(
            "insufficient", "no_evidence", frozenset({"answer_slot"}), "fallback",
        )
    plan = safe_plan
    raw_items = _safe_items(evidence)
    items = tuple(_admit(item, trust_bridge_metadata=trust_bridge_metadata) for item in raw_items)
    primary_terms = ranking.search_terms(plan.intent.subject)
    relevant_items = tuple(
        item for item in items
        if ranking.relevance_score(item, primary_terms, primary_terms) >= 0.12
    )
    current_date = _current_date(today, plan)
    event_items = tuple(
        item for item in relevant_items
        if _event_evidence_matches_target(item, plan, current_date)
    ) if plan.intent.reason == "event_schedule" else relevant_items
    assessment_items = event_items if plan.intent.reason == "event_schedule" else relevant_items
    assessment_sites = {
        site for item in assessment_items if (site := ranking.site_key(item.url))
    }
    originals = sum(1 for item in assessment_items if ranking.is_original_evidence(item, plan))
    recent = (
        len(event_items)
        if plan.intent.reason == "event_schedule"
        else _recent_evidence_count(assessment_items, plan, current_date)
    )
    strong_relevant = sum(
        1 for item in assessment_items
        if (
            _is_strong_event_evidence(item, plan, current_date, primary_terms)
            if plan.intent.reason == "event_schedule"
            else ranking.relevance_score(item, primary_terms, primary_terms) >= 0.28
        )
    )
    common = {
        "independent_source_count": len(assessment_sites),
        "recent_source_count": recent,
        "original_source_count": originals,
    }
    if not items:
        return EvidenceAssessment(
            "insufficient", "no_evidence", frozenset({"answer_slot"}), "fallback", **common,
        )
    conflict_pool = items if legacy_empty_relevance_compatibility is True else relevant_items
    conflict_items = tuple(sorted(
        conflict_pool,
        key=lambda item: (
            ranking.evidence_dedupe_key(item), item.title, item.snippet,
            item.published_at, _page_excerpt(item),
        ),
    ))[:8]
    if _has_numeric_conflict(conflict_items):
        return EvidenceAssessment(
            "conflicting", "numeric_conflict",
            frozenset({"claim_alignment", "independent_source"}),
            "targeted_followup", **common,
        )
    relevant_conflict_items = tuple(sorted(
        relevant_items,
        key=lambda item: (
            ranking.evidence_dedupe_key(item), item.title, item.snippet,
            item.published_at, _page_excerpt(item),
        ),
    ))[:8]
    if _has_matchup_conflict(relevant_conflict_items, plan, current_date):
        return EvidenceAssessment(
            "conflicting", "event_matchup_conflict",
            frozenset({"claim_alignment", "independent_source"}),
            "targeted_followup", **common,
        )
    if not relevant_items and legacy_empty_relevance_compatibility is not True:
        return EvidenceAssessment(
            "insufficient", "answer_slot_mismatch",
            frozenset({"answer_slot"}), "assist", **common,
        )
    if (
        plan.intent.source_requested or plan.intent.answer_slot == "source"
    ) and originals < 1:
        return EvidenceAssessment(
            "insufficient", "source_needs_original",
            frozenset({"original_source"}), "assist", **common,
        )
    if plan.intent.risk == "high_risk_metric" and originals < 1 and len(assessment_sites) < 2:
        return EvidenceAssessment(
            "insufficient", "high_risk_needs_corroboration",
            frozenset({"original_source", "independent_source"}), "assist", **common,
        )
    if plan.intent.reason == "event_schedule" and not event_items:
        return EvidenceAssessment(
            "insufficient", "current_event_needs_target_date",
            frozenset({"target_date", "freshness"}), "targeted_followup", **common,
        )
    if plan.intent.reason == "event_schedule" and strong_relevant < 1:
        return EvidenceAssessment(
            "insufficient", "current_event_needs_strong_match",
            frozenset({"answer_slot", "claim_alignment"}), "targeted_followup", **common,
        )
    if ranking.is_time_sensitive(plan) and recent < 1:
        return EvidenceAssessment(
            "insufficient", "current_needs_recent_evidence",
            frozenset({"freshness"}), "targeted_followup", **common,
        )
    if plan.intent.reason == "event_schedule" and strong_relevant >= 1 and originals < 1 and len(assessment_sites) < 2:
        return EvidenceAssessment(
            "qualified", "current_event_single_source",
            frozenset({"original_source", "independent_source"}), "stop", **common,
        )
    return EvidenceAssessment(
        "sufficient", "adequate_evidence", frozenset(), "stop", **common,
    )


def build_targeted_followup(
    plan: RetrievalPlan,
    assessment: EvidenceAssessment,
    *,
    today: date | None = None,
) -> QueryVariant | None:
    """Build at most one non-recursive follow-up from explicit missing fields."""
    del today
    safe_plan = _safe_plan(plan)
    if safe_plan is None or not isinstance(assessment, EvidenceAssessment):
        return None
    plan = safe_plan
    try:
        if not all(type(value) is str for value in (
            assessment.status, assessment.reason, assessment.next_action,
        )):
            return None
        if not isinstance(assessment.missing, frozenset) or not all(
            type(value) is str for value in assessment.missing
        ):
            return None
        if not all(type(value) is int for value in (
            assessment.independent_source_count,
            assessment.recent_source_count,
            assessment.original_source_count,
        )):
            return None
        safe_assessment = EvidenceAssessment(
            assessment.status,
            assessment.reason,
            assessment.missing,
            assessment.next_action,
            assessment.independent_source_count,
            assessment.recent_source_count,
            assessment.original_source_count,
        )
        if safe_assessment != assessment:
            return None
    except Exception:
        return None
    assessment = safe_assessment
    if plan.max_followups < 1 or assessment.status in {"sufficient", "qualified"}:
        return None
    if assessment.next_action != "targeted_followup":
        return None
    if any(variant.variant_id.casefold() == _FOLLOWUP_VARIANT_ID for variant in plan.variants):
        return None
    base = policy.sanitize_search_query(plan.intent.subject)
    if not base:
        return None
    missing = assessment.missing
    if "claim_alignment" in missing:
        purpose = "conflict_resolution"
        suffix = "官方 原始来源 核实 统计口径"
    elif "target_date" in missing or "freshness" in missing:
        purpose = "date"
        target = plan.intent.target_date
        suffix = f"{target.isoformat()} 官方 最新" if target is not None else "官方 最新"
    elif "original_source" in missing:
        purpose = "official"
        suffix = (
            "官方数据 原始来源 统计口径"
            if plan.intent.risk == "high_risk_metric"
            else "官方 原始来源"
        )
    elif "independent_source" in missing:
        purpose = "corroboration"
        suffix = "独立来源 交叉核实"
    elif "answer_slot" in missing:
        purpose = "official"
        suffix = "官方 原始来源"
    else:
        return None
    query = planner.expanded_query(base, suffix)
    existing = {
        normalized.casefold()
        for variant in plan.variants
        if (normalized := policy.sanitize_search_query(variant.text))
    }
    if not query or policy.sanitize_search_query(query).casefold() in existing:
        return None
    return QueryVariant(
        variant_id=_FOLLOWUP_VARIANT_ID,
        text=query,
        purpose=purpose,
        language="en" if query.isascii() else "zh",
        target_date=(plan.intent.target_date if purpose == "date" else None),
    )
