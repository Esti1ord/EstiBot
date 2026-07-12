from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

from qq_hermes_bridge import search_config, search_provider, search_service
from qq_hermes_bridge.search import compat, contracts
from qq_hermes_bridge.search.providers import SearchProvider
from qq_hermes_bridge.search.providers import searxng


def _config(
    *,
    enabled=True,
    endpoint="http://127.0.0.1:18888/search",
    api_key_env="SEARXNG_V2_TEST_KEY",
    timeout_seconds=5.0,
    candidate_results=50,
):
    return search_config.SearchConfig(
        enabled=enabled,
        primary=search_config.SearchProviderConfig(
            name="searxng", endpoint=endpoint, api_key_env=api_key_env,
        ),
        secondary=None,
        timeout_seconds=timeout_seconds,
        max_results=5,
        cache_ttl_seconds=600.0,
        candidate_results=candidate_results,
    )


def _payload():
    return {"results": [{
        "title": "Result",
        "url": "https://example.test/item",
        "content": "Current public information",
        "publishedDate": "2026-07-12",
    }]}


def test_canonical_searxng_module_has_no_runtime_or_legacy_transport_dependency():
    source = Path(searxng.__file__).read_text(encoding="utf-8")
    assert "qq_hermes_bridge.runtime" not in source
    assert "search_service" not in source
    assert "search_provider" not in source
    assert isinstance(searxng.SearxngProvider(_config()), SearchProvider)


@pytest.mark.parametrize(
    ("endpoint", "normalized"),
    (
        ("http://127.0.0.1:18888/search", "http://127.0.0.1:18888/search"),
        ("http://[::1]:18888/search", "http://[::1]:18888/search"),
        ("https://[::1]/search", "https://[::1]/search"),
    ),
)
def test_literal_ipv4_and_ipv6_loopback_endpoints_are_accepted(endpoint, normalized):
    assert searxng.valid_endpoint(endpoint) == normalized


@pytest.mark.parametrize(
    "endpoint",
    (
        "http://localhost:18888/search",
        "http://localhost.:18888/search",
        "http://127.1:18888/search",
        "http://127.0.0.2:18888/search",
        "http://2130706433:18888/search",
        "http://0x7f000001:18888/search",
        "http://0177.0.0.1:18888/search",
        "http://10.0.0.1/search",
        "http://192.168.1.1/search",
        "http://8.8.8.8/search",
        "https://search.example.test/search",
        "http://user:password@127.0.0.1/search",
        "http://127.0.0.1/search#fragment",
        "http://127.0.0.1/search?language=all",
        "http://127.0.0.1/search;private",
        "http://127.0.0.1/first;private/search",
        "http://127.0.0.1:/search",
        "http://[::1]:/search",
        " http://127.0.0.1/search",
        "http://127.0.0.1/search ",
        "http://127.0.0.1/sea\trch",
        "http://127.0.0.1/sea%0arch",
        "http://127.0.0.1/sea%20rch",
        "http://127.0.0.1/sea%ZZrch",
        "http://127.0.0.1:invalid/search",
        "http://::1/search",
        "ftp://127.0.0.1/search",
        "//127.0.0.1/search",
        "http://127.0.0.1/" + ("a" * 1200),
        "",
    ),
)
def test_every_nonliteral_or_unsafe_endpoint_is_rejected_before_dispatch(endpoint):
    calls = []
    provider = searxng.SearxngProvider(
        _config(endpoint=endpoint, api_key_env=""),
        transport=httpx.MockTransport(
            lambda request: calls.append(request) or httpx.Response(200, json=_payload())
        ),
    )
    response = provider.search(contracts.SearchRequest("public topic"))
    assert response.error_type in {"missing_endpoint", "invalid_endpoint"}
    assert calls == []


