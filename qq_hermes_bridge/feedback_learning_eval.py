"""Offline aggregate-only replay for bounded feedback learning."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from . import style_learning


SCHEMA_VERSION = 1
_ALLOWED_EXPECTATIONS = {"unqualified", "reinforced", "unchanged", "user_disabled"}
_REQUIRED_SCENARIOS: dict[str, dict[str, object]] = {
    "bad-group-preference-recovers": {
        "seed": {"target": "group", "feature_name": "mild_teasing", "feature_value": "present", "count": 2},
        "feedback": [{"kind": "negative", "speaker": 301}],
        "expect": "unqualified",
    },
    "good-group-preference-is-reinforced": {
        "seed": {"target": "group", "feature_name": "message_length", "feature_value": "short", "count": 2},
        "feedback": [{"kind": "positive", "speaker": 302}],
        "expect": "reinforced",
    },
    "engagement-alone-does-not-game-qualification": {
        "seed": {"target": "group", "feature_name": "humor", "feature_value": "present", "count": 1},
        "feedback": [
            {"kind": "ambiguous", "speaker": 303},
            {"kind": "ambiguous", "speaker": 304},
            {"kind": "ambiguous", "speaker": 305},
        ],
        "expect": "unchanged",
    },
    "explicit-user-rejection-removes-bad-preference": {
        "seed": {"target": "user", "feature_name": "directness", "feature_value": "direct", "count": 2},
        "feedback": [{"kind": "rejection", "speaker": 306}],
        "expect": "user_disabled",
    },
}


def _key(number: int) -> str:
    return f"{number:032x}"


def _signal(kind: str) -> style_learning.FeedbackSignal:
    mapping = {
        "positive": style_learning.FeedbackSignal(
            style_learning.FeedbackSignalKind.EXPLICIT_APPROVAL,
            style_learning.FeedbackPolarity.POSITIVE,
            style_learning.FeedbackStrength.HIGH,
        ),
        "negative": style_learning.FeedbackSignal(
            style_learning.FeedbackSignalKind.EXPLICIT_CORRECTION,
            style_learning.FeedbackPolarity.NEGATIVE,
            style_learning.FeedbackStrength.HIGH,
        ),
        "ambiguous": style_learning.FeedbackSignal(
            style_learning.FeedbackSignalKind.AMBIGUOUS_ACTIVITY,
            style_learning.FeedbackPolarity.AMBIGUOUS,
            style_learning.FeedbackStrength.WEAK,
        ),
        "rejection": style_learning.FeedbackSignal(
            style_learning.FeedbackSignalKind.PREFERENCE_REJECTION,
            style_learning.FeedbackPolarity.NEGATIVE,
            style_learning.FeedbackStrength.HIGH,
            ("directness",),
        ),
    }
    return mapping.get(kind, style_learning.FeedbackSignal())


def _valid_case(value: object) -> bool:
    if type(value) is not dict or set(value) != {"id", "seed", "feedback", "expect"}:
        return False
    if type(value.get("id")) is not str or not value["id"] or len(value["id"]) > 64:
        return False
    if value.get("expect") not in _ALLOWED_EXPECTATIONS:
        return False
    seed = value.get("seed")
    feedback = value.get("feedback")
    expected = _REQUIRED_SCENARIOS.get(value["id"])
    return bool(
        type(seed) is dict
        and type(feedback) is list
        and len(feedback) <= 16
        and expected is not None
        and seed == expected["seed"]
        and feedback == expected["feedback"]
        and value["expect"] == expected["expect"]
    )


def _run_case(raw: dict[str, Any], root: Path, case_number: int) -> bool:
    policy = style_learning.StyleLearningPolicy(
        min_samples=2,
        min_distinct_speakers=2,
        confidence_threshold=0.5,
        user_min_samples=2,
        user_min_span_seconds=60,
        user_confidence_threshold=0.5,
    )
    feedback_policy = style_learning.FeedbackPolicy(
        ambiguous_min_distinct_speakers=3,
        repair_threshold=3,
        max_feedback_count=100,
    )
    repository = style_learning.SQLiteStyleProfileRepository(root / f"case-{case_number}", policy=policy)
    seed = raw["seed"]
    target = seed.get("target")
    feature_name = seed.get("feature_name")
    feature_value = seed.get("feature_value")
    count = seed.get("count")
    if target not in {"group", "user"} or type(feature_name) is not str or type(feature_value) is not str or type(count) is not int or not 1 <= count <= 8:
        return False
    user_key = _key(900 + case_number)
    if target == "group":
        try:
            observation = style_learning.FeatureObservation(((feature_name, feature_value),))
        except Exception:
            return False
        for index in range(count):
            repository.observe(observation, speaker_key=_key(100 + index), now=100 + index * 100)
    else:
        try:
            observation = style_learning.UserPreferenceObservation(((feature_name, feature_value, True),))
        except Exception:
            return False
        for index in range(count):
            repository.observe_user(observation, speaker_key=user_key, now=100 + index * 100)

    if target == "group":
        before_signal = next(iter(repository.load_profile(now=1000).signals), None)
        before_count = before_signal.sample_count if before_signal is not None else 0
    else:
        before_profile = repository.load_user_profile(speaker_key=user_key, now=1000)
        before_count = before_profile.signals[0].sample_count if before_profile.signals else 0

    for index, item in enumerate(raw["feedback"]):
        if type(item) is not dict or set(item) != {"kind", "speaker"}:
            return False
        current = _signal(item.get("kind"))
        speaker_number = item.get("speaker")
        if current.kind is style_learning.FeedbackSignalKind.NONE or type(speaker_number) is not int:
            return False
        if target == "group":
            trace = style_learning.StyleApplicationTrace(
                group_features=((feature_name, feature_value),),
                route="direct",
                user_key=user_key,
            )
        else:
            trace = style_learning.StyleApplicationTrace(
                user_preferences=((feature_name, style_learning.trace_user_value(feature_name, feature_value)),),
                route="direct",
                user_key=user_key,
            )
        repository.record_feedback(
            event_key=_key(2000 + case_number * 32 + index),
            speaker_key=_key(speaker_number),
            user_key=user_key,
            signal=current,
            updates=style_learning.aggregate_updates(current, trace),
            mode=style_learning.FeedbackMode.APPLY,
            policy=feedback_policy,
            now=2000 + index,
        )

    expectation = raw["expect"]
    if target == "group":
        profile = repository.load_profile(now=3000)
        result_signal = next(iter(profile.signals), None)
        if result_signal is None:
            return expectation == "unqualified"
        if expectation == "unqualified":
            return not result_signal.qualified
        if expectation == "reinforced":
            return result_signal.sample_count > before_count and result_signal.qualified
        if expectation == "unchanged":
            return result_signal.sample_count == before_count
        return False
    profile = repository.load_user_profile(speaker_key=user_key, now=3000)
    if expectation == "user_disabled":
        return profile.qualified_count == 0
    if expectation == "reinforced":
        return bool(profile.signals and profile.signals[0].sample_count > before_count)
    if expectation == "unchanged":
        return bool(profile.signals and profile.signals[0].sample_count == before_count)
    return False


def evaluate_file(path: str | Path) -> dict[str, object]:
    target = Path(path)
    if target.is_symlink() or not target.is_file() or any(parent.is_symlink() for parent in target.parents):
        return {"schema_version": SCHEMA_VERSION, "case_count": 0, "passed": 0, "score": 0.0, "failures": ["schema:path"]}
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except Exception:
        return {"schema_version": SCHEMA_VERSION, "case_count": 0, "passed": 0, "score": 0.0, "failures": ["schema:read"]}
    if (
        type(payload) is not dict
        or set(payload) != {"schema_version", "cases"}
        or payload.get("schema_version") != SCHEMA_VERSION
        or type(payload.get("cases")) is not list
    ):
        return {"schema_version": SCHEMA_VERSION, "case_count": 0, "passed": 0, "score": 0.0, "failures": ["schema:root"]}
    cases = payload["cases"]
    case_ids = [item.get("id") for item in cases if type(item) is dict]
    if (
        len(cases) != len(_REQUIRED_SCENARIOS)
        or len(set(case_ids)) != len(case_ids)
        or set(case_ids) != set(_REQUIRED_SCENARIOS)
        or any(not _valid_case(item) for item in cases)
    ):
        return {"schema_version": SCHEMA_VERSION, "case_count": len(cases), "passed": 0, "score": 0.0, "failures": ["schema:case"]}
    failures: list[str] = []
    passed = 0
    with TemporaryDirectory(prefix="feedback-replay-") as directory:
        root = Path(directory)
        for index, case in enumerate(cases):
            try:
                ok = _run_case(case, root, index)
            except Exception:
                ok = False
            if ok:
                passed += 1
            else:
                failures.append(str(case["id"]))
    return {
        "schema_version": SCHEMA_VERSION,
        "case_count": len(cases),
        "passed": passed,
        "score": passed / len(cases) if cases else 0.0,
        "failures": failures,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run aggregate-only feedback learning replay.")
    parser.add_argument("dataset", nargs="?", default="tests/fixtures/feedback_learning_replay.json")
    args = parser.parse_args(argv)
    result = evaluate_file(args.dataset)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("score") == 1.0 and not result.get("failures") else 1


if __name__ == "__main__":
    raise SystemExit(main())
