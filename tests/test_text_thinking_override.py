import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import model_client, native_chat


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("disabled", [False, True])
@pytest.mark.parametrize("official", [False, True])
def test_thinking_override_reaches_both_transports(monkeypatch, native, disabled, official):
    monkeypatch.setenv("TEXT_MODEL_THINKING_DISABLED", str(disabled).lower())
    monkeypatch.setenv("TEST_TEXT_KEY", "invented-key")
    calls = []

    def handler(request):
        body = json.loads(request.content)
        calls.append(body)
        if disabled:
            assert body["thinking"] == {"type": "disabled"}
            assert "reasoning_effort" not in body
        elif official:
            assert body["thinking"] == {"type": "enabled"}
            assert body["reasoning_effort"] == "low"
        else:
            assert "thinking" not in body
            assert "reasoning_effort" not in body
        # A limited-budget compatible provider cannot produce an answer if
        # thinking is left on; simulate that provider boundary explicitly.
        content = "answer" if disabled else ""
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop",
            "message": {"role": "assistant", "content": content}}]})

    config = model_client.OpenAICompatibleTextConfig(
        base_url="https://api.deepseek.com/v1" if official else "http://127.0.0.1:18890/v1",
        model="deepseek-flash" if official else "deepseek-v4.1-flash-free",
        api_key_env="TEST_TEXT_KEY", timeout=2, max_output_tokens=4096, reasoning_effort="low")
    transport = httpx.MockTransport(handler)
    if native:
        result = asyncio.run(native_chat.complete(
            [{"role": "user", "content": "invented question"}], [], config=config, transport=transport))
        assert result.ok is disabled
    else:
        result = model_client.OpenAICompatibleTextClient(transport=transport).generate(
            "invented question", config=config)
        assert result["ok"] is disabled
    assert len(calls) == 1


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("disabled", [False, True])
@pytest.mark.parametrize("base_url,is_strata", [
    ("http://127.0.0.1:18891", True),
    ("http://127.0.0.1:18891/v1/", True),
    ("http://127.0.0.1:18892/v1", False),
    ("http://127.0.0.1:18891/other/v1", False),
])
def test_strata_override_is_endpoint_scoped(monkeypatch, native, disabled, base_url, is_strata):
    monkeypatch.setenv("TEXT_MODEL_THINKING_DISABLED", str(disabled).lower())
    monkeypatch.setenv("STRATA_BASE_URL", "http://127.0.0.1:18891/v1")
    monkeypatch.setenv("TEST_STRATA_KEY", "invented-local-key")
    calls = []

    def handler(request):
        body = json.loads(request.content)
        calls.append(body)
        assert request.headers["Authorization"] == "Bearer invented-local-key"
        if disabled and is_strata:
            assert body["reasoning_effort"] == "none"
            assert "thinking" not in body
        elif disabled:
            assert body["thinking"] == {"type": "disabled"}
            assert "reasoning_effort" not in body
        else:
            assert "thinking" not in body
            assert "reasoning_effort" not in body
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop",
            "message": {"role": "assistant", "content": "answer"}}]})

    config = model_client.OpenAICompatibleTextConfig(
        base_url=base_url, model="invented-qwen", api_key_env="TEST_STRATA_KEY",
        timeout=2, max_output_tokens=128)
    transport = httpx.MockTransport(handler)
    if native:
        result = asyncio.run(native_chat.complete(
            [{"role": "user", "content": "invented question"}], [], config=config, transport=transport))
        assert result.ok
    else:
        result = model_client.OpenAICompatibleTextClient(transport=transport).generate(
            "invented question", config=config)
        assert result["ok"]
    assert len(calls) == 1
