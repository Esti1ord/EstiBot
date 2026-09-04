"""Immutable, content-free dialogue turn attribution contracts.

The module owns only fixed enums, bounded observations, canonical serialization,
and a fail-open observer adapter. Runtime-specific interaction hash validation
is injected by the caller so the existing runtime-stats owner remains canonical.
"""
from __future__ import annotations

import hashlib
import json
import math
from itertools import islice
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Iterable, Mapping


SCHEMA_VERSION = 1
MAX_STAGE_DURATION_MS = 3_600_000
MAX_STAGE_OBSERVATIONS = 8
MAX_ENUM_VALUE_CHARS = 48


class TurnRoute(str, Enum):
    DIRECT = "direct"
    PROACTIVE = "proactive"
    UNKNOWN = "unknown"


class TurnStage(str, Enum):
    QUEUE = "queue"
    CONTEXT = "context"
    RETRIEVAL = "retrieval"
    PLANNING = "planning"
    GENERATION = "generation"
    VALIDATION = "validation"
    SEND = "send"
    OUTCOME = "outcome"


STAGE_ORDER = tuple(TurnStage)


class TurnStatus(str, Enum):
    NOT_REACHED = "not_reached"
    OK = "ok"
    SKIPPED = "skipped"
    SUPPRESSED = "suppressed"
    FAILED = "failed"
    UNKNOWN = "unknown"


class TurnOutcome(str, Enum):
    REPLIED = "replied"
    FAILURE_NOTICE = "failure_notice"
    SUPPRESSED = "suppressed"
    FAILED = "failed"
    SILENT = "silent"
    UNKNOWN = "unknown"


_TERMINAL_STATUSES = frozenset({TurnStatus.SUPPRESSED, TurnStatus.FAILED})


def _enum_value(value: object, enum_type: type[Enum], fallback: Enum) -> Enum:
    if type(value) is enum_type:
        return value
    if type(value) is str and len(value) <= MAX_ENUM_VALUE_CHARS:
        try:
            return enum_type(value.strip().casefold())
        except ValueError:
            pass
    return fallback


def bound_duration_ms(value: object) -> int:
    """Return a finite integer duration inside the persistent trace bound."""
    if type(value) not in {int, float}:
        return 0
    numeric = float(value)
    if not math.isfinite(numeric):
        return 0
    return max(0, min(MAX_STAGE_DURATION_MS, int(numeric)))


@dataclass(frozen=True, slots=True)
class TurnStageObservation:
    stage: TurnStage
    status: TurnStatus
    duration_ms: int

    def __post_init__(self) -> None:
        if type(self.stage) is not TurnStage or type(self.status) is not TurnStatus:
            raise ValueError("invalid_observation")
        object.__setattr__(self, "duration_ms", bound_duration_ms(self.duration_ms))

    @classmethod
    def normalized(
        cls,
        stage: object,
        status: object,
        duration_ms: object = 0,
    ) -> "TurnStageObservation":
        return cls(
            stage=_enum_value(stage, TurnStage, TurnStage.OUTCOME),
            status=_enum_value(status, TurnStatus, TurnStatus.UNKNOWN),
            duration_ms=bound_duration_ms(duration_ms),
        )


