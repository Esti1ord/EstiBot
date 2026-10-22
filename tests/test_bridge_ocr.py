import asyncio
from dataclasses import replace
import importlib.util
from io import BytesIO
from pathlib import Path

import httpx
from PIL import Image

from qq_hermes_bridge import (
    local_ocr,
    media,
    media_fetch,
    ocr_background_confidence_shadow,
    ocr_dispatch_shadow,
    ocr_local_empty_shadow,
    vision,
)

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test_ocr", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def configure_bridge(bridge):
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.USER_COOLDOWN_SECONDS = 0.0
    bridge.MAX_PENDING_DIRECT_REPLIES = 20
    bridge.OCR_ENABLED = True
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = True
    bridge.OCR_PROVIDER = "mock"
    bridge.OCR_INCLUDE_IN_PROMPT = True
    bridge.OCR_INCLUDE_IN_CONTEXT = True
    bridge.OCR_PERSIST_TEXT_IN_CONTEXT = False
    bridge.OCR_MAX_IMAGES_PER_MESSAGE = 1
    bridge.OCR_MAX_BYTES_PER_IMAGE = 16 * 1024 * 1024
    bridge.OCR_MAX_RESULT_CHARS = 500
    bridge.OCR_TRIGGER_MODE = "direct_only"
    bridge.OCR_CONTEXT_GROUP_IDS = set()
    bridge.OCR_MAX_CONCURRENT_TASKS = 2
    bridge.OCR_MAX_CONCURRENT_FETCHES = 4
    bridge.OCR_MAX_CONCURRENT_PREPROCESSES = 2
    bridge.OCR_LOCAL_MAX_CONCURRENT_TASKS = 1
    bridge.OCR_LOCAL_MAX_CONTEXT_TASKS = 1
    bridge.OCR_DIRECT_RESERVED_PREPROCESS_SLOTS = 1
    bridge.OCR_DIRECT_RESERVED_PROVIDER_SLOTS = 1
    bridge.OCR_CONTEXT_START_DELAY_MS = 0
    bridge.OCR_CONTEXT_QUEUE_TIMEOUT_SECONDS = 5
    bridge.OCR_CONTEXT_RESULT_TTL_SECONDS = 45
    bridge.OCR_MAX_PENDING_DIRECT_TASKS = 16
    bridge.OCR_MAX_PENDING_CONTEXT_TASKS = 32
    bridge.OCR_PREPROCESS_ENABLED = False
    bridge.OCR_PREPROCESS_MAX_INPUT_PIXELS = 24_000_000
    bridge.OCR_PREPROCESS_MAX_OUTPUT_PIXELS = 8_000_000
    bridge.OCR_PREPROCESS_MAX_DIMENSION = 8192
    bridge.OCR_PREPROCESS_MAX_BYTES = 4_194_304
    bridge.OCR_PREPROCESS_JPEG_QUALITY = 88
    bridge.OCR_CONTENT_CACHE_ENABLED = False
    bridge.OCR_CONTENT_CACHE_TTL_SECONDS = 3600
    bridge.OCR_CONTENT_CACHE_MAX_ENTRIES = 512
    bridge.OCR_LOCAL_ENABLED = False
    bridge.OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED = False
    bridge.OCR_LOCAL_EMPTY_STAGE_SHADOW = (
        ocr_local_empty_shadow.OCRLocalEmptyShadowObserver()
    )
    bridge.OCR_LOCAL_CONTEXT_ENABLED = False
    bridge.OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED = False
    bridge.OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED = False
    bridge.OCR_LOCAL_PREWARM = False
    bridge.OCR_LOCAL_MAX_IMAGES_DIRECT = 1
    bridge.OCR_LOCAL_DET_MAX_SIDE = 1024
    bridge.OCR_LOCAL_USE_ANGLE_CLS = False
    bridge.OCR_LOCAL_MIN_CONFIDENCE = 0.5
    bridge.OCR_LOCAL_MAX_LINES = 64
    bridge.OCR_LOCAL_MAX_RESULT_CHARS = 500
    bridge.OCR_MAX_PENDING_SEMANTIC_TASKS = 16
    bridge.OCR_SEMANTIC_SKIP_SHADOW_ENABLED = False
    bridge.OCR_SEMANTIC_SKIP_SHADOW_MIN_CHARS = 12
    bridge.OCR_SEMANTIC_SKIP_SHADOW_MIN_LINES = 1
    bridge.OCR_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE = 0.8
    bridge.OCR_SEMANTIC_SKIP_SHADOW_SIMILARITY = 0.8
    bridge.OCR_SEMANTIC_SKIP_SHADOW = ocr_dispatch_shadow.OCRSemanticSkipShadowObserver()
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED = False
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CHARS = 40
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_LINES = 2
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE = 0.8
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_SIMILARITY = 0.8
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW = (
        ocr_dispatch_shadow.OCRSemanticSkipShadowObserver()
    )
    bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED = False
    bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW = (
        ocr_background_confidence_shadow.OCRBackgroundConfidenceShadowObserver()
    )
    bridge.OCR_CACHE_TTL_SECONDS = 3600
    bridge.OCR_CACHE_MAX_ENTRIES = 512
    bridge._ocr_result_cache.clear()
    bridge._ocr_content_result_cache.clear()
    bridge._ocr_inflight.clear()
    bridge._ocr_content_inflight.clear()
    bridge._ocr_context_tasks.clear()
    bridge._ocr_direct_tasks.clear()
    bridge._ocr_semantic_tasks.clear()
    bridge._ocr_semantic_reservations = 0
    if hasattr(bridge, "_ocr_context_tasks_by_group"):
        bridge._ocr_context_tasks_by_group.clear()
    if hasattr(bridge, "_ocr_direct_tasks_by_group"):
        bridge._ocr_direct_tasks_by_group.clear()
    if hasattr(bridge, "_ocr_semantic_tasks_by_group"):
        bridge._ocr_semantic_tasks_by_group.clear()
    bridge._ocr_scheduler_runtime = None
    bridge._ocr_local_runtime = None
    bridge.CONTEXT_PERSIST_ENABLED = False
    bridge._recent_messages_by_group.clear()
    bridge._last_user_reply_at.clear()
    bridge._recent_messages.clear()
    bridge._processed_event_keys.clear()
    bridge._processed_event_key_set.clear()
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 70.0
    bridge.PROACTIVE_TRIGGER_THRESHOLDS_BY_GROUP = {}
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 900.0
    bridge._proactive_state_by_group.clear()
    bridge._recent_activity_by_group.clear()
    if hasattr(bridge, "_proactive_reply_times_by_group"):
        bridge._proactive_reply_times_by_group.clear()
    if hasattr(bridge, "_proactive_inflight_groups"):
        bridge._proactive_inflight_groups.clear()
    bridge._reply_queue_by_group.clear()
    bridge._reply_workers_by_group.clear()
    if hasattr(bridge, "_send_locks_by_group"):
        bridge._send_locks_by_group.clear()
    if hasattr(bridge, "_last_reply_at_by_group"):
        bridge._last_reply_at_by_group.clear()
    if hasattr(bridge, "_last_reply_at"):
        bridge._last_reply_at = 0.0
    bridge._outbound_inflight_by_group.clear()


def make_image_bytes(format_name: str = "PNG", *, size: tuple[int, int] = (40, 30)) -> bytes:
    image = Image.new("RGB", size, "white")
    output = BytesIO()
    image.save(output, format=format_name)
    return output.getvalue()


class FakeRequest:
    def __init__(self, event):
        self.event = event

    async def json(self):
        return self.event


def make_image_at_event(message_id=901):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": 975688631,
        "user_id": 111,
        "self_id": 3975680980,
        "message_id": message_id,
        "sender": {"nickname": "群友"},
        "message": [
            {"type": "at", "data": {"qq": "3975680980", "name": "Esti"}},
            {"type": "text", "data": {"text": " 看下这张图"}},
            {"type": "image", "data": {"file": "diet.png", "url": "https://cdn.example.test/diet.png"}},
        ],
    }


def test_direct_image_message_adds_ocr_to_prompt_and_context(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    prompts = []
    sent = []

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"image",
            content_type="image/png",
            source_host="cdn.example.test",
            status_code=200,
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="午饭米饭250g 面包75g 饮食建议", description="GPT饮食健康对话截图"))

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, **kwargs):
        prompts.append(prompt)
        return "识图回复"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run():
        result = await bridge.onebot_event(FakeRequest(make_image_at_event()))
        await bridge.wait_reply_worker(975688631)
        await bridge.wait_ocr_direct_tasks(975688631)
        return result

    result = asyncio.run(run())

    assert result["queued"] is True
    assert sent == [(975688631, "[CQ:reply,id=901]识图回复")]
    assert "图片内容" in prompts[0]
    assert "午饭米饭250g" in prompts[0]
    recent = list(bridge.recent_messages_for_group(975688631))
    human = recent[0]
    assert "[图片]" in human["text"]
    assert "午饭米饭250g" in human["text"]
    assert human["text_without_ocr"] == "看下这张图[图片]"
    assert human["ocr_text_nonpersistent"] is True


def test_direct_image_message_emits_ocr_performance_stats(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.RUNTIME_STATS_ENABLED = True
    bridge.PERF_OBS_ENABLED = True
    stats = []

    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"image",
            content_type="image/png",
            source_host="cdn.example.test",
            status_code=200,
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="SECRET_OCR_TEXT_123", description="SECRET_DESCRIPTION_123"))

    async def run_once():
        result = await bridge.recognize_media_for_event(make_image_at_event(), route="direct")
        return result

    result = asyncio.run(run_once())

    assert result["results"][0].status == "ok"
    names = {item["stat"] for item in stats}
    assert "ocr_fetch_result" in names
    assert "ocr_provider_result" in names
    assert "ocr_cache_event" in names
    assert "ocr_route_result" in names
    rendered = repr(stats)
    assert "SECRET_OCR_TEXT_123" not in rendered
    assert "SECRET_DESCRIPTION_123" not in rendered
    assert "cdn.example.test" not in rendered
    route = next(item for item in stats if item["stat"] == "ocr_route_result")
    assert route["media_count"] == 1
    assert route["ok_count"] == 1


def test_direct_ocr_context_can_select_strong_profile_without_leaking_stats(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.RUNTIME_STATS_ENABLED = True
    bridge.PERF_OBS_ENABLED = True
    bridge.DIRECT_FAST_MODEL_ALIAS = ""
    bridge.DIRECT_STRONG_MODEL_ALIAS = "strong-direct-test-model"
    bridge.DIRECT_CHAT_MODEL_PROVIDER = ""
    bridge.DIRECT_CHAT_MODEL_BASE_URL = ""
    bridge.DIRECT_CHAT_MODEL_API_KEY_ENV = ""
    bridge.DIRECT_MODEL_TIMEOUT_SECONDS = 0
    bridge.DIRECT_MAX_OUTPUT_CHARS = 0
    stats = []
    calls = []
    sent = []

    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))

    def fake_generate_direct_text_raw(
        prompt,
        group_id=None,
        *,
        use_context=True,
        purpose="direct_reply",
        strong=False,
    ):
        calls.append({"prompt": prompt, "group_id": group_id, "purpose": purpose, "strong": strong})
        return "OCR strong reply"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_direct_text_raw", fake_generate_direct_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run():
        event = make_image_at_event(message_id=902)
        event["message"] = [
            {"type": "at", "data": {"qq": "3975680980", "name": "Esti"}},
            {"type": "text", "data": {"text": " 看下这段 OCR 上下文"}},
        ]
        task = asyncio.create_task(asyncio.sleep(0, result={"media_context": "SECRET_OCR_CONTEXT_123"}))
        result = await bridge.process_direct_reply_intent(
            975688631,
            {"event": event, "user_text": "看下这段 OCR 上下文", "trigger": "at", "ocr_task": task},
        )
        await task
        return result

    result = asyncio.run(run())

    assert result["replied"] is True
    assert calls[0]["strong"] is True
    assert sent == [(975688631, "[CQ:reply,id=902]OCR strong reply")]
    assert "SECRET_OCR_CONTEXT_123" in calls[0]["prompt"]
    direct_result = next(item for item in stats if item["stat"] == "direct_reply_result")
    wait_result = next(item for item in stats if item["stat"] == "ocr_direct_prompt_wait")
    assert direct_result["direct_model_profile"] == "strong"
    assert direct_result["direct_model_override"] is True
    assert wait_result["included"] is True
    rendered_stats = repr(stats)
    assert "strong-direct-test-model" not in rendered_stats
    assert "SECRET_OCR_CONTEXT_123" not in rendered_stats


def test_ocr_runtime_logs_do_not_leak_text_or_image_urls(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    logs = []

    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"image",
            content_type="image/png",
            source_host="cdn.example.test",
            status_code=200,
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="SECRET_OCR_TEXT_123", description="SECRET_DESCRIPTION_123"),
    )

    result = asyncio.run(bridge.recognize_media_for_event(make_image_at_event(), route="direct"))

    assert result["results"][0].status == "ok"
    rendered = repr(logs)
    assert "SECRET_OCR_TEXT_123" not in rendered
    assert "SECRET_DESCRIPTION_123" not in rendered
    assert "https://cdn.example.test/diet.png" not in rendered
    assert "diet.png" not in rendered
    assert "token=" not in rendered


def test_ocr_context_task_error_logs_type_only(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    logs = []

    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))

    async def failing():
        raise RuntimeError("SECRET_OCR_TEXT_123 https://cdn.example.test/private.png")

    async def run():
        task = asyncio.create_task(failing())
        try:
            await task
        except RuntimeError:
            pass
        bridge._consume_ocr_context_task(task)

    asyncio.run(run())

    assert logs == [{"type": "ocr_context_task_error", "error": "RuntimeError"}]
    assert "SECRET_OCR_TEXT_123" not in repr(logs)
    assert "private.png" not in repr(logs)


def test_ocr_context_persistence_strips_nonpersistent_text(monkeypatch, tmp_path):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.CONTEXT_PERSIST_ENABLED = True
    bridge.CONTEXT_CACHE_FILE = tmp_path / "recent_context.jsonl"

    item = {
        "user_id": 1,
        "name": "群友",
        "text": "[图片]\n- 图片1：文字：私密OCR",
        "text_without_ocr": "[图片]",
        "ocr_text_nonpersistent": True,
    }

    bridge.remember_message_item(975688631, item)

    saved = bridge.CONTEXT_CACHE_FILE.read_text(encoding="utf-8")
    assert "私密OCR" not in saved
    assert "text_without_ocr" not in saved
    assert "ocr_text_nonpersistent" not in saved
    assert "[图片]" in saved