@pytest.mark.parametrize("key", (None, "synthetic-operator-key"))
def test_canonical_and_legacy_request_headers_timeout_and_normalization_match(monkeypatch, key):
    if key is None:
        monkeypatch.delenv("SEARXNG_V2_TEST_KEY", raising=False)
    else:
        monkeypatch.setenv("SEARXNG_V2_TEST_KEY", key)
    canonical_requests = []
    legacy_requests = []
    canonical = searxng.SearxngProvider(
        _config(candidate_results=8),
        transport=httpx.MockTransport(
            lambda request: canonical_requests.append(request)
            or httpx.Response(200, json=_payload())
        ),
    )
    legacy = search_provider.SearxngProvider(
        _config(candidate_results=8),
        transport=httpx.MockTransport(
            lambda request: legacy_requests.append(request)
            or httpx.Response(200, json=_payload())
        ),
    )
    canonical_response = canonical.search(contracts.SearchRequest(
        "[CQ:at,qq=123456789] @群友 最新赛事",
        max_results=20,
        category="news",
        timeout_seconds=0.25,
        query_variant_id="fallback-1",
        query_purpose="corroboration",
    ))
    legacy_response = legacy.search(search_service.SearchRequest(
        "[CQ:at,qq=123456789] @群友 最新赛事",
        max_results=20,
        category="news",
        timeout_seconds=0.25,
    ))

    canonical_request = canonical_requests[0]
    legacy_request = legacy_requests[0]
    assert canonical_request.url == legacy_request.url
    assert dict(canonical_request.url.params) == {"q": "最新赛事", "format": "json"}
    assert "categories" not in canonical_request.url.params
    assert canonical_request.headers.get("authorization") == legacy_request.headers.get("authorization")
    assert canonical_request.headers["accept"] == legacy_request.headers["accept"] == "application/json"
    assert canonical_request.extensions["timeout"] == legacy_request.extensions["timeout"] == {
        "connect": 0.25, "read": 0.25, "write": 0.25, "pool": 0.25,
    }
    assert legacy_response == compat.v2_response_to_v1(canonical_response)


def test_general_and_news_request_shapes_never_send_categories():
    assert searxng.build_request(contracts.SearchRequest("topic", category="general")) == {
        "q": "topic", "format": "json",
    }
    assert searxng.build_request(contracts.SearchRequest("topic", category="news")) == {
        "q": "topic", "format": "json",
    }


def test_call_time_optional_key_appearance_and_rotation_are_observed(monkeypatch):
    headers = []
    provider = searxng.SearxngProvider(
        _config(),
        transport=httpx.MockTransport(
            lambda request: headers.append(dict(request.headers))
            or httpx.Response(200, json={"results": []})
        ),
    )
    monkeypatch.delenv("SEARXNG_V2_TEST_KEY", raising=False)
    provider.search(contracts.SearchRequest("first"))
    monkeypatch.setenv("SEARXNG_V2_TEST_KEY", "synthetic-first")
    provider.search(contracts.SearchRequest("second"))
    monkeypatch.setenv("SEARXNG_V2_TEST_KEY", "synthetic-rotated")
    provider.search(contracts.SearchRequest("third"))
    monkeypatch.delenv("SEARXNG_V2_TEST_KEY")
    provider.search(contracts.SearchRequest("fourth"))
    assert "authorization" not in headers[0]
    assert headers[1]["authorization"] == "Bearer synthetic-first"
    assert headers[2]["authorization"] == "Bearer synthetic-rotated"
    assert "authorization" not in headers[3]
    assert not hasattr(provider, "_api_key")


