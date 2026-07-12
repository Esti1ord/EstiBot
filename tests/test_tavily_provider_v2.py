import json
from dataclasses import replace
from pathlib import Path

import httpx
import pytest

from qq_hermes_bridge import search_config
from qq_hermes_bridge.search import contracts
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
        assist=None,
        timeout_seconds=timeout_seconds,
        max_results=5,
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
