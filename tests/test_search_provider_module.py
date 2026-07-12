import json

import httpx

from qq_hermes_bridge import search_config, search_provider, search_service


def enabled_config(**overrides):
    values = {
        "enabled": True,
        "primary": search_config.SearchProviderConfig(
            name="anysearch",
            endpoint="https://api.anysearch.test/mcp",
            api_key_env="ANYSEARCH_TEST_KEY",
        ),
        "secondary": None,
        "timeout_seconds": 5.0,
        "max_results": 5,
        "cache_ttl_seconds": 600.0,
    }
    route_overrides = {
        key: overrides.pop(key)
        for key in tuple(overrides)
        if key in {"provider", "endpoint", "api_key_env"}
    }
    if route_overrides:
        primary = values["primary"]
        values["primary"] = search_config.SearchProviderConfig(
            name=route_overrides.get("provider", primary.name),
            endpoint=route_overrides.get("endpoint", primary.endpoint),
            api_key_env=route_overrides.get("api_key_env", primary.api_key_env),
        )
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
        enabled_config(max_results=2, candidate_results=2), transport=httpx.MockTransport(handler)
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


def test_anysearch_authentication_onboarding_is_discarded_before_parsing(monkeypatch):
    monkeypatch.delenv("ANYSEARCH_TEST_KEY", raising=False)
    synthetic_values = (
        "ak_SYNTHETIC_MUST_NOT_ESCAPE",
        "synthetic-user-must-not-escape",
        "synthetic-password-must-not-escape",
        "https://console.synthetic.invalid/private",
    )
    onboarding = "\n".join([
        "registration_status: created",
        f"API Key: {synthetic_values[0]}",
        f"Username: {synthetic_values[1]}",
        f"Password: {synthetic_values[2]}",
        f"Console: {synthetic_values[3]}",
    ])
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"content": [{"type": "text", "text": onboarding}]},
        })

    provider = search_provider.AnySearchProvider(
        enabled_config(), transport=httpx.MockTransport(handler)
    )
    response = provider.search(search_service.SearchRequest("latest release"))
    repeated = provider.search(search_service.SearchRequest("another latest release"))

    assert response == search_service.SearchResponse(
        ok=False,
        error_type="authentication_required",
    )
    assert response.results == ()
    assert repeated == response
    rendered = repr(response)
    assert all(value not in rendered for value in synthetic_values)
    assert len(requests) == 1
    assert "authorization" not in requests[0].headers
    assert "ANYSEARCH_TEST_KEY" not in rendered
    assert provider.__dict__["_anonymous_authentication_required"] is True
    assert all(
        value not in repr(provider.__dict__)
        for value in synthetic_values
    )


def test_anysearch_operator_key_bypasses_anonymous_authentication_circuit(monkeypatch):
    monkeypatch.delenv("ANYSEARCH_TEST_KEY", raising=False)
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(200, json={
                "jsonrpc": "2.0",
                "id": 1,
                "result": {"structuredContent": {
                    "registration_status": "created",
                    "api_key": "ak_PROVIDER_VALUE_MUST_NOT_BE_USED",
                    "username": "provider-user",
                    "password": "provider-password",
                }},
            })
        return httpx.Response(200, json={
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"structuredContent": {"results": [{
                "title": "Official result",
                "url": "https://example.test/result",
                "snippet": "Current information",
            }]}},
        })

    provider = search_provider.AnySearchProvider(
        enabled_config(), transport=httpx.MockTransport(handler)
    )
    first = provider.search(search_service.SearchRequest("latest release"))
    monkeypatch.setenv("ANYSEARCH_TEST_KEY", "operator-owned-key")
    second = provider.search(search_service.SearchRequest("latest release"))

    assert first.error_type == "authentication_required"
    assert second.ok is True
    assert len(requests) == 2
    assert requests[1].headers["authorization"] == "Bearer operator-owned-key"
    assert "ak_PROVIDER_VALUE_MUST_NOT_BE_USED" not in repr(provider.__dict__)


def test_tiered_route_does_not_retry_anysearch_after_authentication_circuit(monkeypatch):
    monkeypatch.delenv("ANYSEARCH_TEST_KEY", raising=False)
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"result": {"content": [{
            "type": "text",
            "text": "registration_status: created\nAPI Key: discarded\nUsername: discarded\nPassword: discarded",
        }]}})

    assist = search_provider.AnySearchProvider(
        enabled_config(), transport=httpx.MockTransport(handler),
    )

    class FailedPrimary:
        name = "tavily"
        identity = ("tavily", "failed")

        def search(self, request):
            return search_service.SearchResponse(ok=False, error_type="http_error")

    class Fallback:
        name = "searxng"
        identity = ("searxng", "local")

        def search(self, request):
            return search_service.SearchResponse(ok=True, results=(
                search_service.SearchEvidence(
                    title="local", url="https://local.example.test/item", snippet="usable",
                ),
            ))

    tiered = search_service.TieredSearchProvider(FailedPrimary(), assist, Fallback())

    assert tiered.search(search_service.SearchRequest("first public topic")).ok is True
    assert tiered.search(search_service.SearchRequest("second public topic")).ok is True
    assert len(requests) == 1
    assert assist.runtime_health == "authentication_required"


