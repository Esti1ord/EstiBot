"""Paired no-effect background OCR confidence-expansion Shadow."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import threading
from typing import Any

from . import ocr_dispatch_shadow


MIN_CHARS = 40
MIN_LINES = 2
CONTROL_MIN_CONFIDENCE = 0.80
TREATMENT_MIN_CONFIDENCE = 0.60
SIMILARITY_THRESHOLD = 0.80
ELIGIBILITY_PAIRS = (
    "both_keep",
    "treatment_only",
    "both_eligible",
    "control_only",
)
_MAX_COUNTER = 2**63 - 1


@dataclass(frozen=True, slots=True)
class OCRBackgroundConfidenceShadowConfig:
    enabled: bool = False
    upstream_active: bool = False
    control_ready: bool = False

    def __post_init__(self) -> None:
        for value in (self.enabled, self.upstream_active, self.control_ready):
            if type(value) is not bool:
                raise TypeError("shadow state must be boolean")

    @property
    def active(self) -> bool:
        return self.enabled and self.upstream_active and self.control_ready

    @staticmethod
    def control_policy() -> ocr_dispatch_shadow.OCRSemanticSkipShadowConfig:
        return ocr_dispatch_shadow.OCRSemanticSkipShadowConfig(
            enabled=True,
            min_chars=MIN_CHARS,
            min_lines=MIN_LINES,
            min_confidence=CONTROL_MIN_CONFIDENCE,
            similarity_threshold=SIMILARITY_THRESHOLD,
        )

    @staticmethod
    def treatment_policy() -> ocr_dispatch_shadow.OCRSemanticSkipShadowConfig:
        return ocr_dispatch_shadow.OCRSemanticSkipShadowConfig(
            enabled=True,
            min_chars=MIN_CHARS,
            min_lines=MIN_LINES,
            min_confidence=TREATMENT_MIN_CONFIDENCE,
            similarity_threshold=SIMILARITY_THRESHOLD,
        )


@dataclass(frozen=True, slots=True)
class OCRBackgroundConfidenceCandidate:
    eligibility_pair: str
    control_reason: str
    treatment_reason: str
    local_char_bucket: str
    local_line_bucket: str
    local_confidence_bucket: str
    control_candidate: ocr_dispatch_shadow.OCRSemanticSkipCandidate = field(repr=False)
    treatment_candidate: ocr_dispatch_shadow.OCRSemanticSkipCandidate = field(repr=False)

    def __post_init__(self) -> None:
        if self.eligibility_pair not in ELIGIBILITY_PAIRS:
            raise ValueError("invalid eligibility pair")
        if self.control_reason not in ocr_dispatch_shadow.REASONS:
            raise ValueError("invalid control reason")
        if self.treatment_reason not in ocr_dispatch_shadow.REASONS:
            raise ValueError("invalid treatment reason")
        if self.local_char_bucket not in ocr_dispatch_shadow.CHAR_BUCKETS:
            raise ValueError("invalid character bucket")
        if self.local_line_bucket not in ocr_dispatch_shadow.LINE_BUCKETS:
            raise ValueError("invalid line bucket")
        if self.local_confidence_bucket not in ocr_dispatch_shadow.CONFIDENCE_BUCKETS:
            raise ValueError("invalid confidence bucket")
        if type(self.control_candidate) is not ocr_dispatch_shadow.OCRSemanticSkipCandidate:
            raise TypeError("control candidate must be typed")
        if type(self.treatment_candidate) is not ocr_dispatch_shadow.OCRSemanticSkipCandidate:
            raise TypeError("treatment candidate must be typed")
        expected = _eligibility_pair(
            self.control_candidate.eligible,
            self.treatment_candidate.eligible,
        )
        if self.eligibility_pair != expected:
            raise ValueError("eligibility pair mismatch")


@dataclass(frozen=True, slots=True)
class OCRBackgroundConfidenceObservation:
    eligibility_pair: str
    control_reason: str
    treatment_reason: str
    local_char_bucket: str
    local_line_bucket: str
    local_confidence_bucket: str
    semantic_status: str
    comparison: str
    description_present: bool
    duration_ms: int

    def __post_init__(self) -> None:
        if self.eligibility_pair not in ELIGIBILITY_PAIRS:
            raise ValueError("invalid observation eligibility pair")
        if self.control_reason not in ocr_dispatch_shadow.REASONS:
            raise ValueError("invalid observation control reason")
        if self.treatment_reason not in ocr_dispatch_shadow.REASONS:
            raise ValueError("invalid observation treatment reason")
        if self.local_char_bucket not in ocr_dispatch_shadow.CHAR_BUCKETS:
            raise ValueError("invalid observation character bucket")
        if self.local_line_bucket not in ocr_dispatch_shadow.LINE_BUCKETS:
            raise ValueError("invalid observation line bucket")
        if self.local_confidence_bucket not in ocr_dispatch_shadow.CONFIDENCE_BUCKETS:
            raise ValueError("invalid observation confidence bucket")
        if self.semantic_status not in ocr_dispatch_shadow.SEMANTIC_STATUSES:
            raise ValueError("invalid observation semantic status")
        if self.comparison not in ocr_dispatch_shadow.COMPARISONS:
            raise ValueError("invalid observation comparison")
        if type(self.description_present) is not bool:
            raise TypeError("description flag must be boolean")
        if type(self.duration_ms) is not int:
            raise TypeError("duration must be integer")
        object.__setattr__(self, "duration_ms", max(0, min(3_600_000, self.duration_ms)))


class OCRBackgroundConfidenceShadowAggregate:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.reset()

    @staticmethod
    def _increment(value: int, amount: int = 1) -> int:
        return min(_MAX_COUNTER, max(0, value) + max(0, amount))

    def reset(self) -> None:
        with getattr(self, "_lock", threading.RLock()):
            self._candidates = 0
            self._completions = 0
            self._errors = 0
            self._eligibility_pairs = Counter({key: 0 for key in ELIGIBILITY_PAIRS})
            self._control_reasons = Counter({key: 0 for key in ocr_dispatch_shadow.REASONS})
            self._treatment_reasons = Counter({key: 0 for key in ocr_dispatch_shadow.REASONS})
            self._comparisons = Counter({key: 0 for key in ocr_dispatch_shadow.COMPARISONS})
            self._treatment_only_comparisons = Counter(
                {key: 0 for key in ocr_dispatch_shadow.COMPARISONS}
            )
            self._semantic_statuses = Counter(
                {key: 0 for key in ocr_dispatch_shadow.SEMANTIC_STATUSES}
            )
            self._description_present = Counter({"true": 0, "false": 0})
            self._local_char_buckets = Counter(
                {key: 0 for key in ocr_dispatch_shadow.CHAR_BUCKETS}
            )
            self._local_line_buckets = Counter(
                {key: 0 for key in ocr_dispatch_shadow.LINE_BUCKETS}
            )
            self._local_confidence_buckets = Counter(
                {key: 0 for key in ocr_dispatch_shadow.CONFIDENCE_BUCKETS}
            )
            self._duration_count = 0
            self._duration_total_ms = 0
            self._duration_max_ms = 0
            self._duration_buckets = Counter(
                {str(bound): 0 for bound in ocr_dispatch_shadow.DURATION_BUCKETS_MS}
            )

    def record_error(self) -> None:
        with self._lock:
            self._errors = self._increment(self._errors)

    def error_count(self) -> int:
        with self._lock:
            return self._errors

    def record_candidate(self, candidate: OCRBackgroundConfidenceCandidate) -> None:
        if type(candidate) is not OCRBackgroundConfidenceCandidate:
            raise TypeError("candidate must be typed")
        with self._lock:
            self._candidates = self._increment(self._candidates)
            self._eligibility_pairs[candidate.eligibility_pair] = self._increment(
                self._eligibility_pairs[candidate.eligibility_pair]
            )
            self._control_reasons[candidate.control_reason] = self._increment(
                self._control_reasons[candidate.control_reason]
            )
            self._treatment_reasons[candidate.treatment_reason] = self._increment(
                self._treatment_reasons[candidate.treatment_reason]
            )
            self._local_char_buckets[candidate.local_char_bucket] = self._increment(
                self._local_char_buckets[candidate.local_char_bucket]
            )
            self._local_line_buckets[candidate.local_line_bucket] = self._increment(
                self._local_line_buckets[candidate.local_line_bucket]
            )
            self._local_confidence_buckets[candidate.local_confidence_bucket] = self._increment(
                self._local_confidence_buckets[candidate.local_confidence_bucket]
            )

    def record_observation(self, observation: OCRBackgroundConfidenceObservation) -> None:
        if type(observation) is not OCRBackgroundConfidenceObservation:
            raise TypeError("observation must be typed")
        with self._lock:
            self._completions = self._increment(self._completions)
            self._comparisons[observation.comparison] = self._increment(
                self._comparisons[observation.comparison]
            )
            if observation.eligibility_pair == "treatment_only":
                self._treatment_only_comparisons[observation.comparison] = self._increment(
                    self._treatment_only_comparisons[observation.comparison]
                )
            self._semantic_statuses[observation.semantic_status] = self._increment(
                self._semantic_statuses[observation.semantic_status]
            )
            description_key = "true" if observation.description_present else "false"
            self._description_present[description_key] = self._increment(
                self._description_present[description_key]
            )
            self._duration_count = self._increment(self._duration_count)
            self._duration_total_ms = min(
                _MAX_COUNTER,
                self._duration_total_ms + observation.duration_ms,
            )
            self._duration_max_ms = max(self._duration_max_ms, observation.duration_ms)
            for bound in ocr_dispatch_shadow.DURATION_BUCKETS_MS:
                if observation.duration_ms <= bound:
                    key = str(bound)
                    self._duration_buckets[key] = self._increment(self._duration_buckets[key])

    @staticmethod
    def empty_snapshot(
        config: OCRBackgroundConfidenceShadowConfig,
        *,
        error_count: int = 0,
    ) -> dict[str, Any]:
        return {
            "enabled": config.enabled,
            "active": config.active,
            "upstream_active": config.upstream_active,
            "control_ready": config.control_ready,
            "content_hidden": True,
            "identifiers_hidden": True,
            "persistent": False,
            "production_dispatch_unchanged": True,
            "prompt_context_send_unchanged": True,
            "config": {
                "min_chars": MIN_CHARS,
                "min_lines": MIN_LINES,
                "control_min_confidence": CONTROL_MIN_CONFIDENCE,
                "treatment_min_confidence": TREATMENT_MIN_CONFIDENCE,
                "similarity_threshold": SIMILARITY_THRESHOLD,
            },
            "candidates": 0,
            "completions": 0,
            "errors": max(0, min(_MAX_COUNTER, int(error_count))),
            "eligibility_pairs": {key: 0 for key in ELIGIBILITY_PAIRS},
            "control_reasons": {key: 0 for key in ocr_dispatch_shadow.REASONS},
            "treatment_reasons": {key: 0 for key in ocr_dispatch_shadow.REASONS},
            "comparisons": {key: 0 for key in ocr_dispatch_shadow.COMPARISONS},
            "treatment_only_comparisons": {
                key: 0 for key in ocr_dispatch_shadow.COMPARISONS
            },
            "semantic_statuses": {
                key: 0 for key in ocr_dispatch_shadow.SEMANTIC_STATUSES
            },
            "description_present": {"true": 0, "false": 0},
            "local_buckets": {
                "chars": {key: 0 for key in ocr_dispatch_shadow.CHAR_BUCKETS},
                "lines": {key: 0 for key in ocr_dispatch_shadow.LINE_BUCKETS},
                "confidence": {
                    key: 0 for key in ocr_dispatch_shadow.CONFIDENCE_BUCKETS
                },
            },
            "duration_ms": {
                "count": 0,
                "total": 0,
                "max": 0,
                "buckets": {
                    str(bound): 0 for bound in ocr_dispatch_shadow.DURATION_BUCKETS_MS
                },
            },
        }

    def snapshot(self, config: OCRBackgroundConfidenceShadowConfig) -> dict[str, Any]:
        with self._lock:
            result = self.empty_snapshot(config, error_count=self._errors)
            result.update({
                "candidates": self._candidates,
                "completions": self._completions,
                "eligibility_pairs": dict(self._eligibility_pairs),
                "control_reasons": dict(self._control_reasons),
                "treatment_reasons": dict(self._treatment_reasons),
                "comparisons": dict(self._comparisons),
                "treatment_only_comparisons": dict(self._treatment_only_comparisons),
                "semantic_statuses": dict(self._semantic_statuses),
                "description_present": dict(self._description_present),
                "local_buckets": {
                    "chars": dict(self._local_char_buckets),
                    "lines": dict(self._local_line_buckets),
                    "confidence": dict(self._local_confidence_buckets),
                },
                "duration_ms": {
                    "count": self._duration_count,
                    "total": self._duration_total_ms,
                    "max": self._duration_max_ms,
                    "buckets": dict(self._duration_buckets),
                },
            })
            return result


class OCRBackgroundConfidenceShadowObserver:
    def __init__(
        self,
        config: OCRBackgroundConfidenceShadowConfig | None = None,
        aggregate: OCRBackgroundConfidenceShadowAggregate | None = None,
    ) -> None:
        self.config = (
            config
            if type(config) is OCRBackgroundConfidenceShadowConfig
            else OCRBackgroundConfidenceShadowConfig()
        )
        self.aggregate = (
            aggregate
            if type(aggregate) is OCRBackgroundConfidenceShadowAggregate
            else OCRBackgroundConfidenceShadowAggregate()
        )

    def candidate(self, **kwargs: object) -> OCRBackgroundConfidenceCandidate | None:
        if not self.config.active:
            return None
        try:
            control = ocr_dispatch_shadow.evaluate_background_candidate(
                self.config.control_policy(),
                **kwargs,
            )
            treatment = ocr_dispatch_shadow.evaluate_background_candidate(
                self.config.treatment_policy(),
                **kwargs,
            )
            candidate = OCRBackgroundConfidenceCandidate(
                eligibility_pair=_eligibility_pair(control.eligible, treatment.eligible),
                control_reason=control.reason,
                treatment_reason=treatment.reason,
                local_char_bucket=treatment.local_char_bucket,
                local_line_bucket=treatment.local_line_bucket,
                local_confidence_bucket=treatment.local_confidence_bucket,
                control_candidate=control,
                treatment_candidate=treatment,
            )
            self.aggregate.record_candidate(candidate)
            return candidate
        except Exception:
            self.aggregate.record_error()
            return None

    def complete(
        self,
        candidate: object,
        **kwargs: object,
    ) -> OCRBackgroundConfidenceObservation | None:
        if not self.config.active or type(candidate) is not OCRBackgroundConfidenceCandidate:
            return None
        try:
            selected = (
                candidate.treatment_candidate
                if candidate.treatment_candidate.eligible
                else candidate.control_candidate
            )
            policy = (
                self.config.treatment_policy()
                if candidate.treatment_candidate.eligible
                else self.config.control_policy()
            )
            assessed = ocr_dispatch_shadow.assess_semantic_result(
                policy,
                selected,
                **kwargs,
            )
            observation = OCRBackgroundConfidenceObservation(
                eligibility_pair=candidate.eligibility_pair,
                control_reason=candidate.control_reason,
                treatment_reason=candidate.treatment_reason,
                local_char_bucket=candidate.local_char_bucket,
                local_line_bucket=candidate.local_line_bucket,
                local_confidence_bucket=candidate.local_confidence_bucket,
                semantic_status=assessed.semantic_status,
                comparison=assessed.comparison,
                description_present=assessed.description_present,
                duration_ms=assessed.duration_ms,
            )
            self.aggregate.record_observation(observation)
            return observation
        except Exception:
            self.aggregate.record_error()
            return None

    def record_error(self) -> None:
        try:
            self.aggregate.record_error()
        except Exception:
            pass

    def error_count(self) -> int:
        try:
            value = self.aggregate.error_count()
        except Exception:
            return 1
        return value if type(value) is int and value >= 0 else 1

    def summary(self) -> dict[str, Any]:
        try:
            return self.aggregate.snapshot(self.config)
        except Exception:
            return OCRBackgroundConfidenceShadowAggregate.empty_snapshot(
                self.config,
                error_count=1,
            )


def _eligibility_pair(control: bool, treatment: bool) -> str:
    if control and treatment:
        return "both_eligible"
    if treatment:
        return "treatment_only"
    if control:
        return "control_only"
    return "both_keep"
