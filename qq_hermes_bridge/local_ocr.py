"""Bounded optional local visible-text extraction for prepared OCR images."""
from __future__ import annotations

from dataclasses import dataclass, field
import importlib
import importlib.util
import math
import sys
import re
import threading
from typing import Any, Callable


LOCAL_OCR_VERSION = "rapidocr-phase4-v1"
LOCAL_PROVIDER_NAME = "rapidocr_local"
_MAX_RAW_LINES = 512
_WHITESPACE_RE = re.compile(r"\s+")
EMPTY_STAGES = frozenset({
    "detector_empty",
    "recognizer_empty",
    "below_confidence",
    "sanitizer_empty",
    "diagnostic_unavailable",
})
EMPTY_STAGE_NOT_APPLICABLE = "not_applicable"


@dataclass(frozen=True)
class LocalOCRConfig:
    det_max_side: int = 1024
    use_angle_cls: bool = False
    min_confidence: float = 0.50
    max_lines: int = 64
    max_result_chars: int = 800
    empty_stage_shadow_enabled: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "det_max_side",
            _bounded_int(
                self.det_max_side,
                minimum=256,
                maximum=4096,
                default=1024,
            ),
        )
        object.__setattr__(
            self,
            "use_angle_cls",
            self.use_angle_cls if type(self.use_angle_cls) is bool else False,
        )
        object.__setattr__(
            self,
            "min_confidence",
            _bounded_float(
                self.min_confidence,
                minimum=0.0,
                maximum=1.0,
                default=0.50,
            ),
        )
        object.__setattr__(
            self,
            "max_lines",
            _bounded_int(
                self.max_lines,
                minimum=1,
                maximum=256,
                default=64,
            ),
        )
        object.__setattr__(
            self,
            "max_result_chars",
            _bounded_int(
                self.max_result_chars,
                minimum=1,
                maximum=4000,
                default=800,
            ),
        )
        object.__setattr__(
            self,
            "empty_stage_shadow_enabled",
            self.empty_stage_shadow_enabled
            if type(self.empty_stage_shadow_enabled) is bool
            else False,
        )

    def cache_identity(self) -> tuple[object, ...]:
        return (
            LOCAL_OCR_VERSION,
            self.det_max_side,
            self.use_angle_cls,
            round(self.min_confidence, 4),
            self.max_lines,
            self.max_result_chars,
        )


@dataclass(frozen=True)
class LocalOCRResult:
    status: str
    text: str = field(default="", repr=False)
    error: str = ""
    line_count: int = 0
    mean_confidence: float = 0.0
    initialized: bool = False
    prewarmed: bool = False
    empty_stage: str = EMPTY_STAGE_NOT_APPLICABLE
    diagnostic_available: bool = False


EngineFactory = Callable[..., Any]


def dependency_available() -> bool:
    try:
        return importlib.util.find_spec("rapidocr_onnxruntime") is not None
    except Exception:
        return False