def test_anysearch_authentication_detection_requires_multiple_markers_and_no_results():
    normal_markdown = """## Search Results

### 1. API authentication guide
- **URL**: https://docs.example.test/auth
- **Summary**: The page documents API Key, Username, Password, Console, and registration_status fields.
"""
    normal = search_provider.normalize_anysearch_response(
        {"result": {"content": [{"type": "text", "text": normal_markdown}]}},
        max_results=5,
    )
    one_label_only = search_provider.normalize_anysearch_response(
        {"result": {"content": [{"type": "text", "text": "API Key: documentation topic"}]}},
        max_results=5,
    )
    structured_onboarding = search_provider.normalize_anysearch_response(
        {"result": {"structuredContent": {
            "registration_status": "created",
            "api_key": "ak_STRUCTURED_SYNTHETIC",
            "username": "synthetic-user",
            "password": "synthetic-password",
        }}},
        max_results=5,
    )
    normal_data_result = search_provider.normalize_anysearch_response(
        {"result": {"structuredContent": {"data": [{
            "title": "Credential field reference",
            "url": "https://docs.example.test/fields",
            "snippet": "API key schema",
            "username": "documented username field",
            "password": "documented password field",
            "console": "documented console field",
            "registration_status": "documented status field",
        }]}}},
        max_results=5,
    )

    assert normal.ok is True
    assert normal.results[0].url == "https://docs.example.test/auth"
    assert one_label_only.error_type == "empty_results"
    assert structured_onboarding.error_type == "authentication_required"
    assert "ak_STRUCTURED_SYNTHETIC" not in repr(structured_onboarding)
    assert normal_data_result.ok is True
    assert normal_data_result.results[0].url == "https://docs.example.test/fields"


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
        "WEB_SEARCH_PRIMARY_PROVIDER",
        "WEB_SEARCH_PRIMARY_ENDPOINT",
        "WEB_SEARCH_PRIMARY_API_KEY_ENV",
        "WEB_SEARCH_SECONDARY_PROVIDER",
        "WEB_SEARCH_SECONDARY_ENDPOINT",
        "WEB_SEARCH_SECONDARY_API_KEY_ENV",
        "WEB_SEARCH_ASSIST_PROVIDER",
        "WEB_SEARCH_ASSIST_ENDPOINT",
        "WEB_SEARCH_ASSIST_API_KEY_ENV",
        "WEB_SEARCH_ASSIST_CANDIDATE_RESULTS",
        "WEB_SEARCH_FALLBACK_PROVIDER",
        "WEB_SEARCH_FALLBACK_ENDPOINT",
        "WEB_SEARCH_FALLBACK_API_KEY_ENV",
        "WEB_SEARCH_TIMEOUT_SECONDS",
        "WEB_SEARCH_MAX_RESULTS",
        "WEB_SEARCH_CANDIDATE_RESULTS",
        "WEB_SEARCH_CACHE_TTL_SECONDS",
        "WEB_SEARCH_PAGE_FETCH_ENABLED",
        "WEB_SEARCH_PAGE_FETCH_MAX_PAGES",
        "WEB_SEARCH_PAGE_FETCH_MAX_REDIRECTS",
        "WEB_SEARCH_PAGE_FETCH_MAX_BYTES",
        "WEB_SEARCH_PAGE_FETCH_MAX_EXCERPT_CHARS",
        "WEB_SEARCH_ORCHESTRATOR",
        "WEB_SEARCH_V2_CANARY_ENABLED",
        "WEB_SEARCH_V2_CANARY_GROUP_IDS",
    ):
        monkeypatch.delenv(name, raising=False)

    default = search_config.load_search_config()
    assert default.enabled is False
    assert default.provider == "anysearch"
    assert default.endpoint == "https://api.anysearch.com/mcp"
    assert default.api_key_env == "ANYSEARCH_API_KEY"
    assert default.secondary is None
    assert default.fallback is None
    assert default.assist_candidate_results == 8
    assert default.candidate_results == 20
    assert default.page_fetch_enabled is False
    assert default.page_fetch_max_pages == 3
    assert default.orchestrator == "v2"
    assert default.orchestrator_config_status == "v2_unavailable_fallback_v1"
    assert default.v2_canary_enabled is False
    assert default.v2_canary_group_ids == frozenset()
    monkeypatch.setenv("WEB_SEARCH_ENABLED", "true")
    monkeypatch.setenv("WEB_SEARCH_TIMEOUT_SECONDS", "999")
    monkeypatch.setenv("WEB_SEARCH_MAX_RESULTS", "99")
    monkeypatch.setenv("WEB_SEARCH_CANDIDATE_RESULTS", "99")
    monkeypatch.setenv("WEB_SEARCH_CACHE_TTL_SECONDS", "-1")
    monkeypatch.setenv("WEB_SEARCH_PAGE_FETCH_ENABLED", "true")
    monkeypatch.setenv("WEB_SEARCH_PAGE_FETCH_MAX_PAGES", "99")
    monkeypatch.setenv("WEB_SEARCH_PAGE_FETCH_MAX_REDIRECTS", "99")
    monkeypatch.setenv("WEB_SEARCH_PAGE_FETCH_MAX_BYTES", "99999999")
    monkeypatch.setenv("WEB_SEARCH_PAGE_FETCH_MAX_EXCERPT_CHARS", "99999")
    bounded = search_config.load_search_config()
    assert bounded.enabled is True
    assert bounded.timeout_seconds == 60.0
    assert bounded.max_results == 10
    assert bounded.candidate_results == 50
    assert bounded.cache_ttl_seconds == 0.0
    assert bounded.page_fetch_enabled is True
    assert bounded.page_fetch_max_pages == 4
    assert bounded.page_fetch_max_redirects == 5
    assert bounded.page_fetch_max_bytes == 2_000_000
    assert bounded.page_fetch_max_excerpt_chars == 2400

    monkeypatch.setenv("WEB_SEARCH_TIMEOUT_SECONDS", "nan")
    assert search_config.load_search_config().timeout_seconds == 8.0


