"""Single production facade for the independent typed Search Runtime v2."""
from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import datetime
import time
from typing import Callable
from uuid import uuid4
from zoneinfo import ZoneInfo

from qq_hermes_bridge import search_config

from . import autonomous, planner, policy, rendering
from .contracts import (
    Evidence, EvidenceAssessment, PageVerification, RetrievalPlan, SearchExecutionSummary, SearchIntent, SearchRequest,
    SearchOutcome, SearchResponse, SearchTurn,
)
from .orchestrator import OrchestrationResult
from .stack import SearchV2Stack


SafeObserver = Callable[[str, dict[str, object]], None]
_ADMIN_HEALTH = frozenset({"unknown", "available", "unavailable", "authentication_required"})
_ADMIN_CIRCUIT_STATES = frozenset({"closed", "open", "half_open"})
_ADMIN_FAILURE_CLASSES = frozenset({"none", "authentication", "rate_limit", "quota", "transport"})
_SAFE_ERRORS = frozenset({
    "authentication_required", "busy", "circuit_open", "disabled", "empty_results",
    "http_error", "http_status", "internal_error", "invalid_response", "quota",
    "rate_limit", "timeout", "transport_error", "unsupported_provider",
    "query_too_long", "dns_error", "unsafe_address", "invalid_url", "redirect_limit",
    "invalid_content_type", "unsupported_content_encoding", "too_large",
    "invalid_encoding", "empty_content", "invalid_offset", "invalid_find",
})


def _safe_error(value: object) -> str:
    item = str(value or "").strip().casefold()
    return item if item in _SAFE_ERRORS else "search_failed"


def _safe_admin_status(value: object) -> dict[str, object]:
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
                "failure_class": safe_enum(circuit.get("failure_class"), _ADMIN_FAILURE_CLASSES, "none"),
                "probe_in_flight": circuit.get("probe_in_flight") is True,
            },
        }

    page = raw.get("page_fetch")
    page = page if type(page) is dict else {}
    count = page.get("max_page_count")
    count = count if type(count) is int and not isinstance(count, bool) else 0
    return {
        "enabled": raw.get("enabled") is True,
        "available": raw.get("available") is True,
        "orchestrator_mode": "v2",
        "orchestrator_status": "selected_v2" if raw.get("available") is True else "v2_unavailable",
        "provider_count": sum(1 for role in ("primary", "assist", "fallback", "deepseek") if route(role)["configured"]),
        "primary": route("primary"),
        "assist": route("assist"),
        "fallback": route("fallback"),
        "deepseek": route("deepseek"),
        "page_fetch": {
            "enabled": page.get("enabled") is True,
            "configured": page.get("configured") is True,
            "ready": page.get("ready") is True,
            "max_page_count": max(0, min(4, count)),
        },
        "cache_policy_present": raw.get("cache_policy_present") is True,
    }