def test_canonical_and_legacy_preserve_sanitize_before_outbound_bound_order():
    canonical_requests = []
    legacy_requests = []
    private_prefix = "[CQ:at," + ("x" * 230) + "]"
    canonical = searxng.SearxngProvider(
        _config(api_key_env=""),
        transport=httpx.MockTransport(
            lambda request: canonical_requests.append(request)
            or httpx.Response(200, json={"results": []})
        ),
    )
    legacy = search_provider.SearxngProvider(
        _config(api_key_env=""),
        transport=httpx.MockTransport(
            lambda request: legacy_requests.append(request)
            or httpx.Response(200, json={"results": []})
        ),
    )
    canonical.search(contracts.SearchRequest(private_prefix + " public topic"))
    legacy.search(search_service.SearchRequest(private_prefix + " public topic"))
    assert canonical_requests[0].url.params["q"] == "public topic"
    assert legacy_requests[0].url.params["q"] == "public topic"


def test_normalizer_bounds_first_fifty_deduplicates_and_discards_provider_trust_flags():
    invalid = [{
        "title": f"Invalid {index}", "url": "http://127.0.0.1/private", "content": "private",
    } for index in range(50)]
    after_inspection_bound = {
        "title": "Too late", "url": "https://late.example/item", "content": "ignored",
    }
    assert searxng.normalize_response(
        {"results": [*invalid, after_inspection_bound]}, max_results=50,
    ).error_type == "empty_results"

    spoof = contracts.Evidence(
        title="Spoof", url="https://spoof.example/item", snippet="spoof",
        provenance=(contracts.EvidenceProvenance(
            provider_key="spoof", role="primary", query_variant_id="spoof",
            query_purpose="date", provider_rank=1, provider_score=1.0,
            retrieved_at=datetime.now(timezone.utc),
            date_constraint_applied=True, domain_constraint_applied=True, cached=True,
        ),),
        page_verification=contracts.PageVerification(status="verified", excerpt="spoof"),
        original_source=True,
    )
    payload = {"results": [spoof, {
        "title": "Safe",
        "url": "https://safe.example/item",
        "content": "bounded",
        "source": "spoof.example",
        "provenance": ["spoof"],
        "page_verification": {"status": "verified"},
        "original_source": True,
        "provider_rank": 1,
        "date_pinned_retrieval": True,
    }, {
        "title": "Duplicate", "url": "https://safe.example/item", "content": "duplicate",
    }, {
        "title": "Whitespace URL", "url": " https://unsafe.example/item", "content": "bad",
    }, {
        "title": "Fragment URL", "url": "https://unsafe.example/item#fragment", "content": "bad",
    }, {
        "title": "Control URL", "url": "https://unsafe.example/item\x7f", "content": "bad",
    }, {
        "title": "Encoded Control URL", "url": "https://unsafe.example/item%0a", "content": "bad",
    }, {
        "title": "Malformed Escape URL", "url": "https://unsafe.example/item%ZZ", "content": "bad",
    }]}
    response = searxng.normalize_response(payload, max_results=10)
    assert response.ok is True
    assert len(response.results) == 1
    item = response.results[0]
    assert item.source == "safe.example"
    assert item.provenance == ()
    assert item.page_verification == contracts.PageVerification()
    assert item.original_source is False


@pytest.mark.parametrize(
    ("kind", "expected_error", "health"),
    (
        ("timeout", "timeout", "unavailable"),
        ("http_error", "http_error", "unavailable"),
        ("exception", "internal_error", "unavailable"),
        ("status", "http_status", "unavailable"),
        ("json", "invalid_json", "unavailable"),
        ("shape", "invalid_response", "unavailable"),
        ("empty", "empty_results", "available"),
    ),
)
def test_fixed_error_and_health_matrix_is_content_safe(kind, expected_error, health):
    def handler(request):
        if kind == "timeout":
            raise httpx.ReadTimeout("private detail", request=request)
        if kind == "http_error":
            raise httpx.ReadError("private detail", request=request)
        if kind == "exception":
            raise RuntimeError("private detail")
        if kind == "status":
            return httpx.Response(503, content=b"private body")
        if kind == "json":
            return httpx.Response(200, content=b"private body")
        if kind == "shape":
            return httpx.Response(200, json={"private": "body"})
        return httpx.Response(200, json={"results": []})

    provider = searxng.SearxngProvider(
        _config(api_key_env=""), transport=httpx.MockTransport(handler),
    )
    response = provider.search(contracts.SearchRequest("private query"))
    assert response.error_type == expected_error
    assert provider.runtime_health == health
    assert "private" not in repr(response)