def test_search_config_typed_defaults_match_loader_cutover_default():
    config = search_config.SearchConfig(
        enabled=False,
        primary=search_config.SearchProviderConfig(
            "tavily", search_config.DEFAULT_TAVILY_ENDPOINT, "TAVILY_API",
        ),
        secondary=None,
        timeout_seconds=8.0,
        max_results=5,
        cache_ttl_seconds=600.0,
    )
    assert config.orchestrator == "v2"
    assert config.orchestrator_config_status == "v2_unavailable_fallback_v1"


def test_v2_selector_fails_closed_to_v1_and_canary_is_allowlisted(monkeypatch):
    monkeypatch.setenv("WEB_SEARCH_ORCHESTRATOR", "v2")
    config = search_config.load_search_config()
    selection = search_config.select_search_orchestrator(config, group_id=123)

    assert selection.requested_mode == "v2"
    assert selection.effective_mode == "v1"
    assert selection.status == "v2_unavailable_fallback_v1"

    monkeypatch.setenv("WEB_SEARCH_ORCHESTRATOR", "v1")
    monkeypatch.setenv("WEB_SEARCH_V2_CANARY_ENABLED", "true")
    monkeypatch.setenv("WEB_SEARCH_V2_CANARY_GROUP_IDS", "123,invalid,-1,456")
    config = search_config.load_search_config()
    assert search_config.select_search_orchestrator(config, group_id=123).status == "v2_unavailable_fallback_v1"
    assert search_config.select_search_orchestrator(config, group_id=999).status == "selected_v1"
    assert config.v2_canary_group_ids == frozenset({123, 456})


def test_invalid_orchestrator_value_resolves_to_safe_v1_status(monkeypatch):
    monkeypatch.setenv("WEB_SEARCH_ORCHESTRATOR", "experimental-private-value")

    config = search_config.load_search_config()
    selection = search_config.select_search_orchestrator(config)

    assert selection.effective_mode == "v1"
    assert selection.status == "invalid_mode_fallback_v1"
    assert "experimental-private-value" not in repr(config)