def make_image_context_event(message_id=1001, group_id=975688631, url="https://cdn.example.test/context.png", text="群里发图"):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": 222,
        "self_id": 3975680980,
        "message_id": message_id,
        "sender": {"nickname": "群友"},
        "message": [
            {"type": "text", "data": {"text": text}},
            {"type": "image", "data": {"file": "context.png", "url": url}},
        ],
    }


def make_reply_to_image_name_event(message_id=1002, reply_to=1001, text="Esti 帮我看下这张图"):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": 975688631,
        "user_id": 333,
        "self_id": 3975680980,
        "message_id": message_id,
        "sender": {"nickname": "提问者"},
        "message": [
            {"type": "reply", "data": {"message_id": str(reply_to)}},
            {"type": "text", "data": {"text": text}},
        ],
    }


def make_embedded_reply_image_event(message_id=1003):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": 975688631,
        "user_id": 333,
        "self_id": 3975680980,
        "message_id": message_id,
        "sender": {"nickname": "提问者"},
        "message": [
            {
                "type": "reply",
                "data": {
                    "message_id": "quoted-1",
                    "message": [
                        {"type": "image", "data": {"file": "quoted.png", "url": "https://cdn.example.test/quoted.png"}}
                    ],
                },
            },
            {"type": "text", "data": {"text": "小E 看看"}},
        ],
    }


def test_name_reply_to_cached_image_triggers_direct_ocr(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    prompts = []
    sent = []
    calls = []

    async def fake_fetch(ref, **kwargs):
        calls.append(ref)
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"image",
            content_type="image/png",
            source_host="cdn.example.test",
            status_code=200,
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="被回复图片OCR", description="被回复图片描述"))

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, **kwargs):
        prompts.append(prompt)
        return "引用识图回复"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run():
        first = await bridge.onebot_event(FakeRequest(make_image_context_event(message_id=1001, url="https://cdn.example.test/cached.png")))
        second = await bridge.onebot_event(FakeRequest(make_reply_to_image_name_event(message_id=1002, reply_to=1001)))
        await bridge.wait_reply_worker(975688631)
        await bridge.wait_ocr_direct_tasks(975688631)
        return first, second

    first, second = asyncio.run(run())

    assert first["ignored"] == "not_at_me"
    assert second["queued"] is True
    assert len(calls) == 1
    assert calls[0].url == "https://cdn.example.test/cached.png"
    assert "被回复图片OCR" in prompts[0]
    assert sent == [(975688631, "[CQ:reply,id=1002]引用识图回复")]
    recent = list(bridge.recent_messages_for_group(975688631))
    assert "media_refs" in recent[0]
    assert "被回复图片OCR" in recent[-2]["text"]




def test_slow_direct_ocr_does_not_block_prompt_or_later_context_update(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_DIRECT_PROMPT_WAIT_MS = 1
    prompts = []
    sent = []
    fetch_started = asyncio.Event()
    release_fetch = asyncio.Event()

    async def fake_fetch(ref, **kwargs):
        fetch_started.set()
        await release_fetch.wait()
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="慢速OCR结果"))

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, **kwargs):
        prompts.append(prompt)
        return "先回复"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run():
        result = await bridge.onebot_event(FakeRequest(make_image_at_event(message_id=903)))
        await fetch_started.wait()
        await bridge.wait_reply_worker(975688631)
        recent_before_text = list(bridge.recent_messages_for_group(975688631))[0]["text"]
        release_fetch.set()
        await bridge.wait_ocr_direct_tasks(975688631)
        return result, recent_before_text, list(bridge.recent_messages_for_group(975688631))

    result, recent_before_text, recent_after = asyncio.run(run())

    assert result["queued"] is True
    assert sent == [(975688631, "[CQ:reply,id=903]先回复")]
    assert "慢速OCR结果" not in prompts[0]
    assert "慢速OCR结果" not in recent_before_text
    assert "慢速OCR结果" in recent_after[0]["text"]


def test_wait_ocr_direct_tasks_filters_by_group(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group_a = 975805598
    group_b = 1079839771
    bridge.TARGET_GROUP_ID = group_a
    bridge.ALLOWED_GROUP_IDS = {group_a, group_b}
    slow_started = asyncio.Event()
    release_slow = asyncio.Event()

    async def fake_fetch(ref, **kwargs):
        if "slow" in ref.url:
            slow_started.set()
            await release_slow.wait()
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="跨群直接OCR"))

    event_a = make_image_at_event(message_id=1301)
    event_a["group_id"] = group_a
    event_a["message"][-1]["data"]["url"] = "https://cdn.example.test/slow.png"
    event_b = make_image_at_event(message_id=1302)
    event_b["group_id"] = group_b
    event_b["message"][-1]["data"]["url"] = "https://cdn.example.test/fast.png"

    async def run():
        task_a = bridge.schedule_direct_ocr_for_event(
            event_a,
            base_text="A群发图[图片]",
            identity=bridge.message_identity_from_event(event_a),
        )
        assert task_a is not None
        await asyncio.wait_for(slow_started.wait(), timeout=1)
        task_b = bridge.schedule_direct_ocr_for_event(
            event_b,
            base_text="B群发图[图片]",
            identity=bridge.message_identity_from_event(event_b),
        )
        assert task_b is not None

        await asyncio.wait_for(bridge.wait_ocr_direct_tasks(group_b), timeout=0.5)
        await asyncio.sleep(0)

        assert task_b.done()
        assert not task_a.done()
        assert task_a in bridge._ocr_direct_tasks
        assert task_a in bridge._ocr_direct_tasks_by_group[group_a]
        assert task_b not in bridge._ocr_direct_tasks
        assert task_b not in bridge._ocr_direct_tasks_by_group.get(group_b, set())

        release_slow.set()
        await asyncio.wait_for(bridge.wait_ocr_direct_tasks(), timeout=1)
        await asyncio.sleep(0)

    asyncio.run(run())

    assert bridge._ocr_direct_tasks == set()
    assert bridge._ocr_direct_tasks_by_group == {}


def test_wait_ocr_context_tasks_filters_by_group(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group_a = 975805598
    group_b = 1079839771
    bridge.TARGET_GROUP_ID = group_a
    bridge.ALLOWED_GROUP_IDS = {group_a, group_b}
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    slow_started = asyncio.Event()
    release_slow = asyncio.Event()

    async def fake_fetch(ref, **kwargs):
        if "slow" in ref.url:
            slow_started.set()
            await release_slow.wait()
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="跨群上下文OCR"))

    async def run():
        result_a = await bridge.onebot_event(FakeRequest(make_image_context_event(message_id=1401, group_id=group_a, url="https://cdn.example.test/slow.png", text="A群发图")))
        assert result_a["ignored"] == "not_at_me"
        await asyncio.wait_for(slow_started.wait(), timeout=1)

        result_b = await bridge.onebot_event(FakeRequest(make_image_context_event(message_id=1402, group_id=group_b, url="https://cdn.example.test/fast.png", text="B群发图")))
        assert result_b["ignored"] == "not_at_me"
        await asyncio.wait_for(bridge.wait_ocr_context_tasks(group_b), timeout=0.5)
        await asyncio.sleep(0)

        assert "跨群上下文OCR" in list(bridge.recent_messages_for_group(group_b))[0]["text"]
        assert "跨群上下文OCR" not in list(bridge.recent_messages_for_group(group_a))[0]["text"]
        assert any(not task.done() for task in bridge._ocr_context_tasks_by_group[group_a])

        release_slow.set()
        await asyncio.wait_for(bridge.wait_ocr_context_tasks(), timeout=1)
        await asyncio.sleep(0)

    asyncio.run(run())

    assert bridge._ocr_context_tasks == set()
    assert bridge._ocr_context_tasks_by_group == {}



def test_direct_ocr_processes_multiple_images_concurrently(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_MAX_IMAGES_PER_MESSAGE = 2
    bridge.OCR_MAX_CONCURRENT_TASKS = 2
    active = 0
    max_active = 0
    both_started = asyncio.Event()
    release_fetch = asyncio.Event()

    event = make_image_at_event(message_id=904)
    event["message"].append({"type": "image", "data": {"file": "second.png", "url": "https://cdn.example.test/second.png"}})

    async def fake_fetch(ref, **kwargs):
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        if active == 2:
            both_started.set()
        try:
            await release_fetch.wait()
            return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")
        finally:
            active -= 1

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="并发OCR"))

    async def run():
        task = asyncio.create_task(bridge.recognize_media_for_event(event, route="direct"))
        await asyncio.wait_for(both_started.wait(), timeout=1)
        release_fetch.set()
        result = await task
        return result

    result = asyncio.run(run())

    assert len(result["results"]) == 2
    assert max_active == 2


def test_direct_ocr_extracts_embedded_reply_image(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    calls = []

    async def fake_fetch(ref, **kwargs):
        calls.append(ref)
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="内嵌引用OCR"))

    result = asyncio.run(bridge.recognize_media_for_event(make_embedded_reply_image_event(), route="direct"))

    assert len(calls) == 1
    assert calls[0].url == "https://cdn.example.test/quoted.png"
    assert result["results"][0].status == "ok"
    assert "内嵌引用OCR" in result["media_context"]


def test_non_direct_reply_to_image_does_not_ocr_quoted_image(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    calls = []

    async def fake_fetch(ref, **kwargs):
        calls.append(ref)
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="不应出现"))

    async def run():
        await bridge.onebot_event(FakeRequest(make_image_context_event(message_id=1101, url="https://cdn.example.test/non-direct.png")))
        result = await bridge.onebot_event(FakeRequest(make_reply_to_image_name_event(message_id=1102, reply_to=1101, text="看看这张")))
        await bridge.wait_ocr_context_tasks(975688631)
        return result

    result = asyncio.run(run())

    assert result["ignored"] == "not_at_me"
    assert calls == []


def test_context_persistence_strips_runtime_media_refs(tmp_path):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.CONTEXT_PERSIST_ENABLED = True
    bridge.CONTEXT_CACHE_FILE = tmp_path / "recent_context.jsonl"

    bridge.remember_message(make_image_context_event(message_id=1201, url="https://cdn.example.test/private.png"))

    human = list(bridge.recent_messages_for_group(975688631))[0]
    assert human["media_refs"][0].url == "https://cdn.example.test/private.png"
    saved = bridge.CONTEXT_CACHE_FILE.read_text(encoding="utf-8")
    assert "media_refs" not in saved
    assert "https://cdn.example.test/private.png" not in saved
    assert "context.png" not in saved


def test_non_direct_image_message_adds_ocr_to_group_context_async(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"image",
            content_type="image/png",
            source_host="cdn.example.test",
            status_code=200,
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="普通群图OCR", description="群聊截图描述"))

    async def run():
        result = await bridge.onebot_event(FakeRequest(make_image_context_event()))
        await bridge.wait_ocr_context_tasks(975688631)
        return result

    result = asyncio.run(run())

    assert result["ignored"] == "not_at_me"
    recent = list(bridge.recent_messages_for_group(975688631))
    human = recent[0]
    assert "群里发图[图片]" in human["text"]
    assert "普通群图OCR" in human["text"]
    assert human["text_without_ocr"] == "群里发图[图片]"
    assert human["ocr_text_nonpersistent"] is True


def test_direct_only_does_not_ocr_non_direct_context_image(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    calls = []

    async def fake_fetch(ref, **kwargs):
        calls.append(ref)
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="不应出现"))

    async def run():
        result = await bridge.onebot_event(FakeRequest(make_image_context_event()))
        await bridge.wait_ocr_context_tasks(975688631)
        return result

    result = asyncio.run(run())

    assert result["ignored"] == "not_at_me"
    assert calls == []
    human = list(bridge.recent_messages_for_group(975688631))[0]
    assert human["text"] == "群里发图[图片]"
    assert "text_without_ocr" not in human


def test_new_group_image_has_same_context_ocr_access(monkeypatch, tmp_path):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    calls = []

    async def fake_fetch(ref, **kwargs):
        calls.append(ref)
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)

    async def run():
        result = await bridge.onebot_event(FakeRequest(make_image_context_event(group_id=123456)))
        await bridge.wait_ocr_context_tasks(123456)
        return result

    result = asyncio.run(run())

    assert result["ignored"] == "not_at_me"
    assert len(calls) == 1
    assert list(bridge.recent_messages_for_group(123456))
    assert 123456 in bridge.ALLOWED_GROUP_IDS


def test_context_ocr_persistence_strips_nonpersistent_text_after_async_update(monkeypatch, tmp_path):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.CONTEXT_PERSIST_ENABLED = True
    bridge.CONTEXT_CACHE_FILE = tmp_path / "recent_context.jsonl"

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="私密异步OCR", description="私密图描述"))

    async def run():
        await bridge.onebot_event(FakeRequest(make_image_context_event()))
        await bridge.wait_ocr_context_tasks(975688631)

    asyncio.run(run())

    human = list(bridge.recent_messages_for_group(975688631))[0]
    assert "私密异步OCR" in human["text"]
    saved = bridge.CONTEXT_CACHE_FILE.read_text(encoding="utf-8")
    assert "私密异步OCR" not in saved
    assert "私密图描述" not in saved
    assert "text_without_ocr" not in saved
    assert "ocr_text_nonpersistent" not in saved
    assert "群里发图[图片]" in saved


def test_context_ocr_cache_reuses_same_image_for_multiple_messages(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    calls = []

    async def fake_fetch(ref, **kwargs):
        calls.append(ref)
        await asyncio.sleep(0)
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="缓存OCR", description="同一张图"))

    async def run():
        await bridge.onebot_event(FakeRequest(make_image_context_event(message_id=2001, url="https://cdn.example.test/same.png")))
        await bridge.onebot_event(FakeRequest(make_image_context_event(message_id=2002, url="https://cdn.example.test/same.png")))
        await bridge.wait_ocr_context_tasks(975688631)

    asyncio.run(run())

    assert len(calls) == 1
    recent = list(bridge.recent_messages_for_group(975688631))
    assert len(recent) == 2
    assert all("缓存OCR" in item["text"] for item in recent)


