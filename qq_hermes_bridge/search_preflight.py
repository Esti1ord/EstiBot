"""Read-only, no-request readiness summary for bridge-owned web search."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from . import search_config, search_provider
from .search import stack as search_v2_stack


def _role_status(
    config: search_config.SearchConfig,
    route: search_config.SearchProviderConfig | None,
    *,
    role: str,
) -> dict[str, bool]:
    status = search_provider.search_provider_route_status(
        config,
        route,
        is_secondary=role == "assist",
        role=role,
        provider=None,
    )
    credential_configured = bool(route is not None and route.api_key_env)
    credential_ready = bool(
        route is not None
        and (
            not route.api_key_env
            or bool(os.getenv(route.api_key_env, "").strip())
        )
    )
    return {
        "configured": bool(status["configured"]),
        "credential_configured": credential_configured,
        "credential_ready": credential_ready,
        # If an operator explicitly configured a credential identity, an empty
        # value is not a ready authenticated route even when the protocol also
        # happens to permit anonymous requests.
        "route_ready": bool(status["ready"] and credential_ready),
    }


def _credential_duplicate_definition_count(
    config: search_config.SearchConfig,
    dotenv_path: Path | None,
) -> int:
    if dotenv_path is None or not dotenv_path.is_file():
        return 0
    credential_names = {
        route.api_key_env
        for route in (config.primary, config.assist, config.fallback)
        if route is not None and route.api_key_env
    }
    counts = {name: 0 for name in credential_names}
    try:
        lines = dotenv_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return 0
    for raw_line in lines[:5000]:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name = line.split("=", 1)[0].strip()
        if name in counts:
            counts[name] += 1
    return sum(max(0, count - 1) for count in counts.values())


def build_preflight(
    config: search_config.SearchConfig,
    *,
    dotenv_path: Path | None = None,
) -> dict[str, Any]:
    """Return booleans/counts/fixed selector state without network activity."""
    roles = {
        "primary": _role_status(config, config.primary, role="primary"),
        "assist": _role_status(config, config.assist, role="assist"),
        "fallback": _role_status(config, config.fallback, role="fallback"),
    }
    v2_stack = search_v2_stack.build_v2_stack(config)
    selection = search_config.select_search_orchestrator(
        config,
        v2_available=v2_stack.available,
    )
    return {
        "enabled": bool(config.enabled),
        "configured_role_count": sum(item["configured"] for item in roles.values()),
        "ready_role_count": sum(item["route_ready"] for item in roles.values()),
        "credential_configured_count": sum(item["credential_configured"] for item in roles.values()),
        "credential_ready_count": sum(
            item["credential_configured"] and item["credential_ready"] for item in roles.values()
        ),
        "credential_duplicate_definition_count": _credential_duplicate_definition_count(
            config,
            dotenv_path,
        ),
        "roles": roles,
        "orchestrator": {
            "mode": selection.effective_mode,
            "status": selection.status,
            "v2_canary_enabled": bool(config.v2_canary_enabled),
            "v2_canary_group_count": len(config.v2_canary_group_ids),
        },
    }
