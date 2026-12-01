"""Provider-neutral synchronous boundary for Search Runtime v2."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..contracts import SearchRequest, SearchResponse


@runtime_checkable
class SearchProvider(Protocol):
    """A transport adapter that performs one bounded synchronous request."""

    name: str

    def search(self, request: SearchRequest) -> SearchResponse: ...