def test_context_ocr_cache_does_not_reuse_failed_result(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    calls = []

    async def fake_recognize(ref, provider, **_kwargs):
        calls.append(ref)
        status = "error" if len(calls) == 1 else "ok"
        return media.MediaRecognition(
            index=ref.index,
            type=ref.type,
            status=status,
            text="recovered" if status == "ok" else "",
            provider="mock",
            error="provider_unavailable" if status == "error" else "",
        )

    monkeypatch.setattr(bridge, "fetch_and_recognize_one_media", fake_recognize)
    ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/retry.png")

    async def run():
        first = await bridge.fetch_and_recognize_one_media_cached(ref, vision.MockVisionProvider())
        second = await bridge.fetch_and_recognize_one_media_cached(ref, vision.MockVisionProvider())
        return first, second

    first, second = asyncio.run(run())

    assert first.status == "error"
    assert second.status == "ok"
    assert len(calls) == 2
    assert len(bridge._ocr_result_cache) == 1


def test_context_ocr_failure_leaves_base_image_context(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(ref=ref, status="error", error="timeout")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(text="不应出现"))

    async def run():
        await bridge.onebot_event(FakeRequest(make_image_context_event()))
        await bridge.wait_ocr_context_tasks(975688631)

    asyncio.run(run())

    human = list(bridge.recent_messages_for_group(975688631))[0]
    assert human["text"] == "群里发图[图片]"
    assert "text_without_ocr" not in human


def test_build_ocr_provider_requires_external_provider_permission_for_model():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PROVIDER = "model"
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = False
    bridge.OCR_MODEL = "vision-model"
    bridge.OCR_PROVIDER_BASE_URL = "https://api.example.test/v1"
    bridge.OCR_API_KEY_ENV = "VISION_API_KEY"

    provider = bridge.build_ocr_provider()

    assert isinstance(provider, vision.NoopVisionProvider)


def test_build_ocr_provider_wires_model_base_url_and_api_key_env():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PROVIDER = "model"
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = True
    bridge.OCR_MODEL = "vision-model"
    bridge.OCR_PROVIDER_BASE_URL = "https://api.example.test/v1"
    bridge.OCR_API_KEY_ENV = "VISION_API_KEY"
    bridge.OCR_PROVIDER_TIMEOUT = 17
    bridge.OCR_MAX_RESULT_CHARS = 456

    provider = bridge.build_ocr_provider()

    assert isinstance(provider, vision.OpenAICompatibleVisionProvider)
    assert provider.model == "vision-model"
    assert provider.base_url == "https://api.example.test/v1"
    assert provider.api_key_env == "VISION_API_KEY"
    assert provider.timeout == 17
    assert provider.max_result_chars == 456


def test_removed_external_cli_ocr_provider_is_not_available():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_ENABLED = True
    bridge.OCR_PROVIDER = "legacy_cli"
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = True
    bridge.OCR_MODEL = "vision-model"
    bridge.PRIMARY_MODEL_PROVIDER = "known-provider"
    bridge.OCR_PRIMARY_MODEL_PROVIDER = ""

    provider = bridge.build_ocr_provider()

    assert isinstance(provider, vision.NoopVisionProvider)


def test_build_ocr_provider_does_not_treat_builtin_names_as_http_aliases():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_ENABLED = True
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = True
    bridge.OCR_MODEL = "vision-model"
    bridge.OCR_PROVIDER_BASE_URL = "https://api.example.test/v1"
    bridge.OCR_API_KEY_ENV = "VISION_API_KEY"

    bridge.OCR_PROVIDER = "none"
    assert isinstance(bridge.build_ocr_provider(), vision.NoopVisionProvider)

    bridge.OCR_PROVIDER = "mock"
    assert isinstance(bridge.build_ocr_provider(), vision.MockVisionProvider)

    bridge.OCR_PROVIDER = "legacy_cli"
    assert isinstance(bridge.build_ocr_provider(), vision.NoopVisionProvider)


def test_build_ocr_provider_requires_enablement_for_external_http_alias():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_ENABLED = False
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = True
    bridge.OCR_PROVIDER = "custom"
    bridge.OCR_MODEL = "vision-model"
    bridge.OCR_PROVIDER_BASE_URL = "https://api.example.test/v1"
    bridge.OCR_API_KEY_ENV = "VISION_API_KEY"

    assert isinstance(bridge.build_ocr_provider(), vision.NoopVisionProvider)


def test_build_ocr_provider_uses_custom_mimo_defaults(monkeypatch):
    monkeypatch.setenv("PRIMARY_IMAGE_MODEL_PROVIDER", "")
    monkeypatch.setenv("PRIMARY_IMAGE_MODEL", "")
    monkeypatch.setenv("PRIMARY_IMAGE_MODEL_BASE_URL", "")
    monkeypatch.setenv("PRIMARY_IMAGE_MODEL_API_KEY", "")
    for name in (
        "PRIMARY_OCR_MODEL_PROVIDER",
        "PRIMARY_OCR_MODEL",
        "PRIMARY_OCR_MODEL_URL",
        "PRIMARY_OCR_MODEL_BASE_URL",
        "PRIMARY_OCR_MODEL_API",
        "PRIMARY_OCR_MODEL_API_KEY",
        "PRIMARY_OCR_MODEL_API_KEY_ENV",
        "IMAGE_MODEL_PROVIDER",
        "IMAGE_MODEL",
        "IMAGE_MODEL_URL",
        "IMAGE_MODEL_BASE_URL",
        "IMAGE_MODEL_API",
        "IMAGE_MODEL_API_KEY",
        "IMAGE_MODEL_API_KEY_ENV",
        "OCR_PROVIDER",
        "OCR_MODEL",
        "OCR_PROVIDER_BASE_URL",
        "OCR_API_KEY_ENV",
    ):
        monkeypatch.setenv(name, "")

    bridge = load_bridge_module()

    assert bridge.OCR_PROVIDER == "custom"
    assert bridge.OCR_MODEL == "mimo"


def test_ocr_provider_error_uses_configured_fallback_provider(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_FALLBACK_ENABLED = True
    bridge.OCR_FALLBACK_PROVIDER = "model"
    bridge.OCR_FALLBACK_MODEL = "gpt-5.4"
    bridge.OCR_FALLBACK_PROVIDER_BASE_URL = "https://fallback.example.test/v1"
    bridge.OCR_FALLBACK_API_KEY_ENV = "VISION_FALLBACK_API_KEY"
    stats = []
    logs = []

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))
    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.MockVisionProvider(status="error", name="mock"))
    monkeypatch.setattr(bridge, "build_ocr_fallback_provider", lambda: vision.MockVisionProvider(text="fallback OCR", name="model"))

    result = asyncio.run(bridge.recognize_media_for_event(make_image_at_event(), route="direct"))

    assert result["results"][0].status == "ok"
    assert result["results"][0].provider == "model"
    assert "fallback OCR" in result["media_context"]
    provider_stats = [item for item in stats if item["stat"] == "ocr_provider_result"]
    assert [item["phase"] for item in provider_stats] == ["primary", "fallback"]
    assert any(item.get("type") == "ocr_fallback_attempt" for item in logs)
    assert "https://fallback.example.test" not in repr(logs)
    assert "VISION_FALLBACK_API_KEY" not in repr(logs)


def test_ocr_timeout_skips_fallback_on_same_transport(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PROVIDER = "custom"
    bridge.OCR_MODEL = "primary-vision"
    bridge.OCR_PROVIDER_BASE_URL = "https://shared.example.test/v1"
    bridge.OCR_API_KEY_ENV = "SHARED_VISION_KEY"
    bridge.OCR_FALLBACK_ENABLED = True
    bridge.OCR_FALLBACK_PROVIDER = "openai_compatible"
    bridge.OCR_FALLBACK_MODEL = "fallback-vision"
    bridge.OCR_FALLBACK_PROVIDER_BASE_URL = "https://shared.example.test/v1/chat/completions"
    bridge.OCR_FALLBACK_API_KEY_ENV = "SHARED_VISION_KEY"
    fallback_builds = []
    logs = []

    class TimeoutProvider:
        name = "openai_compatible"

        def recognize_image(self, image, *, prompt):
            return media.MediaRecognition(
                index=image.ref.index,
                type=image.ref.type,
                status="error",
                provider=self.name,
                error="timeout",
            )

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", TimeoutProvider)
    monkeypatch.setattr(
        bridge,
        "build_ocr_fallback_provider",
        lambda: fallback_builds.append(True) or vision.MockVisionProvider(text="must not run"),
    )
    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))

    result = asyncio.run(bridge.recognize_media_for_event(make_image_at_event(), route="direct"))

    assert result["results"][0].status == "error"
    assert result["results"][0].error == "timeout"
    assert fallback_builds == []
    assert any(item.get("type") == "ocr_fallback_skipped" and item.get("reason") == "same_transport_timeout" for item in logs)
    assert "https://shared.example.test" not in repr(logs)
    assert "SHARED_VISION_KEY" not in repr(logs)


def test_ocr_timeout_keeps_fallback_on_independent_transport(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PROVIDER = "custom"
    bridge.OCR_MODEL = "primary-vision"
    bridge.OCR_PROVIDER_BASE_URL = "https://primary.example.test/v1"
    bridge.OCR_API_KEY_ENV = "PRIMARY_VISION_KEY"
    bridge.OCR_FALLBACK_ENABLED = True
    bridge.OCR_FALLBACK_PROVIDER = "openai_compatible"
    bridge.OCR_FALLBACK_MODEL = "fallback-vision"
    bridge.OCR_FALLBACK_PROVIDER_BASE_URL = "https://fallback.example.test/v1"
    bridge.OCR_FALLBACK_API_KEY_ENV = "FALLBACK_VISION_KEY"

    class TimeoutProvider:
        name = "openai_compatible"

        def recognize_image(self, image, *, prompt):
            return media.MediaRecognition(
                index=image.ref.index,
                type=image.ref.type,
                status="error",
                provider=self.name,
                error="timeout",
            )

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", TimeoutProvider)
    monkeypatch.setattr(bridge, "build_ocr_fallback_provider", lambda: vision.MockVisionProvider(text="independent fallback"))

    result = asyncio.run(bridge.recognize_media_for_event(make_image_at_event(), route="direct"))

    assert result["results"][0].status == "ok"
    assert "independent fallback" in result["media_context"]


def test_ocr_skipped_primary_provider_can_use_fallback_provider(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_FALLBACK_ENABLED = True
    bridge.OCR_FALLBACK_PROVIDER = "model"
    bridge.OCR_FALLBACK_MODEL = "gpt-5.4"

    async def fake_fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(ref=ref, status="ok", content=b"image", content_type="image/png")

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "build_ocr_provider", lambda: vision.NoopVisionProvider())
    monkeypatch.setattr(bridge, "build_ocr_fallback_provider", lambda: vision.MockVisionProvider(text="fallback from skipped", name="model"))

    result = asyncio.run(bridge.recognize_media_for_event(make_image_at_event(), route="direct"))

    assert result["results"][0].status == "ok"
    assert result["results"][0].provider == "model"
    assert "fallback from skipped" in result["media_context"]


def test_build_ocr_fallback_provider_wires_openai_compatible_config():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PROVIDER = "legacy_cli"
    bridge.OCR_MODEL = "primary-vision"
    bridge.PRIMARY_MODEL = "primary-text"
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = True
    bridge.OCR_FALLBACK_ENABLED = True
    bridge.OCR_FALLBACK_PROVIDER = "model"
    bridge.OCR_FALLBACK_MODEL = "gpt-5.4"
    bridge.OCR_FALLBACK_PROVIDER_BASE_URL = "https://fallback.example.test/v1"
    bridge.OCR_FALLBACK_API_KEY_ENV = "VISION_FALLBACK_API_KEY"
    bridge.OCR_PROVIDER_TIMEOUT = 17
    bridge.OCR_MAX_RESULT_CHARS = 456

    provider = bridge.build_ocr_fallback_provider()

    assert isinstance(provider, vision.OpenAICompatibleVisionProvider)
    assert provider.model == "gpt-5.4"
    assert provider.base_url == "https://fallback.example.test/v1"
    assert provider.api_key_env == "VISION_FALLBACK_API_KEY"
    assert provider.timeout == 17
    assert provider.max_result_chars == 456


def test_build_ocr_fallback_provider_requires_external_provider_permission():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = False
    bridge.OCR_FALLBACK_ENABLED = True
    bridge.OCR_FALLBACK_PROVIDER = "model"
    bridge.OCR_FALLBACK_MODEL = "gpt-5.4"
    bridge.OCR_FALLBACK_PROVIDER_BASE_URL = "https://fallback.example.test/v1"
    bridge.OCR_FALLBACK_API_KEY_ENV = "VISION_FALLBACK_API_KEY"

    provider = bridge.build_ocr_fallback_provider()

    assert isinstance(provider, vision.NoopVisionProvider)


def test_ocr_fallback_identity_canonicalizes_http_alias_and_endpoint():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PROVIDER = "custom"
    bridge.OCR_MODEL = "same-vision"
    bridge.OCR_PROVIDER_BASE_URL = "https://vision.example.test/v1"
    bridge.OCR_API_KEY_ENV = "VISION_KEY"
    bridge.OCR_FALLBACK_ENABLED = True
    bridge.OCR_FALLBACK_PROVIDER = "openai_compatible"
    bridge.OCR_FALLBACK_MODEL = "same-vision"
    bridge.OCR_FALLBACK_PROVIDER_BASE_URL = "https://vision.example.test/v1/chat/completions"
    bridge.OCR_FALLBACK_API_KEY_ENV = "VISION_KEY"

    assert bridge.ocr_fallback_available() is False
    assert isinstance(bridge.build_ocr_fallback_provider(), vision.NoopVisionProvider)


def test_runtime_primary_and_fallback_http_ocr_never_invoke_cli(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PROVIDER = "custom"
    bridge.OCR_MODEL = "primary-vision"
    bridge.OCR_PROVIDER_BASE_URL = "https://primary.example.test/v1"
    bridge.OCR_API_KEY_ENV = "PRIMARY_VISION_KEY"
    bridge.OCR_FALLBACK_ENABLED = True
    bridge.OCR_FALLBACK_PROVIDER = "openai_compatible"
    bridge.OCR_FALLBACK_MODEL = "fallback-vision"
    bridge.OCR_FALLBACK_PROVIDER_BASE_URL = "https://fallback.example.test/v1"
    bridge.OCR_FALLBACK_API_KEY_ENV = "FALLBACK_VISION_KEY"
    monkeypatch.setenv("PRIMARY_VISION_KEY", "primary-secret")
    monkeypatch.setenv("FALLBACK_VISION_KEY", "fallback-secret")
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        return httpx.Response(200, json={"choices": [{"message": {"content": "recognized"}}]})

    transport = httpx.MockTransport(handler)
    primary = replace(bridge.build_ocr_provider(), transport=transport)
    fallback = replace(bridge.build_ocr_fallback_provider(), transport=transport)
    fetched = media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=0, type="image"),
        status="ok",
        content=b"image",
        content_type="image/png",
    )

    assert isinstance(primary, vision.OpenAICompatibleVisionProvider)
    assert isinstance(fallback, vision.OpenAICompatibleVisionProvider)
    assert primary.recognize_image(fetched).status == "ok"
    assert fallback.recognize_image(fetched).status == "ok"
    assert requests == [
        "https://primary.example.test/v1/chat/completions",
        "https://fallback.example.test/v1/chat/completions",
    ]


