"""Direct HTTP search providers owned by the QQ bridge."""
from __future__ import annotations

import ipaddress
import json
import math
import os
import re
import socket
from typing import Any
from urllib.parse import urlparse, urlunparse

import httpx

from .search_config import SearchConfig
from .search_service import (
    SearchEvidence,
    SearchRequest,
    SearchResponse,
    normalize_search_category,
    sanitize_search_query,
)


_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_MARKDOWN_RESULT_RE = re.compile(r"(?m)^###\s+\d+[.)]\s+(.+?)\s*$")
_MARKDOWN_URL_RE = re.compile(r"(?im)^\s*-\s*\*\*URL\*\*\s*:\s*(\S+)\s*$")
_MAX_CONTENT_ITEMS = 8
_MAX_CONTENT_TEXT_CHARS = 64_000


def build_anysearch_request(request: SearchRequest) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "search",
            "arguments": {
                "query": request.query,
                "max_results": max(1, min(10, int(request.max_results or 1))),
            },
        },
    }


def _clip(value: object, limit: int) -> str:
    if not isinstance(value, (str, int, float)):
        return ""
    return str(value).strip()[:limit]


def _safe_http_url(value: object) -> str:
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
    return urlunparse((parsed.scheme.lower(), netloc, parsed.path or "", parsed.params, parsed.query, ""))[:1200]


def _valid_endpoint(value: object) -> str:
    endpoint = _safe_http_url(value)
    if not endpoint:
        return ""
    return endpoint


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
    published_at = _clip(item.get("published_at") or item.get("publishedAt") or item.get("date") or item.get("published_time"), 80)
    return SearchEvidence(title=title, url=url, snippet=snippet, source=source, published_at=published_at)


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
            if len(evidence) >= max(1, min(10, int(max_results or 1))):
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
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._config = config
        self._transport = transport
        self._client = client

    def search(self, request: SearchRequest) -> SearchResponse:
        if not self._config.enabled:
            return SearchResponse(ok=False, error_type="disabled")
        if self._config.provider != self.name:
            return SearchResponse(ok=False, error_type="unsupported_provider")
        endpoint = _valid_endpoint(self._config.endpoint)
        if not endpoint:
            error_type = "missing_endpoint" if not str(self._config.endpoint or "").strip() else "invalid_endpoint"
            return SearchResponse(ok=False, error_type=error_type)
        query = sanitize_search_query(request.query)
        if not query:
            return SearchResponse(ok=False, error_type="empty_sanitized_query")
        clean_request = SearchRequest(
            query=query,
            max_results=min(self._config.max_results, max(1, int(request.max_results or 1))),
            category=normalize_search_category(request.category),
            timeout_seconds=request.timeout_seconds,
        )
        headers = {"Content-Type": "application/json"}
        api_key_env = str(self._config.api_key_env or "").strip()
        if api_key_env and not _ENV_NAME_RE.fullmatch(api_key_env):
            return SearchResponse(ok=False, error_type="invalid_api_key_env")
        api_key = os.getenv(api_key_env, "").strip() if api_key_env else ""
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
                response = self._client.post(endpoint, headers=headers, json=build_anysearch_request(clean_request), timeout=timeout_seconds)
            else:
                with httpx.Client(trust_env=False, transport=self._transport) as client:
                    response = client.post(endpoint, headers=headers, json=build_anysearch_request(clean_request), timeout=timeout_seconds)
        except httpx.TimeoutException:
            return SearchResponse(ok=False, error_type="timeout")
        except httpx.HTTPError:
            return SearchResponse(ok=False, error_type="http_error")
        except Exception:
            return SearchResponse(ok=False, error_type="internal_error")
        if response.status_code < 200 or response.status_code >= 300:
            return SearchResponse(ok=False, error_type="http_status")
        try:
            payload = response.json()
        except ValueError:
            return SearchResponse(ok=False, error_type="invalid_json")
        return normalize_anysearch_response(payload, max_results=clean_request.max_results)
