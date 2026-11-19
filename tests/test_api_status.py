import asyncio
import importlib.util
import json
from pathlib import Path
import sqlite3

import httpx
import pytest
from fastapi import HTTPException

from qq_hermes_bridge import admin_view, model_client, model_usage, native_chat, openai_compat

BASE = "https://relay.example/v1"
MODEL = "invented-model"
GOOD = {"choices": [{"message": {"role": "assistant", "content": "invented answer"}}]}


@pytest.fixture(autouse=True)
def ledger(tmp_path):
    path = tmp_path / "usage.sqlite3"
    model_usage.configure(path)
    yield path
    model_usage.configure(None)


def routes(**changes):
    return [{"role": "primary", "label": "文字主模型", "source": "测试 API", "model": MODEL,
             "enabled": True, "ready": True, "route_hash": model_usage.route_hash(BASE, MODEL), **changes}]


def snapshot(now=1000, config=None):
    config = routes() if config is None else config
    observations = model_usage.route_observations([r["route_hash"] for r in config], now=now)
    return admin_view.build_api_status(config, observations)


def record(monkeypatch, at, payload=GOOD, **kwargs):
    monkeypatch.setattr(model_usage.time, "time", lambda: at)
    return model_usage.record(payload, base_url=BASE, model=MODEL, **kwargs)


def test_fresh_success_failure_recovery_and_window_deduplication(monkeypatch):
    record(monkeypatch, 900, duration_ms=100, http_status=200)
    assert snapshot()["routes"][0]["status"] == "available"
    record(monkeypatch, 950, None, outcome="http_error", http_status=429, duration_ms=900)
    failed = snapshot()["routes"][0]
    assert failed["status"] == "unavailable"
    assert failed["last_http_status"] == 429
    assert failed["consecutive_failures"] == 1
    assert failed["last_success_at"] == 900
    assert failed["success_rate"] == .5
    record(monkeypatch, 975, duration_ms=200, http_status=200)
    duplicate = routes() + [{**routes()[0], "role": "direct", "label": "直接回答"}]
    result = snapshot(config=duplicate)
    assert result["summary"]["calls"] == 3  # Same API used for two roles is counted once.
    assert result["summary"]["success_rate"] == pytest.approx(2 / 3)
    assert result["summary"]["average_duration_ms"] == 400
    current = result["routes"][0]
    assert current["status"] == "available" and current["consecutive_failures"] == 0
    assert current["p95_duration_ms"] == 900
    assert current["last_failure_at"] == 950
    assert "route_hash" not in json.dumps(result)


def test_unknown_stale_disabled_missing_config_and_cancelled(monkeypatch):
    assert snapshot()["routes"][0]["status"] == "unknown"
    record(monkeypatch, 600, duration_ms=10)
    assert snapshot()["routes"][0]["status"] == "stale"
    assert snapshot(config=routes(enabled=False))["routes"][0]["status"] == "disabled"
    assert snapshot(config=routes(ready=False))["routes"][0]["status"] == "not_configured"
    assert snapshot(now=1600)["routes"][0]["calls"] == 0
    record(monkeypatch, 999, None, outcome="cancelled")
    current = snapshot()["routes"][0]
    assert current["status"] == "unknown" and current["failures"] == 0


@pytest.mark.parametrize('outcome,expected', [('ok', 'available'), ('http_error', 'unavailable'), ('cancelled', 'cancelled')])
def test_latest_call_survives_age_and_reopen_without_changing_recent_mode(monkeypatch, ledger, outcome, expected):
    record(monkeypatch, 100, duration_ms=120, http_status=200)
    record(monkeypatch, 200, GOOD if outcome == 'ok' else None,
           outcome=outcome, duration_ms=250, http_status=503 if outcome == 'http_error' else 200)
    # A newer success from another route must not replace this route's result.
    model_usage.record(GOOD, base_url=BASE, model='different-model', duration_ms=10)
    model_usage.configure(None)
    model_usage.configure(ledger)
    observations = model_usage.route_observations([routes()[0]['route_hash']], now=100000, latest_only=True)
    row = admin_view.build_api_status(routes(), observations)['routes'][0]
    assert row['status'] == expected and row['last_at'] == 200
    assert row['last_duration_ms'] == 250 and row['calls'] == 1
    assert snapshot(now=100000)['routes'][0]['status'] == 'unknown'