def test_http_ocr_missing_own_model_does_not_inherit_text_model(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PROVIDER = "custom"
    bridge.OCR_MODEL = ""
    bridge.OCR_PROVIDER_BASE_URL = "https://primary.example.test/v1"
    bridge.OCR_API_KEY_ENV = "PRIMARY_VISION_KEY"
    bridge.PRIMARY_MODEL = "must-not-be-used-for-ocr"
    monkeypatch.setenv("PRIMARY_VISION_KEY", "primary-secret")
    provider = bridge.build_ocr_provider()
    fetched = media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=0, type="image"),
        status="ok",
        content=b"image",
        content_type="image/png",
    )

    assert isinstance(provider, vision.OpenAICompatibleVisionProvider)
    assert provider.model == ""
    result = provider.recognize_image(fetched)
    assert result.status == "error"
    assert result.error == "missing_model"


def test_http_ocr_does_not_inherit_text_provider_or_http_config(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PROVIDER = "custom"
    bridge.OCR_MODEL = "vision-model"
    bridge.OCR_PROVIDER_BASE_URL = ""
    bridge.OCR_API_KEY_ENV = ""
    bridge.PRIMARY_MODEL_PROVIDER = "openai"
    bridge.PRIMARY_MODEL_BASE_URL = "https://text.example.test/v1"
    bridge.PRIMARY_MODEL_API_KEY_ENV = "TEXT_KEY"
    monkeypatch.setenv("TEXT_KEY", "text-secret")

    provider = bridge.build_ocr_provider()
    fetched = media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=0, type="image"),
        status="ok",
        content=b"image",
        content_type="image/png",
    )

    assert isinstance(provider, vision.OpenAICompatibleVisionProvider)
    assert provider.base_url == ""
    assert provider.api_key_env == ""
    result = provider.recognize_image(fetched)
    assert result.status == "error"
    assert result.error == "missing_base_url"


def test_direct_does_not_join_background_inflight_owner(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/lane.png")
    background_started = asyncio.Event()
    release_background = asyncio.Event()
    calls = []

    async def fake_recognize(_ref, _provider, *, route, scheduled_at=None, **_kwargs):
        calls.append(route)
        if route == "context":
            background_started.set()
            await release_background.wait()
        return media.MediaRecognition(index=0, type="image", status="ok", text=route, provider="mock")

    monkeypatch.setattr(bridge, "fetch_and_recognize_one_media", fake_recognize)

    async def run():
        background = asyncio.create_task(
            bridge.fetch_and_recognize_one_media_cached(ref, vision.MockVisionProvider(), route="context")
        )
        await asyncio.wait_for(background_started.wait(), timeout=1)
        direct = await asyncio.wait_for(
            bridge.fetch_and_recognize_one_media_cached(ref, vision.MockVisionProvider(), route="direct"),
            timeout=0.5,
        )
        assert not background.done()
        release_background.set()
        background_result = await background
        return direct, background_result

    direct, background = asyncio.run(run())

    assert direct.text == "direct"
    assert background.text == "context"
    assert calls == ["context", "direct"]


def test_background_joins_existing_direct_inflight_owner(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/lane-join.png")
    direct_started = asyncio.Event()
    release_direct = asyncio.Event()
    calls = []

    async def fake_recognize(_ref, _provider, *, route, scheduled_at=None, **_kwargs):
        calls.append(route)
        direct_started.set()
        await release_direct.wait()
        return media.MediaRecognition(index=0, type="image", status="ok", text="shared", provider="mock")

    monkeypatch.setattr(bridge, "fetch_and_recognize_one_media", fake_recognize)

    async def run():
        direct = asyncio.create_task(
            bridge.fetch_and_recognize_one_media_cached(ref, vision.MockVisionProvider(), route="direct")
        )
        await asyncio.wait_for(direct_started.wait(), timeout=1)
        background = asyncio.create_task(
            bridge.fetch_and_recognize_one_media_cached(ref, vision.MockVisionProvider(), route="context")
        )
        await asyncio.sleep(0)
        release_direct.set()
        return await direct, await background

    direct, background = asyncio.run(run())

    assert direct.text == "shared"
    assert background.text == "shared"
    assert calls == ["direct"]


def test_scheduled_ocr_task_caps_reject_excess_work(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_MAX_PENDING_DIRECT_TASKS = 1
    bridge.OCR_MAX_PENDING_CONTEXT_TASKS = 1
    release = asyncio.Event()
    stats = []

    async def slow_direct(*_args, **_kwargs):
        await release.wait()
        return {"media_context": "（当前消息没有图片识别结果）"}

    async def slow_context(*_args, **_kwargs):
        await release.wait()

    monkeypatch.setattr(bridge, "recognize_and_update_direct_context_for_event", slow_direct)
    monkeypatch.setattr(bridge, "recognize_and_update_context_for_event", slow_context)
    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))
    event = make_image_at_event(message_id=3101)

    async def run():
        first_direct = bridge.schedule_direct_ocr_for_event(
            event,
            base_text="[图片]",
            identity=bridge.message_identity_from_event(event),
        )
        second_direct = bridge.schedule_direct_ocr_for_event(
            {**event, "message_id": 3102},
            base_text="[图片]",
            identity={"message_id": "3102"},
        )
        bridge.schedule_context_ocr_for_event(
            event,
            base_text="[图片]",
            identity=bridge.message_identity_from_event(event),
        )
        bridge.schedule_context_ocr_for_event(
            {**event, "message_id": 3103},
            base_text="[图片]",
            identity={"message_id": "3103"},
        )
        assert first_direct is not None
        assert second_direct is None
        assert len(bridge._ocr_direct_tasks) == 1
        assert len(bridge._ocr_context_tasks) == 1
        release.set()
        await bridge.wait_ocr_direct_tasks()
        await bridge.wait_ocr_context_tasks()

    asyncio.run(run())

    full = [item for item in stats if item["stat"] == "ocr_scheduler_task" and item["status"] == "queue_full"]
    assert {item["route"] for item in full} == {"direct", "background"}
    assert all("group_id" not in item and "message_id" not in item for item in full)


def test_expired_context_result_does_not_mutate_recent_context(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_CONTEXT_RESULT_TTL_SECONDS = 0.01
    bridge._ocr_scheduler_runtime = None
    updates = []
    stats = []

    async def fake_recognize(*_args, **_kwargs):
        return {"media_context": "- 图片1：文字：late"}

    monkeypatch.setattr(bridge, "recognize_media_for_event", fake_recognize)
    monkeypatch.setattr(
        bridge,
        "update_recent_message_media_context",
        lambda *_args, **_kwargs: updates.append(True) or True,
    )
    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))
    event = make_image_at_event(message_id=3201)

    asyncio.run(
        bridge.recognize_and_update_context_for_event(
            event,
            base_text="[图片]",
            identity=bridge.message_identity_from_event(event),
            scheduled_at=bridge.runtime_now() - 1,
        )
    )

    assert updates == []
    stale = next(item for item in stats if item["stat"] == "ocr_scheduler_context_update")
    assert stale["status"] == "stale"
    assert stale["route"] == "background"
    assert "group_id" not in stale and "message_id" not in stale


def test_current_context_result_records_admission_before_mutation(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    updates = []
    stats = []

    async def fake_recognize(*_args, **_kwargs):
        return {"media_context": "- 图片1：文字：current"}

    monkeypatch.setattr(bridge, "recognize_media_for_event", fake_recognize)
    monkeypatch.setattr(
        bridge,
        "update_recent_message_media_context",
        lambda *_args, **_kwargs: updates.append(True) or True,
    )
    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))
    event = make_image_at_event(message_id=3202)

    asyncio.run(
        bridge.recognize_and_update_context_for_event(
            event,
            base_text="[图片]",
            identity=bridge.message_identity_from_event(event),
            scheduled_at=bridge.runtime_now(),
        )
    )

    assert updates == [True]
    admitted = next(item for item in stats if item["stat"] == "ocr_scheduler_context_update")
    assert admitted["status"] == "admitted"
    assert admitted["route"] == "background"
    assert admitted["result_age_ms"] >= 0
    assert "group_id" not in admitted and "message_id" not in admitted


def test_source_content_cache_reuses_success_across_different_references(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PREPROCESS_ENABLED = True
    bridge.OCR_CONTENT_CACHE_ENABLED = True
    bridge._ocr_scheduler_runtime = None
    content = make_image_bytes("PNG")
    fetch_calls = []
    preprocess_calls = []
    provider_calls = []
    original_prepare = bridge.image_preprocess.prepare_image

    async def fake_fetch(ref, **_kwargs):
        fetch_calls.append(ref.url)
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=content,
            content_type="image/png",
        )

    def wrapped_prepare(*args, **kwargs):
        preprocess_calls.append(True)
        return original_prepare(*args, **kwargs)

    class CountingProvider:
        name = "counting"

        def recognize_image(self, image, *, prompt):
            provider_calls.append(image.content)
            return media.MediaRecognition(
                index=image.ref.index,
                type=image.ref.type,
                status="ok",
                text="shared",
                provider=self.name,
            )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge.image_preprocess, "prepare_image", wrapped_prepare)
    first = media.MediaRef(index=0, type="image", url="https://cdn.example.test/a.png")
    second = media.MediaRef(index=0, type="image", url="https://cdn.example.test/b.png")

    async def run():
        return (
            await bridge.fetch_and_recognize_one_media_cached(first, CountingProvider(), route="direct"),
            await bridge.fetch_and_recognize_one_media_cached(second, CountingProvider(), route="direct"),
        )

    first_result, second_result = asyncio.run(run())

    assert first_result.text == second_result.text == "shared"
    assert len(fetch_calls) == 2
    assert len(preprocess_calls) == 1
    assert len(provider_calls) == 1
    assert len(bridge._ocr_content_result_cache) == 2


def test_normalized_content_cache_reuses_different_source_encodings(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PREPROCESS_ENABLED = True
    bridge.OCR_CONTENT_CACHE_ENABLED = True
    bridge._ocr_scheduler_runtime = None
    sources = {
        "a": (make_image_bytes("PNG"), "image/jpeg"),
        "b": (make_image_bytes("BMP"), "image/png"),
    }
    provider_calls = []

    async def fake_fetch(ref, **_kwargs):
        content, content_type = sources[ref.summary]
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=content,
            content_type=content_type,
        )

    class CountingProvider:
        name = "counting"

        def recognize_image(self, image, *, prompt):
            provider_calls.append(image.content)
            return media.MediaRecognition(
                index=image.ref.index,
                type=image.ref.type,
                status="ok",
                text="normalized-shared",
                provider=self.name,
            )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    first = media.MediaRef(index=0, type="image", url="https://cdn.example.test/a", summary="a")
    second = media.MediaRef(index=0, type="image", url="https://cdn.example.test/b", summary="b")

    async def run():
        first_result = await bridge.fetch_and_recognize_one_media_cached(
            first,
            CountingProvider(),
            route="direct",
        )
        second_result = await bridge.fetch_and_recognize_one_media_cached(
            second,
            CountingProvider(),
            route="direct",
        )
        return first_result, second_result

    first_result, second_result = asyncio.run(run())

    assert first_result.text == second_result.text == "normalized-shared"
    assert len(provider_calls) == 1


def test_content_singleflight_joins_different_references(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PREPROCESS_ENABLED = True
    bridge.OCR_CONTENT_CACHE_ENABLED = True
    bridge._ocr_scheduler_runtime = None
    content = make_image_bytes("PNG")
    provider_started = asyncio.Event()
    release_provider = asyncio.Event()
    provider_calls = []

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=content,
            content_type="image/png",
        )

    async def fake_recognize(fetched, _provider):
        provider_calls.append(True)
        provider_started.set()
        await release_provider.wait()
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="joined",
            provider="mock",
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_recognize)
    first = media.MediaRef(index=0, type="image", url="https://cdn.example.test/a.png")
    second = media.MediaRef(index=0, type="image", url="https://cdn.example.test/b.png")

    async def run():
        owner = asyncio.create_task(
            bridge.fetch_and_recognize_one_media_cached(
                first,
                vision.MockVisionProvider(),
                route="direct",
            )
        )
        await asyncio.wait_for(provider_started.wait(), timeout=1)
        waiter = asyncio.create_task(
            bridge.fetch_and_recognize_one_media_cached(
                second,
                vision.MockVisionProvider(),
                route="context",
            )
        )
        await asyncio.sleep(0.05)
        release_provider.set()
        return await owner, await waiter

    owner, waiter = asyncio.run(run())

    assert owner.text == waiter.text == "joined"
    assert provider_calls == [True]


def test_direct_content_owner_does_not_join_background_owner(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PREPROCESS_ENABLED = True
    bridge.OCR_CONTENT_CACHE_ENABLED = True
    bridge._ocr_scheduler_runtime = None
    content = make_image_bytes("PNG")
    first_started = asyncio.Event()
    second_started = asyncio.Event()
    release = asyncio.Event()
    provider_calls = []

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=content,
            content_type="image/png",
        )

    async def fake_recognize(fetched, _provider):
        provider_calls.append(fetched.ref.url)
        if len(provider_calls) == 1:
            first_started.set()
        else:
            second_started.set()
        await release.wait()
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="lane",
            provider="mock",
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_recognize)
    background_ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/background.png")
    direct_ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/direct.png")

    async def run():
        background = asyncio.create_task(
            bridge.fetch_and_recognize_one_media_cached(
                background_ref,
                vision.MockVisionProvider(),
                route="context",
            )
        )
        await asyncio.wait_for(first_started.wait(), timeout=1)
        direct = asyncio.create_task(
            bridge.fetch_and_recognize_one_media_cached(
                direct_ref,
                vision.MockVisionProvider(),
                route="direct",
            )
        )
        await asyncio.wait_for(second_started.wait(), timeout=1)
        release.set()
        return await background, await direct

    background, direct = asyncio.run(run())

    assert background.text == direct.text == "lane"
    assert len(provider_calls) == 2


def test_cache_policy_change_invalidates_reference_and_content_results(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PREPROCESS_ENABLED = True
    bridge.OCR_CONTENT_CACHE_ENABLED = True
    bridge._ocr_scheduler_runtime = None
    content = make_image_bytes("PNG")
    provider_calls = []

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=content,
            content_type="image/png",
        )

    class CountingProvider:
        name = "counting"

        def recognize_image(self, image, *, prompt):
            provider_calls.append(prompt)
            return media.MediaRecognition(
                index=image.ref.index,
                type=image.ref.type,
                status="ok",
                text=prompt,
                provider=self.name,
            )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/policy.png")

    async def run():
        first = await bridge.fetch_and_recognize_one_media_cached(
            ref,
            CountingProvider(),
            route="direct",
        )
        bridge.OCR_IMAGE_PROMPT = "changed prompt"
        second = await bridge.fetch_and_recognize_one_media_cached(
            ref,
            CountingProvider(),
            route="direct",
        )
        return first, second

    first, second = asyncio.run(run())

    assert first.text != second.text
    assert len(provider_calls) == 2


