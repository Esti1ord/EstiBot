"""Environment-backed configuration for bridge-owned web search."""
from __future__ import annotations

import os
import math
import re
from dataclasses import dataclass, field
from typing import Literal

from . import config_utils


DEFAULT_ANYSEARCH_ENDPOINT = "https://api.anysearch.com/mcp"
DEFAULT_TAVILY_ENDPOINT = "https://api.tavily.com/search"

SearchOrchestratorMode = Literal["v1", "v2"]
SearchOrchestratorStatus = Literal[
    "selected_v1",
    "selected_v2",
    "selected_v2_canary",
    "v2_unavailable_fallback_v1",
    "invalid_mode_fallback_v1",
]


@dataclass(frozen=True)
class SearchOrchestratorSelection:
    requested_mode: SearchOrchestratorMode
    effective_mode: SearchOrchestratorMode
    status: SearchOrchestratorStatus


@dataclass(frozen=True)
class SearchProviderConfig:
    name: str
    endpoint: str = field(repr=False)
    api_key_env: str = field(default="", repr=False)
    enabled: bool = True


@dataclass(frozen=True)
class SearchConfig:
    enabled: bool
    primary: SearchProviderConfig
    secondary: SearchProviderConfig | None
    timeout_seconds: float
    max_results: int
    cache_ttl_seconds: float
    candidate_results: int = 20
    assist_candidate_results: int = 8
    fallback: SearchProviderConfig | None = None
    page_fetch_enabled: bool = False
    page_fetch_max_pages: int = 3
    page_fetch_max_redirects: int = 3
    page_fetch_max_bytes: int = 512_000
    page_fetch_max_excerpt_chars: int = 1200
    orchestrator: SearchOrchestratorMode = "v2"
    orchestrator_config_status: SearchOrchestratorStatus = "v2_unavailable_fallback_v1"
    v2_canary_enabled: bool = False
    v2_canary_group_ids: frozenset[int] = field(default_factory=frozenset, repr=False)

    @property
    def provider(self) -> str:
        """Compatibility view for callers migrating from the single route."""
        return self.primary.name

    @property
    def endpoint(self) -> str:
        return self.primary.endpoint

    @property
    def api_key_env(self) -> str:
        return self.primary.api_key_env

    @property
    def assist(self) -> SearchProviderConfig | None:
        """Explicit role view; ``secondary`` remains the compatibility name."""
        return self.secondary


