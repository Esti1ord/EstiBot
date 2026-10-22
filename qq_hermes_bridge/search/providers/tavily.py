"""Canonical Tavily Search adapter for Search Runtime v2.

The adapter owns every Tavily-specific decision: credential destination
validation, request compilation, transport, response normalization, health,
and the local dispatched-basic-attempt counter.  It deliberately depends on
neither bridge runtime globals nor unrelated search layers.
"""
from __future__ import annotations

import ipaddress
import math
import os
import re
import socket
from dataclasses import replace
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlparse, urlunparse

import httpx

from ...search_config import DEFAULT_TAVILY_ENDPOINT, SearchConfig, SearchProviderConfig
from ..contracts import Evidence, SearchRequest, SearchResponse


TAVILY_PROVIDER_NAME = "tavily"
TAVILY_MAX_RESULTS = 20
TAVILY_RUNTIME_HEALTH = frozenset({
    "unknown", "available", "unavailable", "authentication_required",
})

_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_CQ_CODE_RE = re.compile(r"\[CQ:[^\]]*\]", re.IGNORECASE)
_LABELED_ID_RE = re.compile(r"(?i)(?:qq|群号|群聊|group(?:\s*id)?)[：:=\s#-]*\d{5,12}")
_LONG_ID_RE = re.compile(r"(?<!\d)\d{5,12}(?!\d)")
_MENTION_RE = re.compile(r"(?<![\w.+-])[@＠][^\s，。！？,.!?;；:：]{1,32}")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_SPACE_RE = re.compile(r"\s+")


def _clip(value: object, limit: int) -> str:
    if not isinstance(value, (str, int, float)):
        return ""
    return str(value).strip()[:limit]


def _remove_probable_private_id(match: re.Match[str]) -> str:
    value = match.group(0)
    # YYYYMM is a public calendar period, including season-table URL paths.
    if len(value) == 6 and 1900 <= int(value[:4]) <= 2100 and 1 <= int(value[4:]) <= 12:
        return value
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
    """Return the sole allowed Bearer-key destination, otherwise empty."""
    raw = str(value or "").strip()
    if raw != DEFAULT_TAVILY_ENDPOINT:
        return ""
    try:
        parsed = urlparse(raw)
    except ValueError:
        return ""
    if (
        parsed.scheme != "https"
        or parsed.hostname != "api.tavily.com"
        or parsed.port is not None
        or parsed.path != "/search"
        or parsed.params
        or parsed.query
        or parsed.fragment
        or parsed.username is not None
        or parsed.password is not None
    ):
        return ""
    return DEFAULT_TAVILY_ENDPOINT


def route_identity(route: SearchProviderConfig) -> tuple[str, str]:
    return (TAVILY_PROVIDER_NAME, valid_endpoint(route.endpoint).casefold())


def api_key_env_valid(value: object) -> bool:
    raw = str(value or "").strip()
    return bool(raw and _ENV_NAME_RE.fullmatch(raw))


def build_request(request: SearchRequest) -> dict[str, Any]:
    """Build the fixed basic-depth, result-only Tavily JSON body."""
    return {
        "query": request.query,
        "search_depth": "basic",
        "auto_parameters": False,
        "topic": "news" if normalize_category(request.category) == "news" else "general",
        "max_results": max(1, min(TAVILY_MAX_RESULTS, int(request.max_results or 1))),
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False,
    }


def _safe_publication_date(value: object) -> str:
    if not isinstance(value, str):
        return ""
    raw = value.strip()
    if not raw or len(raw) > 80 or any(ord(char) < 32 for char in raw):
        return ""
    try:
        parsed_date = date.fromisoformat(raw)
    except ValueError:
        parsed_date = None
    if parsed_date is not None:
        return parsed_date.isoformat()
    try:
        parsed_datetime = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed_datetime = parsedate_to_datetime(raw)
        except (TypeError, ValueError, OverflowError):
            return ""
    # Publication dates are publisher-local calendar labels. UTC conversion
    # would incorrectly move near-midnight offset timestamps to another day.
    return parsed_datetime.date().isoformat()


def normalize_response(payload: object, *, max_results: int) -> SearchResponse:
    if not isinstance(payload, dict):
        return SearchResponse(ok=False, error_type="invalid_response")
    raw_results = payload.get("results")
    if not isinstance(raw_results, list):
        return SearchResponse(ok=False, error_type="invalid_response")
    evidence: list[Evidence] = []
    seen: set[str] = set()
    shaped_item_seen = False
    for raw in raw_results[:TAVILY_MAX_RESULTS]:
        if not isinstance(raw, dict):
            continue
        title_value = raw.get("title")
        url_value = raw.get("url")
        content_value = raw.get("content")
        if not all(isinstance(item, str) for item in (title_value, url_value, content_value)):
            continue
        shaped_item_seen = True
        url = _safe_public_url(url_value)
        title = _clip(title_value, 240)
        snippet = _clip(content_value, 1000)
        if not url or not (title or snippet):
            continue
        key = url.casefold()
        if key in seen:
            continue
        seen.add(key)
        evidence.append(Evidence(
            title=title,
            url=url,
            snippet=snippet,
            source=_clip(urlparse(url).hostname, 120),
            published_at=_safe_publication_date(
                raw.get("published_date")
                or raw.get("published_at")
                or raw.get("publishedDate")
            ),
        ))
        if len(evidence) >= max(1, min(TAVILY_MAX_RESULTS, int(max_results or 1))):
            break
    if evidence:
        return SearchResponse(ok=True, results=tuple(evidence))
    if raw_results and not shaped_item_seen:
        return SearchResponse(ok=False, error_type="invalid_response")
    return SearchResponse(ok=False, error_type="empty_results")