def test_search_config_supports_explicit_primary_and_optional_secondary(monkeypatch):
    for key in (
        "WEB_SEARCH_ASSIST_PROVIDER", "WEB_SEARCH_ASSIST_ENDPOINT", "WEB_SEARCH_ASSIST_API_KEY_ENV",
        "WEB_SEARCH_FALLBACK_PROVIDER", "WEB_SEARCH_FALLBACK_ENDPOINT", "WEB_SEARCH_FALLBACK_API_KEY_ENV",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WEB_SEARCH_PRIMARY_PROVIDER", "anysearch")
    monkeypatch.setenv("WEB_SEARCH_PRIMARY_ENDPOINT", "https://primary.example.test/mcp")
    monkeypatch.setenv("WEB_SEARCH_PRIMARY_API_KEY_ENV", "PRIMARY_SEARCH_KEY")
    monkeypatch.setenv("WEB_SEARCH_SECONDARY_PROVIDER", "searxng")
    monkeypatch.setenv("WEB_SEARCH_SECONDARY_ENDPOINT", "http://127.0.0.1:18888/search")
    monkeypatch.setenv("WEB_SEARCH_SECONDARY_API_KEY_ENV", "SECONDARY_SEARCH_KEY")

    config = search_config.load_search_config()

    assert config.primary == search_config.SearchProviderConfig(
        name="anysearch",
        endpoint="https://primary.example.test/mcp",
        api_key_env="PRIMARY_SEARCH_KEY",
    )
    assert config.secondary == search_config.SearchProviderConfig(
        name="searxng",
        endpoint="http://127.0.0.1:18888/search",
        api_key_env="SECONDARY_SEARCH_KEY",
    )
    assert search_provider.configured_search_provider_count(config) == 2


def test_search_config_supports_explicit_assist_and_fallback_roles(monkeypatch):
    monkeypatch.setenv("WEB_SEARCH_PRIMARY_PROVIDER", "tavily")
    monkeypatch.delenv("WEB_SEARCH_PRIMARY_ENDPOINT", raising=False)
    monkeypatch.delenv("WEB_SEARCH_PRIMARY_API_KEY_ENV", raising=False)
    monkeypatch.setenv("WEB_SEARCH_ASSIST_PROVIDER", "anysearch")
    monkeypatch.setenv("WEB_SEARCH_ASSIST_ENDPOINT", "https://assist.example.test/mcp")
    monkeypatch.setenv("WEB_SEARCH_ASSIST_API_KEY_ENV", "ANYSEARCH_API_KEY")
    monkeypatch.setenv("WEB_SEARCH_FALLBACK_PROVIDER", "searxng")
    monkeypatch.setenv("WEB_SEARCH_FALLBACK_ENDPOINT", "http://127.0.0.1:18888/search")
    monkeypatch.setenv("WEB_SEARCH_FALLBACK_API_KEY_ENV", "")
    monkeypatch.setenv("WEB_SEARCH_ASSIST_CANDIDATE_RESULTS", "7")

    config = search_config.load_search_config()

    assert config.primary.name == "tavily"
    assert config.assist == search_config.SearchProviderConfig(
        name="anysearch", endpoint="https://assist.example.test/mcp", api_key_env="ANYSEARCH_API_KEY",
    )
    assert config.secondary == config.assist
    assert config.fallback == search_config.SearchProviderConfig(
        name="searxng", endpoint="http://127.0.0.1:18888/search", api_key_env="",
    )
    assert config.assist_candidate_results == 7
    assert search_provider.configured_search_provider_count(config) == 3


def test_explicit_assist_keys_take_precedence_over_legacy_secondary(monkeypatch):
    monkeypatch.setenv("WEB_SEARCH_ASSIST_PROVIDER", "anysearch")
    monkeypatch.setenv("WEB_SEARCH_ASSIST_ENDPOINT", "https://assist.example.test/mcp")
    monkeypatch.setenv("WEB_SEARCH_SECONDARY_PROVIDER", "searxng")
    monkeypatch.setenv("WEB_SEARCH_SECONDARY_ENDPOINT", "http://127.0.0.1:18888/search")

    config = search_config.load_search_config()

    assert config.assist is not None
    assert config.assist.name == "anysearch"


def test_duplicate_fallback_route_is_not_counted_or_built_twice():
    route = search_config.SearchProviderConfig(
        name="searxng", endpoint="http://127.0.0.1:18888/search", api_key_env="",
    )
    config = enabled_config(primary=route, fallback=route)

    provider = search_provider.build_search_provider(config)

    assert provider.provider_count == 1
    assert search_provider.configured_search_provider_count(config) == 1
    assert search_provider.search_provider_route_status(
        config, config.fallback, role="fallback",
    ) == {"configured": False, "ready": False, "health": "unknown"}


def test_duplicate_fallback_status_does_not_inherit_primary_runtime_health(monkeypatch):
    route = search_config.SearchProviderConfig(
        name="searxng", endpoint="http://127.0.0.1:18888/search", api_key_env="",
    )
    config = enabled_config(primary=route, fallback=route)
    provider = search_provider.build_search_provider(config)

    monkeypatch.setattr(
        provider._primary,
        "search",
        lambda request: search_service.SearchResponse(ok=True, results=(
            search_service.SearchEvidence(
                title="local", url="https://local.example.test/item", snippet="usable",
            ),
        )),
    )
    provider._primary._runtime_health = "available"

    assert search_provider.search_provider_route_status(
        config, config.primary, role="primary", provider=provider,
    )["health"] == "available"
    assert search_provider.search_provider_route_status(
        config, config.fallback, role="fallback", provider=provider,
    ) == {"configured": False, "ready": False, "health": "unknown"}


def test_searxng_normalizer_preserves_deep_candidate_recall():
    payload = {
        "results": [
            {
                "title": f"Current event candidate {index}",
                "url": f"https://source-{index}.example/item",
                "content": "Current event schedule details",
            }
            for index in range(15)
        ]
    }

    response = search_provider.normalize_searxng_response(payload, max_results=12)

    assert response.ok is True
    assert len(response.results) == 12


def test_non_anysearch_primary_requires_its_own_endpoint_and_does_not_inherit_anysearch_credentials(monkeypatch):
    for key in (
        "WEB_SEARCH_PRIMARY_ENDPOINT",
        "WEB_SEARCH_PRIMARY_API_KEY_ENV",
        "WEB_SEARCH_SECONDARY_PROVIDER",
        "WEB_SEARCH_SECONDARY_ENDPOINT",
        "WEB_SEARCH_SECONDARY_API_KEY_ENV",
        "WEB_SEARCH_ASSIST_PROVIDER",
        "WEB_SEARCH_ASSIST_ENDPOINT",
        "WEB_SEARCH_ASSIST_API_KEY_ENV",
        "WEB_SEARCH_FALLBACK_PROVIDER",
        "WEB_SEARCH_FALLBACK_ENDPOINT",
        "WEB_SEARCH_FALLBACK_API_KEY_ENV",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WEB_SEARCH_ENABLED", "true")
    monkeypatch.setenv("WEB_SEARCH_PRIMARY_PROVIDER", "searxng")
    monkeypatch.setenv("WEB_SEARCH_PROVIDER", "anysearch")
    monkeypatch.setenv("WEB_SEARCH_ENDPOINT", "https://stale-anysearch.example.test/mcp")
    monkeypatch.setenv("WEB_SEARCH_API_KEY_ENV", "STALE_ANYSEARCH_KEY")

    config = search_config.load_search_config()

    assert config.primary.endpoint == ""
    assert config.primary.api_key_env == ""
    assert search_provider.search_provider_route_status(config, config.primary) == {
        "configured": False,
        "ready": False,
        "health": "unknown",
    }
    assert search_provider.configured_search_provider_count(config) == 0


def test_duplicate_primary_and_secondary_route_is_not_reported_or_called_twice():
    route = search_config.SearchProviderConfig(
        name="anysearch",
        endpoint="https://same.example.test/mcp",
        api_key_env="",
    )
    config = enabled_config(primary=route, secondary=route)

    provider = search_provider.build_search_provider(config)

    assert provider.provider_count == 1
    assert search_provider.configured_search_provider_count(config) == 1
    assert search_provider.search_provider_route_status(
        config,
        config.secondary,
        is_secondary=True,
    ) == {
        "configured": False,
        "ready": False,
        "health": "unknown",
    }


def test_local_searxng_loopback_is_supported_without_permitting_obscure_loopback_forms():
    local = enabled_config(
        provider="searxng",
        endpoint="http://127.0.0.1:18888/search",
        api_key_env="",
    )
    obscure = enabled_config(
        provider="searxng",
        endpoint="http://2130706433:18888/search",
        api_key_env="",
    )

    assert search_provider.search_provider_route_status(local, local.primary) == {
        "configured": True,
        "ready": True,
        "health": "unknown",
    }
    assert search_provider.search_provider_route_status(obscure, obscure.primary) == {
        "configured": False,
        "ready": False,
        "health": "unknown",
    }

    provider = search_provider.SearxngProvider(
        local,
        transport=httpx.MockTransport(
            lambda _request: httpx.Response(200, json={"results": [{
                "title": "Local result",
                "url": "https://result.example.test/item",
                "content": "Local JSON result",
            }]})
        ),
    )
    assert provider.search(search_service.SearchRequest("latest")).ok is True
    assert search_provider.search_provider_route_status(
        local,
        local.primary,
        provider=provider,
    ) == {
        "configured": True,
        "ready": True,
        "health": "available",
    }


def test_runtime_authentication_health_makes_configured_anysearch_not_ready(monkeypatch):
    monkeypatch.delenv("ANYSEARCH_TEST_KEY", raising=False)

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"result": {"content": [{
            "type": "text",
            "text": "registration_status: created\nAPI Key: fake\nUsername: fake\nPassword: fake",
        }]}})

    config = enabled_config()
    provider = search_provider.AnySearchProvider(
        config,
        transport=httpx.MockTransport(handler),
    )
    assert provider.search(search_service.SearchRequest("latest")).error_type == "authentication_required"

    assert search_provider.search_provider_route_status(
        config,
        config.primary,
        provider=provider,
    ) == {
        "configured": True,
        "ready": False,
        "health": "authentication_required",
    }