def _bounded_int(value: object, *, default: int, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _bounded_float(value: object, *, default: float, minimum: float, maximum: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        parsed = default
    if not math.isfinite(parsed):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _orchestrator_config(value: object) -> tuple[SearchOrchestratorMode, SearchOrchestratorStatus]:
    normalized = str(value or "v2").strip().casefold()
    if normalized == "v2":
        return "v2", "v2_unavailable_fallback_v1"
    if normalized == "v1":
        return "v1", "selected_v1"
    return "v1", "invalid_mode_fallback_v1"


def _canary_group_ids(value: object) -> frozenset[int]:
    group_ids: set[int] = set()
    for item in str(value or "").split(",")[:256]:
        try:
            group_id = int(item.strip())
        except (TypeError, ValueError):
            continue
        if group_id > 0:
            group_ids.add(group_id)
    return frozenset(group_ids)


def select_search_orchestrator(
    config: SearchConfig,
    *,
    group_id: object = None,
    v2_available: bool = False,
) -> SearchOrchestratorSelection:
    """Resolve one effective engine before any provider request is admitted."""
    if type(config) is not SearchConfig:
        return SearchOrchestratorSelection("v1", "v1", "invalid_mode_fallback_v1")
    if config.orchestrator_config_status == "invalid_mode_fallback_v1":
        return SearchOrchestratorSelection("v1", "v1", "invalid_mode_fallback_v1")
    if config.orchestrator not in {"v1", "v2"}:
        return SearchOrchestratorSelection("v1", "v1", "invalid_mode_fallback_v1")
    canary_requested = False
    if config.v2_canary_enabled is True:
        normalized_group_id: int | None = None
        if type(group_id) is int and group_id > 0:
            normalized_group_id = group_id
        elif type(group_id) is str and re.fullmatch(r"[1-9]\d{0,19}", group_id):
            try:
                normalized_group_id = int(group_id)
            except ValueError:
                normalized_group_id = None
        canary_requested = (
            type(config.v2_canary_group_ids) is frozenset
            and normalized_group_id in config.v2_canary_group_ids
        )
    if config.orchestrator == "v2":
        if v2_available is True:
            return SearchOrchestratorSelection("v2", "v2", "selected_v2")
        return SearchOrchestratorSelection("v2", "v1", "v2_unavailable_fallback_v1")
    if canary_requested:
        if v2_available is True:
            return SearchOrchestratorSelection("v2", "v2", "selected_v2_canary")
        return SearchOrchestratorSelection("v2", "v1", "v2_unavailable_fallback_v1")
    return SearchOrchestratorSelection(
        "v1",
        "v1",
        config.orchestrator_config_status,
    )


def load_search_config() -> SearchConfig:
    orchestrator, orchestrator_status = _orchestrator_config(
        os.getenv("WEB_SEARCH_ORCHESTRATOR", "v2")
    )
    explicit_primary_name = os.getenv("WEB_SEARCH_PRIMARY_PROVIDER")
    legacy_primary_name = str(os.getenv("WEB_SEARCH_PROVIDER", "anysearch") or "anysearch").strip().lower()
    selected_primary_name = explicit_primary_name if explicit_primary_name is not None else legacy_primary_name
    primary_name = str(selected_primary_name or "").strip().lower()
    explicit_primary_endpoint = os.getenv("WEB_SEARCH_PRIMARY_ENDPOINT")
    legacy_primary_endpoint = os.getenv("WEB_SEARCH_ENDPOINT")
    if explicit_primary_endpoint is not None:
        primary_endpoint = str(explicit_primary_endpoint or "").strip()
    elif legacy_primary_endpoint is not None and primary_name == legacy_primary_name:
        primary_endpoint = str(legacy_primary_endpoint or "").strip()
    elif primary_name == "anysearch":
        primary_endpoint = DEFAULT_ANYSEARCH_ENDPOINT
    elif primary_name == "tavily":
        primary_endpoint = DEFAULT_TAVILY_ENDPOINT
    else:
        # The AnySearch default is not a valid implicit endpoint for another
        # protocol. Requiring an explicit URL prevents a SearXNG route from
        # looking ready while it actually points at the MCP endpoint.
        primary_endpoint = ""
    explicit_primary_api_key_env = os.getenv("WEB_SEARCH_PRIMARY_API_KEY_ENV")
    legacy_primary_api_key_env = os.getenv("WEB_SEARCH_API_KEY_ENV")
    if explicit_primary_api_key_env is not None:
        primary_api_key_env = str(explicit_primary_api_key_env or "").strip()
    elif legacy_primary_api_key_env is not None and primary_name == legacy_primary_name:
        primary_api_key_env = str(legacy_primary_api_key_env or "").strip()
    else:
        if primary_name == "anysearch":
            primary_api_key_env = "ANYSEARCH_API_KEY"
        elif primary_name == "tavily":
            primary_api_key_env = "TAVILY_API"
        else:
            primary_api_key_env = ""
    assist_explicit = any(os.getenv(key) is not None for key in (
        "WEB_SEARCH_ASSIST_PROVIDER", "WEB_SEARCH_ASSIST_ENDPOINT", "WEB_SEARCH_ASSIST_API_KEY_ENV",
    ))
    assist_prefix = "WEB_SEARCH_ASSIST" if assist_explicit else "WEB_SEARCH_SECONDARY"
    secondary_name = str(os.getenv(f"{assist_prefix}_PROVIDER", "") or "").strip().lower()
    secondary_endpoint = str(os.getenv(f"{assist_prefix}_ENDPOINT", "") or "").strip()
    secondary_api_key_env = str(os.getenv(f"{assist_prefix}_API_KEY_ENV", "") or "").strip()
    secondary = None
    if secondary_name or secondary_endpoint:
        secondary = SearchProviderConfig(
            name=secondary_name,
            endpoint=secondary_endpoint,
            api_key_env=secondary_api_key_env,
            enabled=True,
        )
    fallback_name = str(os.getenv("WEB_SEARCH_FALLBACK_PROVIDER", "") or "").strip().lower()
    fallback_endpoint = str(os.getenv("WEB_SEARCH_FALLBACK_ENDPOINT", "") or "").strip()
    fallback_api_key_env = str(os.getenv("WEB_SEARCH_FALLBACK_API_KEY_ENV", "") or "").strip()
    fallback = None
    if fallback_name or fallback_endpoint:
        fallback = SearchProviderConfig(
            name=fallback_name,
            endpoint=fallback_endpoint,
            api_key_env=fallback_api_key_env,
            enabled=True,
        )
    return SearchConfig(
        enabled=config_utils.parse_bool(os.getenv("WEB_SEARCH_ENABLED", "false")),
        primary=SearchProviderConfig(
            name=primary_name,
            endpoint=primary_endpoint,
            api_key_env=primary_api_key_env,
            enabled=True,
        ),
        secondary=secondary,
        timeout_seconds=_bounded_float(os.getenv("WEB_SEARCH_TIMEOUT_SECONDS", "8"), default=8.0, minimum=1.0, maximum=60.0),
        max_results=_bounded_int(os.getenv("WEB_SEARCH_MAX_RESULTS", "5"), default=5, minimum=1, maximum=10),
        cache_ttl_seconds=_bounded_float(os.getenv("WEB_SEARCH_CACHE_TTL_SECONDS", "600"), default=600.0, minimum=0.0, maximum=86400.0),
        candidate_results=_bounded_int(
            os.getenv("WEB_SEARCH_CANDIDATE_RESULTS", "20"),
            default=20,
            minimum=10,
            maximum=50,
        ),
        assist_candidate_results=_bounded_int(
            os.getenv("WEB_SEARCH_ASSIST_CANDIDATE_RESULTS", "8"),
            default=8,
            minimum=1,
            maximum=20,
        ),
        fallback=fallback,
        page_fetch_enabled=config_utils.parse_bool(os.getenv("WEB_SEARCH_PAGE_FETCH_ENABLED", "false")),
        page_fetch_max_pages=_bounded_int(os.getenv("WEB_SEARCH_PAGE_FETCH_MAX_PAGES", "3"), default=3, minimum=2, maximum=4),
        page_fetch_max_redirects=_bounded_int(os.getenv("WEB_SEARCH_PAGE_FETCH_MAX_REDIRECTS", "3"), default=3, minimum=0, maximum=5),
        page_fetch_max_bytes=_bounded_int(os.getenv("WEB_SEARCH_PAGE_FETCH_MAX_BYTES", "512000"), default=512_000, minimum=32_768, maximum=2_000_000),
        page_fetch_max_excerpt_chars=_bounded_int(os.getenv("WEB_SEARCH_PAGE_FETCH_MAX_EXCERPT_CHARS", "1200"), default=1200, minimum=240, maximum=2400),
        orchestrator=orchestrator,
        orchestrator_config_status=orchestrator_status,
        v2_canary_enabled=config_utils.parse_bool(os.getenv("WEB_SEARCH_V2_CANARY_ENABLED", "false")),
        v2_canary_group_ids=_canary_group_ids(os.getenv("WEB_SEARCH_V2_CANARY_GROUP_IDS", "")),
    )
