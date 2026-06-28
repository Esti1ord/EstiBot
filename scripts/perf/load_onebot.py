import argparse
import asyncio
import importlib.util
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

BRIDGE_PATH = REPO_ROOT / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_perf_smoke", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def configure_bridge(bridge, *, group_ids: list[int], coalesce_window_ms: int, max_pending: int) -> None:
    bridge.log = lambda obj: None
    bridge.BRIDGE_INBOUND_TOKEN = ""
    bridge.TARGET_GROUP_ID = group_ids[0]
    bridge.ALLOWED_GROUP_IDS = set(group_ids)
    bridge.BOT_QQ = "999"
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.USER_COOLDOWN_SECONDS = 0.0
    bridge.MAX_PENDING_DIRECT_REPLIES = max_pending
    bridge.DIRECT_COALESCE_WINDOW_MS = coalesce_window_ms
    bridge.DIRECT_FAST_MODEL_ALIAS = ""
    bridge.DIRECT_STRONG_MODEL_ALIAS = ""
    bridge.DIRECT_CHAT_MODEL_PROVIDER = ""
    bridge.DIRECT_CHAT_MODEL_BASE_URL = ""
    bridge.DIRECT_CHAT_MODEL_API_KEY_ENV = ""
    bridge.DIRECT_MODEL_TIMEOUT_SECONDS = 0
    bridge.DIRECT_MAX_OUTPUT_CHARS = 0
    bridge.OCR_ENABLED = False
    bridge.OCR_TRIGGER_MODE = "off"
    bridge.CONTEXT_PERSIST_ENABLED = False
    bridge.RUNTIME_STATS_ENABLED = True
    bridge.PERF_OBS_ENABLED = True
    bridge._recent_messages_by_group.clear()
    bridge._last_user_reply_at.clear()
    bridge._recent_messages.clear()
    bridge._processed_event_keys.clear()
    bridge._processed_event_key_set.clear()
    bridge._proactive_inflight_groups.clear()
    bridge._reply_queue_by_group.clear()
    bridge._reply_workers_by_group.clear()
    bridge._send_locks_by_group.clear()
    bridge._last_reply_at_by_group.clear()
    bridge._outbound_inflight_by_group.clear()
    bridge._recent_outbound_by_group.clear()
    if hasattr(bridge, "_last_reply_at"):
        bridge._last_reply_at = 0.0


def make_at_event(*, group_id: int, user_id: int, message_id: int, text: str) -> dict[str, Any]:
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": 999,
        "message_id": message_id,
        "sender": {"nickname": f"User{user_id}"},
        "message": [
            {"type": "at", "data": {"qq": "999"}},
            {"type": "text", "data": {"text": f" {text}"}},
        ],
    }


class FakeRequest:
    def __init__(self, event: dict[str, Any]):
        self.event = event

    async def json(self) -> dict[str, Any]:
        return self.event


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[index]


async def run_load(bridge, *, groups: int, messages: int, model_delay_ms: int) -> dict[str, Any]:
    group_ids = [100000 + index for index in range(groups)]
    sends: list[dict[str, Any]] = []
    model_calls: list[dict[str, Any]] = []
    queue_wait_ms: list[float] = []
    latencies_ms: list[float] = []
    starts: dict[int, float] = {}

    def fake_run_direct(prompt, group_id=None, use_group_session=True, purpose="unknown", strong=False):
        if model_delay_ms > 0:
            time.sleep(model_delay_ms / 1000.0)
        model_calls.append({"group_id": group_id, "input_chars": len(prompt)})
        return f"reply-{group_id}"

    async def fake_send(group_id, message):
        sends.append({"group_id": group_id, "message": message})
        message_id = int(str(message).split("[CQ:reply,id=", 1)[1].split("]", 1)[0])
        latencies_ms.append((time.perf_counter() - starts[message_id]) * 1000.0)
        return {"status": "ok", "retcode": 0}

    def fake_runtime_stat(stat, **fields):
        if stat == "direct_reply_result":
            queue_wait_ms.append(float(fields.get("queue_wait_ms") or 0.0))

    bridge.run_direct_hermes_raw = fake_run_direct
    bridge.send_group_msg = fake_send
    bridge.runtime_stat = fake_runtime_stat

    started = time.perf_counter()
    tasks = []
    for message_index in range(messages):
        group_id = group_ids[message_index % groups]
        message_id = 1000000 + message_index
        starts[message_id] = time.perf_counter()
        event = make_at_event(group_id=group_id, user_id=message_index % 17 + 1, message_id=message_id, text=f"压测消息 {message_index}")
        tasks.append(asyncio.create_task(bridge.onebot_event(FakeRequest(event))))
    responses = await asyncio.gather(*tasks)
    await asyncio.gather(*(bridge.wait_reply_worker(group_id) for group_id in group_ids))
    duration_ms = (time.perf_counter() - started) * 1000.0

    return {
        "messages": messages,
        "groups": groups,
        "success": sum(1 for response in responses if response.get("queued") is True),
        "failed": sum(1 for response in responses if response.get("queued") is not True),
        "model_calls": len(model_calls),
        "sends": len(sends),
        "duration_ms": round(duration_ms, 3),
        "throughput_per_s": round(messages / duration_ms * 1000.0, 3) if duration_ms else 0.0,
        "p50_ms": round(statistics.median(latencies_ms), 3) if latencies_ms else 0.0,
        "p90_ms": round(percentile(latencies_ms, 90), 3),
        "p95_ms": round(percentile(latencies_ms, 95), 3),
        "p99_ms": round(percentile(latencies_ms, 99), 3),
        "queue_wait_p90_ms": round(percentile(queue_wait_ms, 90), 3),
        "coalesced": int(bridge._runtime_counters.get("direct_coalesced", 0)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a mocked direct queue benchmark and print JSON.")
    parser.add_argument("--groups", type=int, default=5)
    parser.add_argument("--messages", type=int, default=50)
    parser.add_argument("--model-delay-ms", type=int, default=0)
    parser.add_argument("--coalesce-window-ms", type=int, default=0)
    args = parser.parse_args()

    bridge = load_bridge_module()
    group_ids = [100000 + index for index in range(max(1, args.groups))]
    configure_bridge(
        bridge,
        group_ids=group_ids,
        coalesce_window_ms=max(0, args.coalesce_window_ms),
        max_pending=max(1, args.messages + 5),
    )
    result = asyncio.run(
        run_load(
            bridge,
            groups=max(1, args.groups),
            messages=max(1, args.messages),
            model_delay_ms=max(0, args.model_delay_ms),
        )
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
