"""Content-free lotteries and optional-candidate freshness; no IO here.

Callers retain group/private checks, real-at admission, rate limits and feature
switches. A lottery result is not a participation decision or permission to send.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Literal, Mapping

DEFAULT_ENGAGE = 0.2
DEFAULT_SEND = 0.5
TIME_BUCKET_SECONDS = 60
DEFAULT_SEND_MAX_SECONDS = 30.0


def configured_seconds(raw: str | None) -> float:
    try:
        value = float(raw)
    except (ValueError, TypeError, OverflowError):
        return DEFAULT_SEND_MAX_SECONDS
    return value if math.isfinite(value) and value > 0 else DEFAULT_SEND_MAX_SECONDS


def stale_reason(*, enqueued_at: object, now: float, anchor_time: object,
                 wall_now: float, anchor_present: bool, queue_seconds: float,
                 anchor_seconds: float) -> str:
    """Use separate monotonic queue and wall-clock anchor ages; never infer time."""
    if (type(enqueued_at) not in (int, float) or not math.isfinite(enqueued_at)
            or enqueued_at < 0 or now < enqueued_at or now - enqueued_at > queue_seconds):
        return "queue_age"
    if (not anchor_present or type(anchor_time) not in (int, float)
            or not math.isfinite(anchor_time) or anchor_time <= 0
            or wall_now - anchor_time > anchor_seconds):
        return "anchor_stale"
    return ""


@dataclass(frozen=True)
class GateDecision:
    enter: bool
    p: float
    seed: str
    kind: Literal["opportunity", "send"]


def _valid_probability(value: object) -> bool:
    return type(value) in (int, float) and 0 <= value <= 1 and math.isfinite(value)


def configured_probability(raw: str | None, *, default: float) -> float:
    """Parse an env value, retaining the frozen default on invalid input."""
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError):
        return default
    return value if _valid_probability(value) else default


def _probability(group_id: int, overrides: Mapping[int, float], default: float,
                 fallback: float) -> float:
    default = default if _valid_probability(default) else fallback
    value = overrides.get(group_id, default)
    return float(value if _valid_probability(value) else default)


def _draw(group_id: int, event: dict, kind: str) -> tuple[float, str]:
    if type(group_id) is not int or group_id <= 0:
        raise ValueError("speech_gate_group")
    if type(event) is not dict:
        raise ValueError("speech_gate_event")
    message_id = event.get("message_id")
    if type(message_id) not in (str, int):
        raise ValueError("speech_gate_event")
    message_id = str(message_id)
    digits = message_id.removeprefix("-")
    if not 1 <= len(message_id) <= 80 or not digits.isascii() or not digits.isdecimal():
        raise ValueError("speech_gate_event")
    # Normalize the integer/string forms used by OneBot. Event time, not the
    # receiving process clock, keeps delayed delivery and retries reproducible.
    timestamp = event.get("time", 0)
    if type(timestamp) not in (int, float) or (type(timestamp) is float and not math.isfinite(timestamp)) or timestamp < 0:
        raise ValueError("speech_gate_event")
    bucket = int(timestamp // TIME_BUCKET_SECONDS)
    payload = json.dumps(["speech-gate-v1", kind, group_id, int(message_id), bucket], separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("ascii")).digest()
    # 53 bits are exactly representable; a 64-bit float ratio can round to 1.
    draw = (int.from_bytes(digest[:8], "big") >> 11) / (1 << 53)
    return draw, digest.hex()


def opportunity_gate(group_id: int, event: dict, *, engage_by_group: Mapping[int, float],
                     default_p: float) -> GateDecision:
    draw, seed = _draw(group_id, event, "opportunity")
    p = _probability(group_id, engage_by_group, default_p, DEFAULT_ENGAGE)
    return GateDecision(draw < p, p, seed, "opportunity")


def send_gate(group_id: int, event: dict, *, send_by_group: Mapping[int, float],
              default_p: float, obligation: bool) -> GateDecision:
    if obligation is True:
        # A platform-confirmed obligation needs neither metadata nor a draw.
        return GateDecision(True, 1.0, "", "send")
    draw, seed = _draw(group_id, event, "send")
    p = _probability(group_id, send_by_group, default_p, DEFAULT_SEND)
    return GateDecision(draw < p, p, seed, "send")
