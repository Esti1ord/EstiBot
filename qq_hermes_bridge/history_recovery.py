"""On-demand native QQ history recovery into the existing raw archive owner."""
from __future__ import annotations

import asyncio
import math
from collections import Counter
from datetime import datetime


def time_window(after, before):
    values = [datetime.fromisoformat(v) for v in (after, before)]
    if any(v.tzinfo is None for v in values) or values[0] > values[1]:
        raise ValueError("invalid recovery window")
    return tuple(v.timestamp() for v in values)


def valid_message(message, group_id):
    return (type(message) is dict and str(message.get("group_id")) == str(group_id)
            and message.get("message_type") == "group"
            and type(message.get("time")) in {int, float} and math.isfinite(message["time"])
            and type(message.get("message_id")) in {str, int} and str(message["message_id"]) != "")


async def recover(archive, call, *, group_id, bot_id, after, before, max_pages=20,
                  excluded=lambda message_id: False, timeout_seconds=120):
    """Read oldest-boundary pages; keep partial success and honest coverage.

    Never call ordinary event handlers, learning, OCR, models or QQ sends.
    Native history availability is not proof that every offline message synced.
    """
    if type(max_pages) is not int or not 1 <= max_pages <= 50:
        raise ValueError("invalid page limit")
    start, end = time_window(after, before)
    counts, cursor, seen = Counter(), "", set()
    coverage = "page_limit"

    def persist(messages):
        result = Counter()
        for m in sorted(messages, key=lambda item: (item["time"], str(item["message_id"]))):
            mid = str(m["message_id"])
            if not start <= m["time"] <= end or mid in seen:
                continue
            seen.add(mid)
            if excluded(mid):
                result["excluded"] += 1
                continue
            result[archive.archive_history(m, bot_id=bot_id)] += 1
        return result

    try:
        async with asyncio.timeout(timeout_seconds):
            for _ in range(max_pages):
                try:
                    response = await call("get_group_msg_history", {
                        "group_id": str(group_id), "message_seq": cursor, "count": 100,
                        "reverse_order": True,
                        "disable_get_url": True, "parse_mult_msg": False, "quick_reply": True,
                    })
                except Exception:
                    coverage = "source_unavailable"
                    break
                counts["pages"] += 1
                if type(response) is not dict or response.get("status") != "ok":
                    coverage = "source_unavailable"
                    break
                data = response.get("data")
                messages = data.get("messages") if type(data) is dict else None
                if type(messages) is not list or len(messages) > 1000:
                    coverage = "invalid_response"
                    break
                if not messages:
                    coverage = "no_more_available"
                    break
                if any(not valid_message(m, group_id) for m in messages):
                    coverage = "invalid_response"
                    break
                counts["read"] += len(messages)
                counts.update(await asyncio.to_thread(persist, messages))
                # OneBot short IDs are hashes, not chronological sequence IDs.
                # Use QQ's real sequence to order bursts sharing one second.
                def source_order(m):
                    sequence = m.get("real_seq")
                    if type(sequence) is int or (type(sequence) is str and sequence.isdecimal()):
                        return m["time"], int(sequence)
                    return m["time"], 0
                oldest = min(messages, key=source_order)
                if oldest["time"] < start:
                    coverage = "start_reached"
                    break
                next_cursor = str(oldest["message_id"])
                if next_cursor == cursor:
                    coverage = "stalled"
                    break
                cursor = next_cursor
    except TimeoutError:
        coverage = "timeout"
    return {"coverage": coverage, **{name: counts[name] for name in
            ("pages", "read", "stored", "skipped", "excluded", "invalid", "error")},
            "note": "仅补存 QQ 接口实际返回的原文，不能保证掉线期间所有消息均已同步。"}
