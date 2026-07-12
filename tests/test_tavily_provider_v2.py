import json
from dataclasses import replace
from pathlib import Path

import httpx
import pytest

from qq_hermes_bridge import search_config, search_provider, search_service
from qq_hermes_bridge.search import compat, contracts
from qq_hermes_bridge.search.providers import SearchProvider
from qq_hermes_bridge.search.providers import tavily


def _config(
    *,
    endpoint=search_config.DEFAULT_TAVILY_ENDPOINT,
    api_key_env="TAVILY_TEST_KEY",
    timeout_seconds=5.0,
):
    return search_config.SearchConfig(
        enabled=True,
        primary=search_config.SearchProviderConfig(
            name="tavily",
            endpoint=endpoint,
            api_key_env=api_key_env,
        ),
        secondary=None,
        timeout_seconds=timeout_seconds,
        max_results=5,
        cache_ttl_seconds=600.0,
        candidate_results=50,
    )


def test_canonical_tavily_module_has_no_runtime_or_legacy_transport_dependency():
    source = Path(tavily.__file__).read_text(encoding="utf-8")
    assert "qq_hermes_bridge.runtime" not in source
    assert "search_service" not in source
    assert "search_provider" not in source


def _capture_request(monkeypatch, *, category):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-operator-key")
    captured = []

    def handler(request):
        captured.append(request)
        return httpx.Response(200, json={"results": []})

    provider = tavily.TavilyProvider(
        _config(), transport=httpx.MockTransport(handler)
    )
    assert isinstance(provider, SearchProvider)
    response = provider.search(contracts.SearchRequest(
        "[CQ:at,qq=123456789] @群友 最新赛事",
        max_results=50,
        category=category,
        timeout_seconds=0.25,
        query_variant_id="date-1",
        query_purpose="date",
    ))
    assert response.error_type == "empty_results"
    assert response.execution_summary.tavily_basic_credit_equivalent_attempts == 1
    return captured[0]


@pytest.mark.parametrize("category,topic", [("general", "general"), ("news", "news")])
def test_canonical_tavily_request_bytes_headers_and_timeout_match_legacy(monkeypatch, category, topic):
    canonical_request = _capture_request(monkeypatch, category=category)
    legacy_captured = []

    def legacy_handler(request):
        legacy_captured.append(request)
        return httpx.Response(200, json={"results": []})

    legacy = search_provider.TavilyProvider(
        _config(), transport=httpx.MockTransport(legacy_handler)
    )
    legacy.search(search_service.SearchRequest(
        "[CQ:at,qq=123456789] @群友 最新赛事",
        max_results=50,
        category=category,
        timeout_seconds=0.25,
    ))
    legacy_request = legacy_captured[0]

    expected_body = {
        "query": "最新赛事",
        "search_depth": "basic",
        "auto_parameters": False,
        "topic": topic,
        "max_results": 20,
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False,
    }
    assert canonical_request.content == legacy_request.content
    assert canonical_request.content == json.dumps(
        expected_body, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    assert json.loads(canonical_request.content) == expected_body
    assert canonical_request.headers["accept"] == legacy_request.headers["accept"] == "application/json"
    assert canonical_request.headers["authorization"] == legacy_request.headers["authorization"]
    assert canonical_request.headers["content-type"] == legacy_request.headers["content-type"]
    assert canonical_request.extensions["timeout"] == legacy_request.extensions["timeout"] == {
        "connect": 0.25,
        "read": 0.25,
        "write": 0.25,
        "pool": 0.25,
    }


def test_canonical_tavily_reads_key_at_call_time_and_normalizes_without_trusting_flags(monkeypatch):
    monkeypatch.delenv("TAVILY_TEST_KEY", raising=False)
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"results": [{
            "title": "Fresh event",
            "url": "https://news.example.test/event#tracking",
            "content": "Current public event details",
            "published_date": "2026-07-12T00:30:00+08:00",
            "provider_ids": ["spoofed"],
            "provider_rank": 1,
            "date_pinned_retrieval": True,
            "page_fetched": True,
            "original_source": True,
        }]})

    provider = tavily.TavilyProvider(_config(), transport=httpx.MockTransport(handler))
    first = provider.search(contracts.SearchRequest("public topic"))
    assert first.error_type == "missing_api_key"
    assert first.execution_summary.tavily_basic_credit_equivalent_attempts == 0
    assert requests == []

    monkeypatch.setenv("TAVILY_TEST_KEY", "rotated-key")
    second = provider.search(contracts.SearchRequest("public topic"))
    assert second.ok is True
    assert second.execution_summary.tavily_basic_credit_equivalent_attempts == 1
    assert second.results[0].published_at == "2026-07-12"
    assert second.results[0].provenance == ()
    assert second.results[0].page_verification.status == "not_attempted"
    assert second.results[0].original_source is False
    assert requests[0].headers["authorization"] == "Bearer rotated-key"
    assert provider.runtime_health == "available"

    monkeypatch.setenv("TAVILY_TEST_KEY", "second-rotated-key")
    third = provider.search(contracts.SearchRequest("public topic"))
    assert third.ok is True
    assert requests[1].headers["authorization"] == "Bearer second-rotated-key"


