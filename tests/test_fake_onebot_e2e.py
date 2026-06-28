import asyncio
import importlib.util
from pathlib import Path

import pytest

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


class FakeOneBotServer:
    def __init__(self, *, response=None):
        self.response = response or {"status": "ok", "retcode": 0}
        self.requests = []

    async def send_group_msg(self, group_id, message, *, onebot_http_url, access_token="", transport=None):
        self.requests.append(
            {
                "path": "/send_group_msg",
                "group_id": group_id,
                "message": message,
                "onebot_http_url": onebot_http_url,
                "access_token": access_token,
                "transport": transport,
            }
        )
        return dict(self.response)


class FakeImageProvider:
    name = "fake-image"


def load_bridge_module(name="bridge_under_test_fake_onebot_e2e"):
    spec = importlib.util.spec_from_file_location(name, BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_asgi_client(bridge):
    import httpx

    transport = httpx.ASGITransport(app=bridge.app)
    return httpx.AsyncClient(transport=transport, base_url="http://testserver")


def configure_bridge_for_e2e(bridge, *, group_ids=(123456,), bot_qq="999"):
    primary_group = group_ids[0]
    bridge.BRIDGE_INBOUND_TOKEN = ""
    bridge.TARGET_GROUP_ID = primary_group
    bridge.ALLOWED_GROUP_IDS = set(group_ids)
    bridge.BOT_QQ = bot_qq
    bridge.ONEBOT_HTTP_URL = "https://onebot.example.test"
    bridge.ONEBOT_ACCESS_TOKEN = "fake-token"
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.USER_COOLDOWN_SECONDS = 0.0
    bridge.MAX_PENDING_DIRECT_REPLIES = 50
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


def make_group_event(*, text="大家好", group_id=123456, user_id=456, self_id=999, message_id=10001, message=None):
    if message is None:
        message = [{"type": "text", "data": {"text": text}}]
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": self_id,
        "message_id": message_id,
        "sender": {"nickname": f"User{user_id}"},
        "message": message,
    }


def make_at_event(*, text="问题：你好", group_id=123456, user_id=456, self_id=999, message_id=10001, extra_segments=None):
    message = [
        {"type": "at", "data": {"qq": str(self_id)}},
        {"type": "text", "data": {"text": f" {text}"}},
    ]
    if extra_segments:
        message.extend(extra_segments)
    return make_group_event(group_id=group_id, user_id=user_id, self_id=self_id, message_id=message_id, message=message)


async def post_onebot_and_wait(bridge, event):
    async with make_asgi_client(bridge) as client:
        response = await client.post("/onebot", json=event)
    group_id = event.get("group_id")
    if group_id is not None:
        await bridge.wait_reply_worker(int(group_id))
    return response