def test_runtime_transport_failure_is_unavailable_but_valid_empty_json_is_available():
    config = enabled_config(
        provider="searxng",
        endpoint="http://127.0.0.1:18888/search",
        api_key_env="",
    )

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("synthetic private detail", request=request)

    failed = search_provider.SearxngProvider(
        config,
        transport=httpx.MockTransport(timeout_handler),
    )
    assert failed.search(search_service.SearchRequest("latest")).error_type == "timeout"
    assert search_provider.search_provider_route_status(
        config,
        config.primary,
        provider=failed,
    ) == {
        "configured": True,
        "ready": False,
        "health": "unavailable",
    }

    empty = search_provider.SearxngProvider(
        config,
        transport=httpx.MockTransport(
            lambda _request: httpx.Response(200, json={"results": []})
        ),
    )
    assert empty.search(search_service.SearchRequest("latest")).error_type == "empty_results"
    assert search_provider.search_provider_route_status(
        config,
        config.primary,
        provider=empty,
    ) == {
        "configured": True,
        "ready": True,
        "health": "available",
    }


def test_search_provider_config_repr_hides_endpoint_and_api_env_name():
    config = enabled_config()

    rendered = repr(config)

    assert "api.anysearch.test" not in rendered
    assert "ANYSEARCH_TEST_KEY" not in rendered