@pytest.mark.parametrize("endpoint", (
    "",
    "http://api.tavily.com/search",
    "https://api.tavily.com.evil.test/search",
    "https://api.tavily.com:443/search",
    "https://api.tavily.com/search/",
    "https://api.tavily.com/other",
    "https://api.tavily.com/search?redirect=https://evil.test",
    "https://api.tavily.com/search#fragment",
    "https://user:pass@api.tavily.com/search",
))
def test_canonical_tavily_rejects_every_non_exact_key_destination_before_dispatch(monkeypatch, endpoint):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")
    requests = []
    provider = tavily.TavilyProvider(
        _config(endpoint=endpoint),
        transport=httpx.MockTransport(lambda request: requests.append(request)),
    )
    response = provider.search(contracts.SearchRequest("public topic"))
    assert response.error_type == ("missing_endpoint" if not endpoint else "invalid_endpoint")
    assert response.execution_summary.tavily_basic_credit_equivalent_attempts == 0
    assert requests == []
    assert provider.runtime_health == "unavailable"


@pytest.mark.parametrize("failure,error_type", (
    ("timeout", "timeout"),
    ("transport", "http_error"),
    ("unexpected", "internal_error"),
))
def test_canonical_tavily_retains_dispatched_attempt_on_transport_failures(monkeypatch, failure, error_type):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")

    def handler(request):
        if failure == "timeout":
            raise httpx.ReadTimeout("private detail", request=request)
        if failure == "transport":
            raise httpx.ConnectError("private detail", request=request)
        raise RuntimeError("private detail")

    provider = tavily.TavilyProvider(_config(), transport=httpx.MockTransport(handler))
    response = provider.search(contracts.SearchRequest("private query"))
    assert response.error_type == error_type
    assert response.execution_summary.tavily_basic_credit_equivalent_attempts == 1
    assert provider.runtime_health == "unavailable"
    assert "private" not in repr(response)


@pytest.mark.parametrize(
    "status_code,payload,error_type,health",
    (
        (401, None, "authentication_required", "authentication_required"),
        (429, None, "rate_limited", "unavailable"),
        (432, None, "quota_exceeded", "unavailable"),
        (433, None, "quota_exceeded", "unavailable"),
        (503, None, "http_status", "unavailable"),
        (200, "invalid-json", "invalid_json", "unavailable"),
        (200, {"unexpected": []}, "invalid_response", "unavailable"),
        (200, {"results": ["bad shape"]}, "invalid_response", "unavailable"),
        (200, {"results": []}, "empty_results", "available"),
    ),
)
def test_canonical_tavily_http_json_shape_empty_error_and_health_matrix(
    monkeypatch, status_code, payload, error_type, health
):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")

    def handler(_request):
        if payload == "invalid-json":
            return httpx.Response(status_code, content=b"private invalid body")
        if payload is None:
            return httpx.Response(status_code, content=b"private body")
        return httpx.Response(status_code, json=payload)

    provider = tavily.TavilyProvider(
        _config(), transport=httpx.MockTransport(handler)
    )
    response = provider.search(contracts.SearchRequest("private query"))
    assert response.error_type == error_type
    assert response.execution_summary.tavily_basic_credit_equivalent_attempts == 1
    assert provider.runtime_health == health
    assert "private" not in repr(response)


def test_canonical_tavily_pre_dispatch_error_matrix_keeps_zero_attempts(monkeypatch):
    monkeypatch.delenv("TAVILY_TEST_KEY", raising=False)
    cases = (
        (
            replace(_config(), enabled=False),
            contracts.SearchRequest("public topic"),
            "disabled",
            "unknown",
        ),
        (
            _config(api_key_env="literal secret value"),
            contracts.SearchRequest("public topic"),
            "invalid_api_key_env",
            "unavailable",
        ),
        (
            _config(),
            contracts.SearchRequest("public topic"),
            "missing_api_key",
            "authentication_required",
        ),
        (
            _config(),
            contracts.SearchRequest("[CQ:at,qq=123456789] @群友"),
            "empty_sanitized_query",
            "unknown",
        ),
    )
    for config, request, error_type, health in cases:
        provider = tavily.TavilyProvider(config)
        response = provider.search(request)
        assert response.error_type == error_type
        assert response.execution_summary.tavily_basic_credit_equivalent_attempts == 0
        assert provider.runtime_health == health


