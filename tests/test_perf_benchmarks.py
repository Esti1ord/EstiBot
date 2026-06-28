import asyncio
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

from qq_hermes_bridge import media, media_fetch, vision

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"
PERF_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "perf" / "load_onebot.py"


def load_bridge_module(name="bridge_under_test_perf_benchmark"):
    spec = importlib.util.spec_from_file_location(name, BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def configure_bridge(bridge, *, group_ids=(123456,), bot_qq="999"):
    primary_group = group_ids[0]
    bridge.BRIDGE_INBOUND_TOKEN = ""
    bridge.TARGET_GROUP_ID = primary_group
    bridge.ALLOWED_GROUP_IDS = set(group_ids)
    bridge.BOT_QQ = bot_qq
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.USER_COOLDOWN_SECONDS = 0.0
    bridge.MAX_PENDING_DIRECT_REPLIES = 200
    bridge.DIRECT_COALESCE_WINDOW_MS = 0
    bridge.REPLY_PREFIX = ""
    bridge.DIRECT_FAST_MODEL_ALIAS = ""
    bridge.DIRECT_STRONG_MODEL_ALIAS = ""
    bridge.DIRECT_CHAT_MODEL_PROVIDER = ""
    bridge.DIRECT_CHAT_MODEL_BASE_URL = ""
    bridge.DIRECT_CHAT_MODEL_API_KEY_ENV = ""
    bridge.DIRECT_MODEL_TIMEOUT_SECONDS = 0
    bridge.DIRECT_MAX_OUTPUT_CHARS = 0
    bridge.OCR_ENABLED = False
    bridge.OCR_TRIGGER_MODE = "off"
    bridge.OCR_INCLUDE_IN_PROMPT = False
    bridge.OCR_MAX_CONCURRENT_TASKS = 2
    bridge.OCR_CACHE_TTL_SECONDS = 3600
    bridge.OCR_CACHE_MAX_ENTRIES = 512
    bridge._ocr_semaphore = None
    bridge.CONTEXT_PERSIST_ENABLED = False
    bridge.RUNTIME_STATS_ENABLED = True
    bridge.PERF_OBS_ENABLED = True
    bridge._recent_messages_by_group.clear()
    bridge._last_user_reply_at.clear()
    bridge._recent_messages.clear()
    bridge._processed_event_keys.clear()
    bridge._processed_event_key_set.clear()
    bridge._proactive_inflight_groups.clear()
    bridge._ocr_direct_tasks.clear()
    bridge._ocr_direct_tasks_by_group.clear()
    bridge._ocr_context_tasks.clear()
    bridge._ocr_context_tasks_by_group.clear()
    bridge._ocr_result_cache.clear()
    bridge._ocr_inflight.clear()
    bridge._runtime_counters.clear()
    if hasattr(bridge, "_direct_reply_inflight_groups"):
        bridge._direct_reply_inflight_groups.clear()
    if hasattr(bridge, "_reply_queue_by_group"):
        bridge._reply_queue_by_group.clear()
    if hasattr(bridge, "_reply_workers_by_group"):
        bridge._reply_workers_by_group.clear()
    if hasattr(bridge, "_send_locks_by_group"):
        bridge._send_locks_by_group.clear()
    if hasattr(bridge, "_last_reply_at_by_group"):
        bridge._last_reply_at_by_group.clear()
    if hasattr(bridge, "_outbound_inflight_by_group"):
        bridge._outbound_inflight_by_group.clear()
    if hasattr(bridge, "_recent_outbound_by_group"):
        bridge._recent_outbound_by_group.clear()
    if hasattr(bridge, "_last_reply_at"):
        bridge._last_reply_at = 0.0


class FakeRequest:
    def __init__(self, event):
        self.event = event

    async def json(self):
        return self.event


def make_at_event(*, text="问题：你好", group_id=123456, user_id=456, self_id=999, message_id=10001):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": self_id,
        "message_id": message_id,
        "sender": {"nickname": f"User{user_id}"},
        "message": [
            {"type": "at", "data": {"qq": str(self_id)}},
            {"type": "text", "data": {"text": f" {text}"}},
        ],
    }


def percentile(values, pct):
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[index]


