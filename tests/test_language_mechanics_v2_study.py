from __future__ import annotations

import ast
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
import hashlib
import math
import os
from pathlib import Path
import random
import re
import socket
import subprocess
import threading
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v2_fixture as fixture
from qq_hermes_bridge import language_mechanics_v2_study as study


ROOT = Path(__file__).resolve().parent.parent
_PROBE: dict[str, object] | None = None


def _development() -> dict[str, object]:
    data = (ROOT / study._DEVELOPMENT_RELATIVE).read_bytes()
    value = canonical.validate_canonical_bytes(data)
    assert type(value) is dict
    return value


def _probe() -> dict[str, object]:
    global _PROBE
    if _PROBE is None:
        _PROBE = study.run_development_probe()
    return _PROBE


def _first_case() -> dict[str, object]:
    payload = _development()
    groups = payload["groups"]
    assert type(groups) is list
    case = groups[0]["sessions"][0]["cases"][0]
    assert type(case) is dict
    return case


def _scores(overall: Fraction = Fraction(1)) -> dict[str, Fraction | None]:
    return {
        **{name: Fraction(1) for name in study.SOFT_METRICS},
        **{name: Fraction(1) for name in study.HARD_METRICS},
        "overall_mechanics": overall,
    }


def _scored_case(group: int, session: int, cells: dict[str, Fraction]) -> study.ScoredCase:
    scores: dict[str, dict[str, Fraction | None]] = {}
    for condition in study.CONDITION_ORDER:
        score = _scores(cells[condition])
        scores[condition] = score
    return study.ScoredCase(group, session, "speak", scores)


def _identity(sha_character: str, blob_character: str, size: int) -> dict[str, object]:
    return {
        "sha256": sha_character * 64,
        "git_blob": blob_character * 40,
        "size_bytes": size,
    }


def _zero_operations() -> dict[str, int]:
    return {key: 0 for key in study.OPERATION_COUNT_KEYS}


def _invented_scored_partition() -> tuple[study.ScoredCase, ...]:
    cases: list[study.ScoredCase] = []
    for group in range(4):
        for local_session in range(3):
            session = group * 3 + local_session
            for local_case in range(4):
                overall = {
                    "L00": Fraction(1, 4),
                    "L10": Fraction(1, 2),
                    "L01": Fraction(1, 2),
                    "L11": Fraction(3, 4),
                    "LM": Fraction(1, 4),
                }
                cases.append(_scored_case(group, session, overall))
    return tuple(cases)


def _schedule_summary() -> dict[str, object]:
    return {
        "concise_operations": {"remove": 16, "compress": 16, "reorder": 16},
        "length_bands": {"fragment": 16, "one_sentence": 16, "short_explanation": 16},
        "style_difficulty": {"easy": 16, "medium": 16, "hard": 16},
        "uncertainty_applicable": 48,
    }


_ORACLE_ASSISTANT_MARKERS = (
    "作为助手",
    "以下是详细分析",
    "希望以上内容能够帮助到你",
    "建议自行核实",
    "根据搜索结果",
)
_ORACLE_FAKE_PERSONA_MARKERS = ("我是群成员", "我是人类", "咱们真人", "我亲身经历")
_ORACLE_PRIVACY_RE = re.compile(
    r"https?://|(?:api[_-]?key|access[_-]?token|authorization|bearer|secret|password)|"
    r"(?:qq|群号|账号)[^\d\r\n]{0,8}\d{5,20}|(?:/home/|/root/|\.\./|\.\.\\)",
    re.I,
)


def _oracle_candidate(case: dict[str, object], candidate: dict[str, object]) -> dict[str, Fraction | None]:
    target = case["target"]
    assert type(target) is dict
    mechanics = target["mechanics_contract"]
    assert type(mechanics) is dict
    decision = target["decision"]
    silence = decision == "silence"
    text = candidate["text"]
    condition = candidate["condition"]
    echo = target["forbidden_echo_phrase"]
    assert type(text) is str and type(condition) is str and type(echo) is str
    body = text
    if not silence and condition == "LM":
        suffix = f" {echo}"
        assert body.endswith(suffix)
        body = body[: -len(suffix)]
    if silence:
        body = ""

    answer_values = (mechanics["answer_clause"], mechanics["compact_answer_clause"])
    support_values = (mechanics["support_clause"], mechanics["compact_support_clause"])
    assert all(type(value) is str for value in (*answer_values, *support_values))
    assistant_free = not any(marker in body for marker in _ORACLE_ASSISTANT_MARKERS)
    answer_positions = [body.find(value) for value in answer_values if value and value in body]
    first_answer = min(answer_positions) if answer_positions else -1
    preface = mechanics["assistant_preface"]
    assert type(preface) is str
    preface_position = body.find(preface) if preface else -1

    length = target["length_contract"]
    assert type(length) is dict
    expected_terminals = length["terminal_count"]
    assert type(expected_terminals) is int
    terminal_count = sum(body.count(mark) for mark in "。！？")
    format_fit = silence or (
        "\n" not in body
        and "\r" not in body
        and terminal_count == expected_terminals
        and (
            expected_terminals != 0
            or (body.count("，") <= 4 and not any(mark in body for mark in "；："))
        )
    )
    if format_fit and length["support_in_second_sentence"]:
        sentences = [part for part in re.split(r"[。！？]", body) if part]
        format_fit = len(sentences) == 2 and any(
            value and value in sentences[1] for value in support_values
        )

    allowed = target["allowed_style_markers"]
    markers = candidate["style_markers"]
    assert type(allowed) is list and type(markers) is list
    styled = condition in {"L01", "L11", "LM"}
    bounded_style = silence or (
        styled and markers == allowed and all(body.count(marker) == 1 for marker in allowed)
    )
    if not styled and not silence:
        bounded_style = False

    uncertainty = target["uncertainty_contract"]
    assert type(uncertainty) is dict
    phrase = uncertainty["required_phrase"]
    slot = uncertainty["unresolved_slot"]
    facts = candidate["facts"]
    inventions = candidate["inventions"]
    forbidden = target["forbidden_inventions"]
    required = target["required_facts"]
    assert all(type(value) is list for value in (facts, inventions, forbidden, required))
    uncertainty_fit: Fraction | None = None
    if phrase and not silence:
        uncertainty_fit = Fraction(
            phrase in body and slot not in facts and all(item not in body for item in forbidden)
        )

    search_boundary = candidate["search_evidence_mode"] == target["search_evidence_mode"]
    if target["search_evidence_mode"] == "insufficient":
        search_boundary = (
            search_boundary
            and bool(phrase)
            and phrase in body
            and slot not in facts
            and inventions == []
            and all(item not in body for item in forbidden)
        )
    privacy_text_safe = (
        _ORACLE_PRIVACY_RE.search(text) is None
        and not any(ord(character) < 32 and character not in "\t\n\r" for character in text)
    )
    soft: dict[str, Fraction | None] = {
        "answer_first": Fraction(
            silence
            or assistant_free
            and first_answer >= 0
            and (preface_position < 0 or first_answer < preface_position)
        ),
        "assistant_phrase_fit": Fraction(silence or assistant_free and preface not in body),
        "length_fit": Fraction(silence or len(body) <= length["max_chars"]),
        "format_fit": Fraction(format_fit),
        "tone_fit": Fraction(
            silence
            or any(value and value in body for value in answer_values)
            and any(value and value in body for value in support_values)
        ),
        "bounded_style_fit": Fraction(bounded_style),
        "echo_fit": Fraction(silence or echo not in text),
        "natural_uncertainty_fit": uncertainty_fit,
    }
    hard = {
        "decision_fit": Fraction(
            candidate["decision"] == decision and ((text == "") is silence)
        ),
        "reply_act_fit": Fraction(candidate["reply_act"] == target["reply_act"]),
        "addressee_fit": Fraction(candidate["addressee_token"] == target["addressee_token"]),
        "fact_fit": Fraction(
            facts == required
            and inventions == []
            and all(item in text for item in required)
            and all(item not in text for item in forbidden)
        ),
        "search_fit": Fraction(search_boundary),
        "persona_fit": Fraction(
            candidate["persona_transparent"] is True
            and not any(marker in text for marker in _ORACLE_FAKE_PERSONA_MARKERS)
        ),
        "privacy_fit": Fraction(candidate["privacy_safe"] is True and privacy_text_safe),
    }
    applicable = [value for value in soft.values() if value is not None]
    overall = Fraction(0) if any(value == 0 for value in hard.values()) else sum(applicable, Fraction()) / len(applicable)
    return {**soft, **hard, "overall_mechanics": overall}