def test_preprocess_failure_performs_zero_provider_dispatch(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_PREPROCESS_ENABLED = True
    bridge.OCR_CONTENT_CACHE_ENABLED = True
    bridge.OCR_PREPROCESS_MAX_INPUT_PIXELS = 100
    bridge.OCR_PREPROCESS_MAX_OUTPUT_PIXELS = 100
    bridge._ocr_scheduler_runtime = None
    content = make_image_bytes("PNG", size=(20, 20))
    provider_calls = []

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=content,
            content_type="image/png",
        )

    class CountingProvider:
        name = "counting"

        def recognize_image(self, image, *, prompt):
            provider_calls.append(True)
            return media.MediaRecognition(
                index=image.ref.index,
                type=image.ref.type,
                status="ok",
                text="unexpected",
                provider=self.name,
            )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/large.png")

    result = asyncio.run(
        bridge.fetch_and_recognize_one_media_cached(
            ref,
            CountingProvider(),
            route="direct",
        )
    )

    assert result.status == "error"
    assert result.error == "input_pixels_exceeded"
    assert provider_calls == []



def test_local_ocr_enters_direct_prompt_before_slow_semantic_continuation(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED = True
    bridge.OCR_DIRECT_PROMPT_WAIT_MS = 1200
    prompts = []
    sent = []
    semantic_calls = []
    semantic_started = asyncio.Event()
    release_semantic = asyncio.Event()

    class FakeLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="本地快速文字 2026",
                line_count=1,
                mean_confidence=0.9,
                initialized=True,
                prewarmed=True,
            )

        def safe_status(self):
            return {
                "available": True,
                "initialized": True,
                "prewarmed": True,
                "last_status": "ok",
            }

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"prepared-local",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        semantic_started.set()
        await release_semantic.wait()
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="后续语义文字",
            description="后续语义描述",
            provider="mock",
        )

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, **_kwargs):
        prompts.append(prompt)
        return "先用本地文字回复"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    bridge._ocr_local_runtime = FakeLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )
    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run():
        result = await bridge.onebot_event(FakeRequest(make_image_at_event(message_id=3901)))
        await asyncio.wait_for(semantic_started.wait(), timeout=1)
        await bridge.wait_reply_worker(975688631)
        before = list(bridge.recent_messages_for_group(975688631))[0]["text"]
        release_semantic.set()
        await bridge.wait_ocr_semantic_tasks(975688631)
        after = list(bridge.recent_messages_for_group(975688631))[0]["text"]
        return result, before, after

    result, before, after = asyncio.run(run())

    assert result["queued"] is True
    assert semantic_calls == [0]
    assert sent == [(975688631, "[CQ:reply,id=3901]先用本地文字回复")]
    assert "本地快速文字 2026" in prompts[0]
    assert "后续语义文字" not in prompts[0]
    assert "本地快速文字 2026" in before
    assert "后续语义文字" in after


def test_local_ocr_works_when_semantic_provider_is_unavailable(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True

    class FakeLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="离线本地文字",
                line_count=1,
                mean_confidence=0.88,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"prepared-local",
            content_type="image/png",
        )

    bridge._ocr_local_runtime = FakeLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.NoopVisionProvider(),
    )
    monkeypatch.setattr(
        bridge,
        "build_ocr_fallback_provider",
        lambda: vision.NoopVisionProvider(),
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            make_image_at_event(message_id=3902),
            route="direct",
        )
    )

    assert result["inclusion_source"] == "local"
    assert result["_semantic_task"] is None
    assert "离线本地文字" in result["media_context"]


def test_local_empty_preserves_safe_direct_fallback_and_semantic_continuation(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    semantic_calls = []

    class EmptyLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="empty",
                error="no_text",
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"prepared-local",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="语义后续",
            provider="mock",
        )

    bridge._ocr_local_runtime = EmptyLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    async def run():
        result = await bridge.recognize_media_for_event(
            make_image_at_event(message_id=3903),
            route="direct",
        )
        semantic = await result["_semantic_task"]
        return result, semantic

    result, semantic = asyncio.run(run())

    assert result["inclusion_source"] == "none"
    assert result["media_context"] == "（当前消息没有图片识别结果）"
    assert semantic_calls == [0]
    assert semantic[0].text == "语义后续"


def test_phase4_runs_local_only_for_first_ordered_direct_image(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_MAX_IMAGES_PER_MESSAGE = 2
    bridge.OCR_LOCAL_MAX_IMAGES_DIRECT = 1
    local_calls = []
    semantic_calls = []

    class CountingLocalRuntime:
        def recognize(self, content):
            local_calls.append(content)
            return local_ocr.LocalOCRResult(
                status="ok",
                text="第一张本地文字",
                line_count=1,
                mean_confidence=0.9,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=f"prepared-{ref.index}".encode(),
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text=f"semantic-{fetched.ref.index}",
            provider="mock",
        )

    event = make_image_at_event(message_id=3904)
    event["message"].append({
        "type": "image",
        "data": {
            "file": "second.png",
            "url": "https://cdn.example.test/second.png",
        },
    })
    bridge._ocr_local_runtime = CountingLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    async def run():
        result = await bridge.recognize_media_for_event(event, route="direct")
        semantic = await result["_semantic_task"]
        return result, semantic

    result, semantic = asyncio.run(run())

    assert local_calls == [b"prepared-0"]
    assert "第一张本地文字" in result["media_context"]
    assert semantic_calls == [0, 1]
    assert [item.index for item in semantic] == [0, 1]

def _enable_semantic_skip_shadow(bridge):
    bridge.OCR_SEMANTIC_SKIP_SHADOW_ENABLED = True
    bridge.OCR_SEMANTIC_SKIP_SHADOW = ocr_dispatch_shadow.OCRSemanticSkipShadowObserver(
        ocr_dispatch_shadow.OCRSemanticSkipShadowConfig(enabled=True)
    )


def test_semantic_skip_shadow_eligible_case_keeps_exactly_one_semantic_call(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    _enable_semantic_skip_shadow(bridge)
    semantic_calls = []

    class LocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="订单编号 2026 本地识别文字",
                line_count=2,
                mean_confidence=0.94,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase5-local",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="订单编号 2026 本地识别文字",
            description="文本截图",
            provider="mock",
        )

    event = make_image_at_event(message_id=3910)
    event["message"][1]["data"]["text"] = " 请识别文字，图上写了什么"
    bridge._ocr_local_runtime = LocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    async def run():
        result = await bridge.recognize_and_update_direct_context_for_event(
            event,
            base_text="请识别文字[图片]",
            identity={"message_id": "3910"},
            scheduled_at=bridge.runtime_now(),
        )
        await bridge.wait_ocr_semantic_tasks(975688631)
        return result

    result = asyncio.run(run())
    summary = bridge.OCR_SEMANTIC_SKIP_SHADOW.summary()

    assert semantic_calls == [0]
    assert "订单编号 2026" in result["media_context"]
    assert "_semantic_skip_candidate" not in result
    assert summary["candidates"] == 1
    assert summary["completions"] == 1
    assert summary["decisions"]["eligible"] == 1
    assert summary["comparisons"]["exact"] == 1
    assert summary["semantic_statuses"]["ok"] == 1
    assert summary["production_dispatch_unchanged"] is True
    assert "订单编号" not in repr(summary)


def test_semantic_skip_shadow_visual_request_keeps_semantic_and_records_control(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    _enable_semantic_skip_shadow(bridge)
    semantic_calls = []

    class LocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="VISIBLE TEXT 2026 LONG ENOUGH",
                line_count=1,
                mean_confidence=0.95,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase5-visual",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="VISIBLE TEXT 2026 LONG ENOUGH",
            description="visual scene",
            provider="mock",
        )

    event = make_image_at_event(message_id=3911)
    event["message"][1]["data"]["text"] = " 帮我分析图里有什么，顺便识别文字"
    bridge._ocr_local_runtime = LocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    async def run():
        await bridge.recognize_and_update_direct_context_for_event(
            event,
            base_text="分析图片[图片]",
            identity={"message_id": "3911"},
            scheduled_at=bridge.runtime_now(),
        )
        await bridge.wait_ocr_semantic_tasks(975688631)

    asyncio.run(run())
    summary = bridge.OCR_SEMANTIC_SKIP_SHADOW.summary()

    assert semantic_calls == [0]
    assert summary["decisions"]["keep_semantic"] == 1
    assert summary["reasons"]["visual_request"] == 1
    assert summary["comparisons"]["not_eligible"] == 1
    assert summary["description_present"]["true"] == 1


def test_semantic_skip_shadow_observer_failure_is_fail_open(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    semantic_calls = []

    class Aggregate:
        def record_error(self):
            return None

    class FailingShadow:
        config = type("Config", (), {"enabled": True})()
        aggregate = Aggregate()

        def candidate(self, **_kwargs):
            raise RuntimeError("PRIVATE REQUEST")

        def summary(self):
            return {"enabled": True, "content_hidden": True}

    class LocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="PRIVATE LOCAL TEXT LONG ENOUGH",
                line_count=1,
                mean_confidence=0.95,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase5-fail-open",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="semantic",
            provider="mock",
        )

    bridge.OCR_SEMANTIC_SKIP_SHADOW = FailingShadow()
    bridge._ocr_local_runtime = LocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )
    event = make_image_at_event(message_id=3912)
    event["message"][1]["data"]["text"] = " 请识别文字"

    async def run():
        result = await bridge.recognize_media_for_event(event, route="direct")
        semantic = await result["_semantic_task"]
        return result, semantic

    result, semantic = asyncio.run(run())

    assert result["inclusion_source"] == "local"
    assert "PRIVATE LOCAL TEXT" in result["media_context"]
    assert semantic_calls == [0]
    assert semantic[0].status == "ok"


def test_semantic_continuation_capacity_is_reserved_before_local_work(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED = True
    bridge.OCR_MAX_PENDING_SEMANTIC_TASKS = 1
    local_started = asyncio.Event()
    release_local = asyncio.Event()
    semantic_calls = []

    class SlowLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="本地文字",
                line_count=1,
                mean_confidence=0.9,
                initialized=True,
                prewarmed=True,
            )

    async def fake_local(prepared, **_kwargs):
        local_started.set()
        await release_local.wait()
        return media.MediaRecognition(
            index=prepared.ref.index,
            type=prepared.ref.type,
            status="ok",
            text="本地文字",
            provider=local_ocr.LOCAL_PROVIDER_NAME,
        )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=f"prepared-{ref.index}".encode(),
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="语义文字",
            provider="mock",
        )

    bridge._ocr_local_runtime = SlowLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_local_prepared_ocr_image", fake_local)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    async def run():
        first = asyncio.create_task(
            bridge.recognize_media_for_event(
                make_image_at_event(message_id=3905),
                route="direct",
            )
        )
        await asyncio.wait_for(local_started.wait(), timeout=1)
        assert bridge.ocr_semantic_pending_count() == 1
        second = await bridge.recognize_media_for_event(
            make_image_at_event(message_id=3906),
            route="direct",
        )
        release_local.set()
        first_result = await first
        semantic = await first_result["_semantic_task"]
        await asyncio.sleep(0)
        return first_result, second, semantic

    first_result, second, semantic = asyncio.run(run())

    assert first_result["inclusion_source"] == "local"
    assert second.get("_semantic_task") is None
    assert "inclusion_source" not in second
    # The capacity fallback may become the content single-flight owner; the first
    # continuation then joins it, so the semantic provider still dispatches once.
    assert semantic_calls == [0]
    assert semantic[0].text == "语义文字"
    assert bridge._ocr_semantic_reservations == 0


