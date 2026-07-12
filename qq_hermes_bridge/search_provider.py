"""Direct HTTP search providers owned by the QQ bridge."""
from __future__ import annotations

import ipaddress
import json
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

from .search_config import DEFAULT_TAVILY_ENDPOINT, SearchConfig, SearchProviderConfig
from .search_service import (
    SearchEvidence,
    SearchProvider,
    SearchRequest,
    SearchResponse,
    TieredSearchProvider,
    normalize_search_category,
    sanitize_search_query,
)


_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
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
_TAVILY_MAX_RESULTS = 20


def build_anysearch_request(request: SearchRequest) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "search",
            "arguments": {
                "query": request.query,
                "max_results": max(1, min(50, int(request.max_results or 1))),
            },
        },
    }


def build_tavily_request(request: SearchRequest) -> dict[str, Any]:
    """Build the fixed-cost, result-only Tavily request contract."""
    return {
        "query": request.query,
        "search_depth": "basic",
        "auto_parameters": False,
        "topic": "news" if normalize_search_category(request.category) == "news" else "general",
        "max_results": max(1, min(_TAVILY_MAX_RESULTS, int(request.max_results or 1))),
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False,
    }


def _clip(value: object, limit: int) -> str:
    if not isinstance(value, (str, int, float)):
        return ""
    return str(value).strip()[:limit]


def _safe_http_url(value: object, *, allow_loopback: bool = False) -> str:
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
        if not (
            allow_loopback
            and address.is_loopback
            and lowered_host.strip("[]") in {"127.0.0.1", "::1"}
        ):
            return ""
    netloc = lowered_host
    if ":" in lowered_host and not lowered_host.startswith("["):
        netloc = f"[{lowered_host}]"
    if port is not None:
        netloc += f":{port}"
    return urlunparse((parsed.scheme.lower(), netloc, parsed.path or "", parsed.params, parsed.query, ""))[:1200]


def _valid_endpoint(value: object, *, allow_loopback: bool = False) -> str:
    endpoint = _safe_http_url(value, allow_loopback=allow_loopback)
    if not endpoint:
        return ""
    return endpoint


def _valid_tavily_endpoint(value: object) -> str:
    """Keep the operator key pinned to Tavily's official HTTPS Search API."""
    endpoint = _valid_endpoint(value)
    if not endpoint:
        return ""
    parsed = urlparse(endpoint)
    official = urlparse(DEFAULT_TAVILY_ENDPOINT)
    if (
        parsed.scheme != "https"
        or parsed.hostname != official.hostname
        or parsed.port is not None
        or parsed.path.rstrip("/") != official.path.rstrip("/")
        or parsed.params
        or parsed.query
    ):
        return ""
    return DEFAULT_TAVILY_ENDPOINT


def _evidence_from_item(item: object) -> SearchEvidence | None:
    if not isinstance(item, dict):
        return None
    url = _safe_http_url(item.get("url") or item.get("link") or item.get("href"))
    title = _clip(item.get("title") or item.get("name"), 240)
    snippet = _clip(item.get("snippet") or item.get("description") or item.get("summary") or item.get("content"), 1000)
    if not (title or snippet) or not url:
        return None
    # The URL hostname is the only authoritative source identity. A provider's
    # display/source field may be useful prose, but must not spoof another site.
    source = _clip(urlparse(url).hostname, 120)
    published_at = _clip(
        item.get("published_at")
        or item.get("publishedAt")
        or item.get("publishedDate")
        or item.get("date")
        or item.get("published_time"),
        80,
    )
    return SearchEvidence(title=title, url=url, snippet=snippet, source=source, published_at=published_at)


def _safe_publication_date(value: object) -> str:
    """Accept only parseable bounded dates; never retain arbitrary provider text."""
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
    # A publication date is a publisher-local calendar label. Converting an
    # offset timestamp to UTC can incorrectly move an article near midnight to
    # the preceding day and break freshness matching.
    return parsed_datetime.date().isoformat()


