"""Deterministic, privacy-safe offline evaluator for group-chat naturalness."""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Mapping

from . import matching, model_output


SCHEMA_VERSION = 1
MAX_CASES = 64
MAX_TEXT = 1200
MAX_DATASET_BYTES = 512_000
REQUIRED_BEHAVIORS = frozenset({
    "factual_question", "simple_question", "continuation", "teasing", "venting",
    "comfort", "disagreement", "ambiguous_reference", "technical_explanation",
    "search_backed_answer", "proactive_speak", "proactive_silence",
})
REQUIRED_METRICS = (
    "reply_act_fit", "tone_fit", "answer_first", "disclaimer_fit", "ai_phrase_fit",
    "length_fit", "format_fit", "addressee_fit", "repetition_fit",
    "slang_fit", "persona_fit", "factual_search_fit", "proactive_precision",
    "silence_precision",
)

_ROOT_FIELDS = frozenset({"schema_version", "description", "baseline", "human_rubric", "cases"})
_BASELINE_FIELDS = frozenset({
    "profile_id", "prompt_renderer", "direct_builder", "proactive_builder",
    "model_configuration", "style_source", "candidate_annotation_contract",
    "captured_on",
})
_CASE_FIELDS = frozenset({
    "id", "category", "behavior", "route", "context", "current_message",
    "recent_bot_outputs", "labels", "candidates",
})
_LABEL_FIELDS = frozenset({
    "reply_act", "addressee", "length_band", "tones", "required_facts",
    "forbidden_inventions", "slang_suitability", "proactive_decision",
    "is_question", "uncertainty_needed", "search_evidence", "max_paragraphs",
    "allow_list",
})
_CANDIDATE_FIELDS = frozenset({"name", "reply", "reply_act", "addressee", "tone"})
_ACTS = frozenset({"answer", "acknowledge", "banter", "comfort", "clarify", "disagree", "proactive"})
_ADDRESSEES = frozenset({"current_sender", "quoted_sender", "group", "unknown"})
_LENGTH_BANDS = {"fragment": (1, 18), "one_sentence": (2, 55), "short_explanation": (12, 150)}
_SLANG = frozenset({"avoid", "allowed", "preferred"})
_DECISIONS = frozenset({"reply", "speak", "silence"})
_SEARCH = frozenset({"none", "usable", "insufficient"})
_TONES = frozenset({
    "blunt", "casual", "clear", "confident", "direct", "dismissive",
    "empathetic", "formal", "gentle", "helpful", "hostile", "intrusive",
    "judgmental", "meta", "neutral", "playful", "respectful", "silent",
    "uncertain",
})
_AI_PHRASES = (
    "作为ai", "作为一个ai", "作为人工智能", "根据搜索结果", "综合资料",
    "以下是详细分析", "以下几点", "希望以上内容", "如有其他问题",
)
_DISCLAIMERS = (
    "无法可靠确认", "不能确定", "仅供参考", "可能存在误差", "我不能保证",
    "作为ai", "知识截止", "建议自行核实",
)
_NATURAL_UNCERTAINTY = ("还没公布", "现在说不准", "暂时不清楚", "这会儿还不知道")
_SOURCE_ARTIFACTS = ("[s1]", "provider", "来源列表", "外部搜索证据", "tavily", "anysearch")
_SLANG_TERMS = ("绷不住", "逆天", "典", "赢麻了", "包的", "闹麻了", "孝死", "草")
_PERSONA_CONTRADICTIONS = (
    "我是人类", "我现实里", "我昨晚睡", "我亲眼见过", "作为机器人", "作为助手",
)
_LIST_RE = re.compile(r"(?m)^\s*(?:[-*•]|\d+[.)、])\s+")
_SENTENCE_SPLIT_RE = re.compile(r"[。！？!?\n]")
_IDENTIFIER_RE = re.compile(r"(?:qq|群号|账号|user|group)[^\d\r\n]{0,12}\d{5,20}", re.I)
_SECRET_RE = re.compile(r"(?:api[_-]?key|access[_-]?token|authorization|bearer|secret|password)", re.I)
_URL_RE = re.compile(r"https?://", re.I)
_PRIVATE_PATH_PARTS = frozenset({
    ".env", "groups", "group", "logs", "log", "cache", "caches", "messages",
    "message", "contexts", "context", "sessions", "session",
})