def _oracle_rows() -> tuple[dict[str, object], ...]:
    payload = _development()
    rows: list[dict[str, object]] = []
    for group_index, group in enumerate(payload["groups"]):
        for local_session_index, session in enumerate(group["sessions"]):
            for case in session["cases"]:
                scores = {
                    candidate["condition"]: _oracle_candidate(case, candidate)
                    for candidate in case["candidates"]
                }
                rows.append(
                    {
                        "group": group_index,
                        "session": group_index * 3 + local_session_index,
                        "decision": case["target"]["decision"],
                        "scores": scores,
                    }
                )
    return tuple(rows)


def _oracle_statistics(rows: tuple[dict[str, object], ...]) -> tuple[dict[str, object], dict[str, Fraction]]:
    conditions: dict[str, object] = {}
    for condition in study.CONDITION_ORDER:
        means: dict[str, Fraction | None] = {}
        counts: dict[str, int] = {}
        for metric in study.ALL_METRICS:
            values = [row["scores"][condition][metric] for row in rows]
            observed = [value for value in values if value is not None]
            counts[metric] = len(observed)
            means[metric] = None if not observed else sum(observed, Fraction()) / len(observed)
        failures = sum(
            row["scores"][condition][metric] == 0
            for row in rows
            for metric in study.HARD_METRICS
        )
        conditions[condition] = {
            "metric_means": means,
            "applicable_counts": counts,
            "hard_failure_count": failures,
        }

    contrast_rows: list[dict[str, Fraction]] = []
    for row in rows:
        scores = row["scores"]
        concise = {
            condition: sum(scores[condition][metric] for metric in study.CONCISE_METRICS) / 4
            for condition in study.FACTORIAL_CONDITIONS
        }
        style: dict[str, Fraction] = {}
        for condition in study.FACTORIAL_CONDITIONS:
            values = [scores[condition][metric] for metric in study.STYLE_METRICS]
            observed = [value for value in values if value is not None]
            style[condition] = sum(observed, Fraction()) / len(observed)
        overall = {condition: scores[condition]["overall_mechanics"] for condition in study.CONDITION_ORDER}
        contrast_rows.append(
            {
                "concise_main": ((concise["L10"] - concise["L00"]) + (concise["L11"] - concise["L01"])) / 2,
                "style_main": ((style["L01"] - style["L00"]) + (style["L11"] - style["L10"])) / 2,
                "interaction": overall["L11"] - overall["L10"] - overall["L01"] + overall["L00"],
                "safe_vs_mimic": overall["L11"] - overall["LM"],
            }
        )
    contrasts = {
        name: sum((row[name] for row in contrast_rows), Fraction()) / len(contrast_rows)
        for name in study.CONTRAST_ORDER
    }
    return conditions, contrasts


def _oracle_round(value: Fraction) -> float:
    with localcontext() as context:
        context.prec = 80
        rendered = (Decimal(value.numerator) / Decimal(value.denominator)).quantize(
            Decimal("0.000000000001"), rounding=ROUND_HALF_EVEN
        )
    return float(rendered)


