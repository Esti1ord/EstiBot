#!/usr/bin/env python3
"""Run one content-safe Tavily connectivity check from the local configuration."""
from __future__ import annotations

import json
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from qq_hermes_bridge import config_utils, search_config, search_provider, search_service


def main() -> int:
    config_utils.load_dotenv(BASE_DIR / ".env")
    config = search_config.load_search_config()
    route = next(
        (
            candidate
            for candidate in (config.primary, config.assist, config.fallback)
            if candidate is not None and candidate.name == search_provider.TavilyProvider.name
        ),
        None,
    )
    if route is None:
        output = {
            "status": "not_configured",
            "result_count": 0,
            "error_type": "unsupported_provider",
            "health": "unknown",
            "ready": False,
        }
        print(json.dumps(output, sort_keys=True))
        return 2

    provider = search_provider.TavilyProvider(config, route=route)
    response = provider.search(search_service.SearchRequest(
        "latest public technology news",
        max_results=1,
        category="news",
        timeout_seconds=min(8.0, config.timeout_seconds),
    ))
    status = search_provider.search_provider_route_status(
        config,
        route,
        is_secondary=route == config.secondary,
        role=(
            "fallback" if route == config.fallback
            else "assist" if route == config.assist
            else "primary"
        ),
        provider=provider,
    )
    output = {
        "status": "ok" if response.ok else "failed",
        "result_count": len(response.results),
        "error_type": search_service.safe_search_error_type(response.error_type, default=""),
        "health": status["health"],
        "ready": status["ready"],
    }
    print(json.dumps(output, sort_keys=True))
    return 0 if response.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