class RapidOCRLocalEngine:
    """Own one version-compatible RapidOCR engine without exposing content."""

    def __init__(
        self,
        config: LocalOCRConfig | None = None,
        *,
        engine_factory: EngineFactory | None = None,
    ) -> None:
        self.config = config if type(config) is LocalOCRConfig else LocalOCRConfig()
        self._engine_factory = engine_factory
        self._lock = threading.Lock()
        self._engine: Any = None
        self._prewarmed = False
        self._last_status = "uninitialized"
        self._empty_probe_attached = False
        self._empty_probe_called = False
        self._empty_probe_valid = False
        self._empty_probe_candidates = 0
        self._empty_probe_above_threshold = 0
        # Internal scores differ from the vendor's public string-score results.
        self._empty_probe_float_types: tuple[type, ...] = ()

    def dependency_available(self) -> bool:
        if self._engine_factory is not None:
            return True
        return dependency_available()

    def warmup(self) -> LocalOCRResult:
        with self._lock:
            engine, error = self._ensure_engine()
            if engine is None:
                self._last_status = "unavailable"
                return LocalOCRResult(
                    status="unavailable",
                    error=error,
                    initialized=False,
                    prewarmed=False,
                )
            self._prewarmed = True
            self._last_status = "ok"
            return LocalOCRResult(
                status="ok",
                initialized=True,
                prewarmed=True,
            )

    def recognize(self, content: bytes) -> LocalOCRResult:
        if type(content) is not bytes or not content:
            return LocalOCRResult(
                status="error",
                error="empty_image",
                initialized=self._engine is not None,
                prewarmed=self._prewarmed,
            )
        with self._lock:
            engine, error = self._ensure_engine()
            if engine is None:
                self._last_status = "unavailable"
                return LocalOCRResult(
                    status="unavailable",
                    error=error,
                    initialized=False,
                    prewarmed=False,
                )
            self._reset_empty_probe()
            try:
                raw = engine(content)
            except Exception:
                self._last_status = "error"
                return LocalOCRResult(
                    status="error",
                    error="inference_error",
                    initialized=True,
                    prewarmed=self._prewarmed,
                )
            result = self._sanitize_result(raw)
            self._last_status = result.status
            return result

    def safe_status(self) -> dict[str, object]:
        return {
            "available": self.dependency_available(),
            "initialized": self._engine is not None,
            "prewarmed": self._prewarmed,
            "last_status": self._last_status
            if self._last_status in {"uninitialized", "ok", "empty", "error", "unavailable"}
            else "error",
            "empty_stage_shadow_enabled": self.config.empty_stage_shadow_enabled,
            "empty_stage_probe_attached": self._empty_probe_attached,
        }

    def _ensure_engine(self) -> tuple[Any | None, str]:
        if self._engine is not None:
            return self._engine, ""
        if not self.dependency_available():
            return None, "dependency_unavailable"
        try:
            if self._engine_factory is None:
                module = importlib.import_module("rapidocr_onnxruntime")
                factory = getattr(module, "RapidOCR")
            else:
                factory = self._engine_factory
            self._engine = factory(
                text_score=self.config.min_confidence,
                use_angle_cls=self.config.use_angle_cls,
                det_model_path=None,
                det_limit_type="max",
                det_limit_side_len=self.config.det_max_side,
            )
            if self.config.empty_stage_shadow_enabled:
                self._attach_empty_stage_probe(self._engine)
        except Exception:
            self._engine = None
            return None, "engine_init_error"
        return self._engine, ""

    def _attach_empty_stage_probe(self, engine: object) -> None:
        try:
            original = getattr(engine, "filter_boxes_rec_by_score", None)
        except Exception:
            return
        if not callable(original):
            return

        try:
            numpy = importlib.import_module("numpy")
            self._empty_probe_float_types = (numpy.float32, numpy.float64)
        except Exception:
            self._empty_probe_float_types = ()

        def observed_filter(dt_boxes: object, rec_res: object):
            try:
                self._capture_empty_probe(rec_res)
            except Exception:
                self._empty_probe_valid = False
            return original(dt_boxes, rec_res)

        try:
            setattr(engine, "filter_boxes_rec_by_score", observed_filter)
        except Exception:
            return
        self._empty_probe_attached = True

    def _reset_empty_probe(self) -> None:
        self._empty_probe_called = False
        self._empty_probe_valid = self._empty_probe_attached
        self._empty_probe_candidates = 0
        self._empty_probe_above_threshold = 0

    def _capture_empty_probe(self, rec_res: object) -> None:
        self._empty_probe_called = True
        if type(rec_res) not in {list, tuple} or len(rec_res) > _MAX_RAW_LINES:
            self._empty_probe_valid = False
            return
        candidates = 0
        above_threshold = 0
        for candidate in rec_res:
            if type(candidate) not in {list, tuple} or len(candidate) < 2:
                self._empty_probe_valid = False
                return
            score = candidate[1]
            if type(score) in self._empty_probe_float_types:
                score = float(score)
            confidence = _safe_confidence(score)
            if confidence is None:
                self._empty_probe_valid = False
                return
            candidates += 1
            if confidence >= self.config.min_confidence:
                above_threshold += 1
        self._empty_probe_candidates = candidates
        self._empty_probe_above_threshold = above_threshold

    def _empty_stage(self, *, engine_returned_lines: bool) -> tuple[str, bool]:
        if (
            not self.config.empty_stage_shadow_enabled
            or not self._empty_probe_attached
            or not self._empty_probe_valid
        ):
            return "diagnostic_unavailable", False
        if engine_returned_lines:
            return "sanitizer_empty", True
        if not self._empty_probe_called:
            return "detector_empty", True
        if self._empty_probe_candidates <= 0:
            return "recognizer_empty", True
        if self._empty_probe_above_threshold <= 0:
            return "below_confidence", True
        return "diagnostic_unavailable", False

    def _sanitize_result(self, raw: object) -> LocalOCRResult:
        if type(raw) not in {tuple, list} or len(raw) != 2:
            return self._fixed_error("invalid_result")
        raw_lines = raw[0]
        if raw_lines is None:
            stage, available = self._empty_stage(engine_returned_lines=False)
            return self._empty(stage=stage, diagnostic_available=available)
        if type(raw_lines) is not list or len(raw_lines) > _MAX_RAW_LINES:
            return self._fixed_error("invalid_result")

        accepted: list[str] = []
        confidence_sum = 0.0
        char_count = 0
        for raw_line in raw_lines:
            if type(raw_line) not in {list, tuple} or len(raw_line) < 3:
                return self._fixed_error("invalid_result")
            text = _safe_text(raw_line[1])
            score = raw_line[2]
            numpy = sys.modules.get("numpy")
            if numpy is not None and type(score) in (numpy.float16, numpy.float32, numpy.float64, numpy.longdouble):
                score = float(score)
            confidence = _safe_confidence(score)
            if confidence is None:
                return self._fixed_error("invalid_result")
            if not text or confidence < self.config.min_confidence:
                continue
            remaining = self.config.max_result_chars - char_count
            if accepted:
                remaining -= 1
            if remaining <= 0:
                break
            bounded = text[:remaining]
            if not bounded:
                break
            accepted.append(bounded)
            confidence_sum += confidence
            char_count += len(bounded) + (1 if len(accepted) > 1 else 0)
            if len(accepted) >= self.config.max_lines:
                break

        if not accepted:
            stage, available = self._empty_stage(engine_returned_lines=True)
            return self._empty(stage=stage, diagnostic_available=available)
        text = "\n".join(accepted)[: self.config.max_result_chars]
        return LocalOCRResult(
            status="ok",
            text=text,
            line_count=len(accepted),
            mean_confidence=confidence_sum / len(accepted),
            initialized=True,
            prewarmed=self._prewarmed,
        )

    def _empty(
        self,
        *,
        stage: str = "diagnostic_unavailable",
        diagnostic_available: bool = False,
    ) -> LocalOCRResult:
        safe_stage = stage if stage in EMPTY_STAGES else "diagnostic_unavailable"
        return LocalOCRResult(
            status="empty",
            error="no_text",
            initialized=True,
            prewarmed=self._prewarmed,
            empty_stage=safe_stage,
            diagnostic_available=(
                diagnostic_available and safe_stage != "diagnostic_unavailable"
            ),
        )

    def _fixed_error(self, error: str) -> LocalOCRResult:
        return LocalOCRResult(
            status="error",
            error=error,
            initialized=True,
            prewarmed=self._prewarmed,
        )


def _bounded_int(
    value: object,
    *,
    minimum: int,
    maximum: int,
    default: int,
) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _bounded_float(
    value: object,
    *,
    minimum: float,
    maximum: float,
    default: float,
) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    if not math.isfinite(parsed):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _safe_confidence(value: object) -> float | None:
    if type(value) not in {int, float, str} or type(value) is bool:
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(parsed) or parsed < 0.0 or parsed > 1.0:
        return None
    return parsed


def _safe_text(value: object) -> str:
    if type(value) is not str:
        return ""
    chars: list[str] = []
    for char in value[:4000]:
        code = ord(char)
        if char.isspace():
            chars.append(" ")
        elif code >= 32 and code != 127:
            chars.append(char)
    return _WHITESPACE_RE.sub(" ", "".join(chars)).strip()
