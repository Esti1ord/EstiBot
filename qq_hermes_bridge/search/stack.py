"""Production construction boundary for the native search provider stack."""
from __future__ import annotations

from dataclasses import dataclass, field
import os
from typing import Callable, Mapping

import httpx

from qq_hermes_bridge import page_fetch
from qq_hermes_bridge.search_config import SearchConfig, SearchProviderConfig

from .cache import ProviderRouteStack, SearchCachePolicy, compose_provider_route
from .providers import anysearch, deepseek, searxng, tavily


@dataclass(frozen=True)
class RouteReadiness:
    configured: bool = False
    ready: bool = False
    health: str = "unknown"


@dataclass(frozen=True, repr=False)
class SearchV2Stack:
    available: bool
    primary: ProviderRouteStack | None = field(default=None, repr=False)
    assist: ProviderRouteStack | None = field(default=None, repr=False)
    fallback: ProviderRouteStack | None = field(default=None, repr=False)
    fetcher: page_fetch.SafePageFetcher | None = field(default=None, repr=False)
    roles: Mapping[str, RouteReadiness] = field(default_factory=dict)
    cache_policy_present: bool = False
    health_getters: Mapping[str, Callable[[], object]] = field(default_factory=dict, repr=False)
    readiness_getters: Mapping[str, Callable[[], bool]] = field(default_factory=dict, repr=False)
    deepseek: ProviderRouteStack | None = field(default=None, repr=False)

    def _role_ready(self, role: str) -> bool:
        try:
            return bool(self.readiness_getters.get(role, lambda: self.roles.get(role, RouteReadiness()).ready)())
        except Exception:
            return False

    def admin_status(self) -> dict[str, object]:
        def route(role: str, stack: ProviderRouteStack | None) -> dict[str, object]:
            readiness = self.roles.get(role, RouteReadiness())
            circuit = getattr(stack, "circuit_status", None) if stack is not None else None
            try:
                health = str(self.health_getters.get(role, lambda: readiness.health)())
            except Exception:
                health = "unknown"
            if health not in {"unknown", "available", "unavailable", "authentication_required"}:
                health = "unknown"
            return {
                "configured": readiness.configured,
                "ready": self._role_ready(role),
                "health": health,
                "circuit": {
                    "state": getattr(circuit, "state", "closed"),
                    "failure_class": getattr(circuit, "failure_class", "none"),
                    "probe_in_flight": bool(getattr(circuit, "probe_in_flight", False)),
                },
            }
        return {
            "available": self.available,
            "provider_count": sum(1 for item in self.roles.values() if item.configured),
            "primary": route("primary", self.primary),
            "assist": route("assist", self.assist),
            "fallback": route("fallback", self.fallback),
            "deepseek": route("deepseek", self.deepseek),
            "page_fetch": {
                "enabled": bool(self.fetcher is not None and self.fetcher.config.enabled),
                "configured": self.fetcher is not None,
                "ready": bool(self.fetcher is not None and self.fetcher.config.enabled),
                "max_page_count": self.fetcher.config.max_pages if self.fetcher is not None else 0,
            },
            "cache_policy_present": self.cache_policy_present,
        }


def _key_ready(route: SearchProviderConfig, *, required: bool) -> bool:
    name = route.api_key_env.strip() if type(route.api_key_env) is str else ""
    if not name:
        return not required
    return bool(os.getenv(name, "").strip())