def _candidate_items(value: object, *, depth: int = 0) -> list[object]:
    if depth > 4:
        return []
    if isinstance(value, list):
        return list(value[:50])
    if not isinstance(value, dict):
        return []
    for key in ("results", "items", "data", "organic_results", "web_results"):
        nested = value.get(key)
        if isinstance(nested, list):
            return list(nested[:50])
        if isinstance(nested, dict):
            candidates = _candidate_items(nested, depth=depth + 1)
            if candidates:
                return candidates
    return [value]


def _evidence_from_markdown(text: str) -> list[SearchEvidence]:
    bounded = text[:_MAX_CONTENT_TEXT_CHARS]
    matches = list(_MARKDOWN_RESULT_RE.finditer(bounded))[:10]
    evidence: list[SearchEvidence] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(bounded)
        block = bounded[match.end():end]
        url_match = _MARKDOWN_URL_RE.search(block)
        if url_match is None:
            continue
        url = _safe_http_url(url_match.group(1).strip("<>()[]"))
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
            evidence.append(
                SearchEvidence(
                    title=title,
                    url=url,
                    snippet=snippet,
                    source=_clip(urlparse(url).hostname, 120),
                )
            )
    return evidence


def _contains_normal_markdown_result(text: str) -> bool:
    bounded = text[:_MAX_CONTENT_TEXT_CHARS]
    return bool(_MARKDOWN_RESULT_RE.search(bounded) and _MARKDOWN_URL_RE.search(bounded))


def _contains_normal_structured_result(value: object, *, depth: int = 0) -> bool:
    """Inspect only response shape; never copy or stringify provider values."""
    if depth > 4:
        return False
    if isinstance(value, list):
        return any(_contains_normal_structured_result(item, depth=depth + 1) for item in value[:50])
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
    if isinstance(data, (dict, list)) and _contains_normal_structured_result(data, depth=depth + 1):
        return True
    return any(
        _contains_normal_structured_result(nested, depth=depth + 1)
        for nested in tuple(value.values())[:50]
        if isinstance(nested, (dict, list))
    )


def _authentication_markers_from_text(text: str) -> frozenset[str]:
    bounded = text[:_MAX_CONTENT_TEXT_CHARS]
    if _contains_normal_markdown_result(bounded) or _NORMAL_RESULT_KEY_RE.search(bounded):
        return frozenset()
    return frozenset(
        label for label, pattern in _AUTH_LABEL_PATTERNS.items() if pattern.search(bounded)
    )


def _authentication_markers_from_structure(value: object, *, depth: int = 0) -> frozenset[str]:
    if depth > 4:
        return frozenset()
    markers: set[str] = set()
    if isinstance(value, list):
        for item in value[:50]:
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
    for key, nested in tuple(value.items())[:50]:
        normalized_key = re.sub(r"[^a-z0-9]+", "_", str(key).strip().lower()).strip("_")
        marker = aliases.get(normalized_key) or aliases.get(normalized_key.replace("_", ""))
        if marker:
            markers.add(marker)
        if isinstance(nested, (dict, list)):
            markers.update(_authentication_markers_from_structure(nested, depth=depth + 1))
    return frozenset(markers)


def _is_anysearch_authentication_required(result: object) -> bool:
    """Recognize the fixed AnySearch onboarding shape without retaining its values."""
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


