"""Single production facade for native web_search and read_url tools."""
from __future__ import annotations

import asyncio
import threading
from dataclasses import replace
import time
from typing import Callable

from qq_hermes_bridge import search_config

from . import policy, rendering
from .contracts import (
    Evidence, PageVerification, SearchExecutionSummary, SearchIntent, SearchOutcome,
    SearchRequest, SearchResponse, SearchTurn,
)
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
    """Own native tool execution, rendering, short-lived subject memory and telemetry."""

    def __init__(
        self, *, config: search_config.SearchConfig, v2_stack: SearchV2Stack,
        subject_memory: policy.SearchSubjectMemory | None = None,
        observer: SafeObserver | None = None,
    ) -> None:
        self._config = config
        self._stack = v2_stack
        self._subject_memory = subject_memory or policy.SearchSubjectMemory(ttl_seconds=300.0)
        self._observer = observer
        self._subject_sources = {}
        self._subject_lock = threading.Lock()

    @property
    def subject_memory(self) -> policy.SearchSubjectMemory:
        return self._subject_memory

    @property
    def search_ready(self) -> bool:
        return bool(self._config.enabled and self._stack.available)

    @property
    def page_fetch_ready(self) -> bool:
        fetcher = self._stack.fetcher
        return bool(
            fetcher is not None and getattr(getattr(fetcher, "config", None), "enabled", True)
            and (self._config.page_fetch_enabled or self._config.enabled)
        )

    def resolve_subject(self, group_key: object, user_key: object, text: object, *, model_owned: bool = True) -> tuple[str, bool]:
        return self._subject_memory.resolve(group_key, user_key, text, model_owned=model_owned)

    def remember_subject(self, group_key: object, user_key: object, text: object, *, model_owned: bool = True, message_ids=()) -> bool:
        with self._subject_lock:
            memory = self._subject_memory
            saved = memory.remember(group_key, user_key, text, model_owned=model_owned)
            with memory._lock:
                for stale in self._subject_sources.keys() - memory._items.keys():
                    del self._subject_sources[stale]
                if saved:
                    self._subject_sources[group_key, user_key] = frozenset(map(str, message_ids))
            return saved

    def invalidate_subject(self, group_id, message_id: str | None = None):
        memory = self._subject_memory
        with self._subject_lock, memory._lock:
            for key in tuple(memory._items):
                sources = self._subject_sources.get(key)
                if key[0] == group_id and (message_id is None or not sources or str(message_id) in sources):
                    del memory._items[key]
                    self._subject_sources.pop(key, None)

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
            SearchIntent("search", "unknown", query),
            response,
            rendering.evidence_context(response, attempted=attempted),
            duration_ms=int((time.monotonic() - started) * 1000),
            execution_summary=summary,
        ), "direct")

    async def read_url_tool(self, turn: SearchTurn, url: str, timeout: float, *, offset: int = 0, find: str = "") -> SearchOutcome:
        """Read a model-selected public HTML page with the existing SSRF owner."""
        started = time.monotonic()
        response = SearchResponse(False, error_type="disabled")
        fetcher = self._stack.fetcher
        if fetcher is not None and (self._config.page_fetch_enabled or self._config.enabled):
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
                        "网页正文摘录", result.final_url or url, result.excerpt, published_at=result.published_at,
                        page_verification=PageVerification("verified", excerpt, result.published_at),
                    ), *(Evidence("页面中的公开链接（尚未读取）", link, "") for link in result.links)))
                else:
                    response = SearchResponse(False, error_type=result.error_type)
            except Exception:
                response = SearchResponse(False, error_type="transport_error")
        return self._finish(SearchOutcome(
            "ok" if response.ok and response.results else "failed",
            SearchIntent("search", "unknown", ""),
            response,
            rendering.evidence_context(response, attempted=True),
            duration_ms=int((time.monotonic() - started) * 1000),
        ), "direct", operation="read_url")

    fetch_tool = read_url_tool

    def _finish(self, outcome: SearchOutcome, route: str, *, operation: str = "search") -> SearchOutcome:
        if callable(self._observer):
            summary = outcome.execution_summary
            enabled = self._config.enabled is True
            if operation == "read_url":
                enabled = bool(self._config.page_fetch_enabled or self._config.enabled)
            try:
                self._observer("web_search_result", {
                    "operation": operation,
                    "route": route, "action": outcome.intent.action, "reason": outcome.intent.reason,
                    "status": outcome.status, "enabled": enabled,
                    "ok": outcome.status == "ok", "result_count": len(outcome.response.results) if outcome.response else 0,
                    "error_type": _safe_error(outcome.response.error_type) if outcome.response and not outcome.response.ok else "",
                    "cached": bool(outcome.response and outcome.response.cached),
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
                ):
                    self._observer("web_search_stage", {"stage": stage, "outcome": stage_outcome, "attempt_count": attempts})
                self._observer("web_search_orchestration", {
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
