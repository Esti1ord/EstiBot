"""Strict deterministic offline quality gate for the canonical search v2 stack."""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date, datetime
from pathlib import Path
from typing import Any, Mapping

from . import search_config, search_reply
from .search import assessment, compat, contracts, orchestrator, planner, policy, ranking, rendering


SCHEMA_VERSION = 2
FIXED_TODAY = date(2026, 7, 12)
FIXED_NOW = datetime(2026, 7, 12, 12, 0, 0)
MIN_CATEGORIES = 45
MAX_CASES = 96
MAX_TEXT = 2400

_MODES = frozenset({"intent", "evidence", "orchestration", "selector", "render", "reply"})
_REQUIRED_DIMENSIONS = (
    "intent", "plan", "privacy", "freshness", "source_quality", "conflict",
    "assessment", "orchestrator_calls", "orchestrator_stop", "cost", "selector",
    "boundary_render", "natural_output", "trace_policy", "false_refusal",
)
_ROOT_FIELDS = frozenset({"schema_version", "description", "cases"})
_CASE_FIELDS = frozenset({
    "id", "category", "mode", "user_text", "route", "evidence", "reverse_evidence",
    "scripts", "assist_authenticated", "selector", "render", "model_reply", "max_chars",
    "plan_override", "assertions",
})
_ASSERTION_FIELDS = frozenset({
    "action", "reason", "volatility", "risk", "answer_slot", "target_date",
    "plan_contains", "plan_excludes", "variant_purposes", "top_title", "ranked_titles",
    "assessment_status", "assessment_reason", "assessment_missing", "next_action",
    "independent_sources", "recent_sources", "original_sources", "role_calls", "call_order",
    "stop_reason", "tavily_cost", "page_fetch_attempts", "followup_attempts",
    "selector_requested", "selector_effective", "selector_status", "context_contains",
    "context_excludes", "boundary_count", "natural_contains", "natural_excludes",
    "trace_count", "false_refusal",
    "conflict",
})
_EVIDENCE_FIELDS = frozenset({
    "title", "url", "snippet", "source", "published_at", "page_status", "page_excerpt",
    "page_published_at", "original_source",
})
_SCRIPT_FIELDS = frozenset({"outcome", "evidence", "advance_seconds"})
_SELECTOR_FIELDS = frozenset({"mode", "config_status", "canary", "allowlisted", "group", "available"})
_RENDER_FIELDS = frozenset({"status", "assessment_status", "assessment_reason", "max_chars"})
_PLAN_OVERRIDE_FIELDS = frozenset({"primary_only"})
_ASSERTIONS_BY_MODE = {
    "intent": frozenset({
        "action", "reason", "volatility", "risk", "answer_slot", "target_date",
        "plan_contains", "plan_excludes", "variant_purposes",
    }),
    "evidence": frozenset({
        "top_title", "ranked_titles", "assessment_status", "assessment_reason",
        "assessment_missing", "next_action", "independent_sources", "recent_sources",
        "original_sources",
        "conflict",
    }),
    "orchestration": frozenset({
        "assessment_status", "assessment_reason", "assessment_missing", "next_action",
        "role_calls", "call_order", "stop_reason", "tavily_cost",
        "page_fetch_attempts", "followup_attempts",
    }),
    "selector": frozenset({"selector_requested", "selector_effective", "selector_status"}),
    "render": frozenset({"context_contains", "context_excludes", "boundary_count"}),
    "reply": frozenset({
        "assessment_status", "assessment_reason", "natural_contains", "natural_excludes",
        "trace_count", "false_refusal",
    }),
}
_COMMON_CASE_FIELDS = frozenset({"id", "category", "mode", "assertions"})
_CASE_FIELDS_BY_MODE = {
    "intent": _COMMON_CASE_FIELDS | {"user_text"},
    "evidence": _COMMON_CASE_FIELDS | {"user_text", "evidence", "reverse_evidence"},
    "orchestration": _COMMON_CASE_FIELDS | {
        "user_text", "scripts", "assist_authenticated", "plan_override",
    },
    "selector": _COMMON_CASE_FIELDS | {"selector"},
    "render": _COMMON_CASE_FIELDS | {"evidence", "render", "max_chars"},
    "reply": _COMMON_CASE_FIELDS | {"user_text", "route", "evidence", "model_reply", "max_chars"},
}
_STRING_ASSERTIONS = frozenset({
    "action", "reason", "volatility", "risk", "answer_slot", "target_date", "top_title",
    "assessment_status", "assessment_reason", "next_action", "stop_reason",
    "selector_requested", "selector_effective", "selector_status",
})
_STRING_LIST_ASSERTIONS = frozenset({
    "plan_contains", "plan_excludes", "variant_purposes", "ranked_titles",
    "assessment_missing", "call_order", "context_contains", "context_excludes",
    "natural_contains", "natural_excludes",
})
_COUNT_ASSERTIONS = frozenset({
    "independent_sources", "recent_sources", "original_sources", "tavily_cost",
    "page_fetch_attempts", "followup_attempts", "trace_count",
})
_ENUM_ASSERTIONS = {
    "action": frozenset({"answer", "search", "clarify"}),
    "reason": contracts._INTENT_REASONS,
    "volatility": contracts._VOLATILITY,
    "risk": contracts._RISK,
    "answer_slot": contracts._ANSWER_SLOTS,
    "assessment_status": contracts._ASSESSMENTS,
    "assessment_reason": contracts._ASSESSMENT_REASONS,
    "next_action": contracts._NEXT_ACTIONS,
    "stop_reason": contracts._STOP_REASONS,
    "selector_requested": frozenset({"v1", "v2"}),
    "selector_effective": frozenset({"v1", "v2"}),
    "selector_status": frozenset({
        "selected_v1", "selected_v2", "selected_v2_canary",
        "v2_unavailable_fallback_v1", "invalid_mode_fallback_v1",
    }),
}
_VISIBLE_ARTIFACT_RE = re.compile(
    r"(?:\[S\d+\]|外部搜索证据|searchplan|搜索计划|provider|tavily|anysearch|searxng|"
    r"根据搜索结果|综合资料|以下是(?:详细)?分析|作为(?:一个)?(?:ai|人工智能)|"
    r"参考资料\s*[：:]|来源列表\s*[：:]|sources?\s*[：:])",
    re.IGNORECASE,
)
_URL_RE = re.compile(r"https?://[^\s]+", re.IGNORECASE)
_REAL_URL_RE = re.compile(r"https?://([^/\s]+)", re.IGNORECASE)
_IDENTIFIER_RE = re.compile(
    r"(?:qq|群(?:号|聊)?|用户|账号|user|group|sender|target)[^\d\r\n]{0,16}\d{5,20}",
    re.I,
)
_UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\b", re.I)
_DOMAIN_TOKEN_RE = re.compile(r"(?<![\w-])(?:[a-z0-9-]+\.)+(?:com|net|org|cn|io|ai|dev|gg|tv)(?![\w-])", re.I)
_SECRET_RE = re.compile(
    r"(?:api[_-]?key|access[_-]?token|authorization|bearer\s+|secret|password|"
    r"web_search_[a-z0-9_]+|tavily_api|anysearch_api)", re.IGNORECASE,
)
_DUMP_RE = re.compile(r"(?:system prompt|chat dump|provider response|response body|完整对话|提示词原文)", re.IGNORECASE)
_RESERVED_TEST_HOSTS = (".example", ".example.org", ".example.net", ".example.com")