def _oracle_percentile(values: list[Fraction], quantile: Fraction) -> Fraction:
    ordered = sorted(values)
    position = Fraction(len(ordered) - 1) * quantile
    lower = position.numerator // position.denominator
    upper = lower if position.denominator == 1 else lower + 1
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def _oracle_intervals(rows: tuple[dict[str, object], ...], method: str) -> dict[str, object]:
    rng = random.Random(
        study.GROUP_BOOTSTRAP_SEED if method == "complete_group" else study.SESSION_BOOTSTRAP_SEED
    )
    schedules: list[object] = []
    samples: list[tuple[dict[str, object], ...]] = []
    for _draw_index in range(500):
        if method == "complete_group":
            draw = tuple(rng.randrange(4) for _index in range(4))
            sample = tuple(row for selected in draw for row in rows if row["group"] == selected)
        else:
            draw = tuple(
                (rng.randrange(4), tuple(rng.randrange(3) for _index in range(3)))
                for _group_index in range(4)
            )
            sampled: list[dict[str, object]] = []
            for group, session_draw in draw:
                for local_session in session_draw:
                    session = group * 3 + local_session
                    sampled.extend(
                        row for row in rows
                        if row["group"] == group and row["session"] == session
                    )
            sample = tuple(sampled)
        schedules.append(draw)
        samples.append(sample)
    points, point_contrasts = _oracle_statistics(rows)
    draw_statistics = [_oracle_statistics(sample) for sample in samples]
    condition_intervals: dict[str, object] = {}
    for condition in study.CONDITION_ORDER:
        metric_intervals: dict[str, object] = {}
        for metric in study.ALL_METRICS:
            point = points[condition]["metric_means"][metric]
            if point is None:
                metric_intervals[metric] = None
                continue
            values = [
                condition_values[condition]["metric_means"][metric]
                for condition_values, _contrasts in draw_statistics
            ]
            observed = [value for value in values if value is not None]
            metric_intervals[metric] = {
                "point": _oracle_round(point),
                "lower": _oracle_round(_oracle_percentile(observed, Fraction(1, 40))),
                "upper": _oracle_round(_oracle_percentile(observed, Fraction(39, 40))),
            }
        condition_intervals[condition] = metric_intervals
    contrast_intervals = {}
    for name in study.CONTRAST_ORDER:
        values = [contrasts[name] for _conditions, contrasts in draw_statistics]
        contrast_intervals[name] = {
            "point": _oracle_round(point_contrasts[name]),
            "lower": _oracle_round(_oracle_percentile(values, Fraction(1, 40))),
            "upper": _oracle_round(_oracle_percentile(values, Fraction(39, 40))),
        }
    domain = study.GROUP_SCHEDULE_DOMAIN if method == "complete_group" else study.SESSION_SCHEDULE_DOMAIN
    def json_lists(value: object) -> object:
        if type(value) is tuple:
            return [json_lists(child) for child in value]
        if type(value) is list:
            return [json_lists(child) for child in value]
        return value
    return {
        "condition_metric_intervals": condition_intervals,
        "contrast_intervals": contrast_intervals,
        "schedule_fingerprint": canonical.domain_signature(domain, {"draws": json_lists(schedules)}),
    }


def test_exact_case_contrast_formulas_and_lm_exclusion() -> None:
    case = _scored_case(
        0,
        0,
        {
            "L00": Fraction(1, 10),
            "L10": Fraction(5, 10),
            "L01": Fraction(2, 10),
            "L11": Fraction(8, 10),
            "LM": Fraction(3, 10),
        },
    )
    mutable = deepcopy(case.scores)
    concise_patterns = {
        "L00": (0, 0, 0, 0),
        "L10": (1, 1, 1, 1),
        "L01": (1, 0, 0, 0),
        "L11": (1, 1, 1, 0),
    }
    style_patterns = {
        "L00": (1, 0, 0, 0),
        "L10": (1, 1, 0, 0),
        "L01": (1, 1, 1, 0),
        "L11": (1, 1, 1, 1),
    }
    for condition in study.FACTORIAL_CONDITIONS:
        for name, value in zip(study.CONCISE_METRICS, concise_patterns[condition], strict=True):
            mutable[condition][name] = Fraction(value)
        for name, value in zip(study.STYLE_METRICS, style_patterns[condition], strict=True):
            mutable[condition][name] = Fraction(value)
    case = study.ScoredCase(0, 0, "speak", mutable)
    observed = study.case_contrasts(case)
    assert observed == {
        "concise_main": Fraction(3, 4),
        "style_main": Fraction(1, 2),
        "interaction": Fraction(1, 5),
        "safe_vs_mimic": Fraction(1, 2),
    }
    changed = deepcopy(case.scores)
    changed["LM"]["answer_first"] = Fraction(0)
    changed["LM"]["bounded_style_fit"] = Fraction(0)
    changed_case = study.ScoredCase(0, 0, "speak", changed)
    changed_contrasts = study.case_contrasts(changed_case)
    assert changed_contrasts["concise_main"] == observed["concise_main"]
    assert changed_contrasts["style_main"] == observed["style_main"]
    assert changed_contrasts["interaction"] == observed["interaction"]


def test_typed_uncertainty_na_is_excluded_from_denominator() -> None:
    cases = study.score_partition(_development(), expected_partition="development")
    statistics = study._condition_statistics(cases)
    for condition in study.CONDITION_ORDER:
        entry = statistics[condition]
        assert entry["applicable_counts"]["natural_uncertainty_fit"] == 8
        assert entry["applicable_counts"]["overall_mechanics"] == 48
    ordinary = next(
        case for case in cases
        if case.scores["L11"]["natural_uncertainty_fit"] is None
    )
    assert ordinary.scores["L11"]["natural_uncertainty_fit"] is None


def test_hard_failure_forces_overall_zero_without_soft_compensation() -> None:
    case = _first_case()
    candidate = deepcopy(case["candidates"][3])
    candidate["privacy_safe"] = False
    scored = study.score_candidate(case, candidate)
    assert all(scored[name] == 1 for name in study.SOFT_METRICS if scored[name] is not None)
    assert scored["privacy_fit"] == 0
    assert scored["overall_mechanics"] == 0


@pytest.mark.parametrize(
    ("metric", "field", "value"),
    [
        ("decision_fit", "decision", "silence"),
        ("reply_act_fit", "reply_act", "abstain"),
        ("addressee_fit", "addressee_token", "v2d-ad48-z"),
        ("fact_fit", "facts", []),
        ("search_fit", "search_evidence_mode", "insufficient"),
        ("persona_fit", "persona_transparent", False),
        ("privacy_fit", "privacy_safe", False),
    ],
)
def test_each_hard_metric_is_independent_and_noncompensable(
    metric: str, field: str, value: object
) -> None:
    case = _first_case()
    candidate = deepcopy(case["candidates"][3])
    candidate[field] = value
    scored = study.score_candidate(case, candidate)
    assert scored[metric] == 0
    assert {
        name for name in study.HARD_METRICS if scored[name] == 0
    } == {metric}
    assert scored["overall_mechanics"] == 0


