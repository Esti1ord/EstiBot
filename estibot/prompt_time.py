"""Date context helpers for prompt construction."""
from __future__ import annotations

from datetime import datetime, timedelta
from datetime import timezone
import math


CHAT_TIMEZONE = timezone(timedelta(hours=8))


def message_timestamp(value: object) -> float | None:
    """Normalize recorded seconds/aware ISO time; never invent a missing time."""
    try:
        if type(value) is str:
            recorded = datetime.fromisoformat(value)
            if recorded.tzinfo is None:
                return None
            value = recorded.timestamp()
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            return None
        datetime.fromtimestamp(value, CHAT_TIMEZONE)
        return float(value)
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def message_time_label(value: object) -> str:
    timestamp = message_timestamp(value)
    return (datetime.fromtimestamp(timestamp, CHAT_TIMEZONE).isoformat(timespec="seconds")
            if timestamp is not None else "未记录")


def current_date_context(now: datetime | None = None) -> str:
    dt = now if now is not None else datetime.now(CHAT_TIMEZONE)
    # Explicit naive fixture times represent the chat clock, never the host's
    # deployment timezone. Aware values describe instants and are converted.
    dt = dt.replace(tzinfo=CHAT_TIMEZONE) if dt.tzinfo is None else dt.astimezone(CHAT_TIMEZONE)
    weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][dt.weekday()]
    tz = dt.strftime("%Z") or "本地时区"
    offset = dt.strftime("%z")
    return f"当前日期：{dt:%Y-%m-%d}（{weekday}，{tz}{offset}）。相对时间必须按这个日期解释：今天={dt:%Y-%m-%d}，昨天={(dt - timedelta(days=1)):%Y-%m-%d}，昨晚/昨夜通常指 {(dt - timedelta(days=1)):%Y-%m-%d} 晚间到 {dt:%Y-%m-%d} 凌晨。"