def test_fake_onebot_direct_e2e_posts_send_group_msg(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_fake_onebot_direct")
    configure_bridge_for_e2e(bridge)
    fake_onebot = FakeOneBotServer()
    prompts = []

    def fake_run_hermes_raw(prompt, group_id=None, use_group_session=True, purpose="unknown"):
        prompts.append({"prompt": prompt, "group_id": group_id, "purpose": purpose})
        return "你好呀"

    monkeypatch.setattr(bridge, "run_hermes_raw", fake_run_hermes_raw)
    monkeypatch.setattr(bridge.outbound, "send_group_msg", fake_onebot.send_group_msg)

    response = asyncio.run(post_onebot_and_wait(bridge, make_at_event()))

    assert response.status_code == 200
    assert response.json()["queued"] is True
    assert len(prompts) == 1
    assert prompts[0]["group_id"] == 123456
    assert fake_onebot.requests == [
        {
            "path": "/send_group_msg",
            "group_id": 123456,
            "message": "[CQ:reply,id=10001]你好呀",
            "onebot_http_url": "https://onebot.example.test",
            "access_token": "fake-token",
            "transport": None,
        }
    ]


def test_fake_onebot_ordinary_message_e2e_records_context_without_reply(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_fake_onebot_ordinary")
    configure_bridge_for_e2e(bridge)
    fake_onebot = FakeOneBotServer()
    monkeypatch.setattr(bridge.outbound, "send_group_msg", fake_onebot.send_group_msg)

    response = asyncio.run(post_onebot_and_wait(bridge, make_group_event(text="大家好", message_id=10002)))

    assert response.status_code == 200
    assert response.json()["ignored"] in {"not_at_me", "proactive_skipped"}
    assert fake_onebot.requests == []
    remembered = bridge._recent_messages_by_group[123456]
    assert remembered[-1]["text"] == "大家好"


def test_fake_onebot_context_command_e2e_sends_immediate_reply(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_fake_onebot_command")
    configure_bridge_for_e2e(bridge)
    fake_onebot = FakeOneBotServer()
    monkeypatch.setattr(bridge.outbound, "send_group_msg", fake_onebot.send_group_msg)

    async def run():
        await post_onebot_and_wait(bridge, make_group_event(text="前情 A", user_id=111, message_id=10003))
        return await post_onebot_and_wait(bridge, make_group_event(text="/context", user_id=222, message_id=10004))

    response = asyncio.run(run())

    assert response.status_code == 200
    assert response.json() == {"ok": True, "replied": True, "trigger": "context_command"}
    assert len(fake_onebot.requests) == 1
    assert fake_onebot.requests[0]["group_id"] == 123456
    assert fake_onebot.requests[0]["message"].startswith("我现在记住的前情：")
    assert "前情 A" in fake_onebot.requests[0]["message"]


def test_fake_onebot_image_direct_e2e_includes_mock_ocr_in_prompt(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_fake_onebot_image")
    configure_bridge_for_e2e(bridge)
    bridge.OCR_ENABLED = True
    bridge.OCR_TRIGGER_MODE = "direct_only"
    bridge.OCR_INCLUDE_IN_PROMPT = True
    bridge.OCR_DIRECT_PROMPT_WAIT_MS = 1000
    fake_onebot = FakeOneBotServer()
    prompts = []

    async def fake_recognize_media_for_event(event, *, route, include_failures=True):
        return {
            "refs": [],
            "results": [],
            "media_context": "- 图片1：文字：健康饮食提示",
        }

    def fake_run_hermes_raw(prompt, group_id=None, use_group_session=True, purpose="unknown"):
        prompts.append(prompt)
        return "图里写了健康饮食提示"

    monkeypatch.setattr(bridge, "recognize_media_for_event", fake_recognize_media_for_event)
    monkeypatch.setattr(bridge, "run_hermes_raw", fake_run_hermes_raw)
    monkeypatch.setattr(bridge.outbound, "send_group_msg", fake_onebot.send_group_msg)

    event = make_at_event(
        text="图里写了什么？",
        message_id=10005,
        extra_segments=[{"type": "image", "data": {"file": "fixture-image", "url": "https://images.example.test/fixture.png"}}],
    )
    response = asyncio.run(post_onebot_and_wait(bridge, event))

    assert response.status_code == 200
    assert response.json()["queued"] is True
    assert len(prompts) == 1
    assert "健康饮食提示" in prompts[0]
    assert fake_onebot.requests[0]["message"] == "[CQ:reply,id=10005]图里写了健康饮食提示"


def test_fake_onebot_send_failure_e2e_records_failure_stats(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_fake_onebot_send_failure")
    configure_bridge_for_e2e(bridge)
    fake_onebot = FakeOneBotServer(response={"status": "failed", "retcode": 1400, "error": "fake_send_failed"})
    stats = []

    monkeypatch.setattr(bridge, "run_hermes_raw", lambda *args, **kwargs: "发不出去的回复")
    monkeypatch.setattr(bridge.outbound, "send_group_msg", fake_onebot.send_group_msg)
    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))

    response = asyncio.run(post_onebot_and_wait(bridge, make_at_event(message_id=10006)))

    assert response.status_code == 200
    assert response.json()["queued"] is True
    assert fake_onebot.requests[0]["message"] == "[CQ:reply,id=10006]发不出去的回复"
    assert any(item["stat"] == "send_group_msg" and item.get("ok") is False for item in stats)
    assert bridge._runtime_counters["send_errors"] >= 1
    assert bridge._runtime_counters["direct_send_errors"] >= 1


def test_fake_onebot_multi_group_e2e_keeps_queues_and_context_isolated(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_fake_onebot_multi_group")
    configure_bridge_for_e2e(bridge, group_ids=(123456, 654321))
    fake_onebot = FakeOneBotServer()
    prompts = []

    def fake_run_hermes_raw(prompt, group_id=None, use_group_session=True, purpose="unknown"):
        prompts.append({"prompt": prompt, "group_id": group_id})
        return f"group-{group_id}-reply"

    monkeypatch.setattr(bridge, "run_hermes_raw", fake_run_hermes_raw)
    monkeypatch.setattr(bridge.outbound, "send_group_msg", fake_onebot.send_group_msg)

    async def run():
        async with make_asgi_client(bridge) as client:
            responses = await asyncio.gather(
                client.post("/onebot", json=make_at_event(text="A 群问题", group_id=123456, user_id=101, message_id=11001)),
                client.post("/onebot", json=make_at_event(text="B 群问题", group_id=654321, user_id=202, message_id=22001)),
            )
        await bridge.wait_reply_worker(123456)
        await bridge.wait_reply_worker(654321)
        return responses

    responses = asyncio.run(run())

    assert [response.status_code for response in responses] == [200, 200]
    assert {request["group_id"] for request in fake_onebot.requests} == {123456, 654321}
    assert {prompt["group_id"] for prompt in prompts} == {123456, 654321}
    messages_by_group = {request["group_id"]: request["message"] for request in fake_onebot.requests}
    assert messages_by_group[123456] == "[CQ:reply,id=11001]group-123456-reply"
    assert messages_by_group[654321] == "[CQ:reply,id=22001]group-654321-reply"
    assert any(item["text"] == "A 群问题" for item in bridge._recent_messages_by_group[123456])
    assert any(item["text"] == "B 群问题" for item in bridge._recent_messages_by_group[654321])
    assert not any(item["text"] == "B 群问题" for item in bridge._recent_messages_by_group[123456])
    assert not any(item["text"] == "A 群问题" for item in bridge._recent_messages_by_group[654321])


@pytest.mark.parametrize(
    "event",
    [
        make_group_event(text="普通消息参数化", message_id=30001),
        make_at_event(text="参数化 direct", message_id=30002),
    ],
)
def test_fake_onebot_e2e_events_never_call_real_network(monkeypatch, event):
    bridge = load_bridge_module(f"bridge_under_test_fake_onebot_no_real_network_{event['message_id']}")
    configure_bridge_for_e2e(bridge)
    fake_onebot = FakeOneBotServer()
    monkeypatch.setattr(bridge, "run_hermes_raw", lambda *args, **kwargs: "mock reply")
    monkeypatch.setattr(bridge.outbound, "send_group_msg", fake_onebot.send_group_msg)

    response = asyncio.run(post_onebot_and_wait(bridge, event))

    assert response.status_code == 200
    assert all(request["onebot_http_url"] == "https://onebot.example.test" for request in fake_onebot.requests)
