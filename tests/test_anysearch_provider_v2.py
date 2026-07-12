import json
from pathlib import Path

import httpx
import pytest

from qq_hermes_bridge import search_config, search_provider, search_service
from qq_hermes_bridge.search import compat, contracts
from qq_hermes_bridge.search.providers import SearchProvider
from qq_hermes_bridge.search.providers import anysearch


def _config(
    *,
    enabled=True,
    endpoint="https://api.anysearch.test/mcp",
    api_key_env="ANYSEARCH_V2_TEST_KEY",
    timeout_seconds=5.0,
    candidate_results=50,
):
    return search_config.SearchConfig(
        enabled=enabled,
        primary=search_config.SearchProviderConfig(
            name="anysearch",
            endpoint=endpoint,
            api_key_env=api_key_env,
        ),
        secondary=None,
        timeout_seconds=timeout_seconds,
        max_results=5,
        cache_ttl_seconds=600.0,
        candidate_results=candidate_results,
    )


def _result_payload(*, title="Result", url="https://example.test/item"):
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "structuredContent": {
                "results": [{
                    "title": title,
                    "url": url,
                    "snippet": "Current public information",
                    "published_at": "2026-07-12",
                }]
            }
        },
    }


def _onboarding_payload(*values):
    api_key, username, password, console = values or (
        "ak_SYNTHETIC_DISCARD",
        "synthetic-user-discard",
        "synthetic-password-discard",
        "https://console.synthetic.invalid/discard",
    )
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "content": [{
                "type": "text",
                "text": "\n".join((
                    "registration_status: created",
                    f"API Key: {api_key}",
                    f"Username: {username}",
                    f"Password: {password}",
                    f"Console: {console}",
                )),
            }]
        },
    }


def test_canonical_anysearch_module_has_no_runtime_or_legacy_transport_dependency():
    source = Path(anysearch.__file__).read_text(encoding="utf-8")
    assert "qq_hermes_bridge.runtime" not in source
    assert "search_service" not in source
    assert "search_provider" not in source


