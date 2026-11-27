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


@dataclass(frozen=True)
class LocalOCRConfig:
    det_max_side: int = 1024
    use_angle_cls: bool = False
    min_confidence: float = 0.50
    max_lines: int = 64
    max_result_chars: int = 800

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
        except Exception:
            self._engine = None
            return None, "engine_init_error"
        return self._engine, ""

    def _sanitize_result(self, raw: object) -> LocalOCRResult:
        if type(raw) not in {tuple, list} or len(raw) != 2:
            return self._fixed_error("invalid_result")
        raw_lines = raw[0]
        if raw_lines is None:
            return self._empty()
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
            return self._empty()
        text = "\n".join(accepted)[: self.config.max_result_chars]
        return LocalOCRResult(
            status="ok",
            text=text,
            line_count=len(accepted),
            mean_confidence=confidence_sum / len(accepted),
            initialized=True,
            prewarmed=self._prewarmed,
        )

    def _empty(self) -> LocalOCRResult:
        return LocalOCRResult(
            status="empty",
            error="no_text",
            initialized=True,
            prewarmed=self._prewarmed,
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
