"""V1-backed Search Runtime facade used during the staged migration."""
from __future__ import annotations

from typing import Awaitable, Callable, Mapping
from uuid import uuid4
from zoneinfo import ZoneInfo

from qq_hermes_bridge import search_service as v1

from . import compat, planner, policy
from .contracts import RetrievalPlan, SearchIntent, SearchOutcome, SearchTurn


LegacySearch = Callable[[int, str, str], Awaitable[dict[str, object]]]
LegacyFormatter = Callable[[v1.SearchResponse, int], str]
AdminStatusBuilder = Callable[[], dict[str, object]]
RoleMappingGetter = Callable[[], Mapping[str, str]]
SubjectMemoryGetter = Callable[[], policy.SearchSubjectMemory]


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
    ) -> None:
        self._legacy_search = legacy_search
        self._legacy_formatter = legacy_formatter
        self._admin_status_builder = admin_status_builder
        self._role_mapping_getter = role_mapping_getter or (lambda: {})
        self._subject_memory = subject_memory or policy.SearchSubjectMemory(ttl_seconds=300.0)
        self._subject_memory_getter = subject_memory_getter or (lambda: self._subject_memory)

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
        return SearchOutcome(
            status=str(legacy.get("status") or "failed"),
            intent=intent,
            response=response,
            assessment=assessment,
            rendered_context=str(legacy.get("context") or ""),
            duration_ms=int(legacy.get("duration_ms") or 0),
            followup_attempted=bool(legacy.get("followup_attempted")),
            execution_summary=summary,
        )

    def format_evidence(self, response: v1.SearchResponse, *, max_chars: int = 2200) -> str:
        return self._legacy_formatter(response, max_chars)

    def admin_status(self) -> dict[str, object]:
        status = self._admin_status_builder()
        return dict(status) if isinstance(status, dict) else {}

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
