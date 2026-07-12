"""Canonical local SearXNG adapter for Search Runtime v2.

This module owns the complete SearXNG boundary: literal-loopback endpoint
validation, privacy sanitization, JSON GET transport, response normalization,
bounded evidence, and process-local health.  It imports neither bridge runtime
globals nor the legacy provider/search dataclasses.
"""
from __future__ import annotations

import ipaddress
import math
import os
import re
import socket
from typing import Any
from urllib.parse import unquote, urlparse, urlunparse

import httpx

from ...search_config import SearchConfig, SearchProviderConfig
from ..contracts import Evidence, SearchRequest, SearchResponse


SEARXNG_PROVIDER_NAME = "searxng"
SEARXNG_MAX_RESULTS = 50
SEARXNG_RUNTIME_HEALTH = frozenset({
    "unknown", "available", "unavailable", "authentication_required",
})

_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_CQ_CODE_RE = re.compile(r"\[CQ:[^\]]*\]", re.IGNORECASE)
_LABELED_ID_RE = re.compile(r"(?i)(?:qq|群号|群聊|group(?:\s*id)?)[：:=\s#-]*\d{5,12}")
_LONG_ID_RE = re.compile(r"(?<!\d)\d{5,12}(?!\d)")
_MENTION_RE = re.compile(r"(?<![\w.+-])[@＠][^\s，。！？,.!?;；:：]{1,32}")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_SPACE_RE = re.compile(r"\s+")
_INVALID_PERCENT_ESCAPE_RE = re.compile(r"%(?![0-9A-Fa-f]{2})")


def _contains_unsafe_url_text(value: str) -> bool:
    """Reject raw or percent-decoded whitespace/control URL material."""
    if _INVALID_PERCENT_ESCAPE_RE.search(value):
        return True
    decoded = unquote(value)
    return any(
        char.isspace() or ord(char) < 32 or ord(char) == 127 for char in value
    ) or any(
        char.isspace() or ord(char) < 32 or ord(char) == 127 for char in decoded
    )


def _clip(value: object, limit: int) -> str:
    if not isinstance(value, (str, int, float)):
        return ""
    return str(value).strip()[:limit]


def _remove_probable_private_id(match: re.Match[str]) -> str:
    value = match.group(0)
    if len(value) == 8:
        try:
            year = int(value[:4])
            month = int(value[4:6])
            day = int(value[6:])
        except ValueError:
            pass
        else:
            if 1900 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31:
                return value
    return " "


def sanitize_query(value: object, *, max_chars: int = 200) -> str:
    """Apply the established outbound-query privacy boundary."""
    if not isinstance(value, str):
        return ""
    text = _CQ_CODE_RE.sub(" ", value)
    text = _LABELED_ID_RE.sub(" ", text)
    text = _LONG_ID_RE.sub(_remove_probable_private_id, text)
    text = _MENTION_RE.sub(" ", text)
    text = _CONTROL_RE.sub(" ", text)
    text = _SPACE_RE.sub(" ", text).strip(" ，。！？,.!?;；:：-")
    return text[: max(1, int(max_chars))].rstrip()


def normalize_category(value: object) -> str:
    category = str(value or "general").strip().lower()
    return category if category in {"general", "news"} else "general"


def _safe_public_url(value: object) -> str:
    if not isinstance(value, str):
        return ""
    url = value[:1200]
    if not url or _contains_unsafe_url_text(url):
        return ""
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return ""
    if parsed.scheme.lower() not in {"http", "https"} or not hostname:
        return ""
    if parsed.username is not None or parsed.password is not None or parsed.fragment:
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
        return ""
    netloc = lowered_host
    if ":" in lowered_host and not lowered_host.startswith("["):
        netloc = f"[{lowered_host}]"
    if port is not None:
        netloc += f":{port}"
    return urlunparse((
        parsed.scheme.lower(), netloc, parsed.path or "", parsed.params,
        parsed.query, "",
    ))[:1200]