def test_direct_queue_preserves_per_group_order_and_runs_groups_concurrently(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_perf_queue")
    configure_bridge(bridge, group_ids=(123456, 654321))
    started = []
    sent = []
    release_group_a = asyncio.Event()
    group_a_first_started = asyncio.Event()

    def fake_run_direct(prompt, group_id=None, use_group_session=True, purpose="unknown", strong=False):
        started.append(group_id)
        if group_id == 123456 and started.count(123456) == 1:
            group_a_first_started.set()
            deadline = time.monotonic() + 1.0
            while not release_group_a.is_set() and time.monotonic() < deadline:
                time.sleep(0.01)
        return f"reply-{group_id}-{started.count(group_id)}"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"status": "ok", "retcode": 0}

    monkeypatch.setattr(bridge, "run_direct_hermes_raw", fake_run_direct)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run():
        group_a_tasks = [
            asyncio.create_task(bridge.onebot_event(FakeRequest(make_at_event(text=f"A{i}", group_id=123456, user_id=i, message_id=11000 + i))))
            for i in range(3)
        ]
        await asyncio.wait_for(group_a_first_started.wait(), timeout=1)
        group_b_tasks = [
            asyncio.create_task(bridge.onebot_event(FakeRequest(make_at_event(text=f"B{i}", group_id=654321, user_id=10 + i, message_id=22000 + i))))
            for i in range(3)
        ]
        group_b_results = await asyncio.gather(*group_b_tasks)
        await asyncio.wait_for(bridge.wait_reply_worker(654321), timeout=0.5)
        sent_before_release = list(sent)
        release_group_a.set()
        group_a_results = await asyncio.gather(*group_a_tasks)
        await asyncio.gather(bridge.wait_reply_worker(123456), bridge.wait_reply_worker(654321))
        return group_a_results + group_b_results, sent_before_release

    results, sent_before_release = asyncio.run(run())

    assert all(result["queued"] is True for result in results)
    assert [message for group_id, message in sent_before_release if group_id == 654321] == [
        "[CQ:reply,id=22000]reply-654321-1",
        "[CQ:reply,id=22001]reply-654321-2",
        "[CQ:reply,id=22002]reply-654321-3",
    ]
    assert [message for group_id, message in sent if group_id == 123456] == [
        "[CQ:reply,id=11000]reply-123456-1",
        "[CQ:reply,id=11001]reply-123456-2",
        "[CQ:reply,id=11002]reply-123456-3",
    ]


def test_direct_coalesce_burst_outputs_json_benchmark(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_perf_coalesce")
    configure_bridge(bridge)
    bridge.DIRECT_COALESCE_WINDOW_MS = 1000
    prompts = []
    sent = []
    stats = []

    def fake_run_direct(prompt, group_id=None, use_group_session=True, purpose="unknown", strong=False):
        prompts.append(prompt)
        return "合并回答"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"status": "ok", "retcode": 0}

    monkeypatch.setattr(bridge, "run_direct_hermes_raw", fake_run_direct)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))

    async def run():
        started = time.perf_counter()
        results = []
        for index in range(20):
            results.append(await bridge.onebot_event(FakeRequest(make_at_event(text=f"连续问题 {index}", user_id=777, message_id=30000 + index))))
        await bridge.wait_reply_worker(123456)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        return results, elapsed_ms

    results, elapsed_ms = asyncio.run(run())
    benchmark = {
        "messages": len(results),
        "queued": sum(1 for result in results if result.get("queued") is True),
        "model_calls": len(prompts),
        "sends": len(sent),
        "coalesced": int(bridge._runtime_counters.get("direct_coalesced", 0)),
        "duration_ms": round(elapsed_ms, 3),
    }
    rendered = json.dumps(benchmark, ensure_ascii=False, sort_keys=True)

    assert benchmark["messages"] == 20
    assert benchmark["queued"] == 20
    assert benchmark["model_calls"] == 1
    assert benchmark["sends"] == 1
    assert benchmark["coalesced"] == 19
    assert sent == [(123456, "[CQ:reply,id=30019]合并回答")]
    assert json.loads(rendered) == benchmark
    queue_events = [item for item in stats if item["stat"] == "queue_event"]
    assert queue_events[-1]["coalesced_count"] == 20


