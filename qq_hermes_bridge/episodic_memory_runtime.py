"""Configuration and content-safe effective state for episodic memory."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


ENV_KEYS = (
    "EPISODIC_MEMORY_LEARNING_ENABLED",
    "EPISODIC_MEMORY_RECONCILIATION_ENABLED",
    "EPISODIC_MEMORY_PROJECTION_ENABLED",
    "EPISODIC_MEMORY_OUTCOME_PROJECTOR_ENABLED",
    "EPISODIC_MEMORY_RETRIEVAL_SHADOW_ENABLED",
    "EPISODIC_MEMORY_PROMPT_ENABLED",
    "EPISODIC_MEMORY_ALLOWED_GROUP_IDS",
    "EPISODIC_MEMORY_ALL_GROUPS",
    "EPISODIC_MEMORY_MODEL_RECALL_ENABLED",
    "EPISODIC_MEMORY_MAX_CANDIDATE_CHARS",
    "EPISODIC_MEMORY_MAX_PENDING_GLOBAL",
    "EPISODIC_MEMORY_MAX_PENDING_PER_GROUP",
    "EPISODIC_MEMORY_MAX_BATCH_TURNS",
    "EPISODIC_MEMORY_MAX_BATCH_CHARS",
    "EPISODIC_MEMORY_BATCH_WINDOW_MS",
    "EPISODIC_MEMORY_SHUTDOWN_TIMEOUT_SECONDS",
    "EPISODIC_MEMORY_PROJECTION_TIMEOUT_SECONDS",
    "EPISODIC_MEMORY_PROJECTION_MAX_PENDING_GLOBAL",
    "EPISODIC_MEMORY_PROJECTION_MAX_PENDING_PER_GROUP",
    "EPISODIC_MEMORY_PROJECTION_MAX_CANDIDATES_PER_SCAN",
    "EPISODIC_MEMORY_PROJECTION_MAX_PER_SCAN",
    "EPISODIC_MEMORY_PROJECTION_MAX_SOURCE_TURNS",
    "EPISODIC_MEMORY_PROJECTION_MAX_SOURCE_CHARS",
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
    if parsed != parsed or parsed in {float("inf"), float("-inf")}:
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
class EpisodicMemoryRuntimeSettings:
    learning_enabled: bool
    reconciliation_enabled: bool
    projection_enabled: bool
    outcome_projector_enabled: bool
    retrieval_shadow_enabled: bool
    prompt_enabled: bool
    allowed_group_ids: frozenset[int]
    max_candidate_chars: int
    max_pending_global: int
    max_pending_per_group: int
    max_batch_turns: int
    max_batch_chars: int
    batch_window_seconds: float
    shutdown_timeout_seconds: float
    projection_timeout_seconds: float
    projection_max_pending_global: int
    projection_max_pending_per_group: int
    projection_max_candidates_per_scan: int
    projection_max_per_scan: int
    projection_max_source_turns: int
    projection_max_source_chars: int

    all_groups: bool = True
    model_recall_enabled: bool = False

    def permits(self, group_id: object) -> bool:
        return type(group_id) is int and 0 < group_id < 10**32

    def learning_active(self, group_id: object) -> bool:
        return (
            type(group_id) is int
            and self.learning_enabled
            and self.permits(group_id)
        )

    def projection_active(self, group_id: object) -> bool:
        return (
            type(group_id) is int
            and self.projection_enabled
            and self.permits(group_id)
        )

    def reconciliation_active(self, group_id: object) -> bool:
        return (
            type(group_id) is int
            and self.reconciliation_enabled
            and self.permits(group_id)
        )

    def safe_summary(self) -> dict[str, object]:
        return {
            "all_groups": True,
            "model_recall_enabled": self.model_recall_enabled,
            "learning_enabled": self.learning_enabled,
            "reconciliation_enabled": self.reconciliation_enabled,
            "projection_enabled": self.projection_enabled,
            "outcome_projector_enabled": self.outcome_projector_enabled,
            "retrieval_shadow_enabled": self.retrieval_shadow_enabled,
            "prompt_enabled": self.prompt_enabled,
            "allowlist_count": 0,
            "max_candidate_chars": self.max_candidate_chars,
            "max_pending_global": self.max_pending_global,
            "max_pending_per_group": self.max_pending_per_group,
            "max_batch_turns": self.max_batch_turns,
            "max_batch_chars": self.max_batch_chars,
            "projection_max_pending_global": self.projection_max_pending_global,
            "projection_max_pending_per_group": self.projection_max_pending_per_group,
            "projection_max_candidates_per_scan": self.projection_max_candidates_per_scan,
            "projection_max_per_scan": self.projection_max_per_scan,
            "projection_max_source_turns": self.projection_max_source_turns,
            "projection_max_source_chars": self.projection_max_source_chars,
        }


def load_episodic_memory_settings(
    values: Mapping[str, str],
    *,
    allowed_group_ids: set[int] | frozenset[int],
) -> EpisodicMemoryRuntimeSettings:
    # Legacy group lists are ignored; all valid groups share global switches.
    return EpisodicMemoryRuntimeSettings(
        learning_enabled=_bool(
            values.get("EPISODIC_MEMORY_LEARNING_ENABLED", "false")
        ),
        reconciliation_enabled=_bool(
            values.get("EPISODIC_MEMORY_RECONCILIATION_ENABLED", "false")
        ),
        projection_enabled=_bool(
            values.get("EPISODIC_MEMORY_PROJECTION_ENABLED", "false")
        ),
        outcome_projector_enabled=_bool(
            values.get("EPISODIC_MEMORY_OUTCOME_PROJECTOR_ENABLED", "false")
        ),
        retrieval_shadow_enabled=_bool(
            values.get("EPISODIC_MEMORY_RETRIEVAL_SHADOW_ENABLED", "false")
        ),
        prompt_enabled=_bool(
            values.get("EPISODIC_MEMORY_PROMPT_ENABLED", "false")
        ),
        all_groups=True,
        model_recall_enabled=_bool(values.get("EPISODIC_MEMORY_MODEL_RECALL_ENABLED", "false")),
        allowed_group_ids=frozenset(),
        max_candidate_chars=_int(
            values.get("EPISODIC_MEMORY_MAX_CANDIDATE_CHARS", "1200"),
            1200,
            32,
            4000,
        ),
        max_pending_global=_int(
            values.get("EPISODIC_MEMORY_MAX_PENDING_GLOBAL", "64"), 64, 1, 1024
        ),
        max_pending_per_group=_int(
            values.get("EPISODIC_MEMORY_MAX_PENDING_PER_GROUP", "16"), 16, 1, 128
        ),
        max_batch_turns=_int(
            values.get("EPISODIC_MEMORY_MAX_BATCH_TURNS", "12"), 12, 1, 64
        ),
        max_batch_chars=_int(
            values.get("EPISODIC_MEMORY_MAX_BATCH_CHARS", "6000"),
            6000,
            256,
            24000,
        ),
        batch_window_seconds=_float(
            values.get("EPISODIC_MEMORY_BATCH_WINDOW_MS", "150"),
            150.0,
            0.0,
            5000.0,
        )
        / 1000.0,
        shutdown_timeout_seconds=_float(
            values.get("EPISODIC_MEMORY_SHUTDOWN_TIMEOUT_SECONDS", "5"),
            5.0,
            0.0,
            30.0,
        ),
        projection_timeout_seconds=_float(
            values.get("EPISODIC_MEMORY_PROJECTION_TIMEOUT_SECONDS", "15"),
            15.0,
            1.0,
            60.0,
        ),
        projection_max_pending_global=_int(
            values.get("EPISODIC_MEMORY_PROJECTION_MAX_PENDING_GLOBAL", "16"),
            16,
            1,
            256,
        ),
        projection_max_pending_per_group=_int(
            values.get("EPISODIC_MEMORY_PROJECTION_MAX_PENDING_PER_GROUP", "4"),
            4,
            1,
            32,
        ),
        projection_max_candidates_per_scan=_int(
            values.get("EPISODIC_MEMORY_PROJECTION_MAX_CANDIDATES_PER_SCAN", "16"),
            16,
            1,
            64,
        ),
        projection_max_per_scan=_int(
            values.get("EPISODIC_MEMORY_PROJECTION_MAX_PER_SCAN", "4"),
            4,
            1,
            16,
        ),
        projection_max_source_turns=_int(
            values.get("EPISODIC_MEMORY_PROJECTION_MAX_SOURCE_TURNS", "24"),
            24,
            1,
            24,
        ),
        projection_max_source_chars=_int(
            values.get("EPISODIC_MEMORY_PROJECTION_MAX_SOURCE_CHARS", "8000"),
            8000,
            256,
            8000,
        ),
    )
