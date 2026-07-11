"""Environment-backed configuration for bridge-owned web search."""
from __future__ import annotations

import os
import math
from dataclasses import dataclass

from . import config_utils


DEFAULT_ANYSEARCH_ENDPOINT = "https://api.anysearch.com/mcp"


@dataclass(frozen=True)
class SearchConfig:
    enabled: bool
    provider: str
    endpoint: str
    api_key_env: str
    timeout_seconds: float
    max_results: int
    cache_ttl_seconds: float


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


def load_search_config() -> SearchConfig:
    return SearchConfig(
        enabled=config_utils.parse_bool(os.getenv("WEB_SEARCH_ENABLED", "false")),
        provider=str(os.getenv("WEB_SEARCH_PROVIDER", "anysearch") or "anysearch").strip().lower(),
        endpoint=str(os.getenv("WEB_SEARCH_ENDPOINT", DEFAULT_ANYSEARCH_ENDPOINT) or DEFAULT_ANYSEARCH_ENDPOINT).strip(),
        api_key_env=str(os.getenv("WEB_SEARCH_API_KEY_ENV", "ANYSEARCH_API_KEY") or "").strip(),
        timeout_seconds=_bounded_float(os.getenv("WEB_SEARCH_TIMEOUT_SECONDS", "8"), default=8.0, minimum=1.0, maximum=60.0),
        max_results=_bounded_int(os.getenv("WEB_SEARCH_MAX_RESULTS", "5"), default=5, minimum=1, maximum=10),
        cache_ttl_seconds=_bounded_float(os.getenv("WEB_SEARCH_CACHE_TTL_SECONDS", "600"), default=600.0, minimum=0.0, maximum=86400.0),
    )
