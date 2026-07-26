"""Bounded in-memory image normalization for OCR and vision providers."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from io import BytesIO
import math
import warnings

from .media import MediaRef
from .media_fetch import MediaFetchResult

try:
    from PIL import Image, ImageOps, UnidentifiedImageError
except ImportError:  # pragma: no cover - exercised through the availability flag
    Image = None
    ImageOps = None
    UnidentifiedImageError = OSError


NORMALIZATION_VERSION = "phase3-v1"
_FORMAT_CONTENT_TYPES = {
    "GIF": "image/gif",
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
_SAFE_PASSTHROUGH_TYPES = frozenset(_FORMAT_CONTENT_TYPES.values())
_EXIF_ORIENTATION_TAG = 274


@dataclass(frozen=True)
class ImagePreprocessConfig:
    max_input_pixels: int = 24_000_000
    max_output_pixels: int = 8_000_000
    max_dimension: int = 8192
    max_output_bytes: int = 4_194_304
    jpeg_quality: int = 88

    def __post_init__(self) -> None:
        max_input_pixels = _bounded_int(
            self.max_input_pixels,
            minimum=1,
            maximum=200_000_000,
            default=24_000_000,
        )
        max_output_pixels = _bounded_int(
            self.max_output_pixels,
            minimum=1,
            maximum=max_input_pixels,
            default=min(8_000_000, max_input_pixels),
        )
        object.__setattr__(self, "max_input_pixels", max_input_pixels)
        object.__setattr__(self, "max_output_pixels", max_output_pixels)
        object.__setattr__(
            self,
            "max_dimension",
            _bounded_int(self.max_dimension, minimum=16, maximum=32_768, default=8192),
        )
        object.__setattr__(
            self,
            "max_output_bytes",
            _bounded_int(
                self.max_output_bytes,
                minimum=1024,
                maximum=32 * 1024 * 1024,
                default=4_194_304,
            ),
        )
        object.__setattr__(
            self,
            "jpeg_quality",
            _bounded_int(self.jpeg_quality, minimum=40, maximum=95, default=88),
        )

    def cache_identity(self) -> tuple[object, ...]:
        return (
            NORMALIZATION_VERSION,
            self.max_input_pixels,
            self.max_output_pixels,
            self.max_dimension,
            self.max_output_bytes,
            self.jpeg_quality,
        )


@dataclass(frozen=True)
class PreparedImage:
    ref: MediaRef = field(repr=False)
    status: str
    content: bytes = field(default=b"", repr=False)
    content_type: str = ""
    source_sha256: str = field(default="", repr=False)
    normalized_sha256: str = field(default="", repr=False)
    source_bytes: int = 0
    output_bytes: int = 0
    source_width: int = 0
    source_height: int = 0
    width: int = 0
    height: int = 0
    frame_count: int = 0
    animated: bool = False
    resized: bool = False
    reencoded: bool = False
    error: str = ""

    def to_fetch_result(self) -> MediaFetchResult:
        return MediaFetchResult(
            ref=self.ref,
            status=self.status,
            content=self.content,
            content_type=self.content_type,
            error=self.error,
        )


def pillow_available() -> bool:
    return Image is not None and ImageOps is not None


def content_sha256(content: bytes) -> str:
    if type(content) is not bytes or not content:
        return ""
    return hashlib.sha256(content).hexdigest()


def passthrough_image(fetched: MediaFetchResult) -> PreparedImage:
    if fetched.status != "ok":
        return _failure(fetched.ref, fetched.error or fetched.status)
    digest = content_sha256(fetched.content)
    if not digest:
        return _failure(fetched.ref, "empty_image")
    content_type = _normalized_content_type(fetched.content_type)
    return PreparedImage(
        ref=fetched.ref,
        status="ok",
        content=fetched.content,
        content_type=content_type if content_type.startswith("image/") else "image/png",
        source_sha256=digest,
        normalized_sha256=digest,
        source_bytes=len(fetched.content),
        output_bytes=len(fetched.content),
    )


def prepare_image(
    fetched: MediaFetchResult,
    config: ImagePreprocessConfig | None = None,
) -> PreparedImage:
    config = config if type(config) is ImagePreprocessConfig else ImagePreprocessConfig()
    if fetched.status != "ok":
        return _failure(fetched.ref, fetched.error or fetched.status)
    source = fetched.content
    source_digest = content_sha256(source)
    if not source_digest:
        return _failure(fetched.ref, "empty_image")
    if not pillow_available():
        return _failure(fetched.ref, "preprocess_unavailable", source_sha256=source_digest, source_bytes=len(source))

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(source)) as opened:
                source_width, source_height = opened.size
                source_pixels = _pixel_count(source_width, source_height)
                if source_pixels <= 0:
                    return _failure(
                        fetched.ref,
                        "invalid_dimensions",
                        source_sha256=source_digest,
                        source_bytes=len(source),
                        source_width=source_width,
                        source_height=source_height,
                    )
                if source_pixels > config.max_input_pixels:
                    return _failure(
                        fetched.ref,
                        "input_pixels_exceeded",
                        source_sha256=source_digest,
                        source_bytes=len(source),
                        source_width=source_width,
                        source_height=source_height,
                    )

                source_format = str(opened.format or "").strip().upper()
                detected_type = _FORMAT_CONTENT_TYPES.get(source_format, "")
                frame_count = _frame_count(opened)
                animated = frame_count > 1
                orientation = _orientation(opened)
                claimed_type = _normalized_content_type(fetched.content_type)
                passthrough = (
                    not animated
                    and orientation == 1
                    and detected_type in _SAFE_PASSTHROUGH_TYPES
                    and claimed_type == detected_type
                    and source_pixels <= config.max_output_pixels
                    and max(source_width, source_height) <= config.max_dimension
                    and len(source) <= config.max_output_bytes
                )

                opened.seek(0)
                opened.load()
                if passthrough:
                    return PreparedImage(
                        ref=fetched.ref,
                        status="ok",
                        content=source,
                        content_type=detected_type,
                        source_sha256=source_digest,
                        normalized_sha256=source_digest,
                        source_bytes=len(source),
                        output_bytes=len(source),
                        source_width=source_width,
                        source_height=source_height,
                        width=source_width,
                        height=source_height,
                        frame_count=frame_count,
                        animated=False,
                        resized=False,
                        reencoded=False,
                    )

                image = ImageOps.exif_transpose(opened.copy())
                image = _white_rgb(image)
                image, initially_resized = _resize_to_limits(image, config)
                encoded = _encode_with_limit(image, config)
                if encoded is None:
                    return _failure(
                        fetched.ref,
                        "output_bytes_exceeded",
                        source_sha256=source_digest,
                        source_bytes=len(source),
                        source_width=source_width,
                        source_height=source_height,
                        frame_count=frame_count,
                        animated=animated,
                    )
                content, content_type, output_image, additionally_resized = encoded
                normalized_digest = content_sha256(content)
                if not normalized_digest:
                    return _failure(fetched.ref, "encode_error", source_sha256=source_digest, source_bytes=len(source))
                return PreparedImage(
                    ref=fetched.ref,
                    status="ok",
                    content=content,
                    content_type=content_type,
                    source_sha256=source_digest,
                    normalized_sha256=normalized_digest,
                    source_bytes=len(source),
                    output_bytes=len(content),
                    source_width=source_width,
                    source_height=source_height,
                    width=output_image.width,
                    height=output_image.height,
                    frame_count=frame_count,
                    animated=animated,
                    resized=initially_resized or additionally_resized,
                    reencoded=True,
                )
    except Image.DecompressionBombError:
        return _failure(fetched.ref, "input_pixels_exceeded", source_sha256=source_digest, source_bytes=len(source))
    except Image.DecompressionBombWarning:
        return _failure(fetched.ref, "input_pixels_exceeded", source_sha256=source_digest, source_bytes=len(source))
    except UnidentifiedImageError:
        return _failure(fetched.ref, "unsupported_image", source_sha256=source_digest, source_bytes=len(source))
    except (OSError, ValueError):
        return _failure(fetched.ref, "decode_error", source_sha256=source_digest, source_bytes=len(source))
    except Exception:
        return _failure(fetched.ref, "internal_error", source_sha256=source_digest, source_bytes=len(source))


def _failure(
    ref: MediaRef,
    error: str,
    *,
    source_sha256: str = "",
    source_bytes: int = 0,
    source_width: int = 0,
    source_height: int = 0,
    frame_count: int = 0,
    animated: bool = False,
) -> PreparedImage:
    return PreparedImage(
        ref=ref,
        status="error",
        source_sha256=source_sha256,
        source_bytes=max(0, int(source_bytes or 0)),
        source_width=max(0, int(source_width or 0)),
        source_height=max(0, int(source_height or 0)),
        frame_count=max(0, int(frame_count or 0)),
        animated=bool(animated),
        error=str(error or "internal_error"),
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


def _normalized_content_type(value: object) -> str:
    return str(value or "").split(";", 1)[0].strip().lower()


def _pixel_count(width: object, height: object) -> int:
    try:
        left = int(width)
        right = int(height)
    except (TypeError, ValueError, OverflowError):
        return 0
    if left <= 0 or right <= 0:
        return 0
    return left * right


def _frame_count(image: object) -> int:
    try:
        value = int(getattr(image, "n_frames", 1) or 1)
    except (TypeError, ValueError, OverflowError):
        value = 1
    return max(1, min(10_000, value))


def _orientation(image: object) -> int:
    try:
        value = int(image.getexif().get(_EXIF_ORIENTATION_TAG, 1) or 1)
    except Exception:
        return 1
    return value if value in range(1, 9) else 1


def _white_rgb(image: object):
    mode = str(getattr(image, "mode", "") or "")
    has_alpha = mode in {"RGBA", "LA"} or (
        mode == "P" and "transparency" in getattr(image, "info", {})
    )
    if not has_alpha:
        return image.convert("RGB")
    rgba = image.convert("RGBA")
    background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    background.alpha_composite(rgba)
    return background.convert("RGB")


def _resize_to_limits(image: object, config: ImagePreprocessConfig):
    width, height = image.size
    pixels = _pixel_count(width, height)
    scale = min(
        1.0,
        config.max_dimension / max(width, height),
        math.sqrt(config.max_output_pixels / pixels),
    )
    if scale >= 1.0:
        return image, False
    size = (
        max(1, int(math.floor(width * scale))),
        max(1, int(math.floor(height * scale))),
    )
    return image.resize(size, Image.Resampling.LANCZOS), True


def _low_color_image(image: object) -> bool:
    probe = image.copy()
    probe.thumbnail((256, 256), Image.Resampling.BILINEAR)
    return probe.getcolors(maxcolors=1024) is not None


def _encode_png(image: object) -> bytes:
    output = BytesIO()
    image.save(output, format="PNG", compress_level=6, optimize=False)
    return output.getvalue()


def _encode_jpeg(image: object, quality: int) -> bytes:
    output = BytesIO()
    image.save(
        output,
        format="JPEG",
        quality=quality,
        subsampling=0,
        optimize=False,
        progressive=False,
    )
    return output.getvalue()


def _encode_with_limit(
    image: object,
    config: ImagePreprocessConfig,
) -> tuple[bytes, str, object, bool] | None:
    working = image
    resized = False
    prefer_png = _low_color_image(working)
    qualities = tuple(dict.fromkeys((
        config.jpeg_quality,
        max(55, config.jpeg_quality - 10),
        max(45, config.jpeg_quality - 20),
    )))

    for attempt in range(7):
        if prefer_png:
            png = _encode_png(working)
            if len(png) <= config.max_output_bytes:
                return png, "image/png", working, resized
        smallest = b""
        for quality in qualities:
            candidate = _encode_jpeg(working, quality)
            smallest = candidate
            if len(candidate) <= config.max_output_bytes:
                return candidate, "image/jpeg", working, resized
        if not smallest or min(working.size) <= 16:
            return None
        ratio = math.sqrt(config.max_output_bytes / len(smallest)) * 0.92
        ratio = max(0.5, min(0.85, ratio))
        size = (
            max(1, int(math.floor(working.width * ratio))),
            max(1, int(math.floor(working.height * ratio))),
        )
        if size == working.size:
            return None
        working = working.resize(size, Image.Resampling.LANCZOS)
        resized = True
        prefer_png = _low_color_image(working)
    return None
