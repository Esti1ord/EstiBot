"""Invented-only semantic image payload size benchmark.

The default CLI is offline and performs no provider call. Live execution is
explicit, uses the canonical image route, and emits aggregate content-free
results only.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from io import BytesIO
import json
import math
import os
import random
import statistics
import time
from typing import Protocol

from . import config_utils, image_preprocess, media, media_fetch, vision

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover - covered by the fixed availability error
    Image = None
    ImageDraw = None
    ImageFont = None


SCHEMA = "ocr-semantic-payload-ablation-v1"
FIXTURE_ORDER = ("dense_text", "mixed_scene", "layout_arrow")
CONDITION_ORDER = ("C0", "C1", "C2")
REPEAT_COUNT = 2
EXPECTED_CALLS_PER_CONDITION = len(FIXTURE_ORDER) * REPEAT_COUNT
BENCHMARK_PROMPT = (
    "请精确抄录图片中所有大写字母-数字代码，并简短描述颜色、形状、"
    "左右或上下位置以及箭头方向。不要猜测看不清的内容。"
)
_FIXED_ERRORS = frozenset(
    {
        "none",
        "timeout",
        "http_error",
        "http_status",
        "invalid_json",
        "malformed_response",
        "missing_base_url",
        "missing_model",
        "missing_api_key_env",
        "missing_api_key",
        "empty_image",
        "internal_error",
        "live_unavailable",
        "preprocess_error",
        "unknown",
    }
)


@dataclass(frozen=True)
class PayloadCondition:
    name: str
    max_output_pixels: int
    max_output_bytes: int

    def preprocess_config(self) -> image_preprocess.ImagePreprocessConfig:
        return image_preprocess.ImagePreprocessConfig(
            max_input_pixels=24_000_000,
            max_output_pixels=self.max_output_pixels,
            max_dimension=8192,
            max_output_bytes=self.max_output_bytes,
            jpeg_quality=88,
        )


CONDITIONS = {
    "C0": PayloadCondition("C0", 8_000_000, 4_194_304),
    "C1": PayloadCondition("C1", 4_000_000, 2_097_152),
    "C2": PayloadCondition("C2", 2_000_000, 1_048_576),
}


@dataclass(frozen=True)
class FixtureSpec:
    name: str
    seed: int
    required_tokens: tuple[str, ...]
    required_visual_groups: tuple[tuple[str, ...], ...]
    forbidden_terms: tuple[str, ...]


FIXTURES = {
    "dense_text": FixtureSpec(
        "dense_text",
        731,
        ("ORCHID-731", "RIVER-204", "DELTA-619", "MANGO-482"),
        (),
        ("GHOST-000", "GREEN TRIANGLE", "绿色三角"),
    ),
    "mixed_scene": FixtureSpec(
        "mixed_scene",
        482,
        ("MANGO-482", "PINE-315"),
        (
            ("red", "红色", "红"),
            ("square", "rectangle", "方块", "矩形"),
            ("blue", "蓝色", "蓝"),
            ("circle", "圆形", "圆"),
            ("left", "左侧", "左边", "左"),
            ("right", "右侧", "右边", "右"),
        ),
        ("GHOST-000", "GREEN TRIANGLE", "绿色三角"),
    ),
    "layout_arrow": FixtureSpec(
        "layout_arrow",
        318,
        ("NORTH-318", "SOUTH-907"),
        (
            ("arrow", "箭头"),
            ("down", "downward", "points down", "向下"),
            ("top", "upper", "顶部", "上方"),
            ("bottom", "lower", "底部"),
        ),
        ("GHOST-000", "LEFT ARROW", "向左箭头"),
    ),
}


@dataclass(frozen=True)
class QualityScore:
    required_token_count: int
    found_token_count: int
    required_visual_count: int
    found_visual_count: int
    forbidden_hit_count: int


@dataclass(frozen=True)
class CallObservation:
    fixture: str
    condition: str
    repeat: int
    success: bool
    error: str
    duration_ms: int
    payload_bytes: int
    payload_pixels: int
    score: QualityScore


class BenchmarkInvoker(Protocol):
    def __call__(
        self,
        provider: vision.VisionProvider,
        prepared: image_preprocess.PreparedImage,
        fixture: str,
        condition: str,
        repeat: int,
    ) -> tuple[media.MediaRecognition, int]: ...


class BenchmarkError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code if code in _FIXED_ERRORS else "unknown"


def call_schedule() -> tuple[tuple[str, int, str], ...]:
    schedule: list[tuple[str, int, str]] = []
    for fixture in FIXTURE_ORDER:
        for repeat in range(REPEAT_COUNT):
            order = CONDITION_ORDER if repeat == 0 else tuple(reversed(CONDITION_ORDER))
            schedule.extend((fixture, repeat, condition) for condition in order)
    return tuple(schedule)


def build_fixture(name: str) -> media_fetch.MediaFetchResult:
    spec = FIXTURES.get(str(name))
    if spec is None or Image is None or ImageDraw is None or ImageFont is None:
        raise BenchmarkError("preprocess_error")
    width, height = 3200, 2400
    pixels = random.Random(spec.seed).randbytes(width * height * 3)
    image = Image.frombytes("RGB", (width, height), pixels)
    draw = ImageDraw.Draw(image)
    font = _font(92)
    small_font = _font(72)
    if spec.name == "dense_text":
        draw.rectangle((180, 160, 3020, 920), fill="white")
        draw.text((260, 240), "ORCHID-731  RIVER-204", font=font, fill="black")
        draw.text((260, 500), "DELTA-619  MANGO-482", font=font, fill="black")
    elif spec.name == "mixed_scene":
        draw.rectangle((180, 120, 3020, 650), fill="white")
        draw.text((260, 210), "MANGO-482  PINE-315", font=font, fill="black")
        draw.rectangle((350, 980, 1250, 1880), fill="red")
        draw.ellipse((1950, 980, 2850, 1880), fill="blue")
        draw.text((570, 2000), "LEFT", font=small_font, fill="white")
        draw.text((2180, 2000), "RIGHT", font=small_font, fill="white")
    else:
        draw.rectangle((420, 130, 2780, 700), fill="white")
        draw.rectangle((420, 1700, 2780, 2270), fill="white")
        draw.text((800, 270), "NORTH-318", font=font, fill="black")
        draw.text((800, 1840), "SOUTH-907", font=font, fill="black")
        draw.rectangle((1510, 720, 1690, 1420), fill="yellow")
        draw.polygon(((1250, 1320), (1950, 1320), (1600, 1690)), fill="yellow")
    encoded = BytesIO()
    image.save(encoded, format="JPEG", quality=96, subsampling=1)
    return media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=FIXTURE_ORDER.index(spec.name), type="image"),
        status="ok",
        content=encoded.getvalue(),
        content_type="image/jpeg",
    )


def prepare_fixture_conditions(
    fixture: media_fetch.MediaFetchResult,
) -> dict[str, image_preprocess.PreparedImage]:
    prepared: dict[str, image_preprocess.PreparedImage] = {}
    for name in CONDITION_ORDER:
        item = image_preprocess.prepare_image(fixture, CONDITIONS[name].preprocess_config())
        if item.status != "ok":
            raise BenchmarkError("preprocess_error")
        prepared[name] = item
    return prepared


def score_provider_text(fixture: str, text: object) -> QualityScore:
    spec = FIXTURES.get(str(fixture))
    if spec is None or type(text) is not str:
        return QualityScore(0, 0, 0, 0, 0)
    normalized = " ".join(text[:4000].upper().split())
    found_tokens = sum(1 for token in spec.required_tokens if token in normalized)
    folded = normalized.casefold()
    found_visual = sum(
        1
        for group in spec.required_visual_groups
        if any(term.casefold() in folded for term in group)
    )
    forbidden = sum(1 for term in spec.forbidden_terms if term.casefold() in folded)
    return QualityScore(
        required_token_count=len(spec.required_tokens),
        found_token_count=found_tokens,
        required_visual_count=len(spec.required_visual_groups),
        found_visual_count=found_visual,
        forbidden_hit_count=forbidden,
    )


def offline_result() -> dict[str, object]:
    summaries: dict[str, dict[str, int]] = {
        name: {
            "max_output_pixels": CONDITIONS[name].max_output_pixels,
            "max_output_bytes": CONDITIONS[name].max_output_bytes,
            "minimum_payload_bytes": 0,
            "median_payload_bytes": 0,
            "maximum_payload_bytes": 0,
            "median_payload_pixels": 0,
        }
        for name in CONDITION_ORDER
    }
    payloads = {name: [] for name in CONDITION_ORDER}
    pixels = {name: [] for name in CONDITION_ORDER}
    for fixture_name in FIXTURE_ORDER:
        prepared = prepare_fixture_conditions(build_fixture(fixture_name))
        for condition, item in prepared.items():
            payloads[condition].append(item.output_bytes)
            pixels[condition].append(item.width * item.height)
    for condition in CONDITION_ORDER:
        values = sorted(payloads[condition])
        summaries[condition].update(
            minimum_payload_bytes=values[0],
            median_payload_bytes=int(statistics.median(values)),
            maximum_payload_bytes=values[-1],
            median_payload_pixels=int(statistics.median(pixels[condition])),
        )
    return {
        "schema": SCHEMA,
        "status": "offline_ready",
        "mode": "offline",
        "fixture_count": len(FIXTURE_ORDER),
        "condition_order": list(CONDITION_ORDER),
        "repeat_count": REPEAT_COUNT,
        "scheduled_live_calls": len(call_schedule()),
        "provider_calls": 0,
        "conditions": summaries,
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "provider_identity_hidden": True,
        "persistent": False,
        "network_calls": 0,
        "onebot_calls": 0,
        "qq_send_calls": 0,
    }


def run_benchmark(
    provider: vision.VisionProvider,
    *,
    invoker: BenchmarkInvoker | None = None,
) -> dict[str, object]:
    invoke = invoker or _invoke_provider
    observations: list[CallObservation] = []
    fixtures: dict[str, dict[str, image_preprocess.PreparedImage]] = {}
    for fixture_name in FIXTURE_ORDER:
        fixtures[fixture_name] = prepare_fixture_conditions(build_fixture(fixture_name))
    for fixture_name, repeat, condition in call_schedule():
        prepared = fixtures[fixture_name][condition]
        recognized, duration_ms = invoke(
            provider,
            prepared,
            fixture_name,
            condition,
            repeat,
        )
        success = recognized.status == "ok" and bool(str(recognized.text or "").strip())
        score = score_provider_text(fixture_name, recognized.text if success else "")
        observations.append(
            CallObservation(
                fixture=fixture_name,
                condition=condition,
                repeat=repeat,
                success=success,
                error=_fixed_error(recognized.error if not success else ""),
                duration_ms=max(0, int(duration_ms)),
                payload_bytes=prepared.output_bytes,
                payload_pixels=prepared.width * prepared.height,
                score=score,
            )
        )
    return _aggregate_observations(observations)


def run_live() -> dict[str, object]:
    return run_benchmark(_live_provider_from_env())


def _aggregate_observations(
    observations: list[CallObservation],
) -> dict[str, object]:
    by_condition = {
        condition: [item for item in observations if item.condition == condition]
        for condition in CONDITION_ORDER
    }
    control_payload = _median(item.payload_bytes for item in by_condition["C0"])
    control_latency = {
        (item.fixture, item.repeat): item.duration_ms for item in by_condition["C0"]
    }
    conditions: dict[str, dict[str, object]] = {}
    treatment_pass: dict[str, bool] = {}
    for condition in CONDITION_ORDER:
        items = by_condition[condition]
        calls = len(items)
        successes = sum(1 for item in items if item.success)
        token_required = sum(item.score.required_token_count for item in items)
        token_found = sum(item.score.found_token_count for item in items)
        visual_required = sum(item.score.required_visual_count for item in items)
        visual_found = sum(item.score.found_visual_count for item in items)
        forbidden_hits = sum(item.score.forbidden_hit_count for item in items)
        payload_median = _median(item.payload_bytes for item in items)
        latency_values = [item.duration_ms for item in items]
        token_recall = _ratio(token_found, token_required)
        visual_recall = _ratio(visual_found, visual_required)
        payload_reduction = (
            0.0 if condition == "C0" else _reduction(payload_median, control_payload)
        )
        paired_reductions = [
            _reduction(item.duration_ms, control_latency[(item.fixture, item.repeat)])
            for item in items
            if condition != "C0" and (item.fixture, item.repeat) in control_latency
        ]
        paired_latency_reduction = (
            0.0 if condition == "C0" else _median_float(paired_reductions)
        )
        errors: dict[str, int] = {}
        for item in items:
            if not item.success:
                errors[item.error] = errors.get(item.error, 0) + 1
        passed = bool(
            condition != "C0"
            and calls == EXPECTED_CALLS_PER_CONDITION
            and successes == calls
            and token_recall == 1.0
            and visual_recall == 1.0
            and forbidden_hits == 0
            and payload_reduction >= 0.50
            and paired_latency_reduction >= 0.10
        )
        if condition != "C0":
            treatment_pass[condition] = passed
        conditions[condition] = {
            "calls": calls,
            "successes": successes,
            "errors": dict(sorted(errors.items())),
            "latency_ms": _latency_summary(latency_values),
            "median_payload_bytes": payload_median,
            "median_payload_pixels": _median(item.payload_pixels for item in items),
            "payload_reduction_vs_c0": round(payload_reduction, 4),
            "paired_median_latency_reduction_vs_c0": round(
                paired_latency_reduction, 4
            ),
            "token_required": token_required,
            "token_found": token_found,
            "token_recall": round(token_recall, 4),
            "visual_required": visual_required,
            "visual_found": visual_found,
            "visual_recall": round(visual_recall, 4),
            "forbidden_hits": forbidden_hits,
            "gate_passed": passed,
        }
    selected = "C2" if treatment_pass.get("C2") else "C1" if treatment_pass.get("C1") else "none"
    return {
        "schema": SCHEMA,
        "status": "benchmark_passed" if selected != "none" else "benchmark_gate_failed",
        "mode": "live",
        "condition_order": list(CONDITION_ORDER),
        "fixture_count": len(FIXTURE_ORDER),
        "repeat_count": REPEAT_COUNT,
        "provider_calls": len(observations),
        "network_calls": len(observations),
        "conditions": conditions,
        "selected_condition": selected,
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "provider_identity_hidden": True,
        "persistent": False,
        "onebot_calls": 0,
        "qq_send_calls": 0,
    }


def live_provider_from_env() -> vision.VisionProvider:
    """Build the canonical ready primary image route without exposing identity."""

    return _live_provider_from_env()


def _live_provider_from_env() -> vision.VisionProvider:
    from .model_routing import load_model_routing_config

    config = load_model_routing_config()
    if not config_utils.parse_bool(os.getenv("OCR_EXTERNAL_PROVIDER_ALLOWED", "false")):
        raise BenchmarkError("live_unavailable")
    if vision.normalize_vision_provider_kind(config.primary_image_provider) != "openai_compatible":
        raise BenchmarkError("live_unavailable")
    if not (
        config.primary_image_model
        and config.primary_image_base_url
        and config.primary_image_api_key_env
        and os.getenv(config.primary_image_api_key_env, "").strip()
    ):
        raise BenchmarkError("live_unavailable")
    timeout = _bounded_timeout(os.getenv("OCR_PROVIDER_TIMEOUT", "30"))
    max_chars = _bounded_int(os.getenv("OCR_MAX_RESULT_CHARS", "800"), 1, 4000, 800)
    return vision.build_vision_provider(
        config.primary_image_provider,
        model=config.primary_image_model,
        base_url=config.primary_image_base_url,
        api_key_env=config.primary_image_api_key_env,
        timeout=timeout,
        max_result_chars=max_chars,
    )


def _invoke_provider(
    provider: vision.VisionProvider,
    prepared: image_preprocess.PreparedImage,
    fixture: str,
    condition: str,
    repeat: int,
) -> tuple[media.MediaRecognition, int]:
    del fixture, condition, repeat
    started = time.monotonic()
    result = provider.recognize_image(
        prepared.to_fetch_result(),
        prompt=BENCHMARK_PROMPT,
    )
    duration_ms = max(0, int((time.monotonic() - started) * 1000))
    return result, duration_ms


def _font(size: int):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except (OSError, ValueError):
        return ImageFont.load_default()


def _fixed_error(value: object) -> str:
    error = str(value or "none").strip().lower()
    return error if error in _FIXED_ERRORS else "unknown"


def _bounded_timeout(value: object) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        parsed = 30.0
    if not math.isfinite(parsed) or parsed <= 0:
        parsed = 30.0
    return max(1.0, min(30.0, parsed))


def _bounded_int(
    value: object,
    minimum: int,
    maximum: int,
    default: int,
) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _ratio(numerator: int, denominator: int) -> float:
    return 1.0 if denominator == 0 else numerator / denominator


def _median(values) -> int:
    materialized = list(values)
    return int(statistics.median(materialized)) if materialized else 0


def _median_float(values) -> float:
    materialized = list(values)
    return float(statistics.median(materialized)) if materialized else 0.0


def _reduction(treatment: float, control: float) -> float:
    if control <= 0:
        return 0.0
    return (control - treatment) / control


def _latency_summary(values: list[int]) -> dict[str, int]:
    if not values:
        return {"p50": 0, "p90": 0, "max": 0}
    ordered = sorted(max(0, int(value)) for value in values)
    return {
        "p50": ordered[math.ceil(len(ordered) * 0.50) - 1],
        "p90": ordered[math.ceil(len(ordered) * 0.90) - 1],
        "max": ordered[-1],
    }


def canonical_bytes(payload: dict[str, object]) -> bytes:
    return (
        json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    ).encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Invented-only OCR semantic payload size benchmark."
    )
    parser.add_argument("--live", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        result = run_live() if arguments.live else offline_result()
    except BenchmarkError as exc:
        result = {
            "schema": SCHEMA,
            "status": f"benchmark_error:{exc.code}",
            "mode": "live" if arguments.live else "offline",
            "production_unchanged": True,
            "content_hidden": True,
            "identifiers_hidden": True,
            "provider_identity_hidden": True,
            "persistent": False,
            "onebot_calls": 0,
            "qq_send_calls": 0,
        }
        print(canonical_bytes(result).decode(), end="")
        return 2
    except Exception:
        result = {
            "schema": SCHEMA,
            "status": "benchmark_error:unknown",
            "mode": "live" if arguments.live else "offline",
            "production_unchanged": True,
            "content_hidden": True,
            "identifiers_hidden": True,
            "provider_identity_hidden": True,
            "persistent": False,
            "onebot_calls": 0,
            "qq_send_calls": 0,
        }
        print(canonical_bytes(result).decode(), end="")
        return 2
    print(canonical_bytes(result).decode(), end="")
    if arguments.live and result.get("status") != "benchmark_passed":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
