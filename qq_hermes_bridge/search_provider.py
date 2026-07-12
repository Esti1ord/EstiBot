"""Direct HTTP search providers owned by the QQ bridge."""
from __future__ import annotations

import ipaddress
import math
import os
import re
import socket
from dataclasses import replace
from typing import Any
from urllib.parse import urlparse, urlunparse

import httpx

from .search import compat as search_compat
from .search.providers import anysearch as canonical_anysearch
from .search.providers import tavily as canonical_tavily
from .search_config import SearchConfig, SearchProviderConfig
from .search_service import (
    SearchEvidence,
    SearchProvider,
    SearchRequest,
    SearchResponse,
    TieredSearchProvider,
    normalize_search_category,
    sanitize_search_query,
)


_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
def build_anysearch_request(request: SearchRequest) -> dict[str, Any]:
    """Phase 7 compatibility export for the canonical AnySearch builder."""
    return canonical_anysearch.build_request(search_compat.v1_request_to_v2(request))


def build_tavily_request(request: SearchRequest) -> dict[str, Any]:
    """Phase 7 compatibility export for the canonical Tavily builder."""
    return canonical_tavily.build_request(search_compat.v1_request_to_v2(request))


def _clip(value: object, limit: int) -> str:
    if not isinstance(value, (str, int, float)):
        return ""
    return str(value).strip()[:limit]


def _safe_http_url(value: object, *, allow_loopback: bool = False) -> str:
    url = _clip(value, 1200)
    if not url or any(char.isspace() or ord(char) < 32 for char in url):
        return ""
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return ""
    if parsed.scheme.lower() not in {"http", "https"} or not hostname:
        return ""
    if parsed.username is not None or parsed.password is not None:
        return ""
    lowered_host = hostname.rstrip(".").lower()
    if lowered_host == "localhost" or lowered_host.endswith(".localhost"):
        return ""
    try:
        address = ipaddress.ip_address(lowered_host.strip("[]"))
    except ValueError:
        address = None
        try:
            packed_v4 = socket.inet_aton(lowered_host)
        except OSError:
            packed_v4 = None
        if packed_v4 is not None:
            address = ipaddress.ip_address(packed_v4)
    if address is not None and not address.is_global:
        if not (
            allow_loopback
            and address.is_loopback
            and lowered_host.strip("[]") in {"127.0.0.1", "::1"}
        ):
            return ""
    netloc = lowered_host
    if ":" in lowered_host and not lowered_host.startswith("["):
        netloc = f"[{lowered_host}]"
    if port is not None:
        netloc += f":{port}"
    return urlunparse((parsed.scheme.lower(), netloc, parsed.path or "", parsed.params, parsed.query, ""))[:1200]


def _valid_endpoint(value: object, *, allow_loopback: bool = False) -> str:
    endpoint = _safe_http_url(value, allow_loopback=allow_loopback)
    if not endpoint:
        return ""
    return endpoint


def _valid_tavily_endpoint(value: object) -> str:
    """Phase 7 compatibility export for exact Tavily endpoint validation."""
    return canonical_tavily.valid_endpoint(value)


def _evidence_from_item(item: object) -> SearchEvidence | None:
    if not isinstance(item, dict):
        return None
    url = _safe_http_url(item.get("url") or item.get("link") or item.get("href"))
    title = _clip(item.get("title") or item.get("name"), 240)
    snippet = _clip(item.get("snippet") or item.get("description") or item.get("summary") or item.get("content"), 1000)
    if not (title or snippet) or not url:
        return None
    # The URL hostname is the only authoritative source identity. A provider's
    # display/source field may be useful prose, but must not spoof another site.
    source = _clip(urlparse(url).hostname, 120)
    published_at = _clip(
        item.get("published_at")
        or item.get("publishedAt")
        or item.get("publishedDate")
        or item.get("date")
        or item.get("published_time"),
        80,
    )
    return SearchEvidence(title=title, url=url, snippet=snippet, source=source, published_at=published_at)


