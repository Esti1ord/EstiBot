import asyncio
import importlib.util
from pathlib import Path

import httpx

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module(name="bridge_under_test_http_smoke"):
    spec = importlib.util.spec_from_file_location(name, BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_asgi_client(bridge):
    transport = httpx.ASGITransport(app=bridge.app)
    return httpx.AsyncClient(transport=transport, base_url="http://testserver")


def make_at_event(text="问题：你好", group_id=123456, user_id=456, self_id=999, message_id=10001):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": self_id,
        "message_id": message_id,
        "sender": {"nickname": "Alice"},
        "message": [
            {"type": "at", "data": {"qq": str(self_id)}},
            {"type": "text", "data": {"text": f" {text}"}},
        ],
    }


def configure_bridge_for_http_smoke(bridge, group_id=123456, bot_qq="999"):
    bridge.BRIDGE_INBOUND_TOKEN = ""
    bridge.TARGET_GROUP_ID = group_id
    bridge.ALLOWED_GROUP_IDS = {group_id}
    bridge.BOT_QQ = bot_qq
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.USER_COOLDOWN_SECONDS = 0.0
    bridge.MAX_PENDING_DIRECT_REPLIES = 20
    bridge.DIRECT_COALESCE_WINDOW_MS = 0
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
    if hasattr(bridge, "_last_reply_at"):
        bridge._last_reply_at = 0.0


def test_bridge_imports_without_starting_background_workers_or_http_client():
    bridge = load_bridge_module("bridge_under_test_http_import_smoke")

    assert hasattr(bridge, "app")
    assert bridge._reply_workers_by_group == {}
    assert bridge._text_http_client is None


def test_health_http_smoke_public_and_detailed_with_auth():
    bridge = load_bridge_module("bridge_under_test_http_health")
    configure_bridge_for_http_smoke(bridge)
    bridge.BRIDGE_INBOUND_TOKEN = "secret"

    async def run():
        async with make_asgi_client(bridge) as client:
            public = await client.get("/health")
            detailed = await client.get("/health", headers={"Authorization": "Bearer secret"})
        return public, detailed

    public, detailed = asyncio.run(run())

    assert public.status_code == 200
    assert public.json() == {"ok": True}
    assert detailed.status_code == 200
    assert detailed.json()["ok"] is True
    assert detailed.json()["target_group_id"] == 123456
    assert "allowed_group_ids" not in detailed.json()
    assert "onebot_http_url" not in detailed.json()


def test_metrics_http_smoke_returns_prometheus_text_without_group_id():
    bridge = load_bridge_module("bridge_under_test_http_metrics")
    configure_bridge_for_http_smoke(bridge)
    bridge.metrics.reset()
    bridge.metrics.configure(enabled=True, include_group_id_label=False)
    bridge.PROMETHEUS_ENABLED = True
    bridge.runtime_route_decision("direct", group_id=123456, queued=True)

    async def run():
        async with make_asgi_client(bridge) as client:
            return await client.get("/metrics")

    response = asyncio.run(run())

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "qq_hermes_messages_total" in response.text
    assert "group_id" not in response.text


def test_test_endpoint_http_smoke_uses_mock_model(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_http_test_endpoint")
    configure_bridge_for_http_smoke(bridge)
    prompts = []

    def fake_run_hermes(prompt):
        prompts.append(prompt)
        return "ok reply"

    monkeypatch.setattr(bridge, "run_hermes", fake_run_hermes)

    async def run():
        async with make_asgi_client(bridge) as client:
            return await client.post("/test", json={"text": "hi", "group_id": 123456})

    response = asyncio.run(run())

    assert response.status_code == 200
    assert response.json() == {"ok": True, "reply": "ok reply"}
    assert len(prompts) == 1


def test_onebot_direct_http_smoke_mocks_model_and_onebot_send(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_http_onebot_direct")
    configure_bridge_for_http_smoke(bridge)
    prompts = []
    sent = []
    stats = []

    def fake_run_hermes_raw(prompt, group_id=None, use_group_session=True, purpose="unknown"):
        prompts.append({"prompt": prompt, "group_id": group_id, "purpose": purpose})
        return "你好呀"

    async def fake_send_group_msg(group_id, message):
        sent.append({"group_id": group_id, "message": message})
        return {"status": "ok", "retcode": 0}

    monkeypatch.setattr(bridge, "run_hermes_raw", fake_run_hermes_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send_group_msg)
    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))

    async def run():
        async with make_asgi_client(bridge) as client:
            response = await client.post("/onebot", json=make_at_event())
        await bridge.wait_reply_worker(123456)
        return response

    response = asyncio.run(run())

    assert response.status_code == 200
    assert response.json()["queued"] is True
    assert len(prompts) == 1
    assert prompts[0]["group_id"] == 123456
    assert sent == [{"group_id": 123456, "message": "[CQ:reply,id=10001]你好呀"}]
    assert any(item["stat"] == "direct_reply_result" and item.get("group_id") == 123456 for item in stats)


def test_inbound_token_http_auth_rejects_missing_and_wrong_token(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_http_auth_rejects")
    configure_bridge_for_http_smoke(bridge)
    bridge.BRIDGE_INBOUND_TOKEN = "secret"

    async def fail_if_called(*args, **kwargs):
        raise AssertionError("external send should not be called")

    monkeypatch.setattr(bridge, "send_group_msg", fail_if_called)

    async def run():
        async with make_asgi_client(bridge) as client:
            missing = await client.post("/onebot", json=make_at_event())
            wrong = await client.post("/onebot", json=make_at_event(), headers={"X-Bridge-Token": "wrong"})
        return missing, wrong

    missing, wrong = asyncio.run(run())

    assert missing.status_code == 401
    assert wrong.status_code == 401


def test_inbound_token_http_auth_accepts_bearer_and_bridge_token(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_http_auth_accepts")
    configure_bridge_for_http_smoke(bridge)
    bridge.BRIDGE_INBOUND_TOKEN = "secret"
    monkeypatch.setattr(bridge, "run_hermes", lambda prompt: "ok reply")

    async def run():
        async with make_asgi_client(bridge) as client:
            bearer = await client.post("/onebot", json={"post_type": "notice"}, headers={"Authorization": "Bearer secret"})
            bridge_token = await client.post("/test", json={"text": "hi"}, headers={"X-Bridge-Token": "secret"})
        return bearer, bridge_token

    bearer, bridge_token = asyncio.run(run())

    assert bearer.status_code == 200
    assert bearer.json() == {"ok": True, "ignored": "not_group_message"}
    assert bridge_token.status_code == 200
    assert bridge_token.json() == {"ok": True, "reply": "ok reply"}