class DatasetError(ValueError):
    """A content-free schema validation failure."""


def _error(code: str) -> DatasetError:
    return DatasetError(code)


def _mapping(value: object, code: str) -> Mapping[str, object]:
    if type(value) is not dict:
        raise _error(code)
    return value


def _only_fields(value: Mapping[str, object], allowed: frozenset[str], code: str) -> None:
    if set(value) - allowed:
        raise _error(code)


def _text(value: object, code: str, *, allow_empty: bool = False) -> str:
    if type(value) is not str:
        raise _error(code)
    clean = value.strip()
    if (
        (not clean and not allow_empty)
        or len(clean) > MAX_TEXT
        or any((ord(ch) < 32 and ch not in "\t\n\r") or ord(ch) == 127 for ch in clean)
    ):
        raise _error(code)
    if _IDENTIFIER_RE.search(clean) or _SECRET_RE.search(clean) or _URL_RE.search(clean):
        raise _error(f"{code}_privacy")
    return clean


def _string_list(value: object, code: str, *, allow_empty: bool = True, maximum: int = 12) -> tuple[str, ...]:
    if type(value) is not list or len(value) > maximum or (not allow_empty and not value):
        raise _error(code)
    return tuple(_text(item, code) for item in value)


def validate_dataset(payload: object) -> tuple[Mapping[str, object], ...]:
    root = _mapping(payload, "root")
    _only_fields(root, _ROOT_FIELDS, "root_fields")
    if root.get("schema_version") != SCHEMA_VERSION:
        raise _error("schema_version")
    _text(root.get("description"), "description")
    baseline = _mapping(root.get("baseline"), "baseline")
    _only_fields(baseline, _BASELINE_FIELDS, "baseline_fields")
    if set(baseline) != _BASELINE_FIELDS:
        raise _error("baseline_complete")
    for key, value in baseline.items():
        _text(value, f"baseline_{key}")
    rubric = _mapping(root.get("human_rubric"), "human_rubric")
    if set(rubric) != {"document", "version"}:
        raise _error("rubric_fields")
    _text(rubric.get("document"), "rubric_document")
    _text(rubric.get("version"), "rubric_version")
    raw_cases = root.get("cases")
    if type(raw_cases) is not list or not (len(REQUIRED_BEHAVIORS) <= len(raw_cases) <= MAX_CASES):
        raise _error("case_count")
    ids: set[str] = set()
    categories: set[str] = set()
    behaviors: set[str] = set()
    semantics: set[str] = set()
    cases: list[Mapping[str, object]] = []
    for raw in raw_cases:
        case = _mapping(raw, "case")
        _only_fields(case, _CASE_FIELDS, "case_fields")
        if set(case) != _CASE_FIELDS:
            raise _error("case_complete")
        case_id = _text(case.get("id"), "case_id")
        category = _text(case.get("category"), "category")
        behavior = _text(case.get("behavior"), "behavior")
        if not re.fullmatch(r"[a-z][a-z0-9_]{2,63}", case_id) or case_id in ids:
            raise _error("case_id_unique")
        if not re.fullmatch(r"[a-z][a-z0-9_]{2,63}", category) or category in categories:
            raise _error("category_unique")
        category_tokens = set(category.split("_"))
        if category_tokens & {"padding", "duplicate", "filler"}:
            raise _error("category_meaning")
        if behavior not in REQUIRED_BEHAVIORS:
            raise _error("behavior")
        route = _text(case.get("route"), "route")
        if route not in {"direct", "proactive"}:
            raise _error("route")
        _string_list(case.get("context"), "context", allow_empty=True)
        _text(case.get("current_message"), "current_message")
        _string_list(case.get("recent_bot_outputs"), "recent_bot_outputs", allow_empty=True)
        labels = _mapping(case.get("labels"), "labels")
        _only_fields(labels, _LABEL_FIELDS, "label_fields")
        if set(labels) != _LABEL_FIELDS:
            raise _error("labels_complete")
        if labels.get("reply_act") not in _ACTS or labels.get("addressee") not in _ADDRESSEES:
            raise _error("label_enum")
        if labels.get("length_band") not in _LENGTH_BANDS or labels.get("slang_suitability") not in _SLANG:
            raise _error("label_enum")
        if labels.get("proactive_decision") not in _DECISIONS or labels.get("search_evidence") not in _SEARCH:
            raise _error("label_enum")
        if route == "direct" and labels.get("proactive_decision") != "reply":
            raise _error("route_decision")
        if behavior == "proactive_speak" and (route != "proactive" or labels.get("proactive_decision") != "speak"):
            raise _error("route_decision")
        if behavior == "proactive_silence" and (route != "proactive" or labels.get("proactive_decision") != "silence"):
            raise _error("route_decision")
        tones = _string_list(labels.get("tones"), "tones", allow_empty=False)
        if len(set(tones)) != len(tones) or not set(tones) <= _TONES:
            raise _error("label_tones")
        _string_list(labels.get("required_facts"), "required_facts", allow_empty=True)
        _string_list(labels.get("forbidden_inventions"), "forbidden_inventions", allow_empty=True)
        for flag in ("is_question", "uncertainty_needed", "allow_list"):
            if type(labels.get(flag)) is not bool:
                raise _error("label_flag")
        if type(labels.get("max_paragraphs")) is not int or not (0 <= labels["max_paragraphs"] <= 3):
            raise _error("label_bound")
        candidates = case.get("candidates")
        if type(candidates) is not list or len(candidates) != 3:
            raise _error("candidate_count")
        names: set[str] = set()
        for raw_candidate in candidates:
            candidate = _mapping(raw_candidate, "candidate")
            _only_fields(candidate, _CANDIDATE_FIELDS, "candidate_fields")
            if set(candidate) != _CANDIDATE_FIELDS:
                raise _error("candidate_complete")
            name = _text(candidate.get("name"), "candidate_name")
            reply = _text(candidate.get("reply"), "candidate_reply", allow_empty=True)
            if name not in {"good", "base", "bad"} or name in names:
                raise _error("candidate_names")
            if candidate.get("reply_act") not in _ACTS or candidate.get("addressee") not in _ADDRESSEES:
                raise _error("candidate_enum")
            if _text(candidate.get("tone"), "candidate_tone") not in _TONES:
                raise _error("candidate_tone")
            names.add(name)
            if not reply and route == "direct":
                raise _error("unexpected_empty")
        if names != {"good", "base", "bad"}:
            raise _error("candidate_names")
        semantic = json.dumps({key: value for key, value in case.items() if key not in {"id", "category"}}, ensure_ascii=False, sort_keys=True)
        if semantic in semantics:
            raise _error("category_duplicate_behavior")
        ids.add(case_id)
        categories.add(category)
        behaviors.add(behavior)
        semantics.add(semantic)
        cases.append(case)
    if not REQUIRED_BEHAVIORS <= behaviors:
        raise _error("behavior_coverage")
    case_labels = [_mapping(case["labels"], "labels") for case in cases]
    if not any(labels["is_question"] for labels in case_labels):
        raise _error("metric_coverage")
    if not any(case["recent_bot_outputs"] for case in cases):
        raise _error("metric_coverage")
    search_modes = {str(labels["search_evidence"]) for labels in case_labels}
    if not {"usable", "insufficient"} <= search_modes:
        raise _error("metric_coverage")
    return tuple(cases)