def test_ocr_cache_hit_reindexes_result_and_emits_benchmark_stats(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_perf_ocr_cache")
    configure_bridge(bridge)
    bridge.OCR_ENABLED = True
    stats = []
    calls = []

    ref1 = media.MediaRef(index=1, type="image", file_id="same-file", url="https://cdn.example.test/same.png")
    ref2 = media.MediaRef(index=2, type="image", file_id="same-file", url="https://cdn.example.test/same.png")

    async def fake_fetch_and_recognize(ref, provider):
        calls.append(ref)
        return media.MediaRecognition(index=ref.index, type=ref.type, status="ok", text="缓存OCR", provider="fake")

    monkeypatch.setattr(bridge, "fetch_and_recognize_one_media", fake_fetch_and_recognize)
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))

    async def run():
        first = await bridge.fetch_and_recognize_one_media_cached(ref1, vision.MockVisionProvider(text="unused"))
        second = await bridge.fetch_and_recognize_one_media_cached(ref2, vision.MockVisionProvider(text="unused"))
        return first, second

    first, second = asyncio.run(run())

    assert len(calls) == 1
    assert first.index == 1
    assert second.index == 2
    assert second.text == "缓存OCR"
    cache_events = [item for item in stats if item["stat"] == "ocr_cache_event"]
    assert cache_events[0]["hit"] is False
    assert cache_events[-1]["hit"] is True
    rendered = json.dumps({"provider_calls": len(calls), "cache_events": len(cache_events)}, sort_keys=True)
    assert json.loads(rendered) == {"provider_calls": 1, "cache_events": 2}


def test_ocr_inflight_join_calls_provider_once_and_reports_join(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_perf_ocr_inflight")
    configure_bridge(bridge)
    bridge.OCR_ENABLED = True
    stats = []
    calls = []
    provider_started = asyncio.Event()
    release_provider = asyncio.Event()
    ref1 = media.MediaRef(index=1, type="image", file_id="same-file", url="https://cdn.example.test/inflight.png")
    ref2 = media.MediaRef(index=2, type="image", file_id="same-file", url="https://cdn.example.test/inflight.png")

    async def fake_fetch_and_recognize(ref, provider):
        calls.append(ref)
        provider_started.set()
        await release_provider.wait()
        return media.MediaRecognition(index=ref.index, type=ref.type, status="ok", text="并发OCR", provider="fake")

    monkeypatch.setattr(bridge, "fetch_and_recognize_one_media", fake_fetch_and_recognize)
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))

    async def run():
        first_task = asyncio.create_task(bridge.fetch_and_recognize_one_media_cached(ref1, vision.MockVisionProvider(text="unused")))
        await asyncio.wait_for(provider_started.wait(), timeout=1)
        second_task = asyncio.create_task(bridge.fetch_and_recognize_one_media_cached(ref2, vision.MockVisionProvider(text="unused")))
        await asyncio.sleep(0)
        release_provider.set()
        return await asyncio.gather(first_task, second_task)

    first, second = asyncio.run(run())

    assert len(calls) == 1
    assert first.index == 1
    assert second.index == 2
    assert second.text == "并发OCR"
    cache_events = [item for item in stats if item["stat"] == "ocr_cache_event"]
    assert any(item.get("inflight_joined") is True for item in cache_events)
    benchmark = {
        "same_image_requests": 2,
        "provider_calls": len(calls),
        "inflight_joins": sum(1 for item in cache_events if item.get("inflight_joined") is True),
    }
    assert json.loads(json.dumps(benchmark, sort_keys=True)) == {"same_image_requests": 2, "provider_calls": 1, "inflight_joins": 1}


def test_perf_load_script_prints_json_benchmark():
    result = subprocess.run(
        [sys.executable, str(PERF_SCRIPT), "--groups", "2", "--messages", "6", "--model-delay-ms", "0"],
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    )
    benchmark = json.loads(result.stdout)

    assert benchmark["messages"] == 6
    assert benchmark["groups"] == 2
    assert benchmark["success"] == 6
    assert benchmark["failed"] == 0
    assert benchmark["model_calls"] == 6
    assert benchmark["sends"] == 6
    assert benchmark["p50_ms"] >= 0
    assert benchmark["queue_wait_p90_ms"] >= 0