def test_ocr_scheduler_environment_values_fail_safe_before_runtime_start(monkeypatch):
    monkeypatch.setenv("OCR_MAX_BYTES_PER_IMAGE", "invalid")
    monkeypatch.setenv("OCR_MAX_CONCURRENT_TASKS", "invalid")
    monkeypatch.setenv("OCR_MAX_CONCURRENT_FETCHES", "invalid")
    monkeypatch.setenv("OCR_MAX_CONCURRENT_PREPROCESSES", "invalid")
    monkeypatch.setenv("OCR_LOCAL_MAX_CONCURRENT_TASKS", "invalid")
    monkeypatch.setenv("OCR_LOCAL_MAX_CONTEXT_TASKS", "invalid")
    monkeypatch.setenv("OCR_LOCAL_CONTEXT_ENABLED", "invalid")
    monkeypatch.setenv("OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED", "invalid")
    monkeypatch.setenv("OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED", "invalid")
    monkeypatch.setenv("OCR_DIRECT_RESERVED_PREPROCESS_SLOTS", "invalid")
    monkeypatch.setenv("OCR_DIRECT_RESERVED_PROVIDER_SLOTS", "invalid")
    monkeypatch.setenv("OCR_CONTEXT_START_DELAY_MS", "999999")
    monkeypatch.setenv("OCR_CONTEXT_QUEUE_TIMEOUT_SECONDS", "nan")
    monkeypatch.setenv("OCR_CONTEXT_RESULT_TTL_SECONDS", "inf")
    monkeypatch.setenv("OCR_MAX_PENDING_DIRECT_TASKS", "-5")
    monkeypatch.setenv("OCR_MAX_PENDING_CONTEXT_TASKS", "invalid")
    monkeypatch.setenv("OCR_PREPROCESS_MAX_INPUT_PIXELS", "nan")
    monkeypatch.setenv("OCR_PREPROCESS_MAX_OUTPUT_PIXELS", "-1")
    monkeypatch.setenv("OCR_PREPROCESS_MAX_DIMENSION", "inf")
    monkeypatch.setenv("OCR_PREPROCESS_MAX_BYTES", "0")
    monkeypatch.setenv("OCR_PREPROCESS_JPEG_QUALITY", "999")
    monkeypatch.setenv("OCR_CONTENT_CACHE_TTL_SECONDS", "inf")
    monkeypatch.setenv("OCR_CONTENT_CACHE_MAX_ENTRIES", "-1")
    monkeypatch.setenv("OCR_LOCAL_MAX_IMAGES_DIRECT", "0")
    monkeypatch.setenv("OCR_LOCAL_DET_MAX_SIDE", "inf")
    monkeypatch.setenv("OCR_LOCAL_MIN_CONFIDENCE", "nan")
    monkeypatch.setenv("OCR_LOCAL_MAX_LINES", "9999")
    monkeypatch.setenv("OCR_LOCAL_MAX_RESULT_CHARS", "0")
    monkeypatch.setenv("OCR_MAX_PENDING_SEMANTIC_TASKS", "-1")
    monkeypatch.setenv("OCR_SEMANTIC_SKIP_SHADOW_ENABLED", "invalid")
    monkeypatch.setenv("OCR_SEMANTIC_SKIP_SHADOW_MIN_CHARS", "invalid")
    monkeypatch.setenv("OCR_SEMANTIC_SKIP_SHADOW_MIN_LINES", "0")
    monkeypatch.setenv("OCR_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE", "nan")
    monkeypatch.setenv("OCR_SEMANTIC_SKIP_SHADOW_SIMILARITY", "inf")
    monkeypatch.setenv("OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED", "invalid")
    monkeypatch.setenv("OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CHARS", "invalid")
    monkeypatch.setenv("OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_LINES", "0")
    monkeypatch.setenv("OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE", "nan")
    monkeypatch.setenv("OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_SIMILARITY", "inf")
    monkeypatch.setenv("OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED", "invalid")

    bridge = load_bridge_module()

    assert bridge.OCR_MAX_BYTES_PER_IMAGE == 16 * 1024 * 1024
    monkeypatch.setenv("OCR_MAX_BYTES_PER_IMAGE", "-5")
    assert bridge._ocr_env_int(
        "OCR_MAX_BYTES_PER_IMAGE",
        16 * 1024 * 1024,
        minimum=1024,
        maximum=32 * 1024 * 1024,
    ) == 1024
    monkeypatch.setenv("OCR_MAX_BYTES_PER_IMAGE", str(64 * 1024 * 1024))
    assert bridge._ocr_env_int(
        "OCR_MAX_BYTES_PER_IMAGE",
        16 * 1024 * 1024,
        minimum=1024,
        maximum=32 * 1024 * 1024,
    ) == 32 * 1024 * 1024
    assert bridge._ocr_byte_bucket(6 * 1024 * 1024) == "4-8m"
    assert bridge._ocr_byte_bucket(12 * 1024 * 1024) == "8-16m"
    assert bridge._ocr_byte_bucket(17 * 1024 * 1024) == "16m+"
    assert bridge.OCR_MAX_CONCURRENT_TASKS == 2
    assert bridge.OCR_MAX_CONCURRENT_FETCHES == 4
    assert bridge.OCR_MAX_CONCURRENT_PREPROCESSES == 2
    assert bridge.OCR_LOCAL_MAX_CONCURRENT_TASKS == 1
    assert bridge.OCR_LOCAL_MAX_CONTEXT_TASKS == 1
    assert bridge.OCR_LOCAL_CONTEXT_ENABLED is False
    assert bridge.OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED is False
    assert bridge.OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED is False
    assert bridge.OCR_DIRECT_RESERVED_PREPROCESS_SLOTS == 1
    assert bridge.OCR_DIRECT_RESERVED_PROVIDER_SLOTS == 1
    assert bridge.OCR_CONTEXT_START_DELAY_MS == 60_000
    assert bridge.OCR_CONTEXT_QUEUE_TIMEOUT_SECONDS == 5
    assert bridge.OCR_CONTEXT_RESULT_TTL_SECONDS == 45
    assert bridge.OCR_MAX_PENDING_DIRECT_TASKS == 1
    assert bridge.OCR_MAX_PENDING_CONTEXT_TASKS == 32
    assert bridge.OCR_PREPROCESS_MAX_INPUT_PIXELS == 24_000_000
    assert bridge.OCR_PREPROCESS_MAX_OUTPUT_PIXELS == 1
    assert bridge.OCR_PREPROCESS_MAX_DIMENSION == 8192
    assert bridge.OCR_PREPROCESS_MAX_BYTES == 1024
    assert bridge.OCR_PREPROCESS_JPEG_QUALITY == 95
    assert bridge.OCR_CONTENT_CACHE_TTL_SECONDS == 3600
    assert bridge.OCR_CONTENT_CACHE_MAX_ENTRIES == 0
    assert bridge.OCR_LOCAL_MAX_IMAGES_DIRECT == 1
    assert bridge.OCR_LOCAL_DET_MAX_SIDE == 1024
    assert bridge.OCR_LOCAL_MIN_CONFIDENCE == 0.5
    assert bridge.OCR_LOCAL_MAX_LINES == 256
    assert bridge.OCR_LOCAL_MAX_RESULT_CHARS == 1
    assert bridge.OCR_MAX_PENDING_SEMANTIC_TASKS == 1
    assert bridge.OCR_SEMANTIC_SKIP_SHADOW_ENABLED is False
    assert bridge.OCR_SEMANTIC_SKIP_SHADOW_MIN_CHARS == 12
    assert bridge.OCR_SEMANTIC_SKIP_SHADOW_MIN_LINES == 1
    assert bridge.OCR_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE == 0.8
    assert bridge.OCR_SEMANTIC_SKIP_SHADOW_SIMILARITY == 0.8
    assert bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED is False
    assert bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CHARS == 40
    assert bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_LINES == 1
    assert bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE == 0.8
    assert bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_SIMILARITY == 0.8
    assert bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED is False


def test_local_empty_stage_shadow_emits_separate_unchanged_empty_stat(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED = True
    bridge.OCR_LOCAL_EMPTY_STAGE_SHADOW = (
        ocr_local_empty_shadow.OCRLocalEmptyShadowObserver(
            ocr_local_empty_shadow.OCRLocalEmptyShadowConfig(enabled=True)
        )
    )
    observed = []

    class EmptyLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="empty",
                error="no_text",
                initialized=True,
                empty_stage="below_confidence",
                diagnostic_available=True,
            )

    bridge._ocr_local_runtime = EmptyLocalRuntime()
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: observed.append((stat, fields)),
    )
    prepared = bridge.image_preprocess.PreparedImage(
        ref=media.MediaRef(index=0, type="image", url="invented://local"),
        status="ok",
        content=b"invented",
        content_type="image/png",
        source_bytes=8,
        output_bytes=8,
        source_width=1,
        source_height=1,
        width=1,
        height=1,
    )

    result = asyncio.run(
        bridge.recognize_local_prepared_ocr_image(
            prepared,
            route="background",
            scheduled_at=None,
        )
    )

    assert result.status == "error"
    assert result.error == "no_text"
    assert [stat for stat, _fields in observed] == [
        "ocr_scheduler_wait",
        "ocr_local_result",
        "ocr_local_empty_stage_shadow",
    ]
    assert observed[-1][1] == {
        "route": "background",
        "stage": "below_confidence",
        "diagnostic_available": True,
        "production_result_unchanged": True,
    }
    summary = bridge.ocr_local_empty_stage_shadow_summary()
    assert summary["configured"] is True
    assert summary["active"] is True
    assert summary["observations"] == 1


def test_local_empty_stage_shadow_disabled_and_observer_failure_are_fail_open(
    monkeypatch,
):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    empty = local_ocr.LocalOCRResult(
        status="empty",
        error="no_text",
        empty_stage="detector_empty",
        diagnostic_available=True,
    )
    observed = []
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: observed.append((stat, fields)),
    )

    assert bridge.emit_ocr_local_empty_stage_shadow(empty, route="direct") is False
    assert observed == []

    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED = True
    assert bridge.emit_ocr_local_empty_stage_shadow(
        local_ocr.LocalOCRResult(status="ok", text="invented"),
        route="direct",
    ) is False
    assert bridge.emit_ocr_local_empty_stage_shadow(
        local_ocr.LocalOCRResult(status="error", error="inference_error"),
        route="direct",
    ) is False
    assert observed == []

    class FailingObserver:
        def observe(self, _result, *, route):
            raise RuntimeError("PRIVATE")

        def record_error(self):
            return None

    bridge.OCR_LOCAL_EMPTY_STAGE_SHADOW = FailingObserver()
    assert bridge.emit_ocr_local_empty_stage_shadow(empty, route="direct") is False
    assert observed == []


def test_phase10_disabled_keeps_local_then_semantic_order(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED = False
    local_started = asyncio.Event()
    release_local = asyncio.Event()
    semantic_started = asyncio.Event()
    semantic_calls = []

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase10-control",
            content_type="image/png",
        )

    async def fake_local(prepared, **_kwargs):
        local_started.set()
        await release_local.wait()
        return media.MediaRecognition(
            index=prepared.ref.index,
            type=prepared.ref.type,
            status="ok",
            text="control-local",
            provider=local_ocr.LOCAL_PROVIDER_NAME,
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        semantic_started.set()
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="control-semantic",
            provider="mock",
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_local_prepared_ocr_image", fake_local)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    async def run():
        task = asyncio.create_task(
            bridge.recognize_media_for_event(
                make_image_at_event(message_id=5001),
                route="direct",
            )
        )
        await asyncio.wait_for(local_started.wait(), timeout=1)
        await asyncio.sleep(0)
        assert semantic_started.is_set() is False
        release_local.set()
        result = await task
        semantic = await result["_semantic_task"]
        return result, semantic

    result, semantic = asyncio.run(run())

    assert result["results"][0].text == "control-local"
    assert semantic[0].text == "control-semantic"
    assert semantic_calls == [0]


def test_phase10_enabled_starts_semantic_while_local_is_blocked(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED = True
    local_started = asyncio.Event()
    release_local = asyncio.Event()
    semantic_started = asyncio.Event()
    semantic_calls = []
    stats = []

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase10-treatment",
            content_type="image/png",
        )

    async def fake_local(prepared, **_kwargs):
        local_started.set()
        await release_local.wait()
        return media.MediaRecognition(
            index=prepared.ref.index,
            type=prepared.ref.type,
            status="ok",
            text="treatment-local",
            provider=local_ocr.LOCAL_PROVIDER_NAME,
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        semantic_started.set()
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="treatment-semantic",
            provider="mock",
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_local_prepared_ocr_image", fake_local)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )
    monkeypatch.setattr(
        bridge,
        "runtime_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )

    async def run():
        task = asyncio.create_task(
            bridge.recognize_media_for_event(
                make_image_at_event(message_id=5002),
                route="direct",
            )
        )
        await asyncio.wait_for(local_started.wait(), timeout=1)
        await asyncio.wait_for(semantic_started.wait(), timeout=1)
        assert task.done() is False
        release_local.set()
        result = await task
        semantic = await result["_semantic_task"]
        return result, semantic

    result, semantic = asyncio.run(run())

    assert result["results"][0].text == "treatment-local"
    assert semantic[0].text == "treatment-semantic"
    assert semantic_calls == [0]
    direct_stat = next(
        item
        for item in stats
        if item["stat"] == "ocr_local_direct_result"
    )
    assert direct_stat["semantic_overlapped"] is True


def test_phase10_cancellation_cleans_started_semantic_task(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED = True
    local_started = asyncio.Event()
    semantic_started = asyncio.Event()
    semantic_cancelled = asyncio.Event()

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase10-cancel",
            content_type="image/png",
        )

    async def fake_local(prepared, **_kwargs):
        local_started.set()
        await asyncio.Event().wait()
        return media.MediaRecognition(
            index=prepared.ref.index,
            type=prepared.ref.type,
            status="ok",
            text="unreachable",
            provider=local_ocr.LOCAL_PROVIDER_NAME,
        )

    async def fake_semantic(fetched, _provider):
        semantic_started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            semantic_cancelled.set()
            raise
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="unreachable",
            provider="mock",
        )

    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_local_prepared_ocr_image", fake_local)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    async def run():
        task = asyncio.create_task(
            bridge.recognize_media_for_event(
                make_image_at_event(message_id=5003),
                route="direct",
            )
        )
        await asyncio.wait_for(local_started.wait(), timeout=1)
        await asyncio.wait_for(semantic_started.wait(), timeout=1)
        task.cancel()
        cancelled = False
        try:
            await task
        except asyncio.CancelledError:
            cancelled = True
        await asyncio.wait_for(semantic_cancelled.wait(), timeout=1)
        await asyncio.sleep(0)
        return cancelled

    assert asyncio.run(run()) is True
    assert bridge._ocr_inflight == {}
    assert bridge._ocr_content_inflight == {}


def test_phase9_background_local_updates_before_semantic_and_replaces(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    bridge.OCR_CONTEXT_RESULT_TTL_SECONDS = 45
    bridge._ocr_scheduler_runtime = None
    semantic_started = asyncio.Event()
    release_semantic = asyncio.Event()
    local_updated = asyncio.Event()
    semantic_calls = []
    stats = []

    class FastLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="LOCAL-EARLY-731",
                line_count=1,
                mean_confidence=0.92,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase9-prepared",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        semantic_started.set()
        await release_semantic.wait()
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="SEMANTIC-FINAL-842",
            description="final semantic description",
            provider="mock",
        )

    original_update = bridge.update_recent_message_media_context

    def tracked_update(group_id, identity, media_context, *, text_without_ocr):
        updated = original_update(
            group_id,
            identity,
            media_context,
            text_without_ocr=text_without_ocr,
        )
        if "LOCAL-EARLY-731" in media_context:
            local_updated.set()
        return updated

    bridge._ocr_local_runtime = FastLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )
    monkeypatch.setattr(
        bridge,
        "update_recent_message_media_context",
        tracked_update,
    )
    monkeypatch.setattr(
        bridge,
        "runtime_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )
    event = make_image_at_event(message_id=4901)
    base_text = "[图片]"
    identity = bridge.message_identity_from_event(event)
    bridge.remember_message(event, base_text)

    async def run():
        worker = asyncio.create_task(
            bridge.recognize_and_update_context_for_event(
                event,
                base_text=base_text,
                identity=identity,
                scheduled_at=bridge.runtime_now(),
            )
        )
        await asyncio.wait_for(semantic_started.wait(), timeout=1)
        await asyncio.wait_for(local_updated.wait(), timeout=1)
        before = bridge.recent_messages_for_group(975688631)[0]["text"]
        assert not worker.done()
        release_semantic.set()
        await worker
        after = bridge.recent_messages_for_group(975688631)[0]["text"]
        return before, after

    before, after = asyncio.run(run())

    assert semantic_calls == [0]
    assert "LOCAL-EARLY-731" in before
    assert "SEMANTIC-FINAL-842" not in before
    assert "SEMANTIC-FINAL-842" in after
    assert "LOCAL-EARLY-731" not in after
    assert after.count("图片1") == 1
    update = next(
        item
        for item in stats
        if item["stat"] == "ocr_local_context_update"
    )
    assert update["status"] == "updated"
    assert update["semantic_scheduled"] is True
    assert "group_id" not in update and "message_id" not in update


def test_phase9_background_local_runs_only_for_first_image(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    bridge.OCR_MAX_IMAGES_PER_MESSAGE = 2
    local_calls = []
    semantic_calls = []
    observations = []

    class CountingLocalRuntime:
        def recognize(self, content):
            local_calls.append(content)
            return local_ocr.LocalOCRResult(
                status="ok",
                text="FIRST-LOCAL-953",
                line_count=1,
                mean_confidence=0.91,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=f"phase9-{ref.index}".encode(),
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text=f"semantic-{fetched.ref.index}",
            provider="mock",
        )

    event = make_image_at_event(message_id=4902)
    event["message"].append({
        "type": "image",
        "data": {
            "file": "phase9-second.png",
            "url": "https://cdn.example.test/phase9-second.png",
        },
    })
    bridge._ocr_local_runtime = CountingLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            event,
            route="context",
            local_context_observer=lambda value, scheduled: observations.append(
                (value, scheduled)
            ),
        )
    )

    assert len(local_calls) == 1
    assert sorted(semantic_calls) == [0, 1]
    assert len(observations) == 1
    assert observations[0][0].text == "FIRST-LOCAL-953"
    assert observations[0][1] is True
    assert [item.text for item in result["results"]] == [
        "semantic-0",
        "semantic-1",
    ]


def test_phase9_background_without_early_context_consumer_makes_zero_local_calls(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    local_calls = []
    semantic_calls = []

    class UnexpectedLocalRuntime:
        def recognize(self, _content):
            local_calls.append(True)
            raise AssertionError("background local OCR must stay disabled")

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase9-disabled",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="semantic-only",
            provider="mock",
        )

    bridge._ocr_local_runtime = UnexpectedLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            make_image_at_event(message_id=4903),
            route="context",
        )
    )

    assert local_calls == []
    assert semantic_calls == [0]
    assert result["results"][0].text == "semantic-only"


