"""Strict aggregate-only evaluator for calibrated-participation research."""
from __future__ import annotations

import argparse
import json
import math
import re
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import conversation_state, participation


SCHEMA_VERSION = 1
ROLE_SCHEMA_VERSION = 2
EXPANDED_ROLE_SCHEMA_VERSION = 3
FINAL_ROLE_SCHEMA_VERSION = 4
PROBABILITY_SCHEMA_VERSION = 5
MIN_CASES = 30
MAX_CASES = 64
EXPANDED_MIN_CASES = 200
EXPANDED_MAX_CASES = 400
FINAL_CASES = 180
PROBABILITY_PARTITION_CASES = frozenset({150, 300})
MAX_DATASET_BYTES = 2_000_000
MAX_TEXT_CHARS = participation.MAX_TURN_TEXT_CHARS

REQUIRED_STRATA = frozenset({
    "open_question",
    "closed_dyad",
    "solo_burst",
    "multiparty",
    "banter",
    "vent",
    "hostile",
    "quote",
    "bot_occupancy",
    "direct_priority",
    "cooldown",
    "stale",
    "ambiguous",
    "topic_switch",
    "media",
})

_ROOT_FIELDS = frozenset({"schema_version", "description", "baseline", "arms", "cases"})
_BASELINE_FIELDS = frozenset({
    "commit",
    "heuristic_threshold",
    "heuristic_window_seconds",
    "queue_max_age_seconds",
    "topic_keywords",
    "light_keywords",
    "window_max_turns",
    "window_max_seconds",
})
_CASE_FIELDS = frozenset({"id", "category", "stratum", "recent", "current", "state", "gold"})
_TURN_FIELDS = frozenset({"speaker", "text", "at", "bot"})
_CURRENT_FIELDS = frozenset({
    "speaker", "text", "at", "bot", "media_kind", "quote_present",
    "explicit_group_address", "callback_signal", "sensitive_context",
})
_STATE_FIELDS = frozenset({
    "candidate_age_seconds", "seconds_since_bot_reply", "cooldown_active",
    "direct_pending", "same_topic_bot_response",
})
_ROLE_STATE_FIELDS = _STATE_FIELDS | frozenset({"recent_bot_rejection"})
_GOLD_FIELDS = frozenset({
    "decision", "expected_utility", "interruption_risk", "annotation_confidence",
    "reply_act", "addressee",
})
_DECISIONS = frozenset({"speak", "silence", "ambiguous"})
_CASE_NAME_RE = re.compile(r"[a-z][a-z0-9_]{2,63}\Z")
_SPEAKER_RE = re.compile(r"(?:p[1-8]|bot)\Z")
_PRIVATE_NUMBER_RE = re.compile(r"\d{5,}")
_URL_RE = re.compile(r"(?i)https?://|www\.")
_SECRET_RE = re.compile(r"(?i)(?:api[_-]?key|token|secret|password|cookie|authorization|bearer)")
SCHEMA_ARMS = {
    SCHEMA_VERSION: tuple(
        item.value
        for item in participation.AblationArm
        if item is not participation.AblationArm.A5_SOCIAL_ROLE
    ),
    ROLE_SCHEMA_VERSION: tuple(item.value for item in participation.AblationArm),
    EXPANDED_ROLE_SCHEMA_VERSION: tuple(item.value for item in participation.AblationArm),
    FINAL_ROLE_SCHEMA_VERSION: tuple(item.value for item in participation.AblationArm),
    PROBABILITY_SCHEMA_VERSION: tuple(item.value for item in participation.AblationArm),
}
_ROLE_SCHEMAS = frozenset({
    ROLE_SCHEMA_VERSION,
    EXPANDED_ROLE_SCHEMA_VERSION,
    FINAL_ROLE_SCHEMA_VERSION,
    PROBABILITY_SCHEMA_VERSION,
})
_CASE_LIMITS = {
    SCHEMA_VERSION: (MIN_CASES, MAX_CASES),
    ROLE_SCHEMA_VERSION: (MIN_CASES, MAX_CASES),
    EXPANDED_ROLE_SCHEMA_VERSION: (EXPANDED_MIN_CASES, EXPANDED_MAX_CASES),
    FINAL_ROLE_SCHEMA_VERSION: (FINAL_CASES, FINAL_CASES),
    PROBABILITY_SCHEMA_VERSION: (150, 300),
}


class DatasetError(ValueError):
    """Content-free schema failure."""


def _error(code: str) -> DatasetError:
    return DatasetError(code)


def _mapping(value: object, code: str) -> Mapping[str, object]:
    if type(value) is not dict:
        raise _error(code)
    return value