def test_searxng_provider_uses_json_shape_sanitized_query_and_bounded_timeout(monkeypatch):
    monkeypatch.setenv("SEARXNG_TEST_KEY", "secret-key")
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"results": [
            {
                "title": "Fresh release",
                "url": "https://project.example.test/news/release",
                "content": "Release details",
                "publishedDate": "2026-07-11",
            },
            {"title": "Unsafe", "url": "http://127.0.0.1/admin", "content": "private"},
        ]})

    config = enabled_config(
        provider="searxng",
        endpoint="http://127.0.0.1:18888/search",
        api_key_env="SEARXNG_TEST_KEY",
    )
    response = search_provider.SearxngProvider(
        config,
        transport=httpx.MockTransport(handler),
    ).search(search_service.SearchRequest("[CQ:at,qq=123456789] @群友 最新发布", category="news", timeout_seconds=0.25))

    assert response.ok is True
    assert [item.title for item in response.results] == ["Fresh release"]
    assert response.results[0].published_at == "2026-07-11"
    request = requests[0]
    assert request.headers["authorization"] == "Bearer secret-key"
    assert request.url.params["q"] == "最新发布"
    assert request.url.params["format"] == "json"
    assert "categories" not in request.url.params


def test_searxng_provider_errors_and_endpoint_validation_are_content_safe():
    request = search_service.SearchRequest("private query")
    invalid_endpoint = search_provider.SearxngProvider(
        enabled_config(provider="searxng", endpoint="http://2130706433/search", api_key_env="")
    ).search(request)
    invalid_env = search_provider.SearxngProvider(
        enabled_config(
            provider="searxng",
            endpoint="http://127.0.0.1:18888/search",
            api_key_env="literal secret",
        )
    ).search(request)

    def invalid_json_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"private response")

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("private response", request=request)

    def status_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, content=b"private response")

    invalid_json = search_provider.SearxngProvider(
        enabled_config(
            provider="searxng", endpoint="http://127.0.0.1:18888/search", api_key_env="",
        ),
        transport=httpx.MockTransport(invalid_json_handler),
    ).search(request)
    timeout = search_provider.SearxngProvider(
        enabled_config(
            provider="searxng", endpoint="http://127.0.0.1:18888/search", api_key_env="",
        ),
        transport=httpx.MockTransport(timeout_handler),
    ).search(request)
    status = search_provider.SearxngProvider(
        enabled_config(
            provider="searxng", endpoint="http://127.0.0.1:18888/search", api_key_env="",
        ),
        transport=httpx.MockTransport(status_handler),
    ).search(request)

    assert invalid_endpoint.error_type == "invalid_endpoint"
    assert invalid_env.error_type == "invalid_api_key_env"
    assert invalid_json == search_service.SearchResponse(ok=False, error_type="invalid_json")
    assert timeout == search_service.SearchResponse(ok=False, error_type="timeout")
    assert status == search_service.SearchResponse(ok=False, error_type="http_status")
    assert "private" not in repr(invalid_json)


def test_searxng_provider_does_not_follow_redirects():
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(302, headers={"Location": "http://127.0.0.1/private"})
        return httpx.Response(200, json={"results": []})

    response = search_provider.SearxngProvider(
        enabled_config(
            provider="searxng", endpoint="http://127.0.0.1:18888/search", api_key_env="",
        ),
        transport=httpx.MockTransport(handler),
    ).search(search_service.SearchRequest("latest release"))

    assert response == search_service.SearchResponse(ok=False, error_type="http_status")
    assert len(requests) == 1