def normalize_anysearch_response(payload: object, *, max_results: int) -> SearchResponse:
    if not isinstance(payload, dict):
        return SearchResponse(ok=False, error_type="invalid_response")
    if payload.get("error"):
        return SearchResponse(ok=False, error_type="rpc_error")
    result = payload.get("result")
    values: list[object] = []
    if isinstance(result, dict):
        if result.get("isError") is True:
            return SearchResponse(ok=False, error_type="tool_error")
        # Some anonymous AnySearch deployments now return account-onboarding
        # material instead of search evidence. Detect only the fixed multi-label
        # response shape, before JSON/Markdown parsing, and discard it wholesale.
        # Never register, persist, retry with, or expose any returned value.
        if _is_anysearch_authentication_required(result):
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
                    values.extend(_evidence_from_markdown(text))
        structured = result.get("structuredContent") or result.get("structured_content")
        if isinstance(structured, (dict, list)):
            values.append(structured)
        values.append(result)
    else:
        values.append(result)

    evidence: list[SearchEvidence] = []
    seen: set[str] = set()
    for value in values:
        items = [value] if isinstance(value, SearchEvidence) else _candidate_items(value)
        for item in items:
            normalized = item if isinstance(item, SearchEvidence) else _evidence_from_item(item)
            if normalized is None:
                continue
            key = normalized.url.casefold()
            if key in seen:
                continue
            seen.add(key)
            evidence.append(normalized)
            if len(evidence) >= max(1, min(50, int(max_results or 1))):
                return SearchResponse(ok=True, results=tuple(evidence))
    if not evidence:
        return SearchResponse(ok=False, error_type="empty_results")
    return SearchResponse(ok=True, results=tuple(evidence))


class AnySearchProvider:
    name = "anysearch"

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
        # Low-cardinality, process-local circuit state only. No provider-returned
        # credential or response text is retained. Suppress repeated anonymous
        # attempts after this route has explicitly required authentication.
        self._anonymous_authentication_required = False
        self._runtime_health = "unknown"

    @property
    def identity(self) -> tuple[str, str]:
        return (self.name, _valid_endpoint(self._route.endpoint).casefold())

    @property
    def runtime_health(self) -> str:
        return self._runtime_health

    @property
    def route_config(self) -> SearchProviderConfig:
        return self._route

    def _runtime_failure(self, error_type: str) -> SearchResponse:
        self._runtime_health = "unavailable"
        return SearchResponse(ok=False, error_type=error_type)

    def search(self, request: SearchRequest) -> SearchResponse:
        if not self._config.enabled:
            return SearchResponse(ok=False, error_type="disabled")
        if not self._route.enabled or self._route.name != self.name:
            return SearchResponse(ok=False, error_type="unsupported_provider")
        endpoint = _valid_endpoint(self._route.endpoint)
        if not endpoint:
            error_type = "missing_endpoint" if not str(self._route.endpoint or "").strip() else "invalid_endpoint"
            return SearchResponse(ok=False, error_type=error_type)
        query = sanitize_search_query(request.query)
        if not query:
            return SearchResponse(ok=False, error_type="empty_sanitized_query")
        clean_request = SearchRequest(
            query=query,
            max_results=min(self._config.candidate_results, max(1, int(request.max_results or 1))),
            category=normalize_search_category(request.category),
            timeout_seconds=request.timeout_seconds,
        )
        headers = {"Content-Type": "application/json"}
        api_key_env = str(self._route.api_key_env or "").strip()
        if api_key_env and not _ENV_NAME_RE.fullmatch(api_key_env):
            return SearchResponse(ok=False, error_type="invalid_api_key_env")
        api_key = os.getenv(api_key_env, "").strip() if api_key_env else ""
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
                    json=build_anysearch_request(clean_request),
                    timeout=timeout_seconds,
                    follow_redirects=False,
                )
            else:
                with httpx.Client(trust_env=False, transport=self._transport) as client:
                    response = client.post(
                        endpoint,
                        headers=headers,
                        json=build_anysearch_request(clean_request),
                        timeout=timeout_seconds,
                        follow_redirects=False,
                    )
        except httpx.TimeoutException:
            return self._runtime_failure("timeout")
        except httpx.HTTPError:
            return self._runtime_failure("http_error")
        except Exception:
            return self._runtime_failure("internal_error")
        if response.status_code < 200 or response.status_code >= 300:
            return self._runtime_failure("http_status")
        try:
            payload = response.json()
        except ValueError:
            return self._runtime_failure("invalid_json")
        normalized = normalize_anysearch_response(payload, max_results=clean_request.max_results)
        if not api_key and normalized.error_type == "authentication_required":
            self._anonymous_authentication_required = True
            self._runtime_health = "authentication_required"
        elif normalized.ok or normalized.error_type == "empty_results":
            self._runtime_health = "available"
        else:
            self._runtime_health = "unavailable"
        return normalized


