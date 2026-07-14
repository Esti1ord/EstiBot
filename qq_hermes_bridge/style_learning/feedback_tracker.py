"""Bounded in-memory pending feedback and bot-origin echo tracking."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
import math
import threading
import time
from typing import Callable

from .feedback_contracts import FeedbackPolicy, PendingInteraction, StyleApplicationTrace


def _is_opaque(value: object) -> bool:
    return (
        type(value) is str
        and len(value) in {16, 24, 32, 40, 48, 56, 64}
        and all(char in "0123456789abcdef" for char in value)
    )


@dataclass(slots=True, repr=False)
class _BotOriginEntry:
    group_key: str = field(repr=False)
    token_key: str = field(repr=False)
    emitted_at: float = field(repr=False)
    speakers: set[str] = field(default_factory=set, repr=False)


class _ClockedBoundedState:
    def __init__(self, monotonic: Callable[[], float]) -> None:
        if not callable(monotonic):
            raise TypeError("monotonic clock must be callable")
        self._monotonic = monotonic
        self._last_clock: float | None = None
        self._reading_clock = False
        self._invalid_clock_count = 0

    def _clock(self, supplied: object | None = None) -> float | None:
        try:
            if supplied is None:
                if self._reading_clock:
                    raise RuntimeError("recursive clock")
                self._reading_clock = True
                try:
                    raw = self._monotonic()
                finally:
                    self._reading_clock = False
            else:
                raw = supplied
            if type(raw) not in {int, float} or not math.isfinite(float(raw)) or float(raw) < 0:
                raise ValueError("invalid clock")
            current = float(raw)
            if self._last_clock is not None and current < self._last_clock:
                raise ValueError("decreasing clock")
            self._last_clock = current
            return current
        except BaseException:
            self._reading_clock = False
            self._invalid_clock_count = min(2**31 - 1, self._invalid_clock_count + 1)
            self._clear_on_clock_failure()
            return None

    def _clear_on_clock_failure(self) -> None:
        raise NotImplementedError

    def __copy__(self) -> None:
        raise TypeError("bounded feedback state cannot be copied")

    def __deepcopy__(self, _memo: object) -> None:
        raise TypeError("bounded feedback state cannot be copied")

    def __reduce__(self) -> None:
        raise TypeError("bounded feedback state cannot be pickled")


class PendingFeedbackTracker(_ClockedBoundedState):
    """LRU pending interactions containing no message or generated reply."""

    def __init__(
        self,
        policy: FeedbackPolicy | None = None,
        *,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(monotonic)
        self._policy = policy if type(policy) is FeedbackPolicy else FeedbackPolicy()
        self._items: OrderedDict[tuple[str, str], PendingInteraction] = OrderedDict()
        self._lock = threading.RLock()
        self._expired_count = 0
        self._capacity_drop_count = 0

    def __repr__(self) -> str:
        with self._lock:
            return f"PendingFeedbackTracker(pending_count={len(self._items)}, max_pending={self._policy.max_pending})"

    def _clear_on_clock_failure(self) -> None:
        self._items.clear()

    def _expire(self, now: float) -> None:
        expired = [
            key for key, item in self._items.items()
            if now - item.created_at >= self._policy.pending_ttl_seconds
        ]
        for key in expired:
            self._items.pop(key, None)
            self._expired_count = min(2**31 - 1, self._expired_count + 1)

    def add(self, interaction: PendingInteraction, *, now: object | None = None) -> bool:
        if type(interaction) is not PendingInteraction:
            return False
        interaction = _copy_pending(interaction)
        if interaction is None:
            return False
        with self._lock:
            current = self._clock(now)
            if current is None:
                return False
            self._expire(current)
            if interaction.created_at > current:
                return False
            key = (interaction.group_key, interaction.reply_key)
            self._items[key] = interaction
            self._items.move_to_end(key)
            while len(self._items) > self._policy.max_pending:
                self._items.popitem(last=False)
                self._capacity_drop_count = min(2**31 - 1, self._capacity_drop_count + 1)
            return True

    def match(
        self,
        *,
        group_key: object,
        speaker_key: object = "",
        reply_key: object = "",
        consume: bool = False,
        now: object | None = None,
    ) -> PendingInteraction | None:
        if type(group_key) is not str or type(speaker_key) is not str or type(reply_key) is not str or type(consume) is not bool:
            return None
        with self._lock:
            current = self._clock(now)
            if current is None:
                return None
            self._expire(current)
            selected: PendingInteraction | None = None
            if reply_key:
                candidate = self._items.get((group_key, reply_key))
                if candidate is not None:
                    selected = candidate
            else:
                for candidate in reversed(self._items.values()):
                    if candidate.group_key != group_key:
                        continue
                    if speaker_key and candidate.trace.user_key != speaker_key:
                        continue
                    selected = candidate
                    break
            if selected is None:
                return None
            if consume:
                self._items.pop((selected.group_key, selected.reply_key), None)
            else:
                self._items.move_to_end((selected.group_key, selected.reply_key))
            return _copy_pending(selected)

    def reset_group(self, group_key: object) -> int:
        if type(group_key) is not str:
            return 0
        with self._lock:
            keys = [key for key, item in self._items.items() if item.group_key == group_key]
            for key in keys:
                self._items.pop(key, None)
            return len(keys)

    def diagnostics(self, *, now: object | None = None) -> dict[str, int | bool]:
        with self._lock:
            current = self._clock(now)
            if current is not None:
                self._expire(current)
            return {
                "healthy": current is not None,
                "pending_count": len(self._items),
                "expired_count": self._expired_count,
                "capacity_drop_count": self._capacity_drop_count,
                "invalid_clock_count": self._invalid_clock_count,
            }


class BotOriginLedger(_ClockedBoundedState):
    """Ephemeral approved-token echo ledger; it never receives raw phrases."""

    def __init__(
        self,
        policy: FeedbackPolicy | None = None,
        *,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(monotonic)
        self._policy = policy if type(policy) is FeedbackPolicy else FeedbackPolicy()
        self._entries: OrderedDict[tuple[str, str], _BotOriginEntry] = OrderedDict()
        self._lock = threading.RLock()
        self._held_count = 0
        self._adopted_count = 0
        self._expired_count = 0
        self._capacity_drop_count = 0

    def __repr__(self) -> str:
        with self._lock:
            return f"BotOriginLedger(entry_count={len(self._entries)}, max_entries={self._policy.max_bot_origin_entries})"

    def _clear_on_clock_failure(self) -> None:
        self._entries.clear()

    def _expire(self, now: float) -> None:
        expired = [
            key for key, item in self._entries.items()
            if now - item.emitted_at >= self._policy.echo_adoption_ttl_seconds
        ]
        for key in expired:
            self._entries.pop(key, None)
            self._expired_count = min(2**31 - 1, self._expired_count + 1)

    def mark_bot_origin(self, group_key: object, token_keys: object, *, now: object | None = None) -> int:
        if not _is_opaque(group_key) or type(token_keys) is not tuple or len(token_keys) > 8:
            return 0
        if any(not _is_opaque(token) for token in token_keys):
            return 0
        with self._lock:
            current = self._clock(now)
            if current is None:
                return 0
            self._expire(current)
            stored = 0
            for token_key in token_keys:
                key = (group_key, token_key)
                self._entries[key] = _BotOriginEntry(group_key, token_key, current)
                self._entries.move_to_end(key)
                stored += 1
            while len(self._entries) > self._policy.max_bot_origin_entries:
                self._entries.popitem(last=False)
                self._capacity_drop_count = min(2**31 - 1, self._capacity_drop_count + 1)
            return stored

    def observe_human(
        self,
        group_key: object,
        speaker_key: object,
        token_key: object,
        *,
        now: object | None = None,
    ) -> str:
        if any(not _is_opaque(value) for value in (group_key, speaker_key, token_key)):
            return "untracked"
        with self._lock:
            current = self._clock(now)
            if current is None:
                return "error"
            self._expire(current)
            entry = self._entries.get((group_key, token_key))
            if entry is None:
                return "untracked"
            self._entries.move_to_end((group_key, token_key))
            age = current - entry.emitted_at
            if age < self._policy.bot_origin_window_seconds:
                self._held_count = min(2**31 - 1, self._held_count + 1)
                return "held"
            entry.speakers.add(speaker_key)
            if len(entry.speakers) >= self._policy.echo_min_distinct_speakers:
                self._adopted_count = min(2**31 - 1, self._adopted_count + 1)
                return "adopted"
            self._held_count = min(2**31 - 1, self._held_count + 1)
            return "held"

    def reset_group(self, group_key: object) -> int:
        if not _is_opaque(group_key):
            return 0
        with self._lock:
            keys = [key for key, item in self._entries.items() if item.group_key == group_key]
            for key in keys:
                self._entries.pop(key, None)
            return len(keys)

    def diagnostics(self, *, now: object | None = None) -> dict[str, int | bool]:
        with self._lock:
            current = self._clock(now)
            if current is not None:
                self._expire(current)
            return {
                "healthy": current is not None,
                "entry_count": len(self._entries),
                "held_count": self._held_count,
                "adopted_count": self._adopted_count,
                "expired_count": self._expired_count,
                "capacity_drop_count": self._capacity_drop_count,
                "invalid_clock_count": self._invalid_clock_count,
            }


def _copy_pending(value: object) -> PendingInteraction | None:
    if type(value) is not PendingInteraction or type(value.trace) is not StyleApplicationTrace:
        return None
    try:
        trace = StyleApplicationTrace(
            group_features=value.trace.group_features,
            user_preferences=value.trace.user_preferences,
            session_bands=value.trace.session_bands,
            guard_reason=value.trace.guard_reason,
            guard_action=value.trace.guard_action,
            route=value.trace.route,
            user_key=value.trace.user_key,
        )
        return PendingInteraction(
            group_key=value.group_key,
            reply_key=value.reply_key,
            trace=trace,
            created_at=value.created_at,
        )
    except (AttributeError, TypeError, ValueError):
        return None