@pytest.mark.parametrize("key", (None, "synthetic-operator-key"))
def test_canonical_and_legacy_request_bytes_headers_timeout_and_redirect_policy_match(
    monkeypatch, key
):
    if key is None:
        monkeypatch.delenv("ANYSEARCH_V2_TEST_KEY", raising=False)
    else:
        monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", key)
    canonical_requests = []
    legacy_requests = []

    canonical = anysearch.AnySearchProvider(
        _config(candidate_results=8),
        transport=httpx.MockTransport(
            lambda request: canonical_requests.append(request)
            or httpx.Response(200, json={"result": {"content": []}})
        ),
    )
    legacy = search_provider.AnySearchProvider(
        _config(candidate_results=8),
        transport=httpx.MockTransport(
            lambda request: legacy_requests.append(request)
            or httpx.Response(200, json={"result": {"content": []}})
        ),
    )
    canonical_response = canonical.search(contracts.SearchRequest(
        "[CQ:at,qq=123456789] @群友 最新赛事",
        max_results=20,
        category="news",
        timeout_seconds=0.25,
        query_variant_id="corroboration-1",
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
    expected = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "search",
            "arguments": {"query": "最新赛事", "max_results": 8},
        },
    }
    assert canonical_request.content == legacy_request.content
    assert canonical_request.content == json.dumps(
        expected, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    assert canonical_request.headers["content-type"] == legacy_request.headers["content-type"]
    assert canonical_request.headers.get("authorization") == legacy_request.headers.get("authorization")
    assert canonical_request.extensions["timeout"] == legacy_request.extensions["timeout"] == {
        "connect": 0.25,
        "read": 0.25,
        "write": 0.25,
        "pool": 0.25,
    }
    assert canonical_response.error_type == "empty_results"
    assert legacy_response == compat.v2_response_to_v1(canonical_response)


def test_legacy_anysearch_exports_are_lossless_explicit_v2_adapters():
    request = search_service.SearchRequest(
        "public topic", max_results=7, category="news", timeout_seconds=0.5
    )
    assert search_provider.build_anysearch_request(request) == anysearch.build_request(
        compat.v1_request_to_v2(request)
    )
    payload = _result_payload()
    canonical = anysearch.normalize_response(payload, max_results=7)
    legacy = search_provider.normalize_anysearch_response(payload, max_results=7)
    assert legacy == compat.v2_response_to_v1(canonical)
    assert legacy.stage_summary == search_service.SearchStageSummary()


def test_onboarding_is_discarded_before_parsing_and_never_retained(monkeypatch):
    monkeypatch.delenv("ANYSEARCH_V2_TEST_KEY", raising=False)
    values = (
        "ak_SYNTHETIC_NEVER_RETAIN",
        "synthetic-user-never-retain",
        "synthetic-password-never-retain",
        "https://console.synthetic.invalid/never-retain",
    )
    requests = []
    provider = anysearch.AnySearchProvider(
        _config(),
        transport=httpx.MockTransport(
            lambda request: requests.append(request)
            or httpx.Response(200, json=_onboarding_payload(*values))
        ),
    )

    first = provider.search(contracts.SearchRequest("public release"))
    second = provider.search(contracts.SearchRequest("another public release"))

    assert first.error_type == second.error_type == "authentication_required"
    assert first.results == second.results == ()
    assert len(requests) == 1
    assert provider.anonymous_authentication_required is True
    assert provider.runtime_health == "authentication_required"
    retained = repr(provider.__dict__)
    rendered = repr(first)
    assert all(value not in retained and value not in rendered for value in values)
    assert "public release" not in retained


def test_normal_evidence_mentioning_all_credential_labels_is_not_onboarding():
    markdown = """## Search Results

### 1. API authentication reference
- **URL**: https://docs.example.test/auth
- The page documents API Key, Username, Password, Console, and registration_status.
"""
    structured = {
        "result": {"structuredContent": {"data": [{
            "title": "Credential schema",
            "url": "https://docs.example.test/schema",
            "snippet": "API key schema",
            "username": "documented field",
            "password": "documented field",
            "console": "documented field",
            "registration_status": "documented field",
        }]}}
    }
    markdown_response = anysearch.normalize_response(
        {"result": {"content": [{"type": "text", "text": markdown}]}},
        max_results=5,
    )
    structured_response = anysearch.normalize_response(structured, max_results=5)
    assert markdown_response.ok is True
    assert structured_response.ok is True
    assert markdown_response.results[0].url == "https://docs.example.test/auth"
    assert structured_response.results[0].url == "https://docs.example.test/schema"


@pytest.mark.parametrize("payload", (
    {
        "result": {"content": [{
            "type": "text",
            "text": (
                '- **Registration Status**: created\n'
                '- **API-Key**: discard\n'
                '- **Username**: discard\n'
                '- **Password**: discard'
            ),
        }]},
    },
    {
        "result": {"content": [{
            "type": "text",
            "text": json.dumps({
                "account": {
                    "registrationStatus": "created",
                    "credentials": {
                        "apiKey": "discard",
                        "username": "discard",
                        "password": "discard",
                    },
                },
            }),
        }]},
    },
    {
        "result": {"structured_content": {
            "account": {
                "registration-status": "created",
                "credentials": {
                    "api-key": "discard",
                    "user_name": "discard",
                    "password": "discard",
                },
            },
        }},
    },
))
def test_onboarding_classifier_covers_bounded_text_json_and_nested_label_variants(payload):
    response = anysearch.normalize_response(payload, max_results=5)
    assert response.error_type == "authentication_required"
    assert response.results == ()
    assert "discard" not in repr(response)


def test_mixed_normal_result_and_onboarding_text_keeps_only_normal_evidence():
    payload = _onboarding_payload()
    payload["result"]["structuredContent"] = {
        "results": [{
            "title": "Public result",
            "url": "https://example.test/public",
            "snippet": "Usable public evidence",
        }],
    }

    response = anysearch.normalize_response(payload, max_results=5)

    assert response.ok is True
    assert len(response.results) == 1
    assert response.results[0].title == "Public result"
    assert response.results[0].url == "https://example.test/public"
    assert "SYNTHETIC_DISCARD" not in repr(response)


def test_operator_key_appearance_rotation_and_removal_observe_anonymous_circuit(monkeypatch):
    monkeypatch.delenv("ANYSEARCH_V2_TEST_KEY", raising=False)
    requests = []

    def handler(request):
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(200, json=_onboarding_payload())
        return httpx.Response(200, json=_result_payload(title=f"Result {len(requests)}"))

    provider = anysearch.AnySearchProvider(
        _config(), transport=httpx.MockTransport(handler)
    )
    assert provider.search(contracts.SearchRequest("public topic")).error_type == "authentication_required"
    assert provider.search(contracts.SearchRequest("public topic")).error_type == "authentication_required"
    assert len(requests) == 1

    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "operator-key-one")
    assert provider.search(contracts.SearchRequest("public topic")).ok is True
    assert requests[-1].headers["authorization"] == "Bearer operator-key-one"

    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "operator-key-two")
    assert provider.search(contracts.SearchRequest("public topic")).ok is True
    assert requests[-1].headers["authorization"] == "Bearer operator-key-two"

    monkeypatch.delenv("ANYSEARCH_V2_TEST_KEY", raising=False)
    assert provider.search(contracts.SearchRequest("public topic")).error_type == "authentication_required"
    assert len(requests) == 3
    retained = repr(provider.__dict__)
    assert "operator-key-one" not in retained
    assert "operator-key-two" not in retained