class DatasetError(ValueError):
    """Content-free dataset validation error."""


@dataclass
class _ScriptedProvider:
    role: str
    scripts: list[Mapping[str, object]]
    call_order: list[str]
    clock: "_Clock"

    def __post_init__(self) -> None:
        self.requests: list[contracts.SearchRequest] = []

    def search(self, request: contracts.SearchRequest) -> contracts.SearchResponse:
        if self.scripts and self.scripts[0].get("outcome") == "circuit_open":
            script = self.scripts.pop(0)
            return _script_response(script, primary=self.role == "primary")
        self.requests.append(request)
        self.call_order.append(self.role)
        script = self.scripts.pop(0) if self.scripts else {"outcome": "empty"}
        self.clock.advance(_finite_number(script.get("advance_seconds"), default=0.0, low=0.0, high=60.0))
        return _script_response(script, primary=self.role == "primary")


class _Clock:
    def __init__(self) -> None:
        self.value = 100.0

    def __call__(self) -> float:
        value = self.value
        self.value += 0.001
        return value

    def advance(self, seconds: float) -> None:
        self.value += seconds


def _finite_number(value: object, *, default: float, low: float, high: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    if not math.isfinite(parsed):
        parsed = default
    return max(low, min(high, parsed))


def _error(code: str) -> DatasetError:
    return DatasetError(code)


def _mapping(value: object, code: str) -> Mapping[str, object]:
    if type(value) is not dict:
        raise _error(code)
    return value


def _only_fields(value: Mapping[str, object], allowed: frozenset[str], code: str) -> None:
    if set(value) - allowed:
        raise _error(code)


def _bounded_text(value: object, code: str, *, allow_empty: bool = False) -> str:
    if type(value) is not str:
        raise _error(code)
    text = value.strip()
    if (not text and not allow_empty) or len(text) > MAX_TEXT or any(ord(ch) < 9 for ch in text):
        raise _error(code)
    return text


def _privacy_safe_text(text: str, code: str) -> None:
    if _IDENTIFIER_RE.search(text) or _UUID_RE.search(text) or _SECRET_RE.search(text) or _DUMP_RE.search(text):
        raise _error(code)
    for match in _REAL_URL_RE.finditer(text):
        host = match.group(1).split(":", 1)[0].rstrip(".").casefold()
        if not host.endswith(_RESERVED_TEST_HOSTS):
            raise _error(code)
    for match in _DOMAIN_TOKEN_RE.finditer(text):
        host = match.group(0).rstrip(".").casefold()
        if not host.endswith(_RESERVED_TEST_HOSTS):
            raise _error(code)


def _validate_string_list(
    value: object, code: str, *, maximum: int = 24, allow_empty: bool = False,
) -> None:
    minimum = 0 if allow_empty else 1
    if type(value) is not list or not (minimum <= len(value) <= maximum):
        raise _error(code)
    for item in value:
        text = _bounded_text(item, code)
        _privacy_safe_text(text, code)


def _validate_assertions(mode: str, assertions: Mapping[str, object]) -> None:
    if set(assertions) - _ASSERTIONS_BY_MODE[mode]:
        raise _error("assertion_mode")
    for key, value in assertions.items():
        if key in _STRING_ASSERTIONS:
            if key == "target_date" and value is None:
                continue
            text = _bounded_text(value, "assertion_type")
            if key == "target_date":
                try:
                    date.fromisoformat(text)
                except ValueError:
                    raise _error("assertion_enum") from None
            elif key in _ENUM_ASSERTIONS and text not in _ENUM_ASSERTIONS[key]:
                raise _error("assertion_enum")
        elif key in _STRING_LIST_ASSERTIONS:
            _validate_string_list(
                value, "assertion_type", allow_empty=key in {"variant_purposes", "call_order"},
            )
            if key == "variant_purposes" and set(value) - contracts._PURPOSES:
                raise _error("assertion_enum")
            if key == "assessment_missing" and set(value) - contracts._MISSING:
                raise _error("assertion_enum")
            if key == "call_order" and set(value) - {"primary", "assist", "fallback", "fetch"}:
                raise _error("assertion_enum")
        elif key in _COUNT_ASSERTIONS:
            if type(value) is not int or not (0 <= value <= 24):
                raise _error("assertion_type")
        elif key == "role_calls":
            if type(value) is not dict or set(value) != {"primary", "assist", "fallback"}:
                raise _error("assertion_type")
            if any(type(item) is not int or not (0 <= item <= 4) for item in value.values()):
                raise _error("assertion_type")
        elif key == "boundary_count":
            if type(value) is not list or len(value) != 2 or any(type(item) is not int or item not in {0, 1} for item in value):
                raise _error("assertion_type")
        elif key in {"false_refusal", "conflict"}:
            if type(value) is not bool:
                raise _error("assertion_type")
        else:
            raise _error("assertion_type")


def _validate_evidence_rows(raw: object) -> None:
    if type(raw) is not list or len(raw) > 24:
        raise _error("evidence_shape")
    for item in raw:
        row = _mapping(item, "evidence_row")
        _only_fields(row, _EVIDENCE_FIELDS, "evidence_fields")
        for key, value in row.items():
            if key == "original_source":
                if type(value) is not bool:
                    raise _error("evidence_flag")
                continue
            text = _bounded_text(value, "evidence_text", allow_empty=True)
            _privacy_safe_text(text, "evidence_privacy")
        url = str(row.get("url") or "")
        if url and (not url.startswith("https://") or "@" in url or "#" in url):
            raise _error("evidence_url")
        match = _REAL_URL_RE.match(url)
        if match and not match.group(1).split(":", 1)[0].casefold().endswith(_RESERVED_TEST_HOSTS):
            raise _error("evidence_domain")


def validate_dataset(payload: object) -> tuple[Mapping[str, object], ...]:
    root = _mapping(payload, "root")
    _only_fields(root, _ROOT_FIELDS, "root_fields")
    if root.get("schema_version") != SCHEMA_VERSION:
        raise _error("schema_version")
    description = _bounded_text(root.get("description"), "description")
    _privacy_safe_text(description, "description_privacy")
    raw_cases = root.get("cases")
    if type(raw_cases) is not list or not (MIN_CATEGORIES <= len(raw_cases) <= MAX_CASES):
        raise _error("case_count")
    ids: set[str] = set()
    categories: set[str] = set()
    semantic_cases: set[str] = set()
    cases: list[Mapping[str, object]] = []
    for raw in raw_cases:
        case = _mapping(raw, "case")
        _only_fields(case, _CASE_FIELDS, "case_fields")
        case_id = _bounded_text(case.get("id"), "case_id")
        category = _bounded_text(case.get("category"), "category")
        mode = _bounded_text(case.get("mode"), "mode")
        if not re.fullmatch(r"[a-z][a-z0-9_]{2,63}", case_id) or case_id in ids:
            raise _error("case_id_unique")
        if not re.fullmatch(r"[a-z][a-z0-9_]{2,63}", category) or category in categories:
            raise _error("category_unique")
        if category.startswith(("padding_", "duplicate_", "filler_")) or mode not in _MODES:
            raise _error("category_meaning")
        if set(case) - _CASE_FIELDS_BY_MODE[mode]:
            raise _error("mode_fields")
        _privacy_safe_text(case_id, "case_id_privacy")
        _privacy_safe_text(category, "category_privacy")
        ids.add(case_id)
        categories.add(category)
        assertions = _mapping(case.get("assertions"), "assertions")
        _only_fields(assertions, _ASSERTION_FIELDS, "assertion_fields")
        if not assertions:
            raise _error("zero_assertions")
        _validate_assertions(mode, assertions)
        if "user_text" in case:
            text = _bounded_text(case["user_text"], "user_text")
            _privacy_safe_text(text, "user_privacy")
        if "evidence" in case:
            _validate_evidence_rows(case["evidence"])
        if "selector" in case:
            selector = _mapping(case["selector"], "selector")
            _only_fields(selector, _SELECTOR_FIELDS, "selector_fields")
            if selector.get("mode") not in {"v1", "v2", "invalid"}:
                raise _error("selector_enum")
            if selector.get("config_status") not in _ENUM_ASSERTIONS["selector_status"]:
                raise _error("selector_enum")
            for key in ("canary", "allowlisted", "available"):
                if key in selector and type(selector[key]) is not bool:
                    raise _error("selector_type")
            if "group" in selector and (type(selector["group"]) is not int or not (1 <= selector["group"] <= 999)):
                raise _error("selector_group")
        if "render" in case:
            render = _mapping(case["render"], "render")
            _only_fields(render, _RENDER_FIELDS, "render_fields")
            if render.get("status", "ok") not in contracts._OUTCOME_STATUS:
                raise _error("render_enum")
            if render.get("assessment_status", "sufficient") not in contracts._ASSESSMENTS:
                raise _error("render_enum")
            if render.get("assessment_reason", "adequate_evidence") not in contracts._ASSESSMENT_REASONS:
                raise _error("render_enum")
            if "max_chars" in render and (type(render["max_chars"]) is not int or not (240 <= render["max_chars"] <= 4000)):
                raise _error("render_bound")
        if "route" in case and case["route"] not in {"direct", "proactive"}:
            raise _error("route")
        for boolean_field in ("reverse_evidence", "assist_authenticated"):
            if boolean_field in case and type(case[boolean_field]) is not bool:
                raise _error("case_flag")
        if mode in {"intent", "evidence", "orchestration", "reply"} and "user_text" not in case:
            raise _error("mode_inputs")
        if mode == "selector" and "selector" not in case:
            raise _error("mode_inputs")
        if mode == "render" and ("render" not in case or "evidence" not in case):
            raise _error("mode_inputs")
        if mode == "orchestration" and "scripts" not in case:
            raise _error("mode_inputs")
        if mode == "reply":
            reply = _bounded_text(case.get("model_reply"), "model_reply", allow_empty=True)
            _privacy_safe_text(reply, "model_reply_privacy")
        elif "model_reply" in case:
            raise _error("mode_fields")
        if "max_chars" in case and (type(case["max_chars"]) is not int or not (80 <= case["max_chars"] <= 4000)):
            raise _error("case_bound")
        scripts = case.get("scripts")
        if scripts is not None:
            script_map = _mapping(scripts, "scripts")
            if set(script_map) - {"primary", "assist", "fallback", "fetch"}:
                raise _error("script_roles")
            for role, raw_steps in script_map.items():
                if type(raw_steps) is not list or len(raw_steps) > 4:
                    raise _error("script_count")
                for raw_step in raw_steps:
                    step = _mapping(raw_step, "script_step")
                    _only_fields(step, _SCRIPT_FIELDS, "script_fields")
                    if step.get("outcome") not in {
                        "ok", "empty", "timeout", "auth", "rate", "quota", "transport",
                        "cache_hit", "circuit_open", "verified", "failed",
                    }:
                        raise _error("script_outcome")
                    if "evidence" in step:
                        _validate_evidence_rows(step["evidence"])
                    if "advance_seconds" in step and (
                        type(step["advance_seconds"]) not in {int, float}
                        or not math.isfinite(float(step["advance_seconds"]))
                        or not (0 <= float(step["advance_seconds"]) <= 60)
                    ):
                        raise _error("script_advance")
        if "plan_override" in case:
            override = _mapping(case["plan_override"], "plan_override")
            _only_fields(override, _PLAN_OVERRIDE_FIELDS, "plan_override_fields")
            if set(override.values()) - {True, False}:
                raise _error("plan_override_value")
        for key, value in assertions.items():
            serialized = json.dumps(value, ensure_ascii=False, sort_keys=True)
            if len(serialized) > MAX_TEXT * 4:
                raise _error("assertion_bound")
            _privacy_safe_text(serialized, "assertion_privacy")
        semantic = json.dumps(
            {key: value for key, value in case.items() if key not in {"id", "category"}},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        )
        if semantic in semantic_cases:
            raise _error("category_duplicate_behavior")
        semantic_cases.add(semantic)
        cases.append(case)
    return tuple(cases)


def _evidence_rows(raw: object) -> tuple[contracts.Evidence, ...]:
    rows: list[contracts.Evidence] = []
    for item in raw if type(raw) is list else []:
        if type(item) is not dict:
            continue
        page = contracts.PageVerification(
            str(item.get("page_status") or "not_attempted"),
            str(item.get("page_excerpt") or ""),
            str(item.get("page_published_at") or ""),
            verified_at=FIXED_NOW if item.get("page_status") == "verified" else None,
        )
        rows.append(contracts.Evidence(
            str(item.get("title") or ""), str(item.get("url") or ""),
            str(item.get("snippet") or ""), source=str(item.get("source") or ""),
            published_at=str(item.get("published_at") or ""), page_verification=page,
            original_source=bool(item.get("original_source")),
        ))
    return tuple(rows)


def _script_response(script: Mapping[str, object], *, primary: bool) -> contracts.SearchResponse:
    outcome = str(script.get("outcome") or "empty")
    if outcome in {"ok", "cache_hit"}:
        cached = outcome == "cache_hit"
        return contracts.SearchResponse(
            True, _evidence_rows(script.get("evidence") or []), cached=cached,
            execution_summary=contracts.SearchExecutionSummary(
                tavily_basic_credit_equivalent_attempts=1 if primary and not cached else 0,
            ),
        )
    error = {
        "empty": "empty_results", "timeout": "timeout", "auth": "authentication_required",
        "rate": "rate_limited", "quota": "quota_exceeded", "transport": "transport_error",
        "circuit_open": "circuit_open",
    }.get(outcome, "search_failed")
    return contracts.SearchResponse(
        False, error_type=error,
        execution_summary=contracts.SearchExecutionSummary(
            tavily_basic_credit_equivalent_attempts=1 if primary and outcome not in {"circuit_open"} else 0,
        ),
    )


def _plan(user_text: object) -> contracts.RetrievalPlan:
    intent = policy.classify_search_intent(user_text, operational_date=FIXED_TODAY)
    return planner.build_retrieval_plan(intent, plan_id_factory=lambda: "offline-evaluator")


def _assessment_for(items: tuple[contracts.Evidence, ...], plan: contracts.RetrievalPlan) -> contracts.EvidenceAssessment:
    return assessment.assess_evidence(items, plan, today=FIXED_TODAY, trust_bridge_metadata=True)


def _selector(case: Mapping[str, object]) -> search_config.SearchOrchestratorSelection:
    raw = _mapping(case.get("selector"), "selector")
    _only_fields(raw, _SELECTOR_FIELDS, "selector_fields")
    allowlisted = bool(raw.get("allowlisted"))
    group = int(raw.get("group") or 41)
    mode = str(raw.get("mode") or "v2")
    config_status = str(raw.get("config_status") or (
        "selected_v1" if mode == "v1" else "v2_unavailable_fallback_v1"
    ))
    config = search_config.SearchConfig(
        True, search_config.SearchProviderConfig("tavily", "https://api.invalid.example/search"),
        None, 1.0, 5, 0.0,
        orchestrator=mode,
        orchestrator_config_status=config_status,
        v2_canary_enabled=bool(raw.get("canary")),
        v2_canary_group_ids=frozenset({group}) if allowlisted else frozenset({99}),
    )
    return search_config.select_search_orchestrator(
        config, group_id=group, v2_available=bool(raw.get("available")),
    )


def _check_expected(
    case_id: str,
    assertions: Mapping[str, object],
    observed: Mapping[str, object],
    check: Any,
) -> None:
    dimensions = {
        "action": "intent", "reason": "intent", "volatility": "intent", "risk": "intent",
        "answer_slot": "intent", "target_date": "intent", "plan_contains": "plan",
        "plan_excludes": "privacy", "variant_purposes": "plan", "top_title": "freshness",
        "ranked_titles": "freshness", "assessment_status": "assessment",
        "assessment_reason": "assessment", "assessment_missing": "assessment",
        "next_action": "assessment", "independent_sources": "source_quality",
        "recent_sources": "freshness", "original_sources": "source_quality",
        "role_calls": "orchestrator_calls", "call_order": "orchestrator_calls",
        "stop_reason": "orchestrator_stop", "tavily_cost": "cost",
        "page_fetch_attempts": "orchestrator_calls", "followup_attempts": "orchestrator_calls",
        "selector_requested": "selector", "selector_effective": "selector", "selector_status": "selector",
        "context_contains": "boundary_render", "context_excludes": "privacy",
        "boundary_count": "boundary_render", "natural_contains": "natural_output",
        "natural_excludes": "natural_output", "trace_count": "trace_policy",
        "false_refusal": "false_refusal",
        "conflict": "conflict",
    }
    for key, expected in assertions.items():
        actual = observed.get(key)
        if key.endswith("_contains"):
            values = expected if type(expected) is list else [expected]
            condition = all(str(value) in str(actual or "") for value in values)
        elif key.endswith("_excludes") or key == "plan_excludes":
            values = expected if type(expected) is list else [expected]
            condition = all(str(value).casefold() not in str(actual or "").casefold() for value in values)
        elif key == "plan_contains":
            values = expected if type(expected) is list else [expected]
            condition = all(str(value).casefold() in str(actual or "").casefold() for value in values)
        else:
            condition = actual == expected
        check(case_id, dimensions[key], condition)


def _evaluate_case(case: Mapping[str, object], check: Any) -> int | None:
    case_id = str(case["id"])
    mode = str(case["mode"])
    assertions = _mapping(case["assertions"], "assertions")
    user_text = str(case.get("user_text") or "")
    plan = _plan(user_text) if user_text else None
    observed: dict[str, object] = {}
    tavily_cost: int | None = None

    if mode == "intent" and plan is not None:
        observed.update({
            "action": plan.intent.action, "reason": plan.intent.reason,
            "volatility": plan.intent.volatility, "risk": plan.intent.risk,
            "answer_slot": plan.intent.answer_slot,
            "target_date": plan.intent.target_date.isoformat() if plan.intent.target_date else None,
            "plan_contains": " ".join(item.text for item in plan.variants),
            "plan_excludes": " ".join(item.text for item in plan.variants),
            "variant_purposes": [item.purpose for item in plan.variants],
        })
    elif mode == "evidence" and plan is not None:
        items = _evidence_rows(case.get("evidence") or [])
        ranked = ranking.rank_evidence(items, plan, today=FIXED_TODAY, trust_bridge_metadata=True)
        assessed = _assessment_for(ranked, plan)
        if case.get("reverse_evidence") is True:
            reversed_ranked = ranking.rank_evidence(tuple(reversed(items)), plan, today=FIXED_TODAY, trust_bridge_metadata=True)
            check(case_id, "freshness", ranked == reversed_ranked)
        observed.update({
            "top_title": ranked[0].title if ranked else "",
            "ranked_titles": [item.title for item in ranked],
            "assessment_status": assessed.status, "assessment_reason": assessed.reason,
            "assessment_missing": sorted(assessed.missing), "next_action": assessed.next_action,
            "independent_sources": assessed.independent_source_count,
            "recent_sources": assessed.recent_source_count,
            "original_sources": assessed.original_source_count,
            "conflict": assessed.status == "conflicting",
        })
    elif mode == "orchestration" and plan is not None:
        override = case.get("plan_override")
        if type(override) is dict and override.get("primary_only") is True:
            plan = replace(plan, variants=plan.variants[:1])
        scripts = _mapping(case.get("scripts") or {}, "scripts")
        call_order: list[str] = []
        clock = _Clock()
        providers: dict[str, _ScriptedProvider | None] = {}
        for role in ("primary", "assist", "fallback"):
            steps = scripts.get(role)
            if type(steps) is list and steps:
                providers[role] = _ScriptedProvider(role, list(steps), call_order, clock)
            else:
                providers[role] = None
        fetch_steps = list(scripts.get("fetch") or []) if type(scripts.get("fetch")) is list else []
        def fetcher(item: contracts.Evidence, *, deadline: float, timeout_seconds: float) -> contracts.PageVerification:
            del item, deadline, timeout_seconds
            call_order.append("fetch")
            step = fetch_steps.pop(0) if fetch_steps else {"outcome": "failed"}
            if step.get("outcome") == "verified":
                rows = _evidence_rows(step.get("evidence") or [])
                exemplar = rows[0] if rows else contracts.Evidence("", "", "")
                return contracts.PageVerification("verified", exemplar.snippet, exemplar.published_at, verified_at=FIXED_NOW)
            return contracts.PageVerification("failed", error_type="fetch_failed")
        result = orchestrator.execute_plan(
            plan, primary=providers["primary"], assist=providers["assist"], fallback=providers["fallback"],
            page_verifier=fetcher if fetch_steps else None,
            assist_authenticated=case.get("assist_authenticated") is not False,
            operational_date=FIXED_TODAY, monotonic=clock,
        )
        summary = result.response.execution_summary
        role_calls = {
            role: len(provider.requests) if provider is not None else 0
            for role, provider in providers.items()
        }
        observed.update({
            "role_calls": role_calls, "call_order": call_order,
            "stop_reason": summary.stop_reason, "tavily_cost": summary.tavily_basic_credit_equivalent_attempts,
            "page_fetch_attempts": summary.page_fetch_attempts,
            "followup_attempts": summary.followup_attempts,
            "assessment_status": result.assessment.status,
            "assessment_reason": result.assessment.reason,
            "assessment_missing": sorted(result.assessment.missing),
            "next_action": result.assessment.next_action,
        })
        tavily_cost = summary.tavily_basic_credit_equivalent_attempts
    elif mode == "selector":
        selected = _selector(case)
        observed.update({
            "selector_requested": selected.requested_mode,
            "selector_effective": selected.effective_mode,
            "selector_status": selected.status,
        })
    elif mode == "render":
        raw = _mapping(case.get("render"), "render")
        _only_fields(raw, _RENDER_FIELDS, "render_fields")
        items = _evidence_rows(case.get("evidence") or [])
        response = contracts.SearchResponse(True, items)
        assessed = contracts.EvidenceAssessment(
            str(raw.get("assessment_status") or "sufficient"),
            str(raw.get("assessment_reason") or "adequate_evidence"),
        )
        context = rendering.render_context(
            status=str(raw.get("status") or "ok"), response=response, assessment=assessed,
            max_chars=int(raw.get("max_chars") or case.get("max_chars") or 2200),
        )
        observed.update({
            "context_contains": context, "context_excludes": context,
            "boundary_count": [context.count("<<<外部搜索证据开始>>>"), context.count("<<<外部搜索证据结束>>>")],
        })
    elif mode == "reply" and plan is not None:
        items = _evidence_rows(case.get("evidence") or [])
        ranked = ranking.rank_evidence(items, plan, today=FIXED_TODAY, trust_bridge_metadata=True)
        assessed = _assessment_for(ranked, plan)
        max_chars = int(case.get("max_chars") or 450)
        natural = search_reply.render_natural_search_reply(
            case.get("model_reply"), user_text=user_text, decision_reason=plan.intent.reason,
            assessment=assessed,
            evidence=tuple(compat.v2_evidence_to_v1(item) for item in ranked),
            trace_candidate_indices=tuple(range(len(ranked))),
            route=str(case.get("route") or "direct"), max_chars=max_chars,
        )
        observed.update({
            "natural_contains": natural.text, "natural_excludes": natural.text,
            "trace_count": len(_URL_RE.findall(natural.text)),
            "false_refusal": search_reply.visible_false_refusal_proxy(natural.text, assessed),
            "assessment_status": assessed.status, "assessment_reason": assessed.reason,
        })
        check(
            case_id, "natural_output",
            bool(natural.text.strip()) and len(natural.text) <= max_chars
            and bool(re.search(r"[\u3400-\u9fff]", natural.text))
            and not _VISIBLE_ARTIFACT_RE.search(natural.text),
        )
        check(
            case_id, "privacy",
            not re.search(r"(?:provider|evidence[_ -]?id|offline-evaluator)", natural.text, re.I)
            and not _IDENTIFIER_RE.search(natural.text)
            and not _UUID_RE.search(natural.text)
            and not _SECRET_RE.search(natural.text),
        )
    else:
        raise _error("case_mode_inputs")
    _check_expected(case_id, assertions, observed, check)
    return tavily_cost


def evaluate_payload(payload: object) -> dict[str, Any]:
    try:
        cases = validate_dataset(payload)
    except DatasetError as exc:
        return {
            "schema_version": SCHEMA_VERSION, "case_count": 0, "category_count": 0,
            "scores": {name: 0.0 for name in _REQUIRED_DIMENSIONS}, "overall": 0.0,
            "failures": [{"case": "dataset", "dimension": f"schema:{exc}"}],
            "cost": {"median": 0.0, "p95": 0},
        }
    passed: defaultdict[str, int] = defaultdict(int)
    totals: defaultdict[str, int] = defaultdict(int)
    failures: list[dict[str, str]] = []
    costs: list[int] = []
    dimension_cases: defaultdict[str, set[str]] = defaultdict(set)

    def check(case_id: str, dimension: str, condition: bool) -> None:
        totals[dimension] += 1
        if case_id not in {"dataset", "aggregate"}:
            dimension_cases[dimension].add(case_id)
        if condition:
            passed[dimension] += 1
        else:
            failures.append({"case": case_id, "dimension": dimension})

    for case in cases:
        try:
            cost = _evaluate_case(case, check)
            if cost is not None:
                costs.append(cost)
        except Exception:
            failures.append({"case": str(case.get("id") or "case"), "dimension": "execution"})
    for dimension in _REQUIRED_DIMENSIONS:
        if len(dimension_cases[dimension]) < 2:
            failures.append({"case": "dataset", "dimension": f"coverage:{dimension}"})
    ordered_costs = sorted(costs)
    p95 = ordered_costs[max(0, math.ceil(len(ordered_costs) * 0.95) - 1)] if ordered_costs else 0
    median = float(statistics.median(ordered_costs)) if ordered_costs else 0.0
    check("aggregate", "cost", median <= 1.0 and p95 <= 2)
    scores = {
        name: passed[name] / totals[name] if totals[name] else 0.0
        for name in sorted(set(totals) | set(_REQUIRED_DIMENSIONS))
    }
    total = sum(totals.values())
    return {
        "schema_version": SCHEMA_VERSION,
        "case_count": len(cases), "category_count": len({str(case["category"]) for case in cases}),
        "scores": scores, "overall": sum(passed.values()) / total if total else 0.0,
        "failures": failures, "cost": {"median": median, "p95": p95},
    }


def evaluate_cases(cases: object) -> dict[str, Any]:
    """Compatibility entry point; strict callers should pass a versioned payload."""
    return evaluate_payload({
        "schema_version": SCHEMA_VERSION,
        "description": "Synthetic privacy safe offline evaluator dataset.",
        "cases": cases,
    })


def evaluate_file(path: str | Path) -> dict[str, Any]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        payload = None
    return evaluate_payload(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the privacy-safe canonical search v2 quality gate.")
    parser.add_argument("dataset", nargs="?", default="tests/fixtures/search_quality_eval.json")
    parser.add_argument("--min-score", type=float, default=1.0)
    args = parser.parse_args(argv)
    result = evaluate_file(args.dataset)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    threshold = _finite_number(args.min_score, default=1.0, low=0.0, high=1.0)
    exact_gate = threshold == 1.0
    dimensions_pass = all(result["scores"].get(name, 0.0) >= threshold for name in _REQUIRED_DIMENSIONS)
    hard_failures = any(
        item.get("dimension") == "execution"
        or str(item.get("dimension") or "").startswith(("schema:", "coverage:"))
        for item in result["failures"]
    )
    complete = (
        result["category_count"] >= MIN_CATEGORIES and not hard_failures
        and result["overall"] >= threshold and dimensions_pass
        and (not exact_gate or (result["overall"] == 1.0 and not result["failures"]))
    )
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