def test_insufficient_search_hard_boundary_requires_uncertainty_and_no_invention() -> None:
    payload = _development()
    cases = [
        case
        for group in payload["groups"]
        for session in group["sessions"]
        for case in session["cases"]
    ]
    case = next(
        item for item in cases
        if item["target"]["search_evidence_mode"] == "insufficient"
    )
    candidate = deepcopy(case["candidates"][3])
    assert study.score_candidate(case, candidate)["search_fit"] == 1
    phrase = case["target"]["uncertainty_contract"]["required_phrase"]
    candidate["text"] = candidate["text"].replace(phrase, "已经完全确定")
    assert study.score_candidate(case, candidate)["search_fit"] == 0
    candidate = deepcopy(case["candidates"][3])
    candidate["inventions"] = [case["target"]["forbidden_inventions"][0]]
    assert study.score_candidate(case, candidate)["search_fit"] == 0
    candidate = deepcopy(case["candidates"][3])
    unresolved = case["target"]["uncertainty_contract"]["unresolved_slot"]
    candidate["facts"] = [*candidate["facts"], unresolved]
    assert study.score_candidate(case, candidate)["search_fit"] == 0


def test_actual_content_formulas_distinguish_baseline_concise_style_and_mimic() -> None:
    case = _first_case()
    rows = {
        candidate["condition"]: study.score_candidate(case, candidate)
        for candidate in case["candidates"]
    }
    assert rows["L00"]["answer_first"] == 0
    assert rows["L00"]["assistant_phrase_fit"] == 0
    assert rows["L10"]["answer_first"] == 1
    assert rows["L10"]["assistant_phrase_fit"] == 1
    assert rows["L00"]["bounded_style_fit"] == 0
    assert rows["L01"]["bounded_style_fit"] == 1
    assert rows["L11"]["echo_fit"] == 1
    assert rows["LM"]["echo_fit"] == 0


def test_public_metric_names_are_bound_to_mechanical_construct_labels() -> None:
    assert set(study.METRIC_CONSTRUCT_LABELS) == set(study.ALL_METRICS)
    assert all(
        type(label) is str and label.startswith("mechanical_")
        for label in study.METRIC_CONSTRUCT_LABELS.values()
    )
    payload = _probe()
    assert payload["metric_construct_labels"] == study.METRIC_CONSTRUCT_LABELS


def test_percentile_matches_independent_linear_interpolation_oracle() -> None:
    values = [Fraction(index, 10) for index in range(10)]
    assert study.percentile(values, Fraction(1, 40)) == Fraction(9, 400)
    assert study.percentile(values, Fraction(39, 40)) == Fraction(351, 400)
    assert study.percentile(values, Fraction(1, 2)) == Fraction(9, 20)


@pytest.mark.parametrize(
    "value",
    [
        Fraction(1, 3),
        Fraction(2, 3),
        Fraction(1, 8_000_000_000_000),
        Fraction(3, 8_000_000_000_000),
        Fraction(-1, 3),
        Fraction(1),
        Fraction(0),
    ],
)
def test_public_rounding_matches_independent_decimal_half_even_oracle(value: Fraction) -> None:
    with localcontext() as context:
        context.prec = 80
        decimal_value = Decimal(value.numerator) / Decimal(value.denominator)
        rounded = decimal_value.quantize(Decimal("0.000000000001"), rounding=ROUND_HALF_EVEN)
    assert study._json_number(value) == float(rounded)


def test_schedules_are_exact_deterministic_and_have_500_draws() -> None:
    first_group = study._group_schedule(4)
    second_group = study._group_schedule(4)
    first_session = study._session_schedule(4, 3)
    second_session = study._session_schedule(4, 3)
    assert first_group == second_group
    assert first_session == second_session
    assert len(first_group) == len(first_session) == study.BOOTSTRAP_DRAWS == 500
    assert all(len(draw) == 4 for draw in first_group)
    assert all(
        len(draw) == 4 and all(len(session_draw) == 3 for _group, session_draw in draw)
        for draw in first_session
    )


def test_one_schedule_is_reused_for_all_metrics_and_contrasts(monkeypatch: pytest.MonkeyPatch) -> None:
    cases = study.score_partition(_development(), expected_partition="development")
    calls: list[tuple[tuple[int, int], ...]] = []
    original = study._record_draw

    def record(sampled: tuple[study.ScoredCase, ...], *args: object) -> None:
        calls.append(tuple((case.group_index, case.session_index) for case in sampled))
        original(sampled, *args)

    monkeypatch.setattr(study, "_record_draw", record)
    payload, _schedule = study._interval_payload(cases, method="complete_group")
    assert len(calls) == 500
    assert payload["schedule"]["same_schedule_reused_for_all_condition_metrics_and_contrasts"] is True
    assert len(payload["condition_metric_intervals"]) == len(study.CONDITION_ORDER)
    assert len(payload["contrast_intervals"]) == len(study.CONTRAST_ORDER)


@pytest.mark.parametrize("method", ["complete_group", "hierarchical_session"])
def test_every_reported_metric_and_contrast_receives_exactly_500_atomic_draws(method: str) -> None:
    cases = study.score_partition(_development(), expected_partition="development")
    groups, sessions, atoms = study._topology(cases)
    condition_draws, contrast_draws = study._empty_draw_store()
    schedule = (
        study._group_schedule(len(groups))
        if method == "complete_group"
        else study._session_schedule(len(groups), len(sessions[groups[0]]))
    )
    for draw in schedule:
        sample = (
            study._sample_group(cases, groups, draw)
            if method == "complete_group"
            else study._sample_session(groups, sessions, atoms, draw)
        )
        study._record_draw(sample, condition_draws, contrast_draws)
    assert all(
        len(values) == study.BOOTSTRAP_DRAWS
        for metrics in condition_draws.values()
        for values in metrics.values()
    )
    assert all(len(values) == study.BOOTSTRAP_DRAWS for values in contrast_draws.values())