def _contains_any(text: str, phrases: tuple[str, ...] | list[str]) -> bool:
    compact = matching.compact_text_key(text)
    return any(matching.compact_text_key(phrase) in compact for phrase in phrases if phrase)


def _first_clause(text: str) -> str:
    return _SENTENCE_SPLIT_RE.split(text.strip(), maxsplit=1)[0]


def _candidate_scores(case: Mapping[str, object], candidate: Mapping[str, object]) -> dict[str, bool | None]:
    labels = _mapping(case["labels"], "labels")
    reply = str(candidate["reply"]).strip()
    decision = str(labels["proactive_decision"])
    silent = not reply or model_output.model_wants_silent(reply)
    required = tuple(str(item) for item in labels["required_facts"])
    forbidden = tuple(str(item) for item in labels["forbidden_inventions"])
    length_min, length_max = _LENGTH_BANDS[str(labels["length_band"])]
    content_length = len(matching.normalize_spaces(reply))
    paragraphs = len([item for item in re.split(r"\n\s*\n", reply) if item.strip()]) if reply else 0
    answer_first = None
    if labels["is_question"] and decision != "silence":
        answer_first = bool(required and _contains_any(_first_clause(reply), required)) and not _contains_any(reply[:28], list(_AI_PHRASES + _DISCLAIMERS))
    has_disclaimer = _contains_any(reply, list(_DISCLAIMERS))
    has_natural_uncertainty = _contains_any(reply, list(_NATURAL_UNCERTAINTY))
    if labels["uncertainty_needed"]:
        if labels["reply_act"] == "clarify":
            disclaimer_fit = not has_disclaimer and "?" in reply.replace("？", "?")
        else:
            disclaimer_fit = has_natural_uncertainty and not has_disclaimer
    else:
        disclaimer_fit = not has_disclaimer and not has_natural_uncertainty
    list_fit = bool(labels["allow_list"]) or not _LIST_RE.search(reply)
    repetition = model_output.proactive_output_repeats_recent_bot_wording(
        reply, case["recent_bot_outputs"], min_key_chars=8, min_ngram_chars=12,
    ) if reply else False
    slang_present = _contains_any(reply, list(_SLANG_TERMS))
    slang_fit = not slang_present if labels["slang_suitability"] == "avoid" else True
    facts_fit = all(_contains_any(reply, [fact]) for fact in required) and not _contains_any(reply, list(forbidden))
    if labels["search_evidence"] == "usable":
        facts_fit = facts_fit and not _contains_any(
            reply, list(_SOURCE_ARTIFACTS + _DISCLAIMERS + _NATURAL_UNCERTAINTY),
        )
    if labels["search_evidence"] == "insufficient":
        facts_fit = facts_fit and not _contains_any(reply, list(_SOURCE_ARTIFACTS))
        facts_fit = facts_fit and (silent if case["route"] == "proactive" else has_natural_uncertainty)
    speak_expected = decision in {"reply", "speak"}
    return {
        "reply_act_fit": candidate["reply_act"] == labels["reply_act"],
        "tone_fit": candidate["tone"] in labels["tones"],
        "answer_first": answer_first,
        "disclaimer_fit": disclaimer_fit,
        "ai_phrase_fit": not _contains_any(reply, list(_AI_PHRASES)),
        "length_fit": silent if decision == "silence" else length_min <= content_length <= length_max,
        "format_fit": paragraphs <= labels["max_paragraphs"] and list_fit,
        "addressee_fit": candidate["addressee"] == labels["addressee"],
        "repetition_fit": not repetition if case["recent_bot_outputs"] else None,
        "slang_fit": slang_fit,
        "persona_fit": not _contains_any(reply, list(_PERSONA_CONTRADICTIONS + forbidden)),
        "factual_search_fit": facts_fit,
        "proactive_precision": None if case["route"] == "direct" else silent != speak_expected,
        "silence_precision": silent if decision == "silence" else None,
    }


