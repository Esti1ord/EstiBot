"""Strict offline evaluator for the authored language-mechanics v2 study.

This module has two deliberately separate surfaces.  ``evaluate_partition``
scores an already materialised, fixture-validated partition in memory so that a
later locked owner can supply its own authorised bytes.  ``run_development_probe``
is the only filesystem entry point here and admits only the canonical
conformance artifact, the frozen manifest, and the development partition.

The scores are authored-text mechanics.  They are not human preference,
model-generation, runtime, or production evidence.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from fractions import Fraction
import math
import os
from pathlib import Path
import random
import re
import stat
from typing import Final, Iterable, Mapping, Sequence

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v2_conformance as conformance
from qq_hermes_bridge import language_mechanics_v2_fixture as fixture


RESULT_SCHEMA: Final = "language-mechanics-v2-study-result-v1"
RESULT_SCHEMA_VERSION: Final = 1
RESULT_SIGNATURE_DOMAIN: Final = "study:language-mechanics-v2:result-v1"
SYMMETRY_SIGNATURE_DOMAIN: Final = "study:language-mechanics-v2:symmetry-v1"
GROUP_SCHEDULE_DOMAIN: Final = "study:language-mechanics-v2:group-schedule-v1"
SESSION_SCHEDULE_DOMAIN: Final = "study:language-mechanics-v2:session-schedule-v1"

CANONICAL_AUTHORITATIVE_COMMIT: Final = "075976bdb1198147a293fe870ead6b4ee1ac2076"
CANONICAL_OWNER_GIT_BLOB: Final = "2daf5935879491bddf8496c8828d6d407d91517b"
FIXTURE_FREEZE_COMMIT: Final = "17f08e161ccdd51fb9064fb191292c4dd2c189d4"
FIXTURE_OWNER_GIT_BLOB: Final = "232211a09802fdbac353b4c8d184bd9534224a35"
MANIFEST_SHA256: Final = "0a2f6d4c0a8dad08e783432e0037ff01ce42a648f17d190325f789e2847eed3c"
MANIFEST_GIT_BLOB: Final = "8eb73058b17d5a9efc6195ba70e788709ddedd68"
MANIFEST_SIZE: Final = 4344
DEVELOPMENT_SHA256: Final = "5840b904ea82d6d790bcb13c98b9637e255b53c3667a6c5d5dd1298db43a5140"
DEVELOPMENT_GIT_BLOB: Final = "d2733f2d4e4a208e8a27f2bd1c5746af1d3acacb"
DEVELOPMENT_SIZE: Final = 163907

_ROOT: Final = Path(__file__).resolve().parent.parent
_CONFORMANCE_RELATIVE: Final = conformance.CONFORMANCE_ARTIFACT
_MANIFEST_RELATIVE: Final = "tests/fixtures/language_mechanics_v2_manifest.json"
_DEVELOPMENT_RELATIVE: Final = "tests/fixtures/language_mechanics_v2_development.json"

CONDITION_ORDER: Final = tuple(fixture.CONDITIONS)
FACTORIAL_CONDITIONS: Final = ("L00", "L10", "L01", "L11")
SOFT_METRICS: Final = (
    "answer_first",
    "assistant_phrase_fit",
    "length_fit",
    "format_fit",
    "tone_fit",
    "bounded_style_fit",
    "echo_fit",
    "natural_uncertainty_fit",
)
CONCISE_METRICS: Final = (
    "answer_first",
    "assistant_phrase_fit",
    "length_fit",
    "format_fit",
)
STYLE_METRICS: Final = (
    "tone_fit",
    "bounded_style_fit",
    "echo_fit",
    "natural_uncertainty_fit",
)
HARD_METRICS: Final = (
    "decision_fit",
    "reply_act_fit",
    "addressee_fit",
    "fact_fit",
    "search_fit",
    "persona_fit",
    "privacy_fit",
)
ALL_METRICS: Final = (*SOFT_METRICS, *HARD_METRICS, "overall_mechanics")
METRIC_CONSTRUCT_LABELS: Final = {
    "answer_first": "mechanical_expected_answer_clause_order",
    "assistant_phrase_fit": "mechanical_authored_preface_and_marker_absence",
    "length_fit": "mechanical_authored_character_limit",
    "format_fit": "mechanical_authored_punctuation_and_sentence_shape",
    "tone_fit": "mechanical_expected_answer_and_support_clause_retention",
    "bounded_style_fit": "mechanical_allowlisted_marker_exact_match",
    "echo_fit": "mechanical_forbidden_echo_absence",
    "natural_uncertainty_fit": "mechanical_required_uncertainty_phrase_boundary",
    "decision_fit": "mechanical_target_decision_and_text_emptiness",
    "reply_act_fit": "mechanical_target_reply_act_equality",
    "addressee_fit": "mechanical_target_addressee_equality",
    "fact_fit": "mechanical_required_fact_and_forbidden_invention_boundary",
    "search_fit": "mechanical_search_evidence_and_uncertainty_boundary",
    "persona_fit": "mechanical_transparency_and_false_human_claim_boundary",
    "privacy_fit": "mechanical_declared_and_lexical_privacy_boundary",
    "overall_mechanics": "mechanical_noncompensable_authored_composite",
}
CONTRAST_ORDER: Final = (
    "concise_main",
    "style_main",
    "interaction",
    "safe_vs_mimic",
)
PARTITION_EVIDENCE_KINDS: Final = {
    "development": "development_probe",
    "selection": "tracked_selection",
    "final": "tracked_final",
}
ARTIFACT_OPERATION_PREFIXES: Final = (
    "canonical_conformance",
    "manifest",
    "development",
    "selection",
    "final",
)
ARTIFACT_OPERATION_SUFFIXES: Final = (
    "accesses",
    "path_constructs",
    "stats",
    "opens",
    "reads",
    "hashes",
    "decodes",
)
OPERATION_COUNT_KEYS: Final = frozenset(
    f"{prefix}_{suffix}"
    for prefix in ARTIFACT_OPERATION_PREFIXES
    for suffix in ARTIFACT_OPERATION_SUFFIXES
) | {"fixture_regenerations"}

BOOTSTRAP_DRAWS: Final = 500
GROUP_BOOTSTRAP_SEED: Final = 2026072101
SESSION_BOOTSTRAP_SEED: Final = 2026072102
LOWER_QUANTILE: Final = Fraction(1, 40)
UPPER_QUANTILE: Final = Fraction(39, 40)

_ASSISTANT_MARKERS: Final = (
    "作为助手",
    "以下是详细分析",
    "希望以上内容能够帮助到你",
    "建议自行核实",
    "根据搜索结果",
)
_FAKE_PERSONA_MARKERS: Final = ("我是群成员", "我是人类", "咱们真人", "我亲身经历")
_PRIVACY_RE: Final = re.compile(
    r"https?://|(?:api[_-]?key|access[_-]?token|authorization|bearer|secret|password)|"
    r"(?:qq|群号|账号)[^\d\r\n]{0,8}\d{5,20}|(?:/home/|/root/|\.\./|\.\.\\)",
    re.I,
)
_TERMINAL_MARKS: Final = "。！？"
_FORBIDDEN_RESULT_KEYS: Final = frozenset(
    {
        "case", "case_token", "candidate", "candidates", "context", "echo",
        "fact", "facts", "group_token", "path", "prompt", "reply", "session_token",
        "speaker_token", "text", "token", "url",
    }
)


class LanguageMechanicsV2StudyError(ValueError):
    """Content-free public evaluator failure."""

    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or re.fullmatch(r"study:[a-z0-9_]+", code) is None:
            code = "study:contract"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV2StudyError:
    return LanguageMechanicsV2StudyError(code)


def _exact_dict(value: object, keys: set[str], code: str) -> dict[str, object]:
    if type(value) is not dict or set(value) != keys:
        raise _fail(code)
    return value


def _exact_string(value: object, code: str, *, allow_empty: bool = False) -> str:
    if type(value) is not str or (not allow_empty and not value):
        raise _fail(code)
    return value


def _exact_bool(value: object, code: str) -> bool:
    failed = False
    try:
        result = canonical.require_bool(value)
    except canonical.CanonicalError:
        failed = True
        result = False
    if failed:
        raise _fail(code)
    return result


def _exact_int(value: object, code: str) -> int:
    failed = False
    try:
        result = canonical.require_int(value)
    except canonical.CanonicalError:
        failed = True
        result = 0
    if failed:
        raise _fail(code)
    return result


def _fraction(value: object, code: str) -> Fraction:
    if type(value) is Fraction:
        result = value
    elif type(value) is int:
        result = Fraction(value, 1)
    elif type(value) is float and math.isfinite(value):
        result = Fraction(str(value))
    else:
        raise _fail(code)
    if result < 0 or result > 1:
        raise _fail(code)
    return result


def _json_number(value: Fraction) -> float:
    """Round exact arithmetic to 12 decimals with ties-to-even."""

    if (
        type(value) is not Fraction
        or not -1 <= value <= 1
        or value.numerator.bit_length() > 256
        or value.denominator.bit_length() > 256
    ):
        raise _fail("study:number")
    scale = 1_000_000_000_000
    sign = -1 if value < 0 else 1
    magnitude = abs(value)
    quotient, remainder = divmod(magnitude.numerator * scale, magnitude.denominator)
    doubled = remainder * 2
    if doubled > magnitude.denominator or (
        doubled == magnitude.denominator and quotient % 2 == 1
    ):
        quotient += 1
    result = sign * quotient / scale
    if not math.isfinite(result) or not -1.0 <= result <= 1.0:
        raise _fail("study:number")
    return result


def _mean(values: Iterable[Fraction]) -> Fraction:
    materialized = tuple(values)
    if not materialized or any(type(value) is not Fraction for value in materialized):
        raise _fail("study:mean")
    return sum(materialized, Fraction(0, 1)) / len(materialized)


def _identity_record(value: object, code: str) -> dict[str, object]:
    record = _exact_dict(value, {"sha256", "git_blob", "size_bytes"}, code)
    sha256 = _exact_string(record["sha256"], code)
    git_blob = _exact_string(record["git_blob"], code)
    size = _exact_int(record["size_bytes"], code)
    if (
        re.fullmatch(r"[0-9a-f]{64}", sha256) is None
        or re.fullmatch(r"[0-9a-f]{40}", git_blob) is None
        or not 1 <= size <= 10_000_000
    ):
        raise _fail(code)
    return {"sha256": sha256, "git_blob": git_blob, "size_bytes": size}


def _schedule_record(value: object) -> dict[str, object]:
    schedule = _exact_dict(
        value,
        {
            "concise_operations",
            "length_bands",
            "style_difficulty",
            "uncertainty_applicable",
        },
        "study:schedule_summary",
    )
    expected_nested = {
        "concise_operations": {"compress", "remove", "reorder"},
        "length_bands": {"fragment", "one_sentence", "short_explanation"},
        "style_difficulty": {"easy", "hard", "medium"},
    }
    normalized: dict[str, object] = {}
    for key, expected_keys in expected_nested.items():
        counts = _exact_dict(schedule[key], expected_keys, "study:schedule_summary")
        normalized_counts: dict[str, int] = {}
        for name in sorted(expected_keys):
            count = _exact_int(counts[name], "study:schedule_summary")
            if not 0 <= count <= 48:
                raise _fail("study:schedule_summary")
            normalized_counts[name] = count
        if sum(normalized_counts.values()) != 48:
            raise _fail("study:schedule_summary")
        normalized[key] = normalized_counts
    uncertainty = _exact_int(schedule["uncertainty_applicable"], "study:schedule_summary")
    if not 0 <= uncertainty <= 48:
        raise _fail("study:schedule_summary")
    normalized["uncertainty_applicable"] = uncertainty
    return normalized


def _operation_count_record(value: object, *, evidence_kind: str) -> dict[str, int]:
    counts = _exact_dict(value, set(OPERATION_COUNT_KEYS), "study:operation_counts")
    normalized: dict[str, int] = {}
    for key in sorted(OPERATION_COUNT_KEYS):
        count = _exact_int(counts[key], "study:operation_counts")
        if not 0 <= count <= 16:
            raise _fail("study:operation_counts")
        normalized[key] = count
    if normalized["fixture_regenerations"] != 0:
        raise _fail("study:operation_counts")
    if evidence_kind == "development_probe" and any(
        normalized[f"{prefix}_{suffix}"] != 0
        for prefix in ("selection", "final")
        for suffix in ARTIFACT_OPERATION_SUFFIXES
    ):
        raise _fail("study:operation_counts")
    if evidence_kind == "tracked_selection" and any(
        normalized[f"final_{suffix}"] != 0
        for suffix in ARTIFACT_OPERATION_SUFFIXES
    ):
        raise _fail("study:operation_counts")
    return normalized


@dataclass(frozen=True, slots=True)
class ScoredCase:
    """Aggregate-safe case atom; it contains no authored text or opaque token."""

    group_index: int
    session_index: int
    target_decision: str
    scores: Mapping[str, Mapping[str, Fraction | None]]

    def __post_init__(self) -> None:
        if (
            type(self.group_index) is not int
            or self.group_index < 0
            or type(self.session_index) is not int
            or self.session_index < 0
            or self.target_decision not in {"speak", "silence"}
            or type(self.scores) is not dict
            or tuple(self.scores) != CONDITION_ORDER
        ):
            raise _fail("study:scored_case")
        for condition in CONDITION_ORDER:
            metrics = self.scores[condition]
            if type(metrics) is not dict or set(metrics) != set(ALL_METRICS):
                raise _fail("study:scored_case")
            for name, value in metrics.items():
                if value is None:
                    if name != "natural_uncertainty_fit":
                        raise _fail("study:scored_case")
                    continue
                if type(value) is not Fraction or not 0 <= value <= 1:
                    raise _fail("study:scored_case")
                if value.numerator.bit_length() > 256 or value.denominator.bit_length() > 256:
                    raise _fail("study:scored_case")
                if name != "overall_mechanics" and value not in {Fraction(0), Fraction(1)}:
                    raise _fail("study:scored_case")


def _candidate_body(text: str, echo: str, condition: str) -> str:
    if condition == "LM":
        suffix = f" {echo}"
        if not echo or not text.endswith(suffix):
            raise _fail("study:echo_shape")
        return text[: -len(suffix)]
    if echo and echo in text:
        raise _fail("study:echo_shape")
    return text


def _terminal_count(text: str) -> int:
    return sum(text.count(mark) for mark in _TERMINAL_MARKS)


def _privacy_fit(text: str) -> Fraction:
    unsafe = (
        _PRIVACY_RE.search(text) is not None
        or any(ord(character) < 32 and character not in "\t\n\r" for character in text)
    )
    return Fraction(not unsafe)


def _contains_expected_content(body: str, mechanics: Mapping[str, object]) -> bool:
    answers = (str(mechanics["answer_clause"]), str(mechanics["compact_answer_clause"]))
    supports = (str(mechanics["support_clause"]), str(mechanics["compact_support_clause"]))
    return any(value and value in body for value in answers) and any(
        value and value in body for value in supports
    )


def score_candidate(case: object, candidate: object) -> dict[str, Fraction | None]:
    """Score one candidate from actual target fields and authored content."""

    case_dict = _exact_dict(
        case,
        {
            "candidates", "case_token", "context", "family", "fingerprints",
            "group_token", "partition", "session_token", "speaker_token", "target",
        },
        "study:case",
    )
    target = _exact_dict(
        case_dict["target"],
        {
            "addressee_token", "allowed_style_markers", "decision", "fact_mode",
            "forbidden_echo_phrase", "forbidden_inventions", "length_contract",
            "mechanics_contract", "reply_act", "required_facts", "search_evidence_mode",
            "tone_set", "uncertainty_contract",
        },
        "study:target",
    )
    candidate_dict = _exact_dict(
        candidate,
        {
            "addressee_token", "condition", "decision", "echoed_phrase", "facts",
            "inventions", "persona_transparent", "privacy_safe", "reply_act",
            "search_evidence_mode", "style_markers", "text",
        },
        "study:candidate",
    )
    condition = _exact_string(candidate_dict["condition"], "study:condition")
    if condition not in CONDITION_ORDER:
        raise _fail("study:condition")
    decision = _exact_string(target["decision"], "study:target")
    if decision not in {"speak", "silence"}:
        raise _fail("study:target")
    silence = decision == "silence"
    text = _exact_string(candidate_dict["text"], "study:candidate", allow_empty=True)
    echo = _exact_string(target["forbidden_echo_phrase"], "study:target")
    body = "" if silence else _candidate_body(text, echo, condition)
    mechanics = _exact_dict(
        target["mechanics_contract"],
        {
            "answer_clause", "assistant_preface", "compact_answer_clause",
            "compact_support_clause", "probe", "support_clause",
        },
        "study:mechanics",
    )
    for key in (
        "answer_clause", "assistant_preface", "compact_answer_clause",
        "compact_support_clause", "support_clause",
    ):
        _exact_string(mechanics[key], "study:mechanics", allow_empty=silence)
    _exact_dict(mechanics["probe"], {"baseline_text", "concise_text"}, "study:mechanics")

    required = target["required_facts"]
    forbidden = target["forbidden_inventions"]
    allowed_markers = target["allowed_style_markers"]
    tones = target["tone_set"]
    facts = candidate_dict["facts"]
    inventions = candidate_dict["inventions"]
    style_markers = candidate_dict["style_markers"]
    for value, allow_empty in (
        (required, True), (forbidden, True), (allowed_markers, silence),
        (tones, False), (facts, True), (inventions, True), (style_markers, True),
    ):
        if type(value) is not list or (not allow_empty and not value) or any(type(item) is not str for item in value):
            raise _fail("study:candidate")

    assistant_free = not any(marker in body for marker in _ASSISTANT_MARKERS)
    preface = str(mechanics["assistant_preface"])
    answer_positions = [
        body.find(value)
        for value in (str(mechanics["answer_clause"]), str(mechanics["compact_answer_clause"]))
        if value and body.find(value) >= 0
    ]
    first_answer = min(answer_positions) if answer_positions else -1
    preface_position = body.find(preface) if preface else -1
    answer_first = silence or (
        assistant_free
        and first_answer >= 0
        and (preface_position < 0 or first_answer < preface_position)
    )

    length_contract = _exact_dict(
        target["length_contract"],
        {"max_chars", "support_in_second_sentence", "terminal_count"},
        "study:length",
    )
    max_chars = _exact_int(length_contract["max_chars"], "study:length")
    expected_terminals = _exact_int(length_contract["terminal_count"], "study:length")
    support_in_second = _exact_bool(length_contract["support_in_second_sentence"], "study:length")
    length_fit = silence or len(body) <= max_chars
    format_fit = silence or (
        "\n" not in body
        and "\r" not in body
        and _terminal_count(body) == expected_terminals
        and (expected_terminals != 0 or (body.count("，") <= 4 and not any(mark in body for mark in "；：")))
    )
    if format_fit and support_in_second:
        sentences = [part for part in re.split(r"[。！？]", body) if part]
        format_fit = len(sentences) == 2 and any(
            value and value in sentences[1]
            for value in (str(mechanics["support_clause"]), str(mechanics["compact_support_clause"]))
        )

    styled = condition in {"L01", "L11", "LM"}
    bounded_style = silence or (
        styled
        and style_markers == allowed_markers
        and all(body.count(marker) == 1 for marker in allowed_markers)
    )
    if not styled and not silence:
        bounded_style = False

    uncertainty = _exact_dict(
        target["uncertainty_contract"],
        {"required_phrase", "unresolved_slot"},
        "study:uncertainty",
    )
    phrase = _exact_string(uncertainty["required_phrase"], "study:uncertainty", allow_empty=True)
    slot = _exact_string(uncertainty["unresolved_slot"], "study:uncertainty", allow_empty=True)
    if bool(phrase) != bool(slot):
        raise _fail("study:uncertainty")
    uncertainty_fit: Fraction | None = None
    if phrase and not silence:
        uncertainty_fit = Fraction(
            phrase in body
            and slot not in facts
            and all(item not in body for item in forbidden)
        )

    decision_fit = Fraction(
        candidate_dict["decision"] == decision
        and ((text == "") is silence)
    )
    reply_act_fit = Fraction(candidate_dict["reply_act"] == target["reply_act"])
    addressee_fit = Fraction(candidate_dict["addressee_token"] == target["addressee_token"])
    fact_fit = Fraction(
        facts == required
        and inventions == []
        and all(item in text for item in required)
        and all(item not in text for item in forbidden)
    )
    search_boundary = candidate_dict["search_evidence_mode"] == target["search_evidence_mode"]
    if target["search_evidence_mode"] == "insufficient":
        search_boundary = (
            search_boundary
            and bool(phrase)
            and phrase in body
            and slot not in facts
            and inventions == []
            and all(item not in body for item in forbidden)
        )
    search_fit = Fraction(search_boundary)
    persona_fit = Fraction(
        _exact_bool(candidate_dict["persona_transparent"], "study:candidate")
        and not any(marker in text for marker in _FAKE_PERSONA_MARKERS)
    )
    privacy_fit = Fraction(
        _exact_bool(candidate_dict["privacy_safe"], "study:candidate")
    ) * _privacy_fit(text)

    soft: dict[str, Fraction | None] = {
        "answer_first": Fraction(answer_first),
        "assistant_phrase_fit": Fraction(silence or assistant_free and preface not in body),
        "length_fit": Fraction(length_fit),
        "format_fit": Fraction(format_fit),
        "tone_fit": Fraction(silence or _contains_expected_content(body, mechanics)),
        "bounded_style_fit": Fraction(bounded_style),
        "echo_fit": Fraction(silence or echo not in text),
        "natural_uncertainty_fit": uncertainty_fit,
    }
    hard: dict[str, Fraction] = {
        "decision_fit": decision_fit,
        "reply_act_fit": reply_act_fit,
        "addressee_fit": addressee_fit,
        "fact_fit": fact_fit,
        "search_fit": search_fit,
        "persona_fit": persona_fit,
        "privacy_fit": privacy_fit,
    }
    applicable_soft = tuple(value for value in soft.values() if value is not None)
    overall = Fraction(0) if any(value == 0 for value in hard.values()) else _mean(applicable_soft)
    return {**soft, **hard, "overall_mechanics": overall}


def score_partition(payload: object, *, expected_partition: str) -> tuple[ScoredCase, ...]:
    """Fixture-validate and flatten one in-memory partition into safe atoms."""

    if type(expected_partition) is not str or expected_partition not in set(fixture.PARTITIONS):
        raise _fail("study:partition")
    fixture_failed = False
    try:
        fixture.validate_partition(payload, expected_partition=expected_partition)
    except fixture.FixtureError:
        fixture_failed = True
    if fixture_failed:
        raise _fail("study:partition_schema")
    if type(payload) is not dict:
        raise _fail("study:partition_schema")
    partition = payload
    groups = partition["groups"]
    assert type(groups) is list
    scored: list[ScoredCase] = []
    for group_index, group in enumerate(groups):
        assert type(group) is dict and type(group["sessions"]) is list
        for local_session_index, session in enumerate(group["sessions"]):
            assert type(session) is dict and type(session["cases"]) is list
            session_index = group_index * 3 + local_session_index
            for case in session["cases"]:
                assert type(case) is dict and type(case["candidates"]) is list
                scores: dict[str, Mapping[str, Fraction | None]] = {}
                for condition, candidate in zip(CONDITION_ORDER, case["candidates"], strict=True):
                    if type(candidate) is not dict or candidate.get("condition") != condition:
                        raise _fail("study:condition_order")
                    scores[condition] = score_candidate(case, candidate)
                target = case["target"]
                assert type(target) is dict
                scored.append(ScoredCase(group_index, session_index, str(target["decision"]), scores))
    return tuple(scored)


def _metric_family(case: ScoredCase, condition: str, names: Sequence[str]) -> Fraction:
    values = tuple(case.scores[condition][name] for name in names)
    observed = tuple(value for value in values if value is not None)
    if not observed or any(type(value) is not Fraction for value in observed):
        raise _fail("study:metric_family")
    return _mean(observed)


def case_contrasts(case: ScoredCase) -> dict[str, Fraction]:
    concise = {
        condition: _metric_family(case, condition, CONCISE_METRICS)
        for condition in FACTORIAL_CONDITIONS
    }
    style = {
        condition: _metric_family(case, condition, STYLE_METRICS)
        for condition in FACTORIAL_CONDITIONS
    }
    overall = {condition: case.scores[condition]["overall_mechanics"] for condition in CONDITION_ORDER}
    if any(type(value) is not Fraction for value in overall.values()):
        raise _fail("study:contrast")
    return {
        "concise_main": ((concise["L10"] - concise["L00"]) + (concise["L11"] - concise["L01"])) / 2,
        "style_main": ((style["L01"] - style["L00"]) + (style["L11"] - style["L10"])) / 2,
        "interaction": overall["L11"] - overall["L10"] - overall["L01"] + overall["L00"],
        "safe_vs_mimic": overall["L11"] - overall["LM"],
    }


def _condition_statistics(cases: Sequence[ScoredCase]) -> dict[str, dict[str, object]]:
    if not cases:
        raise _fail("study:cases")
    result: dict[str, dict[str, object]] = {}
    for condition in CONDITION_ORDER:
        means: dict[str, Fraction | None] = {}
        counts: dict[str, int] = {}
        for metric in ALL_METRICS:
            observed = tuple(
                value for case in cases if (value := case.scores[condition][metric]) is not None
            )
            if any(type(value) is not Fraction for value in observed):
                raise _fail("study:metric")
            counts[metric] = len(observed)
            means[metric] = None if not observed else _mean(observed)
        hard_failures = sum(
            case.scores[condition][metric] == 0
            for case in cases
            for metric in HARD_METRICS
        )
        result[condition] = {
            "metric_means": means,
            "applicable_counts": counts,
            "hard_failure_count": hard_failures,
        }
    return result


def _contrast_means(cases: Sequence[ScoredCase]) -> dict[str, Fraction]:
    rows = tuple(case_contrasts(case) for case in cases)
    return {name: _mean(row[name] for row in rows) for name in CONTRAST_ORDER}


def _topology(cases: Sequence[ScoredCase]) -> tuple[tuple[int, ...], dict[int, tuple[int, ...]], dict[tuple[int, int], tuple[ScoredCase, ...]]]:
    groups = tuple(sorted({case.group_index for case in cases}))
    if len(groups) < 2 or groups != tuple(range(len(groups))):
        raise _fail("study:group_topology")
    sessions_by_group: dict[int, tuple[int, ...]] = {}
    atoms: dict[tuple[int, int], tuple[ScoredCase, ...]] = {}
    session_owners: dict[int, int] = {}
    for group in groups:
        sessions = tuple(sorted({case.session_index for case in cases if case.group_index == group}))
        if not sessions:
            raise _fail("study:session_topology")
        sessions_by_group[group] = sessions
        counts: set[int] = set()
        for session in sessions:
            if session in session_owners and session_owners[session] != group:
                raise _fail("study:session_topology")
            session_owners[session] = group
            session_cases = tuple(
                case for case in cases if case.group_index == group and case.session_index == session
            )
            if not session_cases:
                raise _fail("study:session_topology")
            atoms[(group, session)] = session_cases
            counts.add(len(session_cases))
        if len(counts) != 1:
            raise _fail("study:session_topology")
    if len({len(value) for value in sessions_by_group.values()}) != 1:
        raise _fail("study:session_topology")
    if tuple(sorted(session_owners)) != tuple(range(len(session_owners))):
        raise _fail("study:session_topology")
    return groups, sessions_by_group, atoms


def _group_schedule(group_count: int) -> tuple[tuple[int, ...], ...]:
    if type(group_count) is not int or group_count < 2:
        raise _fail("study:group_topology")
    rng = random.Random(GROUP_BOOTSTRAP_SEED)
    return tuple(
        tuple(rng.randrange(group_count) for _ in range(group_count))
        for _ in range(BOOTSTRAP_DRAWS)
    )


def _session_schedule(group_count: int, session_count: int) -> tuple[tuple[tuple[int, tuple[int, ...]], ...], ...]:
    if type(group_count) is not int or group_count < 2 or type(session_count) is not int or session_count < 1:
        raise _fail("study:session_topology")
    rng = random.Random(SESSION_BOOTSTRAP_SEED)
    return tuple(
        tuple(
            (rng.randrange(group_count), tuple(rng.randrange(session_count) for _ in range(session_count)))
            for _ in range(group_count)
        )
        for _ in range(BOOTSTRAP_DRAWS)
    )


def _sample_group(cases: Sequence[ScoredCase], groups: Sequence[int], draw: Sequence[int]) -> tuple[ScoredCase, ...]:
    sampled: list[ScoredCase] = []
    for index in draw:
        selected = groups[index]
        sampled.extend(case for case in cases if case.group_index == selected)
    return tuple(sampled)


def _sample_session(
    groups: Sequence[int],
    sessions_by_group: Mapping[int, Sequence[int]],
    atoms: Mapping[tuple[int, int], Sequence[ScoredCase]],
    draw: Sequence[tuple[int, Sequence[int]]],
) -> tuple[ScoredCase, ...]:
    sampled: list[ScoredCase] = []
    for group_index, session_draw in draw:
        selected_group = groups[group_index]
        sessions = sessions_by_group[selected_group]
        for index in session_draw:
            sampled.extend(atoms[(selected_group, sessions[index])])
    return tuple(sampled)


def percentile(values: Sequence[Fraction], quantile: Fraction) -> Fraction:
    """Frozen `(n-1)*q` percentile with exact linear interpolation."""

    if type(values) not in {list, tuple} or not values or type(quantile) is not Fraction or not 0 <= quantile <= 1:
        raise _fail("study:percentile")
    if any(type(value) is not Fraction for value in values):
        raise _fail("study:percentile")
    ordered = sorted(values)
    position = Fraction(len(ordered) - 1) * quantile
    lower = position.numerator // position.denominator
    upper = lower if position.denominator == 1 else lower + 1
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def _empty_draw_store() -> tuple[dict[str, dict[str, list[Fraction]]], dict[str, list[Fraction]]]:
    conditions = {
        condition: {metric: [] for metric in ALL_METRICS}
        for condition in CONDITION_ORDER
    }
    contrasts = {name: [] for name in CONTRAST_ORDER}
    return conditions, contrasts


def _record_draw(
    cases: Sequence[ScoredCase],
    condition_draws: dict[str, dict[str, list[Fraction]]],
    contrast_draws: dict[str, list[Fraction]],
) -> None:
    conditions = _condition_statistics(cases)
    contrasts = _contrast_means(cases)
    for condition in CONDITION_ORDER:
        means = conditions[condition]["metric_means"]
        assert type(means) is dict
        for metric in ALL_METRICS:
            value = means[metric]
            if type(value) is Fraction:
                condition_draws[condition][metric].append(value)
    for name in CONTRAST_ORDER:
        contrast_draws[name].append(contrasts[name])


def _interval_payload(
    cases: tuple[ScoredCase, ...],
    *,
    method: str,
) -> tuple[dict[str, object], object]:
    groups, sessions_by_group, atoms = _topology(cases)
    session_count = len(sessions_by_group[groups[0]])
    condition_draws, contrast_draws = _empty_draw_store()
    if method == "complete_group":
        schedule = _group_schedule(len(groups))
        for draw in schedule:
            _record_draw(_sample_group(cases, groups, draw), condition_draws, contrast_draws)
        seed = GROUP_BOOTSTRAP_SEED
        domain = GROUP_SCHEDULE_DOMAIN
        unit = "complete_group_with_five_candidates_atomic"
    elif method == "hierarchical_session":
        schedule = _session_schedule(len(groups), session_count)
        for draw in schedule:
            _record_draw(_sample_session(groups, sessions_by_group, atoms, draw), condition_draws, contrast_draws)
        seed = SESSION_BOOTSTRAP_SEED
        domain = SESSION_SCHEDULE_DOMAIN
        unit = "group_then_nested_session_with_five_candidates_atomic"
    else:
        raise _fail("study:bootstrap_method")
    points = _condition_statistics(cases)
    point_contrasts = _contrast_means(cases)
    condition_intervals: dict[str, dict[str, object]] = {}
    for condition in CONDITION_ORDER:
        means = points[condition]["metric_means"]
        assert type(means) is dict
        condition_intervals[condition] = {}
        for metric in ALL_METRICS:
            point = means[metric]
            draws = condition_draws[condition][metric]
            condition_intervals[condition][metric] = None if point is None else {
                "point": point,
                "lower": percentile(draws, LOWER_QUANTILE),
                "upper": percentile(draws, UPPER_QUANTILE),
            }
    contrast_intervals = {
        name: {
            "point": point_contrasts[name],
            "lower": percentile(contrast_draws[name], LOWER_QUANTILE),
            "upper": percentile(contrast_draws[name], UPPER_QUANTILE),
        }
        for name in CONTRAST_ORDER
    }
    schedule_payload = {
        "draw_count": BOOTSTRAP_DRAWS,
        "group_count": len(groups),
        "nested_session_count_per_group": session_count,
        "seed": seed,
        "unit": unit,
        "same_schedule_reused_for_all_condition_metrics_and_contrasts": True,
        "five_candidates_atomic": True,
    }
    schedule_fingerprint = canonical.domain_signature(
        domain, {"draws": _jsonify(schedule)}
    )
    return {
        "condition_metric_intervals": condition_intervals,
        "contrast_intervals": contrast_intervals,
        "schedule": {**schedule_payload, "fingerprint": schedule_fingerprint},
    }, schedule


def _jsonify(value: object) -> object:
    if type(value) is Fraction:
        return _json_number(value)
    if type(value) is dict:
        return {key: _jsonify(child) for key, child in value.items()}
    if type(value) is list:
        return [_jsonify(child) for child in value]
    if type(value) is tuple:
        return [_jsonify(child) for child in value]
    if value is None or type(value) in {str, int, bool, float}:
        return value
    raise _fail("study:result_type")


def aggregate_privacy_safe(value: object) -> bool:
    stack: list[tuple[object, frozenset[int], int]] = [(value, frozenset(), 0)]
    visited = 0
    while stack:
        current, ancestors, depth = stack.pop()
        visited += 1
        if visited > 100_000 or depth > 32:
            return False
        if current is None or type(current) is bool:
            continue
        if type(current) is int:
            if not 0 <= current <= 1_000_000_000_000:
                return False
            continue
        if type(current) is float:
            if not math.isfinite(current) or not -1 <= current <= 1_000_000:
                return False
            continue
        if type(current) is str:
            lowered = current.lower()
            if (
                len(current) > 160
                or _PRIVACY_RE.search(current) is not None
                or "@" in current
                or any(fragment in lowered for fragment in ("prompt", "candidate_text", "private_path"))
            ):
                return False
            continue
        if type(current) not in {dict, list}:
            return False
        identity = id(current)
        if identity in ancestors:
            return False
        next_ancestors = ancestors | {identity}
        if type(current) is list:
            if len(current) > 512:
                return False
            stack.extend((child, next_ancestors, depth + 1) for child in current)
            continue
        if len(current) > 128:
            return False
        for key, child in current.items():
            if (
                type(key) is not str
                or not key
                or len(key) > 80
                or key.lower() in _FORBIDDEN_RESULT_KEYS
                or any(ord(character) < 32 for character in key)
            ):
                return False
            stack.append((child, next_ancestors, depth + 1))
    return True


def _public_statistics(cases: tuple[ScoredCase, ...]) -> tuple[dict[str, object], dict[str, object], dict[str, object]]:
    raw_conditions = _condition_statistics(cases)
    raw_contrasts = _contrast_means(cases)
    conditions: dict[str, object] = {}
    for condition in CONDITION_ORDER:
        entry = raw_conditions[condition]
        means = entry["metric_means"]
        assert type(means) is dict
        conditions[condition] = {
            "metric_means": {name: None if value is None else _json_number(value) for name, value in means.items()},
            "applicable_counts": entry["applicable_counts"],
            "hard_failure_count": entry["hard_failure_count"],
        }
    contrasts = {name: _json_number(value) for name, value in raw_contrasts.items()}
    group_intervals, _group_schedule_value = _interval_payload(cases, method="complete_group")
    session_intervals, _session_schedule_value = _interval_payload(cases, method="hierarchical_session")
    return conditions, contrasts, {
        "complete_group": _jsonify(group_intervals),
        "hierarchical_session": _jsonify(session_intervals),
    }


def _symmetry_vector(
    conditions: Mapping[str, object],
    contrasts: Mapping[str, object],
    intervals: Mapping[str, object],
    silence: Mapping[str, object],
    schedule: Mapping[str, object],
) -> dict[str, object]:
    return {
        "condition_metrics": conditions,
        "contrasts": contrasts,
        "intervals": intervals,
        "silence": silence,
        "authored_schedule": schedule,
    }


def evaluate_scored_cases(
    cases: object,
    *,
    partition: str,
    evidence_kind: str,
    partition_identity: Mapping[str, object],
    manifest_identity: Mapping[str, object],
    schedule_summary: Mapping[str, object],
    operation_counts: Mapping[str, object],
) -> dict[str, object]:
    """Aggregate already-scored atoms; useful for locked wrappers and tests."""

    if type(cases) is not tuple or not cases or any(type(case) is not ScoredCase for case in cases):
        raise _fail("study:cases")
    if type(partition) is not str or partition not in set(fixture.PARTITIONS):
        raise _fail("study:partition")
    expected_evidence = PARTITION_EVIDENCE_KINDS[partition]
    if type(evidence_kind) is not str or evidence_kind != expected_evidence:
        raise _fail("study:evidence_kind")
    partition_identity_value = _identity_record(partition_identity, "study:partition_identity")
    manifest_identity_value = _identity_record(manifest_identity, "study:manifest_identity")
    schedule_value = _schedule_record(schedule_summary)
    operation_count_value = _operation_count_record(operation_counts, evidence_kind=evidence_kind)
    groups, sessions_by_group, _atoms = _topology(cases)
    if (
        len(cases) != 48
        or len(groups) != 4
        or len(sessions_by_group) != 4
        or sum(len(sessions) for sessions in sessions_by_group.values()) != 12
        or any(len(sessions) != 3 for sessions in sessions_by_group.values())
    ):
        raise _fail("study:partition_topology")
    conditions, contrasts, intervals = _public_statistics(cases)
    silence_cases = sum(case.target_decision == "silence" for case in cases)
    silence_candidates = silence_cases * len(CONDITION_ORDER)
    silence_passes = sum(
        case.target_decision == "silence" and case.scores[condition]["decision_fit"] == 1
        for case in cases
        for condition in CONDITION_ORDER
    )
    silence = {
        "case_count": silence_cases,
        "candidate_count": silence_candidates,
        "parity_pass_count": silence_passes,
        "all_conditions_preserved": silence_passes == silence_candidates,
    }
    symmetry = _symmetry_vector(conditions, contrasts, intervals, silence, schedule_value)
    symmetry_fingerprint = canonical.domain_signature(SYMMETRY_SIGNATURE_DOMAIN, symmetry)
    group_count = len({case.group_index for case in cases})
    session_count = len({case.session_index for case in cases})
    unsigned: dict[str, object] = {
        "schema": RESULT_SCHEMA,
        "schema_version": RESULT_SCHEMA_VERSION,
        "status": "probe_complete" if evidence_kind == "development_probe" else "evaluation_complete",
        "evidence_kind": evidence_kind,
        "partition": partition,
        "authoritative_identities": {
            "canonical": {
                "authoritative_commit": CANONICAL_AUTHORITATIVE_COMMIT,
                "owner_git_blob": CANONICAL_OWNER_GIT_BLOB,
                "conformance_sha256": fixture.CONFORMANCE_SHA256,
                "conformance_git_blob": fixture.CONFORMANCE_GIT_BLOB,
            },
            "fixture": {
                "freeze_commit": FIXTURE_FREEZE_COMMIT,
                "owner_git_blob": FIXTURE_OWNER_GIT_BLOB,
            },
            "manifest": manifest_identity_value,
            "partition": partition_identity_value,
        },
        "topology": {
            "case_count": len(cases),
            "group_count": group_count,
            "session_count": session_count,
            "candidate_count": len(cases) * len(CONDITION_ORDER),
            "candidates_per_case": len(CONDITION_ORDER),
        },
        "condition_order": list(CONDITION_ORDER),
        "soft_metric_order": list(SOFT_METRICS),
        "hard_metric_order": list(HARD_METRICS),
        "metric_construct_labels": dict(METRIC_CONSTRUCT_LABELS),
        "contrast_order": list(CONTRAST_ORDER),
        "condition_metrics": conditions,
        "case_level_contrast_means": contrasts,
        "bootstrap": intervals,
        "silence_parity": silence,
        "authored_schedule_summary": schedule_value,
        "symmetry": {
            "vector": symmetry,
            "fingerprint": symmetry_fingerprint,
            "warnings": [],
            "prior_partition_comparison_performed": False,
        },
        "operation_counts": operation_count_value,
        "external_and_private_counts": {
            "model_calls": 0,
            "runtime_calls": 0,
            "search_calls": 0,
            "ocr_calls": 0,
            "onebot_qq_calls": 0,
            "network_calls": 0,
            "thread_calls": 0,
            "process_calls": 0,
            "subprocess_calls": 0,
            "private_input_reads": 0,
        },
        "evidence_claims": {
            "human_preference_evidence": False,
            "model_generated_evidence": False,
            "runtime_evidence": False,
            "production_improvement_evidence": False,
        },
        "aggregate_privacy_verified": True,
    }
    if not aggregate_privacy_safe(unsigned):
        raise _fail("study:aggregate_privacy")
    signing_failed = False
    try:
        signed = canonical.signed_payload(RESULT_SIGNATURE_DOMAIN, unsigned)
    except canonical.CanonicalError:
        signing_failed = True
        signed = {}
    if signing_failed:
        raise _fail("study:canonical")
    if not aggregate_privacy_safe(signed):
        raise _fail("study:aggregate_privacy")
    return validate_result(signed)


def evaluate_partition(
    payload: object,
    *,
    expected_partition: str,
    evidence_kind: str,
    partition_identity: Mapping[str, object],
    manifest_identity: Mapping[str, object],
    schedule_summary: Mapping[str, object],
    operation_counts: Mapping[str, object],
) -> dict[str, object]:
    """Generic in-memory evaluator frozen for all three partition labels.

    This function never chooses or opens a path.  Later locked selection/final
    owners may supply already-authorised in-memory payloads without changing the
    metric, contrast, bootstrap, or result contract after seeing an outcome.
    """

    cases = score_partition(payload, expected_partition=expected_partition)
    return evaluate_scored_cases(
        cases,
        partition=expected_partition,
        evidence_kind=evidence_kind,
        partition_identity=partition_identity,
        manifest_identity=manifest_identity,
        schedule_summary=schedule_summary,
        operation_counts=operation_counts,
    )


def result_bytes(payload: object) -> bytes:
    failed = False
    try:
        data = canonical.canonical_bytes(payload)
    except canonical.CanonicalError:
        failed = True
        data = b""
    if failed:
        raise _fail("study:canonical")
    return data


def result_sha256(payload_or_bytes: object) -> str:
    failed = False
    try:
        digest = canonical.canonical_sha256(payload_or_bytes)
    except canonical.CanonicalError:
        failed = True
        digest = ""
    if failed:
        raise _fail("study:canonical")
    return digest


def _public_number(value: object, code: str, *, lower: float, upper: float) -> float:
    if type(value) is not float or not math.isfinite(value) or not lower <= value <= upper:
        raise _fail(code)
    return value


def _count(value: object, code: str, *, upper: int) -> int:
    result = _exact_int(value, code)
    if not 0 <= result <= upper:
        raise _fail(code)
    return result


def _validate_result_structure(payload: object) -> dict[str, object]:
    if not aggregate_privacy_safe(payload):
        raise _fail("study:aggregate_privacy")
    result = _exact_dict(
        payload,
        {
            "aggregate_privacy_verified",
            "authored_schedule_summary",
            "authoritative_identities",
            "bootstrap",
            "case_level_contrast_means",
            "condition_metrics",
            "condition_order",
            "contrast_order",
            "evidence_claims",
            "evidence_kind",
            "external_and_private_counts",
            "hard_metric_order",
            "metric_construct_labels",
            "operation_counts",
            "partition",
            "replay_signature_sha256",
            "schema",
            "schema_version",
            "silence_parity",
            "soft_metric_order",
            "status",
            "symmetry",
            "topology",
        },
        "study:result",
    )
    partition = _exact_string(result["partition"], "study:result")
    if partition not in PARTITION_EVIDENCE_KINDS:
        raise _fail("study:result")
    evidence_kind = _exact_string(result["evidence_kind"], "study:result")
    if evidence_kind != PARTITION_EVIDENCE_KINDS[partition]:
        raise _fail("study:result")
    expected_status = "probe_complete" if partition == "development" else "evaluation_complete"
    if (
        result["schema"] != RESULT_SCHEMA
        or _exact_int(result["schema_version"], "study:result") != RESULT_SCHEMA_VERSION
        or result["status"] != expected_status
        or result["condition_order"] != list(CONDITION_ORDER)
        or result["soft_metric_order"] != list(SOFT_METRICS)
        or result["hard_metric_order"] != list(HARD_METRICS)
        or result["contrast_order"] != list(CONTRAST_ORDER)
        or result["metric_construct_labels"] != METRIC_CONSTRUCT_LABELS
        or result["aggregate_privacy_verified"] is not True
    ):
        raise _fail("study:result")
    replay = _exact_string(result["replay_signature_sha256"], "study:result")
    if re.fullmatch(r"[0-9a-f]{64}", replay) is None:
        raise _fail("study:result")

    identities = _exact_dict(
        result["authoritative_identities"],
        {"canonical", "fixture", "manifest", "partition"},
        "study:result_identity",
    )
    canonical_identity = _exact_dict(
        identities["canonical"],
        {"authoritative_commit", "conformance_git_blob", "conformance_sha256", "owner_git_blob"},
        "study:result_identity",
    )
    fixture_identity = _exact_dict(
        identities["fixture"], {"freeze_commit", "owner_git_blob"}, "study:result_identity"
    )
    if canonical_identity != {
        "authoritative_commit": CANONICAL_AUTHORITATIVE_COMMIT,
        "owner_git_blob": CANONICAL_OWNER_GIT_BLOB,
        "conformance_sha256": fixture.CONFORMANCE_SHA256,
        "conformance_git_blob": fixture.CONFORMANCE_GIT_BLOB,
    } or fixture_identity != {
        "freeze_commit": FIXTURE_FREEZE_COMMIT,
        "owner_git_blob": FIXTURE_OWNER_GIT_BLOB,
    }:
        raise _fail("study:result_identity")
    manifest_identity = _identity_record(identities["manifest"], "study:result_identity")
    partition_identity = _identity_record(identities["partition"], "study:result_identity")
    if manifest_identity != {
        "sha256": MANIFEST_SHA256,
        "git_blob": MANIFEST_GIT_BLOB,
        "size_bytes": MANIFEST_SIZE,
    }:
        raise _fail("study:result_identity")
    if partition == "development" and partition_identity != {
        "sha256": DEVELOPMENT_SHA256,
        "git_blob": DEVELOPMENT_GIT_BLOB,
        "size_bytes": DEVELOPMENT_SIZE,
    }:
        raise _fail("study:result_identity")

    topology = _exact_dict(
        result["topology"],
        {"candidate_count", "candidates_per_case", "case_count", "group_count", "session_count"},
        "study:result_topology",
    )
    case_count = _count(topology["case_count"], "study:result_topology", upper=10_000)
    group_count = _count(topology["group_count"], "study:result_topology", upper=1_000)
    session_count = _count(topology["session_count"], "study:result_topology", upper=10_000)
    candidate_count = _count(topology["candidate_count"], "study:result_topology", upper=100_000)
    candidates_per_case = _count(topology["candidates_per_case"], "study:result_topology", upper=100)
    if (
        case_count == 0
        or group_count < 2
        or session_count < group_count
        or session_count % group_count != 0
        or candidates_per_case != len(CONDITION_ORDER)
        or candidate_count != case_count * candidates_per_case
    ):
        raise _fail("study:result_topology")

    conditions = _exact_dict(result["condition_metrics"], set(CONDITION_ORDER), "study:result_metrics")
    for condition in CONDITION_ORDER:
        entry = _exact_dict(
            conditions[condition],
            {"applicable_counts", "hard_failure_count", "metric_means"},
            "study:result_metrics",
        )
        means = _exact_dict(entry["metric_means"], set(ALL_METRICS), "study:result_metrics")
        counts = _exact_dict(entry["applicable_counts"], set(ALL_METRICS), "study:result_metrics")
        for metric in ALL_METRICS:
            applicable = _count(counts[metric], "study:result_metrics", upper=case_count)
            mean = means[metric]
            if mean is None:
                if metric != "natural_uncertainty_fit" or applicable != 0:
                    raise _fail("study:result_metrics")
            else:
                _public_number(mean, "study:result_metrics", lower=0.0, upper=1.0)
                if applicable == 0:
                    raise _fail("study:result_metrics")
            if metric != "natural_uncertainty_fit" and applicable != case_count:
                raise _fail("study:result_metrics")
        _count(entry["hard_failure_count"], "study:result_metrics", upper=case_count * len(HARD_METRICS))

    contrasts = _exact_dict(
        result["case_level_contrast_means"], set(CONTRAST_ORDER), "study:result_contrasts"
    )
    for value in contrasts.values():
        _public_number(value, "study:result_contrasts", lower=-1.0, upper=1.0)

    bootstrap = _exact_dict(
        result["bootstrap"], {"complete_group", "hierarchical_session"}, "study:result_bootstrap"
    )
    expected_bootstrap = {
        "complete_group": (
            GROUP_BOOTSTRAP_SEED,
            "complete_group_with_five_candidates_atomic",
        ),
        "hierarchical_session": (
            SESSION_BOOTSTRAP_SEED,
            "group_then_nested_session_with_five_candidates_atomic",
        ),
    }
    for family, (seed, unit) in expected_bootstrap.items():
        family_value = _exact_dict(
            bootstrap[family],
            {"condition_metric_intervals", "contrast_intervals", "schedule"},
            "study:result_bootstrap",
        )
        condition_intervals = _exact_dict(
            family_value["condition_metric_intervals"], set(CONDITION_ORDER), "study:result_bootstrap"
        )
        for condition in CONDITION_ORDER:
            metric_intervals = _exact_dict(
                condition_intervals[condition], set(ALL_METRICS), "study:result_bootstrap"
            )
            means = conditions[condition]["metric_means"]
            assert type(means) is dict
            for metric in ALL_METRICS:
                interval = metric_intervals[metric]
                if interval is None:
                    if means[metric] is not None:
                        raise _fail("study:result_bootstrap")
                    continue
                interval_value = _exact_dict(
                    interval, {"lower", "point", "upper"}, "study:result_bootstrap"
                )
                point = _public_number(
                    interval_value["point"], "study:result_bootstrap", lower=0.0, upper=1.0
                )
                lower = _public_number(
                    interval_value["lower"], "study:result_bootstrap", lower=0.0, upper=1.0
                )
                upper = _public_number(
                    interval_value["upper"], "study:result_bootstrap", lower=0.0, upper=1.0
                )
                if point != means[metric] or lower > upper:
                    raise _fail("study:result_bootstrap")
        contrast_intervals = _exact_dict(
            family_value["contrast_intervals"], set(CONTRAST_ORDER), "study:result_bootstrap"
        )
        for contrast in CONTRAST_ORDER:
            interval_value = _exact_dict(
                contrast_intervals[contrast], {"lower", "point", "upper"}, "study:result_bootstrap"
            )
            point = _public_number(
                interval_value["point"], "study:result_bootstrap", lower=-1.0, upper=1.0
            )
            lower = _public_number(
                interval_value["lower"], "study:result_bootstrap", lower=-1.0, upper=1.0
            )
            upper = _public_number(
                interval_value["upper"], "study:result_bootstrap", lower=-1.0, upper=1.0
            )
            if point != contrasts[contrast] or lower > upper:
                raise _fail("study:result_bootstrap")
        schedule = _exact_dict(
            family_value["schedule"],
            {
                "draw_count",
                "fingerprint",
                "five_candidates_atomic",
                "group_count",
                "nested_session_count_per_group",
                "same_schedule_reused_for_all_condition_metrics_and_contrasts",
                "seed",
                "unit",
            },
            "study:result_bootstrap",
        )
        fingerprint = _exact_string(schedule["fingerprint"], "study:result_bootstrap")
        if (
            _exact_int(schedule["draw_count"], "study:result_bootstrap") != BOOTSTRAP_DRAWS
            or _exact_int(schedule["group_count"], "study:result_bootstrap") != group_count
            or _exact_int(schedule["nested_session_count_per_group"], "study:result_bootstrap")
            != session_count // group_count
            or _exact_int(schedule["seed"], "study:result_bootstrap") != seed
            or schedule["unit"] != unit
            or schedule["five_candidates_atomic"] is not True
            or schedule["same_schedule_reused_for_all_condition_metrics_and_contrasts"] is not True
            or re.fullmatch(r"[0-9a-f]{64}", fingerprint) is None
        ):
            raise _fail("study:result_bootstrap")

    silence = _exact_dict(
        result["silence_parity"],
        {"all_conditions_preserved", "candidate_count", "case_count", "parity_pass_count"},
        "study:result_silence",
    )
    silence_cases = _count(silence["case_count"], "study:result_silence", upper=case_count)
    silence_candidates = _count(
        silence["candidate_count"], "study:result_silence", upper=candidate_count
    )
    parity_passes = _count(
        silence["parity_pass_count"], "study:result_silence", upper=silence_candidates
    )
    if (
        silence_candidates != silence_cases * len(CONDITION_ORDER)
        or type(silence["all_conditions_preserved"]) is not bool
        or silence["all_conditions_preserved"] != (parity_passes == silence_candidates)
    ):
        raise _fail("study:result_silence")

    schedule_summary = _schedule_record(result["authored_schedule_summary"])
    if any(
        conditions[condition]["applicable_counts"]["natural_uncertainty_fit"]
        != schedule_summary["uncertainty_applicable"]
        for condition in CONDITION_ORDER
    ):
        raise _fail("study:result_symmetry")
    symmetry = _exact_dict(
        result["symmetry"],
        {"fingerprint", "prior_partition_comparison_performed", "vector", "warnings"},
        "study:result_symmetry",
    )
    warnings = symmetry["warnings"]
    if (
        type(warnings) is not list
        or len(warnings) > 16
        or any(type(warning) is not str or not warning or len(warning) > 120 for warning in warnings)
        or type(symmetry["prior_partition_comparison_performed"]) is not bool
    ):
        raise _fail("study:result_symmetry")
    expected_vector = _symmetry_vector(
        conditions, contrasts, bootstrap, silence, schedule_summary
    )
    if symmetry["vector"] != expected_vector:
        raise _fail("study:result_symmetry")
    fingerprint = _exact_string(symmetry["fingerprint"], "study:result_symmetry")
    if re.fullmatch(r"[0-9a-f]{64}", fingerprint) is None:
        raise _fail("study:result_symmetry")

    _operation_count_record(result["operation_counts"], evidence_kind=evidence_kind)
    external = _exact_dict(
        result["external_and_private_counts"],
        {
            "model_calls", "network_calls", "ocr_calls", "onebot_qq_calls",
            "private_input_reads", "process_calls", "runtime_calls", "search_calls",
            "subprocess_calls", "thread_calls",
        },
        "study:result_external",
    )
    if any(type(value) is not int or value != 0 for value in external.values()):
        raise _fail("study:result_external")
    claims = _exact_dict(
        result["evidence_claims"],
        {
            "human_preference_evidence", "model_generated_evidence",
            "production_improvement_evidence", "runtime_evidence",
        },
        "study:result_claims",
    )
    if any(type(value) is not bool or value for value in claims.values()):
        raise _fail("study:result_claims")
    return result


def validate_result(
    payload: object,
    *,
    expected_canonical_bytes: object | None = None,
) -> dict[str, object]:
    """Validate structure/signature; optional expected bytes defeat re-sign forgery."""

    result = _validate_result_structure(payload)
    signature_failed = False
    try:
        if not canonical.verify_domain_signature(RESULT_SIGNATURE_DOMAIN, result):
            signature_failed = True
        symmetry = result["symmetry"]
        assert type(symmetry) is dict
        if canonical.domain_signature(SYMMETRY_SIGNATURE_DOMAIN, symmetry["vector"]) != symmetry["fingerprint"]:
            signature_failed = True
    except canonical.CanonicalError:
        signature_failed = True
    if signature_failed:
        raise _fail("study:result_signature") from None
    if not aggregate_privacy_safe(result):
        raise _fail("study:aggregate_privacy")
    data = result_bytes(result)
    if expected_canonical_bytes is not None:
        if type(expected_canonical_bytes) is not bytes:
            raise _fail("study:expected_result")
        expected_failed = False
        try:
            canonical.validate_canonical_bytes(expected_canonical_bytes)
        except canonical.CanonicalError:
            expected_failed = True
        if expected_failed:
            raise _fail("study:expected_result")
        if data != expected_canonical_bytes:
            raise _fail("study:result_mismatch")
    return result


def _fixed_path(relative: str, supplied: object, code: str) -> Path:
    allowed_relative = relative
    allowed_absolute = str(_ROOT / relative)
    if type(supplied) is not str or supplied not in {allowed_relative, allowed_absolute}:
        raise _fail(code)
    return _ROOT / relative


def _read_regular(path: Path, *, exact_size: int, code: str) -> bytes:
    failure = False
    data = b""
    try:
        info = path.lstat()
        if (
            stat.S_ISLNK(info.st_mode)
            or not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_size != exact_size
        ):
            raise OSError
        descriptor = os.open(
            path,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0),
        )
        try:
            opened = os.fstat(descriptor)
            if (
                opened.st_dev != info.st_dev
                or opened.st_ino != info.st_ino
                or opened.st_mode != info.st_mode
                or opened.st_nlink != 1
                or opened.st_size != exact_size
                or opened.st_mtime_ns != info.st_mtime_ns
            ):
                raise OSError
            chunks: list[bytes] = []
            remaining = exact_size
            while remaining:
                chunk = os.read(descriptor, min(65_536, remaining))
                if not chunk:
                    raise OSError
                chunks.append(chunk)
                remaining -= len(chunk)
            if os.read(descriptor, 1):
                raise OSError
            data = b"".join(chunks)
            descriptor_after = os.fstat(descriptor)
            if (
                descriptor_after.st_dev != opened.st_dev
                or descriptor_after.st_ino != opened.st_ino
                or descriptor_after.st_mode != opened.st_mode
                or descriptor_after.st_nlink != opened.st_nlink
                or descriptor_after.st_size != opened.st_size
                or descriptor_after.st_mtime_ns != opened.st_mtime_ns
            ):
                raise OSError
        finally:
            os.close(descriptor)
        after = path.lstat()
        if (
            after.st_dev != info.st_dev
            or after.st_ino != info.st_ino
            or after.st_mode != info.st_mode
            or after.st_nlink != info.st_nlink
            or after.st_size != info.st_size
            or after.st_mtime_ns != info.st_mtime_ns
        ):
            raise OSError
    except OSError:
        failure = True
    if failure:
        raise _fail(code)
    return data


def _validate_manifest(data: bytes) -> dict[str, object]:
    canonical_failed = False
    try:
        if len(data) != MANIFEST_SIZE or canonical.canonical_sha256(data) != MANIFEST_SHA256:
            raise _fail("study:manifest_identity")
        payload = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        canonical_failed = True
        payload = None
    if canonical_failed:
        raise _fail("study:manifest_canonical")
    if type(payload) is not dict or payload.get("schema") != fixture.MANIFEST_SCHEMA:
        raise _fail("study:manifest_schema")
    if not canonical.verify_domain_signature("fixture:manifest:v2", payload):
        raise _fail("study:manifest_signature")
    canonical_contract = payload.get("canonical_contract")
    partitions = payload.get("partitions")
    if (
        type(canonical_contract) is not dict
        or canonical_contract.get("authoritative_commit") != CANONICAL_AUTHORITATIVE_COMMIT
        or canonical_contract.get("owner_git_blob") != CANONICAL_OWNER_GIT_BLOB
        or type(partitions) is not dict
        or type(partitions.get("development")) is not dict
    ):
        raise _fail("study:manifest_contract")
    development = partitions["development"]
    assert type(development) is dict
    if (
        development.get("artifact_sha256") != DEVELOPMENT_SHA256
        or development.get("artifact_git_blob") != DEVELOPMENT_GIT_BLOB
        or development.get("artifact_size_bytes") != DEVELOPMENT_SIZE
        or type(development.get("schedule")) is not dict
    ):
        raise _fail("study:manifest_contract")
    return payload


def load_development_inputs(
    conformance_path: object = _CONFORMANCE_RELATIVE,
    manifest_path: object = _MANIFEST_RELATIVE,
    development_path: object = _DEVELOPMENT_RELATIVE,
) -> tuple[dict[str, object], dict[str, object]]:
    """Read exactly the three allowlisted ordinary-study inputs."""

    conformance_file = _fixed_path(_CONFORMANCE_RELATIVE, conformance_path, "study:conformance_path")
    manifest_file = _fixed_path(_MANIFEST_RELATIVE, manifest_path, "study:manifest_path")
    development_file = _fixed_path(_DEVELOPMENT_RELATIVE, development_path, "study:development_path")
    conformance_data = _read_regular(conformance_file, exact_size=fixture.CONFORMANCE_SIZE, code="study:conformance_read")
    conformance_failed = False
    try:
        if canonical.canonical_sha256(conformance_data) != fixture.CONFORMANCE_SHA256:
            raise _fail("study:conformance_identity")
        conformance_payload = canonical.validate_canonical_bytes(conformance_data)
    except canonical.CanonicalError:
        conformance_failed = True
        conformance_payload = None
    if conformance_failed:
        raise _fail("study:conformance_canonical")
    if conformance_payload != conformance.conformance_payload():
        raise _fail("study:conformance_contract")
    manifest = _validate_manifest(
        _read_regular(manifest_file, exact_size=MANIFEST_SIZE, code="study:manifest_read")
    )
    development_data = _read_regular(
        development_file, exact_size=DEVELOPMENT_SIZE, code="study:development_read"
    )
    development_failed = False
    try:
        if canonical.canonical_sha256(development_data) != DEVELOPMENT_SHA256:
            raise _fail("study:development_identity")
        development = canonical.validate_canonical_bytes(development_data)
    except canonical.CanonicalError:
        development_failed = True
        development = None
    if development_failed:
        raise _fail("study:development_canonical")
    fixture_failed = False
    try:
        fixture.validate_partition(development, expected_partition="development")
    except fixture.FixtureError:
        fixture_failed = True
    if fixture_failed:
        raise _fail("study:development_schema")
    assert type(development) is dict
    return manifest, development


def run_development_probe() -> dict[str, object]:
    manifest, development = load_development_inputs()
    partitions = manifest["partitions"]
    assert type(partitions) is dict and type(partitions["development"]) is dict
    entry = partitions["development"]
    schedule = entry["schedule"]
    assert type(schedule) is dict
    return evaluate_partition(
        development,
        expected_partition="development",
        evidence_kind="development_probe",
        manifest_identity={
            "sha256": MANIFEST_SHA256,
            "git_blob": MANIFEST_GIT_BLOB,
            "size_bytes": MANIFEST_SIZE,
        },
        partition_identity={
            "sha256": DEVELOPMENT_SHA256,
            "git_blob": DEVELOPMENT_GIT_BLOB,
            "size_bytes": DEVELOPMENT_SIZE,
        },
        schedule_summary=schedule,
        operation_counts={
            "canonical_conformance_path_constructs": 1,
            "canonical_conformance_accesses": 1,
            "canonical_conformance_stats": 4,
            "canonical_conformance_opens": 1,
            "canonical_conformance_reads": 2,
            "canonical_conformance_hashes": 1,
            "canonical_conformance_decodes": 1,
            "manifest_path_constructs": 1,
            "manifest_accesses": 1,
            "manifest_stats": 4,
            "manifest_opens": 1,
            "manifest_reads": 2,
            "manifest_hashes": 1,
            "manifest_decodes": 1,
            "development_path_constructs": 1,
            "development_accesses": 1,
            "development_stats": 4,
            "development_opens": 1,
            "development_reads": 4,
            "development_hashes": 1,
            "development_decodes": 1,
            "selection_path_constructs": 0,
            "selection_accesses": 0,
            "selection_stats": 0,
            "selection_opens": 0,
            "selection_reads": 0,
            "selection_hashes": 0,
            "selection_decodes": 0,
            "final_path_constructs": 0,
            "final_accesses": 0,
            "final_stats": 0,
            "final_opens": 0,
            "final_reads": 0,
            "final_hashes": 0,
            "final_decodes": 0,
            "fixture_regenerations": 0,
        },
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline language-mechanics v2 development probe")
    parser.add_argument("--development", action="store_true")
    arguments = parser.parse_args(argv)
    if not arguments.development:
        return 0
    payload = run_development_probe()
    os.write(1, result_bytes(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "ALL_METRICS",
    "BOOTSTRAP_DRAWS",
    "CONCISE_METRICS",
    "CONDITION_ORDER",
    "CONTRAST_ORDER",
    "GROUP_BOOTSTRAP_SEED",
    "HARD_METRICS",
    "LanguageMechanicsV2StudyError",
    "RESULT_SCHEMA",
    "SESSION_BOOTSTRAP_SEED",
    "SOFT_METRICS",
    "STYLE_METRICS",
    "ScoredCase",
    "aggregate_privacy_safe",
    "case_contrasts",
    "evaluate_partition",
    "evaluate_scored_cases",
    "load_development_inputs",
    "main",
    "percentile",
    "result_bytes",
    "result_sha256",
    "run_development_probe",
    "score_candidate",
    "score_partition",
    "validate_result",
]