class TavilyProvider:
    """Synchronous canonical Tavily provider using v2 contracts."""

    name = TAVILY_PROVIDER_NAME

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
            query=(_SPACE_RE.sub(" ", _CONTROL_RE.sub(" ", _CQ_CODE_RE.sub(" ", request.query))).strip()
                   if request.query_variant_id == "native_model" else sanitize_query(request.query)),
            max_results=min(
                TAVILY_MAX_RESULTS,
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
        self._runtime_health = (
            "authentication_required"
            if error_type in {"missing_api_key", "authentication_required"}
            else "unavailable"
        )
        return SearchResponse(ok=False, error_type=error_type)

    @staticmethod
    def _with_basic_attempt(response: SearchResponse) -> SearchResponse:
        summary = response.execution_summary
        return replace(
            response,
            execution_summary=replace(
                summary,
                tavily_basic_credit_equivalent_attempts=(
                    summary.tavily_basic_credit_equivalent_attempts + 1
                ),
            ),
        )

    def search(self, request: SearchRequest) -> SearchResponse:
        if not self._config.enabled:
            return SearchResponse(ok=False, error_type="disabled")
        if not self._route.enabled or self._route.name != self.name:
            return SearchResponse(ok=False, error_type="unsupported_provider")
        endpoint = valid_endpoint(self._route.endpoint)
        if not endpoint:
            error_type = "missing_endpoint" if not str(self._route.endpoint or "").strip() else "invalid_endpoint"
            return self._runtime_failure(error_type)
        clean_request = self.normalize_request(request)
        if not clean_request.query:
            return SearchResponse(ok=False, error_type="empty_sanitized_query")
        api_key_env = str(self._route.api_key_env or "").strip()
        if api_key_env and not _ENV_NAME_RE.fullmatch(api_key_env):
            return self._runtime_failure("invalid_api_key_env")
        api_key = os.getenv(api_key_env, "").strip() if api_key_env else ""
        if not api_key:
            return self._runtime_failure("missing_api_key")
        timeout_seconds = self._config.timeout_seconds
        if clean_request.timeout_seconds is not None:
            try:
                requested_timeout = float(clean_request.timeout_seconds)
            except (TypeError, ValueError):
                pass
            else:
                if math.isfinite(requested_timeout):
                    timeout_seconds = min(timeout_seconds, max(0.001, requested_timeout))
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        try:
            if self._client is not None:
                response = self._client.post(
                    endpoint,
                    headers=headers,
                    json=build_request(clean_request),
                    timeout=timeout_seconds,
                    follow_redirects=False,
                )
            else:
                with httpx.Client(trust_env=False, transport=self._transport) as client:
                    response = client.post(
                        endpoint,
                        headers=headers,
                        json=build_request(clean_request),
                        timeout=timeout_seconds,
                        follow_redirects=False,
                    )
        except httpx.TimeoutException:
            return self._with_basic_attempt(self._runtime_failure("timeout"))
        except httpx.HTTPError:
            return self._with_basic_attempt(self._runtime_failure("http_error"))
        except Exception:
            return self._with_basic_attempt(self._runtime_failure("internal_error"))
        if response.status_code == 401:
            return self._with_basic_attempt(self._runtime_failure("authentication_required"))
        if response.status_code == 429:
            return self._with_basic_attempt(self._runtime_failure("rate_limited"))
        if response.status_code in {432, 433}:
            return self._with_basic_attempt(self._runtime_failure("quota_exceeded"))
        if response.status_code < 200 or response.status_code >= 300:
            return self._with_basic_attempt(self._runtime_failure("http_status"))
        try:
            payload = response.json()
        except ValueError:
            return self._with_basic_attempt(self._runtime_failure("invalid_json"))
        normalized = normalize_response(payload, max_results=clean_request.max_results)
        self._runtime_health = (
            "available"
            if normalized.ok or normalized.error_type == "empty_results"
            else "unavailable"
        )
        return self._with_basic_attempt(normalized)


__all__ = (
    "TAVILY_MAX_RESULTS",
    "TAVILY_PROVIDER_NAME",
    "TAVILY_RUNTIME_HEALTH",
    "TavilyProvider",
    "api_key_env_valid",
    "build_request",
    "normalize_category",
    "normalize_response",
    "route_identity",
    "sanitize_query",
    "valid_endpoint",
)
