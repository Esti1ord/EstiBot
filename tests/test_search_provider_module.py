import json

import httpx

from qq_hermes_bridge import search_config, search_provider, search_service


def enabled_config(**overrides):
    values = {
        "enabled": True,
        "provider": "anysearch",
        "endpoint": "https://api.anysearch.test/mcp",
        "api_key_env": "ANYSEARCH_TEST_KEY",
        "timeout_seconds": 5.0,
        "max_results": 5,
        "cache_ttl_seconds": 600.0,
    }
    values.update(overrides)
    return search_config.SearchConfig(**values)


def test_anysearch_provider_posts_jsonrpc_request_and_normalizes_results(monkeypatch):
    monkeypatch.setenv("ANYSEARCH_TEST_KEY", "secret-key")
    requests = []
    result_text = json.dumps(
        {
            "results": [
                {
                    "title": "First",
                    "url": "https://news.example.test/a",
                    "snippet": "Summary",
                    "published_at": "2026-07-11",
                },
                {
                    "title": "Duplicate",
                    "url": "https://news.example.test/a",
                    "snippet": "Duplicate",
                },
                {"title": "Second", "link": "https://other.example.test/b", "description": "Other"},
            ]
        },
        ensure_ascii=False,
    )

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": result_text}]}},
        )

    provider = search_provider.AnySearchProvider(
        enabled_config(max_results=2), transport=httpx.MockTransport(handler)
    )
    response = provider.search(
        search_service.SearchRequest("[CQ:at,qq=123456789] @群友 最新新闻", max_results=4)
    )

    assert response.ok is True
    assert len(response.results) == 2
    assert response.results[0] == search_service.SearchEvidence(
        title="First",
        url="https://news.example.test/a",
        snippet="Summary",
        source="news.example.test",
        published_at="2026-07-11",
    )
    request = requests[0]
    assert request.headers["authorization"] == "Bearer secret-key"
    body = json.loads(request.content.decode("utf-8"))
    assert body == {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "search", "arguments": {"query": "最新新闻", "max_results": 2}},
    }


def test_anysearch_provider_supports_anonymous_requests(monkeypatch):
    monkeypatch.delenv("ANYSEARCH_TEST_KEY", raising=False)
    headers = []

    def handler(request: httpx.Request) -> httpx.Response:
        headers.append(request.headers)
        return httpx.Response(
            200,
            json={
                "result": {
                    "content": [
                        {"type": "text", "text": '{"results":[{"title":"T","url":"https://example.test","snippet":"S"}]}' }
                    ]
                }
            },
        )

    response = search_provider.AnySearchProvider(
        enabled_config(), transport=httpx.MockTransport(handler)
    ).search(search_service.SearchRequest("news"))

    assert response.ok is True
    assert "authorization" not in headers[0]


def test_anysearch_provider_timeout_and_errors_are_content_safe(monkeypatch):
    monkeypatch.setenv("ANYSEARCH_TEST_KEY", "secret-key")

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("secret query response", request=request)

    timeout = search_provider.AnySearchProvider(
        enabled_config(), transport=httpx.MockTransport(timeout_handler)
    ).search(search_service.SearchRequest("secret query"))

    assert timeout == search_service.SearchResponse(ok=False, error_type="timeout")
    assert "secret" not in repr(timeout)

    def status_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, content=b"secret-key secret query")

    status = search_provider.AnySearchProvider(
        enabled_config(), transport=httpx.MockTransport(status_handler)
    ).search(search_service.SearchRequest("secret query"))
    assert status.error_type == "http_status"
    assert "secret" not in repr(status)


def test_anysearch_response_rejects_rpc_invalid_json_and_empty_results():
    assert search_provider.normalize_anysearch_response(
        {"error": {"message": "private details"}}, max_results=5
    ).error_type == "rpc_error"
    assert search_provider.normalize_anysearch_response(
        {"result": {"content": [{"type": "text", "text": "not json"}]}}, max_results=5
    ).error_type == "empty_results"
    assert search_provider.normalize_anysearch_response([], max_results=5).error_type == "invalid_response"
    assert search_provider.normalize_anysearch_response(
        {"result": {"isError": True, "content": [{"type": "text", "text": "private details"}]}},
        max_results=5,
    ).error_type == "tool_error"


