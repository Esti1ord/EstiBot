"""Offline aggregate-only replay for the deterministic naturalness guard."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from . import model_output


REQUIRED_FAILURE_REASONS = frozenset(
    reason.value
    for reason in model_output.NaturalnessReason
    if reason not in {model_output.NaturalnessReason.ACCEPTED, model_output.NaturalnessReason.GUARD_ERROR}
)
ALLOWED_REASONS = frozenset(item.value for item in model_output.NaturalnessReason)
ALLOWED_ACTIONS = frozenset(item.value for item in model_output.NaturalnessAction)


def _context(value: object) -> model_output.NaturalnessContext:
    if type(value) is not dict:
        raise ValueError("schema:context")
    allowed = {
        "route", "mode", "detail", "stance", "fact_mode", "list_allowed",
        "max_paragraphs", "serious_clamp", "repetition_allowed", "recent_bot_outputs",
    }
    if set(value) - allowed:
        raise ValueError("schema:context_field")
    return model_output.NaturalnessContext(**value)


def evaluate_payload(payload: object) -> dict[str, Any]:
    if (
        type(payload) is not dict
        or set(payload) != {"schema_version", "cases"}
        or payload.get("schema_version") != 1
        or type(payload.get("cases")) is not list
    ):
        raise ValueError("schema:root")
    cases = payload["cases"]
    if not cases or len(cases) > 256:
        raise ValueError("schema:case_count")
    seen: set[str] = set()
    failure_reasons: set[str] = set()
    failures: list[dict[str, str]] = []
    normal_total = normal_accepted = failure_total = failure_detected = 0
    for item in cases:
        if type(item) is not dict:
            raise ValueError("schema:case")
        if set(item) != {"id", "kind", "output", "expected_reason", "expected_action", "context"}:
            raise ValueError("schema:case_field")
        case_id = item.get("id")
        kind = item.get("kind")
        output = item.get("output")
        expected = item.get("expected_reason")
        expected_action = item.get("expected_action")
        if (
            type(case_id) is not str or not case_id or len(case_id) > 64 or case_id in seen
            or kind not in {"normal", "failure"} or type(output) is not str or len(output) > 4000
            or type(expected) is not str or expected not in ALLOWED_REASONS
            or type(expected_action) is not str
            or expected_action not in ALLOWED_ACTIONS
        ):
            raise ValueError("schema:case_field")
        if kind == "normal" and (expected != "accepted" or expected_action != "accept"):
            raise ValueError("schema:normal_expectation")
        if kind == "failure" and (expected == "accepted" or expected_action == "accept"):
            raise ValueError("schema:failure_expectation")
        seen.add(case_id)
        assessment = model_output.assess_naturalness(output, _context(item.get("context")))
        if kind == "normal":
            normal_total += 1
            normal_accepted += int(assessment.acceptable)
        else:
            failure_total += 1
            failure_detected += int(not assessment.acceptable)
            failure_reasons.add(expected)
        if assessment.reason.value != expected:
            failures.append({"case": case_id, "dimension": "reason"})
        if assessment.action.value != expected_action:
            failures.append({"case": case_id, "dimension": "action"})
    missing = sorted(REQUIRED_FAILURE_REASONS - failure_reasons)
    failures.extend({"case": "coverage", "dimension": reason} for reason in missing)
    if normal_total < 12:
        failures.append({"case": "coverage", "dimension": "normal_count"})
    normal_rate = normal_accepted / max(1, normal_total)
    detection_rate = failure_detected / max(1, failure_total)
    repair_rate = (normal_total - normal_accepted) / max(1, normal_total)
    if normal_rate < 0.95:
        failures.append({"case": "gate", "dimension": "normal_acceptance"})
    if detection_rate < 1.0:
        failures.append({"case": "gate", "dimension": "failure_detection"})
    if repair_rate > 0.10:
        failures.append({"case": "gate", "dimension": "repair_rate"})
    return {
        "schema_version": 1,
        "case_count": len(cases),
        "normal_count": normal_total,
        "failure_count": failure_total,
        "normal_acceptance_rate": round(normal_rate, 6),
        "failure_detection_rate": round(detection_rate, 6),
        "neutral_repair_rate": round(repair_rate, 6),
        "passed": not failures,
        "failures": failures,
    }


def evaluate_file(path: str | Path) -> dict[str, Any]:
    target = Path(path)
    if target.is_symlink() or not target.is_file():
        raise ValueError("schema:path")
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("schema:json") from None
    return evaluate_payload(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the offline naturalness guard replay.")
    parser.add_argument("dataset", nargs="?", default="tests/fixtures/naturalness_guard_direct_preservation.json")
    args = parser.parse_args(argv)
    try:
        result = evaluate_file(args.dataset)
    except ValueError as exc:
        print(json.dumps({"passed": False, "error": str(exc)}, ensure_ascii=False, sort_keys=True))
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