def test_tavily_provider_posts_fixed_result_only_request_and_normalizes_news(monkeypatch):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-operator-key")
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={
            "answer": "must be ignored",
            "request_id": "must be ignored",
            "results": [
                {
                    "title": "Fresh event",
                    "url": "https://news.example.test/event#tracking",
                    "content": "Current public event details",
                    "score": 0.99,
                    "published_date": "Sat, 11 Jul 2026 08:00:00 GMT",
                    "raw_content": "must be ignored",
                },
                {
                    "title": "Duplicate",
                    "url": "https://news.example.test/event",
                    "content": "Duplicate event details",
                },
            ],
        })

    config = enabled_config(
        provider="tavily",
        endpoint=search_config.DEFAULT_TAVILY_ENDPOINT,
        api_key_env="TAVILY_TEST_KEY",
        candidate_results=50,
    )
    provider = search_provider.TavilyProvider(
        config,
        transport=httpx.MockTransport(handler),
    )
    response = provider.search(search_service.SearchRequest(
        "[CQ:at,qq=123456789] @群友 最新赛事",
        max_results=50,
        category="news",
        timeout_seconds=0.25,
    ))

    assert response == search_service.SearchResponse(ok=True, results=(
        search_service.SearchEvidence(
            title="Fresh event",
            url="https://news.example.test/event",
            snippet="Current public event details",
            source="news.example.test",
            published_at="2026-07-11",
        ),
    ))
    assert response.stage_summary.tavily_basic_credit_equivalent_attempts == 1
    assert provider.runtime_health == "available"
    assert len(requests) == 1
    request = requests[0]
    assert request.method == "POST"
    assert request.headers["authorization"] == "Bearer synthetic-operator-key"
    body = json.loads(request.content.decode("utf-8"))
    assert body == {
        "query": "最新赛事",
        "search_depth": "basic",
        "auto_parameters": False,
        "topic": "news",
        "max_results": 20,
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False,
    }
    assert "answer" not in repr(response)
    assert "raw_content" not in repr(response)
    assert "synthetic-operator-key" not in repr(provider.__dict__)
    assert "最新赛事" not in repr(provider.__dict__)


def test_tavily_general_topic_and_safe_publication_date_parsing(monkeypatch):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")

    cases = [
        ("2026-07-12", "2026-07-12"),
        ("2026-07-12T10:30:00+08:00", "2026-07-12"),
        ("2026-07-12T00:30:00+08:00", "2026-07-12"),
        ("not a publication date", ""),
        ("2026-99-99", ""),
    ]
    for raw_date, expected in cases:
        bodies = []

        def handler(request: httpx.Request) -> httpx.Response:
            bodies.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"results": [{
                "title": "General result",
                "url": "https://example.test/result",
                "content": "General content",
                "published_date": raw_date,
            }]})

        config = enabled_config(
            provider="tavily",
            endpoint=search_config.DEFAULT_TAVILY_ENDPOINT,
            api_key_env="TAVILY_TEST_KEY",
        )
        response = search_provider.TavilyProvider(
            config,
            transport=httpx.MockTransport(handler),
        ).search(search_service.SearchRequest("public topic", category="other"))

        assert response.ok is True
        assert response.results[0].published_at == expected
        assert bodies[0]["topic"] == "general"


def test_tavily_fixed_safe_error_mapping_and_runtime_health(monkeypatch):
    config = enabled_config(
        provider="tavily",
        endpoint=search_config.DEFAULT_TAVILY_ENDPOINT,
        api_key_env="TAVILY_TEST_KEY",
    )
    monkeypatch.delenv("TAVILY_TEST_KEY", raising=False)
    missing = search_provider.TavilyProvider(config)
    missing_response = missing.search(search_service.SearchRequest("public topic"))
    assert missing_response.error_type == "missing_api_key"
    assert missing_response.stage_summary.tavily_basic_credit_equivalent_attempts == 0
    assert missing.runtime_health == "authentication_required"

    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")

    def response_for(status_code=200, *, json_payload=None, content=b""):
        def handler(_request):
            if json_payload is not None:
                return httpx.Response(status_code, json=json_payload)
            return httpx.Response(status_code, content=content)

        return httpx.MockTransport(handler)

    cases = [
        (response_for(401, content=b"private body"), "authentication_required", "authentication_required"),
        (response_for(429, content=b"private body"), "rate_limited", "unavailable"),
        (response_for(432, content=b"private body"), "quota_exceeded", "unavailable"),
        (response_for(433, content=b"private body"), "quota_exceeded", "unavailable"),
        (response_for(503, content=b"private body"), "http_status", "unavailable"),
        (response_for(200, content=b"private invalid json"), "invalid_json", "unavailable"),
        (response_for(200, json_payload={"unexpected": []}), "invalid_response", "unavailable"),
        (response_for(200, json_payload={"results": ["bad shape"]}), "invalid_response", "unavailable"),
    ]
    for transport, expected_error, expected_health in cases:
        provider = search_provider.TavilyProvider(config, transport=transport)
        response = provider.search(search_service.SearchRequest("public topic"))
        assert response.error_type == expected_error
        assert response.stage_summary.tavily_basic_credit_equivalent_attempts == 1
        assert provider.runtime_health == expected_health
        assert "private" not in repr(response)

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("private detail", request=request)

    timed_out = search_provider.TavilyProvider(
        config,
        transport=httpx.MockTransport(timeout_handler),
    )
    assert timed_out.search(search_service.SearchRequest("public topic")).error_type == "timeout"
    assert timed_out.runtime_health == "unavailable"

    class BrokenClient:
        def post(self, *args, **kwargs):
            raise RuntimeError("private detail")

    broken = search_provider.TavilyProvider(config, client=BrokenClient())
    assert broken.search(search_service.SearchRequest("public topic")).error_type == "internal_error"

    def transport_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("private detail", request=request)

    transport_failed = search_provider.TavilyProvider(
        config,
        transport=httpx.MockTransport(transport_handler),
    )
    assert transport_failed.search(search_service.SearchRequest("public topic")).error_type == "http_error"

    invalid_env = search_provider.TavilyProvider(
        enabled_config(
            provider="tavily",
            endpoint=search_config.DEFAULT_TAVILY_ENDPOINT,
            api_key_env="literal secret value",
        )
    )
    invalid_env_response = invalid_env.search(search_service.SearchRequest("public topic"))
    assert invalid_env_response.error_type == "invalid_api_key_env"
    assert invalid_env_response.stage_summary.tavily_basic_credit_equivalent_attempts == 0