def test_anysearch_response_parses_live_plain_text_markdown_shape():
    live_shape = """## Search Results (2 results, 42ms)

### 1. First result
- **URL**: https://news.example.test/a
- First summary line.

### 2. Second result
- **URL**: https://other.example.test/b?ref=search#fragment
- **Published**: 2026-07-11
- Second summary.
"""

    response = search_provider.normalize_anysearch_response(
        {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": live_shape}]}},
        max_results=2,
    )

    assert response.ok is True
    assert response.results == (
        search_service.SearchEvidence(
            title="First result",
            url="https://news.example.test/a",
            snippet="First summary line.",
            source="news.example.test",
        ),
        search_service.SearchEvidence(
            title="Second result",
            url="https://other.example.test/b?ref=search",
            snippet="Second summary.",
            source="other.example.test",
        ),
    )


def test_anysearch_response_rejects_unsafe_result_urls():
    payload = {
        "result": {
            "results": [
                {"title": "Private", "url": "http://127.0.0.1/admin", "snippet": "S"},
                {"title": "Private decimal", "url": "http://2130706433/admin", "snippet": "S"},
                {"title": "Credentials", "url": "https://user:pass@example.test/a", "snippet": "S"},
                {
                    "title": "Safe",
                    "url": "https://example.test/a#section",
                    "snippet": "S",
                    "source": "spoofed-official.example",
                },
            ]
        }
    }

    response = search_provider.normalize_anysearch_response(payload, max_results=5)

    assert [item.url for item in response.results] == ["https://example.test/a"]
    assert response.results[0].source == "example.test"


def test_anysearch_provider_uses_low_cardinality_internal_errors():
    class BrokenClient:
        def post(self, *args, **kwargs):
            raise RuntimeError("query and credential details")

    response = search_provider.AnySearchProvider(
        enabled_config(), client=BrokenClient()
    ).search(search_service.SearchRequest("private query"))

    assert response == search_service.SearchResponse(ok=False, error_type="internal_error")


def test_anysearch_provider_caps_transport_timeout_to_plan_remaining_budget():
    captured = []

    class Client:
        def post(self, *args, **kwargs):
            captured.append(kwargs["timeout"])
            return httpx.Response(
                200,
                json={"result": {"content": [{"type": "text", "text": '{"results":[{"title":"T","url":"https://example.test","snippet":"S"}]}'}]}},
            )

    response = search_provider.AnySearchProvider(
        enabled_config(timeout_seconds=5), client=Client()
    ).search(search_service.SearchRequest("latest", timeout_seconds=0.25))

    assert response.ok is True
    assert captured == [0.25]


def test_anysearch_provider_rejects_invalid_endpoint_and_api_env_name():
    request = search_service.SearchRequest("news")

    invalid_endpoint = search_provider.AnySearchProvider(
        enabled_config(endpoint="http://127.0.0.1/mcp")
    ).search(request)
    invalid_env = search_provider.AnySearchProvider(
        enabled_config(api_key_env="literal secret value")
    ).search(request)

    assert invalid_endpoint.error_type == "invalid_endpoint"
    assert invalid_env.error_type == "invalid_api_key_env"


def test_search_config_loads_safe_defaults_and_bounds(monkeypatch):
    for name in (
        "WEB_SEARCH_ENABLED",
        "WEB_SEARCH_PROVIDER",
        "WEB_SEARCH_ENDPOINT",
        "WEB_SEARCH_API_KEY_ENV",
        "WEB_SEARCH_TIMEOUT_SECONDS",
        "WEB_SEARCH_MAX_RESULTS",
        "WEB_SEARCH_CACHE_TTL_SECONDS",
    ):
        monkeypatch.delenv(name, raising=False)

    default = search_config.load_search_config()
    assert default.enabled is False
    assert default.provider == "anysearch"
    assert default.endpoint == "https://api.anysearch.com/mcp"
    assert default.api_key_env == "ANYSEARCH_API_KEY"

    monkeypatch.setenv("WEB_SEARCH_ENABLED", "true")
    monkeypatch.setenv("WEB_SEARCH_TIMEOUT_SECONDS", "999")
    monkeypatch.setenv("WEB_SEARCH_MAX_RESULTS", "99")
    monkeypatch.setenv("WEB_SEARCH_CACHE_TTL_SECONDS", "-1")
    bounded = search_config.load_search_config()
    assert bounded.enabled is True
    assert bounded.timeout_seconds == 60.0
    assert bounded.max_results == 10
    assert bounded.cache_ttl_seconds == 0.0

    monkeypatch.setenv("WEB_SEARCH_TIMEOUT_SECONDS", "nan")
    assert search_config.load_search_config().timeout_seconds == 8.0