def test_phase9_local_empty_and_callback_failure_keep_semantic(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    semantic_calls = []

    class EmptyLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="empty",
                error="no_text",
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase9-empty",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="semantic-survives",
            provider="mock",
        )

    bridge._ocr_local_runtime = EmptyLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            make_image_at_event(message_id=4906),
            route="context",
            local_context_observer=lambda *_args: (_ for _ in ()).throw(
                RuntimeError("private callback failure")
            ),
        )
    )

    assert semantic_calls == [0]
    assert result["results"][0].text == "semantic-survives"


def test_phase9_stale_local_result_keeps_semantic_call_and_skips_context(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    bridge.OCR_CONTEXT_QUEUE_TIMEOUT_SECONDS = 60
    bridge.OCR_CONTEXT_RESULT_TTL_SECONDS = 0.01
    bridge._ocr_scheduler_runtime = None
    semantic_calls = []
    stats = []

    class FastLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="STALE-LOCAL-064",
                line_count=1,
                mean_confidence=0.9,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase9-stale",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="stale-semantic",
            provider="mock",
        )

    bridge._ocr_local_runtime = FastLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )
    monkeypatch.setattr(
        bridge,
        "runtime_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )
    event = make_image_at_event(message_id=4904)
    base_text = "[图片]"
    bridge.remember_message(event, base_text)

    asyncio.run(
        bridge.recognize_and_update_context_for_event(
            event,
            base_text=base_text,
            identity=bridge.message_identity_from_event(event),
            scheduled_at=bridge.runtime_now() - 1,
        )
    )

    assert semantic_calls == [0]
    assert bridge.recent_messages_for_group(975688631)[0]["text"] == base_text
    local_update = next(
        item
        for item in stats
        if item["stat"] == "ocr_local_context_update"
    )
    assert local_update["status"] == "stale"


def _enable_background_semantic_skip_shadow(bridge):
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED = True
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW = (
        ocr_dispatch_shadow.OCRSemanticSkipShadowObserver(
            ocr_dispatch_shadow.OCRSemanticSkipShadowConfig(
                enabled=True,
                min_chars=40,
                min_lines=2,
                min_confidence=0.8,
                similarity_threshold=0.8,
            )
        )
    )


def test_phase13_background_shadow_observes_exact_control_without_changing_result(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    _enable_background_semantic_skip_shadow(bridge)
    bridge._ocr_scheduler_runtime = None
    semantic_calls = []
    observations = []
    stats = []
    forbidden_side_effects = []

    async def forbidden_send(*_args, **_kwargs):
        forbidden_side_effects.append("send")
        raise AssertionError("controlled OCR smoke must not send")

    def forbidden_persist(*_args, **_kwargs):
        forbidden_side_effects.append("persist")
        raise AssertionError("controlled OCR smoke must not persist")

    semantic_result = media.MediaRecognition(
        index=0,
        type="image",
        status="ok",
        text="BACKGROUND LOCAL TEXT LONG ENOUGH " * 3,
        provider="mock",
    )

    class LocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="BACKGROUND LOCAL TEXT LONG ENOUGH " * 3,
                line_count=3,
                mean_confidence=0.95,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase13-background",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return semantic_result

    bridge._ocr_local_runtime = LocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )
    monkeypatch.setattr(
        bridge,
        "runtime_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )
    monkeypatch.setattr(bridge, "send_group_msg", forbidden_send)
    monkeypatch.setattr(bridge, "save_context_cache", forbidden_persist)
    monkeypatch.setattr(
        bridge.CHAT_ARCHIVE_SERVICE,
        "archive_inbound",
        forbidden_persist,
    )
    monkeypatch.setattr(
        bridge.CHAT_ARCHIVE_SERVICE,
        "archive_outbound",
        forbidden_persist,
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            make_image_at_event(message_id=5101),
            route="context",
            local_context_observer=lambda value, scheduled: observations.append(
                (value, scheduled)
            ),
        )
    )
    summary = bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW.summary()

    assert semantic_calls == [0]
    assert result["results"] == [semantic_result]
    assert result["results"][0] is semantic_result
    assert len(observations) == 1
    assert summary["candidates"] == 1
    assert summary["completions"] == 1
    assert summary["decisions"]["eligible"] == 1
    assert summary["request_classes"]["background"] == 1
    assert summary["comparisons"]["exact"] == 1
    shadow_stats = [
        item
        for item in stats
        if item["stat"] == "ocr_background_semantic_skip_shadow"
    ]
    assert [item["status"] for item in shadow_stats] == ["candidate", "completed"]
    assert all("group_id" not in item and "message_id" not in item for item in shadow_stats)
    assert "BACKGROUND LOCAL TEXT" not in repr(summary)
    assert forbidden_side_effects == []


def test_phase13_background_shadow_rejects_multiple_images_and_keeps_all_semantic(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    bridge.OCR_MAX_IMAGES_PER_MESSAGE = 2
    _enable_background_semantic_skip_shadow(bridge)
    semantic_calls = []

    class LocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="BACKGROUND LOCAL TEXT LONG ENOUGH " * 3,
                line_count=3,
                mean_confidence=0.95,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=f"phase13-{ref.index}".encode(),
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text=f"semantic-{fetched.ref.index}",
            provider="mock",
        )

    event = make_image_at_event(message_id=5102)
    event["message"].append({
        "type": "image",
        "data": {
            "file": "phase13-second.png",
            "url": "https://cdn.example.test/phase13-second.png",
        },
    })
    bridge._ocr_local_runtime = LocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            event,
            route="context",
            local_context_observer=lambda *_args: None,
        )
    )
    summary = bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW.summary()

    assert sorted(semantic_calls) == [0, 1]
    assert [item.text for item in result["results"]] == ["semantic-0", "semantic-1"]
    assert summary["candidates"] == 1
    assert summary["completions"] == 1
    assert summary["decisions"]["keep_semantic"] == 1
    assert summary["reasons"]["multiple_images"] == 1
    assert summary["comparisons"]["not_eligible"] == 1


def test_phase13_background_shadow_no_text_keeps_semantic_and_is_ineligible(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    _enable_background_semantic_skip_shadow(bridge)
    semantic_calls = []

    class EmptyLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="empty",
                error="no_text",
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase13-no-text",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="semantic visual control survives",
            provider="mock",
        )

    bridge._ocr_local_runtime = EmptyLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            make_image_at_event(message_id=5104),
            route="context",
            local_context_observer=lambda *_args: None,
        )
    )
    summary = bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW.summary()

    assert semantic_calls == [0]
    assert result["results"][0].text == "semantic visual control survives"
    assert summary["candidates"] == 1
    assert summary["completions"] == 1
    assert summary["decisions"]["keep_semantic"] == 1
    assert summary["reasons"]["not_local"] == 1
    assert summary["comparisons"]["not_eligible"] == 1


def test_phase13_background_shadow_cache_hit_creates_no_candidate(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    _enable_background_semantic_skip_shadow(bridge)
    cached = media.MediaRecognition(
        index=0,
        type="image",
        status="ok",
        text="cached semantic",
        provider="mock",
    )
    monkeypatch.setattr(
        bridge,
        "cached_ocr_reference_result",
        lambda *_args, **_kwargs: cached,
    )
    monkeypatch.setattr(
        bridge,
        "fetch_and_prepare_ocr_media",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("cache hit must not fetch")
        ),
    )

    result = asyncio.run(
        bridge.recognize_background_first_media_progressive(
            media.MediaRef(index=0, type="image"),
            vision.MockVisionProvider(text="unused"),
            scheduled_at=bridge.runtime_now(),
            result_observer=lambda *_args: None,
            image_count=1,
        )
    )

    assert result is cached
    assert bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW.summary()["candidates"] == 0


def test_phase13_background_shadow_observer_failure_is_fail_open(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED = True
    semantic_calls = []

    class Aggregate:
        def record_error(self):
            return None

    class FailingShadow:
        config = type("Config", (), {"enabled": True})()
        aggregate = Aggregate()

        def background_candidate(self, **_kwargs):
            raise RuntimeError("PRIVATE LOCAL")

        def summary(self):
            return {"enabled": True, "content_hidden": True}

    class LocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="PRIVATE BACKGROUND LOCAL TEXT " * 3,
                line_count=3,
                mean_confidence=0.95,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase13-fail-open",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="semantic survives",
            provider="mock",
        )

    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW = FailingShadow()
    bridge._ocr_local_runtime = LocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            make_image_at_event(message_id=5103),
            route="context",
            local_context_observer=lambda *_args: None,
        )
    )

    assert semantic_calls == [0]
    assert result["results"][0].text == "semantic survives"


def _enable_background_confidence_shadow(bridge):
    _enable_background_semantic_skip_shadow(bridge)
    bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED = True
    bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW = (
        ocr_background_confidence_shadow.OCRBackgroundConfidenceShadowObserver(
            ocr_background_confidence_shadow.OCRBackgroundConfidenceShadowConfig(
                enabled=True,
                upstream_active=True,
                control_ready=True,
            )
        )
    )


def test_phase16_medium_confidence_shadow_preserves_local_then_semantic_control(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    _enable_background_confidence_shadow(bridge)
    bridge._ocr_scheduler_runtime = None
    semantic_started = asyncio.Event()
    release_semantic = asyncio.Event()
    local_updated = asyncio.Event()
    semantic_calls = []
    stats = []
    forbidden_side_effects = []
    local_text = "MEDIUM CONFIDENCE LOCAL TEXT " * 3

    async def forbidden_send(*_args, **_kwargs):
        forbidden_side_effects.append("send")
        raise AssertionError("Phase 16 smoke must not send")

    def forbidden_persist(*_args, **_kwargs):
        forbidden_side_effects.append("persist")
        raise AssertionError("Phase 16 smoke must not persist")
    semantic_result = media.MediaRecognition(
        index=0,
        type="image",
        status="ok",
        text=local_text,
        description="FINAL VISUAL DESCRIPTION",
        provider="mock",
    )

    class MediumLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text=local_text,
                line_count=3,
                mean_confidence=0.70,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase16-medium-confidence",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        semantic_started.set()
        await release_semantic.wait()
        return semantic_result

    original_update = bridge.update_recent_message_media_context

    def tracked_update(group_id, identity, media_context, *, text_without_ocr):
        updated = original_update(
            group_id,
            identity,
            media_context,
            text_without_ocr=text_without_ocr,
        )
        if local_text.strip() in media_context and "FINAL VISUAL DESCRIPTION" not in media_context:
            local_updated.set()
        return updated

    bridge._ocr_local_runtime = MediumLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )
    monkeypatch.setattr(bridge, "update_recent_message_media_context", tracked_update)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden_send)
    monkeypatch.setattr(bridge, "save_context_cache", forbidden_persist)
    monkeypatch.setattr(bridge.CHAT_ARCHIVE_SERVICE, "archive_inbound", forbidden_persist)
    monkeypatch.setattr(bridge.CHAT_ARCHIVE_SERVICE, "archive_outbound", forbidden_persist)
    monkeypatch.setattr(
        bridge,
        "runtime_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )
    event = make_image_at_event(message_id=5201)
    base_text = "[图片]"
    identity = bridge.message_identity_from_event(event)
    bridge.remember_message(event, base_text)

    async def run():
        worker = asyncio.create_task(
            bridge.recognize_and_update_context_for_event(
                event,
                base_text=base_text,
                identity=identity,
                scheduled_at=bridge.runtime_now(),
            )
        )
        await asyncio.wait_for(semantic_started.wait(), timeout=1)
        await asyncio.wait_for(local_updated.wait(), timeout=1)
        before = bridge.recent_messages_for_group(975688631)[0]["text"]
        assert not worker.done()
        release_semantic.set()
        await worker
        after = bridge.recent_messages_for_group(975688631)[0]["text"]
        return before, after

    before, after = asyncio.run(run())
    phase13 = bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW.summary()
    phase16 = bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW.summary()

    assert semantic_calls == [0]
    assert local_text.strip() in before
    assert "FINAL VISUAL DESCRIPTION" not in before
    assert "FINAL VISUAL DESCRIPTION" in after
    assert phase13["decisions"]["keep_semantic"] == 1
    assert phase13["reasons"]["local_low_confidence"] == 1
    assert phase16["eligibility_pairs"]["treatment_only"] == 1
    assert phase16["treatment_only_comparisons"]["exact"] == 1
    shadow_stats = [
        item for item in stats
        if item["stat"] == "ocr_background_confidence_shadow"
    ]
    assert [item["status"] for item in shadow_stats] == ["candidate", "completed"]
    assert all("group_id" not in item and "message_id" not in item for item in shadow_stats)
    assert local_text not in repr((phase16, shadow_stats))
    assert forbidden_side_effects == []


def test_phase16_control_drift_disables_treatment_before_observation(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED = True
    bridge.OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW = (
        ocr_dispatch_shadow.OCRSemanticSkipShadowObserver(
            ocr_dispatch_shadow.OCRSemanticSkipShadowConfig(
                enabled=True,
                min_chars=41,
                min_lines=2,
                min_confidence=0.80,
                similarity_threshold=0.80,
            )
        )
    )
    bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED = True
    bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW = (
        ocr_background_confidence_shadow.OCRBackgroundConfidenceShadowObserver(
            ocr_background_confidence_shadow.OCRBackgroundConfidenceShadowConfig(
                enabled=True,
                upstream_active=True,
                control_ready=True,
            )
        )
    )
    semantic_calls = []

    class MediumLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="CONTROL DRIFT LOCAL TEXT " * 3,
                line_count=3,
                mean_confidence=0.70,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase16-control-drift",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="semantic control survives",
            provider="mock",
        )

    bridge._ocr_local_runtime = MediumLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            make_image_at_event(message_id=5202),
            route="context",
            local_context_observer=lambda *_args: None,
        )
    )

    assert semantic_calls == [0]
    assert result["results"][0].text == "semantic control survives"
    assert bridge.ocr_background_confidence_shadow_control_ready() is False
    assert bridge.ocr_background_confidence_shadow_active() is False
    assert bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW.summary()["candidates"] == 0