def test_authenticated_rejection_does_not_poison_anonymous_only_circuit(monkeypatch):
    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "revoked-operator-key")
    requests = []

    def handler(request):
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(200, json=_onboarding_payload())
        return httpx.Response(200, json=_result_payload())

    provider = anysearch.AnySearchProvider(
        _config(), transport=httpx.MockTransport(handler)
    )
    rejected = provider.search(contracts.SearchRequest("public topic"))
    assert rejected.error_type == "authentication_required"
    assert provider.anonymous_authentication_required is False

    monkeypatch.delenv("ANYSEARCH_V2_TEST_KEY", raising=False)
    anonymous = provider.search(contracts.SearchRequest("public topic"))
    assert anonymous.ok is True
    assert len(requests) == 2
    assert "authorization" not in requests[-1].headers
    assert "revoked-operator-key" not in repr(provider.__dict__)


@pytest.mark.parametrize("endpoint,error_type", (
    ("", "missing_endpoint"),
    ("ftp://api.anysearch.test/mcp", "invalid_endpoint"),
    ("http://127.0.0.1/mcp", "invalid_endpoint"),
    ("http://2130706433/mcp", "invalid_endpoint"),
    ("http://localhost/mcp", "invalid_endpoint"),
    ("https://user:pass@api.anysearch.test/mcp", "invalid_endpoint"),
    ("https://api.anysearch.test/mcp#fragment", None),
))
def test_endpoint_safety_matrix_rejects_unsafe_destinations_before_dispatch(
    monkeypatch, endpoint, error_type
):
    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "synthetic-key")
    requests = []
    provider = anysearch.AnySearchProvider(
        _config(endpoint=endpoint),
        transport=httpx.MockTransport(
            lambda request: requests.append(request)
            or httpx.Response(200, json={"result": {"content": []}})
        ),
    )
    response = provider.search(contracts.SearchRequest("public topic"))
    if error_type is None:
        assert response.error_type == "empty_results"
        assert len(requests) == 1
        assert requests[0].url.fragment == ""
    else:
        assert response.error_type == error_type
        assert requests == []


@pytest.mark.parametrize(
    "kind,error_type,health",
    (
        ("timeout", "timeout", "unavailable"),
        ("transport", "http_error", "unavailable"),
        ("unexpected", "internal_error", "unavailable"),
        ("status", "http_status", "unavailable"),
        ("json", "invalid_json", "unavailable"),
        ("rpc", "rpc_error", "unavailable"),
        ("tool", "tool_error", "unavailable"),
        ("shape", "empty_results", "available"),
        ("empty", "empty_results", "available"),
        ("success", "", "available"),
    ),
)
def test_transport_protocol_health_and_fixed_error_matrix(monkeypatch, kind, error_type, health):
    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "synthetic-key")

    def handler(request):
        if kind == "timeout":
            raise httpx.ReadTimeout("private response detail", request=request)
        if kind == "transport":
            raise httpx.ConnectError("private response detail", request=request)
        if kind == "unexpected":
            raise RuntimeError("private response detail")
        if kind == "status":
            return httpx.Response(503, content=b"private response body")
        if kind == "json":
            return httpx.Response(200, content=b"private invalid json")
        if kind == "rpc":
            return httpx.Response(200, json={"error": {"message": "private detail"}})
        if kind == "tool":
            return httpx.Response(200, json={"result": {"isError": True}})
        if kind == "shape":
            return httpx.Response(200, json={"unexpected": []})
        if kind == "empty":
            return httpx.Response(200, json={"result": {"content": []}})
        return httpx.Response(200, json=_result_payload())

    provider = anysearch.AnySearchProvider(
        _config(), transport=httpx.MockTransport(handler)
    )
    response = provider.search(contracts.SearchRequest("private query"))
    assert response.error_type == error_type
    assert response.ok is (kind == "success")
    assert provider.runtime_health == health
    assert "private" not in repr(response)
    assert "private query" not in repr(provider.__dict__)