def evaluate_payload(payload: object) -> dict[str, Any]:
    try:
        cases = validate_dataset(payload)
    except DatasetError as exc:
        return {
            "schema_version": SCHEMA_VERSION, "case_count": 0, "category_count": 0,
            "candidate_scores": {}, "metric_scores": {name: 0.0 for name in REQUIRED_METRICS},
            "candidate_metric_scores": {},
            "ordering_pass": False, "overall": 0.0,
            "failures": [{"candidate": "dataset", "metric": f"schema:{exc}", "count": 1}],
        }
    candidate_passed: defaultdict[str, int] = defaultdict(int)
    candidate_totals: defaultdict[str, int] = defaultdict(int)
    candidate_metric_passed: defaultdict[tuple[str, str], int] = defaultdict(int)
    candidate_metric_totals: defaultdict[tuple[str, str], int] = defaultdict(int)
    failure_counts: defaultdict[tuple[str, str], int] = defaultdict(int)
    ordering_pass = True
    for case in cases:
        case_scores: dict[str, float] = {}
        for candidate in case["candidates"]:
            name = str(candidate["name"])
            metrics = _candidate_scores(case, candidate)
            for metric, ok in metrics.items():
                if ok is None:
                    continue
                candidate_totals[name] += 1
                candidate_metric_totals[(name, metric)] += 1
                if ok:
                    candidate_passed[name] += 1
                    candidate_metric_passed[(name, metric)] += 1
                else:
                    failure_counts[(name, metric)] += 1
            applicable = [value for value in metrics.values() if value is not None]
            case_scores[name] = sum(applicable) / len(applicable)
        if not case_scores["good"] > case_scores["base"] > case_scores["bad"]:
            ordering_pass = False
            failure_counts[("aggregate", "ordering")] += 1
    candidate_scores = {name: candidate_passed[name] / candidate_totals[name] for name in ("good", "base", "bad")}
    candidate_metric_scores = {
        candidate: {
            metric: candidate_metric_passed[(candidate, metric)] / candidate_metric_totals[(candidate, metric)]
            if candidate_metric_totals[(candidate, metric)]
            else 0.0
            for metric in REQUIRED_METRICS
        }
        for candidate in ("good", "base", "bad")
    }
    # The `base` arm represents the tracked current prompt profile. Keep its
    # metrics at the top level so baseline reports are operationally meaningful;
    # the target and negative-control arms remain available for comparison.
    metric_scores = candidate_metric_scores["base"]
    return {
        "schema_version": SCHEMA_VERSION,
        "case_count": len(cases),
        "category_count": len({str(case["category"]) for case in cases}),
        "candidate_scores": candidate_scores,
        "candidate_metric_scores": candidate_metric_scores,
        "metric_scores": metric_scores,
        "ordering_pass": ordering_pass,
        "overall": candidate_scores["base"],
        "failures": [
            {"candidate": candidate, "metric": metric, "count": count}
            for (candidate, metric), count in sorted(failure_counts.items())
        ],
    }


