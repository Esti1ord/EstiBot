"""Deterministic offline evaluation for search quality and visible style."""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from . import search_reply, search_service


_VISIBLE_ARTIFACT_RE = re.compile(
    r"(?:\[S\d+\]|外部搜索证据|searchplan|搜索计划|provider|anysearch|searxng|"
    r"根据搜索结果|综合资料|以下是(?:详细)?分析|作为(?:一个)?(?:ai|人工智能)|"
    r"参考资料\s*[：:]|来源列表\s*[：:]|sources?\s*[：:])",
    re.IGNORECASE,
)
_VISIBLE_URL_RE = re.compile(r"https?://[^\s]+", re.IGNORECASE)
_REQUIRED_DIMENSIONS = (
    "search_decision",
    "plan_coverage",
    "plan_privacy",
    "freshness_rank",
    "assessment",
    "natural_output",
    "trace_policy",
)
_MIN_CASE_CATEGORIES = 13


def _evidence_rows(raw: object) -> tuple[search_service.SearchEvidence, ...]:
    rows: list[search_service.SearchEvidence] = []
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        rows.append(search_service.SearchEvidence(
            title=str(item.get("title") or ""),
            url=str(item.get("url") or ""),
            snippet=str(item.get("snippet") or ""),
            published_at=str(item.get("published_at") or ""),
            page_excerpt=str(item.get("page_excerpt") or ""),
            page_fetched=bool(item.get("page_fetched")),
        ))
    return tuple(rows)


def evaluate_cases(cases: object) -> dict[str, Any]:
    passed: defaultdict[str, int] = defaultdict(int)
    totals: defaultdict[str, int] = defaultdict(int)
    failures: list[dict[str, str]] = []
    categories: set[str] = set()
    fixed_today = date(2026, 7, 12)

    def check(case_id: str, dimension: str, condition: bool) -> None:
        totals[dimension] += 1
        if condition:
            passed[dimension] += 1
        else:
            failures.append({"case": case_id, "dimension": dimension})

    for raw in cases if isinstance(cases, list) else []:
        if not isinstance(raw, dict):
            continue
        case_id = str(raw.get("id") or "unnamed")
        category = str(raw.get("category") or "").strip()
        if category:
            categories.add(category)
        user_text = str(raw.get("user_text") or "")
        plan = search_service.build_search_plan(user_text, today=fixed_today)
        expected_action = str(raw.get("expected_action") or "")
        if expected_action:
            check(case_id, "search_decision", plan.decision.action == expected_action)
        expected_terms = tuple(str(term) for term in raw.get("expected_plan_terms") or ())
        if expected_terms:
            joined_queries = " ".join(plan.queries).casefold()
            check(case_id, "plan_coverage", all(term.casefold() in joined_queries for term in expected_terms))
        forbidden_terms = tuple(str(term) for term in raw.get("forbidden_plan_terms") or ())
        if forbidden_terms:
            joined_queries = " ".join(plan.queries).casefold()
            check(case_id, "plan_privacy", all(term.casefold() not in joined_queries for term in forbidden_terms))

        evidence = _evidence_rows(raw.get("evidence"))
        ranked = search_service.rank_search_evidence(evidence, plan, today=fixed_today)
        expected_top = str(raw.get("expected_top_title") or "")
        if expected_top:
            check(case_id, "freshness_rank", bool(ranked and ranked[0].title == expected_top))
        expected_assessment = str(raw.get("expected_assessment") or "")
        assessment = search_service.assess_search_evidence(ranked, plan, today=fixed_today) if evidence else None
        if expected_assessment:
            check(case_id, "assessment", bool(assessment and assessment.status == expected_assessment))

        model_reply = raw.get("model_reply")
        if model_reply is not None and evidence:
            rendered = search_reply.render_natural_search_reply(
                model_reply,
                user_text=user_text,
                decision_reason=plan.decision.reason,
                assessment=assessment,
                evidence=ranked,
                trace_candidate_indices=tuple(range(len(ranked))),
                route=str(raw.get("route") or "direct"),
                max_chars=int(raw.get("max_chars") or 450),
            )
            check(case_id, "natural_output", not _VISIBLE_ARTIFACT_RE.search(rendered.text))
            link_count = len(_VISIBLE_URL_RE.findall(rendered.text))
            if "expected_trace_count" in raw:
                expected_links = max(0, min(1, int(raw.get("expected_trace_count") or 0)))
                trace_ok = link_count == expected_links
            else:
                max_links = max(0, min(1, int(raw.get("expected_max_links") or 0)))
                min_links = max(0, min(max_links, int(raw.get("expected_min_links") or 0)))
                trace_ok = min_links <= link_count <= max_links
            check(case_id, "trace_policy", trace_ok)

    if len(categories) < _MIN_CASE_CATEGORIES:
        failures.append({"case": "dataset", "dimension": "case_categories"})
    for dimension in _REQUIRED_DIMENSIONS:
        if totals[dimension] <= 0:
            failures.append({"case": "dataset", "dimension": f"missing:{dimension}"})

    scores = {
        name: (passed[name] / totals[name] if totals[name] else 0.0)
        for name in sorted(set(totals) | set(_REQUIRED_DIMENSIONS))
    }
    overall_total = sum(totals.values())
    overall_passed = sum(passed.values())
    return {
        "case_count": len(cases) if isinstance(cases, list) else 0,
        "category_count": len(categories),
        "scores": scores,
        "overall": overall_passed / overall_total if overall_total else 0.0,
        "failures": failures,
    }


def evaluate_file(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = payload.get("cases") if isinstance(payload, dict) else payload
    return evaluate_cases(cases)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the sanitized offline search-quality evaluation set.")
    parser.add_argument("dataset", nargs="?", default="tests/fixtures/search_quality_eval.json")
    parser.add_argument("--min-score", type=float, default=0.90)
    args = parser.parse_args(argv)
    result = evaluate_file(args.dataset)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    threshold = max(0.0, min(1.0, args.min_score))
    dimensions_pass = all(
        result["scores"].get(dimension, 0.0) >= threshold
        for dimension in _REQUIRED_DIMENSIONS
    )
    return 0 if result["overall"] >= threshold and dimensions_pass and not result["failures"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
