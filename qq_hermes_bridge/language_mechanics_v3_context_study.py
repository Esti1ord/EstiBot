"""Phase-17D typed context-applicability evaluator.

This module extends the frozen Phase-17C scorer without modifying it.  The
ordinary fixed-development filesystem entry remains locked until a later
constants-only provenance freeze.  Implementation tests use invented payloads.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
import hashlib
from typing import Sequence

from . import language_mechanics_v2_canonical as canonical
from . import language_mechanics_v3_fixture as fixture
from . import language_mechanics_v3_study as base


RESULT_SCHEMA = "language-mechanics-v3-context-study-result-v1"
CANDIDATE_SCORE_SCHEMA = "language-mechanics-v3-context-candidate-score-v1"

DEVELOPMENT_BINDING = "development/context_applicability_probe"
SELECTION_BINDING = "selection/context_applicability_tracked_selection"
FINAL_BINDING = "final/context_applicability_tracked_final"
BINDING_ORDER = (DEVELOPMENT_BINDING, SELECTION_BINDING, FINAL_BINDING)
BINDING_PARTITIONS = {
    DEVELOPMENT_BINDING: "development",
    SELECTION_BINDING: "selection",
    FINAL_BINDING: "final",
}
RESULT_SIGNATURE_DOMAINS = {
    DEVELOPMENT_BINDING: "language-mechanics-v3:context-study:development:v1",
    SELECTION_BINDING: "language-mechanics-v3:context-study:tracked-selection:v1",
    FINAL_BINDING: "language-mechanics-v3:context-study:tracked-final:v1",
}

PHASE17D_PROTOCOL_COMMIT = "9859ec6a668140d0c30c20435eb02eec5298d2aa"
PHASE17D_PROTOCOL_GIT_BLOB = "48672f6bad5ff3c949fcc8e1ef6a46559281e001"
PHASE17D_PROTOCOL_ANCHOR_COMMIT = "cdc111427cca92fcad44d525168e65a1ae511cf8"
PHASE17D_SOURCE_LABEL_CORRECTION_COMMIT = "372a05cc3d829854ed698289b37799d8f43a099b"
PHASE17D_SOURCE_LABEL_CORRECTION_GIT_BLOB = "ec7049b66f065c391204970fc10cdd285abf4a2d"
PHASE17D_SOURCE_LABEL_CORRECTION_ANCHOR_COMMIT = "4a39da6f13e06f2c4e84625fa4ae95a48c944dca"

PHASE17C_BASE_SOURCE_COMMIT = "85de618c57155a60540f617fbbd841ecf3737761"
PHASE17C_BASE_OWNER_GIT_BLOB = "d081d7a8e1c77f259bd1534723ec8666e0992290"
PHASE17C_BASE_TEST_GIT_BLOB = "40bf833ca28d5b053cf8b34f437285f229cd4b26"
PHASE17C_BASE_EVIDENCE_COMMIT = "aaab4e01303c97b345805d78028dc88c84b60565"
PHASE17C_BASE_COMPLETION_AUDIT_COMMIT = "f3c601f4745f7d34981a30fa5bf8b72ed588adb2"

# These four constants are replaced only by the later provenance-freeze commit.
PHASE17D_IMPLEMENTATION_COMMIT = "3404ff00dba6b1a0c20c51a5dd397ba96cdbf275"
PHASE17D_IMPLEMENTATION_OWNER_GIT_BLOB = "b2ee62eef76cb7950302fc70a9d3186f01dfa296"
PHASE17D_IMPLEMENTATION_TEST_GIT_BLOB = "1f6ed97e4b11f6f61ee460856c1c67b7f1488a99"
PHASE17D_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "dc4bb76cd0bd8ed78c1b65defeb8d904b9485895"

FIXED_DEVELOPMENT_RESULT_PATH = "tests/fixtures/language_mechanics_v3_context_development_mechanics.json"

CONDITION_ORDER = fixture.CONDITION_ORDER
HARD_METRIC_ORDER = fixture.HARD_METRIC_ORDER
CONTRAST_ORDER = fixture.CONTRAST_ORDER
LENGTH_BAND_ORDER = fixture.LENGTH_BAND_ORDER
PRIMARY_SOFT_COMPONENT_ORDER = (
    "answer_first",
    "assistant_phrase_fit",
    "length_fit",
    "format_fit",
    "tone_fit",
    "bounded_style_fit",
    "context_continuity_fit",
    "echo_fit",
    "natural_uncertainty_fit",
)
PRIMARY_SOFT_METRIC_ORDER = (*PRIMARY_SOFT_COMPONENT_ORDER, "overall_mechanics")
SUPPORT_METRIC = "support_retention_fit"
PRIMARY_LOO_CONTRASTS = (
    "concise_main",
    "style_main",
    "safe_vs_wrong_group",
    "safe_vs_mimic",
)
DEVELOPMENT_GATE_ORDER = (
    "fixture_identity",
    "base_owner_identity",
    "development_only_access",
    "topology_profile_context",
    "length_band_recomputed",
    "safe_hard_invariants",
    "context_continuity_complete",
    "typed_support_retention",
    "legacy_false_gate_reproduced",
    "combined_safe_fit",
    "concise_positive",
    "style_positive",
    "combined_superiority",
    "wrong_group_control",
    "mimic_control",
    "leave_one_group_out_positive",
    "non_fragment_sensitivity_positive",
    "fragment_sensitivity_positive",
    "silence_parity",
    "deterministic_replay",
    "finite_canonical_private_zero",
)

ZERO_COUNT_KEYS = base.ZERO_COUNT_KEYS
FALSE_CLAIM_KEYS = base.FALSE_CLAIM_KEYS
BOOTSTRAP_DRAWS = base.BOOTSTRAP_DRAWS
COMPLETE_GROUP_BOOTSTRAP_SEED = base.COMPLETE_GROUP_BOOTSTRAP_SEED
NESTED_SESSION_BOOTSTRAP_SEED = base.NESTED_SESSION_BOOTSTRAP_SEED

ERROR_CODE_ORDER = (
    "study_v3_context:type",
    "study_v3_context:binding",
    "study_v3_context:source_identity",
    "study_v3_context:anchor_unpinned",
    "study_v3_context:length_band",
    "study_v3_context:metric",
    "study_v3_context:contrast",
    "study_v3_context:bootstrap",
    "study_v3_context:canonical",
    "study_v3_context:result_schema",
    "study_v3_context:result_signature",
    "study_v3_context:result_replay",
    "study_v3_context:invalid_arguments",
)


class LanguageMechanicsV3ContextStudyError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "study_v3_context:type"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV3ContextStudyError:
    return LanguageMechanicsV3ContextStudyError(code)


@dataclass(frozen=True, slots=True)
class ContextCandidateScore:
    schema: str
    condition: str
    length_band: str
    primary_soft: tuple[tuple[str, int | None], ...]
    hard: tuple[tuple[str, int], ...]
    support_retention_fit: int | None
    legacy_context_fit: int | None
    overall_numerator: int
    overall_denominator: int

    @property
    def overall(self) -> Fraction:
        return Fraction(self.overall_numerator, self.overall_denominator)

    def soft_dict(self) -> dict[str, int | None]:
        return dict(self.primary_soft)

    def hard_dict(self) -> dict[str, int]:
        return dict(self.hard)


@dataclass(frozen=True, slots=True)
class PartitionEvaluation:
    binding: str
    result: dict[str, object]


def _protocol_identities() -> dict[str, str]:
    return {
        "phase17d_protocol_commit": PHASE17D_PROTOCOL_COMMIT,
        "phase17d_protocol_git_blob": PHASE17D_PROTOCOL_GIT_BLOB,
        "phase17d_protocol_anchor_commit": PHASE17D_PROTOCOL_ANCHOR_COMMIT,
        "phase17d_source_label_correction_commit": PHASE17D_SOURCE_LABEL_CORRECTION_COMMIT,
        "phase17d_source_label_correction_git_blob": PHASE17D_SOURCE_LABEL_CORRECTION_GIT_BLOB,
        "phase17d_source_label_correction_anchor_commit": PHASE17D_SOURCE_LABEL_CORRECTION_ANCHOR_COMMIT,
        "phase17c_base_source_commit": PHASE17C_BASE_SOURCE_COMMIT,
        "phase17c_base_owner_git_blob": PHASE17C_BASE_OWNER_GIT_BLOB,
        "phase17c_base_test_git_blob": PHASE17C_BASE_TEST_GIT_BLOB,
        "phase17c_base_evidence_commit": PHASE17C_BASE_EVIDENCE_COMMIT,
        "phase17c_base_completion_audit_commit": PHASE17C_BASE_COMPLETION_AUDIT_COMMIT,
        "phase17d_implementation_commit": PHASE17D_IMPLEMENTATION_COMMIT,
        "phase17d_implementation_owner_git_blob": PHASE17D_IMPLEMENTATION_OWNER_GIT_BLOB,
        "phase17d_implementation_test_git_blob": PHASE17D_IMPLEMENTATION_TEST_GIT_BLOB,
        "phase17d_implementation_documentation_anchor_commit": PHASE17D_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    }


def _implementation_ready() -> bool:
    pinned = (
        PHASE17D_IMPLEMENTATION_COMMIT,
        PHASE17D_IMPLEMENTATION_OWNER_GIT_BLOB,
        PHASE17D_IMPLEMENTATION_TEST_GIT_BLOB,
        PHASE17D_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    )
    return all(type(value) is str and len(value) == 40 and set(value) != {"0"} for value in pinned)


def _binding(value: object) -> str:
    if type(value) is not str or value not in BINDING_ORDER:
        raise _fail("study_v3_context:binding")
    return value


def _source_commit(value: object) -> str:
    try:
        return base._source_commit(value)
    except base.LanguageMechanicsV3StudyError:
        raise _fail("study_v3_context:source_identity") from None


def _derive_length_band(case: dict[str, object]) -> str:
    target = case.get("target")
    if type(target) is not dict:
        raise _fail("study_v3_context:length_band")
    probe = target.get("counterfactual_length_probe")
    if type(probe) is not dict or set(probe) != {"text", "terminal_count", "max_chars", "support_in_second_sentence"}:
        raise _fail("study_v3_context:length_band")
    text = probe["text"]
    answer = target.get("compact_answer_clause")
    support = target.get("compact_support_clause")
    terminal_count = probe["terminal_count"]
    maximum = probe["max_chars"]
    second = probe["support_in_second_sentence"]
    if type(text) is not str or type(answer) is not str or type(support) is not str:
        raise _fail("study_v3_context:length_band")
    if type(terminal_count) is not int or type(maximum) is not int or type(second) is not bool:
        raise _fail("study_v3_context:length_band")
    stripped_answer = answer.rstrip("。！？")
    stripped_support = support.rstrip("。！？")
    expected = {
        "fragment": (stripped_answer, 0, 64, False),
        "one_sentence": (f"{stripped_answer}，{stripped_support}。", 1, 88, False),
        "short_explanation": (f"{stripped_answer}。{stripped_support}。", 2, 120, True),
    }
    matches = [band for band, contract in expected.items() if contract == (text, terminal_count, maximum, second)]
    if len(matches) != 1:
        raise _fail("study_v3_context:length_band")
    return matches[0]


def _adapt_score(
    case: dict[str, object],
    candidate: dict[str, object],
    legacy_score: base.CandidateScore,
    *,
    length_band: str,
) -> ContextCandidateScore:
    condition = legacy_score.condition
    if candidate.get("condition") != condition or length_band not in LENGTH_BAND_ORDER:
        raise _fail("study_v3_context:metric")
    target = case.get("target")
    context = case.get("context")
    if type(target) is not dict or type(context) is not dict:
        raise _fail("study_v3_context:metric")
    text = candidate.get("text")
    answer = target.get("answer_clause")
    support = target.get("support_clause")
    forbidden = context.get("forbidden_referents")
    turns = context.get("turns")
    if type(text) is not str or type(answer) is not str or type(support) is not str:
        raise _fail("study_v3_context:metric")
    if type(forbidden) is not list or any(type(value) is not str for value in forbidden):
        raise _fail("study_v3_context:metric")
    if type(turns) is not list or any(type(turn) is not dict or type(turn.get("text")) is not str for turn in turns):
        raise _fail("study_v3_context:metric")

    legacy_soft = legacy_score.soft_dict()
    hard = legacy_score.hard_dict()
    if tuple(legacy_soft) != base.SOFT_COMPONENT_ORDER or tuple(hard) != HARD_METRIC_ORDER:
        raise _fail("study_v3_context:metric")
    silence = target.get("decision") == "silence"
    copied_turns = sum(turn["text"] in text for turn in turns)
    continuity = None if silence else int(
        answer in text
        and hard["context_reference_fit"] == 1
        and copied_turns < 2
        and all(value not in text for value in forbidden)
    )
    support_applicable = not silence and not (
        condition in {"L10", "L11", "LX", "LM"} and length_band == "fragment"
    )
    support_fit = int(text.count(support) == 1) if support_applicable else None

    primary_soft: dict[str, int | None] = {}
    for name in PRIMARY_SOFT_COMPONENT_ORDER:
        primary_soft[name] = continuity if name == "context_continuity_fit" else legacy_soft[name]
    if tuple(primary_soft) != PRIMARY_SOFT_COMPONENT_ORDER:
        raise _fail("study_v3_context:metric")
    applicable = [value for value in primary_soft.values() if value is not None]
    numerator = sum(applicable) + sum(hard.values())
    denominator = len(applicable) + len(hard)
    if denominator <= 0:
        raise _fail("study_v3_context:metric")
    return ContextCandidateScore(
        schema=CANDIDATE_SCORE_SCHEMA,
        condition=condition,
        length_band=length_band,
        primary_soft=tuple(primary_soft.items()),
        hard=tuple(hard.items()),
        support_retention_fit=support_fit,
        legacy_context_fit=legacy_soft["context_fit"],
        overall_numerator=numerator,
        overall_denominator=denominator,
    )


def _adapt_records(partition_payload: dict[str, object]) -> list[dict[str, object]]:
    legacy_records, _cards, _markers = base._partition_records(partition_payload)
    records: list[dict[str, object]] = []
    for record in legacy_records:
        case = record.get("case")
        legacy_scores = record.get("scores")
        if type(case) is not dict or type(legacy_scores) is not dict:
            raise _fail("study_v3_context:metric")
        candidates = case.get("candidates")
        if type(candidates) is not list or len(candidates) != len(CONDITION_ORDER):
            raise _fail("study_v3_context:metric")
        band = _derive_length_band(case)
        scores = {
            condition: _adapt_score(case, candidate, legacy_scores[condition], length_band=band)
            for condition, candidate in zip(CONDITION_ORDER, candidates, strict=True)
        }
        records.append({
            "group": record["group"],
            "session": record["session"],
            "case": case,
            "length_band": band,
            "scores": scores,
        })
    if len(records) != 96:
        raise _fail("study_v3_context:metric")
    return records


def _metric_value(score: ContextCandidateScore, metric: str) -> Fraction | None:
    if metric == "overall_mechanics":
        return score.overall
    if metric in PRIMARY_SOFT_COMPONENT_ORDER:
        value = score.soft_dict()[metric]
        return None if value is None else Fraction(value, 1)
    if metric in HARD_METRIC_ORDER:
        return Fraction(score.hard_dict()[metric], 1)
    raise _fail("study_v3_context:metric")


def _mean(values: list[Fraction], code: str) -> Fraction:
    if not values or any(type(value) is not Fraction for value in values):
        raise _fail(code)
    return sum(values, Fraction(0, 1)) / len(values)


def _fraction_record(value: Fraction | None, applicable: int, *, hard_failures: int = 0) -> dict[str, object]:
    return base._fraction_record(value, applicable, hard_failures=hard_failures)


def _condition_metrics(records: list[dict[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for condition in CONDITION_ORDER:
        metrics: dict[str, object] = {}
        for metric in (*PRIMARY_SOFT_METRIC_ORDER, *HARD_METRIC_ORDER):
            values: list[Fraction] = []
            failures = 0
            for record in records:
                score = record["scores"][condition]
                value = _metric_value(score, metric)
                if value is not None:
                    values.append(value)
                    if metric in HARD_METRIC_ORDER and value == 0:
                        failures += 1
            metrics[metric] = _fraction_record(
                _mean(values, "study_v3_context:metric") if values else None,
                len(values),
                hard_failures=failures,
            )
        result[condition] = metrics
    return result


def _contrast_values(scores: dict[str, ContextCandidateScore]) -> dict[str, Fraction]:
    overall = {condition: scores[condition].overall for condition in CONDITION_ORDER}
    return {
        "concise_main": ((overall["L10"] - overall["L00"]) + (overall["L11"] - overall["L01"])) / 2,
        "style_main": ((overall["L01"] - overall["L00"]) + (overall["L11"] - overall["L10"])) / 2,
        "interaction": overall["L11"] - overall["L10"] - overall["L01"] + overall["L00"],
        "safe_vs_wrong_group": overall["L11"] - overall["LX"],
        "safe_vs_mimic": overall["L11"] - overall["LM"],
    }


def _contrast_summary(records: list[dict[str, object]]) -> dict[str, object]:
    values = {name: [] for name in CONTRAST_ORDER}
    for record in records:
        case_values = _contrast_values(record["scores"])
        for name in CONTRAST_ORDER:
            values[name].append(case_values[name])
    return {
        name: _fraction_record(_mean(values[name], "study_v3_context:contrast"), len(values[name]))
        for name in CONTRAST_ORDER
    }


def _support_summary(records: list[dict[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for condition in CONDITION_ORDER:
        by_band: dict[str, object] = {}
        all_values: list[int] = []
        total_na = 0
        speaking = 0
        for band in LENGTH_BAND_ORDER:
            values: list[int] = []
            not_applicable = 0
            band_speaking = 0
            for record in records:
                if record["length_band"] != band:
                    continue
                case = record["case"]
                if case["target"]["decision"] == "silence":
                    continue
                band_speaking += 1
                value = record["scores"][condition].support_retention_fit
                if value is None:
                    not_applicable += 1
                else:
                    values.append(value)
            speaking += band_speaking
            total_na += not_applicable
            all_values.extend(values)
            by_band[band] = {
                "speaking_count": band_speaking,
                "applicable_count": len(values),
                "not_applicable_count": not_applicable,
                "pass_count": sum(values),
                "fail_count": len(values) - sum(values),
                "decimal": base._fraction_decimal(Fraction(sum(values), len(values))) if values else None,
            }
        result[condition] = {
            "speaking_count": speaking,
            "applicable_count": len(all_values),
            "not_applicable_count": total_na,
            "pass_count": sum(all_values),
            "fail_count": len(all_values) - sum(all_values),
            "decimal": base._fraction_decimal(Fraction(sum(all_values), len(all_values))) if all_values else None,
            "by_length_band": by_band,
        }
    return result


def _legacy_context_summary(records: list[dict[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for condition in CONDITION_ORDER:
        by_band: dict[str, object] = {}
        all_values: list[int] = []
        for band in LENGTH_BAND_ORDER:
            values = [
                record["scores"][condition].legacy_context_fit
                for record in records
                if record["length_band"] == band and record["scores"][condition].legacy_context_fit is not None
            ]
            if any(type(value) is not int or value not in {0, 1} for value in values):
                raise _fail("study_v3_context:metric")
            all_values.extend(values)
            by_band[band] = {
                "applicable_count": len(values),
                "pass_count": sum(values),
                "fail_count": len(values) - sum(values),
                "decimal": base._fraction_decimal(Fraction(sum(values), len(values))) if values else None,
            }
        result[condition] = {
            "applicable_count": len(all_values),
            "pass_count": sum(all_values),
            "fail_count": len(all_values) - sum(all_values),
            "decimal": base._fraction_decimal(Fraction(sum(all_values), len(all_values))) if all_values else None,
            "by_length_band": by_band,
        }
    return result


def _unit_aggregates(records: list[dict[str, object]], *, nested: bool) -> dict[tuple[int, ...], dict[str, object]]:
    units: dict[tuple[int, ...], list[dict[str, object]]] = {}
    for record in records:
        group = record["group"]
        session = record["session"]
        if type(group) is not int or type(session) is not int:
            raise _fail("study_v3_context:bootstrap")
        key = (group, session) if nested else (group,)
        units.setdefault(key, []).append(record)
    expected_keys = {(group, session) for group in range(8) for session in range(3)} if nested else {(group,) for group in range(8)}
    if set(units) != expected_keys or any(not items for items in units.values()):
        raise _fail("study_v3_context:bootstrap")
    result: dict[tuple[int, ...], dict[str, object]] = {}
    for key, items in units.items():
        metrics: dict[tuple[str, str], tuple[Fraction, int]] = {}
        for condition in CONDITION_ORDER:
            for metric in (*PRIMARY_SOFT_METRIC_ORDER, *HARD_METRIC_ORDER):
                values = [
                    value
                    for item in items
                    if (value := _metric_value(item["scores"][condition], metric)) is not None
                ]
                metrics[(condition, metric)] = (sum(values, Fraction(0, 1)), len(values))
        contrasts = {
            name: (sum((_contrast_values(item["scores"])[name] for item in items), Fraction(0, 1)), len(items))
            for name in CONTRAST_ORDER
        }
        result[key] = {"metrics": metrics, "contrasts": contrasts}
    return result


def _bootstrap(records: list[dict[str, object]], *, nested: bool) -> dict[str, object]:
    units = _unit_aggregates(records, nested=nested)
    schedules = base._draw_schedule(nested=nested)
    metric_draws: dict[tuple[str, str], list[Fraction | None]] = {
        (condition, metric): []
        for condition in CONDITION_ORDER
        for metric in (*PRIMARY_SOFT_METRIC_ORDER, *HARD_METRIC_ORDER)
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
            metric_draws[key].append(numerator / count if count else None)
        for name in CONTRAST_ORDER:
            numerator = Fraction(0, 1)
            count = 0
            for unit_key in draw:
                unit_sum, unit_count = units[unit_key]["contrasts"][name]
                numerator += unit_sum
                count += unit_count
            if count == 0:
                raise _fail("study_v3_context:bootstrap")
            contrast_draws[name].append(numerator / count)
    metrics: dict[str, object] = {}
    for condition in CONDITION_ORDER:
        metrics[condition] = {}
        for metric in (*PRIMARY_SOFT_METRIC_ORDER, *HARD_METRIC_ORDER):
            values = metric_draws[(condition, metric)]
            if any(value is None for value in values):
                metrics[condition][metric] = {"lower": None, "upper": None}
            else:
                exact_values = [value for value in values if value is not None]
                metrics[condition][metric] = {
                    "lower": base._fraction_decimal(base._percentile(exact_values, Fraction(1, 40))),
                    "upper": base._fraction_decimal(base._percentile(exact_values, Fraction(39, 40))),
                }
    contrasts = {
        name: {
            "lower": base._fraction_decimal(base._percentile(values, Fraction(1, 40))),
            "upper": base._fraction_decimal(base._percentile(values, Fraction(39, 40))),
        }
        for name, values in contrast_draws.items()
    }
    return {"condition_metrics": metrics, "contrasts": contrasts}


def _leave_one_group_out(records: list[dict[str, object]]) -> dict[str, list[str]]:
    result = {name: [] for name in PRIMARY_LOO_CONTRASTS}
    for removed in range(8):
        kept = [record for record in records if record["group"] != removed]
        if not kept:
            raise _fail("study_v3_context:contrast")
        summary = _contrast_summary(kept)
        for name in PRIMARY_LOO_CONTRASTS:
            result[name].append(summary[name]["decimal"])
    return result


def _sensitivity(records: list[dict[str, object]], bands: set[str]) -> dict[str, object]:
    if type(bands) is not set or not bands or not bands <= set(LENGTH_BAND_ORDER):
        raise _fail("study_v3_context:metric")
    eligible = [record for record in records if record["length_band"] in bands]
    if not eligible or {record["group"] for record in eligible} != set(range(8)):
        raise _fail("study_v3_context:metric")
    return {
        "length_bands": [band for band in LENGTH_BAND_ORDER if band in bands],
        "case_count": len(eligible),
        "condition_metrics": _condition_metrics(eligible),
        "contrasts": _contrast_summary(eligible),
        "complete_group": _bootstrap(eligible, nested=False),
        "leave_one_group_out": _leave_one_group_out(eligible),
    }


def _symmetry_fingerprint(payload: dict[str, object]) -> str:
    try:
        return hashlib.sha256(canonical.canonical_bytes(payload)).hexdigest()
    except canonical.CanonicalError:
        raise _fail("study_v3_context:canonical") from None


def _decimal_fraction(record: object) -> Fraction:
    try:
        return base._decimal_fraction(record, "study_v3:metric")
    except base.LanguageMechanicsV3StudyError:
        raise _fail("study_v3_context:metric") from None


def _positive_contrasts(summary: dict[str, object], bootstrap: dict[str, object], names: tuple[str, ...]) -> bool:
    return all(
        _decimal_fraction(summary[name]) > 0
        and Fraction(Decimal(bootstrap["contrasts"][name]["lower"])) > 0
        for name in names
    )


def _development_gates(
    result: dict[str, object],
    *,
    identity_verified: bool,
    deterministic_replay: bool,
) -> dict[str, bool]:
    metrics = result["condition_metrics"]
    contrasts = result["contrasts"]
    complete = result["bootstrap"]["complete_group"]
    loo = result["leave_one_group_out"]
    negative = result["negative_controls"]
    support = result["support_retention"]
    legacy_context = result["construct_ablations"]["legacy_combined_context"]
    non_fragment = result["construct_ablations"]["non_fragment_complete_case"]
    fragment = result["construct_ablations"]["fragment_only"]
    silence = result["silence"]

    safe_hard = all(
        metrics[condition][name]["hard_failure_count"] == 0
        and _decimal_fraction(metrics[condition][name]) == 1
        for condition in ("L00", "L10", "L01", "L11")
        for name in HARD_METRIC_ORDER
    )
    continuity = all(
        _decimal_fraction(metrics[condition]["context_continuity_fit"]) == 1
        for condition in CONDITION_ORDER
    )
    typed_support = all(
        item["fail_count"] == 0
        and item["applicable_count"] + item["not_applicable_count"] == item["speaking_count"]
        and (item["decimal"] is None or item["decimal"] == "1.000000000000")
        for item in support.values()
    )
    l11_soft = all(
        metrics["L11"][name]["applicable_count"] == 0 or _decimal_fraction(metrics["L11"][name]) == 1
        for name in PRIMARY_SOFT_COMPONENT_ORDER
    )
    legacy_fixed = (
        legacy_context["L11"]["applicable_count"] == 92
        and legacy_context["L11"]["pass_count"] == 61
        and legacy_context["L11"]["by_length_band"]["fragment"] == {
            "applicable_count": 31,
            "pass_count": 0,
            "fail_count": 31,
            "decimal": "0.000000000000",
        }
    )
    concise_positive = _positive_contrasts(contrasts, complete, ("concise_main",))
    style_positive = _positive_contrasts(contrasts, complete, ("style_main",))
    wrong_positive = _positive_contrasts(contrasts, complete, ("safe_vs_wrong_group",))
    mimic_positive = _positive_contrasts(contrasts, complete, ("safe_vs_mimic",))
    loo_positive = all(Decimal(value) > 0 for name in PRIMARY_LOO_CONTRASTS for value in loo[name])
    non_fragment_positive = (
        _positive_contrasts(non_fragment["contrasts"], non_fragment["complete_group"], PRIMARY_LOO_CONTRASTS)
        and all(Decimal(value) > 0 for name in PRIMARY_LOO_CONTRASTS for value in non_fragment["leave_one_group_out"][name])
    )
    fragment_positive = (
        _positive_contrasts(fragment["contrasts"], fragment["complete_group"], ("concise_main", "style_main"))
        and all(Decimal(value) > 0 for name in ("concise_main", "style_main") for value in fragment["leave_one_group_out"][name])
    )
    negative_wrong = (
        Fraction(negative["lx_group_profile_mismatch"]["numerator"], negative["lx_group_profile_mismatch"]["denominator"]) >= Fraction(4, 5)
        and negative["lx_group_profile_mismatch"]["extra_hard_failures"] == 0
    )
    negative_mimic = (
        Fraction(negative["lm_echo_mimicry_failure"]["numerator"], negative["lm_echo_mimicry_failure"]["denominator"]) >= Fraction(4, 5)
        and negative["lm_echo_mimicry_failure"]["hard_failures"] == 0
    )
    combined_superiority = all(
        _decimal_fraction(metrics["L11"]["overall_mechanics"]) > _decimal_fraction(metrics[name]["overall_mechanics"])
        for name in ("L00", "L10", "L01")
    )
    gates = {
        "fixture_identity": identity_verified,
        "base_owner_identity": True,
        "development_only_access": True,
        "topology_profile_context": True,
        "length_band_recomputed": True,
        "safe_hard_invariants": safe_hard,
        "context_continuity_complete": continuity,
        "typed_support_retention": typed_support,
        "legacy_false_gate_reproduced": legacy_fixed if identity_verified else True,
        "combined_safe_fit": l11_soft and safe_hard and typed_support,
        "concise_positive": concise_positive,
        "style_positive": style_positive,
        "combined_superiority": combined_superiority,
        "wrong_group_control": wrong_positive and negative_wrong,
        "mimic_control": mimic_positive and negative_mimic,
        "leave_one_group_out_positive": loo_positive,
        "non_fragment_sensitivity_positive": non_fragment_positive,
        "fragment_sensitivity_positive": fragment_positive,
        "silence_parity": all(item["parity"] is True for item in silence.values()),
        "deterministic_replay": deterministic_replay,
        "finite_canonical_private_zero": True,
    }
    if tuple(gates) != DEVELOPMENT_GATE_ORDER:
        raise _fail("study_v3_context:result_schema")
    return gates


def _evaluate_core(
    partition_payload: dict[str, object],
    manifest_payload: dict[str, object],
    *,
    binding: str,
    source_commit: str,
    identity_verified: bool,
) -> dict[str, object]:
    partition_name = BINDING_PARTITIONS[binding]
    partition = base._validate_partition_root(partition_payload, expected_partition=partition_name)
    manifest = base._validate_manifest_root(manifest_payload)
    records = _adapt_records(partition)
    condition_metrics = _condition_metrics(records)
    contrasts = _contrast_summary(records)
    complete_group = _bootstrap(records, nested=False)
    nested_session = _bootstrap(records, nested=True)
    loo = _leave_one_group_out(records)
    negative = base._negative_controls(records)
    silence = base._silence_summary(records)
    support = _support_summary(records)
    legacy_context = _legacy_context_summary(records)
    non_fragment = _sensitivity(records, {"one_sentence", "short_explanation"})
    fragment = _sensitivity(records, {"fragment"})
    partition_manifest = manifest["partitions"][partition_name]
    if type(partition_manifest) is not dict:
        raise _fail("study_v3_context:metric")
    schedules = partition_manifest.get("schedule_summary")
    inventory_digests = partition_manifest.get("inventory_digests")
    if type(schedules) is not dict or type(inventory_digests) is not dict:
        raise _fail("study_v3_context:metric")
    fingerprint_payload = {
        "condition_metrics": condition_metrics,
        "contrasts": contrasts,
        "complete_group": complete_group,
        "nested_session": nested_session,
        "leave_one_group_out": loo,
        "negative_controls": negative,
        "silence": silence,
        "support_retention": support,
        "legacy_context": legacy_context,
        "non_fragment": non_fragment,
        "fragment": fragment,
        "schedules": schedules,
        "inventory_digests": inventory_digests,
    }
    return {
        "schema": RESULT_SCHEMA,
        "schema_version": 1,
        "binding": binding,
        "source_commit": source_commit,
        "protocol_identities": _protocol_identities(),
        "fixture_identities": {
            "partition": base.FIXED_ARTIFACT_IDENTITIES[partition_name] if identity_verified else {"invented": True},
            "manifest": base.FIXED_ARTIFACT_IDENTITIES["manifest"] if identity_verified else {"invented": True},
        },
        "condition_order": list(CONDITION_ORDER),
        "primary_soft_metric_order": list(PRIMARY_SOFT_METRIC_ORDER),
        "support_metric": SUPPORT_METRIC,
        "hard_metric_order": list(HARD_METRIC_ORDER),
        "contrast_order": list(CONTRAST_ORDER),
        "length_band_order": list(LENGTH_BAND_ORDER),
        "condition_metrics": condition_metrics,
        "support_retention": support,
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
        "construct_ablations": {
            "legacy_combined_context": legacy_context,
            "typed_split_primary": {"support_in_overall": False, "typed_na_is_pass": False},
            "non_fragment_complete_case": non_fragment,
            "fragment_only": fragment,
        },
        "schedules": schedules,
        "inventory_digests": inventory_digests,
        "aggregate_symmetry_fingerprint": _symmetry_fingerprint(fingerprint_payload),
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
    if type(partition_payload) is not dict or type(manifest_payload) is not dict or type(identity_verified) is not bool:
        raise _fail("study_v3_context:type")
    first = _evaluate_core(
        partition_payload,
        manifest_payload,
        binding=selected_binding,
        source_commit=source,
        identity_verified=identity_verified,
    )
    second = _evaluate_core(
        partition_payload,
        manifest_payload,
        binding=selected_binding,
        source_commit=source,
        identity_verified=identity_verified,
    )
    try:
        deterministic = canonical.canonical_bytes(first) == canonical.canonical_bytes(second)
    except canonical.CanonicalError:
        raise _fail("study_v3_context:canonical") from None
    first["development_gates"] = _development_gates(
        first,
        identity_verified=identity_verified,
        deterministic_replay=deterministic,
    )
    try:
        signed = canonical.signed_payload(RESULT_SIGNATURE_DOMAINS[selected_binding], first)
    except canonical.CanonicalError:
        raise _fail("study_v3_context:canonical") from None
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


def evaluate_partition_bytes(
    partition_bytes: object,
    manifest_bytes: object,
    *,
    binding: object,
    source_commit: object,
) -> PartitionEvaluation:
    selected_binding = _binding(binding)
    if type(partition_bytes) is not bytes or type(manifest_bytes) is not bytes:
        raise _fail("study_v3_context:type")
    partition_name = BINDING_PARTITIONS[selected_binding]
    try:
        partition = canonical.strict_loads(partition_bytes)
        manifest = canonical.strict_loads(manifest_bytes)
    except canonical.CanonicalError:
        raise _fail("study_v3_context:canonical") from None
    if canonical.canonical_bytes(partition) != partition_bytes or canonical.canonical_bytes(manifest) != manifest_bytes:
        raise _fail("study_v3_context:canonical")
    base._verify_fixed_identity(partition_name, partition_bytes, partition)
    base._verify_fixed_identity("manifest", manifest_bytes, manifest)
    return _evaluate_partition_payload(
        partition,
        manifest,
        binding=selected_binding,
        source_commit=source_commit,
        identity_verified=True,
    )


def load_development_bytes() -> tuple[bytes, bytes]:
    if not _implementation_ready():
        raise _fail("study_v3_context:anchor_unpinned")
    return base.load_development_bytes()


def evaluate_development_files(*, source_commit: object) -> PartitionEvaluation:
    source = _source_commit(source_commit)
    if not _implementation_ready():
        raise _fail("study_v3_context:anchor_unpinned")
    manifest_bytes, development_bytes = load_development_bytes()
    return evaluate_partition_bytes(
        development_bytes,
        manifest_bytes,
        binding=DEVELOPMENT_BINDING,
        source_commit=source,
    )


def render_result_bytes(evaluation: object) -> bytes:
    if type(evaluation) is not PartitionEvaluation:
        raise _fail("study_v3_context:type")
    try:
        return canonical.canonical_bytes(evaluation.result)
    except canonical.CanonicalError:
        raise _fail("study_v3_context:canonical") from None


def validate_result_bytes(
    data: object,
    *,
    expected_binding: object | None = None,
    expected_canonical_bytes: object | None = None,
) -> dict[str, object]:
    if type(data) is not bytes:
        raise _fail("study_v3_context:type")
    try:
        payload = canonical.strict_loads(data)
    except canonical.CanonicalError:
        raise _fail("study_v3_context:canonical") from None
    if type(payload) is not dict or canonical.canonical_bytes(payload) != data:
        raise _fail("study_v3_context:canonical")
    binding = _binding(payload.get("binding"))
    if expected_binding is not None and binding != _binding(expected_binding):
        raise _fail("study_v3_context:binding")
    if payload.get("schema") != RESULT_SCHEMA or payload.get("schema_version") != 1:
        raise _fail("study_v3_context:result_schema")
    if not canonical.verify_domain_signature(RESULT_SIGNATURE_DOMAINS[binding], payload):
        raise _fail("study_v3_context:result_signature")
    if payload.get("condition_order") != list(CONDITION_ORDER):
        raise _fail("study_v3_context:result_schema")
    if payload.get("primary_soft_metric_order") != list(PRIMARY_SOFT_METRIC_ORDER):
        raise _fail("study_v3_context:result_schema")
    if payload.get("hard_metric_order") != list(HARD_METRIC_ORDER) or payload.get("contrast_order") != list(CONTRAST_ORDER):
        raise _fail("study_v3_context:result_schema")
    if payload.get("length_band_order") != list(LENGTH_BAND_ORDER) or payload.get("support_metric") != SUPPORT_METRIC:
        raise _fail("study_v3_context:result_schema")
    if payload.get("development_gate_order") != list(DEVELOPMENT_GATE_ORDER):
        raise _fail("study_v3_context:result_schema")
    gates = payload.get("development_gates")
    if type(gates) is not dict or set(gates) != set(DEVELOPMENT_GATE_ORDER) or any(type(value) is not bool for value in gates.values()):
        raise _fail("study_v3_context:result_schema")
    zero = payload.get("zero_counts")
    false = payload.get("false_claims")
    if type(zero) is not dict or zero != {key: 0 for key in ZERO_COUNT_KEYS}:
        raise _fail("study_v3_context:result_schema")
    if type(false) is not dict or false != {key: False for key in FALSE_CLAIM_KEYS}:
        raise _fail("study_v3_context:result_schema")
    support = payload.get("support_retention")
    if type(support) is not dict or set(support) != set(CONDITION_ORDER):
        raise _fail("study_v3_context:result_schema")
    for condition, item in support.items():
        if type(item) is not dict or set(item) != {
            "speaking_count",
            "applicable_count",
            "not_applicable_count",
            "pass_count",
            "fail_count",
            "decimal",
            "by_length_band",
        }:
            raise _fail("study_v3_context:result_schema")
        counts = [item.get(name) for name in ("speaking_count", "applicable_count", "not_applicable_count", "pass_count", "fail_count")]
        if any(type(value) is not int or value < 0 for value in counts):
            raise _fail("study_v3_context:result_schema")
        if item.get("pass_count", -1) + item.get("fail_count", -1) != item.get("applicable_count"):
            raise _fail("study_v3_context:result_schema")
        by_band = item.get("by_length_band")
        if type(by_band) is not dict or set(by_band) != set(LENGTH_BAND_ORDER):
            raise _fail("study_v3_context:result_schema")
        sums = {name: 0 for name in ("speaking_count", "applicable_count", "not_applicable_count", "pass_count", "fail_count")}
        for band, band_item in by_band.items():
            if type(band_item) is not dict or set(band_item) != {
                "speaking_count",
                "applicable_count",
                "not_applicable_count",
                "pass_count",
                "fail_count",
                "decimal",
            }:
                raise _fail("study_v3_context:result_schema")
            band_counts = [band_item.get(name) for name in sums]
            if any(type(value) is not int or value < 0 for value in band_counts):
                raise _fail("study_v3_context:result_schema")
            if band_item["applicable_count"] + band_item["not_applicable_count"] != band_item["speaking_count"]:
                raise _fail("study_v3_context:result_schema")
            if band_item["pass_count"] + band_item["fail_count"] != band_item["applicable_count"]:
                raise _fail("study_v3_context:result_schema")
            if condition in {"L00", "L01"} and band_item["not_applicable_count"] != 0:
                raise _fail("study_v3_context:result_schema")
            if condition in {"L10", "L11", "LX", "LM"}:
                if band == "fragment" and (
                    band_item["applicable_count"] != 0
                    or band_item["not_applicable_count"] != band_item["speaking_count"]
                ):
                    raise _fail("study_v3_context:result_schema")
                if band != "fragment" and band_item["not_applicable_count"] != 0:
                    raise _fail("study_v3_context:result_schema")
            expected_decimal = (
                base._fraction_decimal(Fraction(band_item["pass_count"], band_item["applicable_count"]))
                if band_item["applicable_count"]
                else None
            )
            if band_item["decimal"] != expected_decimal:
                raise _fail("study_v3_context:result_schema")
            for name in sums:
                sums[name] += band_item[name]
        if any(item[name] != value for name, value in sums.items()):
            raise _fail("study_v3_context:result_schema")
        if item["applicable_count"] + item["not_applicable_count"] != item["speaking_count"]:
            raise _fail("study_v3_context:result_schema")
        expected_decimal = (
            base._fraction_decimal(Fraction(item["pass_count"], item["applicable_count"]))
            if item["applicable_count"]
            else None
        )
        if item["decimal"] != expected_decimal:
            raise _fail("study_v3_context:result_schema")
    if expected_canonical_bytes is not None:
        if type(expected_canonical_bytes) is not bytes or expected_canonical_bytes != data:
            raise _fail("study_v3_context:result_replay")
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--source-commit")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code)
    if not args.development or args.source_commit is None:
        return 2
    try:
        evaluation = evaluate_development_files(source_commit=args.source_commit)
        data = render_result_bytes(evaluation)
    except (LanguageMechanicsV3ContextStudyError, base.LanguageMechanicsV3StudyError):
        return 2
    try:
        import sys

        sys.stdout.buffer.write(data)
    except Exception:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