def test_latest_mode_uses_requested_alias_and_row_order_for_same_timestamp(monkeypatch):
    record(monkeypatch, 100, None, outcome='timeout')
    record(monkeypatch, 100, {**GOOD, 'model': 'served-alias'}, duration_ms=90)
    observations = model_usage.route_observations([routes()[0]['route_hash']], now=100000, latest_only=True)
    row = admin_view.build_api_status(routes(), observations)['routes'][0]
    assert row['status'] == 'available' and row['last_duration_ms'] == 90


@pytest.mark.parametrize("data,expected", [
    ({"choices": [{"message": {"content": "  ", "reasoning_content": "private thought"}}]}, "empty_response"),
    ({"error": {"message": "secret response"}}, "invalid_response"),
])
def test_http_200_without_usable_answer_is_failed(monkeypatch, data, expected):
    record(monkeypatch, 999, data, http_status=200)
    row = snapshot()["routes"][0]
    assert row["status"] == "unavailable" and row["failures"] == 1
    assert row["last_reason"] == expected


def test_tools_are_success_and_private_content_is_not_persisted(monkeypatch, ledger):
    data = {"model": "served-model", "choices": [{"message": {"content": None, "tool_calls": [
        {"id": "call_invented", "type": "function", "function": {"name": "finish_turn", "arguments": "private arguments"}}]}}]}
    record(monkeypatch, 999, data, http_status=200, duration_ms=150,
           response_classifier=native_chat.response_state)
    assert snapshot()["routes"][0]["status"] == "available"  # Match requested model, not served alias.
    raw = ledger.read_bytes()
    for text in ["private arguments", "served-model", "relay.example", MODEL, "finish_turn"]:
        assert text.encode() not in raw


def test_persistence_old_records_and_unavailable_ledger(monkeypatch, ledger):
    fields = record(monkeypatch, 999, duration_ms=100)
    model_usage.configure(None)
    assert snapshot()["routes"][0]["status"] == "unknown"
    model_usage.configure(ledger)
    assert snapshot()["routes"][0]["status"] == "available"
    # Older ledger rows have HTTP outcomes but no evidence of answer presence or latency.
    fields.pop("response_state")
    fields.pop("duration_ms")
    with sqlite3.connect(ledger) as db:
        db.execute("UPDATE usage_calls SET fields=?", (json.dumps(fields),))
    old = snapshot()["routes"][0]
    assert old["status"] == "unknown" and old["success_rate"] is None
    assert old["average_duration_ms"] is None
    ledger.write_bytes(b"not a database")
    broken = snapshot()
    assert broken["ledger_unavailable"] and broken["routes"][0]["status"] == "unknown"


@pytest.mark.parametrize("mode", ["plain", "injected_sync", "native", "vision"])
@pytest.mark.parametrize("status", [200, 429])
def test_all_model_transports_record_latency_status_and_actual_request_once(monkeypatch, mode, status):
    monkeypatch.setenv("TEST_MONITOR_KEY", "invented-key")
    calls = []
    def handler(req):
        calls.append(req)
        return httpx.Response(status, json=GOOD if status == 200 else {"error": {"message": "private error"}})
    transport = httpx.MockTransport(handler)
    config = model_client.OpenAICompatibleTextConfig(
        base_url=BASE, model=MODEL, api_key_env="TEST_MONITOR_KEY", timeout=2)
    if mode == "native":
        asyncio.run(native_chat.complete([{"role": "user", "content": "invented question"}], [],
                                        config=config, transport=transport))
    elif mode == "vision":
        asyncio.run(openai_compat.post_json_with_total_deadline(BASE + "/chat/completions",
            headers={}, body={"model": MODEL}, timeout=2, transport=transport, usage_kind="vision"))
    elif mode == "injected_sync":
        with httpx.Client(transport=transport) as client:
            model_client.OpenAICompatibleTextClient(client=client).generate("invented question", config=config)
    else:
        model_client.OpenAICompatibleTextClient(transport=transport).generate("invented question", config=config)
    now = model_usage.time.time()
    current = snapshot(now)["routes"][0]
    assert len(calls) == current["calls"] == 1
    assert current["last_http_status"] == status and current["last_duration_ms"] >= 0
    assert current["status"] == ("available" if status == 200 else "unavailable")


