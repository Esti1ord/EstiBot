"""Single production facade for v1 compatibility and Search Runtime v2."""
from __future__ import annotations

import asyncio
from datetime import datetime
import time
from typing import Awaitable, Callable, Mapping
from uuid import uuid4
from zoneinfo import ZoneInfo

from qq_hermes_bridge import search_service as v1
from qq_hermes_bridge import search_config

from . import compat, planner, policy, rendering
from .contracts import EvidenceAssessment, RetrievalPlan, SearchIntent, SearchOutcome, SearchResponse, SearchTurn
from .orchestrator import OrchestrationResult
from .stack import SearchV2Stack


LegacySearch = Callable[[int, str, str], Awaitable[dict[str, object]]]
LegacyFormatter = Callable[[v1.SearchResponse, int], str]
AdminStatusBuilder = Callable[[], dict[str, object]]
RoleMappingGetter = Callable[[], Mapping[str, str]]
SubjectMemoryGetter = Callable[[], policy.SearchSubjectMemory]
SafeObserver = Callable[[str, dict[str, object]], None]

_ADMIN_HEALTH = frozenset({"unknown", "available", "unavailable", "authentication_required"})
_ADMIN_CIRCUIT_STATES = frozenset({"closed", "open", "half_open"})
_ADMIN_FAILURE_CLASSES = frozenset({"none", "authentication", "rate_limit", "quota", "transport"})


def _safe_v2_admin_status(value: object) -> dict[str, object]:
    raw = value if type(value) is dict else {}

    def safe_enum(item: object, allowed: frozenset[str], default: str) -> str:
        return item if type(item) is str and item in allowed else default

    def route(role: str) -> dict[str, object]:
        item = raw.get(role)
        item = item if type(item) is dict else {}
        circuit = item.get("circuit")
        circuit = circuit if type(circuit) is dict else {}
        return {
            "configured": item.get("configured") is True,
            "ready": item.get("ready") is True,
            "health": safe_enum(item.get("health"), _ADMIN_HEALTH, "unknown"),
            "circuit": {
                "state": safe_enum(circuit.get("state"), _ADMIN_CIRCUIT_STATES, "closed"),
                "failure_class": safe_enum(
                    circuit.get("failure_class"), _ADMIN_FAILURE_CLASSES, "none",
                ),
                "probe_in_flight": circuit.get("probe_in_flight") is True,
            },
        }

    page = raw.get("page_fetch")
    page = page if type(page) is dict else {}
    count = page.get("max_page_count")
    count = count if type(count) is int and not isinstance(count, bool) else 0
    return {
        "available": raw.get("available") is True,
        "provider_count": sum(1 for role in ("primary", "assist", "fallback") if route(role)["configured"]),
        "primary": route("primary"),
        "assist": route("assist"),
        "fallback": route("fallback"),
        "page_fetch": {
            "enabled": page.get("enabled") is True,
            "configured": page.get("configured") is True,
            "ready": page.get("ready") is True,
            "max_page_count": max(0, min(4, count)),
        },
        "cache_policy_present": raw.get("cache_policy_present") is True,
    }


def _stack_available(value: object) -> bool:
    try:
        return value is not None and getattr(value, "available", None) is True
    except Exception:
        return False


