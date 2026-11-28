import asyncio
import base64
import json
import time

import httpx
import pytest

from qq_hermes_bridge import media, media_fetch, vision


def make_fetch_result(content=b"image-bytes"):
    return media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=0, type="image", file_id="a.png"),
        status="ok",
        content=content,
        content_type="image/png",
        source_host="example.test",
        status_code=200,
    )


def test_noop_vision_provider_returns_skipped():
    result = vision.NoopVisionProvider().recognize_image(make_fetch_result())

    assert result.status == "skipped"
    assert result.provider == "none"
    assert result.error == "ocr_disabled"


def test_mock_vision_provider_returns_configured_text():
    result = vision.MockVisionProvider(text="文字", description="描述").recognize_image(make_fetch_result())

    assert result.status == "ok"
    assert result.text == "文字"
    assert result.description == "描述"
    assert result.provider == "mock"


def test_model_vision_provider_sends_openai_compatible_image_request(monkeypatch):
    monkeypatch.setenv("VISION_API_KEY", "test-api-key")
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "图片里有文字"}}]})

    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        timeout=5,
        max_result_chars=100,
        transport=httpx.MockTransport(handler),
    )

    result = provider.recognize_image(make_fetch_result(b"fixture-bytes"), prompt="看图")

    assert result.status == "ok"
    assert result.text == "图片里有文字"
    assert result.provider == "openai_compatible"
    request = requests[0]
    assert str(request.url) == "https://api.example.test/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer test-api-key"
    body = json.loads(request.content.decode("utf-8"))
    assert body["model"] == "vision-model"
    assert body["messages"] == [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "看图"},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{base64.b64encode(b'fixture-bytes').decode('ascii')}"},
                },
            ],
        }
    ]
    assert 64 <= body["max_tokens"] <= 4096


def test_vision_request_output_budget_defaults_to_derived_and_clamps_explicit():
    image = make_fetch_result(b"fixture-bytes")

    derived = vision.build_openai_compatible_vision_request(
        model="vision-model",
        prompt="look",
        image=image,
        max_result_chars=800,
    )
    explicit = vision.build_openai_compatible_vision_request(
        model="vision-model",
        prompt="look",
        image=image,
        max_result_chars=800,
        max_output_tokens=448,
    )

    assert derived["max_tokens"] == 664
    assert explicit["max_tokens"] == 448
    assert vision.output_tokens_for_vision_request(800, 0) == 664
    assert vision.output_tokens_for_vision_request(800, 1) == 64
    assert vision.output_tokens_for_vision_request(800, -9) == 64
    assert vision.output_tokens_for_vision_request(800, 9999) == 4096
    assert vision.output_tokens_for_vision_request(800, "invalid") == 664


def test_model_vision_provider_sends_explicit_output_budget(monkeypatch):
    monkeypatch.setenv("VISION_API_KEY", "test-api-key")
    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        max_result_chars=800,
        max_output_tokens=320,
        transport=httpx.MockTransport(handler),
    )

    assert provider.recognize_image(make_fetch_result()).status == "ok"
    assert bodies[0]["max_tokens"] == 320


def test_model_vision_provider_normalizes_root_and_endpoint_urls():
    assert vision.normalize_chat_completions_url("https://api.example.test/v1") == "https://api.example.test/v1/chat/completions"
    assert vision.normalize_chat_completions_url("https://api.example.test/v1/") == "https://api.example.test/v1/chat/completions"
    assert (
        vision.normalize_chat_completions_url("https://api.example.test/v1/chat/completions")
        == "https://api.example.test/v1/chat/completions"
    )
    assert (
        vision.normalize_chat_completions_url("https://api.example.test/v1/chat/completions/")
        == "https://api.example.test/v1/chat/completions"
    )


def test_model_vision_provider_parses_content_list_response(monkeypatch):
    monkeypatch.setenv("VISION_API_KEY", "test-api-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": [
                                {"type": "text", "text": "第一段"},
                                {"type": "text", "text": "第二段"},
                            ]
                        }
                    }
                ]
            },
        )

    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1/chat/completions",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        transport=httpx.MockTransport(handler),
    )

    result = provider.recognize_image(make_fetch_result())

    assert result.status == "ok"
    assert result.text == "第一段\n第二段"