def test_canonical_tavily_internal_client_disables_environment_proxy_inheritance(monkeypatch):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")
    constructed = []
    posted = []

    class LocalClient:
        def __init__(self, **kwargs):
            constructed.append(kwargs)

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def post(self, endpoint, **kwargs):
            posted.append((endpoint, kwargs))
            return httpx.Response(200, json={"results": []})

    monkeypatch.setattr(tavily.httpx, "Client", LocalClient)
    response = tavily.TavilyProvider(_config()).search(
        contracts.SearchRequest("public topic")
    )
    assert response.error_type == "empty_results"
    assert constructed == [{"trust_env": False, "transport": None}]
    assert posted[0][1]["follow_redirects"] is False


def test_legacy_tavily_exports_are_lossless_explicit_v2_adapters(monkeypatch):
    request = search_service.SearchRequest(
        "public topic", max_results=7, category="news", timeout_seconds=0.5
    )
    assert search_provider.build_tavily_request(request) == tavily.build_request(
        compat.v1_request_to_v2(request)
    )
    payload = {"results": [{
        "title": "Title",
        "url": "https://example.test/result",
        "content": "Snippet",
        "published_date": "2026-07-12",
    }]}
    canonical = tavily.normalize_response(payload, max_results=7)
    legacy = search_provider.normalize_tavily_response(payload, max_results=7)
    assert legacy == compat.v2_response_to_v1(canonical)
    assert legacy.stage_summary == search_service.SearchStageSummary()

    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")
    provider = search_provider.TavilyProvider(
        _config(), transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    )
    response = provider.search(request)
    assert response.stage_summary.tavily_basic_credit_equivalent_attempts == 1
    assert provider.identity == tavily.route_identity(_config().primary)


def test_legacy_adapter_preserves_sanitize_then_bound_order(monkeypatch):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")
    captured = []

    def handler(request):
        captured.append(json.loads(request.content))
        return httpx.Response(200, json={"results": []})

    private_prefix = "[CQ:at," + ("x" * 230) + "]"
    provider = search_provider.TavilyProvider(
        _config(), transport=httpx.MockTransport(handler)
    )
    provider.search(search_service.SearchRequest(private_prefix + " public topic"))
    assert captured[0]["query"] == "public topic"


def test_canonical_adapter_preserves_sanitize_then_bound_order(monkeypatch):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")
    captured = []

    def handler(request):
        captured.append(json.loads(request.content))
        return httpx.Response(200, json={"results": []})

    private_prefix = "[CQ:at," + ("x" * 230) + "]"
    provider = tavily.TavilyProvider(
        _config(), transport=httpx.MockTransport(handler)
    )
    provider.search(contracts.SearchRequest(private_prefix + " public topic"))
    assert captured[0]["query"] == "public topic"


@pytest.mark.parametrize("invalid_timeout", (float("nan"), float("inf"), float("-inf"), "invalid"))
def test_compat_adapter_preserves_config_timeout_for_invalid_overrides(monkeypatch, invalid_timeout):
    monkeypatch.setenv("TAVILY_TEST_KEY", "synthetic-key")
    seen = []

    class RecordingClient:
        def post(self, endpoint, **kwargs):
            seen.append(kwargs)
            return httpx.Response(200, json={"results": []})

    provider = search_provider.TavilyProvider(
        _config(timeout_seconds=30.0), client=RecordingClient()
    )
    provider.search(search_service.SearchRequest(
        "public topic", timeout_seconds=invalid_timeout
    ))
    assert seen[0]["timeout"] == 30.0
    assert seen[0]["follow_redirects"] is False


def test_factory_keeps_legacy_monkeypatch_seam_but_status_uses_canonical_identity(monkeypatch):
    built_routes = []

    class PatchedTavily:
        name = "tavily"

        def __init__(self, config, *, route):
            built_routes.append(route)
            self.identity = tavily.route_identity(route)
            self.route_config = route
            self.runtime_health = "unknown"

        def search(self, request):
            return search_service.SearchResponse(ok=False, error_type="empty_results")

    monkeypatch.setattr(search_provider, "TavilyProvider", PatchedTavily)
    provider = search_provider.build_search_provider(_config())
    assert provider.provider_count == 1
    assert built_routes == [_config().primary]

    fragment_route = search_config.SearchProviderConfig(
        name="tavily",
        endpoint=search_config.DEFAULT_TAVILY_ENDPOINT + "#fragment",
        api_key_env="TAVILY_TEST_KEY",
    )
    assert search_provider.search_provider_route_status(
        _config(), fragment_route
    ) == {"configured": False, "ready": False, "health": "unknown"}
