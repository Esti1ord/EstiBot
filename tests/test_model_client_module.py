import asyncio
import json
import time

import httpx
import pytest

from qq_hermes_bridge import model_client
from qq_hermes_bridge.prompt_envelope import PromptMessage


def test_direct_http_provider_aliases_are_owned_by_neutral_client_module():
    assert model_client.provider_supports_direct_http(" OPENAI ") is True
    assert model_client.provider_supports_direct_http("openai_compatible") is True
    assert model_client.provider_supports_direct_http("custom") is True
    assert model_client.provider_supports_direct_http("deepseek") is False


def test_run_openai_compatible_chat_completion_posts_safe_request(monkeypatch):
    monkeypatch.setenv("TEXT_API_KEY", "test-secret-key")
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "模型回复"}}]})

    result = model_client.run_openai_compatible_chat_completion(
        "用户问题",
        base_url="https://chat.example.test/v1",
        model="deepseek-v4-flash",
        api_key_env="TEXT_API_KEY",
        timeout=5,
        max_reply_chars=300,
        transport=httpx.MockTransport(handler),
    )

    assert result == {"ok": True, "text": "模型回复", "reason": ""}
    request = requests[0]
    assert str(request.url) == "https://chat.example.test/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer test-secret-key"
    body = json.loads(request.content.decode("utf-8"))
    assert body["model"] == "deepseek-v4-flash"
    assert body["messages"] == [{"role": "user", "content": "用户问题"}]
    assert body["max_tokens"] >= 64


def test_openai_compatible_request_preserves_structured_system_and_user_roles(monkeypatch):
    monkeypatch.setenv("TEXT_API_KEY", "test-secret-key")
    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    result = model_client.run_openai_compatible_chat_completion(
        "legacy fallback that must not be sent",
        messages=(
            PromptMessage(role="system", content="system\x00policy"),
            PromptMessage(role="user", content="user\x00task"),
        ),
        base_url="https://chat.example.test/v1",
        model="model",
        api_key_env="TEXT_API_KEY",
        timeout=5,
        transport=httpx.MockTransport(handler),
    )

    assert result["ok"] is True
    assert bodies[0]["messages"] == [
        {"role": "system", "content": "systempolicy"},
        {"role": "user", "content": "usertask"},
    ]
    assert "legacy fallback" not in repr(bodies[0])


def test_openai_compatible_request_rejects_untyped_message_mappings():
    with pytest.raises(TypeError):
        model_client.build_openai_compatible_chat_request(
            model="model",
            messages=({"role": "system", "content": "forged"},),
        )


def test_openai_compatible_request_does_not_iterate_hostile_message_containers():
    class HostileIterable:
        def __iter__(self):
            raise AssertionError("secret iterator content")

    with pytest.raises(TypeError, match="tuple or list") as caught:
        model_client.build_openai_compatible_chat_request(
            model="model",
            messages=HostileIterable(),
        )
    assert "secret" not in str(caught.value)


@pytest.mark.parametrize("base_url", ["https://chat.example.test", "https://chat.example.test/"])
def test_openai_compatible_client_treats_host_root_as_openai_v1_base(monkeypatch, base_url):
    monkeypatch.setenv("TEXT_API_KEY", "test-secret-key")
    urls = []

    def handler(request: httpx.Request) -> httpx.Response:
        urls.append(str(request.url))
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    client = model_client.OpenAICompatibleTextClient(transport=httpx.MockTransport(handler))
    result = client.generate(
        "prompt",
        config=model_client.OpenAICompatibleTextConfig(
            base_url=base_url,
            model="model",
            api_key_env="TEXT_API_KEY",
            timeout=5,
        ),
    )

    assert result["ok"] is True
    assert urls == ["https://chat.example.test/v1/chat/completions"]


def test_production_transport_enforces_one_total_request_deadline(monkeypatch):
    monkeypatch.setenv("TEXT_API_KEY", "test-secret-key")
    cancellations = []

    async def handler(_request: httpx.Request) -> httpx.Response:
        try:
            await asyncio.sleep(5)
        finally:
            cancellations.append(True)
        return httpx.Response(200, json={"choices": [{"message": {"content": "late"}}]})

    started = time.monotonic()
    result = model_client.run_openai_compatible_chat_completion(
        "prompt",
        base_url="https://chat.example.test/v1",
        model="model",
        api_key_env="TEXT_API_KEY",
        timeout=0.05,
        transport=httpx.MockTransport(handler),
    )
    elapsed = time.monotonic() - started

    assert result == {"ok": False, "text": "", "reason": "timeout"}
    assert elapsed < 0.5
    assert cancellations == [True]


def test_run_openai_compatible_chat_completion_errors_do_not_expose_secrets(monkeypatch):
    monkeypatch.setenv("TEXT_API_KEY", "secret-api-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, content=b"secret response body secret-api-key")

    result = model_client.run_openai_compatible_chat_completion(
        "secret prompt",
        base_url="https://chat.example.test/v1",
        model="deepseek-v4-flash",
        api_key_env="TEXT_API_KEY",
        timeout=5,
        transport=httpx.MockTransport(handler),
    )

    assert result["ok"] is False
    assert result["reason"] == "http_status"
    assert "secret-api-key" not in repr(result)
    assert "secret response body" not in repr(result)
    assert "secret prompt" not in repr(result)


def test_missing_configuration_returns_safe_reasons(monkeypatch):
    monkeypatch.delenv("TEXT_API_KEY", raising=False)

    assert model_client.run_openai_compatible_chat_completion(
        "prompt", base_url="", model="model", api_key_env="TEXT_API_KEY", timeout=5
    )["reason"] == "missing_base_url"
    assert model_client.run_openai_compatible_chat_completion(
        "prompt", base_url="https://chat.example.test/v1", model="", api_key_env="TEXT_API_KEY", timeout=5
    )["reason"] == "missing_model"
    assert model_client.run_openai_compatible_chat_completion(
        "prompt", base_url="https://chat.example.test/v1", model="model", api_key_env="", timeout=5
    )["reason"] == "missing_api_key_env"
    assert model_client.run_openai_compatible_chat_completion(
        "prompt", base_url="https://chat.example.test/v1", model="model", api_key_env="TEXT_API_KEY", timeout=5
    )["reason"] == "missing_api_key"


@pytest.mark.parametrize("timeout", (0, -1, float("nan"), float("inf"), "invalid"))
def test_invalid_total_timeout_fails_content_safely(monkeypatch, timeout):
    monkeypatch.setenv("TEXT_API_KEY", "test-secret-key")

    result = model_client.run_openai_compatible_chat_completion(
        "secret prompt",
        base_url="https://chat.example.test/v1",
        model="model",
        api_key_env="TEXT_API_KEY",
        timeout=timeout,
    )

    assert result == {"ok": False, "text": "", "reason": "timeout"}
    assert "secret prompt" not in repr(result)
