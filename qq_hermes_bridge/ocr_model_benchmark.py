"""Invented-only semantic OCR model-only latency/quality ablation."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from io import BytesIO
import math
import os
from pathlib import Path
import random
import statistics
import time
from typing import Protocol

from . import (
    config_utils,
    image_preprocess,
    media,
    media_fetch,
    ocr_payload_benchmark,
    vision,
)

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    Image = None
    ImageDraw = None
    ImageFont = None


SCHEMA = "ocr-semantic-model-ablation-v1"
CONDITION_ORDER = ("M0", "M1")
FIXTURE_ORDER = (
    "schedule_board",
    "network_diagram",
    "weather_cards",
    "inventory_table",
    "rotated_labels",
    "noisy_scene",
)
REPEAT_COUNT = 2
EXPECTED_CALLS_PER_CONDITION = len(FIXTURE_ORDER) * REPEAT_COUNT
EXPECTED_TOTAL_CALLS = EXPECTED_CALLS_PER_CONDITION * len(CONDITION_ORDER)
MIN_TEXT_RECALL = 0.97
MIN_VISUAL_RECALL = 0.90
MIN_PAIRED_LATENCY_REDUCTION = 0.20
MAX_COMPARE_CHARS = 4000
CJK_FONT_PATH = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
CJK_FONT_INDEX = 2
CONTROL_MAX_INPUT_PIXELS = 24_000_000
CONTROL_MAX_OUTPUT_PIXELS = 8_000_000
CONTROL_MAX_DIMENSION = 8192
CONTROL_MAX_OUTPUT_BYTES = 4_194_304
CONTROL_JPEG_QUALITY = 88
_FIXED_ERRORS = frozenset({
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
    "control_mismatch",
    "preprocess_error",
    "font_unavailable",
    "unknown",
})


@dataclass(frozen=True)
class ModelFixture:
    name: str
    seed: int
    required_text: tuple[str, ...]
    required_visual_groups: tuple[tuple[str, ...], ...]
    forbidden_terms: tuple[str, ...]
    late_sentinel: str


FIXTURES = {
    "schedule_board": ModelFixture(
        "schedule_board",
        27101,
        ("晨星排期", "周三 09:40", "南楼集合", "SCHED-741", "LATE-913"),
        (
            ("schedule", "calendar", "排期", "日程", "时间表"),
            ("bottom right", "lower right", "右下", "右下角"),
        ),
        ("GHOST-000", "北楼集合", "10:30"),
        "LATE-913",
    ),
    "network_diagram": ModelFixture(
        "network_diagram",
        27102,
        ("NODE-A17", "NODE-B42", "NODE-C86", "EDGE-529"),
        (
            ("arrow", "directed", "箭头", "有向"),
            ("red", "红色", "红"),
            ("blue", "蓝色", "蓝"),
            ("green", "绿色", "绿"),
            ("left", "左侧", "左边", "左"),
            ("right", "右侧", "右边", "右"),
        ),
        ("GHOST-000", "NODE-D99", "yellow", "黄色"),
        "EDGE-529",
    ),
    "weather_cards": ModelFixture(
        "weather_cards",
        27103,
        ("晴 28", "雨 19", "WIND-604", "NIGHT-337"),
        (
            ("sun", "sunny", "晴", "太阳"),
            ("rain", "rainy", "雨", "下雨"),
            ("upper", "top", "上方", "上面"),
            ("lower", "bottom", "下方", "下面"),
            ("yellow", "黄色", "黄"),
            ("blue", "蓝色", "蓝"),
        ),
        ("GHOST-000", "snow", "下雪", "31"),
        "NIGHT-337",
    ),
    "inventory_table": ModelFixture(
        "inventory_table",
        27104,
        ("青柠水", "麦香包", "12", "7", "合计 19", "INV-482"),
        (("table", "inventory", "表格", "清单", "库存"),),
        ("GHOST-000", "咖啡", "合计 20"),
        "INV-482",
    ),
    "rotated_labels": ModelFixture(
        "rotated_labels",
        27105,
        ("SHIP-351", "CARGO-862", "DOCK-417"),
        (
            ("rotated", "tilted", "slanted", "旋转", "倾斜"),
            ("clockwise", "顺时针", "向右倾斜"),
            ("counterclockwise", "逆时针", "向左倾斜"),
        ),
        ("GHOST-000", "VERTICAL-999"),
        "DOCK-417",
    ),
    "noisy_scene": ModelFixture(
        "noisy_scene",
        27106,
        ("SCENE-728", "MARK-165", "FINAL-904"),
        (
            ("purple", "紫色", "紫"),
            ("circle", "圆形", "圆"),
            ("orange", "橙色", "橙"),
            ("triangle", "三角形", "三角"),
            ("above", "upper", "上方", "上面"),
            ("below", "lower", "下方", "下面"),
        ),
        ("GHOST-000", "green square", "绿色方块"),
        "FINAL-904",
    ),
}


@dataclass(frozen=True)
class ModelScore:
    required_text_count: int
    found_text_count: int
    required_visual_count: int
    found_visual_count: int
    forbidden_hit_count: int
    late_sentinel_found: bool


@dataclass(frozen=True)
class ModelObservation:
    fixture: str
    condition: str
    repeat: int
    success: bool
    error: str
    duration_ms: int
    returned_chars: int
    payload_bytes: int
    payload_pixels: int
    score: ModelScore


class ModelInvoker(Protocol):
    def __call__(
        self,
        provider: vision.VisionProvider,
        prepared: image_preprocess.PreparedImage,
        prompt: str,
        fixture: str,
        condition: str,
        repeat: int,
    ) -> tuple[media.MediaRecognition, int]: ...


class ModelBenchmarkError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _FIXED_ERRORS else "unknown"
        super().__init__(safe)
        self.code = safe


def control_preprocess_config() -> image_preprocess.ImagePreprocessConfig:
    return image_preprocess.ImagePreprocessConfig(
        max_input_pixels=CONTROL_MAX_INPUT_PIXELS,
        max_output_pixels=CONTROL_MAX_OUTPUT_PIXELS,
        max_dimension=CONTROL_MAX_DIMENSION,
        max_output_bytes=CONTROL_MAX_OUTPUT_BYTES,
        jpeg_quality=CONTROL_JPEG_QUALITY,
    )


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
        raise ModelBenchmarkError("preprocess_error")
    if not CJK_FONT_PATH.is_file():
        raise ModelBenchmarkError("font_unavailable")

    width, height = 3200, 2400
    background = random.Random(spec.seed).randbytes(width * height * 3)
    image = Image.frombytes("RGB", (width, height), background)
    draw = ImageDraw.Draw(image)
    large = _font(96)
    medium = _font(68)
    small = _font(52)

    if spec.name == "schedule_board":
        draw.rounded_rectangle((180, 120, 3020, 2260), radius=42, fill="white")
        draw.text((320, 250), "晨星排期", font=large, fill="black")
        rows = ("周三 09:40", "南楼集合", "SCHED-741")
        for index, row in enumerate(rows):
            top = 720 + index * 360
            draw.text((420, top), row, font=medium, fill="black")
        draw.text((2380, 2030), "LATE-913", font=small, fill="black")
    elif spec.name == "network_diagram":
        draw.rounded_rectangle((140, 140, 3060, 2260), radius=36, fill="white")
        nodes = (
            ((420, 850, 1120, 1450), "NODE-A17", "red"),
            ((1300, 300, 2000, 900), "NODE-B42", "blue"),
            ((2180, 1050, 2880, 1650), "NODE-C86", "green"),
        )
        for bounds, label, color in nodes:
            draw.ellipse(bounds, fill=color)
            draw.text((bounds[0] + 80, bounds[1] + 245), label, font=small, fill="white")
        _arrow(draw, (1120, 1100), (1400, 760), "black")
        _arrow(draw, (1980, 780), (2300, 1120), "black")
        draw.text((2380, 2030), "EDGE-529", font=small, fill="black")
    elif spec.name == "weather_cards":
        draw.rounded_rectangle((140, 140, 3060, 2260), radius=36, fill="white")
        draw.rounded_rectangle((320, 300, 1480, 1120), radius=50, fill=(255, 248, 210))
        draw.ellipse((610, 430, 940, 760), fill="yellow")
        draw.text((500, 840), "晴 28", font=medium, fill="black")
        draw.rounded_rectangle((1720, 300, 2880, 1120), radius=50, fill=(220, 240, 255))
        draw.ellipse((2010, 430, 2340, 680), fill="blue")
        for x in (2050, 2170, 2290):
            draw.line((x, 700, x - 50, 870), fill="blue", width=22)
        draw.text((1900, 840), "雨 19", font=medium, fill="black")
        draw.text((430, 1620), "WIND-604", font=medium, fill="black")
        draw.text((2260, 2020), "NIGHT-337", font=small, fill="black")
    elif spec.name == "inventory_table":
        draw.rectangle((250, 130, 2950, 2270), fill="white")
        draw.text((980, 250), "库存清单", font=large, fill="black")
        columns = (420, 1620, 2300, 2780)
        for x in columns:
            draw.line((x, 650, x, 1920), fill="black", width=8)
        for y in (650, 1000, 1350, 1700, 1920):
            draw.line((420, y, 2780, y), fill="black", width=8)
        rows = (
            ("青柠水", "12"),
            ("麦香包", "7"),
            ("合计", "19"),
        )
        for index, (label, amount) in enumerate(rows):
            top = 750 + index * 350
            draw.text((560, top), label, font=medium, fill="black")
            draw.text((2050, top), amount, font=medium, fill="black")
        draw.text((2240, 2070), "INV-482", font=small, fill="black")
    elif spec.name == "rotated_labels":
        left = _label_panel("SHIP-351", 1050, 480, large).rotate(
            14, expand=True, fillcolor="white"
        )
        right = _label_panel("CARGO-862", 1050, 480, large).rotate(
            -14, expand=True, fillcolor="white"
        )
        image.paste(left, (120, 690))
        image.paste(right, (1780, 690))
        draw.rectangle((2180, 1960, 2990, 2250), fill="white")
        draw.text((2260, 2020), "DOCK-417", font=small, fill="black")
    else:
        draw.rounded_rectangle((180, 120, 3020, 2260), radius=42, fill=(245, 245, 245))
        draw.text((300, 250), "SCENE-728", font=large, fill="black")
        draw.ellipse((500, 620, 1350, 1470), fill="purple")
        draw.polygon(((2180, 620), (2840, 1470), (1520, 1470)), fill="orange")
        draw.text((500, 1650), "MARK-165", font=medium, fill="black")
        draw.text((2300, 2060), "FINAL-904", font=small, fill="black")

    encoded = BytesIO()
    image.save(encoded, format="JPEG", quality=96, subsampling=1)
    return media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=FIXTURE_ORDER.index(spec.name), type="image"),
        status="ok",
        content=encoded.getvalue(),
        content_type="image/jpeg",
    )


def prepare_fixture(
    fixture: media_fetch.MediaFetchResult,
) -> image_preprocess.PreparedImage:
    prepared = image_preprocess.prepare_image(fixture, control_preprocess_config())
    if prepared.status != "ok":
        raise ModelBenchmarkError("preprocess_error")
    return prepared


def score_provider_output(fixture: str, value: object) -> ModelScore:
    spec = FIXTURES.get(str(fixture))
    if spec is None or type(value) is not str:
        return ModelScore(0, 0, 0, 0, 0, False)
    normalized = " ".join(value[:MAX_COMPARE_CHARS].upper().split())
    folded = normalized.casefold()
    found_text = sum(
        1 for expected in spec.required_text if expected.upper() in normalized
    )
    found_visual = sum(
        1
        for group in spec.required_visual_groups
        if any(term.casefold() in folded for term in group)
    )
    forbidden = sum(
        1 for term in spec.forbidden_terms if term.casefold() in folded
    )
    return ModelScore(
        required_text_count=len(spec.required_text),
        found_text_count=found_text,
        required_visual_count=len(spec.required_visual_groups),
        found_visual_count=found_visual,
        forbidden_hit_count=forbidden,
        late_sentinel_found=spec.late_sentinel.upper() in normalized,
    )


def offline_result() -> dict[str, object]:
    payload_bytes: list[int] = []
    payload_pixels: list[int] = []
    for fixture in FIXTURE_ORDER:
        prepared = prepare_fixture(build_fixture(fixture))
        payload_bytes.append(prepared.output_bytes)
        payload_pixels.append(prepared.width * prepared.height)
    return {
        "schema": SCHEMA,
        "status": "offline_ready",
        "mode": "offline",
        "condition_order": list(CONDITION_ORDER),
        "fixture_count": len(FIXTURE_ORDER),
        "repeat_count": REPEAT_COUNT,
        "scheduled_live_calls": len(call_schedule()),
        "payload": {
            "max_output_pixels": CONTROL_MAX_OUTPUT_PIXELS,
            "max_output_bytes": CONTROL_MAX_OUTPUT_BYTES,
            "minimum_bytes": min(payload_bytes),
            "median_bytes": int(statistics.median(payload_bytes)),
            "maximum_bytes": max(payload_bytes),
            "median_pixels": int(statistics.median(payload_pixels)),
        },
        "provider_calls": 0,
        "network_calls": 0,
        "onebot_calls": 0,
        "qq_send_calls": 0,
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "provider_identity_hidden": True,
        "persistent": False,
    }


def run_benchmark(
    providers: dict[str, vision.VisionProvider],
    *,
    prompt: str,
    invoker: ModelInvoker | None = None,
) -> dict[str, object]:
    if type(providers) is not dict or tuple(providers) != CONDITION_ORDER:
        raise ModelBenchmarkError("control_mismatch")
    if type(prompt) is not str or not prompt.strip():
        raise ModelBenchmarkError("control_mismatch")
    invoke = invoker or _invoke_provider
    prepared = {
        fixture: prepare_fixture(build_fixture(fixture))
        for fixture in FIXTURE_ORDER
    }
    observations: list[ModelObservation] = []
    for fixture, repeat, condition in call_schedule():
        item = prepared[fixture]
        recognized, duration_ms = invoke(
            providers[condition],
            item,
            prompt,
            fixture,
            condition,
            repeat,
        )
        output = _combined_output(recognized)
        success = recognized.status == "ok" and bool(output)
        observations.append(
            ModelObservation(
                fixture=fixture,
                condition=condition,
                repeat=repeat,
                success=success,
                error=_fixed_error(recognized.error if not success else ""),
                duration_ms=max(0, int(duration_ms)),
                returned_chars=len(output) if success else 0,
                payload_bytes=item.output_bytes,
                payload_pixels=item.width * item.height,
                score=score_provider_output(fixture, output if success else ""),
            )
        )
    return _aggregate(observations)


def live_conditions_from_env() -> tuple[dict[str, vision.VisionProvider], str]:
    from .model_routing import load_model_routing_config

    primary = ocr_payload_benchmark.live_provider_from_env()
    config = load_model_routing_config()
    prompt = os.getenv("OCR_IMAGE_PROMPT", vision.DEFAULT_IMAGE_PROMPT).strip()
    if not prompt:
        prompt = vision.DEFAULT_IMAGE_PROMPT
    _validate_preprocess_control()
    providers = _validate_and_clone_conditions(
        primary,
        secondary_enabled=config.fallback_image_enabled,
        secondary_provider=config.fallback_image_provider,
        secondary_model=config.fallback_image_model,
        secondary_base_url=config.fallback_image_base_url,
        secondary_api_key_env=config.fallback_image_api_key_env,
    )
    return providers, prompt


def _validate_and_clone_conditions(
    primary: vision.VisionProvider,
    *,
    secondary_enabled: object,
    secondary_provider: object,
    secondary_model: object,
    secondary_base_url: object,
    secondary_api_key_env: object,
) -> dict[str, vision.VisionProvider]:
    if not isinstance(primary, vision.OpenAICompatibleVisionProvider):
        raise ModelBenchmarkError("control_mismatch")
    if secondary_enabled is not True:
        raise ModelBenchmarkError("control_mismatch")
    if vision.normalize_vision_provider_kind(secondary_provider) != "openai_compatible":
        raise ModelBenchmarkError("control_mismatch")
    model = secondary_model if type(secondary_model) is str else ""
    base_url = secondary_base_url if type(secondary_base_url) is str else ""
    key_env = secondary_api_key_env if type(secondary_api_key_env) is str else ""
    model = model.strip()
    key_env = key_env.strip()
    if not model or not key_env or not os.getenv(key_env, "").strip():
        raise ModelBenchmarkError("control_mismatch")
    if model.casefold() == str(primary.model or "").strip().casefold():
        raise ModelBenchmarkError("control_mismatch")
    if (
        vision.normalize_chat_completions_url(base_url)
        != vision.normalize_chat_completions_url(primary.base_url)
    ):
        raise ModelBenchmarkError("control_mismatch")
    if key_env != str(primary.api_key_env or "").strip():
        raise ModelBenchmarkError("control_mismatch")
    if primary.max_output_tokens != 0:
        raise ModelBenchmarkError("control_mismatch")

    candidate = replace(primary, model=model)
    fields = ("base_url", "api_key_env", "timeout", "max_result_chars", "max_output_tokens", "name")
    if any(getattr(candidate, field) != getattr(primary, field) for field in fields):
        raise ModelBenchmarkError("control_mismatch")
    return {"M0": primary, "M1": candidate}


def _validate_preprocess_control() -> None:
    expected = {
        "OCR_PREPROCESS_MAX_INPUT_PIXELS": CONTROL_MAX_INPUT_PIXELS,
        "OCR_PREPROCESS_MAX_OUTPUT_PIXELS": CONTROL_MAX_OUTPUT_PIXELS,
        "OCR_PREPROCESS_MAX_DIMENSION": CONTROL_MAX_DIMENSION,
        "OCR_PREPROCESS_MAX_BYTES": CONTROL_MAX_OUTPUT_BYTES,
        "OCR_PREPROCESS_JPEG_QUALITY": CONTROL_JPEG_QUALITY,
    }
    if not config_utils.parse_bool(os.getenv("OCR_PREPROCESS_ENABLED", "true")):
        raise ModelBenchmarkError("control_mismatch")
    for name, value in expected.items():
        raw = os.getenv(name)
        if raw is None or raw.strip() == "":
            continue
        try:
            parsed = int(raw)
        except (TypeError, ValueError, OverflowError):
            raise ModelBenchmarkError("control_mismatch")
        if parsed != value:
            raise ModelBenchmarkError("control_mismatch")


def run_live() -> dict[str, object]:
    providers, prompt = live_conditions_from_env()
    return run_benchmark(providers, prompt=prompt)


def _aggregate(observations: list[ModelObservation]) -> dict[str, object]:
    by_condition = {
        condition: [item for item in observations if item.condition == condition]
        for condition in CONDITION_ORDER
    }
    control_latency = {
        (item.fixture, item.repeat): item.duration_ms for item in by_condition["M0"]
    }
    fixture_counts: dict[str, dict[str, dict[str, int]]] = {}
    for index, fixture in enumerate(FIXTURE_ORDER):
        alias = f"F{index}"
        fixture_counts[alias] = {}
        for condition in CONDITION_ORDER:
            items = [
                item for item in by_condition[condition] if item.fixture == fixture
            ]
            fixture_counts[alias][condition] = {
                "text_required": sum(item.score.required_text_count for item in items),
                "text_found": sum(item.score.found_text_count for item in items),
                "visual_required": sum(item.score.required_visual_count for item in items),
                "visual_found": sum(item.score.found_visual_count for item in items),
                "forbidden_hits": sum(item.score.forbidden_hit_count for item in items),
                "late_sentinels_found": sum(
                    1 for item in items if item.score.late_sentinel_found
                ),
            }

    conditions: dict[str, dict[str, object]] = {}
    for condition in CONDITION_ORDER:
        items = by_condition[condition]
        errors: dict[str, int] = {}
        for item in items:
            if not item.success:
                errors[item.error] = errors.get(item.error, 0) + 1
        text_required = sum(item.score.required_text_count for item in items)
        text_found = sum(item.score.found_text_count for item in items)
        visual_required = sum(item.score.required_visual_count for item in items)
        visual_found = sum(item.score.found_visual_count for item in items)
        conditions[condition] = {
            "calls": len(items),
            "successes": sum(1 for item in items if item.success),
            "errors": dict(sorted(errors.items())),
            "latency_ms": _latency_summary([item.duration_ms for item in items]),
            "returned_chars": _latency_summary([item.returned_chars for item in items]),
            "median_payload_bytes": _median(item.payload_bytes for item in items),
            "median_payload_pixels": _median(item.payload_pixels for item in items),
            "text_required": text_required,
            "text_found": text_found,
            "text_recall": round(_ratio(text_found, text_required), 4),
            "visual_required": visual_required,
            "visual_found": visual_found,
            "visual_recall": round(_ratio(visual_found, visual_required), 4),
            "forbidden_hits": sum(item.score.forbidden_hit_count for item in items),
            "late_sentinels_found": sum(
                1 for item in items if item.score.late_sentinel_found
            ),
        }

    control = conditions["M0"]
    candidate = conditions["M1"]
    paired_reduction = _median_float(
        _reduction(item.duration_ms, control_latency[(item.fixture, item.repeat)])
        for item in by_condition["M1"]
    )
    per_fixture_noninferior = all(
        values["M1"]["text_found"] >= values["M0"]["text_found"]
        and values["M1"]["visual_found"] >= values["M0"]["visual_found"]
        for values in fixture_counts.values()
    )
    expected_sentinels = EXPECTED_CALLS_PER_CONDITION
    passed = bool(
        control["calls"] == EXPECTED_CALLS_PER_CONDITION
        and candidate["calls"] == EXPECTED_CALLS_PER_CONDITION
        and control["successes"] == control["calls"]
        and candidate["successes"] == candidate["calls"]
        and candidate["text_recall"] >= control["text_recall"]
        and candidate["text_recall"] >= MIN_TEXT_RECALL
        and candidate["visual_recall"] >= control["visual_recall"]
        and candidate["visual_recall"] >= MIN_VISUAL_RECALL
        and per_fixture_noninferior
        and control["forbidden_hits"] == 0
        and candidate["forbidden_hits"] == 0
        and control["late_sentinels_found"] == expected_sentinels
        and candidate["late_sentinels_found"] == expected_sentinels
        and paired_reduction >= MIN_PAIRED_LATENCY_REDUCTION
        and candidate["latency_ms"]["p90"] <= control["latency_ms"]["p90"]
    )
    conditions["M0"]["gate_passed"] = False
    conditions["M1"]["paired_median_latency_reduction_vs_m0"] = round(
        paired_reduction, 4
    )
    conditions["M1"]["per_fixture_noninferior"] = per_fixture_noninferior
    conditions["M1"]["gate_passed"] = passed
    return {
        "schema": SCHEMA,
        "status": "benchmark_passed" if passed else "benchmark_gate_failed",
        "mode": "live",
        "condition_order": list(CONDITION_ORDER),
        "fixture_count": len(FIXTURE_ORDER),
        "repeat_count": REPEAT_COUNT,
        "provider_calls": len(observations),
        "network_calls": len(observations),
        "conditions": conditions,
        "fixture_counts": fixture_counts,
        "selected_condition": "M1" if passed else "none",
        "branch_terminated": not passed,
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "provider_identity_hidden": True,
        "persistent": False,
        "onebot_calls": 0,
        "qq_send_calls": 0,
    }


def _combined_output(result: object) -> str:
    if not isinstance(result, media.MediaRecognition):
        return ""
    values = []
    for value in (result.text, result.description):
        if type(value) is str and value.strip():
            values.append(value.strip())
    return "\n".join(values)[:MAX_COMPARE_CHARS]


def _invoke_provider(
    provider: vision.VisionProvider,
    prepared: image_preprocess.PreparedImage,
    prompt: str,
    fixture: str,
    condition: str,
    repeat: int,
) -> tuple[media.MediaRecognition, int]:
    del fixture, condition, repeat
    started = time.monotonic()
    result = provider.recognize_image(
        prepared.to_fetch_result(),
        prompt=prompt,
    )
    return result, max(0, int((time.monotonic() - started) * 1000))


def _font(size: int):
    try:
        return ImageFont.truetype(str(CJK_FONT_PATH), size, index=CJK_FONT_INDEX)
    except (OSError, ValueError):
        raise ModelBenchmarkError("font_unavailable")


def _label_panel(text: str, width: int, height: int, font):
    panel = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(panel)
    draw.rectangle((18, 18, width - 18, height - 18), outline="black", width=12)
    draw.text((100, 150), text, font=font, fill="black")
    return panel


def _arrow(draw, start: tuple[int, int], end: tuple[int, int], color: str) -> None:
    draw.line((*start, *end), fill=color, width=24)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    length = 90
    spread = math.pi / 6
    points = (
        end,
        (
            int(end[0] - length * math.cos(angle - spread)),
            int(end[1] - length * math.sin(angle - spread)),
        ),
        (
            int(end[0] - length * math.cos(angle + spread)),
            int(end[1] - length * math.sin(angle + spread)),
        ),
    )
    draw.polygon(points, fill=color)


def _fixed_error(value: object) -> str:
    error = str(value or "none").strip().lower()
    return error if error in _FIXED_ERRORS else "unknown"


def _median(values) -> int:
    materialized = list(values)
    return int(statistics.median(materialized)) if materialized else 0


def _median_float(values) -> float:
    materialized = list(values)
    return float(statistics.median(materialized)) if materialized else 0.0


def _ratio(numerator: int, denominator: int) -> float:
    return 1.0 if denominator == 0 else numerator / denominator


def _reduction(treatment: float, control: float) -> float:
    return 0.0 if control <= 0 else (control - treatment) / control


def _latency_summary(values) -> dict[str, int]:
    ordered = sorted(max(0, int(value)) for value in values)
    if not ordered:
        return {"p50": 0, "p90": 0, "max": 0}
    return {
        "p50": ordered[math.ceil(len(ordered) * 0.50) - 1],
        "p90": ordered[math.ceil(len(ordered) * 0.90) - 1],
        "max": ordered[-1],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Invented-only semantic OCR model-only ablation."
    )
    parser.add_argument("--live", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        result = run_live() if arguments.live else offline_result()
    except ModelBenchmarkError as exc:
        result = _error_result(arguments.live, exc.code)
        print(ocr_payload_benchmark.canonical_bytes(result).decode(), end="")
        return 2
    except Exception:
        result = _error_result(arguments.live, "unknown")
        print(ocr_payload_benchmark.canonical_bytes(result).decode(), end="")
        return 2
    print(ocr_payload_benchmark.canonical_bytes(result).decode(), end="")
    if arguments.live and result.get("status") != "benchmark_passed":
        return 1
    return 0


def _error_result(live: bool, code: str) -> dict[str, object]:
    return {
        "schema": SCHEMA,
        "status": f"benchmark_error:{code if code in _FIXED_ERRORS else 'unknown'}",
        "mode": "live" if live else "offline",
        "provider_calls": 0,
        "network_calls": 0,
        "onebot_calls": 0,
        "qq_send_calls": 0,
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "provider_identity_hidden": True,
        "persistent": False,
    }


if __name__ == "__main__":
    raise SystemExit(main())