def normalize_anysearch_response(payload: object, *, max_results: int) -> SearchResponse:
    """Phase 7 compatibility export for canonical AnySearch normalization."""
    return search_compat.v2_response_to_v1(
        canonical_anysearch.normalize_response(payload, max_results=max_results)
    )


class AnySearchProvider:
    """Phase 7 v1 adapter over the canonical v2 AnySearch provider.

    The public class remains late-bound in ``build_search_provider`` so existing
    factory monkeypatches keep working until the legacy surface is removed.
    """

    name = canonical_anysearch.ANYSEARCH_PROVIDER_NAME

    def __init__(
        self,
        config: SearchConfig,
        *,
        route: SearchProviderConfig | None = None,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._canonical = canonical_anysearch.AnySearchProvider(
            config,
            route=route,
            transport=transport,
            client=client,
        )
        # Phase 7 compatibility mirror for historical private-state assertions.
        # It is content-free and never drives behavior; the canonical adapter is
        # the sole owner of the anonymous circuit state machine.
        self._anonymous_authentication_required = False

    @property
    def identity(self) -> tuple[str, str]:
        return self._canonical.identity

    @property
    def runtime_health(self) -> str:
        return self._canonical.runtime_health

    @property
    def route_config(self) -> SearchProviderConfig:
        return self._canonical.route_config

    def search(self, request: SearchRequest) -> SearchResponse:
        # Preserve the historical sanitize-before-200-character-bound ordering.
        clean_request = replace(request, query=sanitize_search_query(request.query))
        response = self._canonical.search(search_compat.v1_request_to_v2(clean_request))
        self._anonymous_authentication_required = (
            self._canonical.anonymous_authentication_required
        )
        return search_compat.v2_response_to_v1(response)


def normalize_tavily_response(payload: object, *, max_results: int) -> SearchResponse:
    """Phase 7 compatibility export for canonical Tavily normalization."""
    return search_compat.v2_response_to_v1(
        canonical_tavily.normalize_response(payload, max_results=max_results)
    )


class TavilyProvider:
    """Phase 7 v1 adapter over the canonical v2 Tavily provider.

    This public name remains late-bound in ``build_search_provider`` so callers
    and tests that monkeypatch the historical class retain the old factory seam.
    """

    name = canonical_tavily.TAVILY_PROVIDER_NAME

    def __init__(
        self,
        config: SearchConfig,
        *,
        route: SearchProviderConfig | None = None,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._canonical = canonical_tavily.TavilyProvider(
            config,
            route=route,
            transport=transport,
            client=client,
        )

    @property
    def identity(self) -> tuple[str, str]:
        return self._canonical.identity

    @property
    def runtime_health(self) -> str:
        return self._canonical.runtime_health

    @property
    def route_config(self) -> SearchProviderConfig:
        return self._canonical.route_config

    def search(self, request: SearchRequest) -> SearchResponse:
        # V1 historically sanitizes before applying its 200-character outbound
        # bound.  Preserve that ordering before entering the bounded v2 type.
        clean_request = replace(request, query=sanitize_search_query(request.query))
        response = self._canonical.search(search_compat.v1_request_to_v2(clean_request))
        return search_compat.v2_response_to_v1(response)


def normalize_searxng_response(payload: object, *, max_results: int) -> SearchResponse:
    if not isinstance(payload, dict):
        return SearchResponse(ok=False, error_type="invalid_response")
    raw_results = payload.get("results")
    if not isinstance(raw_results, list):
        return SearchResponse(ok=False, error_type="invalid_response")
    evidence: list[SearchEvidence] = []
    seen: set[str] = set()
    for raw in raw_results[:50]:
        item = _evidence_from_item(raw)
        if item is None:
            continue
        key = item.url.casefold()
        if key in seen:
            continue
        seen.add(key)
        evidence.append(item)
        if len(evidence) >= max(1, min(50, int(max_results or 1))):
            break
    if not evidence:
        return SearchResponse(ok=False, error_type="empty_results")
    return SearchResponse(ok=True, results=tuple(evidence))


class SearxngProvider:
    """SearXNG JSON API adapter for a separately configured public endpoint."""

    name = "searxng"

    def __init__(
        self,
        config: SearchConfig,
        *,
        route: SearchProviderConfig | None = None,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._config = config
        self._route = route or config.primary
        self._transport = transport
        self._client = client
        self._runtime_health = "unknown"

    @property
    def identity(self) -> tuple[str, str]:
        return (
            self.name,
            _valid_endpoint(self._route.endpoint, allow_loopback=True).casefold(),
        )

    @property
    def runtime_health(self) -> str:
        return self._runtime_health

    @property
    def route_config(self) -> SearchProviderConfig:
        return self._route

    def _runtime_failure(self, error_type: str) -> SearchResponse:
        self._runtime_health = "unavailable"
        return SearchResponse(ok=False, error_type=error_type)

    def search(self, request: SearchRequest) -> SearchResponse:
        if not self._config.enabled:
            return SearchResponse(ok=False, error_type="disabled")
        if not self._route.enabled or self._route.name != self.name:
            return SearchResponse(ok=False, error_type="unsupported_provider")
        endpoint = _valid_endpoint(self._route.endpoint, allow_loopback=True)
        if not endpoint:
            error_type = "missing_endpoint" if not str(self._route.endpoint or "").strip() else "invalid_endpoint"
            return SearchResponse(ok=False, error_type=error_type)
        query = sanitize_search_query(request.query)
        if not query:
            return SearchResponse(ok=False, error_type="empty_sanitized_query")
        clean_request = SearchRequest(
            query=query,
            max_results=min(self._config.candidate_results, max(1, int(request.max_results or 1))),
            category=normalize_search_category(request.category),
            timeout_seconds=request.timeout_seconds,
        )
        api_key_env = str(self._route.api_key_env or "").strip()
        if api_key_env and not _ENV_NAME_RE.fullmatch(api_key_env):
            return SearchResponse(ok=False, error_type="invalid_api_key_env")
        api_key = os.getenv(api_key_env, "").strip() if api_key_env else ""
        headers = {"Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        timeout_seconds = self._config.timeout_seconds
        if clean_request.timeout_seconds is not None:
            try:
                requested_timeout = float(clean_request.timeout_seconds)
            except (TypeError, ValueError):
                pass
            else:
                if math.isfinite(requested_timeout):
                    timeout_seconds = min(timeout_seconds, max(0.001, requested_timeout))
        params = {
            "q": clean_request.query,
            "format": "json",
        }
        try:
            if self._client is not None:
                response = self._client.get(
                    endpoint,
                    headers=headers,
                    params=params,
                    timeout=timeout_seconds,
                    follow_redirects=False,
                )
            else:
                with httpx.Client(trust_env=False, transport=self._transport) as client:
                    response = client.get(
                        endpoint,
                        headers=headers,
                        params=params,
                        timeout=timeout_seconds,
                        follow_redirects=False,
                    )
        except httpx.TimeoutException:
            return self._runtime_failure("timeout")
        except httpx.HTTPError:
            return self._runtime_failure("http_error")
        except Exception:
            return self._runtime_failure("internal_error")
        if response.status_code < 200 or response.status_code >= 300:
            return self._runtime_failure("http_status")
        try:
            payload = response.json()
        except ValueError:
            return self._runtime_failure("invalid_json")
        normalized = normalize_searxng_response(payload, max_results=clean_request.max_results)
        if normalized.ok or normalized.error_type == "empty_results":
            self._runtime_health = "available"
        else:
            self._runtime_health = "unavailable"
        return normalized


def build_search_provider(config: SearchConfig) -> SearchProvider:
    """Build bridge-owned primary/assist/fallback search routing."""
    def build(route: SearchProviderConfig | None) -> SearchProvider | None:
        if route is None or not route.enabled:
            return None
        if route.name == canonical_anysearch.ANYSEARCH_PROVIDER_NAME:
            return AnySearchProvider(config, route=route)
        if route.name == canonical_tavily.TAVILY_PROVIDER_NAME:
            return TavilyProvider(config, route=route)
        if route.name == SearxngProvider.name:
            return SearxngProvider(config, route=route)
        return None

    return TieredSearchProvider(
        build(config.primary),
        build(config.assist),
        build(config.fallback),
        assist_max_results=config.assist_candidate_results,
    )


def _route_endpoint(route: SearchProviderConfig) -> str:
    if route.name == canonical_tavily.TAVILY_PROVIDER_NAME:
        return canonical_tavily.valid_endpoint(route.endpoint)
    if route.name == canonical_anysearch.ANYSEARCH_PROVIDER_NAME:
        return canonical_anysearch.valid_endpoint(route.endpoint)
    return _valid_endpoint(
        route.endpoint,
        allow_loopback=route.name == SearxngProvider.name,
    )


def _route_api_key_env_valid(route: SearchProviderConfig) -> bool:
    if route.name == canonical_tavily.TAVILY_PROVIDER_NAME:
        return canonical_tavily.api_key_env_valid(route.api_key_env)
    if route.name == canonical_anysearch.ANYSEARCH_PROVIDER_NAME:
        return canonical_anysearch.api_key_env_valid(route.api_key_env)
    return not route.api_key_env or bool(_ENV_NAME_RE.fullmatch(route.api_key_env))


def search_provider_route_status(
    config: SearchConfig,
    route: SearchProviderConfig | None,
    *,
    is_secondary: bool = False,
    role: str = "",
    provider: SearchProvider | None = None,
) -> dict[str, object]:
    if route is None:
        return {"configured": False, "ready": False, "health": "unknown"}
    supported = route.name in {
        canonical_anysearch.ANYSEARCH_PROVIDER_NAME,
        SearxngProvider.name,
        canonical_tavily.TAVILY_PROVIDER_NAME,
    }
    is_tavily = route.name == canonical_tavily.TAVILY_PROVIDER_NAME
    env_name_valid = _route_api_key_env_valid(route)
    endpoint = _route_endpoint(route)
    requires_api_key = is_tavily
    configured = bool(
        route.enabled
        and supported
        and endpoint
        and env_name_valid
        and (not requires_api_key or route.api_key_env)
    )
    if configured and (is_secondary or role in {"assist", "fallback"}):
        earlier_routes = (config.primary,) if role != "fallback" else (config.primary, config.assist)
        route_identity = (route.name, endpoint.casefold())
        for earlier in earlier_routes:
            if earlier is None:
                continue
            earlier_endpoint = _route_endpoint(earlier)
            if earlier_endpoint and route_identity == (earlier.name, earlier_endpoint.casefold()):
                configured = False
                break
    health = "unknown"
    health_values = (
        canonical_anysearch.ANYSEARCH_RUNTIME_HEALTH
        if route.name == canonical_anysearch.ANYSEARCH_PROVIDER_NAME
        else canonical_tavily.TAVILY_RUNTIME_HEALTH
    )
    # A duplicate or otherwise invalid role is not an active route. Do not let
    # dataclass equality make it inherit the health of an earlier role that was
    # actually built and called.
    if configured:
        health_for_route = getattr(provider, "runtime_health_for_route", None)
        if callable(health_for_route):
            candidate = health_for_route(route)
            if candidate in health_values:
                health = candidate
        elif getattr(provider, "route_config", None) == route:
            candidate = str(getattr(provider, "runtime_health", "unknown") or "unknown")
            if candidate in health_values:
                health = candidate
    return {
        "configured": configured,
        "ready": bool(
            config.enabled
            and configured
            and (
                not requires_api_key
                or bool(os.getenv(str(route.api_key_env or ""), "").strip())
            )
            and health not in {"authentication_required", "unavailable"}
        ),
        "health": health,
    }


def configured_search_provider_count(config: SearchConfig) -> int:
    identities: set[tuple[str, str]] = set()
    for role, route in (("primary", config.primary), ("assist", config.assist), ("fallback", config.fallback)):
        if (
            not search_provider_route_status(config, route, role=role)["configured"]
            or route is None
        ):
            continue
        identities.add((
            route.name,
            _route_endpoint(route).casefold(),
        ))
    return len(identities)