def valid_endpoint(value: object) -> str:
    """Accept only literal IPv4/IPv6 loopback HTTP(S) endpoints."""
    if not isinstance(value, str) or not value or len(value) > 1200:
        return ""
    # Whitespace/control characters are rejected rather than normalized so an
    # operator typo cannot silently change the credential/request destination.
    if _contains_unsafe_url_text(value):
        return ""
    try:
        parsed = urlparse(value)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return ""
    if (
        parsed.scheme.lower() not in {"http", "https"}
        or hostname not in {"127.0.0.1", "::1"}
        or parsed.username is not None
        or parsed.password is not None
        or parsed.params
        or ";" in parsed.path
        or parsed.query
        or parsed.fragment
    ):
        return ""
    # Parsing through ipaddress is intentionally redundant with the literal
    # comparison: it documents and guards the supported address family only.
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return ""
    if not address.is_loopback:
        return ""
    # ``urlparse`` treats an empty port as no port and would otherwise silently
    # turn ``host:`` into ``host`` during reconstruction.
    if parsed.netloc.endswith(":"):
        return ""
    netloc = hostname if address.version == 4 else f"[{hostname}]"
    if port is not None:
        netloc += f":{port}"
    return urlunparse((
        parsed.scheme.lower(), netloc, parsed.path or "", "", "", "",
    ))[:1200]


def route_identity(route: SearchProviderConfig) -> tuple[str, str]:
    return (SEARXNG_PROVIDER_NAME, valid_endpoint(route.endpoint).casefold())


def api_key_env_valid(value: object) -> bool:
    raw = str(value or "").strip()
    return not raw or bool(_ENV_NAME_RE.fullmatch(raw))


def build_request(request: SearchRequest) -> dict[str, str]:
    """Build the direct SearXNG JSON query without category assumptions."""
    return {"q": request.query, "format": "json"}


def _evidence_from_item(item: object) -> Evidence | None:
    if not isinstance(item, dict):
        return None
    url = _safe_public_url(item.get("url") or item.get("link") or item.get("href"))
    title = _clip(item.get("title") or item.get("name"), 240)
    snippet = _clip(
        item.get("snippet")
        or item.get("description")
        or item.get("summary")
        or item.get("content"),
        1000,
    )
    if not url or not (title or snippet):
        return None
    return Evidence(
        title=title,
        url=url,
        snippet=snippet,
        source=_clip(urlparse(url).hostname, 120),
        published_at=_clip(
            item.get("published_at")
            or item.get("publishedAt")
            or item.get("publishedDate")
            or item.get("date")
            or item.get("published_time"),
            80,
        ),
    )


def normalize_response(payload: object, *, max_results: int) -> SearchResponse:
    if not isinstance(payload, dict):
        return SearchResponse(ok=False, error_type="invalid_response")
    raw_results = payload.get("results")
    if not isinstance(raw_results, list):
        return SearchResponse(ok=False, error_type="invalid_response")
    evidence: list[Evidence] = []
    seen: set[str] = set()
    result_limit = max(1, min(SEARXNG_MAX_RESULTS, int(max_results or 1)))
    for raw in raw_results[:SEARXNG_MAX_RESULTS]:
        item = _evidence_from_item(raw)
        if item is None:
            continue
        key = item.url.casefold()
        if key in seen:
            continue
        seen.add(key)
        evidence.append(item)
        if len(evidence) >= result_limit:
            break
    if not evidence:
        return SearchResponse(ok=False, error_type="empty_results")
    return SearchResponse(ok=True, results=tuple(evidence))


