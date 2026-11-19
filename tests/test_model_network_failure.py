"""Network failover and content-free diagnostics; no external traffic."""
import asyncio
from dataclasses import replace
import json
import socket
import ssl

import httpx
import pytest

from qq_hermes_bridge import model_client, model_usage, native_chat, openai_compat, reply_processing
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_fallback_timeout_policy import configured


@pytest.mark.parametrize("error,label,reason", [
    (httpx.ConnectError, "connect_error", "network_error"),
    (httpx.ReadError, "read_error", "network_error"),
    (httpx.WriteError, "write_error", "network_error"),
    (httpx.RemoteProtocolError, "remote_protocol_error", "network_error"),
    (httpx.ConnectTimeout, "connect_timeout", "timeout"),
    (httpx.ReadTimeout, "read_timeout", "timeout"),
    (httpx.WriteTimeout, "write_timeout", "timeout"),
    (httpx.PoolTimeout, "pool_timeout", "timeout"),
    (RuntimeError, "transport_error", "transport_error"),
])
def test_native_failure_is_classified_and_recorded_without_message(monkeypatch, error, label, reason):
    monkeypatch.setenv("SYNTHETIC_KEY", "private-key")
    records = []
    monkeypatch.setattr(model_usage, "record", lambda payload, **kw: records.append(kw))
    def handler(request):
        raise error("private-url private-key private-message")
    cfg = model_client.OpenAICompatibleTextConfig("https://invalid.test/v1", "test", "SYNTHETIC_KEY", 1, 200)
    result = asyncio.run(native_chat.complete([], [], config=cfg, transport=httpx.MockTransport(handler)))
    assert result.reason == reason and result.diagnostics == {"error_type": label}
    assert len(records) == 1 and records[0]["error_type"] == label
    safe = model_usage.safe_event(records[0])
    assert safe["error_type"] == label
    assert "private" not in json.dumps(safe) + json.dumps(result.diagnostics)


@pytest.mark.parametrize("cause,label", [(socket.gaierror(-3, "private"), "dns_error"),
                                          (ssl.SSLError("private"), "tls_error")])
def test_nested_causes_are_safe_and_cycles_bounded(cause, label):
    outer = httpx.ConnectError("private")
    outer.__cause__ = cause
    assert openai_compat.failure_type(outer) == label
    outer.__cause__ = outer
    assert openai_compat.failure_type(outer) == "connect_error"
    assert "error_type" not in model_usage.safe_event({"error_type": "private-url"})



@pytest.mark.parametrize("waiting", [ssl.SSLWantReadError, ssl.SSLWantWriteError])
@pytest.mark.parametrize("outer_type,label", [
    (TimeoutError, "timeout"), (httpx.ReadTimeout, "read_timeout"),
    (httpx.ConnectTimeout, "connect_timeout"), (httpx.ReadError, "read_error"),
])
def test_tls_io_wait_context_is_not_a_handshake_failure(waiting, outer_type, label):
    outer = outer_type("private")
    cancelled = asyncio.CancelledError()
    cancelled.__context__ = waiting("private")
    outer.__context__ = cancelled
    assert openai_compat.failure_type(outer) == label


def test_deadline_during_tls_io_wait_records_timeout(monkeypatch):
    monkeypatch.setenv("SYNTHETIC_KEY", "synthetic")
    records = []
    monkeypatch.setattr(model_usage, "record", lambda payload, **kw: records.append(kw))

    async def handler(request):
        try:
            raise ssl.SSLWantReadError("private")
        except ssl.SSLWantReadError:
            await asyncio.sleep(1)

    cfg = model_client.OpenAICompatibleTextConfig("https://invalid.test/v1", "test", "SYNTHETIC_KEY", 0.02, 200)
    result = asyncio.run(native_chat.complete([], [], config=cfg, transport=httpx.MockTransport(handler)))
    assert result.reason == "timeout" and result.diagnostics == {"error_type": "timeout"}
    assert len(records) == 1 and records[0]["outcome"] == "timeout"
    assert records[0]["error_type"] == "timeout"