def normalize_tavily_response(payload: object, *, max_results: int) -> SearchResponse:
    if not isinstance(payload, dict):
        return SearchResponse(ok=False, error_type="invalid_response")
    raw_results = payload.get("results")
    if not isinstance(raw_results, list):
        return SearchResponse(ok=False, error_type="invalid_response")
    evidence: list[SearchEvidence] = []
    seen: set[str] = set()
    shaped_item_seen = False
    for raw in raw_results[:_TAVILY_MAX_RESULTS]:
        if not isinstance(raw, dict):
            continue
        title_value = raw.get("title")
        url_value = raw.get("url")
        content_value = raw.get("content")
        if not isinstance(title_value, str) or not isinstance(url_value, str) or not isinstance(content_value, str):
            continue
        shaped_item_seen = True
        url = _safe_http_url(url_value)
        title = _clip(title_value, 240)
        snippet = _clip(content_value, 1000)
        if not url or not (title or snippet):
            continue
        key = url.casefold()
        if key in seen:
            continue
        seen.add(key)
        evidence.append(SearchEvidence(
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
        if len(evidence) >= max(1, min(_TAVILY_MAX_RESULTS, int(max_results or 1))):
            break
    if evidence:
        return SearchResponse(ok=True, results=tuple(evidence))
    if raw_results and not shaped_item_seen:
        return SearchResponse(ok=False, error_type="invalid_response")
    return SearchResponse(ok=False, error_type="empty_results")


class TavilyProvider:
    """Result-only Tavily Search adapter with fixed-cost request settings."""

    name = "tavily"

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
        return (self.name, _valid_tavily_endpoint(self._route.endpoint).casefold())

    @property
    def runtime_health(self) -> str:
        return self._runtime_health

    @property
    def route_config(self) -> SearchProviderConfig:
        return self._route

    def _runtime_failure(self, error_type: str) -> SearchResponse:
        self._runtime_health = (
            "authentication_required"
            if error_type in {"missing_api_key", "authentication_required"}
            else "unavailable"
        )
        return SearchResponse(ok=False, error_type=error_type)

    @staticmethod
    def _with_basic_credit_attempt(response: SearchResponse) -> SearchResponse:
        """Mark one locally dispatched Tavily basic request, not provider billing."""
        summary = response.stage_summary
        return replace(
            response,
            stage_summary=replace(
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
        endpoint = _valid_tavily_endpoint(self._route.endpoint)
        if not endpoint:
            error_type = "missing_endpoint" if not str(self._route.endpoint or "").strip() else "invalid_endpoint"
            return self._runtime_failure(error_type)
        query = sanitize_search_query(request.query)
        if not query:
            return SearchResponse(ok=False, error_type="empty_sanitized_query")
        api_key_env = str(self._route.api_key_env or "").strip()
        if api_key_env and not _ENV_NAME_RE.fullmatch(api_key_env):
            return self._runtime_failure("invalid_api_key_env")
        api_key = os.getenv(api_key_env, "").strip() if api_key_env else ""
        if not api_key:
            return self._runtime_failure("missing_api_key")
        clean_request = SearchRequest(
            query=query,
            max_results=min(
                _TAVILY_MAX_RESULTS,
                self._config.candidate_results,
                max(1, int(request.max_results or 1)),
            ),
            category=normalize_search_category(request.category),
            timeout_seconds=request.timeout_seconds,
        )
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
                    json=build_tavily_request(clean_request),
                    timeout=timeout_seconds,
                    follow_redirects=False,
                )
            else:
                with httpx.Client(trust_env=False, transport=self._transport) as client:
                    response = client.post(
                        endpoint,
                        headers=headers,
                        json=build_tavily_request(clean_request),
                        timeout=timeout_seconds,
                        follow_redirects=False,
                    )
        except httpx.TimeoutException:
            return self._with_basic_credit_attempt(self._runtime_failure("timeout"))
        except httpx.HTTPError:
            return self._with_basic_credit_attempt(self._runtime_failure("http_error"))
        except Exception:
            return self._with_basic_credit_attempt(self._runtime_failure("internal_error"))
        if response.status_code == 401:
            return self._with_basic_credit_attempt(
                self._runtime_failure("authentication_required")
            )
        if response.status_code == 429:
            return self._with_basic_credit_attempt(self._runtime_failure("rate_limited"))
        if response.status_code in {432, 433}:
            return self._with_basic_credit_attempt(self._runtime_failure("quota_exceeded"))
        if response.status_code < 200 or response.status_code >= 300:
            return self._with_basic_credit_attempt(self._runtime_failure("http_status"))
        try:
            payload = response.json()
        except ValueError:
            return self._with_basic_credit_attempt(self._runtime_failure("invalid_json"))
        normalized = normalize_tavily_response(payload, max_results=clean_request.max_results)
        if normalized.ok or normalized.error_type == "empty_results":
            self._runtime_health = "available"
        else:
            self._runtime_health = "unavailable"
        return self._with_basic_credit_attempt(normalized)


def normalize_searxng_response(payload: object, *, max_results: int) -> SearchResponse:
    if not isinstance(payload, dict):
        return SearchResponse(ok=False, error_type="invalid_response")
    raw_results = payload.get("results")
    if not isinstance(raw_results, list):
        return SearchResponse(ok=False, error_type="invalid_response")
    evidence: list[SearchEvidence] = []
    seen: set[str] = set()
    for raw in raw_results[:50]:
        item = _evidence_from_item(raw)
        if item is None:
            continue
        key = item.url.casefold()
        if key in seen:
            continue
        seen.add(key)
        evidence.append(item)
        if len(evidence) >= max(1, min(50, int(max_results or 1))):
            break
    if not evidence:
        return SearchResponse(ok=False, error_type="empty_results")
    return SearchResponse(ok=True, results=tuple(evidence))


class SearxngProvider:
    """SearXNG JSON API adapter for a separately configured public endpoint."""

    name = "searxng"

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
        return (
            self.name,
            _valid_endpoint(self._route.endpoint, allow_loopback=True).casefold(),
        )

    @property
    def runtime_health(self) -> str:
        return self._runtime_health

    @property
    def route_config(self) -> SearchProviderConfig:
        return self._route

    def _runtime_failure(self, error_type: str) -> SearchResponse:
        self._runtime_health = "unavailable"
        return SearchResponse(ok=False, error_type=error_type)

    def search(self, request: SearchRequest) -> SearchResponse:
        if not self._config.enabled:
            return SearchResponse(ok=False, error_type="disabled")
        if not self._route.enabled or self._route.name != self.name:
            return SearchResponse(ok=False, error_type="unsupported_provider")
        endpoint = _valid_endpoint(self._route.endpoint, allow_loopback=True)
        if not endpoint:
            error_type = "missing_endpoint" if not str(self._route.endpoint or "").strip() else "invalid_endpoint"
            return SearchResponse(ok=False, error_type=error_type)
        query = sanitize_search_query(request.query)
        if not query:
            return SearchResponse(ok=False, error_type="empty_sanitized_query")
        clean_request = SearchRequest(
            query=query,
            max_results=min(self._config.candidate_results, max(1, int(request.max_results or 1))),
            category=normalize_search_category(request.category),
            timeout_seconds=request.timeout_seconds,
        )
        api_key_env = str(self._route.api_key_env or "").strip()
        if api_key_env and not _ENV_NAME_RE.fullmatch(api_key_env):
            return SearchResponse(ok=False, error_type="invalid_api_key_env")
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
        params = {
            "q": clean_request.query,
            "format": "json",
        }
        try:
            if self._client is not None:
                response = self._client.get(
                    endpoint,
                    headers=headers,
                    params=params,
                    timeout=timeout_seconds,
                    follow_redirects=False,
                )
            else:
                with httpx.Client(trust_env=False, transport=self._transport) as client:
                    response = client.get(
                        endpoint,
                        headers=headers,
                        params=params,
                        timeout=timeout_seconds,
                        follow_redirects=False,
                    )
        except httpx.TimeoutException:
            return self._runtime_failure("timeout")
        except httpx.HTTPError:
            return self._runtime_failure("http_error")
        except Exception:
            return self._runtime_failure("internal_error")
        if response.status_code < 200 or response.status_code >= 300:
            return self._runtime_failure("http_status")
        try:
            payload = response.json()
        except ValueError:
            return self._runtime_failure("invalid_json")
        normalized = normalize_searxng_response(payload, max_results=clean_request.max_results)
        if normalized.ok or normalized.error_type == "empty_results":
            self._runtime_health = "available"
        else:
            self._runtime_health = "unavailable"
        return normalized


def build_search_provider(config: SearchConfig) -> SearchProvider:
    """Build bridge-owned primary/assist/fallback search routing."""
    def build(route: SearchProviderConfig | None) -> SearchProvider | None:
        if route is None or not route.enabled:
            return None
        if route.name == AnySearchProvider.name:
            return AnySearchProvider(config, route=route)
        if route.name == TavilyProvider.name:
            return TavilyProvider(config, route=route)
        if route.name == SearxngProvider.name:
            return SearxngProvider(config, route=route)
        return None

    return TieredSearchProvider(
        build(config.primary),
        build(config.assist),
        build(config.fallback),
        assist_max_results=config.assist_candidate_results,
    )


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
    supported = route.name in {AnySearchProvider.name, SearxngProvider.name, TavilyProvider.name}
    env_name_valid = not route.api_key_env or bool(_ENV_NAME_RE.fullmatch(route.api_key_env))
    endpoint = (
        _valid_tavily_endpoint(route.endpoint)
        if route.name == TavilyProvider.name
        else _valid_endpoint(
            route.endpoint,
            allow_loopback=route.name == SearxngProvider.name,
        )
    )
    requires_api_key = route.name == TavilyProvider.name
    configured = bool(
        route.enabled
        and supported
        and endpoint
        and env_name_valid
        and (not requires_api_key or route.api_key_env)
    )
    if configured and (is_secondary or role in {"assist", "fallback"}):
        earlier_routes = (config.primary,) if role != "fallback" else (config.primary, config.assist)
        route_identity = (route.name, endpoint.casefold())
        for earlier in earlier_routes:
            if earlier is None:
                continue
            earlier_endpoint = (
                _valid_tavily_endpoint(earlier.endpoint)
                if earlier.name == TavilyProvider.name
                else _valid_endpoint(
                    earlier.endpoint,
                    allow_loopback=earlier.name == SearxngProvider.name,
                )
            )
            if earlier_endpoint and route_identity == (earlier.name, earlier_endpoint.casefold()):
                configured = False
                break
    health = "unknown"
    # A duplicate or otherwise invalid role is not an active route. Do not let
    # dataclass equality make it inherit the health of an earlier role that was
    # actually built and called.
    if configured:
        health_for_route = getattr(provider, "runtime_health_for_route", None)
        if callable(health_for_route):
            candidate = health_for_route(route)
            if candidate in {"unknown", "available", "unavailable", "authentication_required"}:
                health = candidate
        elif getattr(provider, "route_config", None) == route:
            candidate = str(getattr(provider, "runtime_health", "unknown") or "unknown")
            if candidate in {"unknown", "available", "unavailable", "authentication_required"}:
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
        identities.add((
            route.name,
            (
                _valid_tavily_endpoint(route.endpoint)
                if route.name == TavilyProvider.name
                else _valid_endpoint(
                    route.endpoint,
                    allow_loopback=route.name == SearxngProvider.name,
                )
            ).casefold(),
        ))
    return len(identities)