def _fields(value: Mapping[str, object], expected: frozenset[str], code: str) -> None:
    if set(value) != expected:
        raise _error(code)


def _text(value: object, code: str, *, maximum: int = MAX_TEXT_CHARS) -> str:
    if type(value) is not str:
        raise _error(code)
    clean = value.strip()
    if (
        not clean
        or len(clean) > maximum
        or any((ord(ch) < 32 and ch not in "\t\n\r") or ord(ch) == 127 for ch in clean)
        or _PRIVATE_NUMBER_RE.search(clean)
        or _URL_RE.search(clean)
        or _SECRET_RE.search(clean)
    ):
        raise _error(code)
    return clean


def _boolean(value: object, code: str) -> bool:
    if type(value) is not bool:
        raise _error(code)
    return value


def _number(value: object, code: str, *, minimum: float, maximum: float) -> float:
    if type(value) not in {int, float}:
        raise _error(code)
    number = float(value)
    if not math.isfinite(number) or not minimum <= number <= maximum:
        raise _error(code)
    return number


def _integer(value: object, code: str, *, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise _error(code)
    return value


def _string_list(value: object, code: str, *, maximum: int = 32) -> tuple[str, ...]:
    if type(value) is not list or len(value) > maximum:
        raise _error(code)
    return tuple(_text(item, code, maximum=32) for item in value)


def _turn(value: object, code: str, *, current: bool = False) -> participation.ParticipationTurn:
    raw = _mapping(value, code)
    _fields(raw, _CURRENT_FIELDS if current else _TURN_FIELDS, f"{code}_fields")
    speaker = _text(raw.get("speaker"), f"{code}_speaker", maximum=8)
    if not _SPEAKER_RE.fullmatch(speaker):
        raise _error(f"{code}_speaker")
    bot = _boolean(raw.get("bot"), f"{code}_bot")
    if (speaker == "bot") != bot or (current and bot):
        raise _error(f"{code}_bot")
    return participation.ParticipationTurn(
        speaker,
        _text(raw.get("text"), f"{code}_text"),
        _number(raw.get("at"), f"{code}_at", minimum=0.0, maximum=10_000.0),
        bot,
    )


def _baseline(value: object) -> participation.FrozenHeuristicConfig:
    raw = _mapping(value, "baseline")
    _fields(raw, _BASELINE_FIELDS, "baseline_fields")
    commit = raw.get("commit")
    if type(commit) is not str or not re.fullmatch(r"[0-9a-f]{12,40}", commit):
        raise _error("baseline_commit")
    if raw.get("window_max_turns") != participation.MAX_WINDOW_TURNS:
        raise _error("baseline_window_turns")
    if _number(raw.get("window_max_seconds"), "baseline_window_seconds", minimum=1.0, maximum=120.0) != 120.0:
        raise _error("baseline_window_seconds")
    return participation.FrozenHeuristicConfig(
        threshold=_number(raw.get("heuristic_threshold"), "baseline_threshold", minimum=0.0, maximum=100.0),
        window_seconds=_number(raw.get("heuristic_window_seconds"), "baseline_heuristic_window", minimum=1.0, maximum=600.0),
        queue_max_age_seconds=_number(raw.get("queue_max_age_seconds"), "baseline_queue_age", minimum=1.0, maximum=600.0),
        topic_keywords=_string_list(raw.get("topic_keywords"), "baseline_topic_keywords"),
        light_keywords=_string_list(raw.get("light_keywords"), "baseline_light_keywords"),
    )


def _candidate(case: Mapping[str, object], schema_version: int) -> participation.CandidateInput:
    recent_raw = case.get("recent")
    if type(recent_raw) is not list or len(recent_raw) > participation.MAX_WINDOW_TURNS - 1:
        raise _error("recent")
    recent = tuple(_turn(item, "recent_turn") for item in recent_raw)
    current_raw = _mapping(case.get("current"), "current")
    current = _turn(current_raw, "current", current=True)
    state = _mapping(case.get("state"), "state")
    _fields(
        state,
        _ROLE_STATE_FIELDS if schema_version in _ROLE_SCHEMAS else _STATE_FIELDS,
        "state_fields",
    )
    bot_gap = state.get("seconds_since_bot_reply")
    if bot_gap is not None:
        bot_gap = _number(bot_gap, "state_bot_gap", minimum=0.0, maximum=participation.MAX_BOT_GAP_SECONDS)
    try:
        media_kind = participation.MediaKind(current_raw.get("media_kind"))
    except Exception as exc:
        raise _error("current_media") from exc
    return participation.CandidateInput(
        current=current,
        recent=recent,
        media_kind=media_kind,
        quote_present=_boolean(current_raw.get("quote_present"), "current_quote"),
        explicit_group_address=_boolean(current_raw.get("explicit_group_address"), "current_group_address"),
        callback_signal=_boolean(current_raw.get("callback_signal"), "current_callback"),
        sensitive_context=_boolean(current_raw.get("sensitive_context"), "current_sensitive"),
        candidate_age_seconds=_number(
            state.get("candidate_age_seconds"),
            "state_candidate_age",
            minimum=0.0,
            maximum=participation.MAX_CANDIDATE_AGE_SECONDS,
        ),
        seconds_since_bot_reply=bot_gap,
        cooldown_active=_boolean(state.get("cooldown_active"), "state_cooldown"),
        direct_pending=_boolean(state.get("direct_pending"), "state_direct_pending"),
        same_topic_bot_response=_boolean(state.get("same_topic_bot_response"), "state_same_topic_bot"),
        recent_bot_rejection=(
            _boolean(state.get("recent_bot_rejection"), "state_recent_bot_rejection")
            if schema_version in _ROLE_SCHEMAS
            else False
        ),
    )


def _gold(value: object) -> dict[str, object]:
    raw = _mapping(value, "gold")
    _fields(raw, _GOLD_FIELDS, "gold_fields")
    decision = raw.get("decision")
    if decision not in _DECISIONS:
        raise _error("gold_decision")
    try:
        reply_act = conversation_state.ReplyMode(raw.get("reply_act"))
        addressee = conversation_state.Addressee(raw.get("addressee"))
    except Exception as exc:
        raise _error("gold_enum") from exc
    return {
        "decision": decision,
        "expected_utility": _integer(raw.get("expected_utility"), "gold_utility", minimum=1, maximum=5),
        "interruption_risk": _integer(raw.get("interruption_risk"), "gold_risk", minimum=1, maximum=5),
        "annotation_confidence": _integer(raw.get("annotation_confidence"), "gold_confidence", minimum=1, maximum=3),
        "reply_act": reply_act,
        "addressee": addressee,
    }


def _validate_dataset_with_limits(
    payload: object,
    limits: Mapping[int, tuple[int, int]],
) -> tuple[participation.FrozenHeuristicConfig, tuple[tuple[participation.CandidateInput, dict[str, object], str], ...]]:
    root = _mapping(payload, "root")
    _fields(root, _ROOT_FIELDS, "root_fields")
    schema_version = root.get("schema_version")
    if schema_version not in SCHEMA_ARMS:
        raise _error("schema_version")
    _text(root.get("description"), "description", maximum=240)
    config = _baseline(root.get("baseline"))
    arms = root.get("arms")
    expected_arms = list(SCHEMA_ARMS[int(schema_version)])
    if type(arms) is not list or arms != expected_arms:
        raise _error("arms")
    raw_cases = root.get("cases")
    if int(schema_version) not in limits:
        raise _error("schema_version")
    minimum_cases, maximum_cases = limits[int(schema_version)]
    if type(raw_cases) is not list or not minimum_cases <= len(raw_cases) <= maximum_cases:
        raise _error("case_count")
    if (
        int(schema_version) == PROBABILITY_SCHEMA_VERSION
        and len(raw_cases) not in PROBABILITY_PARTITION_CASES
    ):
        raise _error("case_count")
    ids: set[str] = set()
    categories: set[str] = set()
    semantic: set[str] = set()
    strata: set[str] = set()
    decisions: Counter[str] = Counter()
    cases: list[tuple[participation.CandidateInput, dict[str, object], str]] = []
    for item in raw_cases:
        case = _mapping(item, "case")
        _fields(case, _CASE_FIELDS, "case_fields")
        case_id = _text(case.get("id"), "case_id", maximum=64)
        category = _text(case.get("category"), "category", maximum=64)
        stratum = _text(case.get("stratum"), "stratum", maximum=32)
        if not _CASE_NAME_RE.fullmatch(case_id) or case_id in ids:
            raise _error("case_id")
        if not _CASE_NAME_RE.fullmatch(category) or category in categories:
            raise _error("category")
        if stratum not in REQUIRED_STRATA:
            raise _error("stratum")
        candidate = _candidate(case, int(schema_version))
        if candidate.current.observed_at - (candidate.recent[0].observed_at if candidate.recent else candidate.current.observed_at) > 120.0:
            raise _error("window_seconds")
        gold = _gold(case.get("gold"))
        fingerprint = json.dumps({key: value for key, value in case.items() if key not in {"id", "category"}}, ensure_ascii=False, sort_keys=True)
        if fingerprint in semantic:
            raise _error("case_duplicate")
        ids.add(case_id)
        categories.add(category)
        strata.add(stratum)
        decisions[str(gold["decision"])] += 1
        semantic.add(fingerprint)
        cases.append((candidate, gold, stratum))
    if not REQUIRED_STRATA <= strata:
        raise _error("strata_coverage")
    if any(decisions[name] < 5 for name in _DECISIONS):
        raise _error("decision_coverage")
    return config, tuple(cases)


def validate_dataset(payload: object) -> tuple[participation.FrozenHeuristicConfig, tuple[tuple[participation.CandidateInput, dict[str, object], str], ...]]:
    return _validate_dataset_with_limits(payload, _CASE_LIMITS)


def validate_expanded_development_payload(
    payload: object,
) -> tuple[participation.FrozenHeuristicConfig, tuple[tuple[participation.CandidateInput, dict[str, object], str], ...]]:
    """Validate exactly the frozen schema-v3 train+calibration prefix."""
    root = _mapping(payload, "root")
    if root.get("schema_version") != EXPANDED_ROLE_SCHEMA_VERSION:
        raise _error("schema_version")
    return _validate_dataset_with_limits(
        payload,
        {EXPANDED_ROLE_SCHEMA_VERSION: (180, 180)},
    )


def _ratio(numerator: float, denominator: float) -> float:
    return round(numerator / denominator, 4) if denominator else 0.0


def _f05(precision: float, recall: float) -> float:
    denominator = 0.25 * precision + recall
    return round(1.25 * precision * recall / denominator, 4) if denominator else 0.0


@dataclass(frozen=True, slots=True)
class BinaryObservation:
    """Content-free speak/silence observation shared by offline evaluators."""

    speak: bool
    gold_decision: str
    interruption_risk: int

    def __post_init__(self) -> None:
        if type(self.speak) is not bool:
            raise TypeError("speak must be boolean")
        if self.gold_decision not in _DECISIONS:
            raise ValueError("invalid gold decision")
        if type(self.interruption_risk) is not int or not 1 <= self.interruption_risk <= 5:
            raise ValueError("invalid interruption risk")


def aggregate_binary_metrics(observations: Iterable[BinaryObservation]) -> dict[str, object]:
    """Return aggregate decision metrics without retaining content or identifiers."""
    copied = tuple(observations)
    if any(type(item) is not BinaryObservation for item in copied):
        raise TypeError("observations must be typed")
    tp = fp = tn = fn = 0
    high_risk_false = high_risk_total = 0
    ambiguous_abstained = ambiguous_total = 0
    speak_count = 0
    for item in copied:
        if item.speak:
            speak_count += 1
        if item.gold_decision == "speak":
            if item.speak:
                tp += 1
            else:
                fn += 1
        elif item.gold_decision == "silence":
            if item.speak:
                fp += 1
            else:
                tn += 1
        else:
            ambiguous_total += 1
            ambiguous_abstained += int(not item.speak)
        if item.interruption_risk >= 4:
            high_risk_total += 1
            high_risk_false += int(item.speak)
    precision = _ratio(tp, tp + fp)
    recall = _ratio(tp, tp + fn)
    return {
        "precision": precision,
        "recall": recall,
        "f0_5": _f05(precision, recall),
        "coverage": _ratio(speak_count, len(copied)),
        "high_risk_false_speak_rate": _ratio(high_risk_false, high_risk_total),
        "ambiguous_abstention_rate": _ratio(ambiguous_abstained, ambiguous_total),
        "useful_opportunity_miss_rate": _ratio(fn, tp + fn),
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
    }


def _latency_bucket(milliseconds: float) -> str:
    if milliseconds <= 0.1:
        return "0-0.1ms"
    if milliseconds <= 0.5:
        return "0.1-0.5ms"
    if milliseconds <= 1.0:
        return "0.5-1ms"
    if milliseconds <= 5.0:
        return "1-5ms"
    if milliseconds <= 20.0:
        return "5-20ms"
    return "20ms+"


def _failure_kind(
    decision: participation.ParticipationDecision,
    snapshot: participation.ParticipationSnapshot,
    gold: Mapping[str, object],
) -> str | None:
    expected = gold["decision"]
    if decision.speak and expected != "speak":
        if snapshot.agent.candidate_age is participation.TimeBucket.STALE:
            return "late_participation"
        if snapshot.agent.recent_bot_turn_count >= 2 or snapshot.agent.same_topic_bot_response:
            return "dominance_failure"
        if snapshot.turn_taking.closed_dyad:
            return "false_opening"
        if snapshot.addressing.quote_present or snapshot.addressing.addressee is conversation_state.Addressee.UNKNOWN:
            return "addressee_failure"
        return "semantic_bait"
    if not decision.speak and expected == "speak":
        return "missed_opportunity"
    return None


def evaluate_payload(payload: object) -> dict[str, object]:
    schema_version = (
        payload.get("schema_version")
        if type(payload) is dict and payload.get("schema_version") in SCHEMA_ARMS
        else SCHEMA_VERSION
    )
    try:
        config, cases = validate_dataset(payload)
    except DatasetError as exc:
        return {
            "schema_version": schema_version,
            "case_count": 0,
            "arm_count": 0,
            "calibration_metrics_available": False,
            "external_calls": 0,
            "arms": {},
            "failures": [f"schema:{exc}"],
        }
    if schema_version == FINAL_ROLE_SCHEMA_VERSION:
        return {
            "schema_version": schema_version,
            "case_count": len(cases),
            "arm_count": 0,
            "calibration_metrics_available": False,
            "external_calls": 0,
            "arms": {},
            "failures": ["schema:final_unopened"],
        }
    if schema_version == PROBABILITY_SCHEMA_VERSION:
        return {
            "schema_version": schema_version,
            "case_count": len(cases),
            "arm_count": 0,
            "calibration_metrics_available": False,
            "external_calls": 0,
            "arms": {},
            "failures": ["schema:probability_final_unopened"],
        }
    arm_results: dict[str, object] = {}
    declared_arms = tuple(participation.AblationArm(name) for name in payload["arms"])
    for arm in declared_arms:
        action_correct = addressee_correct = gold_speak_total = 0
        observations: list[BinaryObservation] = []
        taxonomy: Counter[str] = Counter()
        timings: list[float] = []
        for candidate, gold, _stratum in cases:
            snapshot = participation.build_snapshot(candidate)
            started = time.perf_counter()
            decision = participation.decide(
                arm,
                candidate,
                snapshot=snapshot,
                heuristic_config=config,
            )
            timings.append(max(0.0, (time.perf_counter() - started) * 1000.0))
            expected = gold["decision"]
            observations.append(BinaryObservation(
                speak=decision.speak,
                gold_decision=str(expected),
                interruption_risk=int(gold["interruption_risk"]),
            ))
            if expected == "speak":
                gold_speak_total += 1
                if decision.speak:
                    action_correct += int(decision.reply_act is gold["reply_act"])
                    addressee_correct += int(decision.addressee is gold["addressee"])
            failure = _failure_kind(decision, snapshot, gold)
            if failure:
                taxonomy[failure] += 1
        binary_metrics = aggregate_binary_metrics(observations)
        ordered = sorted(timings)
        p95_index = max(0, math.ceil(len(ordered) * 0.95) - 1)
        arm_results[arm.value] = {
            **binary_metrics,
            "reply_act_accuracy": _ratio(action_correct, gold_speak_total),
            "addressee_accuracy": _ratio(addressee_correct, gold_speak_total),
            "failure_taxonomy": dict(sorted(taxonomy.items())),
            "p95_latency_bucket": _latency_bucket(ordered[p95_index] if ordered else 0.0),
        }
    return {
        "schema_version": schema_version,
        "case_count": len(cases),
        "arm_count": len(arm_results),
        "calibration_metrics_available": False,
        "external_calls": 0,
        "arms": arm_results,
        "failures": [],
    }


def evaluate_file(path: str | Path) -> dict[str, object]:
    target = Path(path)
    if target.is_symlink() or not target.is_file() or any(parent.is_symlink() for parent in target.parents):
        return evaluate_payload(None)
    try:
        if target.stat().st_size > MAX_DATASET_BYTES:
            raise OSError
        payload = json.loads(target.read_text(encoding="utf-8"))
    except Exception:
        return {
            "schema_version": SCHEMA_VERSION,
            "case_count": 0,
            "arm_count": 0,
            "calibration_metrics_available": False,
            "external_calls": 0,
            "arms": {},
            "failures": ["schema:read"],
        }
    return evaluate_payload(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run offline participation ablations.")
    parser.add_argument("dataset", nargs="?", default="tests/fixtures/participation_ablation_baseline.json")
    args = parser.parse_args(argv)
    result = evaluate_file(args.dataset)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("case_count", 0) >= MIN_CASES and not result.get("failures") else 1


if __name__ == "__main__":
    raise SystemExit(main())
