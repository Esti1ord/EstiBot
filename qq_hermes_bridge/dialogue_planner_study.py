"""Strict aggregate-only evaluator for the frozen Phase-2 invented challenge."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from . import dialogue_frame, dialogue_planner_shadow


SCHEMA_VERSION = 1
REQUIRED_CATEGORIES = (
    "omitted_subject",
    "multi_turn_continuation",
    "quote_target",
    "multi_person_reference",
    "correction",
    "pragmatic_boundary",
    "topic_callback",
)
CRITICAL_FIELDS = (
    "thread_relation",
    "thread_anchor_offset",
    "reference_kind",
    "reference_anchor_offset",
    "primary_addressee",
    "intent",
)
MIN_CASES_PER_CATEGORY = 4
MIN_TOTAL_CASES = len(REQUIRED_CATEGORIES) * MIN_CASES_PER_CATEGORY
HUMAN_LABEL_SOURCE = "human_adjudicated"
DEVELOPMENT_LABEL_SOURCE = "machine_development_only"
FROZEN_CHALLENGE_SHA256 = (
    "fedfcc42c9c141b4abb7dad99d93a5a6c6c287b7538ca9dd4171110f66e5d6da"
)
FROZEN_ASSIGNMENTS_SHA256 = (
    "da3732a74e537ec89482594b2f61a3056069cb2dce6c095caf61e84ff9cfbf72"
)


class DialoguePlannerStudyError(ValueError):
    """Fixed content-free challenge or evaluation failure."""


def _error(code: str) -> DialoguePlannerStudyError:
    return DialoguePlannerStudyError(code)


def _text(value: object, *, maximum: int, code: str, allow_empty: bool = False) -> str:
    if type(value) is not str:
        raise _error(code)
    result = value[:maximum]
    if not allow_empty and not result:
        raise _error(code)
    return result


def _optional_anchor(value: object, code: str) -> int | None:
    if value is None:
        return None
    if type(value) is not int or not 1 <= value <= dialogue_frame.MAX_RECENT_TURNS:
        raise _error(code)
    return value


def challenge_sha256(path: Path) -> str:
    if not isinstance(path, Path):
        raise _error("study:path")
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        raise _error("study:read") from None


def _load_json(path: Path) -> dict[str, object]:
    if not isinstance(path, Path):
        raise _error("study:path")
    try:
        value = json.loads(path.read_bytes())
    except (OSError, json.JSONDecodeError):
        raise _error("study:read") from None
    if type(value) is not dict:
        raise _error("study:root")
    return value


def build_annotation_packet(
    challenge_path: Path,
    assignments_path: Path,
    assignment_id: str,
) -> dict[str, object]:
    if type(assignment_id) is not str or assignment_id not in {
        "annotator-a",
        "annotator-b",
    }:
        raise _error("study:assignment")
    if challenge_sha256(challenge_path) != FROZEN_CHALLENGE_SHA256:
        raise _error("study:hash")
    if challenge_sha256(assignments_path) != FROZEN_ASSIGNMENTS_SHA256:
        raise _error("study:hash")
    challenge = _load_json(challenge_path)
    assignments = _load_json(assignments_path)
    cases = challenge.get("cases")
    assignment_rows = assignments.get("assignments")
    if type(cases) is not list or type(assignment_rows) is not list:
        raise _error("study:assignment")
    by_id = {
        case.get("case_id"): case
        for case in cases
        if type(case) is dict and type(case.get("case_id")) is str
    }
    selected = next(
        (
            row
            for row in assignment_rows
            if type(row) is dict and row.get("assignment_id") == assignment_id
        ),
        None,
    )
    if type(selected) is not dict or type(selected.get("case_ids")) is not list:
        raise _error("study:assignment")
    packet_cases: list[dict[str, object]] = []
    for case_id in selected["case_ids"]:
        case = by_id.get(case_id)
        if type(case) is not dict:
            raise _error("study:assignment")
        visible = {
            key: case[key]
            for key in (
                "case_id",
                "category",
                "high_risk",
                "route",
                "current",
                "recent",
            )
        }
        if "reply_context" in case:
            visible["reply_context"] = case["reply_context"]
        if "reply_to_bot" in case:
            visible["reply_to_bot"] = case["reply_to_bot"]
        visible["labels"] = {field: None for field in CRITICAL_FIELDS}
        packet_cases.append(visible)
    if len(packet_cases) != MIN_TOTAL_CASES:
        raise _error("study:assignment")
    return {
        "schema_version": SCHEMA_VERSION,
        "assignment_id": assignment_id,
        "predictions_hidden": True,
        "development_gold_hidden": True,
        "independent_annotation_required": True,
        "adjudication_required": True,
        "cases": packet_cases,
    }


def _turn(value: object) -> dialogue_frame.ConversationTurn:
    if type(value) is not dict:
        raise _error("study:turn")
    allowed = {"speaker_key", "speaker_name", "text", "message_key", "is_bot"}
    if set(value) - allowed:
        raise _error("study:turn")
    is_bot = value.get("is_bot", False)
    if type(is_bot) is not bool:
        raise _error("study:turn")
    return dialogue_frame.ConversationTurn(
        speaker_id=_text(value.get("speaker_key"), maximum=32, code="study:turn"),
        speaker_name=_text(value.get("speaker_name"), maximum=64, code="study:turn"),
        message_id=_text(
            value.get("message_key", ""),
            maximum=32,
            code="study:turn",
            allow_empty=True,
        ),
        text=_text(value.get("text"), maximum=600, code="study:turn"),
        is_bot=is_bot,
        is_pending_bot=False,
    )


def _case_frame(value: dict[str, object]) -> dialogue_frame.ConversationFrame:
    route_raw = value.get("route")
    try:
        route = dialogue_frame.DialogueRoute(route_raw)
    except (TypeError, ValueError):
        raise _error("study:route") from None
    current = _text(value.get("current"), maximum=600, code="study:current")
    reply_context = _text(
        value.get("reply_context", "（当前消息没有引用/回复上下文）"),
        maximum=2_000,
        code="study:reply_context",
    )
    reply_to_bot = value.get("reply_to_bot", False)
    if type(reply_to_bot) is not bool:
        raise _error("study:reply_to_bot")
    recent_raw = value.get("recent")
    if type(recent_raw) is not list or len(recent_raw) > dialogue_frame.MAX_RECENT_TURNS:
        raise _error("study:recent")
    recent = tuple(_turn(item) for item in recent_raw)
    return dialogue_frame.ConversationFrame(
        schema_version=dialogue_frame.SCHEMA_VERSION,
        builder_version=dialogue_frame.BUILDER_VERSION,
        route=route,
        trigger="at" if route is dialogue_frame.DialogueRoute.DIRECT else "proactive",
        current=dialogue_frame.NormalizedEvent(
            group_id=1,
            user_id="current",
            self_id="bot",
            message_id=_text(value.get("case_id"), maximum=48, code="study:case_id"),
            event_time=1,
            sender_name="当前群友",
            text_with_mentions=current,
            text_without_mentions=current,
            segment_types=(dialogue_frame.SegmentTypeCount("text", 1),),
            at_bot=route is dialogue_frame.DialogueRoute.DIRECT,
            reply_to_bot=reply_to_bot,
            name_mention=False,
        ),
        current_user_text=current,
        prompt_user_text=current,
        search_user_text=current,
        base_context_text=current,
        reply_context=reply_context,
        initial_media_context="（当前消息没有图片识别结果）",
        initial_media_state=dialogue_frame.Availability.UNAVAILABLE,
        recent_turns=recent,
    )


def _gold(value: object) -> dict[str, object]:
    if type(value) is not dict or set(value) != set(CRITICAL_FIELDS):
        raise _error("study:gold")
    try:
        thread = dialogue_planner_shadow.ThreadRelation(value["thread_relation"])
        reference = dialogue_planner_shadow.ReferenceKind(value["reference_kind"])
        addressee = dialogue_planner_shadow.AddresseeKind(value["primary_addressee"])
        intent = dialogue_planner_shadow.DialogueIntent(value["intent"])
    except (TypeError, ValueError):
        raise _error("study:gold") from None
    return {
        "thread_relation": thread.value,
        "thread_anchor_offset": _optional_anchor(
            value["thread_anchor_offset"],
            "study:gold",
        ),
        "reference_kind": reference.value,
        "reference_anchor_offset": _optional_anchor(
            value["reference_anchor_offset"],
            "study:gold",
        ),
        "primary_addressee": addressee.value,
        "intent": intent.value,
    }


def _plan_values(
    value: dialogue_planner_shadow.DialogueSemanticPlan,
) -> dict[str, object]:
    if type(value) is not dialogue_planner_shadow.DialogueSemanticPlan:
        raise _error("study:plan")
    return {
        "thread_relation": value.thread_relation.value,
        "thread_anchor_offset": value.thread_anchor_offset,
        "reference_kind": value.reference_kind.value,
        "reference_anchor_offset": value.reference_anchor_offset,
        "primary_addressee": value.primary_addressee.value,
        "intent": value.intent.value,
    }


def evaluate_challenge(
    path: Path,
    *,
    expected_sha256: str | None = FROZEN_CHALLENGE_SHA256,
) -> dict[str, object]:
    root = _load_json(path)
    if root.get("schema_version") != SCHEMA_VERSION:
        raise _error("study:schema")
    fixture_hash = challenge_sha256(path)
    if expected_sha256 is not None:
        if type(expected_sha256) is not str or fixture_hash != expected_sha256:
            raise _error("study:hash")
    label_source = root.get("label_source")
    if label_source not in {HUMAN_LABEL_SOURCE, DEVELOPMENT_LABEL_SOURCE}:
        raise _error("study:label_source")
    cases = root.get("cases")
    if type(cases) is not list or len(cases) < MIN_TOTAL_CASES:
        raise _error("study:cases")
    category_counts = Counter()
    seen_ids: set[str] = set()
    errors = {
        "control": Counter({field: 0 for field in CRITICAL_FIELDS}),
        "treatment": Counter({field: 0 for field in CRITICAL_FIELDS}),
    }
    category_errors = {
        category: {
            "control": 0,
            "treatment": 0,
        }
        for category in REQUIRED_CATEGORIES
    }
    severe_regressions = 0
    fallback_cases = 0
    fallback_failures = 0
    for raw in cases:
        if type(raw) is not dict:
            raise _error("study:case")
        allowed = {
            "case_id", "category", "high_risk", "route", "current", "recent",
            "reply_context", "reply_to_bot", "gold",
        }
        if set(raw) - allowed:
            raise _error("study:case")
        case_id = _text(raw.get("case_id"), maximum=48, code="study:case_id")
        if case_id in seen_ids:
            raise _error("study:case_id")
        seen_ids.add(case_id)
        category = raw.get("category")
        if category not in REQUIRED_CATEGORIES:
            raise _error("study:category")
        category_counts[category] += 1
        high_risk = raw.get("high_risk")
        if type(high_risk) is not bool:
            raise _error("study:high_risk")
        frame = _case_frame(raw)
        expected = _gold(raw.get("gold"))
        comparison = dialogue_planner_shadow.compare_planners(frame)
        case_totals: dict[str, int] = {}
        for arm, plan in (
            ("control", comparison.control),
            ("treatment", comparison.treatment),
        ):
            actual = _plan_values(plan)
            arm_total = 0
            for field in CRITICAL_FIELDS:
                if actual[field] != expected[field]:
                    errors[arm][field] += 1
                    arm_total += 1
            category_errors[category][arm] += arm_total
            case_totals[arm] = arm_total
        if high_risk and case_totals["treatment"] > case_totals["control"]:
            severe_regressions += 1
        if comparison.treatment.unresolved_intent or (
            comparison.treatment.confidence
            is dialogue_planner_shadow.PlannerConfidence.LOW
        ):
            fallback_cases += 1
            if not comparison.projected_fallback_to_control:
                fallback_failures += 1
    if any(category_counts[category] < MIN_CASES_PER_CATEGORY for category in REQUIRED_CATEGORIES):
        raise _error("study:category_count")
    control_total = sum(errors["control"].values())
    treatment_total = sum(errors["treatment"].values())
    absolute_gain = control_total - treatment_total
    relative_gain = absolute_gain / control_total if control_total else 0.0
    category_regressions = sum(
        1
        for category in REQUIRED_CATEGORIES
        if (
            category_errors[category]["treatment"]
            - category_errors[category]["control"]
        ) > 1
    )
    mechanics_passed = bool(
        absolute_gain >= 3
        and relative_gain >= 0.20
        and severe_regressions == 0
        and category_regressions == 0
        and fallback_failures == 0
    )
    human_labels = label_source == HUMAN_LABEL_SOURCE
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_sha256": fixture_hash,
        "case_count": len(cases),
        "category_counts": {
            category: category_counts[category]
            for category in REQUIRED_CATEGORIES
        },
        "label_source": label_source,
        "human_labels_present": human_labels,
        "critical_fields": list(CRITICAL_FIELDS),
        "critical_errors": {
            arm: {
                field: errors[arm][field]
                for field in CRITICAL_FIELDS
            }
            for arm in ("control", "treatment")
        },
        "total_critical_errors": {
            "control": control_total,
            "treatment": treatment_total,
        },
        "absolute_error_gain": absolute_gain,
        "relative_error_gain": round(relative_gain, 6),
        "severe_high_risk_regressions": severe_regressions,
        "category_regressions": category_regressions,
        "fallback_cases": fallback_cases,
        "fallback_failures": fallback_failures,
        "mechanics_gate_passed": mechanics_passed,
        "offline_gate_passed": bool(mechanics_passed and human_labels),
        "human_gate_status": "passed" if mechanics_passed and human_labels else "pending",
        "content_hidden": True,
        "identifiers_hidden": True,
    }