@dataclass(frozen=True, slots=True, init=False)
class FinalizedTurnTrace:
    schema_version: int
    interaction_id: str = field(repr=False)
    route: TurnRoute
    stages: tuple[TurnStageObservation, ...]
    outcome: TurnOutcome
    failed_stage: TurnStage | None

    @classmethod
    def _from_validated(
        cls,
        *,
        interaction_id: str,
        route: TurnRoute,
        stages: tuple[TurnStageObservation, ...],
        outcome: TurnOutcome,
        failed_stage: TurnStage | None,
    ) -> "FinalizedTurnTrace":
        value = object.__new__(cls)
        object.__setattr__(value, "schema_version", SCHEMA_VERSION)
        object.__setattr__(value, "interaction_id", interaction_id)
        object.__setattr__(value, "route", route)
        object.__setattr__(value, "stages", stages)
        object.__setattr__(value, "outcome", outcome)
        object.__setattr__(value, "failed_stage", failed_stage)
        return value

    def canonical_bytes(self) -> bytes:
        payload = {
            "failed_stage": self.failed_stage.value if self.failed_stage is not None else "none",
            "interaction_id": self.interaction_id,
            "outcome": self.outcome.value,
            "route": self.route.value,
            "schema_version": self.schema_version,
            "stages": [
                {
                    "duration_ms": item.duration_ms,
                    "stage": item.stage.value,
                    "status": item.status.value,
                }
                for item in self.stages
            ],
        }
        return json.dumps(
            payload,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")

    def replay_signature(self) -> str:
        return hashlib.sha256(
            b"qq-hermes:dialogue-turn-trace:v1\0" + self.canonical_bytes()
        ).hexdigest()

    def to_stat_fields(self) -> dict[str, object]:
        fields: dict[str, object] = {
            "schema_version": self.schema_version,
            "interaction_id": self.interaction_id,
            "route": self.route.value,
            "outcome": self.outcome.value,
            "failed_stage": self.failed_stage.value if self.failed_stage is not None else "none",
            "stage_count": sum(
                item.status is not TurnStatus.NOT_REACHED for item in self.stages
            ),
            "replay_signature": self.replay_signature(),
        }
        for item in self.stages:
            fields[f"{item.stage.value}_status"] = item.status.value
            fields[f"{item.stage.value}_duration_ms"] = item.duration_ms
        return fields


def finalize_turn_trace(
    *,
    interaction_id: object,
    validate_interaction_id: Callable[[object], str | None],
    route: object,
    observations: Iterable[TurnStageObservation],
    outcome: object,
) -> FinalizedTurnTrace:
    """Validate and canonicalize one complete, content-free turn trace."""
    try:
        validated_interaction_id = validate_interaction_id(interaction_id)
    except Exception:
        raise ValueError("invalid_trace") from None
    if type(validated_interaction_id) is not str or validated_interaction_id == "":
        raise ValueError("invalid_trace")
    normalized_route = _enum_value(route, TurnRoute, TurnRoute.UNKNOWN)
    normalized_outcome = _enum_value(outcome, TurnOutcome, TurnOutcome.UNKNOWN)
    observed: dict[TurnStage, TurnStageObservation] = {}
    try:
        items = tuple(islice(iter(observations), MAX_STAGE_OBSERVATIONS + 1))
    except Exception:
        raise ValueError("invalid_trace") from None
    if len(items) > MAX_STAGE_OBSERVATIONS:
        raise ValueError("invalid_trace")
    for item in items:
        if (
            type(item) is not TurnStageObservation
            or type(item.stage) is not TurnStage
            or type(item.status) is not TurnStatus
            or item.stage in observed
        ):
            raise ValueError("invalid_trace")
        observed[item.stage] = TurnStageObservation.normalized(
            item.stage,
            item.status,
            item.duration_ms,
        )
    canonical_stages = tuple(
        observed.get(
            stage,
            TurnStageObservation(stage, TurnStatus.NOT_REACHED, 0),
        )
        for stage in STAGE_ORDER
    )
    failed_stage = next(
        (
            item.stage
            for item in canonical_stages
            if item.status in _TERMINAL_STATUSES
        ),
        None,
    )
    return FinalizedTurnTrace._from_validated(
        interaction_id=validated_interaction_id,
        route=normalized_route,
        stages=canonical_stages,
        outcome=normalized_outcome,
        failed_stage=failed_stage,
    )


def observe_finalized_trace(
    trace: FinalizedTurnTrace,
    observer: Callable[[Mapping[str, object]], object],
) -> bool:
    """Emit one trace without allowing observer failures into reply control flow."""
    try:
        observer(trace.to_stat_fields())
    except Exception:
        return False
    return True
