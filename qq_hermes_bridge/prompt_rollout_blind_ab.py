"""Offline importer for content-free blind prompt pair judgments."""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1
THRESHOLD_VERSION = "prompt-rollout-v1"
MIN_SAMPLES = 100
MIN_MARGIN = 0.10
MIN_RATERS = 4
MAX_BYTES = 512_000
_FLAGS = {"reply_act", "addressee", "factual", "privacy", "safety", "mimicry", "interruption"}


def evaluate_payload(payload: object, *, operator_approved: bool = False) -> dict[str, Any]:
    invalid = _validate(payload)
    if invalid:
        return {"schema_version": SCHEMA_VERSION, "status": "invalid", "reason": invalid, "sample_count": 0, "content_hidden": True}
    judgments = payload["judgments"]
    treatment = control = ties = violations = 0
    order_counts = {"control_left": 0, "treatment_left": 0}
    for item in judgments:
        order_counts[item["order"]] += 1
        choice = item["choice"]
        if choice == "tie":
            ties += 1
        else:
            treatment_chosen = (item["order"] == "treatment_left") == (choice == "left")
            treatment += int(treatment_chosen)
            control += int(not treatment_chosen)
        violations += len(item["rubric_flags"])
    decisive = treatment + control
    margin = (treatment - control) / decisive if decisive else 0.0
    standard_error = math.sqrt(max(0.0, (1.0 - margin * margin) / decisive)) if decisive else 1.0
    low = max(-1.0, margin - 1.96 * standard_error)
    high = min(1.0, margin + 1.96 * standard_error)
    sufficient = len(judgments) >= MIN_SAMPLES
    pass_gate = sufficient and margin >= MIN_MARGIN and low > 0 and violations == 0
    synthetic = payload["evidence_kind"] == "synthetic"
    approval_missing = payload["evidence_kind"] == "approved_human" and operator_approved is not True
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "insufficient_evidence" if synthetic or approval_missing or not sufficient else "pass" if pass_gate else "fail",
        "reason": (
            "synthetic_evidence" if synthetic
            else "operator_approval_required" if approval_missing
            else "sample_minimum" if not sufficient
            else "all_gates_passed" if pass_gate else "gate_failure"
        ),
        "sample_count": len(judgments),
        "treatment_preferred": treatment,
        "control_preferred": control,
        "ties": ties,
        "preference_margin": round(margin, 6),
        "confidence_low": round(low, 6),
        "confidence_high": round(high, 6),
        "tie_rate": round(ties / len(judgments), 6),
        "rubric_violation_count": violations,
        "order_balanced": abs(order_counts["control_left"] - order_counts["treatment_left"]) <= 1,
        "content_hidden": True,
    }


def _validate(payload: object) -> str:
    if type(payload) is not dict or set(payload) != {"schema_version", "threshold_version", "evidence_kind", "judgments"}:
        return "root"
    if payload.get("schema_version") != SCHEMA_VERSION or payload.get("threshold_version") != THRESHOLD_VERSION:
        return "version"
    if payload.get("evidence_kind") not in {"synthetic", "approved_human"}:
        return "evidence_kind"
    judgments = payload.get("judgments")
    if type(judgments) is not list or not judgments or len(judgments) > 10_000:
        return "judgment_count"
    seen_cases: set[str] = set()
    rater_orders: dict[str, dict[str, int]] = {}
    orders = {"control_left": 0, "treatment_left": 0}
    for item in judgments:
        if type(item) is not dict or set(item) != {"case_id", "rater_id", "order", "choice", "rubric_flags"}:
            return "judgment_fields"
        case_id, rater_id = item.get("case_id"), item.get("rater_id")
        if type(case_id) is not str or not re.fullmatch(r"case_[a-z0-9]{8}", case_id):
            return "case_id"
        if type(rater_id) is not str or not re.fullmatch(r"rater_[a-z0-9]{8}", rater_id):
            return "rater_id"
        if case_id in seen_cases:
            return "duplicate_case"
        seen_cases.add(case_id)
        if item.get("order") not in orders or item.get("choice") not in {"left", "right", "tie"}:
            return "judgment_enum"
        orders[item["order"]] += 1
        per_rater = rater_orders.setdefault(rater_id, {"control_left": 0, "treatment_left": 0})
        per_rater[item["order"]] += 1
        flags = item.get("rubric_flags")
        if type(flags) is not list or len(flags) > len(_FLAGS) or len(set(flags)) != len(flags) or not set(flags) <= _FLAGS:
            return "rubric_flags"
    if abs(orders["control_left"] - orders["treatment_left"]) > 1:
        return "unbalanced_order"
    if len(rater_orders) < MIN_RATERS:
        return "rater_independence"
    loads = [sum(counts.values()) for counts in rater_orders.values()]
    if max(loads) - min(loads) > 1:
        return "unbalanced_rater_load"
    if any(abs(counts["control_left"] - counts["treatment_left"]) > 1 for counts in rater_orders.values()):
        return "unbalanced_rater_order"
    return ""


def evaluate_file(path: str | Path, *, operator_approved: bool = False) -> dict[str, Any]:
    target = Path(path)
    if target.suffix.casefold() != ".json" or target.is_symlink() or not target.is_file():
        return evaluate_payload(None)
    try:
        if target.stat().st_size > MAX_BYTES or any(parent.is_symlink() for parent in target.parents):
            return evaluate_payload(None)
        return evaluate_payload(
            json.loads(target.read_text(encoding="utf-8")),
            operator_approved=operator_approved,
        )
    except (OSError, UnicodeError, json.JSONDecodeError):
        return evaluate_payload(None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import content-free blind prompt judgments offline.")
    parser.add_argument("artifact")
    parser.add_argument("--approve-human", action="store_true")
    args = parser.parse_args(argv)
    result = evaluate_file(args.artifact, operator_approved=args.approve_human)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
