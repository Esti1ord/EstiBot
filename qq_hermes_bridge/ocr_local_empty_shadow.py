"""Content-safe no-effect attribution for empty local OCR results."""
from __future__ import annotations

from dataclasses import dataclass
import threading

from . import local_ocr


ROUTES = ("direct", "background", "unknown")
STAGES = tuple(sorted(local_ocr.EMPTY_STAGES))
NATIVE_COHORT_STAT = "ocr_local_empty_native_shadow"


@dataclass(frozen=True, slots=True)
class OCRLocalEmptyShadowConfig:
    enabled: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "enabled",
            self.enabled if type(self.enabled) is bool else False,
        )


@dataclass(frozen=True, slots=True)
class OCRLocalEmptyShadowEvent:
    route: str
    stage: str
    diagnostic_available: bool
    production_result_unchanged: bool = True

    def __post_init__(self) -> None:
        if self.route not in ROUTES:
            raise ValueError("invalid route")
        if self.stage not in STAGES:
            raise ValueError("invalid stage")
        if type(self.diagnostic_available) is not bool:
            raise TypeError("invalid diagnostic availability")
        if (
            self.diagnostic_available
            is (self.stage == "diagnostic_unavailable")
        ):
            raise ValueError("inconsistent diagnostic availability")
        if self.production_result_unchanged is not True:
            raise ValueError("production result must remain unchanged")

    def stat_fields(self) -> dict[str, object]:
        return {
            "route": self.route,
            "stage": self.stage,
            "diagnostic_available": self.diagnostic_available,
            "production_result_unchanged": True,
        }


class OCRLocalEmptyShadowAggregate:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._observations = 0
        self._available = 0
        self._errors = 0
        self._routes = {route: 0 for route in ROUTES}
        self._stages = {stage: 0 for stage in STAGES}

    def record(self, event: OCRLocalEmptyShadowEvent) -> None:
        if type(event) is not OCRLocalEmptyShadowEvent:
            self.record_error()
            return
        with self._lock:
            self._observations += 1
            self._available += int(event.diagnostic_available)
            self._routes[event.route] += 1
            self._stages[event.stage] += 1

    def record_error(self) -> None:
        with self._lock:
            self._errors += 1

    def summary(self, *, configured: bool) -> dict[str, object]:
        with self._lock:
            observations = self._observations
            available = self._available
            errors = self._errors
            routes = dict(self._routes)
            stages = dict(self._stages)
        return {
            "configured": configured if type(configured) is bool else False,
            "content_hidden": True,
            "identifiers_hidden": True,
            "production_result_unchanged": True,
            "process_local_aggregate": True,
            "persistent_runtime_stat": True,
            "observations": observations,
            "diagnostic_available": available,
            "diagnostic_unavailable": observations - available,
            "errors": errors,
            "routes": routes,
            "stages": stages,
        }


class OCRLocalEmptyShadowObserver:
    def __init__(self, config: OCRLocalEmptyShadowConfig | None = None) -> None:
        self.config = (
            config
            if type(config) is OCRLocalEmptyShadowConfig
            else OCRLocalEmptyShadowConfig()
        )
        self.aggregate = OCRLocalEmptyShadowAggregate()

    def observe(
        self,
        result: local_ocr.LocalOCRResult,
        *,
        route: object,
    ) -> OCRLocalEmptyShadowEvent | None:
        if not self.config.enabled:
            return None
        if type(result) is not local_ocr.LocalOCRResult:
            self.aggregate.record_error()
            return None
        if result.status != "empty":
            return None
        normalized_route = route if type(route) is str and route in ROUTES else "unknown"
        stage = (
            result.empty_stage
            if result.empty_stage in STAGES
            else "diagnostic_unavailable"
        )
        available = bool(
            result.diagnostic_available
            and stage != "diagnostic_unavailable"
        )
        consistent = bool(
            type(result.diagnostic_available) is bool
            and result.diagnostic_available
            is (stage != "diagnostic_unavailable")
        )
        if stage != result.empty_stage or not consistent:
            self.aggregate.record_error()
            stage = "diagnostic_unavailable"
            available = False
        event = OCRLocalEmptyShadowEvent(
            route=normalized_route,
            stage=stage,
            diagnostic_available=available,
        )
        self.aggregate.record(event)
        return event

    def record_error(self) -> None:
        self.aggregate.record_error()

    def summary(self) -> dict[str, object]:
        return self.aggregate.summary(configured=self.config.enabled)
