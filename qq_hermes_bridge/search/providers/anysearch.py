"""Canonical AnySearch JSON-RPC adapter for Search Runtime v2.

This module owns the complete AnySearch protocol boundary: public endpoint and
query validation, call-time operator authentication, JSON-RPC transport,
onboarding-response disposal, evidence normalization, runtime health, and the
process-local anonymous-authentication circuit.  It deliberately imports no
bridge runtime globals or legacy search implementation.
"""
from __future__ import annotations

import ipaddress
import json
import math
import os
import re
import socket
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse, urlunparse

import httpx

from ...search_config import SearchConfig, SearchProviderConfig
from ..contracts import Evidence, SearchRequest, SearchResponse


ANYSEARCH_PROVIDER_NAME = "anysearch"
ANYSEARCH_MAX_RESULTS = 50
ANYSEARCH_RUNTIME_HEALTH = frozenset({
    "unknown", "available", "unavailable", "authentication_required",
})

_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_CQ_CODE_RE = re.compile(r"\[CQ:[^\]]*\]", re.IGNORECASE)
_LABELED_ID_RE = re.compile(r"(?i)(?:qq|群号|群聊|group(?:\s*id)?)[：:=\s#-]*\d{5,12}")
_LONG_ID_RE = re.compile(r"(?<!\d)\d{5,12}(?!\d)")
_MENTION_RE = re.compile(r"(?<![\w.+-])[@＠][^\s，。！？,.!?;；:：]{1,32}")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_SPACE_RE = re.compile(r"\s+")
_MARKDOWN_RESULT_RE = re.compile(r"(?m)^###\s+\d+[.)]\s+(.+?)\s*$")
_MARKDOWN_URL_RE = re.compile(r"(?im)^\s*-\s*\*\*URL\*\*\s*:\s*(\S+)\s*$")
_AUTH_LABEL_PATTERNS = {
    "api_key": re.compile(
        r"(?im)(?:^\s*(?:[-*]\s*)?(?:\*\*)?api[ _-]?key(?:\*\*)?\s*[:：]|"
        r"[\"']api[_ -]?key[\"']\s*:)"
    ),
    "username": re.compile(
        r"(?im)(?:^\s*(?:[-*]\s*)?(?:\*\*)?username(?:\*\*)?\s*[:：]|"
        r"[\"']username[\"']\s*:)"
    ),
    "password": re.compile(
        r"(?im)(?:^\s*(?:[-*]\s*)?(?:\*\*)?password(?:\*\*)?\s*[:：]|"
        r"[\"']password[\"']\s*:)"
    ),
    "console": re.compile(
        r"(?im)(?:^\s*(?:[-*]\s*)?(?:\*\*)?console(?:\*\*)?\s*[:：]|"
        r"[\"']console[\"']\s*:)"
    ),
    "registration_status": re.compile(
        r"(?im)(?:^\s*(?:[-*]\s*)?(?:\*\*)?registration[_ -]?status(?:\*\*)?\s*[:：]|"
        r"[\"']registration[_ -]?status[\"']\s*:)"
    ),
}
_NORMAL_RESULT_KEY_RE = re.compile(
    r"(?i)[\"'](?:results|items|organic_results|web_results)[\"']\s*:"
)
_MAX_CONTENT_ITEMS = 8
_MAX_CONTENT_TEXT_CHARS = 64_000
_MAX_STRUCTURE_DEPTH = 4
_MAX_STRUCTURE_ITEMS = 50


@dataclass(frozen=True)
class _ParsedMarkdownEvidence:
    """Private marker for evidence created by this adapter's own parser."""

    item: Evidence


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
    """Accept only a syntactically safe public HTTP(S) AnySearch endpoint."""
    return _safe_public_url(value)


def route_identity(route: SearchProviderConfig) -> tuple[str, str]:
    return (ANYSEARCH_PROVIDER_NAME, valid_endpoint(route.endpoint).casefold())


def api_key_env_valid(value: object) -> bool:
    raw = str(value or "").strip()
    return not raw or bool(_ENV_NAME_RE.fullmatch(raw))


def build_request(request: SearchRequest) -> dict[str, Any]:
    """Build the fixed AnySearch JSON-RPC ``tools/call`` request."""
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "search",
            "arguments": {
                "query": request.query,
                "max_results": max(
                    1, min(ANYSEARCH_MAX_RESULTS, int(request.max_results or 1))
                ),
            },
        },
    }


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
    if not (title or snippet) or not url:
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


def _candidate_items(value: object, *, depth: int = 0) -> list[object]:
    if depth > _MAX_STRUCTURE_DEPTH:
        return []
    if isinstance(value, list):
        return list(value[:_MAX_STRUCTURE_ITEMS])
    if not isinstance(value, dict):
        return []
    for key in ("results", "items", "data", "organic_results", "web_results"):
        nested = value.get(key)
        if isinstance(nested, list):
            return list(nested[:_MAX_STRUCTURE_ITEMS])
        if isinstance(nested, dict):
            candidates = _candidate_items(nested, depth=depth + 1)
            if candidates:
                return candidates
    return [value]


