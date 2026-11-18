"""Canonical environment-backed configuration for Search Runtime v2."""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, field

from . import config_utils
from .page_fetch import DEFAULT_MAX_PAGE_BYTES, MAX_PAGE_BYTES


DEFAULT_ANYSEARCH_ENDPOINT = "https://api.anysearch.com/mcp"
DEFAULT_DEEPSEEK_SEARCH_ENDPOINT = "https://api.deepseek.com/v1/tools/search"
DEFAULT_TAVILY_ENDPOINT = "https://api.tavily.com/search"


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
    assist: SearchProviderConfig | None
    timeout_seconds: float
    max_results: int
    candidate_results: int = 20
    assist_candidate_results: int = 8
    fallback: SearchProviderConfig | None = None
    page_fetch_enabled: bool = False
    page_fetch_max_pages: int = 3
    page_fetch_max_redirects: int = 3
    page_fetch_max_bytes: int = DEFAULT_MAX_PAGE_BYTES
    page_fetch_max_excerpt_chars: int = 8000
    deepseek: SearchProviderConfig | None = None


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


def _route(prefix: str, *, default_name: str = "", default_endpoint: str = "", default_key: str = "") -> SearchProviderConfig | None:
    name = str(os.getenv(f"{prefix}_PROVIDER", default_name) or "").strip().lower()
    endpoint = str(os.getenv(f"{prefix}_ENDPOINT", default_endpoint) or "").strip()
    api_key_env = str(os.getenv(f"{prefix}_API_KEY_ENV", default_key) or "").strip()
    if not name and not endpoint:
        return None
    return SearchProviderConfig(name=name, endpoint=endpoint, api_key_env=api_key_env)


def load_search_config() -> SearchConfig:
    primary = _route(
        "WEB_SEARCH_PRIMARY", default_name="tavily",
        default_endpoint=DEFAULT_TAVILY_ENDPOINT, default_key="TAVILY_API",
    )
    assist = _route(
        "WEB_SEARCH_ASSIST", default_name="anysearch",
        default_endpoint=DEFAULT_ANYSEARCH_ENDPOINT, default_key="ANYSEARCH_API_KEY",
    )
    fallback = _route("WEB_SEARCH_FALLBACK")
    assert primary is not None
    return SearchConfig(
        enabled=config_utils.parse_bool(os.getenv("WEB_SEARCH_ENABLED", "false")),
        primary=primary,
        assist=assist,
        fallback=fallback,
        deepseek=_route("WEB_SEARCH_DEEPSEEK"),
        timeout_seconds=_bounded_float(os.getenv("WEB_SEARCH_TIMEOUT_SECONDS", "8"), default=8.0, minimum=1.0, maximum=60.0),
        max_results=_bounded_int(os.getenv("WEB_SEARCH_MAX_RESULTS", "5"), default=5, minimum=1, maximum=10),
        candidate_results=_bounded_int(os.getenv("WEB_SEARCH_CANDIDATE_RESULTS", "20"), default=20, minimum=10, maximum=50),
        assist_candidate_results=_bounded_int(os.getenv("WEB_SEARCH_ASSIST_CANDIDATE_RESULTS", "8"), default=8, minimum=1, maximum=20),
        page_fetch_enabled=config_utils.parse_bool(os.getenv("WEB_SEARCH_PAGE_FETCH_ENABLED", "false")),
        page_fetch_max_pages=_bounded_int(os.getenv("WEB_SEARCH_PAGE_FETCH_MAX_PAGES", "3"), default=3, minimum=2, maximum=4),
        page_fetch_max_redirects=_bounded_int(os.getenv("WEB_SEARCH_PAGE_FETCH_MAX_REDIRECTS", "3"), default=3, minimum=0, maximum=5),
        page_fetch_max_bytes=_bounded_int(os.getenv("WEB_SEARCH_PAGE_FETCH_MAX_BYTES", str(DEFAULT_MAX_PAGE_BYTES)), default=DEFAULT_MAX_PAGE_BYTES, minimum=32_768, maximum=MAX_PAGE_BYTES),
        page_fetch_max_excerpt_chars=_bounded_int(os.getenv("WEB_SEARCH_PAGE_FETCH_MAX_EXCERPT_CHARS", "8000"), default=8000, minimum=240, maximum=12000),
    )
