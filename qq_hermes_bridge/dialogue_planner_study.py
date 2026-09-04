"""Strict aggregate-only evaluator for the frozen Phase-2 invented challenge."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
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
_ANNOTATOR_IDS = ("annotator-a", "annotator-b")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
CLI_SCHEMA = "dialogue-planner-human-study-cli-v1"
_STUDY_ERROR_CODES = frozenset({
    "study:assignment",
    "study:case",
    "study:case_id",
    "study:cases",
    "study:category",
    "study:category_count",
    "study:current",
    "study:gold",
    "study:hash",
    "study:high_risk",
    "study:human_protocol",
    "study:invalid_arguments",
    "study:label_source",
    "study:output",
    "study:path",
    "study:plan",
    "study:read",
    "study:recent",
    "study:reply_context",
    "study:reply_to_bot",
    "study:root",
    "study:route",
    "study:schema",
    "study:turn",
})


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


def _sha256(value: object, code: str = "study:hash") -> str:
    if type(value) is not str or _SHA256_RE.fullmatch(value) is None:
        raise _error(code)
    return value


def _annotation_packet_hashes(value: object) -> dict[str, str]:
    if type(value) is not dict or set(value) != set(_ANNOTATOR_IDS):
        raise _error("study:human_protocol")
    result = {
        assignment_id: _sha256(value[assignment_id], "study:human_protocol")
        for assignment_id in _ANNOTATOR_IDS
    }
    if len(set(result.values())) != len(result):
        raise _error("study:human_protocol")
    return result


def _annotation_packet_paths(value: object) -> dict[str, Path]:
    if type(value) is not dict or set(value) != set(_ANNOTATOR_IDS):
        raise _error("study:human_protocol")
    result: dict[str, Path] = {}
    for assignment_id in _ANNOTATOR_IDS:
        path = value[assignment_id]
        if not isinstance(path, Path):
            raise _error("study:human_protocol")
        result[assignment_id] = path
    return result


def challenge_sha256(path: Path) -> str:
    if not isinstance(path, Path):
        raise _error("study:path")
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except (OSError, ValueError):
        raise _error("study:read") from None


def _load_json(path: Path) -> dict[str, object]:
    if not isinstance(path, Path):
        raise _error("study:path")
    try:
        value = json.loads(path.read_bytes())
    except (OSError, ValueError, json.JSONDecodeError):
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
        visible = _visible_case(case)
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


def _visible_case(case: dict[str, object]) -> dict[str, object]:
    try:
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
    except KeyError:
        raise _error("study:case") from None
    if "reply_context" in case:
        visible["reply_context"] = case["reply_context"]
    if "reply_to_bot" in case:
        visible["reply_to_bot"] = case["reply_to_bot"]
    return visible


def _completed_annotation_packets(
    challenge_path: Path,
    assignments_path: Path,
    annotation_packet_paths: object,
    expected_annotation_packet_sha256s: object,
) -> tuple[dict[str, dict[str, dict[str, object]]], dict[str, str]]:
    packet_paths = _annotation_packet_paths(annotation_packet_paths)
    packet_hashes = _annotation_packet_hashes(
        expected_annotation_packet_sha256s
    )
    labels_by_annotator: dict[str, dict[str, dict[str, object]]] = {}
    for assignment_id in _ANNOTATOR_IDS:
        path = packet_paths[assignment_id]
        if challenge_sha256(path) != packet_hashes[assignment_id]:
            raise _error("study:hash")
        actual = _load_json(path)
        expected = build_annotation_packet(
            challenge_path,
            assignments_path,
            assignment_id,
        )
        if set(actual) != set(expected):
            raise _error("study:human_protocol")
        for key in expected:
            if key != "cases" and actual[key] != expected[key]:
                raise _error("study:human_protocol")
        actual_cases = actual.get("cases")
        expected_cases = expected["cases"]
        if (
            type(actual_cases) is not list
            or type(expected_cases) is not list
            or len(actual_cases) != len(expected_cases)
        ):
            raise _error("study:human_protocol")
        packet_labels: dict[str, dict[str, object]] = {}
        for actual_case, expected_case in zip(actual_cases, expected_cases):
            if (
                type(actual_case) is not dict
                or type(expected_case) is not dict
                or set(actual_case) != set(expected_case)
            ):
                raise _error("study:human_protocol")
            for key in expected_case:
                if key != "labels" and actual_case[key] != expected_case[key]:
                    raise _error("study:human_protocol")
            case_id = _text(
                actual_case.get("case_id"),
                maximum=48,
                code="study:human_protocol",
            )
            if case_id in packet_labels:
                raise _error("study:human_protocol")
            packet_labels[case_id] = _gold(actual_case.get("labels"))
        if len(packet_labels) != MIN_TOTAL_CASES:
            raise _error("study:human_protocol")
        labels_by_annotator[assignment_id] = packet_labels
    return labels_by_annotator, packet_hashes


def build_adjudication_template(
    challenge_path: Path,
    assignments_path: Path,
    annotation_packet_paths: object,
    *,
    expected_annotation_packet_sha256s: object,
) -> dict[str, object]:
    if challenge_sha256(challenge_path) != FROZEN_CHALLENGE_SHA256:
        raise _error("study:hash")
    if challenge_sha256(assignments_path) != FROZEN_ASSIGNMENTS_SHA256:
        raise _error("study:hash")
    labels_by_annotator, packet_hashes = _completed_annotation_packets(
        challenge_path,
        assignments_path,
        annotation_packet_paths,
        expected_annotation_packet_sha256s,
    )
    challenge = _load_json(challenge_path)
    cases = challenge.get("cases")
    if type(cases) is not list or len(cases) != MIN_TOTAL_CASES:
        raise _error("study:cases")
    adjudication_cases: list[dict[str, object]] = []
    case_ids: set[str] = set()
    for case in cases:
        if type(case) is not dict:
            raise _error("study:case")
        case_id = _text(case.get("case_id"), maximum=48, code="study:case_id")
        if case_id in case_ids:
            raise _error("study:case_id")
        case_ids.add(case_id)
        try:
            annotations = {
                assignment_id: labels_by_annotator[assignment_id][case_id]
                for assignment_id in _ANNOTATOR_IDS
            }
        except KeyError:
            raise _error("study:human_protocol") from None
        adjudication_case = _visible_case(case)
        adjudication_case["annotations"] = annotations
        adjudication_case["gold"] = {
            field: None for field in CRITICAL_FIELDS
        }
        adjudication_cases.append(adjudication_case)
    return {
        "schema_version": SCHEMA_VERSION,
        "label_source": HUMAN_LABEL_SOURCE,
        "source_challenge_sha256": FROZEN_CHALLENGE_SHA256,
        "source_assignments_sha256": FROZEN_ASSIGNMENTS_SHA256,
        "annotation_packet_sha256s": packet_hashes,
        "predictions_hidden": True,
        "independent_annotation_attested": False,
        "adjudication_attested": False,
        "cases": adjudication_cases,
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
    expected_sha256: str = FROZEN_CHALLENGE_SHA256,
) -> dict[str, object]:
    root = _load_json(path)
    if root.get("schema_version") != SCHEMA_VERSION:
        raise _error("study:schema")
    fixture_hash = challenge_sha256(path)
    if fixture_hash != _sha256(expected_sha256):
        raise _error("study:hash")
    label_source = root.get("label_source")
    if label_source != DEVELOPMENT_LABEL_SOURCE:
        raise _error("study:label_source")
    return _evaluate_root(
        root,
        fixture_hash=fixture_hash,
        label_source=DEVELOPMENT_LABEL_SOURCE,
    )


def _evaluate_root(
    root: dict[str, object],
    *,
    fixture_hash: str,
    label_source: str,
) -> dict[str, object]:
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


def evaluate_human_adjudication(
    challenge_path: Path,
    assignments_path: Path,
    annotation_packet_paths: object,
    adjudication_path: Path,
    *,
    expected_annotation_packet_sha256s: object,
    expected_adjudication_sha256: str,
) -> dict[str, object]:
    if challenge_sha256(challenge_path) != FROZEN_CHALLENGE_SHA256:
        raise _error("study:hash")
    if challenge_sha256(assignments_path) != FROZEN_ASSIGNMENTS_SHA256:
        raise _error("study:hash")
    adjudication_hash = challenge_sha256(adjudication_path)
    if adjudication_hash != _sha256(expected_adjudication_sha256):
        raise _error("study:hash")
    challenge = _load_json(challenge_path)
    if (
        challenge.get("schema_version") != SCHEMA_VERSION
        or challenge.get("label_source") != DEVELOPMENT_LABEL_SOURCE
    ):
        raise _error("study:schema")
    source_cases = challenge.get("cases")
    if type(source_cases) is not list or len(source_cases) != MIN_TOTAL_CASES:
        raise _error("study:cases")

    adjudication = _load_json(adjudication_path)
    template = build_adjudication_template(
        challenge_path,
        assignments_path,
        annotation_packet_paths,
        expected_annotation_packet_sha256s=(
            expected_annotation_packet_sha256s
        ),
    )
    if (
        set(adjudication) != set(template)
        or adjudication.get("independent_annotation_attested") is not True
        or adjudication.get("adjudication_attested") is not True
    ):
        raise _error("study:human_protocol")
    for key in template:
        if key not in {
            "cases",
            "independent_annotation_attested",
            "adjudication_attested",
        } and adjudication[key] != template[key]:
            raise _error("study:human_protocol")
    rows = adjudication.get("cases")
    template_rows = template["cases"]
    if (
        type(rows) is not list
        or type(template_rows) is not list
        or len(rows) != len(template_rows)
    ):
        raise _error("study:human_protocol")
    human_gold: dict[str, dict[str, object]] = {}
    disagreement_counts = Counter({field: 0 for field in CRITICAL_FIELDS})
    disagreement_cases = 0
    for row, template_row in zip(rows, template_rows):
        if (
            type(row) is not dict
            or type(template_row) is not dict
            or set(row) != set(template_row)
        ):
            raise _error("study:human_protocol")
        for key in template_row:
            if key != "gold" and row[key] != template_row[key]:
                raise _error("study:human_protocol")
        case_id = _text(
            row.get("case_id"),
            maximum=48,
            code="study:human_protocol",
        )
        if case_id in human_gold:
            raise _error("study:human_protocol")
        human_gold[case_id] = _gold(row.get("gold"))
        annotations = template_row.get("annotations")
        if type(annotations) is not dict or set(annotations) != set(_ANNOTATOR_IDS):
            raise _error("study:human_protocol")
        case_disagreed = False
        for field in CRITICAL_FIELDS:
            if (
                annotations["annotator-a"][field]
                != annotations["annotator-b"][field]
            ):
                disagreement_counts[field] += 1
                case_disagreed = True
        if case_disagreed:
            disagreement_cases += 1

    merged_cases: list[dict[str, object]] = []
    source_ids: set[str] = set()
    for raw in source_cases:
        if type(raw) is not dict:
            raise _error("study:case")
        case_id = _text(raw.get("case_id"), maximum=48, code="study:case_id")
        if case_id in source_ids:
            raise _error("study:case_id")
        source_ids.add(case_id)
        if case_id not in human_gold:
            raise _error("study:human_protocol")
        merged = _visible_case(raw)
        merged["gold"] = human_gold[case_id]
        merged_cases.append(merged)
    if set(human_gold) != source_ids:
        raise _error("study:human_protocol")

    result = _evaluate_root(
        {"cases": merged_cases},
        fixture_hash=adjudication_hash,
        label_source=HUMAN_LABEL_SOURCE,
    )
    result.update({
        "source_challenge_sha256": FROZEN_CHALLENGE_SHA256,
        "source_assignments_sha256": FROZEN_ASSIGNMENTS_SHA256,
        "annotation_packet_hashes_distinct": True,
        "annotator_disagreements": {
            field: disagreement_counts[field]
            for field in CRITICAL_FIELDS
        },
        "annotator_disagreement_cases": disagreement_cases,
        "human_process_attested": True,
    })
    return result


def _canonical_json_bytes(value: object) -> bytes:
    return (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    ).encode("utf-8")


def _write_new_json(path: Path, value: object) -> str:
    if not isinstance(path, Path):
        raise _error("study:path")
    payload = _canonical_json_bytes(value)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor: int | None = None
    created = False
    try:
        descriptor = os.open(path, flags, 0o600)
        created = True
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError
            view = view[written:]
        os.fsync(descriptor)
    except (OSError, ValueError):
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass
            descriptor = None
        if created:
            try:
                path.unlink()
            except OSError:
                pass
        raise _error("study:output") from None
    finally:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass
    return hashlib.sha256(payload).hexdigest()


def _cli_result(value: dict[str, object]) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _cli_error(code: str) -> str:
    safe = code if code in _STUDY_ERROR_CODES else "study:invalid_arguments"
    return _cli_result({
        "schema": CLI_SCHEMA,
        "status": "error",
        "error": safe,
        "content_hidden": True,
        "identifiers_hidden": True,
    })


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if any(type(item) is not str for item in arguments):
        print(_cli_error("study:invalid_arguments"))
        return 2
    try:
        operation = arguments[0] if arguments else ""
        if operation == "packet" and len(arguments) == 5:
            assignment_id = arguments[3]
            packet = build_annotation_packet(
                Path(arguments[1]),
                Path(arguments[2]),
                assignment_id,
            )
            digest = _write_new_json(Path(arguments[4]), packet)
            print(_cli_result({
                "schema": CLI_SCHEMA,
                "status": "packet_written",
                "assignment_id": assignment_id,
                "sha256": digest,
                "content_hidden": True,
                "identifiers_hidden": True,
            }))
            return 0
        if operation == "adjudication" and len(arguments) == 8:
            packet_paths = {
                "annotator-a": Path(arguments[3]),
                "annotator-b": Path(arguments[5]),
            }
            packet_hashes = {
                "annotator-a": arguments[4],
                "annotator-b": arguments[6],
            }
            template = build_adjudication_template(
                Path(arguments[1]),
                Path(arguments[2]),
                packet_paths,
                expected_annotation_packet_sha256s=packet_hashes,
            )
            digest = _write_new_json(Path(arguments[7]), template)
            print(_cli_result({
                "schema": CLI_SCHEMA,
                "status": "adjudication_written",
                "sha256": digest,
                "content_hidden": True,
                "identifiers_hidden": True,
            }))
            return 0
        if operation == "evaluate" and len(arguments) == 9:
            result = evaluate_human_adjudication(
                Path(arguments[1]),
                Path(arguments[2]),
                {
                    "annotator-a": Path(arguments[3]),
                    "annotator-b": Path(arguments[5]),
                },
                Path(arguments[7]),
                expected_annotation_packet_sha256s={
                    "annotator-a": arguments[4],
                    "annotator-b": arguments[6],
                },
                expected_adjudication_sha256=arguments[8],
            )
            print(_cli_result(result))
            return 0 if result["offline_gate_passed"] is True else 1
    except DialoguePlannerStudyError as exc:
        print(_cli_error(str(exc)))
        return 2
    except Exception:
        print(_cli_error("study:invalid_arguments"))
        return 2
    print(_cli_error("study:invalid_arguments"))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