@pytest.mark.parametrize(
    ("config_change", "search_request", "expected_error"),
    (
        ({"enabled": False}, contracts.SearchRequest("topic"), "disabled"),
        ({"route_enabled": False}, contracts.SearchRequest("topic"), "unsupported_provider"),
        ({"route_name": "unsupported"}, contracts.SearchRequest("topic"), "unsupported_provider"),
        ({"endpoint": ""}, contracts.SearchRequest("topic"), "missing_endpoint"),
        ({"endpoint": "https://search.example.test/search"}, contracts.SearchRequest("topic"), "invalid_endpoint"),
        ({}, contracts.SearchRequest("[CQ:at,qq=123456789] @member"), "empty_sanitized_query"),
        ({"api_key_env": "literal secret"}, contracts.SearchRequest("topic"), "invalid_api_key_env"),
    ),
)
def test_predispatch_error_matrix_keeps_unknown_health_and_makes_no_request(
    config_change, search_request, expected_error,
):
    config = _config(
        enabled=config_change.get("enabled", True),
        endpoint=config_change.get("endpoint", "http://127.0.0.1:18888/search"),
        api_key_env=config_change.get("api_key_env", ""),
    )
    config = replace(config, primary=replace(
        config.primary,
        name=config_change.get("route_name", "searxng"),
        enabled=config_change.get("route_enabled", True),
    ))
    calls = []
    provider = searxng.SearxngProvider(
        config,
        transport=httpx.MockTransport(
            lambda outbound: calls.append(outbound) or httpx.Response(200, json=_payload())
        ),
    )
    response = provider.search(search_request)
    assert response.error_type == expected_error
    assert provider.runtime_health == "unknown"
    assert calls == []


def test_success_sets_available_health_and_preserves_safe_publication_fields():
    provider = searxng.SearxngProvider(
        _config(api_key_env=""),
        transport=httpx.MockTransport(lambda _request: httpx.Response(200, json=_payload())),
    )
    response = provider.search(contracts.SearchRequest("topic"))
    assert response.ok is True
    assert provider.runtime_health == "available"
    assert len(response.results) == 1
    item = response.results[0]
    assert item.title == "Result"
    assert item.snippet == "Current public information"
    assert item.source == "example.test"
    assert item.published_at == "2026-07-12"


def test_default_client_disables_proxy_inheritance_and_redirects(monkeypatch):
    constructed = []
    requests = []

    class LocalClient:
        def __init__(self, **kwargs):
            constructed.append(kwargs)

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def get(self, endpoint, **kwargs):
            requests.append((endpoint, kwargs))
            return httpx.Response(200, json={"results": []})

    monkeypatch.setattr(searxng.httpx, "Client", LocalClient)
    response = searxng.SearxngProvider(_config(api_key_env="")).search(
        contracts.SearchRequest("public topic")
    )
    assert response.error_type == "empty_results"
    assert constructed == [{"trust_env": False, "transport": None}]
    assert requests[0][1]["follow_redirects"] is False


@pytest.mark.parametrize("invalid_timeout", (float("nan"), float("inf"), float("-inf"), "invalid"))
def test_compat_adapter_preserves_config_timeout_for_invalid_overrides(invalid_timeout):
    seen = []

    class RecordingClient:
        def get(self, endpoint, **kwargs):
            seen.append(kwargs)
            return httpx.Response(200, json={"results": []})

    provider = search_provider.SearxngProvider(
        _config(timeout_seconds=30.0, api_key_env=""), client=RecordingClient(),
    )
    provider.search(search_service.SearchRequest("public topic", timeout_seconds=invalid_timeout))
    assert seen[0]["timeout"] == 30.0
    assert seen[0]["follow_redirects"] is False


