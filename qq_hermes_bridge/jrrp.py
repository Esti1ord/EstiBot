"""Deterministic JRRP (今日人品) command helpers.

File paths and logging callbacks are provided by callers so this module can be
reused by other chat bridges without depending on QQ bot runtime globals.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from . import matching

_SIGN_RANGES = (
    ("大吉", 90, 100),
    ("中吉", 75, 89),
    ("小吉", 60, 74),
    ("平", 45, 59),
    ("小凶", 25, 44),
    ("凶", 0, 24),
)


def _load_builtin_results() -> dict[str, Any]:
    """The bundled data is a mechanical transcription of root word.md."""
    data = json.loads(Path(__file__).with_name("jrrp_signs.json").read_text(encoding="utf-8"))
    signs = data["levels"]
    return {
        "levels": [
            {"name": name, "min": low, "max": high, **signs[name]}
            for name, low, high in _SIGN_RANGES
        ]
    }


DEFAULT_RESULTS: dict[str, Any] = _load_builtin_results()
# Flat top at 70..80, with an exponential low tail and Gaussian high tail.
# Balance the outer tails; the plateau is symmetric around integer score 75.
# Count half of P(75) on each side: both halves have exactly 50% probability.
# P(75) ~= 3.843%, P(1) ~= 0.00069%, P(100) ~= 0.0291%.
# No rounding, rejection, endpoint clamping or spike at either plateau edge.
_JRRP_RAW_SCORE_WEIGHTS: tuple[float, ...] = tuple(
    math.exp((score - 70) / 8) if score < 70 else
    1.0 if score <= 80 else
    math.exp(-0.5 * ((score - 80) / 6.4) ** 2)
    for score in range(101)
)
_JRRP_LOW_SIDE_SCALE = sum(_JRRP_RAW_SCORE_WEIGHTS[81:]) / sum(_JRRP_RAW_SCORE_WEIGHTS[:70])
JRRP_SCORE_WEIGHTS: tuple[float, ...] = tuple(
    weight * _JRRP_LOW_SIDE_SCALE if score < 70 else weight
    for score, weight in enumerate(_JRRP_RAW_SCORE_WEIGHTS)
)
JRRP_SCORE_TOTAL_WEIGHT = sum(JRRP_SCORE_WEIGHTS)
JRRP_SCORE_PROBABILITIES: tuple[float, ...] = tuple(
    weight / JRRP_SCORE_TOTAL_WEIGHT for weight in JRRP_SCORE_WEIGHTS
)
DEFAULT_LEVEL = DEFAULT_RESULTS["levels"][3]
JRRP_DRAW_VERSION = "sign-v2"
ALREADY_DRAWN_REPLY = "今朝签已定，翌日卦重求"


def is_jrrp_command(text: str) -> bool:
    """Trigger only when the whole normalized message equals jrrp."""
    return matching.exact_normalized_match(text, "jrrp") | matching.exact_normalized_match(text, "jrro")


def load_json_dict(path: Path, *, on_error: Callable[[Exception], None] | None = None) -> dict[str, Any]:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    except Exception as exc:
        if on_error is not None:
            on_error(exc)
    return {}


def save_json_dict(path: Path, state: dict[str, Any], *, on_error: Callable[[Exception], None] | None = None) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        if on_error is not None:
            on_error(exc)


def pick_sign_part(options: Any, seed: str, salt: str) -> Any:
    if not isinstance(options, list) or not options:
        return ""
    index = int(hashlib.sha256(f"{seed}:{salt}".encode("utf-8")).hexdigest()[:8], 16) % len(options)
    return options[index]


def score_for_seed(seed: str) -> int:
    rng = random.Random(f"{seed}:score")
    return rng.choices(range(101), weights=JRRP_SCORE_PROBABILITIES, k=1)[0]


def _matching_level(levels: Any, score: int) -> dict[str, Any] | None:
    if not isinstance(levels, list):
        return None
    for level in levels:
        if not isinstance(level, dict) or "min" not in level or "max" not in level or not level.get("name"):
            continue
        try:
            lo = int(level["min"])
            hi = int(level["max"])
        except Exception:
            continue
        if lo <= hi and lo <= score <= hi:
            return level
    return None


def level_for_score(results: dict[str, Any], score: int) -> dict[str, Any]:
    levels = results.get("levels") if isinstance(results, dict) else None
    return _matching_level(levels, score) or _matching_level(DEFAULT_RESULTS["levels"], score) or DEFAULT_LEVEL


def _complete_sign_level(level: dict[str, Any]) -> bool:
    if not isinstance(level.get("签级"), str):
        return False
    for field in ("签题", "签诗", "解曰", "宜", "忌", "签语", "赠言"):
        values = level.get(field)
        if not isinstance(values, list) or not values:
            return False
        if field in {"签诗", "宜", "忌"} and any(
            not isinstance(group, list) or len(group) != 4 for group in values
        ):
            return False
    return True


def build_jrrp_reply(
    user_id: Any,
    nickname: str = "",
    now: datetime | None = None,
    *,
    load_state_fn: Callable[[], dict[str, Any]],
    save_state_fn: Callable[[dict[str, Any]], None],
    load_results_fn: Callable[[], dict[str, Any]],
) -> tuple[str, bool]:
    now = now or datetime.now()
    qq = str(user_id or "0")
    day = now.strftime("%Y%m%d")
    # Give each user one fresh draw after the sign-format migration without
    # deleting historical records or allowing repeated draws in this version.
    state_key = f"{JRRP_DRAW_VERSION}:{day}:{qq}"
    state = load_state_fn()
    if state_key in state:
        return ALREADY_DRAWN_REPLY, False
    seed = f"{day}:{qq}"
    score = score_for_seed(seed)
    results = load_results_fn()
    level = level_for_score(results, score)
    # Old custom entry files remain readable, but the complete supplied sign
    # library is used unless a custom level provides all new-format fields.
    if not _complete_sign_level(level):
        level = level_for_score({}, score)
    level_name = str(level["name"])
    title = pick_sign_part(level["签题"], seed, "title")
    poem = pick_sign_part(level["签诗"], seed, "poem")
    explanation = pick_sign_part(level["解曰"], seed, "explanation")
    suitable = pick_sign_part(level["宜"], seed, "suitable")
    unsuitable = pick_sign_part(level["忌"], seed, "unsuitable")
    sign_words = pick_sign_part(level["签语"], seed, "sign_words")
    gift = pick_sign_part(level["赠言"], seed, "gift")
    reply = "\n".join((
        "【今日人品签】",
        f"第 {score:03d} 签 · {level_name} · {level['签级']}",
        f"人品：{score}/100",
        f"签题：{title}",
        "━━━━━━━━━━",
        "【签诗】",
        *(str(line) for line in poem),
        "【解曰】",
        str(explanation),
        "【宜】" + "｜".join(str(item) for item in suitable),
        "【忌】" + "｜".join(str(item) for item in unsuitable),
        "【签语】",
        str(sign_words),
        "━━━━━━━━━━",
        str(gift),
    ))
    state[state_key] = {"seed": seed, "score": score, "level": level_name, "ts": now.isoformat()}
    save_state_fn(state)
    return reply, True