class SearxngProvider:
    """Synchronous canonical adapter for the separately deployed local route."""

    name = SEARXNG_PROVIDER_NAME

    def __init__(
        self,
        config: SearchConfig,
        *,
        route: SearchProviderConfig | None = None,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
        legacy_http_status_errors: bool = False,
    ) -> None:
        self._config = config
        self._route = route or config.primary
        self._transport = transport
        self._client = client
        self._legacy_http_status_errors = legacy_http_status_errors is True
        self._runtime_health = "unknown"

    @property
    def identity(self) -> tuple[str, str]:
        return route_identity(self._route)

    @property
    def runtime_health(self) -> str:
        return self._runtime_health

    @property
    def route_config(self) -> SearchProviderConfig:
        return self._route

    def normalize_request(self, request: SearchRequest) -> SearchRequest:
        """Return the exact bounded request shape this route will dispatch."""
        return SearchRequest(
            query=sanitize_query(request.query),
            max_results=min(
                SEARXNG_MAX_RESULTS,
                self._config.candidate_results,
                max(1, int(request.max_results or 1)),
            ),
            category=normalize_category(request.category),
            timeout_seconds=request.timeout_seconds,
            query_variant_id=request.query_variant_id,
            query_purpose=request.query_purpose,
            cache_policy=request.cache_policy,
        )

    def _runtime_failure(self, error_type: str) -> SearchResponse:
        self._runtime_health = "unavailable"
        return SearchResponse(ok=False, error_type=error_type)

    def search(self, request: SearchRequest) -> SearchResponse:
        if not self._config.enabled:
            return SearchResponse(ok=False, error_type="disabled")
        if not self._route.enabled or self._route.name != self.name:
            return SearchResponse(ok=False, error_type="unsupported_provider")
        endpoint = valid_endpoint(self._route.endpoint)
        if not endpoint:
            error_type = (
                "missing_endpoint"
                if not str(self._route.endpoint or "").strip()
                else "invalid_endpoint"
            )
            return SearchResponse(ok=False, error_type=error_type)
        clean_request = self.normalize_request(request)
        if not clean_request.query:
            return SearchResponse(ok=False, error_type="empty_sanitized_query")
        api_key_env = str(self._route.api_key_env or "").strip()
        if not api_key_env_valid(api_key_env):
            return SearchResponse(ok=False, error_type="invalid_api_key_env")
        # Optional operator authentication is deliberately read on every call.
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
        try:
            if self._client is not None:
                response = self._client.get(
                    endpoint,
                    headers=headers,
                    params=build_request(clean_request),
                    timeout=timeout_seconds,
                    follow_redirects=False,
                )
            else:
                with httpx.Client(trust_env=False, transport=self._transport) as client:
                    response = client.get(
                        endpoint,
                        headers=headers,
                        params=build_request(clean_request),
                        timeout=timeout_seconds,
                        follow_redirects=False,
                    )
        except httpx.TimeoutException:
            return self._runtime_failure("timeout")
        except httpx.HTTPError:
            return self._runtime_failure("http_error")
        except Exception:
            return self._runtime_failure("internal_error")
        if self._legacy_http_status_errors and (
            response.status_code < 200 or response.status_code >= 300
        ):
            return self._runtime_failure("http_status")
        if response.status_code == 401:
            return self._runtime_failure("authentication_required")
        if response.status_code == 429:
            return self._runtime_failure("rate_limited")
        if response.status_code in {432, 433}:
            return self._runtime_failure("quota_exceeded")
        if response.status_code < 200 or response.status_code >= 300:
            return self._runtime_failure("http_status")
        try:
            payload = response.json()
        except ValueError:
            return self._runtime_failure("invalid_json")
        normalized = normalize_response(payload, max_results=clean_request.max_results)
        self._runtime_health = (
            "available"
            if normalized.ok or normalized.error_type == "empty_results"
            else "unavailable"
        )
        return normalized


__all__ = (
    "SEARXNG_MAX_RESULTS",
    "SEARXNG_PROVIDER_NAME",
    "SEARXNG_RUNTIME_HEALTH",
    "SearxngProvider",
    "api_key_env_valid",
    "build_request",
    "normalize_category",
    "normalize_response",
    "route_identity",
    "sanitize_query",
    "valid_endpoint",
)