def test_sources_are_explicit_safe_labels_not_urls():
    assert admin_view.safe_api_source("http://127.0.0.1:18890/v1", "OpenCode Zen（本机代理）") == "OpenCode Zen（本机代理）"
    assert admin_view.safe_api_source("https://api.deepseek.com/v1") == "DeepSeek 官方 API"
    assert admin_view.safe_api_source("https://api.deepseek.com.attacker.example/v1") == "自定义 API"
    assert admin_view.safe_api_source(BASE, "https://private.example/?key=secret") == "[redacted]"


TOOL = {"id": "call_invented", "type": "function",
        "function": {"name": "finish_turn", "arguments": "{}"}}


@pytest.mark.parametrize("mode", ["plain", "injected_sync", "native", "vision"])
@pytest.mark.parametrize("message,legacy,plain_ok,native_ok", [
    ({"content": None, "tool_calls": [TOOL]}, None, False, True),
    ({"content": "answer", "tool_calls": [{**TOOL, "id": ""}]}, None, True, False),
    ({"content": "answer", "tool_calls": [TOOL, TOOL]}, None, True, False),
    ({"content": [{"type": "text", "text": "answer"}]}, None, True, False),
    (None, "legacy answer", True, False),
    ({"content": "", "reasoning_content": "private reasoning"}, None, False, False),
])
def test_monitor_uses_the_actual_response_parser(monkeypatch, mode, message, legacy, plain_ok, native_ok):
    monkeypatch.setenv("TEST_MONITOR_KEY", "invented-key")
    choice = {"text": legacy} if legacy is not None else {"message": message}
    data = {"choices": [choice]}
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=data)
    transport = httpx.MockTransport(handler)
    config = model_client.OpenAICompatibleTextConfig(
        base_url=BASE, model=MODEL, api_key_env="TEST_MONITOR_KEY", timeout=2)
    expected = native_ok if mode == "native" else plain_ok
    if mode == "native":
        result = asyncio.run(native_chat.complete([{"role": "user", "content": "fixture"}], [],
                                                config=config, transport=transport))
        assert result.ok == expected
    elif mode == "vision":
        response = asyncio.run(openai_compat.post_json_with_total_deadline(BASE + "/chat/completions",
            headers={}, body={"model": MODEL}, timeout=2, transport=transport, usage_kind="vision"))
        assert bool(openai_compat.extract_chat_text(response.json())) == expected
    else:
        if mode == "injected_sync":
            with httpx.Client(transport=transport) as client:
                result = model_client.OpenAICompatibleTextClient(client=client).generate("fixture", config=config)
        else:
            result = model_client.OpenAICompatibleTextClient(transport=transport).generate("fixture", config=config)
        assert result["ok"] == expected
    row = snapshot(model_usage.time.time())["routes"][0]
    assert len(calls) == row["calls"] == 1
    assert row["status"] == ("available" if expected else "unavailable")


def test_classifier_failure_does_not_interrupt_the_provider_response():
    def broken_classifier(payload):
        raise ValueError("private invented diagnostic")
    response = asyncio.run(openai_compat.post_json_with_total_deadline(BASE + "/chat/completions",
        headers={}, body={"model": MODEL}, timeout=2,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=GOOD)),
        response_classifier=broken_classifier))
    assert response.status_code == 200 and response.json() == GOOD
    row = snapshot(model_usage.time.time())["routes"][0]
    assert row["calls"] == 1 and row["status"] == "unknown"