def test_invalid_json_is_not_a_network_failure(monkeypatch):
    monkeypatch.setenv("SYNTHETIC_KEY", "synthetic")
    cfg = model_client.OpenAICompatibleTextConfig("https://invalid.test/v1", "test", "SYNTHETIC_KEY", 1, 200)
    result = asyncio.run(native_chat.complete([], [], config=cfg,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, text="not JSON"))))
    assert result.reason == "invalid_json"
    bridge = configured(monkeypatch)
    assert not bridge._model_failure_allows_fallback(200, result.reason, direct=True)
    assert not bridge._model_failure_allows_fallback(None, "transport_error", direct=True)


def test_plain_text_network_failure_uses_same_classification(monkeypatch):
    monkeypatch.setenv("SYNTHETIC_KEY", "synthetic")
    def handler(request):
        raise httpx.ConnectError("private")
    result = model_client.run_openai_compatible_chat_completion("invented",
        base_url="https://invalid.test/v1", model="test", api_key_env="SYNTHETIC_KEY",
        timeout=1, transport=httpx.MockTransport(handler))
    assert result == {"ok": False, "text": "", "reason": "network_error", "error_type": "connect_error"}
    bridge = configured(monkeypatch)
    assert bridge._model_result_needs_fallback(result, direct=True)
    assert not bridge._model_result_needs_fallback(result)


@pytest.mark.parametrize("backup_fails", [False, True])
def test_actual_network_failure_switches_once_and_resets_next_request(monkeypatch, backup_fails):
    bridge = configured(monkeypatch)
    monkeypatch.setattr(bridge, "WEB_SEARCH_CONFIG", replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
    original = native_chat.complete
    seen = []
    sessions = []
    executed = []
    def handler(request):
        body = json.loads(request.content)
        seen.append(body["model"])
        sessions.append(body["messages"])
        if len(seen) == 1 or backup_fails:
            raise httpx.ConnectError("private")
        message = (turn(calls=[("web_search", {"query": "invented"})]).message
                   if len(seen) == 2 else turn("好呀。").message)
        return httpx.Response(200, json={"choices": [{"message": message}],
                                        "usage": {"completion_tokens": 20}})
    async def complete(*args, **kwargs):
        return await original(*args, **kwargs, transport=httpx.MockTransport(handler))
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    async def execute(*args, **kwargs):
        executed.append(True)
        return "synthetic tool observation"
    monkeypatch.setattr(bridge.answer_tools.PublicResearch, "execute", execute)
    async def run():
        first, _ = await bridge.generate_direct_agent_reply("test", 975688631, make_at_event(text="test"), {}, "test")
        assert first["ok"] is (not backup_fails)
        assert seen == (["first", "second"] if backup_fails else ["first", "second", "second"])
        assert sessions[0] == sessions[1]
        if not backup_fails:
            assert first["_answer_model_phase"] == "fallback"
            assert executed == [True]
            assert any(m.get("content") == "synthetic tool observation" for m in sessions[2])
            second, _ = await bridge.generate_direct_agent_reply("next", 975688631, make_at_event(text="next"), {}, "next")
            assert second["ok"] and second["_answer_model_phase"] == "primary"
            assert seen == ["first", "second", "second", "first"]
    asyncio.run(run())


def test_network_failover_does_not_require_latency_cap(monkeypatch):
    bridge = configured(monkeypatch)
    monkeypatch.setattr(bridge, "DIRECT_PRIMARY_TIMEOUT_SECONDS", 0)
    assert bridge._model_failure_allows_fallback(None, "network_error", direct=True)
    assert not bridge._model_failure_allows_fallback(None, "network_error")
    assert not bridge._model_failure_allows_fallback(None, "timeout", direct=True)


def test_visible_failures_distinguish_network_and_invalid_response():
    assert reply_processing.generation_failure_notice("network_error") == "连接模型服务失败，请稍后重试。"
    assert reply_processing.generation_failure_notice("invalid_json") == "模型返回格式异常，未能完成回答。"


def test_injected_sync_client_records_safe_failure(monkeypatch):
    monkeypatch.setenv("SYNTHETIC_KEY", "synthetic")
    records = []
    monkeypatch.setattr(model_usage, "record", lambda payload, **kw: records.append(kw))
    def handler(request):
        raise httpx.ReadError("private")
    cfg = model_client.OpenAICompatibleTextConfig("https://invalid.test/v1", "test", "SYNTHETIC_KEY", 1, 200)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = model_client.OpenAICompatibleTextClient(client=client).generate("invented", config=cfg)
    assert result["reason"] == "network_error"
    assert len(records) == 1 and records[0]["error_type"] == "read_error"