def test_model_vision_provider_missing_config_errors_are_safe(monkeypatch):
    monkeypatch.delenv("MISSING_VISION_KEY", raising=False)
    monkeypatch.setenv("VISION_API_KEY", "test-api-key")
    image = make_fetch_result()

    cases = [
        (vision.OpenAICompatibleVisionProvider(base_url="", model="vision-model", api_key_env="VISION_API_KEY"), "missing_base_url"),
        (vision.OpenAICompatibleVisionProvider(base_url="https://api.example.test/v1", model="", api_key_env="VISION_API_KEY"), "missing_model"),
        (vision.OpenAICompatibleVisionProvider(base_url="https://api.example.test/v1", model="vision-model", api_key_env=""), "missing_api_key_env"),
        (vision.OpenAICompatibleVisionProvider(base_url="https://api.example.test/v1", model="vision-model", api_key_env="MISSING_VISION_KEY"), "missing_api_key"),
    ]

    for provider, expected_error in cases:
        result = provider.recognize_image(image)
        assert result.status == "error"
        assert result.error == expected_error
        assert result.text == ""
        assert result.description == ""


def test_model_vision_provider_http_and_malformed_errors_do_not_expose_secrets(monkeypatch):
    monkeypatch.setenv("VISION_API_KEY", "secret-api-key")

    def http_error_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, content=b"secret response body with secret-api-key")

    http_error_provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        transport=httpx.MockTransport(http_error_handler),
    )
    http_error = http_error_provider.recognize_image(make_fetch_result())

    assert http_error.status == "error"
    assert http_error.error == "http_status"
    assert "secret-api-key" not in repr(http_error)
    assert "secret response body" not in repr(http_error)

    def malformed_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not json secret-api-key")

    malformed_provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        transport=httpx.MockTransport(malformed_handler),
    )
    malformed = malformed_provider.recognize_image(make_fetch_result())

    assert malformed.status == "error"
    assert malformed.error == "invalid_json"
    assert "secret-api-key" not in repr(malformed)
    assert "not json" not in repr(malformed)

    def no_text_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": []}}]})

    no_text_provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        transport=httpx.MockTransport(no_text_handler),
    )
    no_text = no_text_provider.recognize_image(make_fetch_result())

    assert no_text.status == "error"
    assert no_text.error == "malformed_response"
    assert "secret-api-key" not in repr(no_text)


def test_openai_compatible_vision_provider_uses_fixed_internal_error(monkeypatch):
    monkeypatch.setenv("VISION_API_KEY", "secret-api-key")

    def unexpected_error(_request: httpx.Request) -> httpx.Response:
        raise RuntimeError("secret provider detail")

    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        transport=httpx.MockTransport(unexpected_error),
    )

    result = provider.recognize_image(make_fetch_result())

    assert result.status == "error"
    assert result.error == "internal_error"
    assert "RuntimeError" not in repr(result)
    assert "secret provider detail" not in repr(result)


def test_production_vision_transport_enforces_one_total_request_deadline(monkeypatch):
    monkeypatch.setenv("VISION_API_KEY", "test-secret-key")
    cancellations = []

    async def handler(_request: httpx.Request) -> httpx.Response:
        try:
            await asyncio.sleep(5)
        finally:
            cancellations.append(True)
        return httpx.Response(200, json={"choices": [{"message": {"content": "late"}}]})

    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        timeout=0.05,
        transport=httpx.MockTransport(handler),
    )
    started = time.monotonic()

    result = provider.recognize_image(make_fetch_result(b"private-image-bytes"), prompt="private prompt")
    elapsed = time.monotonic() - started

    assert result.status == "error"
    assert result.error == "timeout"
    assert elapsed < 0.5
    assert cancellations == [True]
    assert "private-image-bytes" not in repr(result)
    assert "private prompt" not in repr(result)


@pytest.mark.parametrize("timeout", (0, -1, float("nan"), float("inf"), "invalid"))
def test_invalid_total_vision_timeout_fails_content_safely(monkeypatch, timeout):
    monkeypatch.setenv("VISION_API_KEY", "test-secret-key")
    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        timeout=timeout,
    )

    result = provider.recognize_image(make_fetch_result(b"private-image-bytes"), prompt="private prompt")

    assert result.status == "error"
    assert result.error == "timeout"
    assert "private-image-bytes" not in repr(result)
    assert "private prompt" not in repr(result)


