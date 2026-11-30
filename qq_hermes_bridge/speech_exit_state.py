"""Transient group withdrawal: only group hashes and timestamps, no chat data."""
from __future__ import annotations

import math


class State:
    """Owned by the runtime event loop; a restart creates an empty owner."""

    def __init__(self) -> None:
        self._until: dict[str, float] = {}
        # A newer real @ must also invalidate an older in-flight decision.
        self._cleared_at: dict[str, float] = {}

    def set(self, group_hash: str, minutes: int, *, now: float,
            since: float | None = None) -> float | None:
        if type(minutes) is not int or not 1 <= minutes <= 60:
            raise ValueError('speech_opt_out:minutes')
        self._expire(now)
        if since is not None and self._cleared_at.get(group_hash, float('-inf')) >= since:
            return None
        until = now + minutes * 60
        self._until[group_hash] = until
        return until

    def active(self, group_hash: str, *, now: float, own_until: float | None = None) -> bool:
        self._expire(now)
        until = self._until.get(group_hash)
        return until is not None and until != own_until

    def remaining_minutes(self, group_hash: str, *, now: float) -> int:
        until = self._until.get(group_hash)
        return max(1, math.ceil((until - now) / 60)) if until is not None and until > now else 0

    def clear(self, group_hash: str, *, now: float | None = None) -> None:
        self._until.pop(group_hash, None)
        if now is not None:
            self._cleared_at[group_hash] = now

    def _expire(self, now: float) -> None:
        self._until = {key: until for key, until in self._until.items() if until > now}
