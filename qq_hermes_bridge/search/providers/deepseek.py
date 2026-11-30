"""Official DeepSeek standalone Search API, used only as the last search route."""
from __future__ import annotations

import os
from dataclasses import replace

import httpx

from ...page_fetch import bounded_search_response

from ...search_config import DEFAULT_DEEPSEEK_SEARCH_ENDPOINT, SearchConfig, SearchProviderConfig
from .. import policy
from ..contracts import SearchRequest, SearchResponse
from . import tavily


api_key_env_valid = tavily.api_key_env_valid


def valid_endpoint(value: object) -> str:
    return DEFAULT_DEEPSEEK_SEARCH_ENDPOINT if value == DEFAULT_DEEPSEEK_SEARCH_ENDPOINT else ""


def route_identity(route: SearchProviderConfig) -> tuple[str, str]:
    return ("deepseek", valid_endpoint(route.endpoint))


def normalize_response(payload: object, *, max_results: int) -> SearchResponse:
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        return SearchResponse(False, error_type="invalid_response")
    if payload["results"] and not any(isinstance(item, dict) for item in payload["results"]):
        return SearchResponse(False, error_type="invalid_response")
    # Reuse public-URL validation, date normalization, deduplication and bounds.
    return tavily.normalize_response({"results": [
        {"title": item.get("title"), "url": item.get("url"),
         "content": item.get("summary") or item.get("snippet"),
         "published_at": item.get("date")}
        for item in payload["results"] if isinstance(item, dict)
    ]}, max_results=max_results)


class DeepSeekProvider:
    name = "deepseek"

    def __init__(self, config: SearchConfig, *, route: SearchProviderConfig,
                 transport: httpx.BaseTransport | None = None) -> None:
        self._config = config
        self._route = route
        self._transport = transport
        self._runtime_health = "unknown"

    @property
    def runtime_health(self) -> str:
        return self._runtime_health

    def normalize_request(self, request: SearchRequest) -> SearchRequest:
        query = (policy.normalize_model_query(request.query)
                 if request.query_variant_id == "native_model" else tavily.sanitize_query(request.query))
        return replace(request, query=query, max_results=min(20, request.max_results))

    def _failure(self, error: str) -> SearchResponse:
        self._runtime_health = ("authentication_required" if error in {
            "missing_api_key", "authentication_required"} else "unavailable")
        return SearchResponse(False, error_type=error)

    def search(self, request: SearchRequest) -> SearchResponse:
        if not self._config.enabled or not self._route.enabled:
            return SearchResponse(False, error_type="disabled")
        if self._route.name != self.name or not valid_endpoint(self._route.endpoint):
            return self._failure("invalid_endpoint")
        if not api_key_env_valid(self._route.api_key_env):
            return self._failure("invalid_api_key_env")
        key = os.getenv(self._route.api_key_env, "").strip()
        if not key:
            return self._failure("missing_api_key")
        request = self.normalize_request(request)
        if not request.query:
            return SearchResponse(False, error_type="empty_sanitized_query")
        # Do not silently remove search terms/operators to satisfy the API limit.
        if len(request.query) > 128:
            return SearchResponse(False, error_type="query_too_long")
        timeout = min(self._config.timeout_seconds,
                      request.timeout_seconds if request.timeout_seconds is not None else self._config.timeout_seconds)
        try:
            response = bounded_search_response(
                "POST",
                self._route.endpoint,
                transport=self._transport,
                headers={"Authorization": f"Bearer {key}"},
                json={"query": request.query, "count": request.max_results, "need_content": False},
                timeout=timeout, follow_redirects=False,
            )
        except httpx.TimeoutException:
            return self._failure("timeout")
        except httpx.HTTPError:
            return self._failure("http_error")
        if response.status_code != 200:
            error = {401: "authentication_required", 402: "quota_exceeded",
                     429: "rate_limited", 408: "timeout", 504: "timeout"}.get(response.status_code, "http_status")
            return self._failure(error)
        try:
            result = normalize_response(response.json(), max_results=request.max_results)
        except ValueError:
            return self._failure("invalid_json")
        self._runtime_health = "available" if result.ok or result.error_type == "empty_results" else "unavailable"
        return result