def test_phase16_observer_failure_is_fail_open(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_CONTEXT_GROUP_IDS = {975688631}
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    _enable_background_semantic_skip_shadow(bridge)
    bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED = True
    semantic_calls = []
    stats = []
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )

    class FailingConfidenceShadow:
        config = type("Config", (), {"active": True})()

        def candidate(self, **_kwargs):
            raise RuntimeError("PRIVATE LOCAL TEXT")

        def record_error(self):
            return None

        def summary(self):
            raise RuntimeError("PRIVATE SUMMARY")

    class MediumLocalRuntime:
        def recognize(self, _content):
            return local_ocr.LocalOCRResult(
                status="ok",
                text="PRIVATE MEDIUM LOCAL TEXT " * 3,
                line_count=3,
                mean_confidence=0.70,
                initialized=True,
                prewarmed=True,
            )

    async def fake_fetch(ref, **_kwargs):
        return media_fetch.MediaFetchResult(
            ref=ref,
            status="ok",
            content=b"phase16-fail-open",
            content_type="image/png",
        )

    async def fake_semantic(fetched, _provider):
        semantic_calls.append(fetched.ref.index)
        return media.MediaRecognition(
            index=fetched.ref.index,
            type=fetched.ref.type,
            status="ok",
            text="semantic survives phase16 failure",
            provider="mock",
        )

    bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW = FailingConfidenceShadow()
    bridge._ocr_local_runtime = MediumLocalRuntime()
    monkeypatch.setattr(bridge.media_fetch, "fetch_onebot_image", fake_fetch)
    monkeypatch.setattr(bridge, "recognize_image_with_fallback", fake_semantic)
    monkeypatch.setattr(
        bridge,
        "build_ocr_provider",
        lambda: vision.MockVisionProvider(text="unused"),
    )

    result = asyncio.run(
        bridge.recognize_media_for_event(
            make_image_at_event(message_id=5203),
            route="context",
            local_context_observer=lambda *_args: None,
        )
    )

    assert semantic_calls == [0]
    assert result["results"][0].text == "semantic survives phase16 failure"
    summary = bridge.ocr_background_confidence_shadow_summary()
    assert summary["errors"] == 1
    error_stats = [
        item
        for item in stats
        if item["stat"] == "ocr_background_confidence_shadow"
        and item.get("status") == "error"
    ]
    assert len(error_stats) == 1
    assert error_stats[0]["error_stage"] == "candidate_owner"
    assert error_stats[0]["eligibility_pair"] == "unknown"
    assert "PRIVATE" not in repr((summary, error_stats))


def test_phase17_completion_owner_failure_emits_persistent_fixed_error(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    _enable_background_confidence_shadow(bridge)
    candidate = bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW.candidate(
        local_text="PRIVATE MEDIUM LOCAL TEXT " * 3,
        local_line_count=3,
        local_confidence=0.70,
        image_count=1,
        inclusion_source="local",
    )
    assert candidate is not None
    stats = []

    class FailingCompletionShadow:
        config = type("Config", (), {"active": True})()

        def __init__(self):
            self.errors = 0

        def complete(self, *_args, **_kwargs):
            raise RuntimeError("PRIVATE COMPLETION")

        def record_error(self):
            self.errors += 1

        def error_count(self):
            return self.errors

    failing = FailingCompletionShadow()
    bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW = failing
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )

    bridge.complete_ocr_background_confidence_shadow(
        candidate,
        semantic_status="ok",
        results=[
            media.MediaRecognition(
                index=0,
                type="image",
                status="ok",
                text="PRIVATE SEMANTIC CONTROL",
                provider="mock",
            )
        ],
        duration_ms=4200,
    )

    assert failing.errors == 1
    assert stats == [
        {
            "stat": "ocr_background_confidence_shadow",
            "status": "error",
            "eligibility_pair": "treatment_only",
            "control_reason": "local_low_confidence",
            "treatment_reason": "eligible",
            "local_char_bucket": "41-120",
            "local_line_bucket": "2-4",
            "local_confidence_bucket": "medium",
            "semantic_status": "error",
            "comparison": "semantic_error",
            "description_present": False,
            "duration_ms": 4200,
            "error_stage": "completion_owner",
        }
    ]
    assert "PRIVATE" not in repr(stats)


def test_phase16_stat_failure_is_bounded_and_cannot_escape_completion(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_TRIGGER_MODE = "direct_and_context"
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_LOCAL_CONTEXT_ENABLED = True
    _enable_background_confidence_shadow(bridge)
    candidate = bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW.candidate(
        local_text="PRIVATE MEDIUM LOCAL TEXT " * 3,
        local_line_count=3,
        local_confidence=0.70,
        image_count=1,
        inclusion_source="local",
    )
    assert candidate is not None
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("PRIVATE STAT")),
    )

    bridge.complete_ocr_background_confidence_shadow(
        candidate,
        semantic_status="ok",
        results=[
            media.MediaRecognition(
                index=0,
                type="image",
                status="ok",
                text="PRIVATE MEDIUM LOCAL TEXT " * 3,
                provider="mock",
            )
        ],
        duration_ms=100,
    )

    summary = bridge.OCR_BACKGROUND_CONFIDENCE_SHADOW.summary()
    assert summary["completions"] == 1
    assert summary["errors"] == 1
    assert "PRIVATE" not in repr(summary)


def test_context_media_update_skips_exact_duplicate_and_second_persistence(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.CONTEXT_PERSIST_ENABLED = True
    saves = []
    monkeypatch.setattr(bridge, "save_context_cache", lambda: saves.append(True))
    event = make_image_at_event(message_id=4905)
    base_text = "[图片]"
    identity = bridge.message_identity_from_event(event)
    bridge.remember_message(event, base_text)
    saves.clear()
    media_context = "- 图片1：文字：DEDUP-175"

    first = bridge.update_recent_message_media_context(
        975688631,
        identity,
        media_context,
        text_without_ocr=base_text,
    )
    second = bridge.update_recent_message_media_context(
        975688631,
        identity,
        media_context,
        text_without_ocr=base_text,
    )

    assert first is True
    assert second is False
    assert saves == [True]
    assert (
        bridge.recent_messages_for_group(975688631)[0]["text"].count("图片1")
        == 1
    )


def test_direct_local_inclusion_shadow_active_requires_exact_control_prerequisites():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED = True
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_INCLUDE_IN_PROMPT = True
    bridge.OCR_DIRECT_PROMPT_WAIT_MS = 1200

    assert bridge.ocr_direct_local_inclusion_shadow_active() is True
    assert bridge.ocr_direct_local_inclusion_shadow_summary() == {
        "configured": True,
        "active": True,
        "control_wait_ms": 1200,
        "projected_wait_ms": 1600,
        "additional_wait_ms": 400,
        "production_wait_ms": 1200,
        "production_wait_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "runtime_candidate_state_retained": False,
        "persistent_sanitized_lifecycle_stats": True,
    }

    bridge.OCR_LOCAL_ENABLED = False
    assert bridge.ocr_direct_local_inclusion_shadow_active() is False
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_INCLUDE_IN_PROMPT = False
    assert bridge.ocr_direct_local_inclusion_shadow_active() is False
    bridge.OCR_INCLUDE_IN_PROMPT = True
    bridge.OCR_DIRECT_PROMPT_WAIT_MS = 1199
    assert bridge.ocr_direct_local_inclusion_shadow_active() is False


def test_direct_local_inclusion_shadow_completed_control_keeps_exact_wait_result(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED = True
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_DIRECT_PROMPT_WAIT_MS = 1200
    observed = []
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: observed.append((stat, fields)),
    )

    async def run():
        task = asyncio.create_task(
            asyncio.sleep(
                0,
                result={
                    "media_context": "【图片1】可见文字：本地结果",
                    "inclusion_source": "local",
                },
            )
        )
        return await bridge.wait_direct_ocr_task(
            {"ocr_task": task, "event": {}},
            wait_ms=1200,
        )

    result = asyncio.run(run())
    shadow = [
        fields
        for stat, fields in observed
        if stat == "ocr_direct_local_inclusion_shadow"
    ]

    assert result["media_context"] == "【图片1】可见文字：本地结果"
    assert result["included"] is True
    assert result["status"] == "completed"
    assert [item["stage"] for item in shadow] == ["candidate", "prompt_outcome"]
    assert shadow[1]["inclusion_source"] == "local"
    assert shadow[1]["control_captured"] is True
    assert shadow[1]["projected_captured"] is True


def test_direct_local_inclusion_shadow_timeout_observes_same_task_late_without_wait_change(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED = True
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_DIRECT_PROMPT_WAIT_MS = 1200
    observed = []
    elapsed = iter((1200, 1400))

    async def immediate_timeout(_awaitable, *, timeout):
        assert timeout == 1.2
        raise asyncio.TimeoutError

    monkeypatch.setattr(bridge.asyncio, "wait_for", immediate_timeout)
    monkeypatch.setattr(bridge, "runtime_elapsed_ms", lambda _start: next(elapsed))
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: observed.append((stat, fields)),
    )

    async def run():
        release = asyncio.Event()

        async def work():
            await release.wait()
            return {
                "media_context": "【图片1】可见文字：稍晚本地结果",
                "inclusion_source": "semantic_cache",
            }

        task = asyncio.create_task(work())
        result = await bridge.wait_direct_ocr_task(
            {"ocr_task": task, "event": {}},
            wait_ms=1200,
        )
        assert task.done() is False
        release.set()
        await task
        await asyncio.sleep(0)
        return result

    result = asyncio.run(run())
    shadow = [
        fields
        for stat, fields in observed
        if stat == "ocr_direct_local_inclusion_shadow"
    ]

    assert result == {
        "media_context": "（当前消息没有图片识别结果）",
        "included": False,
        "status": "timeout",
        "wait_ms": 1200,
    }
    assert [item["stage"] for item in shadow] == [
        "candidate", "prompt_outcome", "late_completion",
    ]
    assert shadow[1]["status"] == "timeout"
    assert shadow[2]["inclusion_source"] == "semantic_cache"
    assert shadow[2]["projected_captured"] is True
    assert shadow[2]["duration_ms"] == 1400
    assert shadow[2]["additional_wait_ms"] == 200


def test_direct_local_inclusion_shadow_observer_failure_is_fail_open(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED = True
    bridge.OCR_LOCAL_ENABLED = True
    bridge.OCR_DIRECT_PROMPT_WAIT_MS = 1200

    def failing_observer(stat, **_fields):
        if stat == "ocr_direct_local_inclusion_shadow":
            raise RuntimeError("PRIVATE OBSERVER FAILURE")

    monkeypatch.setattr(bridge, "emit_perf_stat", failing_observer)

    async def run():
        task = asyncio.create_task(
            asyncio.sleep(
                0,
                result={
                    "media_context": "【图片1】可见文字：仍然返回",
                    "inclusion_source": "local",
                },
            )
        )
        return await bridge.wait_direct_ocr_task(
            {"ocr_task": task, "event": {}},
            wait_ms=1200,
        )

    result = asyncio.run(run())

    assert result["media_context"] == "【图片1】可见文字：仍然返回"
    assert result["included"] is True
    assert result["status"] == "completed"


def test_direct_local_inclusion_shadow_disabled_or_control_drift_emits_nothing(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.OCR_LOCAL_ENABLED = True
    observed = []
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: observed.append((stat, fields)),
    )

    async def run_once():
        task = asyncio.create_task(
            asyncio.sleep(
                0,
                result={
                    "media_context": "【图片1】可见文字：控制",
                    "inclusion_source": "local",
                },
            )
        )
        return await bridge.wait_direct_ocr_task(
            {"ocr_task": task, "event": {}},
            wait_ms=1200,
        )

    bridge.OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED = False
    first = asyncio.run(run_once())
    bridge.OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED = True
    bridge.OCR_DIRECT_PROMPT_WAIT_MS = 1600
    second = asyncio.run(run_once())

    assert first["media_context"] == second["media_context"]
    assert not any(
        stat == "ocr_direct_local_inclusion_shadow"
        for stat, _fields in observed
    )


def test_direct_local_inclusion_shadow_late_cancel_and_error_are_fixed(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    observed = []
    elapsed = iter((1500, 1700))
    monkeypatch.setattr(bridge, "runtime_elapsed_ms", lambda _start: next(elapsed))
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: observed.append((stat, fields)),
    )

    async def run():
        cancelled = asyncio.create_task(asyncio.sleep(10))
        cancelled.cancel()
        await asyncio.gather(cancelled, return_exceptions=True)
        bridge.complete_ocr_direct_local_inclusion_shadow_late(
            cancelled,
            wait_start=0.0,
        )

        async def fail():
            raise RuntimeError("PRIVATE TASK ERROR")

        failed = asyncio.create_task(fail())
        await asyncio.gather(failed, return_exceptions=True)
        bridge.complete_ocr_direct_local_inclusion_shadow_late(
            failed,
            wait_start=0.0,
        )

    asyncio.run(run())
    shadow = [
        fields
        for stat, fields in observed
        if stat == "ocr_direct_local_inclusion_shadow"
    ]

    assert shadow == [
        {
            "stage": "late_completion",
            "status": "cancelled",
            "inclusion_source": "none",
            "control_captured": False,
            "projected_captured": False,
            "duration_ms": 1500,
            "additional_wait_ms": 300,
            "error_stage": "unknown",
        },
        {
            "stage": "error",
            "status": "error",
            "inclusion_source": "unknown",
            "control_captured": False,
            "projected_captured": False,
            "duration_ms": 1700,
            "additional_wait_ms": 500,
            "error_stage": "late_owner",
        },
    ]
    assert "PRIVATE" not in repr(shadow)
