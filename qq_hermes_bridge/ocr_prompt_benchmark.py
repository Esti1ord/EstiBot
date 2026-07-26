"""Invented-only semantic OCR prompt reliability ablation."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from io import BytesIO
import hashlib
import math
import os
import random
import statistics
import time
from typing import Protocol

from . import (
    image_preprocess,
    media,
    media_fetch,
    ocr_model_benchmark,
    ocr_payload_benchmark,
    vision,
)

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    Image = None
    ImageDraw = None
    ImageFont = None


SCHEMA = "ocr-semantic-prompt-ablation-v1"
CONDITION_ORDER = ("P0", "P1")
FIXTURE_ORDER = (
    "transit_map",
    "line_chart",
    "message_meme",
    "device_dashboard",
    "menu_poster",
    "object_shelf",
)
REPEAT_COUNT = 2
EXPECTED_CALLS_PER_CONDITION = len(FIXTURE_ORDER) * REPEAT_COUNT
EXPECTED_TOTAL_CALLS = EXPECTED_CALLS_PER_CONDITION * len(CONDITION_ORDER)
CONTROL_PROMPT_CHARS = 41
CONTROL_PROMPT_SHA256 = "26a981c33e58a369d10882db96cde4cc019e477a9d7217b1ebf640e98b1c02a3"
MAX_TREATMENT_PROMPT_CHARS = 240
MIN_TEXT_RECALL = 0.97
MIN_VISUAL_RECALL = 0.80
MIN_VISUAL_RECALL_IMPROVEMENT = 0.20
MIN_STRICTLY_IMPROVED_FIXTURES = 4
MAX_RETURNED_CHARS_P90 = 600
MAX_PAIRED_MEDIAN_LATENCY_REGRESSION = 0.05
MAX_P90_LATENCY_REGRESSION = 0.10
MAX_COMPARE_CHARS = 4000
TREATMENT_PROMPT = (
    "请把图片转换成可靠、简短的群聊上下文。先按阅读顺序完整抄录所有清晰可见的"
    "文字、数字和代码；再用一句话说明图片类型、关键对象、颜色、数量、相对位置、"
    "箭头或图表趋势，以及聊天或梗图语气。看不清的内容标为不清楚，不要猜测。"
)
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
class PromptFixture:
    name: str
    seed: int
    required_text: tuple[str, ...]
    required_visual_groups: tuple[tuple[str, ...], ...]
    forbidden_terms: tuple[str, ...]
    late_sentinel: str


FIXTURES = {
    "transit_map": PromptFixture(
        "transit_map",
        31501,
        ("青川站", "松桥站", "北港站", "ROUTE-583"),
        (
            ("transit", "metro", "route map", "地铁", "线路图", "路线图"),
            ("red line", "red route", "红线", "红色线路"),
            ("blue line", "blue route", "蓝线", "蓝色线路"),
            ("arrow", "direction", "箭头", "方向"),
            ("left", "左侧", "左边", "左"),
            ("right", "右侧", "右边", "右"),
        ),
        ("GHOST-000", "黄线", "南港站"),
        "ROUTE-583",
    ),
    "line_chart": PromptFixture(
        "line_chart",
        31502,
        ("MON 18", "TUE 26", "WED 21", "TREND-746"),
        (
            ("line chart", "line graph", "折线图", "曲线图"),
            ("increase", "rise", "up", "上升", "上涨"),
            ("decrease", "fall", "down", "下降", "下跌"),
            ("green", "绿色", "绿"),
            ("orange", "橙色", "橙"),
            ("highest", "peak", "最高", "峰值"),
        ),
        ("GHOST-000", "THU 30", "blue line", "蓝线"),
        "TREND-746",
    ),
    "message_meme": PromptFixture(
        "message_meme",
        31503,
        ("先别急", "已经解决", "MOOD-294"),
        (
            ("two panel", "two-panel", "两格", "双栏", "两个画面"),
            ("calm", "patient", "冷静", "耐心", "安抚"),
            ("happy", "smile", "开心", "笑脸", "微笑"),
            ("contrast", "before and after", "对比", "反差"),
        ),
        ("GHOST-000", "生气", "失败了"),
        "MOOD-294",
    ),
    "device_dashboard": PromptFixture(
        "device_dashboard",
        31504,
        ("ONLINE 7", "ALERT 2", "TEMP 63", "PANEL-851"),
        (
            ("dashboard", "control panel", "仪表盘", "控制面板"),
            ("green", "绿色", "绿"),
            ("red", "红色", "红"),
            ("gauge", "meter", "仪表", "表盘"),
            ("warning", "alert", "警告", "告警"),
            ("upper right", "top right", "右上", "右上角"),
        ),
        ("GHOST-000", "OFFLINE 9", "TEMP 99"),
        "PANEL-851",
    ),
    "menu_poster": PromptFixture(
        "menu_poster",
        31505,
        ("桂香茶 16", "麦芽包 12", "今日推荐", "MENU-437"),
        (
            ("menu", "poster", "菜单", "海报"),
            ("grid", "cards", "网格", "卡片"),
            ("yellow", "黄色", "黄"),
            ("red", "红色", "红"),
            ("top", "upper", "顶部", "上方"),
            ("footer", "bottom", "页脚", "底部", "下方"),
        ),
        ("GHOST-000", "咖啡 99", "蓝色"),
        "MENU-437",
    ),
    "object_shelf": PromptFixture(
        "object_shelf",
        31506,
        ("SHELF-628", "COUNT 3", "BOTTOM-902"),
        (
            ("shelf", "架子", "货架"),
            ("blue", "蓝色", "蓝"),
            ("circle", "圆形", "圆"),
            ("red", "红色", "红"),
            ("square", "box", "方形", "方块", "盒子"),
            ("yellow", "黄色", "黄"),
            ("triangle", "三角形", "三角"),
            ("left", "左侧", "左边", "左"),
            ("right", "右侧", "右边", "右"),
            ("above", "upper", "上方", "上面"),
            ("below", "lower", "下方", "下面"),
        ),
        ("GHOST-000", "绿色星形", "COUNT 4"),
        "BOTTOM-902",
    ),
}


@dataclass(frozen=True)
class PromptScore:
    required_text_count: int
    found_text_count: int
    required_visual_count: int
    found_visual_count: int
    forbidden_hit_count: int
    late_sentinel_found: bool


@dataclass(frozen=True)
class PromptObservation:
    fixture: str
    condition: str
    repeat: int
    success: bool
    error: str
    duration_ms: int
    returned_chars: int
    payload_bytes: int
    payload_pixels: int
    score: PromptScore


class PromptInvoker(Protocol):
    def __call__(
        self,
        provider: vision.VisionProvider,
        prepared: image_preprocess.PreparedImage,
        prompt: str,
        fixture: str,
        condition: str,
        repeat: int,
    ) -> tuple[media.MediaRecognition, int]: ...


class PromptBenchmarkError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _FIXED_ERRORS else "unknown"
        super().__init__(safe)
        self.code = safe


def call_schedule() -> tuple[tuple[str, int, str], ...]:
    schedule: list[tuple[str, int, str]] = []
    for fixture in FIXTURE_ORDER:
        for repeat in range(REPEAT_COUNT):
            order = CONDITION_ORDER if repeat == 0 else tuple(reversed(CONDITION_ORDER))
            schedule.extend((fixture, repeat, condition) for condition in order)
    return tuple(schedule)


def validate_prompt_controls(control: object, treatment: object) -> dict[str, str]:
    if type(control) is not str or type(treatment) is not str:
        raise PromptBenchmarkError("control_mismatch")
    control_value = control.strip()
    treatment_value = treatment.strip()
    if (
        len(control_value) != CONTROL_PROMPT_CHARS
        or hashlib.sha256(control_value.encode()).hexdigest() != CONTROL_PROMPT_SHA256
    ):
        raise PromptBenchmarkError("control_mismatch")
    if (
        not treatment_value
        or treatment_value == control_value
        or len(treatment_value) > MAX_TREATMENT_PROMPT_CHARS
    ):
        raise PromptBenchmarkError("control_mismatch")
    return {"P0": control_value, "P1": treatment_value}


def build_fixture(name: str) -> media_fetch.MediaFetchResult:
    spec = FIXTURES.get(str(name))
    if spec is None or Image is None or ImageDraw is None or ImageFont is None:
        raise PromptBenchmarkError("preprocess_error")
    if not ocr_model_benchmark.CJK_FONT_PATH.is_file():
        raise PromptBenchmarkError("font_unavailable")

    width, height = 3200, 2400
    background = random.Random(spec.seed).randbytes(width * height * 3)
    image = Image.frombytes("RGB", (width, height), background)
    draw = ImageDraw.Draw(image)
    large = _font(94)
    medium = _font(66)
    small = _font(50)

    if spec.name == "transit_map":
        draw.rounded_rectangle((160, 120, 3040, 2260), radius=40, fill="white")
        draw.text((1080, 210), "城市线路图", font=large, fill="black")
        draw.line((400, 900, 2800, 900), fill="red", width=40)
        draw.line((700, 1550, 2500, 550), fill="blue", width=40)
        for x, label in ((520, "青川站"), (1450, "松桥站"), (2400, "北港站")):
            draw.ellipse((x, 830, x + 140, 970), fill="white", outline="black", width=12)
            draw.text((x - 60, 1030), label, font=small, fill="black")
        _arrow(draw, (2400, 900), (2760, 900), "red")
        draw.text((2440, 2040), "ROUTE-583", font=small, fill="black")
    elif spec.name == "line_chart":
        draw.rectangle((220, 140, 2980, 2260), fill="white")
        draw.text((1100, 230), "WEEKLY", font=large, fill="black")
        draw.line((500, 1900, 2700, 1900), fill="black", width=16)
        points = ((650, 1550), (1500, 800), (2350, 1200))
        draw.line(points, fill="green", width=34, joint="curve")
        for point in points:
            draw.ellipse((point[0]-45, point[1]-45, point[0]+45, point[1]+45), fill="orange")
        labels = (("MON 18", 520, 1650), ("TUE 26", 1340, 600), ("WED 21", 2200, 1300))
        for label, x, y in labels:
            draw.text((x, y), label, font=small, fill="black")
        draw.text((2340, 2070), "TREND-746", font=small, fill="black")
    elif spec.name == "message_meme":
        draw.rectangle((160, 140, 3040, 2260), fill="white")
        draw.line((1600, 200, 1600, 2050), fill="black", width=18)
        draw.text((420, 300), "先别急", font=large, fill="black")
        draw.ellipse((520, 850, 1120, 1450), fill=(255, 230, 180), outline="black", width=12)
        draw.arc((670, 1050, 970, 1320), 15, 165, fill="black", width=16)
        draw.text((1870, 300), "已经解决", font=large, fill="black")
        draw.ellipse((2000, 850, 2600, 1450), fill=(255, 230, 180), outline="black", width=12)
        draw.arc((2150, 1030, 2450, 1350), 15, 165, fill="black", width=24)
        draw.text((2420, 2050), "MOOD-294", font=small, fill="black")
    elif spec.name == "device_dashboard":
        draw.rounded_rectangle((160, 120, 3040, 2260), radius=38, fill=(235, 240, 245))
        draw.text((1050, 200), "DEVICE", font=large, fill="black")
        draw.rounded_rectangle((320, 650, 1300, 1350), radius=40, fill="green")
        draw.text((500, 900), "ONLINE 7", font=medium, fill="white")
        draw.rounded_rectangle((1750, 350, 2880, 1050), radius=40, fill="red")
        draw.text((1980, 600), "ALERT 2", font=medium, fill="white")
        draw.arc((800, 1450, 2200, 2550), 190, 350, fill="black", width=40)
        draw.text((1280, 1660), "TEMP 63", font=medium, fill="black")
        draw.text((2400, 2040), "PANEL-851", font=small, fill="black")
    elif spec.name == "menu_poster":
        draw.rectangle((180, 120, 3020, 2260), fill="white")
        draw.rectangle((300, 220, 2900, 620), fill="yellow")
        draw.text((1050, 300), "今日推荐", font=large, fill="red")
        cards = (
            ((420, 820, 1450, 1500), "桂香茶 16"),
            ((1750, 820, 2780, 1500), "麦芽包 12"),
        )
        for bounds, label in cards:
            draw.rounded_rectangle(bounds, radius=40, fill=(250, 240, 220), outline="black", width=10)
            draw.text((bounds[0]+100, bounds[1]+270), label, font=medium, fill="black")
        draw.text((2350, 2050), "MENU-437", font=small, fill="black")
    else:
        draw.rounded_rectangle((160, 120, 3040, 2260), radius=40, fill=(245, 245, 245))
        draw.text((1150, 200), "SHELF-628", font=large, fill="black")
        draw.line((400, 1200, 2800, 1200), fill="black", width=38)
        draw.ellipse((520, 620, 1050, 1150), fill="blue")
        draw.rectangle((2100, 650, 2650, 1150), fill="red")
        draw.polygon(((1300, 1050), (1800, 1050), (1550, 520)), fill="yellow")
        draw.text((500, 1500), "COUNT 3", font=medium, fill="black")
        draw.text((2320, 2050), "BOTTOM-902", font=small, fill="black")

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
    prepared = image_preprocess.prepare_image(
        fixture,
        ocr_model_benchmark.control_preprocess_config(),
    )
    if prepared.status != "ok":
        raise PromptBenchmarkError("preprocess_error")
    return prepared


def score_provider_output(fixture: str, value: object) -> PromptScore:
    spec = FIXTURES.get(str(fixture))
    if spec is None or type(value) is not str:
        return PromptScore(0, 0, 0, 0, 0, False)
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
    return PromptScore(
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
            "max_output_pixels": ocr_model_benchmark.CONTROL_MAX_OUTPUT_PIXELS,
            "max_output_bytes": ocr_model_benchmark.CONTROL_MAX_OUTPUT_BYTES,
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
        "prompt_hidden": True,
        "persistent": False,
    }


def run_benchmark(
    provider: vision.VisionProvider,
    *,
    prompts: dict[str, str],
    invoker: PromptInvoker | None = None,
) -> dict[str, object]:
    if type(prompts) is not dict or tuple(prompts) != CONDITION_ORDER:
        raise PromptBenchmarkError("control_mismatch")
    validated = validate_prompt_controls(prompts["P0"], prompts["P1"])
    invoke = invoker or _invoke_provider
    prepared = {
        fixture: prepare_fixture(build_fixture(fixture))
        for fixture in FIXTURE_ORDER
    }
    observations: list[PromptObservation] = []
    for fixture, repeat, condition in call_schedule():
        item = prepared[fixture]
        recognized, duration_ms = invoke(
            provider,
            item,
            validated[condition],
            fixture,
            condition,
            repeat,
        )
        output = _combined_output(recognized)
        success = recognized.status == "ok" and bool(output)
        observations.append(
            PromptObservation(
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


def live_inputs_from_env() -> tuple[vision.VisionProvider, dict[str, str]]:
    provider = ocr_payload_benchmark.live_provider_from_env()
    if (
        not isinstance(provider, vision.OpenAICompatibleVisionProvider)
        or provider.max_output_tokens != 0
    ):
        raise PromptBenchmarkError("control_mismatch")
    ocr_model_benchmark._validate_preprocess_control()
    control = os.getenv("OCR_IMAGE_PROMPT", vision.DEFAULT_IMAGE_PROMPT).strip()
    if not control:
        control = vision.DEFAULT_IMAGE_PROMPT
    prompts = validate_prompt_controls(control, TREATMENT_PROMPT)
    return provider, prompts


def run_live() -> dict[str, object]:
    provider, prompts = live_inputs_from_env()
    return run_benchmark(provider, prompts=prompts)


def _aggregate(observations: list[PromptObservation]) -> dict[str, object]:
    by_condition = {
        condition: [item for item in observations if item.condition == condition]
        for condition in CONDITION_ORDER
    }
    control_latency = {
        (item.fixture, item.repeat): item.duration_ms for item in by_condition["P0"]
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
            "latency_ms": _summary([item.duration_ms for item in items]),
            "returned_chars": _summary([item.returned_chars for item in items]),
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

    control = conditions["P0"]
    treatment = conditions["P1"]
    paired_reduction = _median_float(
        _reduction(item.duration_ms, control_latency[(item.fixture, item.repeat)])
        for item in by_condition["P1"]
    )
    text_noninferior = all(
        values["P1"]["text_found"] >= values["P0"]["text_found"]
        for values in fixture_counts.values()
    )
    visual_noninferior = all(
        values["P1"]["visual_found"] >= values["P0"]["visual_found"]
        for values in fixture_counts.values()
    )
    improved_fixtures = sum(
        1
        for values in fixture_counts.values()
        if values["P1"]["visual_found"] > values["P0"]["visual_found"]
    )
    visual_improvement = treatment["visual_recall"] - control["visual_recall"]
    expected_sentinels = EXPECTED_CALLS_PER_CONDITION
    p90_limit = int(control["latency_ms"]["p90"] * (1 + MAX_P90_LATENCY_REGRESSION))
    passed = bool(
        control["calls"] == EXPECTED_CALLS_PER_CONDITION
        and treatment["calls"] == EXPECTED_CALLS_PER_CONDITION
        and control["successes"] == control["calls"]
        and treatment["successes"] == treatment["calls"]
        and treatment["text_recall"] >= control["text_recall"]
        and treatment["text_recall"] >= MIN_TEXT_RECALL
        and text_noninferior
        and treatment["visual_recall"] >= MIN_VISUAL_RECALL
        and visual_improvement >= MIN_VISUAL_RECALL_IMPROVEMENT
        and visual_noninferior
        and improved_fixtures >= MIN_STRICTLY_IMPROVED_FIXTURES
        and control["forbidden_hits"] == 0
        and treatment["forbidden_hits"] == 0
        and control["late_sentinels_found"] == expected_sentinels
        and treatment["late_sentinels_found"] == expected_sentinels
        and treatment["returned_chars"]["p90"] <= MAX_RETURNED_CHARS_P90
        and paired_reduction >= -MAX_PAIRED_MEDIAN_LATENCY_REGRESSION
        and treatment["latency_ms"]["p90"] <= p90_limit
    )
    conditions["P0"]["gate_passed"] = False
    conditions["P1"]["visual_recall_improvement_vs_p0"] = round(
        visual_improvement, 4
    )
    conditions["P1"]["paired_median_latency_reduction_vs_p0"] = round(
        paired_reduction, 4
    )
    conditions["P1"]["text_per_fixture_noninferior"] = text_noninferior
    conditions["P1"]["visual_per_fixture_noninferior"] = visual_noninferior
    conditions["P1"]["strictly_improved_visual_fixtures"] = improved_fixtures
    conditions["P1"]["gate_passed"] = passed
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
        "selected_condition": "P1" if passed else "none",
        "branch_terminated": not passed,
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "provider_identity_hidden": True,
        "prompt_hidden": True,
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
    return " ".join(values)[:MAX_COMPARE_CHARS]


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
        return ImageFont.truetype(
            str(ocr_model_benchmark.CJK_FONT_PATH),
            size,
            index=ocr_model_benchmark.CJK_FONT_INDEX,
        )
    except (OSError, ValueError):
        raise PromptBenchmarkError("font_unavailable")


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


def _summary(values) -> dict[str, int]:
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
        description="Invented-only semantic OCR prompt reliability ablation."
    )
    parser.add_argument("--live", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        result = run_live() if arguments.live else offline_result()
    except PromptBenchmarkError as exc:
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
        "prompt_hidden": True,
        "persistent": False,
    }


if __name__ == "__main__":
    raise SystemExit(main())
