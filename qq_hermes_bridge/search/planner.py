"""Pure, deterministic intent-to-retrieval planning for Search Runtime v2.

The planner consumes an already-classified :class:`SearchIntent`.  It never
reads runtime globals, recent chat, provider state, results, prompts, or the
legacy search service.  The named ``date_less_event_today_compatibility``
option exists solely for the Phase 7 v1 projection and must not be enabled by
canonical v2 callers.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Iterable
from uuid import uuid4

from . import policy
from .contracts import QueryVariant, RetrievalBudget, RetrievalPlan, SearchIntent


MAX_VARIANTS = 4
MAX_QUERY_CHARS = 200
V1_DEFAULT_MAX_RESULTS = 5
V1_DEFAULT_CANDIDATE_RESULTS = 20
V1_DEFAULT_TOTAL_BUDGET_SECONDS = 8.0

_LATIN_ENTITY_RE = re.compile(
    r"(?<![@A-Za-z0-9_])([A-Za-z][A-Za-z0-9.+_-]{1,31})(?![@A-Za-z0-9_])"
)
_LATIN_ENTITY_STOPWORDS = frozenset({
    "and", "for", "from", "latest", "look", "news", "official", "search",
    "the", "today", "up",
})
_ENGLISH_MONTH_NAMES = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)
_OPAQUE_PLAN_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}\Z")


@dataclass(frozen=True)
class PlannerOptions:
    """Bounded inputs and the one explicit legacy compatibility switch."""

    max_results: object = V1_DEFAULT_MAX_RESULTS
    candidate_results: object = V1_DEFAULT_CANDIDATE_RESULTS
    total_budget_seconds: object = V1_DEFAULT_TOTAL_BUDGET_SECONDS
    date_less_event_today_compatibility: bool = False
    compatibility_date: date | None = None


def bounded_max_results(value: object) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        parsed = V1_DEFAULT_MAX_RESULTS
    return max(1, min(10, parsed))


def bounded_candidate_results(value: object) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        parsed = V1_DEFAULT_CANDIDATE_RESULTS
    return max(10, min(50, parsed))


def bounded_total_budget_seconds(value: object) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        parsed = V1_DEFAULT_TOTAL_BUDGET_SECONDS
    if not math.isfinite(parsed):
        parsed = V1_DEFAULT_TOTAL_BUDGET_SECONDS
    return max(0.1, min(60.0, parsed))


def expanded_query(base: str, suffix: str) -> str:
    """Append a sanitized suffix while reserving the historical 200-char cap."""
    clean_suffix = policy.sanitize_search_query(suffix, max_chars=80)
    if not clean_suffix:
        return policy.sanitize_search_query(base)
    base_budget = max(1, MAX_QUERY_CHARS - len(clean_suffix) - 1)
    return policy.sanitize_search_query(
        f"{policy.sanitize_search_query(base, max_chars=base_budget)} {clean_suffix}"
    )


def latin_public_entity(query: str) -> str:
    """Return the first conservative public Latin token, never an email handle."""
    if "@" in query:
        return ""
    for match in _LATIN_ENTITY_RE.finditer(query):
        candidate = match.group(1)
        if candidate.casefold() not in _LATIN_ENTITY_STOPWORDS:
            return candidate
    return ""


def english_event_date_text(value: object) -> str:
    try:
        parsed = date.fromisoformat(str(value or ""))
    except (TypeError, ValueError):
        return ""
    return f"{_ENGLISH_MONTH_NAMES[parsed.month - 1]} {parsed.day} {parsed.year}"


def category_for_intent(intent: SearchIntent) -> str:
    return (
        "news"
        if intent.action == "search" and "news_category" in intent.planning_facets
        else "general"
    )


def _budget_for_intent(intent: SearchIntent, options: PlannerOptions) -> RetrievalBudget:
    if intent.risk == "high_risk_metric":
        tavily_limit, anysearch_limit, fetch_limit = 2, 2, 3
    elif intent.volatility in {"current", "live"}:
        tavily_limit, anysearch_limit, fetch_limit = 2, 1, 2
    else:
        tavily_limit, anysearch_limit, fetch_limit = 1, 1, 1
    return RetrievalBudget(
        total_seconds=bounded_total_budget_seconds(options.total_budget_seconds),
        tavily_basic_request_limit=tavily_limit,
        anysearch_call_limit=anysearch_limit,
        searxng_call_limit=1,
        page_fetch_limit=fetch_limit,
        max_candidates=bounded_candidate_results(options.candidate_results),
        max_prompt_evidence=bounded_max_results(options.max_results),
    )


def _legacy_query_date(intent: SearchIntent, current_date: date) -> date | None:
    """Exact pre-extraction v1 date projection, isolated behind one option."""
    base = intent.subject
    explicit = policy.EXPLICIT_DAY_DATE_RE.search(base) or policy.COMPACT_DAY_DATE_RE.search(base)
    if explicit is not None:
        try:
            return date(*(int(part) for part in explicit.groups()))
        except ValueError:
            return None
    month_day = policy.MONTH_DAY_RE.search(base)
    if month_day is not None:
        years = {int(value) for value in re.findall(r"(?<!\d)((?:19|20|21)\d{2})(?!\d)", base)}
        year = next(iter(years)) if len(years) == 1 else current_date.year
        try:
            return date(
                year,
                int(month_day.group(1) or month_day.group(3)),
                int(month_day.group(2) or month_day.group(4)),
            )
        except ValueError:
            return None
    for marker, offset_days in policy.RELATIVE_DATE_OFFSETS:
        if marker in base:
            return current_date + timedelta(days=offset_days)
    if policy.contains_any(base, policy.IMPRECISE_RELATIVE_DATES):
        return None
    return current_date


def _effective_query_date(intent: SearchIntent, options: PlannerOptions) -> date | None:
    if (
        options.date_less_event_today_compatibility is True
        and type(options.compatibility_date) is date
    ):
        return _legacy_query_date(intent, options.compatibility_date)
    if intent.target_date is not None:
        return intent.target_date
    return None


def _legacy_date_suffix(intent: SearchIntent, *, effective_date: date | None) -> str:
    """Preserve old text-first date quirks only at the named v1 seam."""
    if (
        policy.EXPLICIT_DAY_DATE_RE.search(intent.subject)
        or policy.COMPACT_DAY_DATE_RE.search(intent.subject)
        or policy.MONTH_DAY_RE.search(intent.subject)
    ):
        return "最新"
    return f"{effective_date.isoformat()} 最新" if effective_date is not None else ""


def _date_suffix(
    intent: SearchIntent,
    *,
    effective_date: date | None,
    compatibility: bool,
) -> str:
    if compatibility:
        return _legacy_date_suffix(intent, effective_date=effective_date)
    if "exact_date_literal" in intent.planning_facets or intent.date_range is not None:
        return "最新"
    if intent.target_date is not None:
        return f"{intent.target_date.isoformat()} 最新"
    return ""


def _variant_language(text: str) -> str:
    return "en" if text.isascii() else "zh"


def _append_variant(
    variants: list[QueryVariant],
    text: object,
    *,
    purpose: str,
    target_date: date | None = None,
    preferred_domains: Iterable[str] = (),
) -> None:
    query = policy.sanitize_search_query(text)
    if not query or any(item.text.casefold() == query.casefold() for item in variants):
        return
    if len(variants) >= MAX_VARIANTS:
        return
    variants.append(QueryVariant(
        variant_id=f"q{len(variants) + 1}",
        text=query,
        purpose=purpose,
        language=_variant_language(query),
        target_date=target_date,
        preferred_domains=tuple(preferred_domains),
    ))


def build_retrieval_plan(
    intent: SearchIntent,
    *,
    options: PlannerOptions | None = None,
    plan_id_factory: Callable[[], object] = lambda: uuid4().hex,
) -> RetrievalPlan:
    """Build a bounded typed plan from one canonical intent.

    Canonical callers use the default options.  The v1 wrapper alone enables
    ``date_less_event_today_compatibility`` to retain its historical query
    strings and provider call count until the Phase 7 cutover.
    """
    if not isinstance(intent, SearchIntent):
        raise TypeError("intent must be SearchIntent")
    resolved = options if isinstance(options, PlannerOptions) else PlannerOptions()
    budget = _budget_for_intent(intent, resolved)
    try:
        plan_id = str(plan_id_factory() or "")[:96]
    except Exception:
        plan_id = ""
    if not _OPAQUE_PLAN_ID_RE.fullmatch(plan_id):
        plan_id = uuid4().hex
    if intent.action != "search" or not intent.subject:
        return RetrievalPlan(
            plan_id=plan_id,
            intent=intent,
            variants=(),
            budget=budget,
            category=category_for_intent(intent),
        )

    base = policy.sanitize_search_query(intent.subject)
    variants: list[QueryVariant] = []
    _append_variant(variants, base, purpose="primary", target_date=intent.target_date)

    facets = intent.planning_facets
    event_schedule = (
        "event_schedule" in facets
        or intent.reason == "event_schedule"
        or intent.answer_slot == "event_matchup"
    )
    has_current_signal = (
        "current_signal" in facets
        or intent.reason in {"current", "volatile"}
        or event_schedule
    )
    wants_official = (
        "official_source" in facets
        or intent.reason in {"external_fact", "high_risk_metric"}
        or intent.risk == "high_risk_metric"
        or intent.source_requested
        or intent.answer_slot in {"announcement", "source"}
    )
    effective_date = _effective_query_date(intent, resolved)

    if event_schedule:
        suffix = _date_suffix(
            intent,
            effective_date=effective_date,
            compatibility=resolved.date_less_event_today_compatibility is True,
        )
        if suffix:
            _append_variant(
                variants,
                expanded_query(base, suffix),
                purpose="date",
                target_date=effective_date,
            )
        _append_variant(
            variants,
            expanded_query(base, "官方 赛程 对阵"),
            purpose="official",
            target_date=intent.target_date,
        )
    elif wants_official:
        _append_variant(
            variants,
            expanded_query(base, "官方 原始来源"),
            purpose="official",
            target_date=intent.target_date,
        )

    if "ambiguous_entity" in facets:
        _append_variant(
            variants,
            expanded_query(base, "全称 官方"),
            purpose="corroboration",
            target_date=intent.target_date,
        )

    if has_current_signal and not event_schedule:
        suffix = _date_suffix(
            intent,
            effective_date=effective_date,
            compatibility=resolved.date_less_event_today_compatibility is True,
        )
        # Canonical current intent with no exact day still gets a freshness
        # complement, but never a fabricated calendar date.
        if (
            not suffix
            and intent.target_date is None
            and intent.date_range is None
            and resolved.date_less_event_today_compatibility is not True
        ):
            suffix = "最新"
        if suffix:
            _append_variant(
                variants,
                expanded_query(base, suffix),
                purpose="date",
                target_date=intent.target_date,
            )

    if intent.reason == "high_risk_metric":
        _append_variant(
            variants,
            expanded_query(base, "官方数据 统计口径"),
            purpose="corroboration",
            target_date=intent.target_date,
        )

    latin_entity = latin_public_entity(base)
    if latin_entity and (has_current_signal or wants_official or intent.reason == "high_risk_metric"):
        english_terms = (
            "final matchup schedule official"
            if event_schedule
            else "official data methodology"
            if intent.reason == "high_risk_metric"
            else "official latest news"
        )
        english_time = ""
        if event_schedule:
            english_time = english_event_date_text(effective_date)
            if not english_time and resolved.date_less_event_today_compatibility is True:
                english_time = str(resolved.compatibility_date.year) if resolved.compatibility_date else ""
        elif resolved.date_less_event_today_compatibility is True and type(resolved.compatibility_date) is date:
            english_time = str(resolved.compatibility_date.year)
        elif intent.target_date is not None:
            english_time = str(intent.target_date.year)
        english_query = " ".join(item for item in (latin_entity, english_terms, english_time) if item)
        _append_variant(
            variants,
            english_query,
            purpose="corroboration",
            target_date=effective_date if event_schedule else intent.target_date,
        )

    return RetrievalPlan(
        plan_id=plan_id,
        intent=intent,
        variants=tuple(variants),
        budget=budget,
        category=category_for_intent(intent),
    )


__all__ = (
    "MAX_QUERY_CHARS",
    "MAX_VARIANTS",
    "PlannerOptions",
    "bounded_candidate_results",
    "bounded_max_results",
    "bounded_total_budget_seconds",
    "build_retrieval_plan",
    "category_for_intent",
    "english_event_date_text",
    "expanded_query",
    "latin_public_entity",
)