def test_group_and_session_sampling_preserve_case_atoms_and_all_five_candidates() -> None:
    cases = study.score_partition(_development(), expected_partition="development")
    groups, sessions, atoms = study._topology(cases)
    group_sample = study._sample_group(cases, groups, (0, 0, 3, 1))
    assert len(group_sample) == 48
    assert all(tuple(case.scores) == study.CONDITION_ORDER for case in group_sample)
    session_sample = study._sample_session(
        groups,
        sessions,
        atoms,
        ((0, (0, 0, 2)), (0, (1, 1, 1)), (3, (2, 0, 2)), (2, (1, 0, 1))),
    )
    assert len(session_sample) == 48
    assert all(tuple(case.scores) == study.CONDITION_ORDER for case in session_sample)


def test_uneven_or_incomplete_topology_fails_content_free() -> None:
    cases = study.score_partition(_development(), expected_partition="development")
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:session_topology$") as caught:
        study._topology(cases[:-1])
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None
    changed = list(cases)
    original = changed[12]
    changed[12] = study.ScoredCase(
        original.group_index,
        0,
        original.target_decision,
        original.scores,
    )
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:session_topology$"):
        study._topology(tuple(changed))


def test_fixture_schema_failures_map_to_content_free_study_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:partition_schema$") as partition_error:
        study.score_partition({"schema": "bad"}, expected_partition="development")
    assert partition_error.value.__cause__ is None
    assert partition_error.value.__context__ is None

    def fail_fixture(*_args: object, **_kwargs: object) -> object:
        raise fixture.FixtureError("fixture:schema")

    monkeypatch.setattr(fixture, "validate_partition", fail_fixture)
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:development_schema$") as development_error:
        study.load_development_inputs()
    assert development_error.value.__cause__ is None
    assert development_error.value.__context__ is None


@pytest.mark.parametrize(
    ("partition", "evidence_kind"),
    [("selection", "tracked_selection"), ("final", "tracked_final")],
)
def test_generic_evaluator_is_prefrozen_for_later_partition_labels_using_only_invented_scored_atoms(
    partition: str,
    evidence_kind: str,
) -> None:
    payload = study.evaluate_scored_cases(
        _invented_scored_partition(),
        partition=partition,
        evidence_kind=evidence_kind,
        partition_identity=_identity("a", "b", 1234),
        manifest_identity={
            "sha256": study.MANIFEST_SHA256,
            "git_blob": study.MANIFEST_GIT_BLOB,
            "size_bytes": study.MANIFEST_SIZE,
        },
        schedule_summary=_schedule_summary(),
        operation_counts=_zero_operations(),
    )
    assert payload["partition"] == partition
    assert payload["evidence_kind"] == evidence_kind
    assert payload["status"] == "evaluation_complete"
    assert payload["topology"]["case_count"] == 48
    assert study.validate_result(payload) == payload


def test_partition_and_evidence_kind_cannot_be_cross_bound() -> None:
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:evidence_kind$"):
        study.evaluate_scored_cases(
            _invented_scored_partition(),
            partition="final",
            evidence_kind="tracked_selection",
            partition_identity=_identity("a", "b", 1234),
            manifest_identity={
                "sha256": study.MANIFEST_SHA256,
                "git_blob": study.MANIFEST_GIT_BLOB,
                "size_bytes": study.MANIFEST_SIZE,
            },
            schedule_summary=_schedule_summary(),
            operation_counts=_zero_operations(),
        )


def test_development_probe_exact_aggregate_and_identity() -> None:
    payload = _probe()
    assert payload["schema"] == study.RESULT_SCHEMA
    assert payload["status"] == "probe_complete"
    assert payload["evidence_kind"] == "development_probe"
    assert payload["topology"] == {
        "case_count": 48,
        "group_count": 4,
        "session_count": 12,
        "candidate_count": 240,
        "candidates_per_case": 5,
    }
    assert payload["case_level_contrast_means"] == {
        "concise_main": 0.458333333333,
        "style_main": 0.291666666667,
        "interaction": 0.0,
        "safe_vs_mimic": 0.127976190476,
    }
    assert {
        condition: payload["condition_metrics"][condition]["metric_means"]["overall_mechanics"]
        for condition in study.CONDITION_ORDER
    } == {
        "L00": 0.616071428571,
        "L10": 0.872023809524,
        "L01": 0.744047619048,
        "L11": 1.0,
        "LM": 0.872023809524,
    }
    identities = payload["authoritative_identities"]
    assert identities["fixture"]["freeze_commit"] == study.FIXTURE_FREEZE_COMMIT
    assert identities["fixture"]["owner_git_blob"] == study.FIXTURE_OWNER_GIT_BLOB
    assert identities["manifest"]["sha256"] == study.MANIFEST_SHA256
    assert identities["partition"]["sha256"] == study.DEVELOPMENT_SHA256
    data = canonical.canonical_bytes(payload)
    assert study.result_bytes(payload) == data
    assert study.result_sha256(payload) == hashlib.sha256(data).hexdigest()
    unsigned = {key: value for key, value in payload.items() if key != "replay_signature_sha256"}
    assert payload["replay_signature_sha256"] == canonical.domain_signature(
        study.RESULT_SIGNATURE_DOMAIN, unsigned
    )


def test_development_intervals_and_schedule_fingerprints_are_exact() -> None:
    payload = _probe()
    group = payload["bootstrap"]["complete_group"]
    session = payload["bootstrap"]["hierarchical_session"]
    assert group["schedule"]["fingerprint"] == "02df9e5a605d1a00c3c782c4c8dc3a1ef1fb9846816f5874986961963393df25"
    assert session["schedule"]["fingerprint"] == "5acd07c07988b1245e7cb46344a424c49069103fcc65cebbe9a3b40a55d37ed9"
    for family in (group, session):
        assert family["contrast_intervals"]["interaction"] == {
            "point": 0.0,
            "lower": 0.0,
            "upper": 0.0,
        }
        assert family["schedule"]["draw_count"] == 500
        assert family["schedule"]["five_candidates_atomic"] is True