class SearchRuntime:
    """One monkeypatchable facade around the behaviorally mature v1 path.

    The injected callbacks are deliberate Phase 1/Phase 7 compatibility seams:
    they preserve the root ``bridge.py`` globals namespace while all production
    call sites move behind this object.  Phase 7 removes them with v1.
    """

    def __init__(
        self,
        *,
        legacy_search: LegacySearch,
        legacy_formatter: LegacyFormatter,
        admin_status_builder: AdminStatusBuilder,
        role_mapping_getter: RoleMappingGetter | None = None,
        subject_memory: policy.SearchSubjectMemory | None = None,
        subject_memory_getter: SubjectMemoryGetter | None = None,
        config: search_config.SearchConfig | None = None,
        v2_stack: SearchV2Stack | None = None,
        observer: SafeObserver | None = None,
    ) -> None:
        self._legacy_search = legacy_search
        self._legacy_formatter = legacy_formatter
        self._admin_status_builder = admin_status_builder
        self._role_mapping_getter = role_mapping_getter or (lambda: {})
        self._subject_memory = subject_memory or policy.SearchSubjectMemory(ttl_seconds=300.0)
        self._subject_memory_getter = subject_memory_getter or (lambda: self._subject_memory)
        self._config = config
        self._v2_stack = v2_stack
        self._observer = observer

    @property
    def subject_memory(self) -> policy.SearchSubjectMemory:
        """Temporary Phase 7 compatibility alias for legacy tests/callers."""
        return self._subject_memory_getter()

    def resolve_subject(self, group_key: object, user_key: object, text: object) -> tuple[str, bool]:
        return self.subject_memory.resolve(group_key, user_key, text)

    def remember_subject(self, group_key: object, user_key: object, text: object) -> bool:
        return self.subject_memory.remember(group_key, user_key, text)

    async def search_direct(self, turn: SearchTurn) -> SearchOutcome:
        return await self._search(turn, route="direct")

    async def search_proactive(self, turn: SearchTurn) -> SearchOutcome:
        return await self._search(turn, route="proactive")

    async def _search(self, turn: SearchTurn, *, route: str) -> SearchOutcome:
        selection = search_config.select_search_orchestrator(
            self._config,
            group_id=turn.group_key,
            v2_available=_stack_available(self._v2_stack),
        ) if isinstance(self._config, search_config.SearchConfig) else None
        if selection is not None and selection.effective_mode == "v2":
            return await self._search_v2(turn, route=route, selection=selection)
        return await self._search_v1(turn, route=route, selection=selection)

    async def _search_v1(
        self,
        turn: SearchTurn,
        *,
        route: str,
        selection: search_config.SearchOrchestratorSelection | None,
    ) -> SearchOutcome:
        try:
            group_id = int(turn.group_key)
        except (TypeError, ValueError):
            group_id = 0
        legacy = await self._legacy_search(group_id, turn.user_text, route)
        decision = legacy.get("decision")
        if not isinstance(decision, v1.SearchDecision):
            decision = v1.SearchDecision("answer", "not_required", "")
        timezone_name = policy.normalize_timezone_name(turn.timezone_name)
        zone = ZoneInfo(timezone_name)
        current_time = turn.current_time
        if not isinstance(current_time, datetime):
            current_time = datetime.now(zone)
        operational_date = (
            current_time.replace(tzinfo=zone).date()
            if current_time.tzinfo is None
            else current_time.astimezone(zone).date()
        )
        # The legacy orchestrator already made the canonical policy decision.
        # Project that exact result into typed semantics instead of classifying
        # the raw turn a second time (which could diverge under compatibility
        # monkeypatches and would duplicate policy work on every search).
        intent = policy.intent_from_decision(
            decision.action,
            decision.reason,
            decision.query,
            raw_text=turn.user_text,
            operational_date=operational_date,
            timezone_name=timezone_name,
        )
        legacy_response = legacy.get("response")
        response = (
            compat.v1_response_to_v2(
                legacy_response,
                role_by_provider=self._role_mapping_getter(),
                retrieved_at=turn.current_time,
                trust_bridge_metadata=True,
            )
            if isinstance(legacy_response, v1.SearchResponse)
            else None
        )
        assessment = compat.v1_assessment_to_v2(
            legacy.get("assessment")
            if isinstance(legacy.get("assessment"), v1.EvidenceAssessment)
            else None
        )
        summary = (
            compat.v1_summary_to_v2(legacy_response.stage_summary)
            if isinstance(legacy_response, v1.SearchResponse)
            else compat.v1_summary_to_v2(v1.SearchStageSummary(
                stop_reason=(
                    "disabled" if legacy.get("status") == "disabled"
                    else "no_search" if legacy.get("status") == "not_required"
                    else "failed"
                )
            ))
        )
        outcome = SearchOutcome(
            status=str(legacy.get("status") or "failed"),
            intent=intent,
            response=response,
            assessment=assessment,
            rendered_context=str(legacy.get("context") or ""),
            duration_ms=int(legacy.get("duration_ms") or 0),
            followup_attempted=bool(legacy.get("followup_attempted")),
            execution_summary=summary,
        )
        if selection is not None:
            self._observe(outcome, route=route, selection=selection)
        return outcome

    async def _search_v2(
        self,
        turn: SearchTurn,
        *,
        route: str,
        selection: search_config.SearchOrchestratorSelection,
    ) -> SearchOutcome:
        started = time.monotonic()
        timezone_name = policy.normalize_timezone_name(turn.timezone_name)
        zone = ZoneInfo(timezone_name)
        if type(turn.current_time) is not datetime:
            intent = SearchIntent("clarify", "invalid_input", "", timezone_name=timezone_name)
            outcome = SearchOutcome(
                "failed", intent, None, None,
                rendering.render_context(status="failed", response=None, assessment=None),
                execution_summary=compat.v1_summary_to_v2(v1.SearchStageSummary(stop_reason="failed")),
            )
            self._observe(outcome, route=route, selection=selection)
            return outcome
        operational_date = (
            turn.current_time.replace(tzinfo=zone).date()
            if turn.current_time.tzinfo is None
            else turn.current_time.astimezone(zone).date()
        )
        intent = policy.classify_search_intent(
            turn.user_text,
            operational_date=operational_date,
            timezone_name=timezone_name,
        )
        config = self._config
        stack = self._v2_stack
        if intent.action != "search":
            outcome = SearchOutcome(
                "not_required", intent, None, None,
                rendering.render_context(status="not_required", response=None, assessment=None),
                execution_summary=compat.v1_summary_to_v2(v1.SearchStageSummary(stop_reason="no_search")),
            )
            self._observe(outcome, route=route, selection=selection)
            return outcome
        if not isinstance(config, search_config.SearchConfig) or config.enabled is not True:
            outcome = SearchOutcome(
                "disabled", intent, None, None,
                rendering.render_context(status="disabled", response=None, assessment=None),
                execution_summary=compat.v1_summary_to_v2(v1.SearchStageSummary(stop_reason="disabled")),
            )
            self._observe(outcome, route=route, selection=selection)
            return outcome
        try:
            plan = self.build_plan(intent, options=planner.PlannerOptions(
                max_results=config.max_results,
                candidate_results=config.candidate_results,
                total_budget_seconds=config.timeout_seconds,
            ))
            orchestrator = stack.orchestrator_for(plan) if stack is not None else None
            result = await asyncio.to_thread(orchestrator.execute, plan, operational_date=operational_date) if orchestrator is not None else None
        except asyncio.CancelledError:
            result = None
        except Exception:
            result = None
        if (
            type(result) is not OrchestrationResult
            or type(result.response) is not SearchResponse
            or type(result.assessment) is not EvidenceAssessment
        ):
            summary = compat.v1_summary_to_v2(v1.SearchStageSummary(stop_reason="failed"))
            outcome = SearchOutcome(
                "failed", intent, None, None,
                rendering.render_context(status="failed", response=None, assessment=None),
                duration_ms=max(0, int((time.monotonic() - started) * 1000)),
                execution_summary=summary,
            )
        else:
            response = result.response
            status = "ok" if response.ok and response.results else "failed"
            outcome = SearchOutcome(
                status, intent, response, result.assessment,
                rendering.render_context(
                    status=status,
                    response=response,
                    assessment=result.assessment,
                ),
                duration_ms=max(0, int((time.monotonic() - started) * 1000)),
                followup_attempted=response.execution_summary.followup_attempts > 0,
                execution_summary=response.execution_summary,
            )
        self._observe(outcome, route=route, selection=selection)
        return outcome

    def _observe(
        self,
        outcome: SearchOutcome,
        *,
        route: str,
        selection: search_config.SearchOrchestratorSelection,
    ) -> None:
        if not callable(self._observer):
            return
        summary = outcome.execution_summary
        try:
            self._observer("web_search_result", {
                "route": route,
                "action": outcome.intent.action,
                "reason": outcome.intent.reason,
                "status": outcome.status,
                "enabled": bool(
                    isinstance(self._config, search_config.SearchConfig)
                    and self._config.enabled is True
                ),
                "ok": outcome.status == "ok",
                "result_count": len(outcome.response.results) if outcome.response else 0,
                "error_type": v1.safe_search_error_type(
                    outcome.response.error_type,
                    default="search_failed",
                ) if outcome.response and not outcome.response.ok else "",
                "cached": bool(outcome.response and outcome.response.cached),
                "assessment_status": outcome.assessment.status if outcome.assessment else "",
                "followup_attempted": outcome.followup_attempted,
                "source_count": len(outcome.response.results) if outcome.response else 0,
                "page_fetched_count": sum(1 for item in (outcome.response.results if outcome.response else ()) if item.page_verification.status == "verified"),
                "duration_ms": outcome.duration_ms,
            })
            for stage, attempts, stage_outcome in (
                ("primary", summary.primary_attempts, summary.primary_outcome),
                ("assist", summary.assist_attempts, summary.assist_outcome),
                ("fallback", summary.fallback_attempts, summary.fallback_outcome),
                ("page_fetch", summary.page_fetch_attempts, summary.page_fetch_outcome),
                ("followup", summary.followup_attempts, summary.followup_outcome),
            ):
                self._observer("web_search_stage", {
                    "stage": stage, "outcome": stage_outcome, "attempt_count": attempts,
                })
            final_outcome = (
                "ok" if summary.stop_reason in {"sufficient", "qualified", "no_search"}
                else "timeout" if summary.stop_reason == "budget_exhausted"
                else "skipped" if summary.stop_reason == "disabled"
                else "failed"
            )
            self._observer("web_search_stage", {
                "stage": "final", "outcome": final_outcome, "attempt_count": 1,
            })
            self._observer("web_search_orchestration", {
                "orchestrator_mode": selection.effective_mode,
                "orchestrator_status": selection.status,
                "stop_reason": summary.stop_reason,
                "basic_credit_equivalent_attempts": summary.tavily_basic_credit_equivalent_attempts,
            })
        except Exception:
            return

    def format_evidence(self, response: v1.SearchResponse, *, max_chars: int = 2200) -> str:
        return self._legacy_formatter(response, max_chars)

    def admin_status(self) -> dict[str, object]:
        if not isinstance(self._config, search_config.SearchConfig):
            try:
                legacy = self._admin_status_builder()
            except Exception:
                return {}
            return dict(legacy) if isinstance(legacy, dict) else {}
        status = {}
        selection = search_config.select_search_orchestrator(
            self._config,
            v2_available=_stack_available(self._v2_stack),
        )
        status.update({
            "enabled": self._config.enabled is True,
            "requested_mode": selection.requested_mode,
            "orchestrator_mode": selection.effective_mode,
            "orchestrator_status": selection.status,
            "v2_canary_enabled": self._config.v2_canary_enabled is True,
            "v2_canary_group_count": (
                min(256, len(self._config.v2_canary_group_ids))
                if type(self._config.v2_canary_group_ids) is frozenset
                else 0
            ),
        })
        if self._v2_stack is not None:
            try:
                stack_status = self._v2_stack.admin_status()
            except Exception:
                stack_status = {}
            status.update(_safe_v2_admin_status(stack_status))
        if "assist" in status:
            status["secondary"] = status["assist"]
        return status

    def build_plan(
        self,
        intent: SearchIntent,
        *,
        options: planner.PlannerOptions | None = None,
    ) -> RetrievalPlan:
        """Build a canonical typed plan without invoking legacy execution."""
        return planner.build_retrieval_plan(
            intent,
            options=options,
            plan_id_factory=self.new_plan_id,
        )

    @staticmethod
    def new_plan_id() -> str:
        """Return an opaque process-local identifier; callers must never log it."""
        return uuid4().hex