def test_build_vision_provider_selects_http_model_or_noop():
    assert isinstance(vision.build_vision_provider("none"), vision.NoopVisionProvider)
    assert isinstance(vision.build_vision_provider("legacy_cli", model="m"), vision.NoopVisionProvider)
    model_provider = vision.build_vision_provider(
        "openai_compatible",
        model="vision-model",
        base_url="https://api.example.test/v1",
        api_key_env="VISION_API_KEY",
        timeout=9,
        max_result_chars=321,
    )
    assert isinstance(model_provider, vision.OpenAICompatibleVisionProvider)
    assert model_provider.name == "openai_compatible"
    assert model_provider.model == "vision-model"
    assert model_provider.base_url == "https://api.example.test/v1"
    assert model_provider.api_key_env == "VISION_API_KEY"
    assert model_provider.timeout == 9
    assert model_provider.max_result_chars == 321
    assert model_provider.max_output_tokens == 0


def test_build_vision_provider_keeps_builtin_provider_names_out_of_model_aliases():
    common = {
        "model": "vision-model",
        "base_url": "https://api.example.test/v1",
        "api_key_env": "VISION_API_KEY",
    }

    assert isinstance(vision.build_vision_provider("none", **common), vision.NoopVisionProvider)
    assert isinstance(vision.build_vision_provider("mock", **common), vision.MockVisionProvider)
    assert isinstance(vision.build_vision_provider("legacy_cli", **common), vision.NoopVisionProvider)


@pytest.mark.parametrize("alias", ["model", "model_vision", "openai", "openai_compatible", "custom", "axonhub", "SiliconFlow"])
def test_build_vision_provider_supports_model_aliases(alias):
    provider = vision.build_vision_provider(
        alias,
        model="vision-model",
        base_url="https://api.example.test/v1",
        api_key_env="VISION_API_KEY",
    )

    assert isinstance(provider, vision.OpenAICompatibleVisionProvider)
    assert provider.name == "openai_compatible"


@pytest.mark.parametrize(
    ("provider", "expected"),
    [
        ("custom", "openai_compatible"),
        ("SiliconFlow", "openai_compatible"),
        ("legacy_cli", "unsupported"),
        ("vision", "unsupported"),
        ("mock", "mock"),
        ("none", "none"),
        ("unknown", "unsupported"),
    ],
)
def test_normalize_vision_provider_kind(provider, expected):
    assert vision.normalize_vision_provider_kind(provider) == expected


def test_parse_open_images_args_validates_bounds_and_deduplicates():
    assert vision.parse_open_images_args({"images": [2, 1, 2], "question": "看清楚字"}, 3) == ((2, 1), "看清楚字")
    assert vision.parse_open_images_args({"images": [1, 2, 3, 4, 5], "question": "对比"}, 6) == ((1, 2, 3, 4, 5), "对比")
    assert vision.parse_open_images_args({"images": [1, 2, 3], "question": "对比"}, 2) is None
    assert vision.parse_open_images_args({"images": [], "question": "看图"}, 2) is None
    assert vision.parse_open_images_args({"images": [0], "question": "看图"}, 2) is None
    assert vision.parse_open_images_args({"images": [3], "question": "看图"}, 2) is None
    assert vision.parse_open_images_args({"images": [True], "question": "看图"}, 2) is None
    assert vision.parse_open_images_args({"images": [1], "question": "   "}, 2) is None
    assert vision.parse_open_images_args("invalid", 2) is None


def test_recognize_images_sends_ordered_multi_image_batch(monkeypatch):
    monkeypatch.setenv("VISION_API_KEY", "test-api-key")
    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(200, json={"choices": [{"message": {"content": "对比完成"}}]})

    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://api.example.test/v1",
        model="vision-model",
        api_key_env="VISION_API_KEY",
        transport=httpx.MockTransport(handler),
    )
    first = media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=0, type="image", file_id="a.png"),
        status="ok",
        content=b"img-1",
        content_type="image/png",
    )
    second = media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=1, type="image", file_id="b.png"),
        status="ok",
        content=b"img-2",
        content_type="image/png",
    )
    result = provider.recognize_images([first, second], prompt="对比两图")
    assert result.status == "ok"
    assert result.text == "对比完成"
    content = bodies[0]["messages"][0]["content"]
    assert content[0] == {"type": "text", "text": "对比两图"}
    assert [item["type"] for item in content[1:]] == ["image_url", "image_url"]