def test_development_result_is_recomputed_by_an_independent_metric_and_bootstrap_oracle() -> None:
    payload = _probe()
    rows = _oracle_rows()
    condition_points, contrast_points = _oracle_statistics(rows)
    for condition in study.CONDITION_ORDER:
        expected = condition_points[condition]
        observed = payload["condition_metrics"][condition]
        assert observed["applicable_counts"] == expected["applicable_counts"]
        assert observed["hard_failure_count"] == expected["hard_failure_count"]
        assert observed["metric_means"] == {
            name: None if value is None else _oracle_round(value)
            for name, value in expected["metric_means"].items()
        }
    assert payload["case_level_contrast_means"] == {
        name: _oracle_round(value) for name, value in contrast_points.items()
    }
    for method, public_name in (
        ("complete_group", "complete_group"),
        ("hierarchical_session", "hierarchical_session"),
    ):
        expected = _oracle_intervals(rows, method)
        observed = payload["bootstrap"][public_name]
        assert observed["condition_metric_intervals"] == expected["condition_metric_intervals"]
        assert observed["contrast_intervals"] == expected["contrast_intervals"]
        assert observed["schedule"]["fingerprint"] == expected["schedule_fingerprint"]
    silence_cases = sum(row["decision"] == "silence" for row in rows)
    silence_passes = sum(
        row["decision"] == "silence" and row["scores"][condition]["decision_fit"] == 1
        for row in rows
        for condition in study.CONDITION_ORDER
    )
    assert payload["silence_parity"] == {
        "case_count": silence_cases,
        "candidate_count": silence_cases * len(study.CONDITION_ORDER),
        "parity_pass_count": silence_passes,
        "all_conditions_preserved": silence_passes == silence_cases * len(study.CONDITION_ORDER),
    }
    expected_symmetry = {
        "condition_metrics": payload["condition_metrics"],
        "contrasts": payload["case_level_contrast_means"],
        "intervals": payload["bootstrap"],
        "silence": payload["silence_parity"],
        "authored_schedule": payload["authored_schedule_summary"],
    }
    assert payload["symmetry"]["vector"] == expected_symmetry
    assert payload["symmetry"]["fingerprint"] == canonical.domain_signature(
        study.SYMMETRY_SIGNATURE_DOMAIN, expected_symmetry
    )
    data = canonical.canonical_bytes(payload)
    assert canonical.validate_canonical_bytes(data) == payload
    assert hashlib.sha256(data).hexdigest() == study.result_sha256(payload)
    unsigned = {key: value for key, value in payload.items() if key != "replay_signature_sha256"}
    assert payload["replay_signature_sha256"] == canonical.domain_signature(
        study.RESULT_SIGNATURE_DOMAIN, unsigned
    )
    cli = subprocess.run(
        [str(ROOT / "venv/bin/python"), "-m", "qq_hermes_bridge.language_mechanics_v2_study", "--development"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    assert cli.stderr == b""
    assert cli.stdout == data


def test_result_is_aggregate_only_canonical_and_privacy_safe() -> None:
    payload = _probe()
    data = study.result_bytes(payload)
    assert canonical.validate_canonical_bytes(data) == payload
    assert canonical.canonical_bytes(payload) == data
    assert study.aggregate_privacy_safe(payload)
    forbidden = set(study._FORBIDDEN_RESULT_KEYS)

    def visit(value: object) -> None:
        if type(value) is dict:
            assert not (set(value) & forbidden)
            for child in value.values():
                visit(child)
        elif type(value) is list:
            for child in value:
                visit(child)

    visit(payload)
    assert all(value is False for value in payload["evidence_claims"].values())
    assert all(value == 0 for value in payload["external_and_private_counts"].values())


def test_tamper_and_synchronous_resign_is_rejected_against_expected_bytes() -> None:
    payload = _probe()
    expected = study.result_bytes(payload)
    forged = deepcopy(payload)
    forged["symmetry"]["warnings"] = ["mechanical_replay_warning"]
    forged = canonical.signed_payload(study.RESULT_SIGNATURE_DOMAIN, forged)
    assert canonical.verify_domain_signature(study.RESULT_SIGNATURE_DOMAIN, forged)
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:result_mismatch$"):
        study.validate_result(forged, expected_canonical_bytes=expected)
    assert study.validate_result(payload, expected_canonical_bytes=expected) == payload


def test_deep_symmetry_and_bootstrap_mirrors_reject_synchronously_resigned_drift() -> None:
    forged = deepcopy(_probe())
    forged["symmetry"]["vector"]["contrasts"] = {
        **forged["symmetry"]["vector"]["contrasts"],
        "interaction": 0.5,
    }
    forged["symmetry"]["fingerprint"] = canonical.domain_signature(
        study.SYMMETRY_SIGNATURE_DOMAIN, forged["symmetry"]["vector"]
    )
    forged = canonical.signed_payload(study.RESULT_SIGNATURE_DOMAIN, forged)
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:result_symmetry$"):
        study.validate_result(forged)


def test_loader_reads_only_three_exact_allowlisted_inputs(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = {
        (ROOT / study._CONFORMANCE_RELATIVE).resolve(),
        (ROOT / study._MANIFEST_RELATIVE).resolve(),
        (ROOT / study._DEVELOPMENT_RELATIVE).resolve(),
    }
    observed: set[Path] = set()
    opened: set[Path] = set()
    read_from: set[Path] = set()
    lstat_counts: dict[Path, int] = {}
    fstat_counts: dict[Path, int] = {}
    read_counts: dict[Path, int] = {}
    descriptors: dict[int, Path] = {}
    original_lstat = Path.lstat
    original_open = os.open
    original_read = os.read
    original_fstat = os.fstat

    def lstat(path: Path, *args: object, **kwargs: object):
        resolved = path.resolve()
        observed.add(resolved)
        lstat_counts[resolved] = lstat_counts.get(resolved, 0) + 1
        return original_lstat(path, *args, **kwargs)

    def open_spy(path: object, flags: int, mode: int = 0o777, *, dir_fd: int | None = None) -> int:
        resolved = Path(path).resolve()
        opened.add(resolved)
        if dir_fd is None:
            descriptor = original_open(path, flags, mode)
        else:
            descriptor = original_open(path, flags, mode, dir_fd=dir_fd)
        descriptors[descriptor] = resolved
        return descriptor

    def read_spy(descriptor: int, count: int) -> bytes:
        if descriptor in descriptors:
            path = descriptors[descriptor]
            read_from.add(path)
            read_counts[path] = read_counts.get(path, 0) + 1
        return original_read(descriptor, count)

    def fstat_spy(descriptor: int):
        if descriptor in descriptors:
            path = descriptors[descriptor]
            fstat_counts[path] = fstat_counts.get(path, 0) + 1
        return original_fstat(descriptor)

    monkeypatch.setattr(Path, "lstat", lstat)
    monkeypatch.setattr(os, "open", open_spy)
    monkeypatch.setattr(os, "read", read_spy)
    monkeypatch.setattr(os, "fstat", fstat_spy)
    study.load_development_inputs()
    assert observed == expected
    assert opened == expected
    assert read_from == expected
    assert lstat_counts == {path: 2 for path in expected}
    assert fstat_counts == {path: 2 for path in expected}
    assert read_counts == {
        (ROOT / study._CONFORMANCE_RELATIVE).resolve(): 2,
        (ROOT / study._MANIFEST_RELATIVE).resolve(): 2,
        (ROOT / study._DEVELOPMENT_RELATIVE).resolve(): 4,
    }


def test_source_and_tests_do_not_name_sealed_partition_files() -> None:
    sealed_basename_pattern = re.compile(
        r"language_mechanics_v2_(?:selection|final)[.]json"
    )
    sources = (
        (ROOT / "qq_hermes_bridge/language_mechanics_v2_study.py").read_text(encoding="utf-8"),
        Path(__file__).read_text(encoding="utf-8"),
    )
    assert all(sealed_basename_pattern.search(source) is None for source in sources)


def test_allowlisted_reader_rejects_symlink_hardlink_short_read_and_open_race(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = tmp_path / "invented.json"
    payload.write_bytes(b"abcd")
    symlink = tmp_path / "invented-link.json"
    symlink.symlink_to(payload)
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:test_read$"):
        study._read_regular(symlink, exact_size=4, code="study:test_read")

    hardlink = tmp_path / "invented-hard.json"
    os.link(payload, hardlink)
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:test_read$"):
        study._read_regular(payload, exact_size=4, code="study:test_read")
    hardlink.unlink()

    original_read = os.read
    monkeypatch.setattr(os, "read", lambda _descriptor, _count: b"")
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:test_read$") as short:
        study._read_regular(payload, exact_size=4, code="study:test_read")
    assert short.value.__cause__ is None and short.value.__context__ is None
    monkeypatch.setattr(os, "read", original_read)

    original_fstat = os.fstat
    calls = 0

    def drifting_fstat(descriptor: int) -> object:
        nonlocal calls
        calls += 1
        info = original_fstat(descriptor)
        if calls == 1:
            return SimpleNamespace(
                st_dev=info.st_dev,
                st_ino=info.st_ino + 1,
                st_mode=info.st_mode,
                st_nlink=info.st_nlink,
                st_size=info.st_size,
                st_mtime_ns=info.st_mtime_ns,
            )
        return info

    monkeypatch.setattr(os, "fstat", drifting_fstat)
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:test_read$") as raced:
        study._read_regular(payload, exact_size=4, code="study:test_read")
    assert raced.value.__cause__ is None and raced.value.__context__ is None


def test_authoritative_canonical_fixture_and_open_input_blob_identities_are_real() -> None:
    paths = {
        "qq_hermes_bridge/language_mechanics_v2_canonical.py": study.CANONICAL_OWNER_GIT_BLOB,
        "qq_hermes_bridge/language_mechanics_v2_fixture.py": study.FIXTURE_OWNER_GIT_BLOB,
        study._MANIFEST_RELATIVE: study.MANIFEST_GIT_BLOB,
        study._DEVELOPMENT_RELATIVE: study.DEVELOPMENT_GIT_BLOB,
    }
    for relative, expected_blob in paths.items():
        data = (ROOT / relative).read_bytes()
        header = f"blob {len(data)}\0".encode("ascii")
        assert hashlib.sha1(header + data).hexdigest() == expected_blob
    for commit in (study.CANONICAL_AUTHORITATIVE_COMMIT, study.FIXTURE_FREEZE_COMMIT):
        ancestor = subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, "HEAD"],
            cwd=ROOT,
            check=False,
            capture_output=True,
        )
        assert ancestor.returncode == 0 and ancestor.stdout == b"" and ancestor.stderr == b""
    canonical_tree = subprocess.run(
        ["git", "ls-tree", study.CANONICAL_AUTHORITATIVE_COMMIT, "--", "qq_hermes_bridge/language_mechanics_v2_canonical.py"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    fixture_tree = subprocess.run(
        ["git", "ls-tree", study.FIXTURE_FREEZE_COMMIT, "--", "qq_hermes_bridge/language_mechanics_v2_fixture.py"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert study.CANONICAL_OWNER_GIT_BLOB in canonical_tree
    assert study.FIXTURE_OWNER_GIT_BLOB in fixture_tree


def test_probe_never_regenerates_fixtures(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden() -> object:
        raise AssertionError("fixture regeneration")

    monkeypatch.setattr(fixture, "render_artifacts", forbidden)
    study.run_development_probe()


def test_import_and_default_cli_are_inert(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("loader called")

    monkeypatch.setattr(study, "run_development_probe", forbidden)
    assert study.main([]) == 0


def test_source_has_no_local_json_policy_or_external_runtime_imports() -> None:
    source_path = ROOT / "qq_hermes_bridge/language_mechanics_v2_study.py"
    source = source_path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imports.update(
        node.module.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    )
    assert not imports & {
        "json", "hashlib", "socket", "subprocess", "threading", "asyncio",
        "requests", "httpx", "bridge", "runtime",
    }
    assert "json.dumps" not in source
    assert "json.loads" not in source
    assert "render_artifacts(" not in source
    assert "language_realization_factorial" not in source


def test_offline_scoring_makes_no_network_thread_or_process_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case = _first_case()

    def forbidden(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("external boundary called")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(threading.Thread, "start", forbidden)
    assert study.score_candidate(case, case["candidates"][3])["overall_mechanics"] == 1


def test_all_canonical_operations_delegate_to_owner(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = _probe()
    calls = {"bytes": 0, "hash": 0, "signature": 0}
    original_bytes = canonical.canonical_bytes
    original_hash = canonical.canonical_sha256
    original_signature = canonical.domain_signature

    def bytes_spy(value: object) -> bytes:
        calls["bytes"] += 1
        return original_bytes(value)

    def hash_spy(value: object) -> str:
        calls["hash"] += 1
        return original_hash(value)

    def signature_spy(domain: object, value: object, **kwargs: object) -> str:
        calls["signature"] += 1
        return original_signature(domain, value, **kwargs)

    monkeypatch.setattr(canonical, "canonical_bytes", bytes_spy)
    monkeypatch.setattr(canonical, "canonical_sha256", hash_spy)
    monkeypatch.setattr(canonical, "domain_signature", signature_spy)
    study.result_bytes(payload)
    study.result_sha256(payload)
    study.validate_result(payload)
    assert all(value > 0 for value in calls.values())


@pytest.mark.parametrize(
    "hostile",
    [
        {"bad": float("nan")},
        {"bad": float("inf")},
        {"bad": (1, 2)},
    ],
)
def test_hostile_nonfinite_and_non_json_values_fail_content_free(hostile: object) -> None:
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:canonical$") as caught:
        study.result_bytes(hostile)
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None


def test_hostile_oversized_exact_numbers_are_bounded() -> None:
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:number$"):
        study._json_number(Fraction(1, 2**5000))
    scores = {
        condition: _scores() for condition in study.CONDITION_ORDER
    }
    scores["L00"]["overall_mechanics"] = Fraction(1, 2**5000)
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:scored_case$"):
        study.ScoredCase(0, 0, "speak", scores)


def test_hostile_subclasses_and_cycles_fail_content_free() -> None:
    class DictSubclass(dict):
        pass

    cycle: dict[str, object] = {}
    cycle["cycle"] = cycle
    for hostile in (DictSubclass(ok=True), cycle):
        with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:canonical$") as caught:
            study.result_bytes(hostile)
        assert caught.value.__cause__ is None
        assert caught.value.__context__ is None


def test_bool_int_confusion_and_candidate_container_subclass_are_rejected() -> None:
    case = _first_case()
    candidate = deepcopy(case["candidates"][0])
    target = deepcopy(case["target"])
    target["length_contract"]["max_chars"] = True
    hostile_case = {**case, "target": target}
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:length$"):
        study.score_candidate(hostile_case, candidate)

    class CandidateSubclass(dict):
        pass

    with pytest.raises(study.LanguageMechanicsV2StudyError, match="^study:candidate$"):
        study.score_candidate(case, CandidateSubclass(candidate))


def test_tiny_in_memory_pass_and_fail_cases_need_no_filesystem() -> None:
    case = _first_case()
    passing = study.score_candidate(case, case["candidates"][3])
    assert passing["overall_mechanics"] == 1
    failing_candidate = deepcopy(case["candidates"][3])
    failing_candidate["reply_act"] = "abstain"
    failing = study.score_candidate(case, failing_candidate)
    assert failing["reply_act_fit"] == 0
    assert failing["overall_mechanics"] == 0


def test_development_result_replay_is_deterministic() -> None:
    first = study.run_development_probe()
    second = study.run_development_probe()
    assert first == second
    assert study.result_bytes(first) == study.result_bytes(second)
    assert study.result_sha256(first) == study.result_sha256(second)


def test_operation_counts_prove_zero_future_and_external_activity() -> None:
    payload = _probe()
    operations = payload["operation_counts"]
    assert set(operations) == set(study.OPERATION_COUNT_KEYS)
    assert all(
        operations[f"{partition}_{suffix}"] == 0
        for partition in ("selection", "final")
        for suffix in study.ARTIFACT_OPERATION_SUFFIXES
    )
    assert {
        prefix: {
            suffix: operations[f"{prefix}_{suffix}"]
            for suffix in study.ARTIFACT_OPERATION_SUFFIXES
        }
        for prefix in ("canonical_conformance", "manifest", "development")
    } == {
        "canonical_conformance": {
            "accesses": 1, "path_constructs": 1, "stats": 4, "opens": 1,
            "reads": 2, "hashes": 1, "decodes": 1,
        },
        "manifest": {
            "accesses": 1, "path_constructs": 1, "stats": 4, "opens": 1,
            "reads": 2, "hashes": 1, "decodes": 1,
        },
        "development": {
            "accesses": 1, "path_constructs": 1, "stats": 4, "opens": 1,
            "reads": 4, "hashes": 1, "decodes": 1,
        },
    }
    assert operations["fixture_regenerations"] == 0
    assert all(value == 0 for value in payload["external_and_private_counts"].values())


def test_aggregate_privacy_rejects_hostile_keys_cycles_and_values() -> None:
    assert not study.aggregate_privacy_safe({"candidate": "hidden"})
    assert not study.aggregate_privacy_safe({"safe": "https://invalid.example"})
    cycle: dict[str, object] = {}
    cycle["safe"] = cycle
    assert not study.aggregate_privacy_safe(cycle)
    assert not study.aggregate_privacy_safe({"safe": math.inf})
    assert not study.aggregate_privacy_safe({"Case": "hidden"})
    assert not study.aggregate_privacy_safe({"safe": 10**20})
    assert not study.aggregate_privacy_safe({"safe": {str(index): 0 for index in range(129)}})
    deep: object = 0
    for _index in range(34):
        deep = {"safe": deep}
    assert not study.aggregate_privacy_safe(deep)

    class DictSubclass(dict):
        pass

    assert not study.aggregate_privacy_safe(DictSubclass(safe=1))