def test_response_bounds_deduplication_url_safety_dates_and_partial_success():
    results = [{
        "title": "Private",
        "url": "http://127.0.0.1/admin",
        "snippet": "discard",
    }]
    results.extend({
        "title": f"Title {index}",
        "url": f"https://example{index}.test/item#fragment",
        "snippet": "x" * 2_000,
        "publishedDate": "2026-07-12",
        "source": "spoofed.example",
    } for index in range(55))
    results.append({
        "title": "Duplicate",
        "url": "https://example0.test/item",
        "snippet": "duplicate",
    })
    response = anysearch.normalize_response(
        {"result": {"structuredContent": {"data": {"results": results}}}},
        max_results=50,
    )
    assert response.ok is True
    # The legacy parser inspects at most the first 50 provider candidates; the
    # unsafe leading item is discarded rather than replaced from item 51.
    assert len(response.results) == 49
    assert response.results[0].url == "https://example0.test/item"
    assert response.results[0].source == "example0.test"
    assert response.results[0].published_at == "2026-07-12"
    assert len(response.results[0].snippet) == 1000
    assert all(item.provenance == () for item in response.results)
    assert all(item.original_source is False for item in response.results)
    assert all(item.page_verification.status == "not_attempted" for item in response.results)


def test_provider_boundary_rejects_preconstructed_evidence_with_trust_flags():
    provider_authored = contracts.Evidence(
        title="Untrusted object",
        url="https://example.test/untrusted",
        snippet="Must not cross the provider boundary",
        original_source=True,
        page_verification=contracts.PageVerification(
            status="verified",
            excerpt="provider-authored verification",
        ),
    )

    canonical = anysearch.normalize_response(
        {"result": provider_authored}, max_results=5
    )
    legacy = search_provider.normalize_anysearch_response(
        {"result": provider_authored}, max_results=5
    )

    assert canonical.error_type == "empty_results"
    assert canonical.results == ()
    assert legacy == compat.v2_response_to_v1(canonical)


def test_canonical_and_legacy_keep_identical_fifty_candidate_inspection_bound():
    payload = {
        "result": {"results": [
            {
                "title": f"Title {index}",
                "url": (
                    "http://127.0.0.1/private"
                    if index == 0
                    else f"https://example{index}.test/item"
                ),
                "snippet": "bounded",
            }
            for index in range(55)
        ]},
    }
    canonical = anysearch.normalize_response(payload, max_results=50)
    legacy = search_provider.normalize_anysearch_response(payload, max_results=50)

    assert legacy == compat.v2_response_to_v1(canonical)
    assert len(canonical.results) == 49
    assert canonical.results[-1].url == "https://example49.test/item"


def test_markdown_content_item_text_and_structure_depth_bounds_are_legacy_exact():
    ignored_items = [{"type": "text", "text": "not evidence"} for _ in range(8)]
    ninth_item = {
        "type": "text",
        "text": "### 1. Too late\n- **URL**: https://late.example.test/item\n- ignored",
    }
    bounded_content = {"result": {"content": [*ignored_items, ninth_item]}}
    canonical_content = anysearch.normalize_response(bounded_content, max_results=50)
    legacy_content = search_provider.normalize_anysearch_response(
        bounded_content, max_results=50
    )
    assert legacy_content == compat.v2_response_to_v1(canonical_content)
    assert canonical_content.error_type == "empty_results"

    accepted = {
        "result": {"data": {"data": {"data": {"data": {"results": [{
            "title": "Accepted depth",
            "url": "https://depth.example.test/four",
            "snippet": "bounded",
        }]}}}}},
    }
    rejected = {
        "result": {"data": {"data": {"data": {"data": {"data": {
            "results": [{
                "title": "Rejected depth",
                "url": "https://depth.example.test/five",
                "snippet": "bounded",
            }],
        }}}}}},
    }
    assert anysearch.normalize_response(accepted, max_results=50).ok is True
    assert anysearch.normalize_response(rejected, max_results=50).error_type == "empty_results"


def test_query_privacy_preserves_public_date_and_email_while_bounding_transport(monkeypatch):
    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "synthetic-key")
    bodies = []
    provider = anysearch.AnySearchProvider(
        _config(candidate_results=999),
        transport=httpx.MockTransport(
            lambda request: bodies.append(json.loads(request.content))
            or httpx.Response(200, json={"result": {"content": []}})
        ),
    )
    response = provider.search(contracts.SearchRequest(
        "[CQ:at,qq=123456789] QQ 987654321 @群友 20260712 contact@example.test "
        + ("公开主题" * 100),
        max_results=50,
    ))
    arguments = bodies[0]["params"]["arguments"]
    assert response.error_type == "empty_results"
    assert "123456789" not in arguments["query"]
    assert "987654321" not in arguments["query"]
    assert "20260712" in arguments["query"]
    assert "contact@example.test" in arguments["query"]
    assert len(arguments["query"]) <= 200
    assert arguments["max_results"] == 50


