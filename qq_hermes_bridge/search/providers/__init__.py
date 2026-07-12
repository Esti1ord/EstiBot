"""Provider contracts for Search Runtime v2."""

from .base import SearchProvider
from .tavily import TavilyProvider

__all__ = ("SearchProvider", "TavilyProvider")
