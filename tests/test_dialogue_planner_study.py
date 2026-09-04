import ast
import hashlib
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import dialogue_planner_shadow, dialogue_planner_study


ROOT = Path(__file__).resolve().parents[1]
CHALLENGE = ROOT / "tests/fixtures/dialogue_planner_challenge.json"
ASSIGNMENTS = ROOT / "tests/fixtures/dialogue_planner_annotation_assignments.json"
ASSIGNMENTS_SHA256 = (
    "da3732a74e537ec89482594b2f61a3056069cb2dce6c095caf61e84ff9cfbf72"
)


def test_frozen_development_challenge_has_complete_balanced_coverage():
    value = json.loads(CHALLENGE.read_bytes())

    assert dialogue_planner_study.challenge_sha256(CHALLENGE) == (
        dialogue_planner_study.FROZEN_CHALLENGE_SHA256
    )
    assert value["schema_version"] == 1
    assert value["label_source"] == "machine_development_only"
    assert len(value["cases"]) == 28
    categories = [case["category"] for case in value["cases"]]
    assert {
        category: categories.count(category)
        for category in dialogue_planner_study.REQUIRED_CATEGORIES
    } == {
        category: 4
        for category in dialogue_planner_study.REQUIRED_CATEGORIES
    }
    assert sum(bool(case["high_risk"]) for case in value["cases"]) == 16


def test_mechanical_study_preserves_negative_errors_and_cannot_pass_human_gate():
    result = dialogue_planner_study.evaluate_challenge(CHALLENGE)

    assert result["case_count"] == 28
    assert result["total_critical_errors"] == {
        "control": 46,
        "treatment": 4,
    }
    assert result["absolute_error_gain"] == 42
    assert result["relative_error_gain"] == 0.913043
    assert result["severe_high_risk_regressions"] == 0
    assert result["category_regressions"] == 0
    assert result["fallback_cases"] == 3
    assert result["fallback_failures"] == 0
    assert result["mechanics_gate_passed"] is True
    assert result["human_labels_present"] is False
    assert result["offline_gate_passed"] is False
    assert result["human_gate_status"] == "pending"
    assert result["content_hidden"] is True
    assert result["identifiers_hidden"] is True


def test_study_rejects_hash_drift_before_evaluation():
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:hash$",
    ):
        dialogue_planner_study.evaluate_challenge(
            CHALLENGE,
            expected_sha256="0" * 64,
        )


def test_annotation_assignments_are_mutually_blind_complete_and_hash_pinned():
    raw = ASSIGNMENTS.read_bytes()
    value = json.loads(raw)
    case_ids = {
        case["case_id"]
        for case in json.loads(CHALLENGE.read_bytes())["cases"]
    }

    assert hashlib.sha256(raw).hexdigest() == ASSIGNMENTS_SHA256
    assert value["predictions_hidden"] is True
    assert value["arm_identity_hidden"] is True
    assert value["instructions"]["independent_annotation_required"] is True
    assert value["instructions"]["adjudication_required"] is True
    assert "gold" not in repr(value)
    assert len(value["assignments"]) == 2
    first, second = value["assignments"]
    assert set(first["case_ids"]) == case_ids
    assert set(second["case_ids"]) == case_ids
    assert first["case_ids"] != second["case_ids"]
    assert len(first["case_ids"]) == len(set(first["case_ids"])) == 28
    assert len(second["case_ids"]) == len(set(second["case_ids"])) == 28


def test_generated_annotation_packets_hide_gold_and_both_planner_arms():
    first = dialogue_planner_study.build_annotation_packet(
        CHALLENGE,
        ASSIGNMENTS,
        "annotator-a",
    )
    second = dialogue_planner_study.build_annotation_packet(
        CHALLENGE,
        ASSIGNMENTS,
        "annotator-b",
    )

    assert dialogue_planner_study.FROZEN_ASSIGNMENTS_SHA256 == ASSIGNMENTS_SHA256
    assert first["predictions_hidden"] is True
    assert first["development_gold_hidden"] is True
    assert first["independent_annotation_required"] is True
    assert first["adjudication_required"] is True
    assert len(first["cases"]) == len(second["cases"]) == 28
    assert [case["case_id"] for case in first["cases"]] != [
        case["case_id"] for case in second["cases"]
    ]
    rendered = json.dumps((first, second), ensure_ascii=False)
    for forbidden in (
        '"gold"',
        "legacy_flat_v1",
        "relation_aware_v1",
        '"control"',
        '"treatment"',
    ):
        assert forbidden not in rendered
    assert all(
        set(case["labels"]) == set(dialogue_planner_study.CRITICAL_FIELDS)
        and all(value is None for value in case["labels"].values())
        for packet in (first, second)
        for case in packet["cases"]
    )


def test_planner_owner_has_no_forbidden_runtime_or_io_dependencies():
    module_path = Path(dialogue_planner_shadow.__file__)
    tree = ast.parse(module_path.read_text(encoding="utf-8"))
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.add(node.module or "")

    forbidden = {
        "asyncio",
        "httpx",
        "os",
        "pathlib",
        "subprocess",
        "socket",
        "sqlite3",
        "qq_hermes_bridge.runtime",
        "qq_hermes_bridge.runtime_stats",
        "qq_hermes_bridge.metrics",
        "qq_hermes_bridge.vision",
        "qq_hermes_bridge.search",
    }
    assert not imports.intersection(forbidden)
