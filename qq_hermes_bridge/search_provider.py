"""Phase 7 provider compatibility, factory, and tiered-v1 assembly seams."""
from __future__ import annotations

import os
from dataclasses import replace
from typing import Any

import httpx

from .search import compat as search_compat
from .search.providers import anysearch as canonical_anysearch
from .search.providers import searxng as canonical_searxng
from .search.providers import tavily as canonical_tavily
from .search_config import SearchConfig, SearchProviderConfig
from .search_service import (
    SearchProvider,
    SearchRequest,
    SearchResponse,
    TieredSearchProvider,
    sanitize_search_query,
)


def build_anysearch_request(request: SearchRequest) -> dict[str, Any]:
    """Phase 7 compatibility export for the canonical AnySearch builder."""
    return canonical_anysearch.build_request(search_compat.v1_request_to_v2(request))


def build_tavily_request(request: SearchRequest) -> dict[str, Any]:
    """Phase 7 compatibility export for the canonical Tavily builder."""
    return canonical_tavily.build_request(search_compat.v1_request_to_v2(request))


def _safe_http_url(value: object, *, allow_loopback: bool = False) -> str:
    """Phase 7 compatibility export for the historical URL helper."""
    validator = canonical_searxng.valid_endpoint if allow_loopback else canonical_anysearch.valid_endpoint
    return validator(value)


def _valid_endpoint(value: object, *, allow_loopback: bool = False) -> str:
    endpoint = _safe_http_url(value, allow_loopback=allow_loopback)
    if not endpoint:
        return ""
    return endpoint


def _valid_tavily_endpoint(value: object) -> str:
    """Phase 7 compatibility export for exact Tavily endpoint validation."""
    return canonical_tavily.valid_endpoint(value)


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
            legacy_http_status_errors=True,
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
    """Phase 7 compatibility export for canonical SearXNG normalization."""
    return search_compat.v2_response_to_v1(
        canonical_searxng.normalize_response(payload, max_results=max_results)
    )


class SearxngProvider:
    """Phase 7 v1 adapter over the canonical local SearXNG provider."""

    name = canonical_searxng.SEARXNG_PROVIDER_NAME

    def __init__(
        self,
        config: SearchConfig,
        *,
        route: SearchProviderConfig | None = None,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._canonical = canonical_searxng.SearxngProvider(
            config,
            route=route,
            transport=transport,
            client=client,
            legacy_http_status_errors=True,
        )

    @property
    def _runtime_health(self) -> str:
        """Phase 7 mirror for historical private-state monkeypatches."""
        return self._canonical._runtime_health

    @_runtime_health.setter
    def _runtime_health(self, value: str) -> None:
        self._canonical._runtime_health = value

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
        clean_request = replace(request, query=sanitize_search_query(request.query))
        return search_compat.v2_response_to_v1(
            self._canonical.search(search_compat.v1_request_to_v2(clean_request))
        )


def build_search_provider(config: SearchConfig) -> SearchProvider:
    """Build bridge-owned primary/assist/fallback search routing."""
    def build(route: SearchProviderConfig | None) -> SearchProvider | None:
        if route is None or not route.enabled:
            return None
        if route.name == canonical_searxng.SEARXNG_PROVIDER_NAME and (
            not canonical_searxng.valid_endpoint(route.endpoint)
            or not canonical_searxng.api_key_env_valid(route.api_key_env)
        ):
            # Keep factory identity/counts aligned with the canonical local-only
            # route status. Invalid SearXNG routes must never become dispatchable
            # provider objects merely because their provider name is supported.
            return None
        if route.name == canonical_anysearch.ANYSEARCH_PROVIDER_NAME:
            return AnySearchProvider(config, route=route)
        if route.name == canonical_tavily.TAVILY_PROVIDER_NAME:
            return TavilyProvider(config, route=route)
        if route.name == canonical_searxng.SEARXNG_PROVIDER_NAME:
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
    if route.name == canonical_searxng.SEARXNG_PROVIDER_NAME:
        return canonical_searxng.valid_endpoint(route.endpoint)
    return ""


def _route_api_key_env_valid(route: SearchProviderConfig) -> bool:
    if route.name == canonical_tavily.TAVILY_PROVIDER_NAME:
        return canonical_tavily.api_key_env_valid(route.api_key_env)
    if route.name == canonical_anysearch.ANYSEARCH_PROVIDER_NAME:
        return canonical_anysearch.api_key_env_valid(route.api_key_env)
    if route.name == canonical_searxng.SEARXNG_PROVIDER_NAME:
        return canonical_searxng.api_key_env_valid(route.api_key_env)
    return False


def _route_identity(route: SearchProviderConfig) -> tuple[str, str]:
    if route.name == canonical_tavily.TAVILY_PROVIDER_NAME:
        return canonical_tavily.route_identity(route)
    if route.name == canonical_anysearch.ANYSEARCH_PROVIDER_NAME:
        return canonical_anysearch.route_identity(route)
    if route.name == canonical_searxng.SEARXNG_PROVIDER_NAME:
        return canonical_searxng.route_identity(route)
    return (route.name, "")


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
        canonical_searxng.SEARXNG_PROVIDER_NAME,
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
        route_identity = _route_identity(route)
        for earlier in earlier_routes:
            if earlier is None:
                continue
            earlier_endpoint = _route_endpoint(earlier)
            if earlier_endpoint and route_identity == _route_identity(earlier):
                configured = False
                break
    health = "unknown"
    health_values = {
        canonical_anysearch.ANYSEARCH_PROVIDER_NAME: canonical_anysearch.ANYSEARCH_RUNTIME_HEALTH,
        canonical_searxng.SEARXNG_PROVIDER_NAME: canonical_searxng.SEARXNG_RUNTIME_HEALTH,
        canonical_tavily.TAVILY_PROVIDER_NAME: canonical_tavily.TAVILY_RUNTIME_HEALTH,
    }.get(route.name, frozenset({"unknown"}))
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
        identities.add(_route_identity(route))
    return len(identities)