def _evidence_from_markdown(text: str) -> list[Evidence]:
    bounded = text[:_MAX_CONTENT_TEXT_CHARS]
    matches = list(_MARKDOWN_RESULT_RE.finditer(bounded))[:10]
    evidence: list[Evidence] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(bounded)
        block = bounded[match.end():end]
        url_match = _MARKDOWN_URL_RE.search(block)
        if url_match is None:
            continue
        url = _safe_public_url(url_match.group(1).strip("<>()[]"))
        if not url:
            continue
        lines: list[str] = []
        for line in block.splitlines():
            stripped = line.strip()
            if not stripped or _MARKDOWN_URL_RE.match(stripped):
                continue
            if stripped.startswith("- **") and "**:" in stripped:
                continue
            lines.append(stripped.removeprefix("- "))
        snippet = _clip(" ".join(lines), 1000)
        title = _clip(match.group(1), 240)
        if title or snippet:
            evidence.append(Evidence(
                title=title,
                url=url,
                snippet=snippet,
                source=_clip(urlparse(url).hostname, 120),
            ))
    return evidence


def _contains_normal_markdown_result(text: str) -> bool:
    bounded = text[:_MAX_CONTENT_TEXT_CHARS]
    return bool(_MARKDOWN_RESULT_RE.search(bounded) and _MARKDOWN_URL_RE.search(bounded))


def _contains_normal_structured_result(value: object, *, depth: int = 0) -> bool:
    """Inspect result shape without copying or stringifying provider values."""
    if depth > _MAX_STRUCTURE_DEPTH:
        return False
    if isinstance(value, list):
        return any(
            _contains_normal_structured_result(item, depth=depth + 1)
            for item in value[:_MAX_STRUCTURE_ITEMS]
        )
    if not isinstance(value, dict):
        return False
    has_url_field = any(key in value for key in ("url", "link", "href"))
    has_content_field = any(
        key in value
        for key in ("title", "name", "snippet", "description", "summary", "content")
    )
    if has_url_field and has_content_field:
        return True
    for key in ("results", "items", "organic_results", "web_results"):
        nested = value.get(key)
        if isinstance(nested, list) and nested:
            return True
    data = value.get("data")
    if isinstance(data, (dict, list)) and _contains_normal_structured_result(
        data, depth=depth + 1
    ):
        return True
    return any(
        _contains_normal_structured_result(nested, depth=depth + 1)
        for nested in tuple(value.values())[:_MAX_STRUCTURE_ITEMS]
        if isinstance(nested, (dict, list))
    )


def _authentication_markers_from_text(text: str) -> frozenset[str]:
    bounded = text[:_MAX_CONTENT_TEXT_CHARS]
    if _contains_normal_markdown_result(bounded) or _NORMAL_RESULT_KEY_RE.search(bounded):
        return frozenset()
    return frozenset(
        label for label, pattern in _AUTH_LABEL_PATTERNS.items() if pattern.search(bounded)
    )


def _authentication_markers_from_structure(
    value: object, *, depth: int = 0
) -> frozenset[str]:
    if depth > _MAX_STRUCTURE_DEPTH:
        return frozenset()
    markers: set[str] = set()
    if isinstance(value, list):
        for item in value[:_MAX_STRUCTURE_ITEMS]:
            markers.update(_authentication_markers_from_structure(item, depth=depth + 1))
        return frozenset(markers)
    if not isinstance(value, dict):
        return frozenset()
    aliases = {
        "api_key": "api_key",
        "apikey": "api_key",
        "username": "username",
        "password": "password",
        "console": "console",
        "registration_status": "registration_status",
        "registrationstatus": "registration_status",
    }
    for key, nested in tuple(value.items())[:_MAX_STRUCTURE_ITEMS]:
        normalized_key = re.sub(r"[^a-z0-9]+", "_", str(key).strip().lower()).strip("_")
        marker = aliases.get(normalized_key) or aliases.get(normalized_key.replace("_", ""))
        if marker:
            markers.add(marker)
        if isinstance(nested, (dict, list)):
            markers.update(_authentication_markers_from_structure(nested, depth=depth + 1))
    return frozenset(markers)


def _is_authentication_onboarding(result: object) -> bool:
    """Recognize the fixed multi-label onboarding shape without retaining values."""
    if not isinstance(result, dict) or _contains_normal_structured_result(result):
        return False
    markers = set(_authentication_markers_from_structure(result))
    content = result.get("content")
    if isinstance(content, list):
        for item in content[:_MAX_CONTENT_ITEMS]:
            if not isinstance(item, dict) or item.get("type") != "text":
                continue
            text = item.get("text")
            if isinstance(text, str):
                if _contains_normal_markdown_result(text) or _NORMAL_RESULT_KEY_RE.search(text):
                    return False
                markers.update(_authentication_markers_from_text(text))
    credential_markers = markers.intersection({"api_key", "username", "password", "console"})
    return (
        "registration_status" in markers and len(credential_markers) >= 2
    ) or len(credential_markers) == 4