@pytest.mark.parametrize("fallback_url,provider,supported", [
    ("https://api.deepseek.com/v1", "openai_compatible", True),
    ("http://127.0.0.1:18890/v1", "custom", True),
    ("https://relay.example/v1", "custom", True),
    ("", "custom", False),
    ("https://relay.example/v1", "unsupported", False),
])
def test_admin_explains_native_fallback_destination_policy(monkeypatch, fallback_url, provider, supported):
    spec = importlib.util.spec_from_file_location("bridge_fallback_status_test", Path(__file__).resolve().parents[1] / "bridge.py")
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    monkeypatch.setattr(bridge, "FALLBACK_MODEL_BASE_URL", fallback_url)
    monkeypatch.setattr(bridge, "FALLBACK_MODEL_PROVIDER", provider)
    monkeypatch.setattr(bridge, "FALLBACK_MODEL_API_KEY_ENV", "SYNTHETIC_KEY")
    row = next(r for r in bridge.admin_api_routes() if r["role"] == "fallback")
    assert row["native_fallback_supported"] is supported


@pytest.mark.parametrize("failure", ["timeout", "connection", "invalid_json", "cancelled"])
def test_transport_failures_are_recorded_without_retries_or_false_success(failure):
    calls = []
    def handler(request):
        calls.append(request)
        if failure == "timeout":
            raise httpx.ReadTimeout("private address", request=request)
        if failure == "connection":
            raise httpx.ConnectError("private address", request=request)
        if failure == "cancelled":
            raise asyncio.CancelledError()
        return httpx.Response(200, text="private non-JSON response")
    async def invoke():
        try:
            await openai_compat.post_json_with_total_deadline(BASE + "/chat/completions", headers={},
                body={"model": MODEL}, timeout=2, transport=httpx.MockTransport(handler))
        except (httpx.HTTPError, asyncio.CancelledError):
            pass
    asyncio.run(invoke())
    row = snapshot(model_usage.time.time())["routes"][0]
    assert row["calls"] == len(calls) == 1
    assert row["status"] == ("unknown" if failure == "cancelled" else "unavailable")
    assert row["last_reason"] == {"timeout": "timeout", "connection": "transport_error",
                                  "invalid_json": "invalid_json", "cancelled": "cancelled"}[failure]
    assert row["last_duration_ms"] >= 0


def test_admin_route_access_config_group_override_and_read_only(monkeypatch, ledger):
    spec = importlib.util.spec_from_file_location("bridge_api_status_under_test", Path(__file__).resolve().parents[1] / "bridge.py")
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    model_usage.configure(ledger)
    monkeypatch.setenv("TEST_MONITOR_KEY", "invented-key")
    monkeypatch.setenv("PRIMARY_MODEL_SOURCE_LABEL", "测试 API")
    monkeypatch.setattr(bridge, "PRIMARY_MODEL", MODEL)
    monkeypatch.setattr(bridge, "PRIMARY_MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setattr(bridge, "PRIMARY_MODEL_BASE_URL", BASE)
    monkeypatch.setattr(bridge, "PRIMARY_MODEL_API_KEY_ENV", "TEST_MONITOR_KEY")
    monkeypatch.setattr(bridge, "PRIMARY_MODEL_BY_GROUP", {12345: "group-model"})
    monkeypatch.setattr(bridge, "PRIMARY_MODEL_PROVIDER_BY_GROUP", {})
    class Request:
        client = type("Client", (), {"host": "127.0.0.1"})()
        headers = {}
    def no_network(*args, **kwargs):
        raise AssertionError("Dashboard refresh must never call providers")
    monkeypatch.setattr(httpx.AsyncClient, "__init__", no_network)
    result = asyncio.run(bridge.admin_api_status(Request(), group_id=12345))
    row = result["routes"][0]
    assert row["model"] == "group-model" and row["source"] == "测试 API" and row["ready"]
    assert row["status"] == "unknown"  # Having a key is not an availability observation.
    assert not ledger.exists()
    raw = json.dumps(result)
    for value in [BASE, "TEST_MONITOR_KEY", "invented-key"]:
        assert value not in raw
    Request.client.host = "198.51.100.10"
    with pytest.raises(HTTPException) as exc:
        asyncio.run(bridge.admin_api_status(Request()))
    assert exc.value.status_code == 403