def build_v2_stack(
    config: SearchConfig,
    *,
    transports: Mapping[str, httpx.BaseTransport] | None = None,
    cache_policy: SearchCachePolicy | None = None,
) -> SearchV2Stack:
    """Build canonical routes without retaining or exposing credential values."""
    if type(config) is not SearchConfig:
        return SearchV2Stack(False)
    transports = transports or {}
    fetcher = None
    if config.page_fetch_enabled is True:
        fetcher = page_fetch.SafePageFetcher(page_fetch.PageFetchConfig(
            enabled=True,
            max_pages=config.page_fetch_max_pages,
            max_redirects=config.page_fetch_max_redirects,
            max_bytes=config.page_fetch_max_bytes,
            max_excerpt_chars=config.page_fetch_max_excerpt_chars,
        ), transport=transports.get("page"))
    primary_route = config.primary if type(config.primary) is SearchProviderConfig else None
    assist_route = config.assist if type(config.assist) is SearchProviderConfig else None
    fallback_route = config.fallback if type(config.fallback) is SearchProviderConfig else None
    primary_configured = bool(
        primary_route and primary_route.enabled is True and type(primary_route.name) is str
        and type(primary_route.endpoint) is str and type(primary_route.api_key_env) is str
        and primary_route.name == "tavily"
        and tavily.valid_endpoint(primary_route.endpoint)
        and tavily.api_key_env_valid(primary_route.api_key_env)
    )
    assist_configured = bool(
        assist_route and assist_route.enabled is True and type(assist_route.name) is str
        and type(assist_route.endpoint) is str and type(assist_route.api_key_env) is str
        and assist_route.name == "anysearch"
        and anysearch.valid_endpoint(assist_route.endpoint)
        and anysearch.api_key_env_valid(assist_route.api_key_env)
    )
    fallback_configured = bool(
        fallback_route and fallback_route.enabled is True and type(fallback_route.name) is str
        and type(fallback_route.endpoint) is str and type(fallback_route.api_key_env) is str
        and fallback_route.name == "searxng"
        and searxng.valid_endpoint(fallback_route.endpoint)
        and searxng.api_key_env_valid(fallback_route.api_key_env)
    )
    deepseek_route = config.deepseek
    deepseek_configured = bool(
        deepseek_route and deepseek_route.enabled and deepseek_route.name == "deepseek"
        and deepseek.valid_endpoint(deepseek_route.endpoint)
        and deepseek.api_key_env_valid(deepseek_route.api_key_env)
    )
    deepseek_ready = bool(deepseek_configured and _key_ready(deepseek_route, required=True))
    primary_ready = primary_configured and _key_ready(primary_route, required=True)
    assist_ready = bool(assist_configured and assist_route and _key_ready(assist_route, required=True))
    fallback_ready = bool(fallback_configured and fallback_route and _key_ready(fallback_route, required=False))
    roles = {
        "primary": RouteReadiness(primary_configured, primary_ready),
        "assist": RouteReadiness(assist_configured, assist_ready),
        "fallback": RouteReadiness(fallback_configured, fallback_ready),
        "deepseek": RouteReadiness(deepseek_configured, deepseek_ready),
    }
    if not (config.enabled and primary_ready and fallback_ready):
        return SearchV2Stack(False, fetcher=fetcher, roles=roles)
    identities = (
        tavily.route_identity(primary_route),
        anysearch.route_identity(assist_route) if assist_ready else None,
        searxng.route_identity(fallback_route),
    )
    active_identities = [identity for identity in identities if identity is not None]
    if len(set(active_identities)) != len(active_identities) or any(not identity[1] for identity in active_identities):
        return SearchV2Stack(False, fetcher=fetcher, roles=roles)
    try:
        raw_primary = tavily.TavilyProvider(config, route=primary_route, transport=transports.get("primary"))
        raw_assist = anysearch.AnySearchProvider(config, route=assist_route, transport=transports.get("assist")) if assist_ready else None
        raw_fallback = searxng.SearxngProvider(config, route=fallback_route, transport=transports.get("fallback"))
        policy = cache_policy if isinstance(cache_policy, SearchCachePolicy) else SearchCachePolicy()
        primary = compose_provider_route(raw_primary, provider_identity=identities[0], request_normalizer=raw_primary.normalize_request, cache_policy=policy)
        assist = compose_provider_route(raw_assist, provider_identity=identities[1], request_normalizer=raw_assist.normalize_request, cache_policy=policy) if raw_assist is not None else None
        fallback = compose_provider_route(raw_fallback, provider_identity=identities[2], request_normalizer=raw_fallback.normalize_request, cache_policy=policy)
        raw_deepseek = deepseek.DeepSeekProvider(config, route=deepseek_route, transport=transports.get("deepseek")) if deepseek_ready else None
        deepseek_stack = compose_provider_route(
            raw_deepseek, provider_identity=deepseek.route_identity(deepseek_route),
            request_normalizer=raw_deepseek.normalize_request, cache_policy=policy,
        ) if raw_deepseek is not None else None
    except Exception:
        return SearchV2Stack(False, fetcher=fetcher, roles=roles)
    return SearchV2Stack(
        True,
        primary,
        assist,
        fallback,
        fetcher,
        roles,
        True,
        {
            "primary": lambda: raw_primary.runtime_health,
            "assist": lambda: raw_assist.runtime_health if raw_assist is not None else "unknown",
            "fallback": lambda: raw_fallback.runtime_health,
            "deepseek": lambda: raw_deepseek.runtime_health if raw_deepseek is not None else "unknown",
        },
        {
            "primary": lambda: _key_ready(primary_route, required=True),
            "assist": lambda: raw_assist is not None and _key_ready(assist_route, required=True),
            "fallback": lambda: _key_ready(fallback_route, required=False),
            "deepseek": lambda: raw_deepseek is not None and _key_ready(deepseek_route, required=True),
        },
        deepseek=deepseek_stack,
    )


__all__ = ["RouteReadiness", "SearchV2Stack", "build_v2_stack"]