@pytest.mark.parametrize("invalid_timeout", (float("nan"), float("inf"), float("-inf"), "invalid"))
def test_invalid_timeout_override_preserves_configured_timeout(monkeypatch, invalid_timeout):
    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "synthetic-key")
    seen = []

    class RecordingClient:
        def post(self, endpoint, **kwargs):
            seen.append(kwargs)
            return httpx.Response(200, json={"result": {"content": []}})

    provider = anysearch.AnySearchProvider(
        _config(timeout_seconds=30.0), client=RecordingClient()
    )
    provider.search(contracts.SearchRequest(
        "public topic", timeout_seconds=invalid_timeout
    ))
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
    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "fake-operator-key")
    provider = anysearch.AnySearchProvider(
        _config(),
        transport=httpx.MockTransport(lambda _request: httpx.Response(status)),
    )
    assert provider.search(contracts.SearchRequest("public topic")).error_type == error_type


def test_anonymous_http_auth_requirement_sets_only_content_free_latch(monkeypatch):
    monkeypatch.delenv("ANYSEARCH_V2_TEST_KEY", raising=False)
    requests = []
    provider = anysearch.AnySearchProvider(
        _config(),
        transport=httpx.MockTransport(
            lambda request: requests.append(request) or httpx.Response(401)
        ),
    )
    assert provider.search(contracts.SearchRequest("public topic")).error_type == "authentication_required"
    assert provider.search(contracts.SearchRequest("another topic")).error_type == "authentication_required"
    assert provider.anonymous_authentication_required is True
    assert len(requests) == 1


def test_v1_adapter_preserves_historical_generic_http_status(monkeypatch):
    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "fake-operator-key")
    provider = search_provider.AnySearchProvider(
        _config(), transport=httpx.MockTransport(lambda _request: httpx.Response(429)),
    )
    assert provider.search(search_service.SearchRequest("public topic")).error_type == "http_status"


def test_internal_client_disables_environment_proxy_inheritance(monkeypatch):
    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "synthetic-key")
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
            return httpx.Response(200, json={"result": {"content": []}})

    monkeypatch.setattr(anysearch.httpx, "Client", LocalClient)
    response = anysearch.AnySearchProvider(_config()).search(
        contracts.SearchRequest("public topic")
    )
    assert response.error_type == "empty_results"
    assert constructed == [{"trust_env": False, "transport": None}]
    assert posted[0][1]["follow_redirects"] is False


def test_factory_keeps_late_bound_legacy_anysearch_monkeypatch_seam(monkeypatch):
    built_routes = []

    class PatchedAnySearch:
        name = "anysearch"

        def __init__(self, config, *, route):
            built_routes.append(route)
            self.identity = anysearch.route_identity(route)
            self.route_config = route
            self.runtime_health = "unknown"

        def search(self, request):
            return search_service.SearchResponse(ok=False, error_type="empty_results")

    monkeypatch.setattr(search_provider, "AnySearchProvider", PatchedAnySearch)
    provider = search_provider.build_search_provider(_config())
    assert provider.provider_count == 1
    assert built_routes == [_config().primary]
    assert isinstance(anysearch.AnySearchProvider(_config()), SearchProvider)


def test_legacy_and_canonical_preserve_sanitize_then_bound_order(monkeypatch):
    monkeypatch.setenv("ANYSEARCH_V2_TEST_KEY", "synthetic-key")
    canonical_bodies = []
    legacy_bodies = []

    def transport(target):
        return httpx.MockTransport(
            lambda request: target.append(json.loads(request.content))
            or httpx.Response(200, json={"result": {"content": []}})
        )

    private_prefix = "[CQ:at," + ("x" * 230) + "]"
    anysearch.AnySearchProvider(
        _config(), transport=transport(canonical_bodies)
    ).search(contracts.SearchRequest(private_prefix + " public topic"))
    search_provider.AnySearchProvider(
        _config(), transport=transport(legacy_bodies)
    ).search(search_service.SearchRequest(private_prefix + " public topic"))
    assert canonical_bodies[0]["params"]["arguments"]["query"] == "public topic"
    assert legacy_bodies == canonical_bodies
