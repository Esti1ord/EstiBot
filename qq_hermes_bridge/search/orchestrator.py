"""Bounded plan-level execution for Search Runtime v2.

The synchronous core deliberately owns only one retrieval plan.  Runtime
selection, configuration, cache storage, circuits, prompts, and telemetry export
live outside this module.  The core consumes only the Phase 5 bridge-owned cache
marker and intent policy discriminator; production traffic remains on v1.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from enum import Enum
import ipaddress
import math
from numbers import Real
import re
from typing import Callable, Protocol
from urllib.parse import unquote, urlsplit

from . import assessment, ranking
from .cache import is_trusted_cache_response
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
    SearchRequest,
    SearchResponse,
)
from .providers.base import SearchProvider


class SearchTransition(str, Enum):
    """Content-free state changes safe for tests and allowlisted telemetry."""

    START = "start"
    PRIMARY_DISPATCH = "primary_dispatch"
    PRIMARY_ADMITTED = "primary_admitted"
    PRIMARY_FAILED = "primary_failed"
    ASSIST_DISPATCH = "assist_dispatch"
    ASSIST_ADMITTED = "assist_admitted"
    ASSIST_FAILED = "assist_failed"
    FALLBACK_DISPATCH = "fallback_dispatch"
    FALLBACK_ADMITTED = "fallback_admitted"
    FALLBACK_FAILED = "fallback_failed"
    FETCH_DISPATCH = "fetch_dispatch"
    FETCH_VERIFIED = "fetch_verified"
    FETCH_FAILED = "fetch_failed"
    FOLLOWUP_DISPATCH = "followup_dispatch"
    FOLLOWUP_ADMITTED = "followup_admitted"
    FOLLOWUP_FAILED = "followup_failed"
    ASSESSED = "assessed"
    STOP_SUFFICIENT = "stop_sufficient"
    STOP_QUALIFIED = "stop_qualified"
    STOP_INSUFFICIENT = "stop_insufficient"
    STOP_CONFLICTING = "stop_conflicting"
    STOP_FAILED = "stop_failed"
    STOP_BUDGET = "stop_budget"
    STOP_DEADLINE = "stop_deadline"
    STOP_NO_SEARCH = "stop_no_search"


class PageVerifier(Protocol):
    """One typed, deadline-aware page verification boundary."""

    def __call__(
        self,
        evidence: Evidence,
        *,
        deadline: float,
        timeout_seconds: float,
    ) -> PageVerification: ...


@dataclass(frozen=True, repr=False)
class OrchestrationResult:
    response: SearchResponse
    assessment: EvidenceAssessment
    transitions: tuple[SearchTransition, ...]


@dataclass
class _Counters:
    primary_attempts: int = 0
    assist_attempts: int = 0
    fallback_attempts: int = 0
    fetch_attempts: int = 0
    followup_attempts: int = 0
    tavily_attempts: int = 0
    primary_outcome: str = "skipped"
    assist_outcome: str = "skipped"
    fallback_outcome: str = "skipped"
    fetch_outcome: str = "skipped"
    followup_outcome: str = "skipped"
    final_limit: int = 10


@dataclass
class _ClockGuard:
    source: Callable[[], float]
    last: float | None = None

    def read(self) -> float | None:
        value = _safe_clock_value(self.source)
        if value is None or (self.last is not None and value < self.last):
            return None
        self.last = value
        return value


_PURPOSE_FOR_MISSING = {
    "answer_slot": ("official", "primary", "date"),
    "target_date": ("date", "official"),
    "original_source": ("official", "corroboration"),
    "independent_source": ("corroboration", "official"),
    "freshness": ("date", "primary"),
    "claim_alignment": ("conflict_resolution", "official", "date"),
}
_FETCHABLE_MISSING = frozenset({
    "answer_slot", "target_date", "freshness", "claim_alignment",
})
_NON_PUBLIC_SUFFIXES = (
    ".example", ".home", ".home.arpa", ".internal", ".invalid", ".lan",
    ".local", ".localhost", ".test",
)
_DOMAIN_LABEL_RE = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")


def _safe_plan(value: object) -> RetrievalPlan | None:
    """Reconstruct the bounded public contract; forged instances fail closed."""
    if not isinstance(value, RetrievalPlan):
        return None
    try:
        intent = value.intent
        budget = value.budget
        if not isinstance(intent, SearchIntent) or not isinstance(budget, RetrievalBudget):
            return None
        if not isinstance(value.variants, tuple):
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
        safe_variants = tuple(
            QueryVariant(
                item.variant_id,
                item.text,
                item.purpose,
                language=item.language,
                target_date=item.target_date,
                preferred_domains=item.preferred_domains,
            )
            for item in value.variants
            if isinstance(item, QueryVariant)
        )
        safe_budget = RetrievalBudget(
            total_seconds=budget.total_seconds,
            tavily_basic_request_limit=budget.tavily_basic_request_limit,
            anysearch_call_limit=budget.anysearch_call_limit,
            searxng_call_limit=budget.searxng_call_limit,
            page_fetch_limit=budget.page_fetch_limit,
            max_candidates=budget.max_candidates,
            max_prompt_evidence=budget.max_prompt_evidence,
        )
        safe = RetrievalPlan(
            value.plan_id,
            safe_intent,
            safe_variants,
            budget=safe_budget,
            max_followups=value.max_followups,
            category=value.category,
        )
        return safe if safe == value else None
    except Exception:
        return None


def _public_url(value: object) -> bool:
    try:
        raw = value if type(value) is str else ""
        if (
            not raw
            or "\\" in raw
            or re.search(r"%(?![0-9a-fA-F]{2})", raw)
            or any(character.isspace() or ord(character) < 32 for character in raw)
        ):
            return False
        decoded = unquote(raw, errors="strict")
        if any(character.isspace() or ord(character) < 32 for character in decoded):
            return False
        parsed = urlsplit(raw)
        host = parsed.hostname or ""
        if (
            parsed.scheme not in {"http", "https"}
            or not host
            or parsed.username
            or parsed.password
            or parsed.fragment
        ):
            return False
        parsed.port  # Force malformed and out-of-range ports to fail closed.
        normalized = host.rstrip(".").encode("idna").decode("ascii").casefold()
        try:
            address = ipaddress.ip_address(normalized)
        except ValueError:
            labels = normalized.split(".")
            return bool(
                len(normalized) <= 253
                and len(labels) >= 2
                and not normalized.endswith(_NON_PUBLIC_SUFFIXES)
                and not all(label.isdigit() for label in labels)
                and all(_DOMAIN_LABEL_RE.fullmatch(label) for label in labels)
            )
        return bool(address.is_global)
    except Exception:
        return False


def _safe_clock_value(clock: Callable[[], float]) -> float | None:
    try:
        value = clock()
    except Exception:
        return None
    if not isinstance(value, Real) or isinstance(value, bool):
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def _provider_callable(provider: object) -> bool:
    try:
        return provider is not None and callable(getattr(provider, "search", None))
    except Exception:
        return False


def _safe_verification(value: object) -> PageVerification | None:
    if not isinstance(value, PageVerification):
        return None
    try:
        if not all(type(item) is str for item in (
            value.status, value.excerpt, value.published_at, value.error_type,
        )):
            return None
        if value.verified_at is not None and not isinstance(value.verified_at, datetime):
            return None
        safe = PageVerification(
            value.status,
            value.excerpt,
            value.published_at,
            value.error_type,
            value.verified_at,
        )
        return safe if safe == value else None
    except Exception:
        return None


class SearchOrchestrator:
    """Execute one typed plan through a deterministic bounded state machine."""

    def __init__(
        self,
        *,
        primary: SearchProvider | None,
        assist: SearchProvider | None = None,
        fallback: SearchProvider | None = None,
        page_verifier: PageVerifier | None = None,
        assist_authenticated: bool = False,
        monotonic: Callable[[], float],
    ) -> None:
        self._primary = primary
        self._assist = assist
        self._fallback = fallback
        self._page_verifier = page_verifier
        self._assist_authenticated = assist_authenticated is True
        self._monotonic = monotonic

    def execute(self, plan: RetrievalPlan, *, operational_date: date) -> OrchestrationResult:
        transitions = [SearchTransition.START]
        counters = _Counters()
        safe_plan = _safe_plan(plan)
        if safe_plan is None or type(operational_date) is not date:
            return self._finish_invalid(transitions, counters)
        plan = safe_plan
        counters.final_limit = plan.budget.max_prompt_evidence
        clock = _ClockGuard(self._monotonic)
        initial = clock.read()
        if initial is None:
            return self._finish_invalid(transitions, counters)
        deadline = initial + plan.budget.total_seconds
        if plan.intent.action != "search" or not plan.variants:
            transitions.append(SearchTransition.STOP_NO_SEARCH)
            empty_assessment = EvidenceAssessment(
                "insufficient", "no_evidence", frozenset({"answer_slot"}), "fallback",
            )
            return self._result((), empty_assessment, transitions, counters, "no_search")

        evidence: tuple[Evidence, ...] = ()
        current = EvidenceAssessment(
            "insufficient", "no_evidence", frozenset({"answer_slot"}), "fallback",
        )
        attempted: set[tuple[str, str]] = set()
        attempted_purposes: set[tuple[str, str]] = set()
        fetched: set[tuple[str, ...]] = set()
        primary_usable = False
        assist_usable = False
        external_attempted = False
        followup_used = False

        primary_variant = self._best_variant(plan.variants, frozenset())
        if primary_variant is not None and self._can_call("primary", plan, counters):
            external_attempted = True
            admitted, call_state = self._dispatch(
                "primary", self._primary, primary_variant, plan, operational_date,
                initial, deadline, clock, counters, transitions,
            )
            attempted.add(("primary", primary_variant.variant_id))
            attempted_purposes.add(("primary", primary_variant.purpose))
            if admitted:
                primary_usable = True
                evidence, current = self._reassess(evidence + admitted, plan, operational_date, transitions)
            elif call_state == "deadline":
                transitions.append(SearchTransition.STOP_DEADLINE)
                return self._result(evidence, current, transitions, counters, "budget_exhausted")
            else:
                evidence, current = self._reassess(evidence, plan, operational_date, transitions)

        for _ in range(16):
            if current.status == "sufficient":
                transitions.append(SearchTransition.STOP_SUFFICIENT)
                return self._result(evidence, current, transitions, counters, "sufficient")
            if self._deadline_exhausted(deadline, clock):
                transitions.append(SearchTransition.STOP_DEADLINE)
                return self._result(evidence, current, transitions, counters, "budget_exhausted")

            qualified_needs_corroboration = (
                current.status == "qualified"
                and plan.intent.volatility in {"current", "live"}
                and bool(current.missing & {"independent_source", "original_source"})
            )

            if self._should_fetch(current, plan, evidence, fetched):
                changed = self._fetch_pages(
                    evidence, plan, deadline, counters, transitions, fetched,
                    clock,
                )
                if changed is not None:
                    evidence, current = self._reassess(changed, plan, operational_date, transitions)
                    continue

            assist_needed = (
                qualified_needs_corroboration
                or not primary_usable
                or current.status in {"insufficient", "conflicting"}
                or current.independent_source_count < 2
                or plan.intent.risk == "high_risk_metric"
                or plan.intent.source_requested
            )
            if (
                assist_needed
                and self._assist_authenticated
                and self._can_call("assist", plan, counters)
                and self._assist_call_allowed(current, counters, plan)
            ):
                variant = self._best_variant(
                    plan.variants, current.missing, attempted, attempted_purposes,
                    role="assist",
                )
                if variant is not None:
                    external_attempted = True
                    admitted, _ = self._dispatch(
                        "assist", self._assist, variant, plan, operational_date,
                        initial, deadline, clock, counters, transitions,
                    )
                    attempted.add(("assist", variant.variant_id))
                    attempted_purposes.add(("assist", variant.purpose))
                    if admitted:
                        assist_usable = True
                        evidence, current = self._reassess(
                            evidence + admitted, plan, operational_date, transitions,
                        )
                    else:
                        evidence, current = self._reassess(
                            evidence, plan, operational_date, transitions,
                        )
                    continue

            extra_primary = self._best_variant(
                plan.variants, current.missing, attempted, attempted_purposes,
                role="primary", require_gap=True,
            )
            if extra_primary is not None and self._can_call("primary", plan, counters):
                external_attempted = True
                admitted, _ = self._dispatch(
                    "primary", self._primary, extra_primary, plan, operational_date,
                    initial, deadline, clock, counters, transitions,
                )
                attempted.add(("primary", extra_primary.variant_id))
                attempted_purposes.add(("primary", extra_primary.purpose))
                if admitted:
                    primary_usable = True
                    evidence, current = self._reassess(
                        evidence + admitted, plan, operational_date, transitions,
                    )
                else:
                    evidence, current = self._reassess(
                        evidence, plan, operational_date, transitions,
                    )
                continue

            if not followup_used and plan.max_followups > 0:
                variant = assessment.build_targeted_followup(plan, current)
                route, provider = self._followup_route(
                    plan, counters, current, variant, attempted_purposes,
                )
                if variant is not None and route is not None:
                    followup_used = True
                    counters.followup_attempts += 1
                    transitions.append(SearchTransition.FOLLOWUP_DISPATCH)
                    admitted, call_state = self._dispatch(
                        route, provider, variant, plan, operational_date,
                        initial, deadline, clock, counters, transitions,
                    )
                    attempted.add((route, variant.variant_id))
                    attempted_purposes.add((route, variant.purpose))
                    if call_state == "cache_hit":
                        counters.followup_attempts = max(0, counters.followup_attempts - 1)
                        counters.followup_outcome = "cache_hit"
                    if admitted:
                        if call_state != "cache_hit":
                            counters.followup_outcome = "ok"
                        transitions.append(SearchTransition.FOLLOWUP_ADMITTED)
                        evidence, current = self._reassess(
                            evidence + admitted, plan, operational_date, transitions,
                        )
                    else:
                        if call_state != "cache_hit":
                            counters.followup_outcome = "timeout" if call_state == "deadline" else "failed"
                        transitions.append(SearchTransition.FOLLOWUP_FAILED)
                        evidence, current = self._reassess(
                            evidence, plan, operational_date, transitions,
                        )
                    continue

            fallback_needed = (
                (external_attempted and not primary_usable and not assist_usable)
                or current.next_action == "fallback"
                or (
                    current.status in {"insufficient", "conflicting"}
                    and not self._can_call("primary", plan, counters)
                    and not (
                        self._assist_authenticated
                        and self._assist_call_allowed(current, counters, plan)
                        and self._can_call("assist", plan, counters)
                    )
                )
                or (
                    "independent_source" in current.missing
                    and not self._can_call("primary", plan, counters)
                    and not self._can_call("assist", plan, counters)
                )
            )
            if fallback_needed and self._can_call("fallback", plan, counters):
                variant = self._best_variant(
                    plan.variants, current.missing, attempted, attempted_purposes,
                    role="fallback",
                )
                if variant is not None:
                    admitted, _ = self._dispatch(
                        "fallback", self._fallback, variant, plan, operational_date,
                        initial, deadline, clock, counters, transitions,
                    )
                    attempted.add(("fallback", variant.variant_id))
                    attempted_purposes.add(("fallback", variant.purpose))
                    if admitted:
                        evidence, current = self._reassess(
                            evidence + admitted, plan, operational_date, transitions,
                        )
                    else:
                        evidence, current = self._reassess(
                            evidence, plan, operational_date, transitions,
                        )
                    continue

            if current.status == "qualified":
                transitions.append(SearchTransition.STOP_QUALIFIED)
                return self._result(evidence, current, transitions, counters, "qualified")
            if current.status == "conflicting":
                transitions.append(SearchTransition.STOP_CONFLICTING)
                return self._result(evidence, current, transitions, counters, "conflicting")
            if evidence:
                transitions.append(SearchTransition.STOP_INSUFFICIENT)
                return self._result(evidence, current, transitions, counters, "insufficient")
            if self._any_budget_exhausted(plan, counters):
                transitions.append(SearchTransition.STOP_BUDGET)
                return self._result(evidence, current, transitions, counters, "budget_exhausted")
            transitions.append(SearchTransition.STOP_FAILED)
            return self._result(evidence, current, transitions, counters, "failed")

        transitions.append(SearchTransition.STOP_BUDGET)
        return self._result(evidence, current, transitions, counters, "budget_exhausted")

    def _dispatch(
        self,
        role: str,
        provider: object,
        variant: QueryVariant,
        plan: RetrievalPlan,
        operational_date: date,
        clock_origin: float,
        deadline: float,
        clock: _ClockGuard,
        counters: _Counters,
        transitions: list[SearchTransition],
    ) -> tuple[tuple[Evidence, ...], str]:
        self._reserve(role, counters)
        transitions.append({
            "primary": SearchTransition.PRIMARY_DISPATCH,
            "assist": SearchTransition.ASSIST_DISPATCH,
            "fallback": SearchTransition.FALLBACK_DISPATCH,
        }[role])
        now = clock.read()
        if now is None or now >= deadline:
            self._set_outcome(role, counters, "timeout")
            transitions.append(self._failure_transition(role))
            return (), "deadline"
        remaining = max(0.001, min(60.0, deadline - now))
        if not _provider_callable(provider):
            self._set_outcome(role, counters, "failed")
            transitions.append(self._failure_transition(role))
            return (), "failed"
        request = SearchRequest(
            variant.text,
            max_results=min(50, plan.budget.max_candidates),
            category=plan.category,
            timeout_seconds=remaining,
            query_variant_id=variant.variant_id,
            query_purpose=variant.purpose,
            cache_policy=self._cache_policy(plan.intent),
        )
        try:
            response = provider.search(request)
        except Exception:
            response = None
        trusted_cache_hit = is_trusted_cache_response(response)
        if trusted_cache_hit:
            self._refund_cache_hit(role, counters)
        counters.tavily_attempts += self._provider_tavily_attempt(response, role)
        finished = clock.read()
        if finished is None or finished > deadline:
            self._set_outcome(role, counters, "timeout")
            transitions.append(self._failure_transition(role))
            return (), "deadline"
        try:
            admitted = self._admit_response(
                response, role, variant, operational_date, finished, plan,
                clock_origin=clock_origin,
            )
        except Exception:
            admitted = ()
        if not admitted:
            self._set_outcome(
                role,
                counters,
                "cache_hit" if trusted_cache_hit else self._response_outcome(response),
            )
            transitions.append(self._failure_transition(role))
            return (), "cache_hit" if trusted_cache_hit else "failed"
        self._set_outcome(role, counters, "cache_hit" if trusted_cache_hit else "ok")
        transitions.append({
            "primary": SearchTransition.PRIMARY_ADMITTED,
            "assist": SearchTransition.ASSIST_ADMITTED,
            "fallback": SearchTransition.FALLBACK_ADMITTED,
        }[role])
        return admitted, "cache_hit" if trusted_cache_hit else "ok"

    def _admit_response(
        self,
        response: object,
        role: str,
        variant: QueryVariant,
        operational_date: date,
        finished: float,
        plan: RetrievalPlan,
        *,
        clock_origin: float,
    ) -> tuple[Evidence, ...]:
        trusted_cache_hit = is_trusted_cache_response(response)
        if (
            (type(response) is not SearchResponse and not trusted_cache_hit)
            or type(response.ok) is not bool
            or not response.ok
        ):
            return ()
        if type(response.results) is not tuple or type(response.cached) is not bool:
            return ()
        raw: list[Evidence] = []
        for item in response.results[:plan.budget.max_candidates]:
            try:
                if not isinstance(item, Evidence) or not _public_url(item.url):
                    continue
                raw.append(Evidence(
                    item.title,
                    item.url,
                    item.snippet,
                    source=item.source,
                    published_at=item.published_at,
                ))
            except Exception:
                continue
        raw.sort(key=lambda item: (
            ranking.evidence_dedupe_key(item), item.title, item.snippet,
            item.published_at, item.source,
        ))
        retrieved_at = datetime.combine(operational_date, time.min) + timedelta(
            seconds=max(0.0, min(86_399.0, finished - clock_origin)),
        )
        provider_key = {"primary": "tavily", "assist": "anysearch", "fallback": "searxng"}[role]
        return tuple(
            replace(item, provenance=(EvidenceProvenance(
                provider_key,
                role,
                variant.variant_id,
                variant.purpose,
                index,
                None,
                retrieved_at,
                date_constraint_applied=self._date_constraint_applied(variant, plan),
                # SearchRequest has no native domain-filter field in Phase 4.
                # Do not claim a preferred-domain plan hint was applied by the
                # provider until a later typed request compiler actually does it.
                domain_constraint_applied=False,
                # Only the Phase 5 provider-cache boundary may mint this
                # bridge-owned fact; transport responses cannot forge it.
                cached=trusted_cache_hit,
            ),))
            for index, item in enumerate(raw, start=1)
        )

    def _reassess(
        self,
        evidence: tuple[Evidence, ...],
        plan: RetrievalPlan,
        operational_date: date,
        transitions: list[SearchTransition],
    ) -> tuple[tuple[Evidence, ...], EvidenceAssessment]:
        ranked = ranking.rank_evidence(
            evidence[:plan.budget.max_candidates],
            plan,
            today=operational_date,
            trust_bridge_metadata=True,
        )[:plan.budget.max_candidates]
        result = assessment.assess_evidence(
            ranked,
            plan,
            today=operational_date,
            trust_bridge_metadata=True,
        )
        transitions.append(SearchTransition.ASSESSED)
        return ranked, result

    def _fetch_pages(
        self,
        evidence: tuple[Evidence, ...],
        plan: RetrievalPlan,
        deadline: float,
        counters: _Counters,
        transitions: list[SearchTransition],
        fetched: set[tuple[str, ...]],
        clock: _ClockGuard,
    ) -> tuple[Evidence, ...] | None:
        if not callable(self._page_verifier):
            return None
        mutable = list(evidence)
        attempted_now = False
        for index, item in enumerate(evidence):
            if counters.fetch_attempts >= plan.budget.page_fetch_limit:
                break
            key = ranking.evidence_dedupe_key(item)
            if key in fetched or item.page_verification.status == "verified":
                continue
            fetched.add(key)
            counters.fetch_attempts += 1
            attempted_now = True
            transitions.append(SearchTransition.FETCH_DISPATCH)
            now = clock.read()
            if now is None or now >= deadline:
                counters.fetch_outcome = "timeout"
                transitions.append(SearchTransition.FETCH_FAILED)
                break
            try:
                verification = self._page_verifier(
                    item,
                    deadline=deadline,
                    timeout_seconds=max(0.001, min(60.0, deadline - now)),
                )
            except Exception:
                verification = None
            finished = clock.read()
            if finished is None or finished > deadline:
                counters.fetch_outcome = "timeout"
                transitions.append(SearchTransition.FETCH_FAILED)
                break
            safe_verification = _safe_verification(verification)
            if safe_verification is not None and safe_verification.status == "verified":
                mutable[index] = replace(item, page_verification=safe_verification)
                counters.fetch_outcome = "ok"
                transitions.append(SearchTransition.FETCH_VERIFIED)
            else:
                if counters.fetch_outcome != "ok":
                    counters.fetch_outcome = "failed"
                transitions.append(SearchTransition.FETCH_FAILED)
            break
        if not attempted_now:
            return None
        return tuple(mutable)

    def _should_fetch(
        self,
        current: EvidenceAssessment,
        plan: RetrievalPlan,
        evidence: tuple[Evidence, ...],
        fetched: set[tuple[str, ...]],
    ) -> bool:
        if not evidence or not callable(self._page_verifier):
            return False
        if not current.missing & _FETCHABLE_MISSING:
            return False
        return any(
            ranking.evidence_dedupe_key(item) not in fetched
            and item.page_verification.status != "verified"
            for item in evidence
        )

    @staticmethod
    def _best_variant(
        variants: tuple[QueryVariant, ...],
        missing: frozenset[str],
        attempted: set[tuple[str, str]] | None = None,
        attempted_purposes: set[tuple[str, str]] | None = None,
        *,
        role: str = "primary",
        require_gap: bool = False,
    ) -> QueryVariant | None:
        used = attempted or set()
        used_purposes = attempted_purposes or set()
        wanted: list[str] = []
        for dimension in sorted(missing):
            wanted.extend(_PURPOSE_FOR_MISSING.get(dimension, ()))
        if require_gap and not wanted:
            return None
        priority = tuple(dict.fromkeys((*wanted, "primary", "date", "official", "corroboration", "conflict_resolution")))
        candidates = [
            item for item in variants
            if (role, item.variant_id) not in used
            and (role, item.purpose) not in used_purposes
        ]
        if require_gap:
            candidates = [item for item in candidates if item.purpose in wanted]
        if not candidates:
            return None
        return min(candidates, key=lambda item: (
            priority.index(item.purpose) if item.purpose in priority else len(priority),
            item.variant_id,
            item.text.casefold(),
        ))

    def _followup_route(
        self,
        plan: RetrievalPlan,
        counters: _Counters,
        current: EvidenceAssessment,
        variant: QueryVariant | None,
        attempted_purposes: set[tuple[str, str]],
    ) -> tuple[str | None, object | None]:
        if variant is None:
            return None, None
        if (
            ("primary", variant.purpose) not in attempted_purposes
            and self._can_call("primary", plan, counters)
        ):
            return "primary", self._primary
        if (
            ("assist", variant.purpose) not in attempted_purposes
            and
            self._assist_authenticated
            and self._assist_call_allowed(current, counters, plan)
            and self._can_call("assist", plan, counters)
        ):
            return "assist", self._assist
        if (
            ("fallback", variant.purpose) not in attempted_purposes
            and self._can_call("fallback", plan, counters)
        ):
            return "fallback", self._fallback
        return None, None

    @staticmethod
    def _date_constraint_applied(variant: QueryVariant, plan: RetrievalPlan) -> bool:
        target = variant.target_date
        if type(target) is not date or target != plan.intent.target_date:
            return False
        text = variant.text.casefold()
        natural = f"{target.strftime('%B')} {target.day} {target.year}".casefold()
        return target.isoformat() in text or natural in text

    @staticmethod
    def _cache_policy(intent: SearchIntent) -> str:
        if intent.volatility == "live":
            return "live"
        if intent.volatility == "current":
            return "current"
        if intent.risk == "high_risk_metric":
            return "high_risk"
        return "stable"

    @staticmethod
    def _response_outcome(response: object) -> str:
        try:
            if (
                isinstance(response, SearchResponse)
                and type(response.error_type) is str
                and response.error_type == "timeout"
            ):
                return "timeout"
        except Exception:
            pass
        return "failed"

    @staticmethod
    def _provider_tavily_attempt(response: object, role: str) -> int:
        """Read only the canonical provider's bounded dispatch accounting.

        The primary provider adapter owns the distinction between failures
        before HTTP dispatch and outcomes after dispatch.  This summary is
        operational metadata only: it is never copied into evidence trust or
        used for routing/ranking.  Exact contract types and a per-call 0..1
        clamp keep malformed or role-inappropriate summaries fail closed.
        """
        if role != "primary" or type(response) is not SearchResponse:
            return 0
        try:
            summary = response.execution_summary
            if type(summary) is not SearchExecutionSummary:
                return 0
            attempts = summary.tavily_basic_credit_equivalent_attempts
            if type(attempts) is not int:
                return 0
            return 1 if attempts > 0 else 0
        except Exception:
            return 0

    def _can_call(self, role: str, plan: RetrievalPlan, counters: _Counters) -> bool:
        provider = {"primary": self._primary, "assist": self._assist, "fallback": self._fallback}[role]
        if not _provider_callable(provider):
            return False
        limit = {
            "primary": plan.budget.tavily_basic_request_limit,
            "assist": plan.budget.anysearch_call_limit,
            "fallback": plan.budget.searxng_call_limit,
        }[role]
        attempts = {
            "primary": counters.primary_attempts,
            "assist": counters.assist_attempts,
            "fallback": counters.fallback_attempts,
        }[role]
        return attempts < limit

    @staticmethod
    def _assist_call_allowed(
        current: EvidenceAssessment,
        counters: _Counters,
        plan: RetrievalPlan,
    ) -> bool:
        if counters.assist_attempts < 1:
            return True
        return counters.assist_attempts < 2 and (
            current.status == "conflicting"
            or "claim_alignment" in current.missing
            or plan.intent.risk == "high_risk_metric"
        )

    @staticmethod
    def _deadline_exhausted(deadline: float, clock: _ClockGuard) -> bool:
        now = clock.read()
        return now is None or now >= deadline

    @staticmethod
    def _reserve(role: str, counters: _Counters) -> None:
        if role == "primary":
            counters.primary_attempts += 1
        elif role == "assist":
            counters.assist_attempts += 1
        else:
            counters.fallback_attempts += 1

    @staticmethod
    def _refund_cache_hit(role: str, counters: _Counters) -> None:
        name = f"{role}_attempts"
        setattr(counters, name, max(0, getattr(counters, name) - 1))

    @staticmethod
    def _set_outcome(role: str, counters: _Counters, outcome: str) -> None:
        name = f"{role}_outcome"
        previous = getattr(counters, name)
        if previous == "ok":
            return
        if previous == "timeout" and outcome == "failed":
            return
        setattr(counters, name, outcome)

    @staticmethod
    def _failure_transition(role: str) -> SearchTransition:
        return {
            "primary": SearchTransition.PRIMARY_FAILED,
            "assist": SearchTransition.ASSIST_FAILED,
            "fallback": SearchTransition.FALLBACK_FAILED,
        }[role]

    def _any_budget_exhausted(self, plan: RetrievalPlan, counters: _Counters) -> bool:
        return (
            counters.primary_attempts >= plan.budget.tavily_basic_request_limit
            and (
                not self._assist_authenticated
                or counters.assist_attempts >= plan.budget.anysearch_call_limit
                or not _provider_callable(self._assist)
            )
            and (
                counters.fallback_attempts >= plan.budget.searxng_call_limit
                or not _provider_callable(self._fallback)
            )
        )

    def _result(
        self,
        evidence: tuple[Evidence, ...],
        current: EvidenceAssessment,
        transitions: list[SearchTransition],
        counters: _Counters,
        stop_reason: str,
    ) -> OrchestrationResult:
        summary = SearchExecutionSummary(
            primary_attempts=counters.primary_attempts,
            primary_outcome=counters.primary_outcome,
            assist_attempts=counters.assist_attempts,
            assist_outcome=counters.assist_outcome,
            fallback_attempts=counters.fallback_attempts,
            fallback_outcome=counters.fallback_outcome,
            page_fetch_attempts=counters.fetch_attempts,
            page_fetch_outcome=counters.fetch_outcome,
            followup_attempts=counters.followup_attempts,
            followup_outcome=counters.followup_outcome,
            tavily_basic_credit_equivalent_attempts=counters.tavily_attempts,
            stop_reason=stop_reason,
        )
        final = evidence[:counters.final_limit]
        response = SearchResponse(
            ok=bool(final),
            results=final,
            error_type="" if final else "search_failed",
            cached=False,
            execution_summary=summary,
        )
        return OrchestrationResult(response, current, tuple(transitions))

    def _finish_invalid(
        self,
        transitions: list[SearchTransition],
        counters: _Counters,
    ) -> OrchestrationResult:
        transitions.append(SearchTransition.STOP_FAILED)
        current = EvidenceAssessment(
            "insufficient", "no_evidence", frozenset({"answer_slot"}), "fallback",
        )
        return self._result((), current, transitions, counters, "failed")


def execute_plan(
    plan: RetrievalPlan,
    *,
    primary: SearchProvider | None,
    assist: SearchProvider | None = None,
    fallback: SearchProvider | None = None,
    page_verifier: PageVerifier | None = None,
    assist_authenticated: bool = False,
    operational_date: date,
    monotonic: Callable[[], float],
) -> OrchestrationResult:
    """Functional convenience wrapper around :class:`SearchOrchestrator`."""
    return SearchOrchestrator(
        primary=primary,
        assist=assist,
        fallback=fallback,
        page_verifier=page_verifier,
        assist_authenticated=assist_authenticated,
        monotonic=monotonic,
    ).execute(plan, operational_date=operational_date)