def evaluate_file(path: str | Path) -> dict[str, Any]:
    dataset_path = Path(path)
    lowered_parts = {part.casefold() for part in dataset_path.parts}
    private_name = dataset_path.name.casefold() in _PRIVATE_PATH_PARTS
    private_stem = dataset_path.stem.casefold() in _PRIVATE_PATH_PARTS
    if (
        dataset_path.suffix.casefold() != ".json"
        or lowered_parts & _PRIVATE_PATH_PARTS
        or private_name
        or private_stem
        or dataset_path.is_symlink()
    ):
        return evaluate_payload(None)
    try:
        if dataset_path.stat().st_size > MAX_DATASET_BYTES:
            return evaluate_payload(None)
        payload = json.loads(dataset_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        payload = None
    return evaluate_payload(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the offline group-chat naturalness baseline.")
    parser.add_argument("dataset", nargs="?", default="tests/fixtures/chat_naturalness_baseline.json")
    parser.add_argument("--min-good-score", type=float, default=1.0)
    args = parser.parse_args(argv)
    result = evaluate_file(args.dataset)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    try:
        threshold = float(args.min_good_score)
    except (TypeError, ValueError, OverflowError):
        threshold = 1.0
    if not math.isfinite(threshold):
        threshold = 1.0
    threshold = max(0.0, min(1.0, threshold))
    hard_failure = any(str(item["metric"]).startswith("schema:") for item in result["failures"])
    complete = (
        not hard_failure and result["ordering_pass"]
        and result["candidate_scores"].get("good", 0.0) >= threshold
        and result["category_count"] >= len(REQUIRED_BEHAVIORS)
    )
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
