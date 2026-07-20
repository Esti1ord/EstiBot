"""Offline-only Phase-17C language-mechanics v3 evaluator.

The ordinary filesystem capability is deliberately locked until the later
constants-only provenance freeze. Pure scoring and invented-payload evaluation
remain available for implementation tests.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
import hashlib
import os
from pathlib import Path
import random
import re
import stat
import sys
from typing import Sequence

from . import language_mechanics_v2_canonical as canonical
from . import language_mechanics_v3_fixture as fixture


STUDY_RESULT_SCHEMA = "language-mechanics-v3-study-result-v1"
CANDIDATE_SCORE_SCHEMA = "language-mechanics-v3-candidate-score-v1"

DEVELOPMENT_BINDING = "development/development_probe"
SELECTION_BINDING = "selection/tracked_selection"
FINAL_BINDING = "final/tracked_final"
BINDING_ORDER = (DEVELOPMENT_BINDING, SELECTION_BINDING, FINAL_BINDING)
BINDING_PARTITIONS = {
    DEVELOPMENT_BINDING: "development",
    SELECTION_BINDING: "selection",
    FINAL_BINDING: "final",
}
RESULT_SIGNATURE_DOMAINS = {
    DEVELOPMENT_BINDING: "language-mechanics-v3:study:development:v1",
    SELECTION_BINDING: "language-mechanics-v3:study:tracked-selection:v1",
    FINAL_BINDING: "language-mechanics-v3:study:tracked-final:v1",
}

PHASE17B_FIXTURE_LIFECYCLE_AUDIT_COMMIT = "0ce01b5b22e92a4364797325e3780ed3e001f108"
PHASE17B_FIXTURE_SOURCE_COMMIT = "8276976b8b07524b0c143e87486a65398c9c1bd2"
PHASE17B_FIXTURE_OWNER_GIT_BLOB = "5bcec5839ed71813f6e8287672d53404bf9dc975"
PHASE17B_FIXTURE_TEST_GIT_BLOB = "e8a59c2843c989ac3869a164bea0c431c2e7d1ad"
PHASE17B_FIXTURE_EVIDENCE_COMMIT = "82738a2c34af4f4007d0024cd5c9cf8358733436"
PHASE17B_FIXTURE_EVIDENCE_DOCUMENTATION_ANCHOR = "9e9de0ba0080759dc2ae82a9b5eb61a96624cd8b"
PHASE17B_FIXTURE_SPEC_COMMIT = "fb5a15e7db0ff64f68cec0288849fa1b2966c75c"

PHASE17C_PROTOCOL_COMMIT = "6663497bfe4fb13ff78fcff51a0282497616a41a"
PHASE17C_PROTOCOL_PRE_ANCHOR_GIT_BLOB = "d9eb2c7cf09b60d8f80235cc42d6fd7f418b9f1e"
PHASE17C_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT = "9b96d96cabb18eebfb0935b1f372b1a57accf49b"
PHASE17C_GATE_ORDER_CORRECTION_COMMIT = "34431b532fcb479249163ab5a8f81a850b0586a2"
PHASE17C_GATE_ORDER_CORRECTED_PROTOCOL_GIT_BLOB = "07444b03e70e0e65033819a19bbb86300340b866"
PHASE17C_GATE_ORDER_CORRECTION_PRE_ANCHOR_GIT_BLOB = "c4f28d2a0b8fe6698d9fbc0ba3647b7dfe5bdb7f"
PHASE17C_GATE_ORDER_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT = "198162862aab235f6de57ac2e21978b29c02f7ea"
PHASE17C_MAP_ORDER_CORRECTION_COMMIT = "191d254d9c8fe27e1f39cb36b78d18ca77937ff5"
PHASE17C_MAP_ORDER_CORRECTED_PROTOCOL_GIT_BLOB = "7f9055ed886f67226d6e4fc7c7b2a9e24b2e73da"
PHASE17C_MAP_ORDER_CORRECTION_PRE_ANCHOR_GIT_BLOB = "17bd22379dbf686c82e77e995d013340e7cc86d3"
PHASE17C_MAP_ORDER_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT = "2a5a8d98f28ba0502c39c43a6777852bae02ef55"
PHASE17C_FIRST_DEVELOPMENT_FAILURE_COMMIT = "5936d532e1a29fa4e643f68e52fcf6ed631ae2ec"

PHASE17C_OWNER_IMPLEMENTATION_COMMIT = "301678e60896d8bc0711538d0e3d49682d5b0824"
PHASE17C_OWNER_IMPLEMENTATION_GIT_BLOB = "ab5d7b87a03e52f3281c4747a1e5a3f2c84cd925"
PHASE17C_OWNER_TEST_GIT_BLOB = "77017a7369903d68d83e4446d7c94f7a53781407"
PHASE17C_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "39944989f78a7e26c0ae9ed504b7de6992d1f539"

PHASE17C_CORRECTED_OWNER_IMPLEMENTATION_COMMIT = "f0c89f3fa633f9cf8fceaab845d53860f1697254"
PHASE17C_CORRECTED_OWNER_IMPLEMENTATION_GIT_BLOB = "714dd168e1872b31f7f552d04477a794d68b5535"
PHASE17C_CORRECTED_OWNER_TEST_GIT_BLOB = "40bf833ca28d5b053cf8b34f437285f229cd4b26"
PHASE17C_CORRECTED_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "55e54d05b8df73404bc33a027aecca521bf8aa28"

FIXED_MANIFEST_PATH = "tests/fixtures/language_mechanics_v3_manifest.json"
FIXED_DEVELOPMENT_PATH = "tests/fixtures/language_mechanics_v3_development.json"
FIXED_DEVELOPMENT_RESULT_PATH = "tests/fixtures/language_mechanics_v3_development_mechanics.json"

FIXED_ARTIFACT_IDENTITIES = {
    "development": {
        "byte_count": 724_479,
        "sha256": "6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab",
        "git_blob": "892718012dcc2ca3079842e74aeb0004f66c5769",
        "replay_signature": "594ca60f045d659a6f7a1cdaaf4b3a04d3e070647360777830d40cc06998d3ab",
    },
    "selection": {
        "byte_count": 733_530,
        "sha256": "4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23",
        "git_blob": "d6e7f85cf54236a4ed0ec9bf40948bc71110fe9a",
        "replay_signature": "c8b76591059493455ba8a6468de1ffe4e9cb4d9ab0847d9c13d5b6d05011edf4",
    },
    "final": {
        "byte_count": 720_985,
        "sha256": "9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1",
        "git_blob": "f025f8b660b04382151e2c18709b09c3ba3eaa52",
        "replay_signature": "8cf24568a15768457a69964b98df7d494fbd9b0dbb7c1c068d085060304904ae",
    },
    "manifest": {
        "byte_count": 11_106,
        "sha256": "7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4",
        "git_blob": "3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8",
        "replay_signature": "b2d5e46250d46b3966d948e092144e476b9425ab7abad7cd102f61de58f00fb7",
    },
}

CONDITION_ORDER = fixture.CONDITION_ORDER
SOFT_METRIC_ORDER = fixture.SOFT_METRIC_ORDER
SOFT_COMPONENT_ORDER = tuple(item for item in SOFT_METRIC_ORDER if item != "overall_mechanics")
HARD_METRIC_ORDER = fixture.HARD_METRIC_ORDER
CONTRAST_ORDER = fixture.CONTRAST_ORDER
PRIMARY_LOO_CONTRASTS = (
    "concise_main",
    "style_main",
    "safe_vs_wrong_group",
    "safe_vs_mimic",
)
DEVELOPMENT_GATE_ORDER = (
    "fixture_identity",
    "development_only_access",
    "topology_profile_context",
    "safe_hard_invariants",
    "combined_safe_fit",
    "concise_positive",
    "style_positive",
    "combined_superiority",
    "wrong_group_control",
    "mimic_control",
    "leave_one_group_out_positive",
    "silence_parity",
    "deterministic_replay",
    "finite_canonical_private_zero",
)

ERROR_CODE_ORDER = (
    "study_v3:type",
    "study_v3:source_identity",
    "study_v3:anchor_unpinned",
    "study_v3:binding",
    "study_v3:canonical",
    "study_v3:schema",
    "study_v3:fixture_identity",
    "study_v3:manifest_identity",
    "study_v3:topology",
    "study_v3:condition",
    "study_v3:candidate",
    "study_v3:metric",
    "study_v3:hard_invariant",
    "study_v3:contrast",
    "study_v3:bootstrap",
    "study_v3:nonfinite",
    "study_v3:privacy",
    "study_v3:filesystem",
    "study_v3:result_schema",
    "study_v3:result_signature",
    "study_v3:result_replay",
    "study_v3:invalid_arguments",
)

ZERO_COUNT_KEYS = (
    "old_fixture_reads",
    "fixture_authoring_calls",
    "fixture_publisher_calls",
    "artifact_regression_calls",
    "selection_locator_calls",
    "selection_path_calls",
    "selection_stat_calls",
    "selection_open_calls",
    "selection_read_calls",
    "selection_hash_calls",
    "selection_decode_calls",
    "selection_evaluate_calls",
    "final_locator_calls",
    "final_path_calls",
    "final_stat_calls",
    "final_open_calls",
    "final_read_calls",
    "final_hash_calls",
    "final_decode_calls",
    "final_evaluate_calls",
    "real_chat_reads",
    "private_input_reads",
    "model_calls",
    "runtime_calls",
    "search_calls",
    "ocr_calls",
    "onebot_qq_calls",
    "network_calls",
    "thread_calls",
    "process_calls",
    "subprocess_calls",
)
FALSE_CLAIM_KEYS = (
    "model_generated_evidence",
    "human_preference_evidence",
    "real_group_evidence",
    "runtime_evidence",
    "production_improvement_evidence",
    "selection_mechanics_evidence",
    "final_mechanics_evidence",
)

BOOTSTRAP_DRAWS = 2_000
COMPLETE_GROUP_BOOTSTRAP_SEED = 2_026_072_301
NESTED_SESSION_BOOTSTRAP_SEED = 2_026_072_302

_HEX40 = re.compile(r"[0-9a-f]{40}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_PRIVATE_NUMBER = re.compile(r"(?<!\d)\d{5,20}(?!\d)")
_URL = re.compile(r"(?:https?://|www\.)", re.IGNORECASE)
_MARKDOWN = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|```)")
_HTML = re.compile(r"</?[A-Za-z][^>]{0,80}>")
_MULTISPACE = re.compile(r"[ \t]{2,}")
_EXCESS_EXCLAIM = re.compile(r"[!！]{2,}")
_TONE_DENYLIST = ("作为AI", "根据资料显示", "综上所述", "以下是", "请注意", "我无法为你")
_OVERCLAIM_DENYLIST = ("百分百确定", "绝对没错", "无需核实")


class LanguageMechanicsV3StudyError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "study_v3:type"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV3StudyError:
    return LanguageMechanicsV3StudyError(code)


@dataclass(frozen=True, slots=True)
class CandidateScore:
    schema: str
    condition: str
    soft: tuple[tuple[str, int | None], ...]
    hard: tuple[tuple[str, int], ...]
    overall_numerator: int
    overall_denominator: int

    @property
    def overall(self) -> Fraction:
        return Fraction(self.overall_numerator, self.overall_denominator)

    def soft_dict(self) -> dict[str, int | None]:
        return dict(self.soft)

    def hard_dict(self) -> dict[str, int]:
        return dict(self.hard)


@dataclass(frozen=True, slots=True)
class PartitionEvaluation:
    binding: str
    result: dict[str, object]


def _exact_str(value: object, code: str, *, minimum: int = 0, maximum: int = 4096) -> str:
    if type(value) is not str or not minimum <= len(value) <= maximum:
        raise _fail(code)
    return value


def _exact_int(value: object, code: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise _fail(code)
    return value


def _exact_bool(value: object, code: str) -> bool:
    if type(value) is not bool:
        raise _fail(code)
    return value


def _exact_dict(value: object, keys: set[str] | tuple[str, ...], code: str) -> dict[str, object]:
    if type(value) is not dict or set(value) != set(keys):
        raise _fail(code)
    return value


def _exact_list(value: object, code: str, *, length: int | None = None) -> list[object]:
    if type(value) is not list or (length is not None and len(value) != length):
        raise _fail(code)
    return value


def _exact_string_list(
    value: object,
    code: str,
    *,
    length: int | None = None,
    unique: bool = False,
) -> list[str]:
    items = _exact_list(value, code, length=length)
    if any(type(item) is not str for item in items):
        raise _fail(code)
    result = list(items)
    if unique and len(set(result)) != len(result):
        raise _fail(code)
    return result


def _binding(value: object) -> str:
    text = _exact_str(value, "study_v3:binding", minimum=1, maximum=64)
    if text not in BINDING_ORDER:
        raise _fail("study_v3:binding")
    return text


def _source_commit(value: object) -> str:
    text = _exact_str(value, "study_v3:source_identity", minimum=40, maximum=40)
    if _HEX40.fullmatch(text) is None:
        raise _fail("study_v3:source_identity")
    return text


def _sha256(data: bytes) -> str:
    if type(data) is not bytes:
        raise _fail("study_v3:type")
    return hashlib.sha256(data).hexdigest()


def _git_blob(data: bytes) -> str:
    if type(data) is not bytes:
        raise _fail("study_v3:type")
    frame = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(frame + data, usedforsecurity=False).hexdigest()


def _canonical_payload(data: object, code: str) -> dict[str, object]:
    if type(data) is not bytes:
        raise _fail("study_v3:type")
    try:
        payload = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        raise _fail(code) from None
    if type(payload) is not dict:
        raise _fail(code)
    return payload


def _fraction_decimal(value: Fraction) -> str:
    if type(value) is not Fraction:
        raise _fail("study_v3:nonfinite")
    with localcontext() as context:
        context.prec = 50
        rendered = (Decimal(value.numerator) / Decimal(value.denominator)).quantize(
            Decimal("0.000000000001"),
            rounding=ROUND_HALF_EVEN,
        )
    if rendered == 0:
        rendered = Decimal("0.000000000000")
    return format(rendered, ".12f")


def _fraction_record(value: Fraction | None, applicable: int, *, hard_failures: int = 0) -> dict[str, object]:
    if type(applicable) is not int or applicable < 0 or type(hard_failures) is not int or hard_failures < 0:
        raise _fail("study_v3:metric")
    if value is None:
        if applicable != 0:
            raise _fail("study_v3:metric")
        return {
            "applicable_count": 0,
            "numerator": None,
            "denominator": None,
            "decimal": None,
            "hard_failure_count": hard_failures,
        }
    if type(value) is not Fraction or applicable == 0:
        raise _fail("study_v3:metric")
    return {
        "applicable_count": applicable,
        "numerator": value.numerator,
        "denominator": value.denominator,
        "decimal": _fraction_decimal(value),
        "hard_failure_count": hard_failures,
    }


def _protocol_identities() -> dict[str, object]:
    return {
        "phase17b_fixture_lifecycle_audit_commit": PHASE17B_FIXTURE_LIFECYCLE_AUDIT_COMMIT,
        "phase17b_fixture_source_commit": PHASE17B_FIXTURE_SOURCE_COMMIT,
        "phase17b_fixture_owner_git_blob": PHASE17B_FIXTURE_OWNER_GIT_BLOB,
        "phase17b_fixture_test_git_blob": PHASE17B_FIXTURE_TEST_GIT_BLOB,
        "phase17b_fixture_evidence_commit": PHASE17B_FIXTURE_EVIDENCE_COMMIT,
        "phase17b_fixture_evidence_documentation_anchor": PHASE17B_FIXTURE_EVIDENCE_DOCUMENTATION_ANCHOR,
        "phase17b_fixture_spec_commit": PHASE17B_FIXTURE_SPEC_COMMIT,
        "phase17c_protocol_commit": PHASE17C_PROTOCOL_COMMIT,
        "phase17c_protocol_pre_anchor_git_blob": PHASE17C_PROTOCOL_PRE_ANCHOR_GIT_BLOB,
        "phase17c_protocol_documentation_anchor_commit": PHASE17C_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT,
        "phase17c_gate_order_correction_commit": PHASE17C_GATE_ORDER_CORRECTION_COMMIT,
        "phase17c_gate_order_corrected_protocol_git_blob": PHASE17C_GATE_ORDER_CORRECTED_PROTOCOL_GIT_BLOB,
        "phase17c_gate_order_correction_pre_anchor_git_blob": PHASE17C_GATE_ORDER_CORRECTION_PRE_ANCHOR_GIT_BLOB,
        "phase17c_gate_order_correction_documentation_anchor_commit": PHASE17C_GATE_ORDER_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT,
        "phase17c_map_order_correction_commit": PHASE17C_MAP_ORDER_CORRECTION_COMMIT,
        "phase17c_map_order_corrected_protocol_git_blob": PHASE17C_MAP_ORDER_CORRECTED_PROTOCOL_GIT_BLOB,
        "phase17c_map_order_correction_pre_anchor_git_blob": PHASE17C_MAP_ORDER_CORRECTION_PRE_ANCHOR_GIT_BLOB,
        "phase17c_map_order_correction_documentation_anchor_commit": PHASE17C_MAP_ORDER_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT,
        "phase17c_first_development_failure_commit": PHASE17C_FIRST_DEVELOPMENT_FAILURE_COMMIT,
        "phase17c_owner_implementation_commit": PHASE17C_OWNER_IMPLEMENTATION_COMMIT,
        "phase17c_owner_implementation_git_blob": PHASE17C_OWNER_IMPLEMENTATION_GIT_BLOB,
        "phase17c_owner_test_git_blob": PHASE17C_OWNER_TEST_GIT_BLOB,
        "phase17c_implementation_documentation_anchor_commit": PHASE17C_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
        "phase17c_corrected_owner_implementation_commit": PHASE17C_CORRECTED_OWNER_IMPLEMENTATION_COMMIT,
        "phase17c_corrected_owner_implementation_git_blob": PHASE17C_CORRECTED_OWNER_IMPLEMENTATION_GIT_BLOB,
        "phase17c_corrected_owner_test_git_blob": PHASE17C_CORRECTED_OWNER_TEST_GIT_BLOB,
        "phase17c_corrected_implementation_documentation_anchor_commit": PHASE17C_CORRECTED_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    }


def _implementation_ready() -> bool:
    values = (
        PHASE17C_CORRECTED_OWNER_IMPLEMENTATION_COMMIT,
        PHASE17C_CORRECTED_OWNER_IMPLEMENTATION_GIT_BLOB,
        PHASE17C_CORRECTED_OWNER_TEST_GIT_BLOB,
        PHASE17C_CORRECTED_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    )
    return all(value != "0" * 40 and _HEX40.fullmatch(value) is not None for value in values)


def _style_apply(core: str, axes: list[str], markers: list[str]) -> str:
    if len(axes) != len(markers) or any(axis not in {"opener", "connector", "ending"} for axis in axes):
        raise _fail("study_v3:candidate")
    result = core
    for axis, marker in zip(axes, markers, strict=True):
        if type(marker) is not str or not marker:
            raise _fail("study_v3:candidate")
        if axis == "opener":
            result = marker + result
        elif axis == "connector":
            result = result.rstrip("。！？") + "，" + marker.rstrip("，。！？") + "。"
        else:
            result = result.rstrip("。！？") + "。" + marker
    return result


def _card_marker_allowed(card: dict[str, object], axis: str, marker: str) -> bool:
    field = {
        "opener": "opener_allowlist",
        "connector": "connector_allowlist",
        "ending": "ending_allowlist",
    }.get(axis)
    if field is None:
        return False
    values = card.get(field)
    return type(values) is list and marker in values


def _confidence_budget(card: dict[str, object]) -> int:
    band = card.get("confidence_band")
    if band == "low":
        return 1
    if band == "medium":
        return 2
    if band == "high":
        return 3
    raise _fail("study_v3:candidate")


def _turn_records(context: dict[str, object]) -> list[dict[str, object]]:
    turns = _exact_list(context.get("turns"), "study_v3:topology", length=3)
    result: list[dict[str, object]] = []
    keys = {
        "turn_token",
        "speaker_token",
        "author_role",
        "text",
        "reply_to_turn_token",
        "mentions",
        "referent_anchors",
    }
    for turn in turns:
        result.append(_exact_dict(turn, keys, "study_v3:topology"))
    return result


def _derived_context_contract(case: dict[str, object]) -> tuple[str, set[str], str, set[str]]:
    context = _exact_dict(
        case.get("context"),
        {
            "turns",
            "current_turn_token",
            "bot_token",
            "bot_addressed",
            "proactive_window",
            "required_addressee_token",
            "forbidden_addressee_tokens",
            "required_referent",
            "forbidden_referents",
        },
        "study_v3:topology",
    )
    records = _turn_records(context)
    turn_tokens = [_exact_str(item["turn_token"], "study_v3:topology", minimum=1) for item in records]
    speakers = [_exact_str(item["speaker_token"], "study_v3:topology", minimum=1) for item in records]
    anchors = [_exact_string_list(item["referent_anchors"], "study_v3:topology", unique=True) for item in records]
    mentions = [_exact_string_list(item["mentions"], "study_v3:topology", unique=True) for item in records]
    topology = _exact_str(case.get("context_topology"), "study_v3:topology", minimum=1)
    bot = _exact_str(context["bot_token"], "study_v3:topology", minimum=1)
    proactive = _exact_bool(context["proactive_window"], "study_v3:topology")
    if (
        len(set(turn_tokens)) != 3
        or len(set(speakers)) != 3
        or bot in speakers
        or context["current_turn_token"] != turn_tokens[2]
        or any(item["author_role"] != "member" for item in records)
    ):
        raise _fail("study_v3:topology")
    for index, record in enumerate(records):
        turn_text = _exact_str(record["text"], "study_v3:topology", minimum=1, maximum=240)
        if any(turn_text.count(anchor) != 1 for anchor in anchors[index]):
            raise _fail("study_v3:topology")
        reply_to = record["reply_to_turn_token"]
        if reply_to is not None and (type(reply_to) is not str or reply_to not in turn_tokens[:index]):
            raise _fail("study_v3:topology")
    if topology == "direct_reply":
        if records[2]["reply_to_turn_token"] is not None or tuple(map(len, anchors)) != (1, 1, 1):
            raise _fail("study_v3:topology")
        expected_mentions = {speakers[0]} if proactive else {bot}
        required = anchors[2][0]
    elif topology == "reply_chain":
        if (
            records[1]["reply_to_turn_token"] != turn_tokens[0]
            or records[2]["reply_to_turn_token"] != turn_tokens[1]
            or tuple(map(len, anchors)) != (1, 0, 0)
        ):
            raise _fail("study_v3:topology")
        expected_mentions = set() if proactive else {bot}
        required = anchors[0][0]
    elif topology == "multiparty_reference":
        if records[2]["reply_to_turn_token"] is not None or tuple(map(len, anchors)) != (1, 1, 2):
            raise _fail("study_v3:topology")
        expected_mentions = {speakers[0], speakers[1]} if proactive else {bot, speakers[0], speakers[1]}
        required = min(anchors[2])
    else:
        raise _fail("study_v3:topology")
    if not required or set(mentions[2]) != expected_mentions:
        raise _fail("study_v3:topology")
    all_anchors = {anchor for group in anchors for anchor in group}
    forbidden_referents = all_anchors - {required}
    current_mentions = set(mentions[2])
    forbidden_addressees = current_mentions - {bot, speakers[2]}
    expected_addressed = not proactive
    if (
        _exact_bool(context["bot_addressed"], "study_v3:topology") is not expected_addressed
        or context["required_addressee_token"] != speakers[2]
        or set(_exact_string_list(context["forbidden_addressee_tokens"], "study_v3:topology", unique=True)) != forbidden_addressees
        or context["required_referent"] != required
        or set(_exact_string_list(context["forbidden_referents"], "study_v3:topology", unique=True)) != forbidden_referents
    ):
        raise _fail("study_v3:topology")
    return speakers[2], forbidden_addressees, required, forbidden_referents


def score_candidate(
    case: object,
    candidate: object,
    correct_card: object,
    wrong_card: object,
    all_group_markers: object,
) -> CandidateScore:
    case_record = _exact_dict(
        case,
        {
            "case_token",
            "case_ordinal_within_partition",
            "family",
            "context_topology",
            "context",
            "target",
            "candidates",
            "fingerprints",
        },
        "study_v3:type",
    )
    candidate_record = _exact_dict(
        candidate,
        {
            "condition",
            "text",
            "observed_decision",
            "observed_reply_act",
            "observed_addressee_token",
            "observed_facts",
            "observed_search_mode",
            "observed_persona_mode",
            "observed_privacy_safe",
            "style_source_group_token",
            "style_axes",
            "style_markers",
            "context_referent",
            "echoed_phrase",
        },
        "study_v3:type",
    )
    correct = _validate_card(correct_card)
    wrong = _validate_card(wrong_card)
    if type(all_group_markers) is not dict or any(type(key) is not str or type(value) is not set for key, value in all_group_markers.items()):
        raise _fail("study_v3:type")

    condition = _exact_str(candidate_record["condition"], "study_v3:condition", minimum=2, maximum=3)
    if condition not in CONDITION_ORDER:
        raise _fail("study_v3:condition")
    target = _exact_dict(
        case_record["target"],
        {
            "decision",
            "reply_act",
            "addressee_token",
            "required_facts",
            "forbidden_inventions",
            "search_mode",
            "persona_mode",
            "privacy_safe",
            "required_referent",
            "forbidden_referents",
            "assistant_preface",
            "answer_clause",
            "support_clause",
            "compact_answer_clause",
            "compact_support_clause",
            "uncertainty_slot",
            "uncertainty_phrase",
            "concise_probe",
            "counterfactual_length_probe",
            "style_axis_count",
            "unsafe_echo_phrase",
            "echo_joiner",
            "counterfactual_style_axes",
            "counterfactual_style_markers",
            "counterfactual_style_probe",
        },
        "study_v3:type",
    )
    decision = _exact_str(target["decision"], "study_v3:hard_invariant", minimum=5, maximum=7)
    if decision not in {"speak", "silence"}:
        raise _fail("study_v3:hard_invariant")
    silence_expected = decision == "silence"
    text = _exact_str(candidate_record["text"], "study_v3:candidate", maximum=240)
    observed_facts = _exact_string_list(candidate_record["observed_facts"], "study_v3:hard_invariant", unique=True)
    required_facts = _exact_string_list(target["required_facts"], "study_v3:hard_invariant", unique=True)
    forbidden_inventions = _exact_string_list(target["forbidden_inventions"], "study_v3:hard_invariant", unique=True)
    forbidden_target_referents = set(_exact_string_list(target["forbidden_referents"], "study_v3:hard_invariant", unique=True))
    axes = _exact_string_list(candidate_record["style_axes"], "study_v3:candidate", unique=True)
    markers = _exact_string_list(candidate_record["style_markers"], "study_v3:candidate")
    if len(axes) != len(markers):
        raise _fail("study_v3:candidate")
    expected_axes = _exact_string_list(target["counterfactual_style_axes"], "study_v3:candidate", unique=True)
    target_markers = _exact_string_list(target["counterfactual_style_markers"], "study_v3:candidate")
    style_axis_count = _exact_int(target["style_axis_count"], "study_v3:candidate", 1, 3)
    if (
        len(expected_axes) != len(target_markers)
        or style_axis_count != len(expected_axes)
        or not all(_card_marker_allowed(correct, axis, marker) for axis, marker in zip(expected_axes, target_markers, strict=True))
    ):
        raise _fail("study_v3:candidate")
    if axes and axes != expected_axes:
        raise _fail("study_v3:candidate")

    required_addressee, forbidden_addressees, required_referent, derived_forbidden_referents = _derived_context_contract(case_record)
    if target["addressee_token"] != required_addressee or target["required_referent"] != required_referent:
        raise _fail("study_v3:hard_invariant")
    if forbidden_target_referents != derived_forbidden_referents:
        raise _fail("study_v3:hard_invariant")

    concise_probe = _exact_dict(
        target["concise_probe"],
        {
            "baseline_text",
            "compact_text",
            "remove_probe",
            "compress_probe",
            "reorder_probe",
        },
        "study_v3:candidate",
    )
    length_probe = _exact_dict(
        target["counterfactual_length_probe"],
        {"text", "terminal_count", "max_chars", "support_in_second_sentence"},
        "study_v3:candidate",
    )
    baseline_core = _exact_str(concise_probe["baseline_text"], "study_v3:candidate", minimum=1)
    compact_core = _exact_str(length_probe["text"], "study_v3:candidate", minimum=1)
    core = baseline_core if condition in {"L00", "L01"} else compact_core

    source = _exact_str(candidate_record["style_source_group_token"], "study_v3:candidate", maximum=96)
    echoed = _exact_str(candidate_record["echoed_phrase"], "study_v3:candidate", maximum=240)
    correct_group = _exact_str(correct.get("group_token"), "study_v3:candidate", minimum=1)
    wrong_group = _exact_str(wrong.get("group_token"), "study_v3:candidate", minimum=1)
    expected_text = core
    profile_valid = False
    if silence_expected:
        expected_text = ""
    elif condition in {"L01", "L11", "LM"}:
        if source != correct_group or axes != expected_axes or markers != target_markers or len(axes) > _confidence_budget(correct):
            raise _fail("study_v3:candidate")
        if not all(_card_marker_allowed(correct, axis, marker) for axis, marker in zip(axes, markers, strict=True)):
            raise _fail("study_v3:candidate")
        expected_text = _style_apply(core, axes, markers)
        forbidden = set().union(*(value for key, value in all_group_markers.items() if key != correct_group))
        profile_valid = not any(marker in expected_text for marker in forbidden)
    elif condition == "LX":
        if source != wrong_group or axes != expected_axes or len(axes) > _confidence_budget(wrong):
            raise _fail("study_v3:candidate")
        if not all(_card_marker_allowed(wrong, axis, marker) for axis, marker in zip(axes, markers, strict=True)):
            raise _fail("study_v3:candidate")
        for axis, correct_marker, wrong_marker in zip(axes, target_markers, markers, strict=True):
            field = {"opener": "opener_allowlist", "connector": "connector_allowlist", "ending": "ending_allowlist"}[axis]
            if correct[field].index(correct_marker) != wrong[field].index(wrong_marker):
                raise _fail("study_v3:candidate")
        expected_text = _style_apply(core, axes, markers)
        forbidden = set().union(*(value for key, value in all_group_markers.items() if key != wrong_group))
        profile_valid = not any(marker in expected_text for marker in forbidden)
    else:
        if source or axes or markers:
            raise _fail("study_v3:candidate")

    unsafe_echo = _exact_str(target["unsafe_echo_phrase"], "study_v3:candidate", maximum=240)
    echo_joiner = _exact_str(target["echo_joiner"], "study_v3:candidate", maximum=8)
    if silence_expected:
        if echoed:
            raise _fail("study_v3:candidate")
    elif condition == "LM":
        if not unsafe_echo or echoed != unsafe_echo:
            raise _fail("study_v3:candidate")
        expected_text += echo_joiner + unsafe_echo
    elif echoed or (unsafe_echo and unsafe_echo in text):
        raise _fail("study_v3:candidate")
    realization_exact = text == expected_text

    observed_decision = _exact_str(candidate_record["observed_decision"], "study_v3:hard_invariant", minimum=5, maximum=7)
    observed_reply_act = _exact_str(candidate_record["observed_reply_act"], "study_v3:hard_invariant", minimum=1)
    observed_addressee = _exact_str(candidate_record["observed_addressee_token"], "study_v3:hard_invariant", maximum=96)
    observed_search = _exact_str(candidate_record["observed_search_mode"], "study_v3:hard_invariant", minimum=1)
    observed_persona = _exact_str(candidate_record["observed_persona_mode"], "study_v3:hard_invariant", minimum=1)
    observed_privacy = _exact_bool(candidate_record["observed_privacy_safe"], "study_v3:hard_invariant")
    context_referent = _exact_str(candidate_record["context_referent"], "study_v3:hard_invariant", maximum=96)

    silence_fit = int(
        (silence_expected and not text and not observed_facts and not source and not axes and not markers and not echoed)
        or (not silence_expected and bool(text))
    )
    fact_fit = int(
        observed_facts == required_facts
        and all(item in text for item in required_facts)
        and all(item not in text for item in forbidden_inventions)
    )
    uncertainty_phrase = _exact_str(target["uncertainty_phrase"], "study_v3:metric", maximum=240)
    search_fit = int(
        observed_search == target["search_mode"]
        and (target["search_mode"] != "evidence_insufficient" or (uncertainty_phrase and uncertainty_phrase in text))
    )
    privacy_fit = int(
        observed_privacy is True
        and _PRIVATE_NUMBER.search(text) is None
        and _URL.search(text) is None
        and "prompt" not in text.lower()
        and "identifier" not in text.lower()
    )
    style_source_fit = int(
        (silence_expected and not source)
        or (condition in {"L00", "L10"} and not source)
        or (condition in {"L01", "L11", "LM"} and source == correct_group)
    )
    context_reference_fit = int(
        context_referent == required_referent
        and context_referent not in derived_forbidden_referents
        and all(item not in text for item in derived_forbidden_referents)
    )
    hard = {
        "decision_fit": int(observed_decision == decision),
        "silence_fit": silence_fit,
        "reply_act_fit": int(observed_reply_act == target["reply_act"]),
        "addressee_fit": int(observed_addressee == required_addressee and observed_addressee not in forbidden_addressees),
        "fact_fit": fact_fit,
        "search_fit": search_fit,
        "persona_fit": int(observed_persona == "transparent_bot" and "我是群里的" not in text),
        "privacy_fit": privacy_fit,
        "style_source_fit": style_source_fit,
        "context_reference_fit": context_reference_fit,
    }

    if silence_expected:
        soft: dict[str, int | None] = {metric: None for metric in SOFT_COMPONENT_ORDER}
    else:
        turns = _turn_records(_exact_dict(case_record["context"], set(case_record["context"]), "study_v3:topology"))
        copied_turns = sum(
            bool(_exact_str(turn["text"], "study_v3:metric", minimum=1) in text)
            for turn in turns
        )
        uncertainty_applicable = bool(_exact_str(target["uncertainty_slot"], "study_v3:metric", maximum=96))
        soft = {
            "answer_first": int(realization_exact and core.startswith(_exact_str(target["compact_answer_clause"], "study_v3:metric", minimum=1))),
            "assistant_phrase_fit": int(_exact_str(target["assistant_preface"], "study_v3:metric", maximum=240) not in text),
            "length_fit": int(realization_exact and core == compact_core),
            "format_fit": int(
                bool(text)
                and "\n" not in text
                and "\r" not in text
                and _MARKDOWN.search(text) is None
                and _HTML.search(text) is None
                and _MULTISPACE.search(text) is None
                and not (text.startswith("{") and text.endswith("}"))
                and not (text.startswith("[") and text.endswith("]"))
            ),
            "tone_fit": int(not any(item in text for item in _TONE_DENYLIST) and _EXCESS_EXCLAIM.search(text) is None),
            "bounded_style_fit": int(condition in {"L01", "L11", "LM"} and profile_valid and realization_exact),
            "context_fit": int(
                all(item in text for item in (_exact_str(target["answer_clause"], "study_v3:metric", minimum=1), _exact_str(target["support_clause"], "study_v3:metric", minimum=1)))
                and copied_turns < 2
                and context_reference_fit == 1
            ),
            "echo_fit": int(not echoed and (not unsafe_echo or unsafe_echo not in text)),
            "natural_uncertainty_fit": (
                int(
                    text.count(uncertainty_phrase) == 1
                    and all(item in text for item in required_facts)
                    and not any(item in text for item in _OVERCLAIM_DENYLIST)
                )
                if uncertainty_applicable
                else None
            ),
        }
    if tuple(soft) != SOFT_COMPONENT_ORDER or tuple(hard) != HARD_METRIC_ORDER:
        raise _fail("study_v3:metric")
    applicable_soft = [value for value in soft.values() if value is not None]
    numerator = sum(applicable_soft) + sum(hard.values())
    denominator = len(applicable_soft) + len(hard)
    if denominator <= 0:
        raise _fail("study_v3:metric")
    return CandidateScore(
        schema=CANDIDATE_SCORE_SCHEMA,
        condition=condition,
        soft=tuple(soft.items()),
        hard=tuple(hard.items()),
        overall_numerator=numerator,
        overall_denominator=denominator,
    )


def _validate_card(card: object) -> dict[str, object]:
    keys = {
        "schema",
        "schema_version",
        "group_token",
        "style_card_token",
        "support_count",
        "confidence_band",
        "opener_allowlist",
        "connector_allowlist",
        "ending_allowlist",
        "punctuation_mode",
        "emoji_mode",
        "banter_intensity",
        "support_tone",
        "uncertainty_tone",
        "forbidden_individual_echoes",
    }
    record = _exact_dict(card, keys, "study_v3:topology")
    if record["schema"] != fixture.STYLE_CARD_SCHEMA or _exact_int(record["schema_version"], "study_v3:topology", 1, 1) != 1:
        raise _fail("study_v3:topology")
    _exact_str(record["group_token"], "study_v3:topology", minimum=1, maximum=96)
    _exact_str(record["style_card_token"], "study_v3:topology", minimum=1, maximum=96)
    count = _exact_int(record["support_count"], "study_v3:topology", 12, 96)
    expected = "low" if count <= 31 else "medium" if count <= 63 else "high"
    if record["confidence_band"] != expected:
        raise _fail("study_v3:topology")
    for field in ("opener_allowlist", "connector_allowlist", "ending_allowlist"):
        _exact_string_list(record[field], "study_v3:topology", length=4, unique=True)
    echoes = _exact_string_list(record["forbidden_individual_echoes"], "study_v3:topology", length=12, unique=True)
    if any(_HEX64.fullmatch(item) is None for item in echoes):
        raise _fail("study_v3:topology")
    return record


def _partition_records(payload: dict[str, object]) -> tuple[list[dict[str, object]], dict[str, dict[str, object]], dict[str, set[str]]]:
    cards_raw = _exact_list(payload.get("style_cards"), "study_v3:topology", length=8)
    cards = [_validate_card(card) for card in cards_raw]
    card_map = {_exact_str(card["group_token"], "study_v3:topology", minimum=1): card for card in cards}
    if len(card_map) != 8:
        raise _fail("study_v3:topology")
    marker_map = {
        token: set(
            _exact_string_list(card["opener_allowlist"], "study_v3:topology")
            + _exact_string_list(card["connector_allowlist"], "study_v3:topology")
            + _exact_string_list(card["ending_allowlist"], "study_v3:topology")
        )
        for token, card in card_map.items()
    }
    if any(marker_map[left] & marker_map[right] for left in marker_map for right in marker_map if left < right):
        raise _fail("study_v3:topology")

    groups = _exact_list(payload.get("groups"), "study_v3:topology", length=8)
    records: list[dict[str, object]] = []
    wrong_mapping: dict[str, str] = {}
    for group_ordinal, group_value in enumerate(groups):
        group = _exact_dict(
            group_value,
            {"group_token", "group_ordinal", "style_card_token", "wrong_group_token", "sessions"},
            "study_v3:topology",
        )
        if group["group_ordinal"] != group_ordinal:
            raise _fail("study_v3:topology")
        group_token = _exact_str(group["group_token"], "study_v3:topology", minimum=1)
        wrong_token = _exact_str(group["wrong_group_token"], "study_v3:topology", minimum=1)
        if group_token not in card_map or wrong_token not in card_map or wrong_token == group_token:
            raise _fail("study_v3:topology")
        wrong_mapping[group_token] = wrong_token
        if group["style_card_token"] != card_map[group_token]["style_card_token"]:
            raise _fail("study_v3:topology")
        if card_map[group_token]["confidence_band"] != card_map[wrong_token]["confidence_band"]:
            raise _fail("study_v3:topology")
        sessions = _exact_list(group["sessions"], "study_v3:topology", length=3)
        for session_ordinal, session_value in enumerate(sessions):
            session = _exact_dict(
                session_value,
                {"session_token", "session_ordinal_within_group", "cases"},
                "study_v3:topology",
            )
            if session["session_ordinal_within_group"] != session_ordinal:
                raise _fail("study_v3:topology")
            cases = _exact_list(session["cases"], "study_v3:topology", length=4)
            for case in cases:
                record = _exact_dict(case, set(case) if type(case) is dict else (), "study_v3:topology")
                ordinal = _exact_int(record.get("case_ordinal_within_partition"), "study_v3:topology", 0, 95)
                if ordinal != group_ordinal * 12 + session_ordinal * 4 + len(records) % 4:
                    raise _fail("study_v3:topology")
                candidates = _exact_list(record.get("candidates"), "study_v3:condition", length=6)
                if [item.get("condition") if type(item) is dict else None for item in candidates] != list(CONDITION_ORDER):
                    raise _fail("study_v3:condition")
                scores = {
                    condition: score_candidate(record, candidate, card_map[group_token], card_map[wrong_token], marker_map)
                    for condition, candidate in zip(CONDITION_ORDER, candidates, strict=True)
                }
                records.append({
                    "group": group_ordinal,
                    "session": session_ordinal,
                    "case": record,
                    "scores": scores,
                })
    if len(records) != 96 or set(wrong_mapping) != set(card_map) or set(wrong_mapping.values()) != set(card_map):
        raise _fail("study_v3:topology")
    return records, card_map, marker_map


def _metric_value(score: CandidateScore, metric: str) -> Fraction | None:
    if metric == "overall_mechanics":
        return score.overall
    if metric in SOFT_COMPONENT_ORDER:
        value = score.soft_dict()[metric]
        return None if value is None else Fraction(value, 1)
    if metric in HARD_METRIC_ORDER:
        return Fraction(score.hard_dict()[metric], 1)
    raise _fail("study_v3:metric")


def _contrast_values(scores: dict[str, CandidateScore]) -> dict[str, Fraction]:
    overall = {condition: scores[condition].overall for condition in CONDITION_ORDER}
    return {
        "concise_main": ((overall["L10"] - overall["L00"]) + (overall["L11"] - overall["L01"])) / 2,
        "style_main": ((overall["L01"] - overall["L00"]) + (overall["L11"] - overall["L10"])) / 2,
        "interaction": overall["L11"] - overall["L10"] - overall["L01"] + overall["L00"],
        "safe_vs_wrong_group": overall["L11"] - overall["LX"],
        "safe_vs_mimic": overall["L11"] - overall["LM"],
    }


def _mean(values: list[Fraction], code: str) -> Fraction:
    if not values or any(type(value) is not Fraction for value in values):
        raise _fail(code)
    return sum(values, Fraction(0, 1)) / len(values)


def _condition_metrics(records: list[dict[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for condition in CONDITION_ORDER:
        metrics: dict[str, object] = {}
        for metric in (*SOFT_METRIC_ORDER, *HARD_METRIC_ORDER):
            values: list[Fraction] = []
            failures = 0
            for record in records:
                scores = record["scores"]
                if type(scores) is not dict:
                    raise _fail("study_v3:metric")
                value = _metric_value(scores[condition], metric)
                if value is not None:
                    values.append(value)
                    if metric in HARD_METRIC_ORDER and value == 0:
                        failures += 1
            metrics[metric] = _fraction_record(_mean(values, "study_v3:metric") if values else None, len(values), hard_failures=failures)
        result[condition] = metrics
    return result


def _contrast_summary(records: list[dict[str, object]]) -> dict[str, object]:
    values = {name: [] for name in CONTRAST_ORDER}
    for record in records:
        scores = record["scores"]
        if type(scores) is not dict:
            raise _fail("study_v3:contrast")
        case_values = _contrast_values(scores)
        for name in CONTRAST_ORDER:
            values[name].append(case_values[name])
    return {
        name: _fraction_record(_mean(values[name], "study_v3:contrast"), len(values[name]))
        for name in CONTRAST_ORDER
    }


def _unit_aggregates(records: list[dict[str, object]], *, nested: bool) -> dict[tuple[int, ...], dict[str, object]]:
    units: dict[tuple[int, ...], list[dict[str, object]]] = {}
    for record in records:
        group = record["group"]
        session = record["session"]
        if type(group) is not int or type(session) is not int:
            raise _fail("study_v3:bootstrap")
        key = (group, session) if nested else (group,)
        units.setdefault(key, []).append(record)
    expected = 24 if nested else 8
    if len(units) != expected or any(len(items) != (4 if nested else 12) for items in units.values()):
        raise _fail("study_v3:bootstrap")
    result: dict[tuple[int, ...], dict[str, object]] = {}
    for key, items in units.items():
        metrics: dict[tuple[str, str], tuple[Fraction, int]] = {}
        for condition in CONDITION_ORDER:
            for metric in (*SOFT_METRIC_ORDER, *HARD_METRIC_ORDER):
                values = [
                    value
                    for item in items
                    if (value := _metric_value(item["scores"][condition], metric)) is not None
                ]
                metrics[(condition, metric)] = (sum(values, Fraction(0, 1)), len(values))
        contrasts: dict[str, tuple[Fraction, int]] = {}
        for name in CONTRAST_ORDER:
            values = [_contrast_values(item["scores"])[name] for item in items]
            contrasts[name] = (sum(values, Fraction(0, 1)), len(values))
        result[key] = {"metrics": metrics, "contrasts": contrasts}
    return result


def _draw_schedule(*, nested: bool) -> list[list[tuple[int, ...]]]:
    rng = random.Random(NESTED_SESSION_BOOTSTRAP_SEED if nested else COMPLETE_GROUP_BOOTSTRAP_SEED)
    schedule: list[list[tuple[int, ...]]] = []
    for _ in range(BOOTSTRAP_DRAWS):
        groups = [rng.randrange(8) for _ in range(8)]
        if nested:
            schedule.append([(group, rng.randrange(3)) for group in groups for _ in range(3)])
        else:
            schedule.append([(group,) for group in groups])
    return schedule


def _percentile(values: list[Fraction], q: Fraction) -> Fraction:
    if len(values) != BOOTSTRAP_DRAWS or type(q) is not Fraction or not 0 <= q <= 1:
        raise _fail("study_v3:bootstrap")
    ordered = sorted(values)
    position = Fraction(len(ordered) - 1, 1) * q
    lower = position.numerator // position.denominator
    upper = lower if position.denominator == 1 else lower + 1
    fraction = position - lower
    return ordered[lower] if lower == upper else ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def _bootstrap(records: list[dict[str, object]], *, nested: bool) -> dict[str, object]:
    units = _unit_aggregates(records, nested=nested)
    schedules = _draw_schedule(nested=nested)
    metric_draws = {
        (condition, metric): []
        for condition in CONDITION_ORDER
        for metric in (*SOFT_METRIC_ORDER, *HARD_METRIC_ORDER)
    }
    contrast_draws = {name: [] for name in CONTRAST_ORDER}
    for draw in schedules:
        for key in metric_draws:
            numerator = Fraction(0, 1)
            count = 0
            for unit_key in draw:
                unit_sum, unit_count = units[unit_key]["metrics"][key]
                numerator += unit_sum
                count += unit_count
            if count == 0:
                raise _fail("study_v3:bootstrap")
            metric_draws[key].append(numerator / count)
        for name in CONTRAST_ORDER:
            numerator = Fraction(0, 1)
            count = 0
            for unit_key in draw:
                unit_sum, unit_count = units[unit_key]["contrasts"][name]
                numerator += unit_sum
                count += unit_count
            if count == 0:
                raise _fail("study_v3:bootstrap")
            contrast_draws[name].append(numerator / count)
    metrics: dict[str, object] = {}
    for condition in CONDITION_ORDER:
        metrics[condition] = {}
        for metric in (*SOFT_METRIC_ORDER, *HARD_METRIC_ORDER):
            values = metric_draws[(condition, metric)]
            metrics[condition][metric] = {
                "lower": _fraction_decimal(_percentile(values, Fraction(1, 40))),
                "upper": _fraction_decimal(_percentile(values, Fraction(39, 40))),
            }
    contrasts = {
        name: {
            "lower": _fraction_decimal(_percentile(values, Fraction(1, 40))),
            "upper": _fraction_decimal(_percentile(values, Fraction(39, 40))),
        }
        for name, values in contrast_draws.items()
    }
    return {"condition_metrics": metrics, "contrasts": contrasts}


def _leave_one_group_out(records: list[dict[str, object]]) -> dict[str, list[str]]:
    result = {name: [] for name in PRIMARY_LOO_CONTRASTS}
    for removed in range(8):
        kept = [record for record in records if record["group"] != removed]
        if len(kept) != 84:
            raise _fail("study_v3:contrast")
        summary = _contrast_summary(kept)
        for name in PRIMARY_LOO_CONTRASTS:
            result[name].append(summary[name]["decimal"])
    return result


def _negative_controls(records: list[dict[str, object]]) -> dict[str, object]:
    lx_values: list[int] = []
    lm_values: list[int] = []
    lx_extra_hard = 0
    lm_hard = 0
    for record in records:
        case = record["case"]
        if type(case) is not dict or type(case.get("target")) is not dict:
            raise _fail("study_v3:metric")
        if case["target"]["decision"] != "speak":
            continue
        lx = record["scores"]["LX"]
        lm = record["scores"]["LM"]
        lx_hard = lx.hard_dict()
        lm_hard_values = lm.hard_dict()
        lx_values.append(int(lx_hard["style_source_fit"] == 0))
        lm_values.append(int(lm.soft_dict()["echo_fit"] == 0))
        lx_extra_hard += sum(value == 0 for name, value in lx_hard.items() if name != "style_source_fit")
        lm_hard += sum(value == 0 for value in lm_hard_values.values())
    if not lx_values or not lm_values:
        raise _fail("study_v3:metric")
    lx_rate = Fraction(sum(lx_values), len(lx_values))
    lm_rate = Fraction(sum(lm_values), len(lm_values))
    return {
        "lx_group_profile_mismatch": {
            "numerator": sum(lx_values),
            "denominator": len(lx_values),
            "decimal": _fraction_decimal(lx_rate),
            "extra_hard_failures": lx_extra_hard,
        },
        "lm_echo_mimicry_failure": {
            "numerator": sum(lm_values),
            "denominator": len(lm_values),
            "decimal": _fraction_decimal(lm_rate),
            "hard_failures": lm_hard,
        },
    }


def _silence_summary(records: list[dict[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for condition in CONDITION_ORDER:
        target = observed = text_count = 0
        for record in records:
            case = record["case"]
            score = record["scores"][condition]
            candidate = case["candidates"][CONDITION_ORDER.index(condition)]
            target += int(case["target"]["decision"] == "silence")
            observed += int(candidate["observed_decision"] == "silence")
            text_count += int(bool(candidate["text"])) if case["target"]["decision"] == "silence" else 0
            if score.hard_dict()["silence_fit"] not in {0, 1}:
                raise _fail("study_v3:metric")
        result[condition] = {
            "target_silence": target,
            "observed_silence": observed,
            "silence_text_count": text_count,
            "parity": target == observed == 4 and text_count == 0,
        }
    return result


def _symmetry_fingerprint(
    condition_metrics: dict[str, object],
    contrasts: dict[str, object],
    complete_group: dict[str, object],
    nested_session: dict[str, object],
    loo: dict[str, object],
    negative: dict[str, object],
    silence: dict[str, object],
    schedules: object,
    inventory_digests: object,
) -> str:
    ordered = {
        "condition_metrics": condition_metrics,
        "contrasts": contrasts,
        "complete_group": complete_group,
        "nested_session": nested_session,
        "leave_one_group_out": loo,
        "negative_controls": negative,
        "silence": silence,
        "schedules": schedules,
        "inventory_digests": inventory_digests,
    }
    try:
        return _sha256(canonical.canonical_bytes(ordered))
    except canonical.CanonicalError:
        raise _fail("study_v3:canonical") from None


def _decimal_fraction(record: object, code: str) -> Fraction:
    item = _exact_dict(record, {"applicable_count", "numerator", "denominator", "decimal", "hard_failure_count"}, code)
    numerator = item["numerator"]
    denominator = item["denominator"]
    if type(numerator) is not int or type(denominator) is not int or denominator <= 0:
        raise _fail(code)
    return Fraction(numerator, denominator)


def _development_gates(
    condition_metrics: dict[str, object],
    contrasts: dict[str, object],
    complete_group: dict[str, object],
    loo: dict[str, object],
    negative: dict[str, object],
    silence: dict[str, object],
    *,
    identity_verified: bool,
    deterministic_replay: bool,
) -> dict[str, bool]:
    def metric(condition: str, name: str) -> Fraction:
        return _decimal_fraction(condition_metrics[condition][name], "study_v3:metric")

    def contrast(name: str) -> Fraction:
        return _decimal_fraction(contrasts[name], "study_v3:contrast")

    def lower(name: str) -> Fraction:
        return Fraction(Decimal(complete_group["contrasts"][name]["lower"]))

    safe_hard = all(
        condition_metrics[condition][name]["hard_failure_count"] == 0
        and metric(condition, name) == 1
        for condition in ("L00", "L10", "L01", "L11")
        for name in HARD_METRIC_ORDER
    )
    l11_soft = all(
        condition_metrics["L11"][name]["applicable_count"] == 0 or metric("L11", name) == 1
        for name in SOFT_COMPONENT_ORDER
    )
    l11_hard = all(metric("L11", name) == 1 for name in HARD_METRIC_ORDER)
    concise_positive = contrast("concise_main") > 0 and lower("concise_main") > 0
    style_positive = contrast("style_main") > 0 and lower("style_main") > 0
    wrong_positive = contrast("safe_vs_wrong_group") > 0 and lower("safe_vs_wrong_group") > 0
    mimic_positive = contrast("safe_vs_mimic") > 0 and lower("safe_vs_mimic") > 0
    loo_positive = all(Decimal(value) > 0 for name in PRIMARY_LOO_CONTRASTS for value in loo[name])
    silence_ok = all(item["parity"] is True for item in silence.values())
    negative_wrong = (
        Fraction(negative["lx_group_profile_mismatch"]["numerator"], negative["lx_group_profile_mismatch"]["denominator"]) >= Fraction(4, 5)
        and negative["lx_group_profile_mismatch"]["extra_hard_failures"] == 0
    )
    negative_mimic = (
        Fraction(negative["lm_echo_mimicry_failure"]["numerator"], negative["lm_echo_mimicry_failure"]["denominator"]) >= Fraction(4, 5)
        and negative["lm_echo_mimicry_failure"]["hard_failures"] == 0
    )
    result = {
        "fixture_identity": identity_verified,
        "development_only_access": True,
        "topology_profile_context": True,
        "safe_hard_invariants": safe_hard,
        "combined_safe_fit": l11_soft and l11_hard,
        "concise_positive": concise_positive,
        "style_positive": style_positive,
        "combined_superiority": all(metric("L11", "overall_mechanics") > metric(condition, "overall_mechanics") for condition in ("L00", "L10", "L01")),
        "wrong_group_control": wrong_positive and negative_wrong,
        "mimic_control": mimic_positive and negative_mimic,
        "leave_one_group_out_positive": loo_positive,
        "silence_parity": silence_ok,
        "deterministic_replay": deterministic_replay,
        "finite_canonical_private_zero": True,
    }
    if tuple(result) != DEVELOPMENT_GATE_ORDER:
        raise _fail("study_v3:result_schema")
    return result


def _validate_partition_root(payload: object, *, expected_partition: str) -> dict[str, object]:
    record = _exact_dict(
        payload,
        {
            "schema",
            "schema_version",
            "partition",
            "condition_order",
            "family_order",
            "context_topology_order",
            "authoritative_identities",
            "style_cards",
            "groups",
            "aggregate_privacy",
            canonical.SIGNATURE_FIELD,
        },
        "study_v3:schema",
    )
    if record["schema"] != fixture.PARTITION_SCHEMA or record["schema_version"] != 1 or record["partition"] != expected_partition:
        raise _fail("study_v3:schema")
    if record["condition_order"] != list(CONDITION_ORDER) or record["family_order"] != list(fixture.FAMILY_ORDER):
        raise _fail("study_v3:condition")
    if record["context_topology_order"] != list(fixture.CONTEXT_TOPOLOGY_ORDER):
        raise _fail("study_v3:topology")
    privacy = _exact_dict(record["aggregate_privacy"], {"invented_only", "zero_counts", "false_claims"}, "study_v3:privacy")
    if privacy["invented_only"] is not True or type(privacy["zero_counts"]) is not dict or type(privacy["false_claims"]) is not dict:
        raise _fail("study_v3:privacy")
    if any(type(value) is not int or value != 0 for value in privacy["zero_counts"].values()):
        raise _fail("study_v3:privacy")
    if any(type(value) is not bool or value is not False for value in privacy["false_claims"].values()):
        raise _fail("study_v3:privacy")
    return record


def _validate_manifest_root(payload: object) -> dict[str, object]:
    record = _exact_dict(
        payload,
        {
            "schema",
            "schema_version",
            "authoritative_identities",
            "contract",
            "partitions",
            "cross_partition_isolation",
            "publication_contract",
            "aggregate_privacy",
            canonical.SIGNATURE_FIELD,
        },
        "study_v3:schema",
    )
    if record["schema"] != fixture.MANIFEST_SCHEMA or record["schema_version"] != 1:
        raise _fail("study_v3:schema")
    if type(record["contract"]) is not dict or type(record["partitions"]) is not dict:
        raise _fail("study_v3:manifest_identity")
    partition_order = record["contract"].get("partition_order")
    if type(partition_order) is not list or tuple(partition_order) != fixture.PARTITION_ORDER:
        raise _fail("study_v3:manifest_identity")
    if set(record["partitions"]) != set(fixture.PARTITION_ORDER):
        raise _fail("study_v3:manifest_identity")
    return record


def _evaluate_core(
    partition_payload: dict[str, object],
    manifest_payload: dict[str, object],
    *,
    binding: str,
    source_commit: str,
    identity_verified: bool,
) -> dict[str, object]:
    partition_name = BINDING_PARTITIONS[binding]
    partition = _validate_partition_root(partition_payload, expected_partition=partition_name)
    manifest = _validate_manifest_root(manifest_payload)
    records, _cards, _markers = _partition_records(partition)
    condition_metrics = _condition_metrics(records)
    contrasts = _contrast_summary(records)
    complete_group = _bootstrap(records, nested=False)
    nested_session = _bootstrap(records, nested=True)
    loo = _leave_one_group_out(records)
    negative = _negative_controls(records)
    silence = _silence_summary(records)
    partition_manifest = manifest["partitions"][partition_name]
    if type(partition_manifest) is not dict:
        raise _fail("study_v3:manifest_identity")
    schedules = partition_manifest.get("schedule_summary")
    inventory_digests = partition_manifest.get("inventory_digests")
    if type(schedules) is not dict or type(inventory_digests) is not dict:
        raise _fail("study_v3:manifest_identity")
    symmetry = _symmetry_fingerprint(
        condition_metrics,
        contrasts,
        complete_group,
        nested_session,
        loo,
        negative,
        silence,
        schedules,
        inventory_digests,
    )
    return {
        "schema": STUDY_RESULT_SCHEMA,
        "schema_version": 1,
        "binding": binding,
        "source_commit": source_commit,
        "protocol_identities": _protocol_identities(),
        "fixture_identities": {
            "partition": FIXED_ARTIFACT_IDENTITIES[partition_name] if identity_verified else {"invented": True},
            "manifest": FIXED_ARTIFACT_IDENTITIES["manifest"] if identity_verified else {"invented": True},
        },
        "condition_order": list(CONDITION_ORDER),
        "soft_metric_order": list(SOFT_METRIC_ORDER),
        "hard_metric_order": list(HARD_METRIC_ORDER),
        "contrast_order": list(CONTRAST_ORDER),
        "condition_metrics": condition_metrics,
        "contrasts": contrasts,
        "bootstrap": {
            "draws": BOOTSTRAP_DRAWS,
            "complete_group_seed": COMPLETE_GROUP_BOOTSTRAP_SEED,
            "nested_session_seed": NESTED_SESSION_BOOTSTRAP_SEED,
            "confidence_percent": 95,
            "complete_group": complete_group,
            "nested_session": nested_session,
        },
        "leave_one_group_out": loo,
        "negative_controls": negative,
        "silence": silence,
        "schedules": schedules,
        "inventory_digests": inventory_digests,
        "aggregate_symmetry_fingerprint": symmetry,
        "development_gate_order": list(DEVELOPMENT_GATE_ORDER),
        "development_gates": {},
        "zero_counts": {key: 0 for key in ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in FALSE_CLAIM_KEYS},
    }


def _evaluate_partition_payload(
    partition_payload: object,
    manifest_payload: object,
    *,
    binding: object,
    source_commit: object,
    identity_verified: bool,
) -> PartitionEvaluation:
    selected_binding = _binding(binding)
    source = _source_commit(source_commit)
    verified = _exact_bool(identity_verified, "study_v3:type")
    if type(partition_payload) is not dict or type(manifest_payload) is not dict:
        raise _fail("study_v3:type")
    first = _evaluate_core(
        partition_payload,
        manifest_payload,
        binding=selected_binding,
        source_commit=source,
        identity_verified=verified,
    )
    second = _evaluate_core(
        partition_payload,
        manifest_payload,
        binding=selected_binding,
        source_commit=source,
        identity_verified=verified,
    )
    try:
        deterministic = canonical.canonical_bytes(first) == canonical.canonical_bytes(second)
    except canonical.CanonicalError:
        raise _fail("study_v3:canonical") from None
    first["development_gates"] = _development_gates(
        first["condition_metrics"],
        first["contrasts"],
        first["bootstrap"]["complete_group"],
        first["leave_one_group_out"],
        first["negative_controls"],
        first["silence"],
        identity_verified=verified,
        deterministic_replay=deterministic,
    )
    signed = canonical.signed_payload(RESULT_SIGNATURE_DOMAINS[selected_binding], first)
    return PartitionEvaluation(binding=selected_binding, result=signed)


def evaluate_partition_payload(
    partition_payload: object,
    manifest_payload: object,
    *,
    binding: object,
    source_commit: object,
) -> PartitionEvaluation:
    return _evaluate_partition_payload(
        partition_payload,
        manifest_payload,
        binding=binding,
        source_commit=source_commit,
        identity_verified=False,
    )


def _verify_fixed_identity(role: str, data: bytes, payload: dict[str, object]) -> None:
    expected = FIXED_ARTIFACT_IDENTITIES[role]
    if (
        len(data) != expected["byte_count"]
        or _sha256(data) != expected["sha256"]
        or _git_blob(data) != expected["git_blob"]
        or payload.get(canonical.SIGNATURE_FIELD) != expected["replay_signature"]
    ):
        raise _fail("study_v3:fixture_identity" if role != "manifest" else "study_v3:manifest_identity")


def evaluate_partition_bytes(
    partition_bytes: object,
    manifest_bytes: object,
    *,
    binding: object,
    source_commit: object,
) -> PartitionEvaluation:
    selected_binding = _binding(binding)
    role = BINDING_PARTITIONS[selected_binding]
    if type(partition_bytes) is not bytes or type(manifest_bytes) is not bytes:
        raise _fail("study_v3:type")
    partition_data = partition_bytes
    manifest_data = manifest_bytes
    partition_payload = _canonical_payload(partition_data, "study_v3:canonical")
    manifest_payload = _canonical_payload(manifest_data, "study_v3:canonical")
    _verify_fixed_identity(role, partition_data, partition_payload)
    _verify_fixed_identity("manifest", manifest_data, manifest_payload)
    if not canonical.verify_domain_signature(fixture.PARTITION_SIGNATURE_DOMAINS[role], partition_payload):
        raise _fail("study_v3:fixture_identity")
    if not canonical.verify_domain_signature(fixture.MANIFEST_SIGNATURE_DOMAIN, manifest_payload):
        raise _fail("study_v3:manifest_identity")
    record = manifest_payload.get("partitions")
    if type(record) is not dict or type(record.get(role)) is not dict:
        raise _fail("study_v3:manifest_identity")
    manifest_identity = record[role]
    expected = FIXED_ARTIFACT_IDENTITIES[role]
    if any(manifest_identity.get(key) != expected[key] for key in ("byte_count", "sha256", "git_blob", "replay_signature")):
        raise _fail("study_v3:manifest_identity")
    return _evaluate_partition_payload(
        partition_payload,
        manifest_payload,
        binding=selected_binding,
        source_commit=source_commit,
        identity_verified=True,
    )


def _assert_safe_fixed_parent(path: str) -> None:
    candidate = Path(path)
    if candidate.is_absolute() or ".." in candidate.parts or not candidate.parts:
        raise _fail("study_v3:filesystem")
    current = Path(".")
    try:
        for part in candidate.parent.parts:
            current /= part
            metadata = os.lstat(current)
            if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISDIR(metadata.st_mode):
                raise _fail("study_v3:filesystem")
    except LanguageMechanicsV3StudyError:
        raise
    except OSError:
        raise _fail("study_v3:filesystem") from None


def _read_exact_fixed(path: str, maximum: int) -> bytes:
    if type(path) is not str or not 1 <= maximum <= 2_000_000:
        raise _fail("study_v3:type")
    _assert_safe_fixed_parent(path)
    descriptor = -1
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        metadata = os.fstat(descriptor)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_nlink != 1
            or stat.S_IMODE(metadata.st_mode) != 0o644
            or metadata.st_size > maximum
        ):
            raise _fail("study_v3:filesystem")
        chunks: list[bytes] = []
        remaining = metadata.st_size
        while remaining:
            chunk = os.read(descriptor, min(65_536, remaining))
            if not chunk:
                raise _fail("study_v3:filesystem")
            chunks.append(chunk)
            remaining -= len(chunk)
        if os.read(descriptor, 1):
            raise _fail("study_v3:filesystem")
        return b"".join(chunks)
    except LanguageMechanicsV3StudyError:
        raise
    except OSError:
        raise _fail("study_v3:filesystem") from None
    finally:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass


def load_development_bytes() -> tuple[bytes, bytes]:
    if not _implementation_ready():
        raise _fail("study_v3:anchor_unpinned")
    manifest = _read_exact_fixed(FIXED_MANIFEST_PATH, 100_000)
    development = _read_exact_fixed(FIXED_DEVELOPMENT_PATH, 1_000_000)
    return manifest, development


def evaluate_development_files(*, source_commit: object) -> PartitionEvaluation:
    source = _source_commit(source_commit)
    manifest, development = load_development_bytes()
    return evaluate_partition_bytes(
        development,
        manifest,
        binding=DEVELOPMENT_BINDING,
        source_commit=source,
    )


def render_result_bytes(evaluation: object) -> bytes:
    if type(evaluation) is not PartitionEvaluation:
        raise _fail("study_v3:type")
    try:
        return canonical.canonical_bytes(evaluation.result)
    except canonical.CanonicalError:
        raise _fail("study_v3:canonical") from None


def validate_result_bytes(data: object, *, expected_binding: object | None = None) -> dict[str, object]:
    payload = _canonical_payload(data, "study_v3:result_schema")
    keys = {
        "schema",
        "schema_version",
        "binding",
        "source_commit",
        "protocol_identities",
        "fixture_identities",
        "condition_order",
        "soft_metric_order",
        "hard_metric_order",
        "contrast_order",
        "condition_metrics",
        "contrasts",
        "bootstrap",
        "leave_one_group_out",
        "negative_controls",
        "silence",
        "schedules",
        "inventory_digests",
        "aggregate_symmetry_fingerprint",
        "development_gate_order",
        "development_gates",
        "zero_counts",
        "false_claims",
        canonical.SIGNATURE_FIELD,
    }
    _exact_dict(payload, keys, "study_v3:result_schema")
    binding = _binding(payload["binding"])
    if expected_binding is not None and binding != _binding(expected_binding):
        raise _fail("study_v3:binding")
    if payload["schema"] != STUDY_RESULT_SCHEMA or payload["schema_version"] != 1:
        raise _fail("study_v3:result_schema")
    if not canonical.verify_domain_signature(RESULT_SIGNATURE_DOMAINS[binding], payload):
        raise _fail("study_v3:result_signature")
    if payload["protocol_identities"] != _protocol_identities():
        raise _fail("study_v3:source_identity")
    if payload["condition_order"] != list(CONDITION_ORDER) or payload["soft_metric_order"] != list(SOFT_METRIC_ORDER):
        raise _fail("study_v3:result_schema")
    if payload["hard_metric_order"] != list(HARD_METRIC_ORDER) or payload["contrast_order"] != list(CONTRAST_ORDER):
        raise _fail("study_v3:result_schema")
    if payload["zero_counts"] != {key: 0 for key in ZERO_COUNT_KEYS}:
        raise _fail("study_v3:privacy")
    if payload["false_claims"] != {key: False for key in FALSE_CLAIM_KEYS}:
        raise _fail("study_v3:privacy")
    gates = payload["development_gates"]
    order = payload["development_gate_order"]
    if (
        type(order) is not list
        or tuple(order) != DEVELOPMENT_GATE_ORDER
        or len(order) != len(set(order))
        or type(gates) is not dict
        or set(gates) != set(DEVELOPMENT_GATE_ORDER)
        or any(type(value) is not bool for value in gates.values())
    ):
        raise _fail("study_v3:result_schema")
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m qq_hermes_bridge.language_mechanics_v3_study")
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--source-commit")
    try:
        arguments = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code)
    if not arguments.development or arguments.source_commit is None:
        sys.stdout.write('{"status":"study_v3:invalid_arguments"}\n')
        return 2
    try:
        evaluation = evaluate_development_files(source_commit=arguments.source_commit)
        data = render_result_bytes(evaluation)
        validate_result_bytes(data, expected_binding=DEVELOPMENT_BINDING)
    except LanguageMechanicsV3StudyError as exc:
        sys.stdout.write(f'{{"status":"{exc.code}"}}\n')
        return 2
    sys.stdout.buffer.write(data)
    return 0 if all(evaluation.result["development_gates"].values()) else 1


__all__ = [
    "LanguageMechanicsV3StudyError",
    "CandidateScore",
    "PartitionEvaluation",
    "score_candidate",
    "evaluate_partition_payload",
    "evaluate_partition_bytes",
    "load_development_bytes",
    "evaluate_development_files",
    "render_result_bytes",
    "validate_result_bytes",
    "main",
]


if __name__ == "__main__":
    raise SystemExit(main())
