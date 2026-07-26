"""Content-free Shadow for conservative semantic OCR dispatch avoidance.

The policy may inspect transient request/local/semantic text in memory, but only
fixed decisions, buckets, counters, and bounded latency survive assessment. It
never returns a production dispatch decision to runtime.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from difflib import SequenceMatcher
import math
import re
import threading
import unicodedata
from typing import Any


DECISIONS = ("eligible", "keep_semantic")
REQUEST_CLASSES = ("text_only", "visual", "ambiguous", "background")
REASONS = (
    "eligible",
    "not_local",
    "semantic_cache",
    "multiple_images",
    "local_unusable",
    "local_too_short",
    "local_low_confidence",
    "visual_request",
    "ambiguous_request",
)
SEMANTIC_STATUSES = ("ok", "empty", "error", "cancelled", "unavailable")
COMPARISONS = ("exact", "high", "low", "semantic_empty", "semantic_error", "not_eligible")
CHAR_BUCKETS = ("0", "1-11", "12-40", "41-120", "121-400", "401+")
LINE_BUCKETS = ("0", "1", "2-4", "5-16", "17-64", "65+")
CONFIDENCE_BUCKETS = ("none", "low", "medium", "high")
DURATION_BUCKETS_MS = (100, 250, 500, 1000, 2500, 5000, 10000, 30000, 60000, 3600000)
_MAX_COUNTER = 2**63 - 1
_MAX_TEXT_CHARS = 4000
_MAX_COMPARE_CHARS = 1200
_SPACE_RE = re.compile(r"\s+")
_NON_WORD_RE = re.compile(r"[^0-9a-z\u3400-\u9fff]+")

_TEXT_CUES = (
    "ocr", "文字", "文本", "写了什么", "写的什么", "写的啥", "写啥",
    "截图说了什么", "截图说啥", "识别文字", "提取文字", "转成文字",
    "抄出来", "读一下", "念一下", "what does it say", "what is written",
    "transcribe", "extract text", "read the text",
)
_VISUAL_CUES = (
    "图里有什么", "图片里有什么", "画面", "场景", "人物", "这是谁",
    "人是谁", "这是什么", "什么东西", "颜色", "表情", "动作", "穿着",
    "位置", "哪里", "哪儿", "好看", "像什么", "梗", "解释", "分析",
    "描述图片", "描述一下", "what is in", "describe the image",
    "describe the picture", "who is", "where is", "what color", "scene",
    "object", "person", "meme", "explain",
)


@dataclass(frozen=True, slots=True)
class OCRSemanticSkipShadowConfig:
    enabled: bool = False
    min_chars: int = 12
    min_lines: int = 1
    min_confidence: float = 0.80
    similarity_threshold: float = 0.80

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool:
            raise TypeError("enabled must be boolean")
        if type(self.min_chars) is not int or type(self.min_lines) is not int:
            raise TypeError("count thresholds must be integers")
        if type(self.min_confidence) not in {int, float}:
            raise TypeError("confidence threshold must be numeric")
        if type(self.similarity_threshold) not in {int, float}:
            raise TypeError("similarity threshold must be numeric")
        confidence = float(self.min_confidence)
        similarity = float(self.similarity_threshold)
        if not math.isfinite(confidence) or not math.isfinite(similarity):
            raise ValueError("thresholds must be finite")
        object.__setattr__(self, "min_chars", max(1, min(4000, self.min_chars)))
        object.__setattr__(self, "min_lines", max(1, min(256, self.min_lines)))
        object.__setattr__(self, "min_confidence", max(0.0, min(1.0, confidence)))
        object.__setattr__(self, "similarity_threshold", max(0.5, min(1.0, similarity)))


@dataclass(frozen=True, slots=True)
class OCRSemanticSkipCandidate:
    decision: str
    reason: str
    request_class: str
    local_char_bucket: str
    local_line_bucket: str
    local_confidence_bucket: str
    local_text: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        if self.decision not in DECISIONS:
            raise ValueError("invalid decision")
        if self.reason not in REASONS:
            raise ValueError("invalid reason")
        if self.request_class not in REQUEST_CLASSES:
            raise ValueError("invalid request class")
        if self.local_char_bucket not in CHAR_BUCKETS:
            raise ValueError("invalid character bucket")
        if self.local_line_bucket not in LINE_BUCKETS:
            raise ValueError("invalid line bucket")
        if self.local_confidence_bucket not in CONFIDENCE_BUCKETS:
            raise ValueError("invalid confidence bucket")
        if type(self.local_text) is not str:
            raise TypeError("local text must be exact string")
        if self.decision == "eligible" and not self.local_text:
            raise ValueError("eligible candidate requires transient local text")
        if self.decision != "eligible" and self.local_text:
            raise ValueError("ineligible candidate cannot retain local text")

    @property
    def eligible(self) -> bool:
        return self.decision == "eligible"


@dataclass(frozen=True, slots=True)
class OCRSemanticSkipObservation:
    decision: str
    reason: str
    request_class: str
    local_char_bucket: str
    local_line_bucket: str
    local_confidence_bucket: str
    semantic_status: str
    comparison: str
    description_present: bool
    duration_ms: int

    def __post_init__(self) -> None:
        if self.decision not in DECISIONS or self.reason not in REASONS:
            raise ValueError("invalid observation decision")
        if self.request_class not in REQUEST_CLASSES:
            raise ValueError("invalid observation request class")
        if self.local_char_bucket not in CHAR_BUCKETS:
            raise ValueError("invalid observation character bucket")
        if self.local_line_bucket not in LINE_BUCKETS:
            raise ValueError("invalid observation line bucket")
        if self.local_confidence_bucket not in CONFIDENCE_BUCKETS:
            raise ValueError("invalid observation confidence bucket")
        if self.semantic_status not in SEMANTIC_STATUSES:
            raise ValueError("invalid semantic status")
        if self.comparison not in COMPARISONS:
            raise ValueError("invalid comparison")
        if type(self.description_present) is not bool:
            raise TypeError("description flag must be boolean")
        if type(self.duration_ms) is not int:
            raise TypeError("duration must be integer")
        object.__setattr__(self, "duration_ms", max(0, min(3_600_000, self.duration_ms)))


def _normalize_text(value: object) -> str:
    if type(value) is not str:
        return ""
    normalized = unicodedata.normalize("NFKC", value[:_MAX_TEXT_CHARS]).casefold()
    chars = []
    for char in normalized:
        if unicodedata.category(char).startswith("C"):
            continue
        chars.append(" " if char.isspace() else char)
    return _SPACE_RE.sub(" ", "".join(chars)).strip()


def _comparison_text(value: object) -> str:
    return _NON_WORD_RE.sub("", _normalize_text(value))[:_MAX_COMPARE_CHARS]


def classify_request(value: object) -> str:
    request = _normalize_text(value)
    if not request:
        return "ambiguous"
    if any(cue in request for cue in _VISUAL_CUES):
        return "visual"
    if any(cue in request for cue in _TEXT_CUES):
        return "text_only"
    return "ambiguous"


def _char_bucket(value: int) -> str:
    if value <= 0:
        return "0"
    if value <= 11:
        return "1-11"
    if value <= 40:
        return "12-40"
    if value <= 120:
        return "41-120"
    if value <= 400:
        return "121-400"
    return "401+"


def _line_bucket(value: int) -> str:
    if value <= 0:
        return "0"
    if value == 1:
        return "1"
    if value <= 4:
        return "2-4"
    if value <= 16:
        return "5-16"
    if value <= 64:
        return "17-64"
    return "65+"


def _confidence_bucket(value: float, *, usable: bool) -> str:
    if not usable:
        return "none"
    if value < 0.60:
        return "low"
    if value < 0.80:
        return "medium"
    return "high"


def _evaluate_candidate_for_request_class(
    config: OCRSemanticSkipShadowConfig,
    *,
    request_class: str,
    local_text: object,
    local_line_count: object,
    local_confidence: object,
    image_count: object,
    inclusion_source: object,
) -> OCRSemanticSkipCandidate:
    if type(config) is not OCRSemanticSkipShadowConfig:
        raise TypeError("config must be typed")
    if request_class not in REQUEST_CLASSES:
        raise ValueError("invalid request class")
    source = inclusion_source if type(inclusion_source) is str else ""
    normalized_local = _normalize_text(local_text)
    local_compact = _comparison_text(local_text)
    try:
        lines = int(local_line_count) if type(local_line_count) is not bool else 0
    except (TypeError, ValueError, OverflowError):
        lines = 0
    try:
        confidence = float(local_confidence) if type(local_confidence) is not bool else 0.0
    except (TypeError, ValueError, OverflowError):
        confidence = 0.0
    if not math.isfinite(confidence):
        confidence = 0.0
    try:
        images = int(image_count) if type(image_count) is not bool else 0
    except (TypeError, ValueError, OverflowError):
        images = 0
    lines = max(0, lines)
    images = max(0, images)
    confidence = max(0.0, min(1.0, confidence))
    char_count = len(local_compact)
    char_bucket = _char_bucket(char_count)
    line_bucket = _line_bucket(lines)
    confidence_bucket = _confidence_bucket(confidence, usable=bool(normalized_local))

    reason = "eligible"
    if source == "semantic_cache":
        reason = "semantic_cache"
    elif source != "local":
        reason = "not_local"
    elif images != 1:
        reason = "multiple_images"
    elif not normalized_local or lines <= 0:
        reason = "local_unusable"
    elif char_count < config.min_chars or lines < config.min_lines:
        reason = "local_too_short"
    elif confidence < config.min_confidence:
        reason = "local_low_confidence"
    elif request_class == "visual":
        reason = "visual_request"
    elif request_class not in {"text_only", "background"}:
        reason = "ambiguous_request"

    eligible = reason == "eligible"
    return OCRSemanticSkipCandidate(
        decision="eligible" if eligible else "keep_semantic",
        reason=reason,
        request_class=request_class,
        local_char_bucket=char_bucket,
        local_line_bucket=line_bucket,
        local_confidence_bucket=confidence_bucket,
        local_text=normalized_local if eligible else "",
    )


def evaluate_candidate(
    config: OCRSemanticSkipShadowConfig,
    *,
    request_text: object,
    local_text: object,
    local_line_count: object,
    local_confidence: object,
    image_count: object,
    inclusion_source: object,
) -> OCRSemanticSkipCandidate:
    return _evaluate_candidate_for_request_class(
        config,
        request_class=classify_request(request_text),
        local_text=local_text,
        local_line_count=local_line_count,
        local_confidence=local_confidence,
        image_count=image_count,
        inclusion_source=inclusion_source,
    )


def evaluate_background_candidate(
    config: OCRSemanticSkipShadowConfig,
    *,
    local_text: object,
    local_line_count: object,
    local_confidence: object,
    image_count: object,
    inclusion_source: object,
) -> OCRSemanticSkipCandidate:
    """Apply the shared local-sufficiency gates without a request classifier."""

    return _evaluate_candidate_for_request_class(
        config,
        request_class="background",
        local_text=local_text,
        local_line_count=local_line_count,
        local_confidence=local_confidence,
        image_count=image_count,
        inclusion_source=inclusion_source,
    )


def assess_semantic_result(
    config: OCRSemanticSkipShadowConfig,
    candidate: OCRSemanticSkipCandidate,
    *,
    semantic_status: object,
    semantic_text: object,
    semantic_description: object,
    duration_ms: object,
) -> OCRSemanticSkipObservation:
    if type(config) is not OCRSemanticSkipShadowConfig:
        raise TypeError("config must be typed")
    if type(candidate) is not OCRSemanticSkipCandidate:
        raise TypeError("candidate must be typed")
    status = semantic_status if semantic_status in SEMANTIC_STATUSES else "error"
    description_present = bool(_normalize_text(semantic_description))
    try:
        duration = int(float(duration_ms))
    except (TypeError, ValueError, OverflowError):
        duration = 0
    duration = max(0, min(3_600_000, duration))

    if not candidate.eligible:
        comparison = "not_eligible"
    elif status in {"error", "cancelled", "unavailable"}:
        comparison = "semantic_error"
    else:
        local = _comparison_text(candidate.local_text)
        semantic = _comparison_text(semantic_text)
        if status == "empty" or not semantic:
            comparison = "semantic_empty"
        elif local == semantic:
            comparison = "exact"
        else:
            shorter = min(len(local), len(semantic))
            longer = max(len(local), len(semantic))
            containment = bool(shorter and (local in semantic or semantic in local))
            length_ratio = shorter / longer if longer else 0.0
            similarity = SequenceMatcher(None, local, semantic, autojunk=True).ratio()
            comparison = (
                "high"
                if (containment and length_ratio >= config.similarity_threshold)
                or similarity >= config.similarity_threshold
                else "low"
            )
    return OCRSemanticSkipObservation(
        decision=candidate.decision,
        reason=candidate.reason,
        request_class=candidate.request_class,
        local_char_bucket=candidate.local_char_bucket,
        local_line_bucket=candidate.local_line_bucket,
        local_confidence_bucket=candidate.local_confidence_bucket,
        semantic_status=status,
        comparison=comparison,
        description_present=description_present,
        duration_ms=duration,
    )


class OCRSemanticSkipShadowAggregate:
    """Fixed-size process-local aggregate without request or OCR content."""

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
            self._decisions = Counter({key: 0 for key in DECISIONS})
            self._reasons = Counter({key: 0 for key in REASONS})
            self._request_classes = Counter({key: 0 for key in REQUEST_CLASSES})
            self._comparisons = Counter({key: 0 for key in COMPARISONS})
            self._semantic_statuses = Counter({key: 0 for key in SEMANTIC_STATUSES})
            self._description_present = Counter({"true": 0, "false": 0})
            self._duration_count = 0
            self._duration_total_ms = 0
            self._duration_max_ms = 0
            self._duration_buckets = Counter({str(bound): 0 for bound in DURATION_BUCKETS_MS})

    def record_error(self) -> None:
        with self._lock:
            self._errors = self._increment(self._errors)

    def record_candidate(self, candidate: OCRSemanticSkipCandidate) -> None:
        if type(candidate) is not OCRSemanticSkipCandidate:
            raise TypeError("candidate must be typed")
        with self._lock:
            self._candidates = self._increment(self._candidates)
            self._decisions[candidate.decision] = self._increment(self._decisions[candidate.decision])
            self._reasons[candidate.reason] = self._increment(self._reasons[candidate.reason])
            self._request_classes[candidate.request_class] = self._increment(
                self._request_classes[candidate.request_class]
            )

    def record_observation(self, observation: OCRSemanticSkipObservation) -> None:
        if type(observation) is not OCRSemanticSkipObservation:
            raise TypeError("observation must be typed")
        with self._lock:
            self._completions = self._increment(self._completions)
            self._comparisons[observation.comparison] = self._increment(
                self._comparisons[observation.comparison]
            )
            self._semantic_statuses[observation.semantic_status] = self._increment(
                self._semantic_statuses[observation.semantic_status]
            )
            key = "true" if observation.description_present else "false"
            self._description_present[key] = self._increment(self._description_present[key])
            self._duration_count = self._increment(self._duration_count)
            self._duration_total_ms = min(
                _MAX_COUNTER,
                self._duration_total_ms + observation.duration_ms,
            )
            self._duration_max_ms = max(self._duration_max_ms, observation.duration_ms)
            for bound in DURATION_BUCKETS_MS:
                if observation.duration_ms <= bound:
                    key = str(bound)
                    self._duration_buckets[key] = self._increment(self._duration_buckets[key])

    @staticmethod
    def empty_snapshot(
        config: OCRSemanticSkipShadowConfig,
        *,
        error_count: int = 0,
    ) -> dict[str, Any]:
        return {
            "enabled": config.enabled,
            "active": config.enabled,
            "content_hidden": True,
            "identifiers_hidden": True,
            "persistent": False,
            "production_dispatch_unchanged": True,
            "prompt_context_send_unchanged": True,
            "config": {
                "min_chars": config.min_chars,
                "min_lines": config.min_lines,
                "min_confidence": config.min_confidence,
                "similarity_threshold": config.similarity_threshold,
            },
            "candidates": 0,
            "completions": 0,
            "errors": max(0, min(_MAX_COUNTER, int(error_count))),
            "decisions": {key: 0 for key in DECISIONS},
            "reasons": {key: 0 for key in REASONS},
            "request_classes": {key: 0 for key in REQUEST_CLASSES},
            "comparisons": {key: 0 for key in COMPARISONS},
            "semantic_statuses": {key: 0 for key in SEMANTIC_STATUSES},
            "description_present": {"true": 0, "false": 0},
            "duration_ms": {
                "count": 0,
                "total": 0,
                "max": 0,
                "buckets": {str(bound): 0 for bound in DURATION_BUCKETS_MS},
            },
        }

    def snapshot(self, config: OCRSemanticSkipShadowConfig) -> dict[str, Any]:
        with self._lock:
            result = self.empty_snapshot(config, error_count=self._errors)
            result.update({
                "candidates": self._candidates,
                "completions": self._completions,
                "decisions": dict(self._decisions),
                "reasons": dict(self._reasons),
                "request_classes": dict(self._request_classes),
                "comparisons": dict(self._comparisons),
                "semantic_statuses": dict(self._semantic_statuses),
                "description_present": dict(self._description_present),
                "duration_ms": {
                    "count": self._duration_count,
                    "total": self._duration_total_ms,
                    "max": self._duration_max_ms,
                    "buckets": dict(self._duration_buckets),
                },
            })
            return result


class OCRSemanticSkipShadowObserver:
    def __init__(
        self,
        config: OCRSemanticSkipShadowConfig | None = None,
        aggregate: OCRSemanticSkipShadowAggregate | None = None,
    ) -> None:
        self.config = config if type(config) is OCRSemanticSkipShadowConfig else OCRSemanticSkipShadowConfig()
        self.aggregate = aggregate if type(aggregate) is OCRSemanticSkipShadowAggregate else OCRSemanticSkipShadowAggregate()

    def candidate(self, **kwargs: object) -> OCRSemanticSkipCandidate | None:
        if not self.config.enabled:
            return None
        try:
            candidate = evaluate_candidate(self.config, **kwargs)
            self.aggregate.record_candidate(candidate)
            return candidate
        except Exception:
            self.aggregate.record_error()
            return None

    def background_candidate(self, **kwargs: object) -> OCRSemanticSkipCandidate | None:
        if not self.config.enabled:
            return None
        try:
            candidate = evaluate_background_candidate(self.config, **kwargs)
            self.aggregate.record_candidate(candidate)
            return candidate
        except Exception:
            self.aggregate.record_error()
            return None

    def complete(
        self,
        candidate: object,
        **kwargs: object,
    ) -> OCRSemanticSkipObservation | None:
        if not self.config.enabled or type(candidate) is not OCRSemanticSkipCandidate:
            return None
        try:
            observation = assess_semantic_result(self.config, candidate, **kwargs)
            self.aggregate.record_observation(observation)
            return observation
        except Exception:
            self.aggregate.record_error()
            return None

    def summary(self) -> dict[str, Any]:
        try:
            return self.aggregate.snapshot(self.config)
        except Exception:
            return OCRSemanticSkipShadowAggregate.empty_snapshot(self.config, error_count=1)