class SearchRuntime:
    """Own classification, planning, execution, rendering, memory and telemetry."""

    def __init__(
        self, *, config: search_config.SearchConfig, v2_stack: SearchV2Stack,
        subject_memory: policy.SearchSubjectMemory | None = None,
        observer: SafeObserver | None = None,
    ) -> None:
        self._config = config
        self._stack = v2_stack
        self._subject_memory = subject_memory or policy.SearchSubjectMemory(ttl_seconds=300.0)
        self._observer = observer

    @property
    def subject_memory(self) -> policy.SearchSubjectMemory:
        return self._subject_memory

    def resolve_subject(self, group_key: object, user_key: object, text: object, *, model_owned: bool = False) -> tuple[str, bool]:
        return self._subject_memory.resolve(group_key, user_key, text, model_owned=model_owned)

    def remember_subject(self, group_key: object, user_key: object, text: object, *, model_owned: bool = False) -> bool:
        return self._subject_memory.remember(group_key, user_key, text, model_owned=model_owned)

    async def search_direct(self, turn: SearchTurn) -> SearchOutcome:
        return await self._search(turn, route="direct")

    async def search_proactive(self, turn: SearchTurn) -> SearchOutcome:
        return await self._search(turn, route="proactive")

    async def search_planned(self, turn: SearchTurn, query: str | None, timeout: float) -> SearchOutcome:
        """Execute a model-proposed public query using the existing providers."""
        return await self._search(turn, route="direct", query=query, timeout=timeout)

    async def search_tool(self, turn: SearchTurn, query: str, timeout: float) -> SearchOutcome:
        """Keep the model's query; try lower-priority routes only on failure/empty."""
        started = time.monotonic()
        deadline = started + max(0.0, min(60.0, timeout))
        query = policy.normalize_model_query(query)
        response = SearchResponse(False, error_type="disabled")
        summary = SearchExecutionSummary()
        attempted = False
        if self._config.enabled and query:
            routes = [(role, getattr(self._stack, role, None))
                      for role in ("primary", "assist", "fallback", "deepseek")]
            routes = [(role, provider) for role, provider in routes if provider is not None]
            for index, (role, provider) in enumerate(routes):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    response = SearchResponse(False, error_type="timeout")
                    break
                # One request per source, within the same caller deadline. No
                # scoring/rewriting or extra calls after usable evidence exists.
                # Preserve the primary allowance; share the remaining time
                # among backups so slow assists cannot starve the last route.
                share = remaining if role == "primary" else remaining / (len(routes) - index)
                budget = min(self._config.timeout_seconds, share)
                attempted = True
                try:
                    response = await asyncio.wait_for(asyncio.to_thread(
                        provider.search,
                        SearchRequest(query, max_results=self._config.max_results,
                                      timeout_seconds=budget, cache_policy="live", query_variant_id="native_model"),
                    ), timeout=budget)
                except TimeoutError:
                    response = SearchResponse(False, error_type="timeout")
                except Exception:
                    response = SearchResponse(False, error_type="transport_error")
                if not isinstance(response, SearchResponse):
                    response = SearchResponse(False, error_type="invalid_response")
                summary = replace(summary, **{
                    f"{role}_attempts": int(not response.cached),
                    f"{role}_outcome": ("cache_hit" if response.cached else "ok" if response.ok and response.results
                                        else "timeout" if response.error_type == "timeout" else "failed"),
                    "tavily_basic_credit_equivalent_attempts": (
                        summary.tavily_basic_credit_equivalent_attempts
                        + max(response.execution_summary.tavily_basic_credit_equivalent_attempts,
                              int(role == "primary" and response.error_type == "timeout"))),
                })
                if response.ok and response.results:
                    break
        success = bool(response.ok and response.results)
        summary = replace(summary, stop_reason="sufficient" if success else "failed")
        response = replace(response, execution_summary=summary)
        return self._finish(SearchOutcome(
            "ok" if success else "failed",
            SearchIntent("search", "unknown", query), response, None,
            autonomous.evidence_context(response, attempted=attempted),
            duration_ms=int((time.monotonic() - started) * 1000),
            execution_summary=summary,
        ), "direct")

    async def read_url_tool(self, turn: SearchTurn, url: str, timeout: float, *, offset: int = 0, find: str = "") -> SearchOutcome:
        """Read a model-selected public HTML page with the existing SSRF owner."""
        started = time.monotonic()
        response = SearchResponse(False, error_type="disabled")
        fetcher = self._stack.fetcher
        if self._config.enabled and fetcher is not None:
            try:
                result = await asyncio.to_thread(
                    fetcher.fetch, url, policy.sanitize_search_query(turn.user_text),
                    deadline=started + max(0.1, min(10.0, timeout)),
                    allow_truncated=True, readable=True, offset=offset, find=find,
                )
                if result.ok and result.excerpt:
                    notice = (f"正文位置 {result.offset}–{result.offset + len(result.excerpt)}，可读正文共 {result.total_chars} 字。"
                              + (f"继续读取可设 offset={result.next_offset}。" if result.next_offset is not None else "已到已读取正文末尾。")
                              + ("下载或解析长度已达上限，后续原网页内容未读取。" if result.truncated else "")
                              + ("当前已读取正文未找到指定关键词，可以换词或继续阅读。" if result.match_found is False else ""))
                    excerpt = notice + "\n" + result.excerpt
                    response = SearchResponse(True, (Evidence(
                        "网页正文摘录", url, result.excerpt, published_at=result.published_at,
                        page_verification=PageVerification("verified", excerpt, result.published_at),
                    ), *(Evidence("页面中的公开链接（尚未读取）", link, "") for link in result.links)))
                else:
                    response = SearchResponse(False, error_type=result.error_type)
            except Exception:
                response = SearchResponse(False, error_type="transport_error")
        return self._finish(SearchOutcome(
            "ok" if response.ok and response.results else "failed",
            SearchIntent("search", "unknown", ""), response, None,
            autonomous.evidence_context(response, attempted=True),
            duration_ms=int((time.monotonic() - started) * 1000),
        ), "direct", operation="read_url")

    async def _search(self, turn: SearchTurn, *, route: str, query: str | None = None, timeout: float | None = None) -> SearchOutcome:
        started = time.monotonic()
        timezone_name = policy.normalize_timezone_name(turn.timezone_name)
        zone = ZoneInfo(timezone_name)
        if type(turn.current_time) is not datetime:
            return self._finish(SearchOutcome(
                "failed", SearchIntent("clarify", "invalid_input", "", timezone_name=timezone_name),
                None, None, rendering.render_context(status="failed", response=None, assessment=None),
                execution_summary=SearchExecutionSummary(stop_reason="failed"),
            ), route)
        operational_date = (
            turn.current_time.replace(tzinfo=zone).date() if turn.current_time.tzinfo is None
            else turn.current_time.astimezone(zone).date()
        )
        intent = policy.classify_search_intent(
            turn.user_text, operational_date=operational_date, timezone_name=timezone_name,
        )
        if query is not None and (public_query := policy.sanitize_search_query(query)):
            if intent.action != "search":
                intent = policy.classify_search_intent(
                    "搜一下 " + public_query,
                    operational_date=operational_date, timezone_name=timezone_name,
                )
            intent = replace(intent, action="search", subject=public_query)
        if intent.action != "search":
            return self._finish(SearchOutcome(
                "not_required", intent, None, None,
                rendering.render_context(status="not_required", response=None, assessment=None),
                execution_summary=SearchExecutionSummary(stop_reason="no_search"),
            ), route)
        if self._config.enabled is not True:
            return self._finish(SearchOutcome(
                "disabled", intent, None, None,
                rendering.render_context(status="disabled", response=None, assessment=None),
                execution_summary=SearchExecutionSummary(stop_reason="disabled"),
            ), route)
        try:
            plan = self.build_plan(intent, options=planner.PlannerOptions(
                max_results=self._config.max_results,
                candidate_results=self._config.candidate_results,
                total_budget_seconds=min(self._config.timeout_seconds, timeout) if timeout is not None else self._config.timeout_seconds,
            ))
            engine = self._stack.orchestrator_for(plan) if self._stack.available else None
            result = await asyncio.to_thread(engine.execute, plan, operational_date=operational_date) if engine else None
        except asyncio.CancelledError:
            raise
        except Exception:
            result = None
        duration = max(0, int((time.monotonic() - started) * 1000))
        if type(result) is not OrchestrationResult or type(result.response) is not SearchResponse or type(result.assessment) is not EvidenceAssessment:
            return self._finish(SearchOutcome(
                "failed", intent, None, None,
                rendering.render_context(status="failed", response=None, assessment=None),
                duration_ms=duration, execution_summary=SearchExecutionSummary(stop_reason="failed"),
            ), route)
        response = result.response
        status = "ok" if response.ok and response.results else "failed"
        return self._finish(SearchOutcome(
            status, intent, response, result.assessment,
            rendering.render_context(status=status, response=response, assessment=result.assessment),
            duration_ms=duration,
            followup_attempted=response.execution_summary.followup_attempts > 0,
            execution_summary=response.execution_summary,
        ), route)

    def _finish(self, outcome: SearchOutcome, route: str, *, operation: str = "search") -> SearchOutcome:
        if callable(self._observer):
            summary = outcome.execution_summary
            try:
                self._observer("web_search_result", {
                    "operation": operation,
                    "route": route, "action": outcome.intent.action, "reason": outcome.intent.reason,
                    "status": outcome.status, "enabled": self._config.enabled is True,
                    "ok": outcome.status == "ok", "result_count": len(outcome.response.results) if outcome.response else 0,
                    "error_type": _safe_error(outcome.response.error_type) if outcome.response and not outcome.response.ok else "",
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
                    ("deepseek", summary.deepseek_attempts, summary.deepseek_outcome),
                    ("page_fetch", summary.page_fetch_attempts, summary.page_fetch_outcome),
                    ("followup", summary.followup_attempts, summary.followup_outcome),
                ):
                    self._observer("web_search_stage", {"stage": stage, "outcome": stage_outcome, "attempt_count": attempts})
                self._observer("web_search_orchestration", {
                    "orchestrator_mode": "v2",
                    "orchestrator_status": (
                        "selected_v2" if self._stack.available is True else "v2_unavailable"
                    ),
                    "stop_reason": summary.stop_reason,
                    "basic_credit_equivalent_attempts": summary.tavily_basic_credit_equivalent_attempts,
                })
            except Exception:
                pass
        return outcome

    def format_evidence(self, response: SearchResponse, *, max_chars: int = 2200) -> str:
        return rendering.render_evidence(response, max_chars=max_chars)

    def admin_status(self) -> dict[str, object]:
        try:
            raw = self._stack.admin_status()
        except Exception:
            raw = {}
        if type(raw) is dict:
            raw = dict(raw)
            raw["enabled"] = self._config.enabled is True
        return _safe_admin_status(raw)

    def build_plan(self, intent: SearchIntent, *, options: planner.PlannerOptions | None = None) -> RetrievalPlan:
        return planner.build_retrieval_plan(intent, options=options, plan_id_factory=self.new_plan_id)

    @staticmethod
    def new_plan_id() -> str:
        return uuid4().hex