@pytest.mark.parametrize(("status", "error_type"), [
    (401, "authentication_required"),
    (429, "rate_limited"),
    (432, "quota_exceeded"),
    (433, "quota_exceeded"),
    (503, "http_status"),
])
def test_http_statuses_preserve_circuit_failure_classes(monkeypatch, status, error_type):
    monkeypatch.setenv("SEARXNG_V2_TEST_KEY", "fake-operator-key")
    provider = searxng.SearxngProvider(
        _config(api_key_env="SEARXNG_V2_TEST_KEY"),
        transport=httpx.MockTransport(lambda _request: httpx.Response(status)),
    )
    assert provider.search(contracts.SearchRequest("public topic")).error_type == error_type


def test_v1_adapter_preserves_historical_generic_http_status(monkeypatch):
    monkeypatch.setenv("SEARXNG_V2_TEST_KEY", "fake-operator-key")
    provider = search_provider.SearxngProvider(
        _config(api_key_env="SEARXNG_V2_TEST_KEY"),
        transport=httpx.MockTransport(lambda _request: httpx.Response(429)),
    )
    assert provider.search(search_service.SearchRequest("public topic")).error_type == "http_status"


def test_legacy_exports_are_lossless_explicit_v2_adapters():
    payload = _payload()
    canonical = searxng.normalize_response(payload, max_results=7)
    legacy = search_provider.normalize_searxng_response(payload, max_results=7)
    assert legacy == compat.v2_response_to_v1(canonical)
    assert legacy.stage_summary == search_service.SearchStageSummary()
    assert search_provider._valid_endpoint(
        "http://[::1]:18888/search", allow_loopback=True,
    ) == searxng.valid_endpoint("http://[::1]:18888/search")


def test_factory_keeps_late_bound_legacy_seam_and_status_uses_canonical_identity(monkeypatch):
    built_routes = []

    class PatchedSearxng:
        name = "searxng"

        def __init__(self, config, *, route):
            built_routes.append(route)
            self.identity = searxng.route_identity(route)
            self.route_config = route
            self.runtime_health = "unknown"

        def search(self, request):
            return search_service.SearchResponse(ok=False, error_type="empty_results")

    monkeypatch.setattr(search_provider, "SearxngProvider", PatchedSearxng)
    provider = search_provider.build_search_provider(_config(api_key_env=""))
    assert provider.provider_count == 1
    assert built_routes == [_config(api_key_env="").primary]

    public_route = search_config.SearchProviderConfig(
        name="searxng", endpoint="https://search.example.test/search", api_key_env="",
    )
    assert search_provider.search_provider_route_status(
        _config(api_key_env=""), public_route,
    ) == {"configured": False, "ready": False, "health": "unknown"}


@pytest.mark.parametrize(
    ("endpoint", "api_key_env"),
    (
        ("https://search.example.test/search", ""),
        ("http://127.0.0.1:/search", ""),
        ("http://127.0.0.1:18888/search", "literal secret"),
    ),
)
def test_invalid_searxng_routes_are_consistently_unconfigured_and_not_built(
    endpoint, api_key_env,
):
    config = _config(endpoint=endpoint, api_key_env=api_key_env)
    provider = search_provider.build_search_provider(config)
    assert provider.provider_count == 0
    assert search_provider.configured_search_provider_count(config) == 0
    assert search_provider.search_provider_route_status(config, config.primary) == {
        "configured": False, "ready": False, "health": "unknown",
    }


def test_legacy_provider_module_contains_no_provider_transport_or_parser_implementation():
    source = Path(search_provider.__file__).read_text(encoding="utf-8")
    assert "httpx.Client(" not in source
    assert "response.json()" not in source
    assert "client.get(" not in source
    assert "client.post(" not in source
    assert "urlparse(" not in source
    assert "ipaddress" not in source
    assert "socket" not in source
    assert "raw_results" not in source