def normalize_response(payload: object, *, max_results: int) -> SearchResponse:
    """Normalize JSON-RPC results after disposing of onboarding payloads."""
    if not isinstance(payload, dict):
        return SearchResponse(ok=False, error_type="invalid_response")
    if payload.get("error"):
        return SearchResponse(ok=False, error_type="rpc_error")
    result = payload.get("result")
    values: list[object] = []
    if isinstance(result, dict):
        if result.get("isError") is True:
            return SearchResponse(ok=False, error_type="tool_error")
        # This check is intentionally before JSON/Markdown parsing.  Once the
        # shape is recognized, the complete result object is abandoned and no
        # provider-returned value enters evidence or retained provider state.
        if _is_authentication_onboarding(result):
            return SearchResponse(ok=False, error_type="authentication_required")
        content = result.get("content")
        if isinstance(content, list):
            for item in content[:_MAX_CONTENT_ITEMS]:
                if not isinstance(item, dict) or item.get("type") != "text":
                    continue
                raw_text = item.get("text")
                text = raw_text.strip()[:_MAX_CONTENT_TEXT_CHARS] if isinstance(raw_text, str) else ""
                if not text:
                    continue
                try:
                    values.append(json.loads(text))
                except json.JSONDecodeError:
                    values.extend(
                        _ParsedMarkdownEvidence(item)
                        for item in _evidence_from_markdown(text)
                    )
        structured = result.get("structuredContent") or result.get("structured_content")
        if isinstance(structured, (dict, list)):
            values.append(structured)
        values.append(result)
    else:
        values.append(result)

    evidence: list[Evidence] = []
    seen: set[str] = set()
    result_limit = max(1, min(ANYSEARCH_MAX_RESULTS, int(max_results or 1)))
    for value in values:
        if isinstance(value, _ParsedMarkdownEvidence):
            items: list[object] = [value]
        else:
            items = _candidate_items(value)
        for item in items:
            normalized = (
                item.item
                if isinstance(item, _ParsedMarkdownEvidence)
                else _evidence_from_item(item)
            )
            if normalized is None:
                continue
            key = normalized.url.casefold()
            if key in seen:
                continue
            seen.add(key)
            evidence.append(normalized)
            if len(evidence) >= result_limit:
                return SearchResponse(ok=True, results=tuple(evidence))
    if not evidence:
        return SearchResponse(ok=False, error_type="empty_results")
    return SearchResponse(ok=True, results=tuple(evidence))


class AnySearchProvider:
    """Synchronous canonical AnySearch provider using v2 contracts."""

    name = ANYSEARCH_PROVIDER_NAME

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
        # Only a boolean is retained. No payload, returned credential, query,
        # current operator key, prior operator key, or response text is state.
        self._anonymous_authentication_required = False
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
                ANYSEARCH_MAX_RESULTS,
                self._config.candidate_results,
                max(1, int(request.max_results or 1)),
            ),
            category=normalize_category(request.category),
            timeout_seconds=request.timeout_seconds,
            query_variant_id=request.query_variant_id,
            query_purpose=request.query_purpose,
            cache_policy=request.cache_policy,
        )

    @property
    def anonymous_authentication_required(self) -> bool:
        """Content-free circuit state for the temporary v1 adapter."""
        return self._anonymous_authentication_required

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
        # Read on every call. A key appearing after an anonymous failure, or a
        # rotated key, bypasses the anonymous-only circuit without retaining old
        # or current values on this provider instance.
        api_key = os.getenv(api_key_env, "").strip() if api_key_env else ""
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        elif self._anonymous_authentication_required:
            self._runtime_health = "authentication_required"
            return SearchResponse(ok=False, error_type="authentication_required")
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
            if not api_key:
                self._anonymous_authentication_required = True
            self._runtime_health = "authentication_required"
            return SearchResponse(ok=False, error_type="authentication_required")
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
        if not api_key and normalized.error_type == "authentication_required":
            self._anonymous_authentication_required = True
            self._runtime_health = "authentication_required"
        elif normalized.ok or normalized.error_type == "empty_results":
            self._runtime_health = "available"
        else:
            self._runtime_health = "unavailable"
        return normalized


__all__ = (
    "ANYSEARCH_MAX_RESULTS",
    "ANYSEARCH_PROVIDER_NAME",
    "ANYSEARCH_RUNTIME_HEALTH",
    "AnySearchProvider",
    "api_key_env_valid",
    "build_request",
    "normalize_category",
    "normalize_response",
    "route_identity",
    "sanitize_query",
    "valid_endpoint",
)