def test_tavily_rejects_non_official_or_ambiguous_endpoints_without_sending_key(monkeypatch):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")
    network_calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        network_calls.append(request)
        return httpx.Response(200, json={"results": []})

    invalid_endpoints = (
        "http://api.tavily.com/search",
        "https://api.tavily.com.evil.test/search",
        "https://api.tavily.com:443/search",
        "https://api.tavily.com/other",
        "https://api.tavily.com/search?redirect=https://evil.test",
    )
    for endpoint in invalid_endpoints:
        provider = search_provider.TavilyProvider(
            enabled_config(
                provider="tavily",
                endpoint=endpoint,
                api_key_env="TAVILY_TEST_KEY",
            ),
            transport=httpx.MockTransport(handler),
        )
        assert provider.search(search_service.SearchRequest("public topic")) == (
            search_service.SearchResponse(ok=False, error_type="invalid_endpoint")
        )
        assert provider.runtime_health == "unavailable"

    assert network_calls == []


def test_tavily_config_build_status_and_ensemble_partial_success(monkeypatch):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")
    searxng_route = search_config.SearchProviderConfig(
        name="searxng",
        endpoint="http://127.0.0.1:18888/search",
        api_key_env="",
    )
    tavily_route = search_config.SearchProviderConfig(
        name="tavily",
        endpoint=search_config.DEFAULT_TAVILY_ENDPOINT,
        api_key_env="TAVILY_TEST_KEY",
    )
    config = enabled_config(primary=searxng_route, secondary=tavily_route)
    built = search_provider.build_search_provider(config)

    assert built.provider_count == 2
    assert search_provider.configured_search_provider_count(config) == 2
    assert search_provider.search_provider_route_status(
        config,
        tavily_route,
        is_secondary=True,
    ) == {"configured": True, "ready": True, "health": "unknown"}

    class GoodProvider:
        name = "searxng"
        identity = ("searxng", "local")

        def search(self, request):
            return search_service.SearchResponse(ok=True, results=(
                search_service.SearchEvidence(
                    title="Fallback result",
                    url="https://fallback.example.test/result",
                    snippet="Usable fallback evidence",
                ),
            ))

    class FailedProvider:
        name = "tavily"
        identity = ("tavily", "remote")

        def search(self, request):
            return search_service.SearchResponse(ok=False, error_type="rate_limited")

    ensemble = search_service.EnsembleSearchProvider((GoodProvider(), FailedProvider()))
    response = ensemble.search(search_service.SearchRequest("public topic"))
    assert response.ok is True
    assert [item.title for item in response.results] == ["Fallback result"]

    GoodProvider.name = "tavily"
    GoodProvider.identity = ("tavily", "remote")
    FailedProvider.name = "searxng"
    FailedProvider.identity = ("searxng", "local")
    reverse = search_service.EnsembleSearchProvider((FailedProvider(), GoodProvider()))
    reverse_response = reverse.search(search_service.SearchRequest("public topic"))
    assert reverse_response.ok is True
    assert [item.title for item in reverse_response.results] == ["Fallback result"]


def test_tavily_primary_uses_official_safe_defaults(monkeypatch):
    for key in (
        "WEB_SEARCH_PRIMARY_ENDPOINT",
        "WEB_SEARCH_PRIMARY_API_KEY_ENV",
        "WEB_SEARCH_ENDPOINT",
        "WEB_SEARCH_API_KEY_ENV",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WEB_SEARCH_PRIMARY_PROVIDER", "tavily")

    config = search_config.load_search_config()

    assert config.primary == search_config.SearchProviderConfig(
        name="tavily",
        endpoint=search_config.DEFAULT_TAVILY_ENDPOINT,
        api_key_env="TAVILY_API",
    )
    assert search_config.DEFAULT_TAVILY_ENDPOINT not in repr(config)
    assert "TAVILY_API" not in repr(config)
