"""Configuration and content-safe runtime state for background facts."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping


ENV_KEYS = (
    "BACKGROUND_FACT_LEARNING_ENABLED",
    "BACKGROUND_FACT_RETRIEVAL_SHADOW_ENABLED",
    "BACKGROUND_FACT_PROMPT_ENABLED",
    "BACKGROUND_FACT_ALLOWED_GROUP_IDS",
    "BACKGROUND_FACT_ALL_GROUPS",
    "BACKGROUND_FACT_MAX_CANDIDATE_CHARS",
    "BACKGROUND_FACT_MAX_PENDING_GLOBAL",
    "BACKGROUND_FACT_MAX_PENDING_PER_GROUP",
    "BACKGROUND_FACT_BATCH_WINDOW_MS",
    "BACKGROUND_FACT_EXTRACTION_TIMEOUT_SECONDS",
    "BACKGROUND_FACT_RETRIEVAL_MAX_FACTS",
    "BACKGROUND_FACT_RETRIEVAL_MAX_CHARS",
    "BACKGROUND_FACT_SHUTDOWN_TIMEOUT_SECONDS",
)


def _bool(value: object, default: bool = False) -> bool:
    if type(value) is not str:
        return default
    normalized = value.strip().casefold()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    return default


def _int(value: object, default: int, minimum: int, maximum: int) -> int:
    if type(value) is not str:
        return default
    try:
        parsed = int(value.strip())
    except (TypeError, ValueError, OverflowError):
        return default
    return max(minimum, min(maximum, parsed))


def _float(value: object, default: float, minimum: float, maximum: float) -> float:
    if type(value) is not str:
        return default
    try:
        parsed = float(value.strip())
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(parsed):
        return default
    return max(minimum, min(maximum, parsed))


def _group_ids(value: object) -> frozenset[int]:
    if type(value) is not str:
        return frozenset()
    result: set[int] = set()
    for item in value.split(","):
        token = item.strip()
        if not token or not token.isascii() or not token.isdigit() or len(token) > 32:
            continue
        parsed = int(token)
        if 0 < parsed < 10**32:
            result.add(parsed)
    return frozenset(result)


@dataclass(frozen=True, slots=True)
class BackgroundFactRuntimeSettings:
    learning_enabled: bool
    retrieval_shadow_enabled: bool
    prompt_enabled: bool
    allowed_group_ids: frozenset[int]
    max_candidate_chars: int
    max_pending_global: int
    max_pending_per_group: int
    batch_window_seconds: float
    extraction_timeout_seconds: float
    retrieval_max_facts: int
    retrieval_max_chars: int
    shutdown_timeout_seconds: float

    all_groups: bool = True

    def permits(self, group_id: object) -> bool:
        return type(group_id) is int and 0 < group_id < 10**32

    def learning_active(self, group_id: object) -> bool:
        return type(group_id) is int and self.learning_enabled and self.permits(group_id)

    def retrieval_shadow_active(self, group_id: object) -> bool:
        return type(group_id) is int and self.retrieval_shadow_enabled and self.permits(group_id)

    def prompt_active(self, group_id: object) -> bool:
        return type(group_id) is int and self.prompt_enabled and self.permits(group_id)

    def safe_summary(self) -> dict[str, object]:
        return {
            "all_groups": True,
            "learning_enabled": self.learning_enabled,
            "retrieval_shadow_enabled": self.retrieval_shadow_enabled,
            "prompt_enabled": self.prompt_enabled,
            "allowlist_count": 0,
            "max_candidate_chars": self.max_candidate_chars,
            "max_pending_global": self.max_pending_global,
            "max_pending_per_group": self.max_pending_per_group,
            "retrieval_max_facts": self.retrieval_max_facts,
            "retrieval_max_chars": self.retrieval_max_chars,
        }


def load_background_fact_settings(
    values: Mapping[str, str],
    *,
    allowed_group_ids: set[int] | frozenset[int],
) -> BackgroundFactRuntimeSettings:
    # Legacy group lists are ignored; all valid groups share global switches.
    return BackgroundFactRuntimeSettings(
        learning_enabled=_bool(values.get("BACKGROUND_FACT_LEARNING_ENABLED", "false")),
        retrieval_shadow_enabled=_bool(values.get("BACKGROUND_FACT_RETRIEVAL_SHADOW_ENABLED", "false")),
        prompt_enabled=_bool(values.get("BACKGROUND_FACT_PROMPT_ENABLED", "false")),
        allowed_group_ids=frozenset(),
        all_groups=True,
        max_candidate_chars=_int(values.get("BACKGROUND_FACT_MAX_CANDIDATE_CHARS", "1200"), 1200, 32, 4000),
        max_pending_global=_int(values.get("BACKGROUND_FACT_MAX_PENDING_GLOBAL", "64"), 64, 1, 1024),
        max_pending_per_group=_int(values.get("BACKGROUND_FACT_MAX_PENDING_PER_GROUP", "16"), 16, 1, 128),
        batch_window_seconds=_float(values.get("BACKGROUND_FACT_BATCH_WINDOW_MS", "150"), 150.0, 0.0, 5000.0) / 1000.0,
        extraction_timeout_seconds=_float(values.get("BACKGROUND_FACT_EXTRACTION_TIMEOUT_SECONDS", "15"), 15.0, 0.25, 120.0),
        retrieval_max_facts=_int(values.get("BACKGROUND_FACT_RETRIEVAL_MAX_FACTS", "8"), 8, 1, 16),
        retrieval_max_chars=_int(values.get("BACKGROUND_FACT_RETRIEVAL_MAX_CHARS", "1200"), 1200, 100, 4000),
        shutdown_timeout_seconds=_float(values.get("BACKGROUND_FACT_SHUTDOWN_TIMEOUT_SECONDS", "5"), 5.0, 0.0, 30.0),
    )
