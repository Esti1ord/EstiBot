"""One-shot disjoint confirmation for semantic OCR payload non-inferiority."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from io import BytesIO
import math
from pathlib import Path
import random
import statistics
import time
from typing import Protocol

from . import image_preprocess, media, media_fetch, ocr_payload_benchmark, vision

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    Image = None
    ImageDraw = None
    ImageFont = None


SCHEMA = "ocr-semantic-payload-confirmation-v1"
FIXTURE_ORDER = (
    "chinese_small_text",
    "tall_chat_panel",
    "bar_chart",
    "rotated_notice",
    "icon_grid",
    "receipt_table",
)
CONDITION_ORDER = ("D0", "D1")
REPEAT_COUNT = 2
EXPECTED_CALLS_PER_CONDITION = len(FIXTURE_ORDER) * REPEAT_COUNT
CJK_FONT_PATH = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
CJK_FONT_INDEX = 2
CONFIRMATION_PROMPT = (
    "请精确抄录图片中所有中文、英文字母-数字代码和数值，并简短描述"
    "图表、颜色、形状、旋转以及左右上下位置。不要猜测看不清的内容。"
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
        "font_unavailable",
        "unknown",
    }
)


@dataclass(frozen=True)
class ConfirmationCondition:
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
    "D0": ConfirmationCondition("D0", 8_000_000, 4_194_304),
    "D1": ConfirmationCondition("D1", 4_000_000, 2_097_152),
}


@dataclass(frozen=True)
class ConfirmationFixture:
    name: str
    seed: int
    required_text: tuple[str, ...]
    required_visual_groups: tuple[tuple[str, ...], ...]
    forbidden_terms: tuple[str, ...]


FIXTURES = {
    "chinese_small_text": ConfirmationFixture(
        "chinese_small_text",
        1801,
        ("桂花计划", "今晚八点", "东门集合", "LOTUS-826"),
        (),
        ("GHOST-000", "西门集合"),
    ),
    "tall_chat_panel": ConfirmationFixture(
        "tall_chat_panel",
        1802,
        ("CHAT-412", "NOVA-638", "ECHO-275", "WAVE-904"),
        (("chat", "conversation", "message", "聊天", "对话", "消息"),),
        ("GHOST-000", "MAIL-111"),
    ),
    "bar_chart": ConfirmationFixture(
        "bar_chart",
        1803,
        ("ALPHA", "72", "BETA", "45"),
        (
            ("bar chart", "bar graph", "柱状图", "条形图"),
            ("green", "绿色", "绿"),
            ("orange", "橙色", "橙"),
            ("taller", "higher", "更高", "较高"),
        ),
        ("GHOST-000", "BLUE BAR", "蓝色柱"),
    ),
    "rotated_notice": ConfirmationFixture(
        "rotated_notice",
        1804,
        ("TILT-531", "ANGLE-764"),
        (
            ("rotated", "tilted", "slanted", "旋转", "倾斜"),
            ("left", "左侧", "左边", "左"),
            ("right", "右侧", "右边", "右"),
        ),
        ("GHOST-000", "VERTICAL-999"),
    ),
    "icon_grid": ConfirmationFixture(
        "icon_grid",
        1805,
        ("GRID-246",),
        (
            ("red", "红色", "红"),
            ("triangle", "三角形", "三角"),
            ("purple", "紫色", "紫"),
            ("star", "星形", "星星", "五角星"),
            ("upper left", "top left", "左上", "左上角"),
            ("lower right", "bottom right", "右下", "右下角"),
        ),
        ("GHOST-000", "YELLOW CIRCLE", "黄色圆"),
    ),
    "receipt_table": ConfirmationFixture(
        "receipt_table",
        1806,
        ("桂花茶", "山泉水", "合计", "38.50", "RECEIPT-690"),
        (("receipt", "table", "收据", "小票", "表格"),),
        ("GHOST-000", "咖啡", "99.99"),
    ),
}


@dataclass(frozen=True)
class ConfirmationScore:
    required_text_count: int
    found_text_count: int
    required_visual_count: int
    found_visual_count: int
    forbidden_hit_count: int


@dataclass(frozen=True)
class ConfirmationObservation:
    fixture: str
    condition: str
    repeat: int
    success: bool
    error: str
    duration_ms: int
    payload_bytes: int
    payload_pixels: int
    score: ConfirmationScore


class ConfirmationInvoker(Protocol):
    def __call__(
        self,
        provider: vision.VisionProvider,
        prepared: image_preprocess.PreparedImage,
        fixture: str,
        condition: str,
        repeat: int,
    ) -> tuple[media.MediaRecognition, int]: ...


class ConfirmationError(RuntimeError):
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
        raise ConfirmationError("preprocess_error")
    if not CJK_FONT_PATH.is_file():
        raise ConfirmationError("font_unavailable")
    width, height = 3200, 2400
    pixels = random.Random(spec.seed).randbytes(width * height * 3)
    image = Image.frombytes("RGB", (width, height), pixels)
    draw = ImageDraw.Draw(image)
    large = _font(92)
    medium = _font(68)
    small = _font(52)
    if spec.name == "chinese_small_text":
        draw.rectangle((220, 150, 2980, 2220), fill="white")
        rows = ("桂花计划", "今晚八点", "东门集合", "LOTUS-826")
        for index, row in enumerate(rows):
            draw.text((420, 330 + index * 400), row, font=medium, fill="black")
    elif spec.name == "tall_chat_panel":
        draw.rectangle((650, 80, 2550, 2320), fill=(245, 245, 245))
        rows = (
            ("CHAT-412", 220, (220, 250, 255)),
            ("NOVA-638", 650, (230, 255, 225)),
            ("ECHO-275", 1080, (220, 250, 255)),
            ("WAVE-904", 1510, (230, 255, 225)),
        )
        for text, top, color in rows:
            draw.rounded_rectangle((790, top, 2410, top + 300), radius=48, fill=color)
            draw.text((930, top + 85), text, font=medium, fill="black")
    elif spec.name == "bar_chart":
        draw.rectangle((260, 150, 2940, 2200), fill="white")
        draw.line((650, 1880, 2700, 1880), fill="black", width=18)
        draw.rectangle((900, 650, 1450, 1880), fill="green")
        draw.rectangle((1900, 1050, 2450, 1880), fill="orange")
        draw.text((930, 360), "ALPHA 72", font=medium, fill="black")
        draw.text((1900, 760), "BETA 45", font=medium, fill="black")
    elif spec.name == "rotated_notice":
        left = _notice_panel("TILT-531", 1100, 430, large).rotate(
            12, expand=True, fillcolor="white"
        )
        right = _notice_panel("ANGLE-764", 1100, 430, large).rotate(
            -12, expand=True, fillcolor="white"
        )
        image.paste(left, (150, 760))
        image.paste(right, (1750, 760))
    elif spec.name == "icon_grid":
        draw.rectangle((200, 140, 3000, 2260), fill="white")
        draw.text((1250, 1030), "GRID-246", font=medium, fill="black")
        draw.polygon(((500, 750), (950, 750), (725, 300)), fill="red")
        draw.polygon(_star_points(2500, 1750, 330, 150), fill="purple")
    else:
        draw.rectangle((380, 120, 2820, 2280), fill="white")
        draw.text((650, 250), "RECEIPT-690", font=large, fill="black")
        draw.line((550, 620, 2650, 620), fill="black", width=10)
        rows = (("桂花茶", "18.50"), ("山泉水", "20.00"), ("合计", "38.50"))
        for index, (label, amount) in enumerate(rows):
            top = 800 + index * 390
            draw.text((650, top), label, font=small, fill="black")
            draw.text((2050, top), amount, font=small, fill="black")
    encoded = BytesIO()
    image.save(encoded, format="JPEG", quality=96, subsampling=1)
    return media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=FIXTURE_ORDER.index(spec.name), type="image"),
        status="ok",
        content=encoded.getvalue(),
        content_type="image/jpeg",
    )


def prepare_conditions(
    fixture: media_fetch.MediaFetchResult,
) -> dict[str, image_preprocess.PreparedImage]:
    prepared: dict[str, image_preprocess.PreparedImage] = {}
    for condition in CONDITION_ORDER:
        result = image_preprocess.prepare_image(
            fixture,
            CONDITIONS[condition].preprocess_config(),
        )
        if result.status != "ok":
            raise ConfirmationError("preprocess_error")
        prepared[condition] = result
    return prepared


def score_provider_text(fixture: str, text: object) -> ConfirmationScore:
    spec = FIXTURES.get(str(fixture))
    if spec is None or type(text) is not str:
        return ConfirmationScore(0, 0, 0, 0, 0)
    normalized = " ".join(text[:4000].upper().split())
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
    return ConfirmationScore(
        required_text_count=len(spec.required_text),
        found_text_count=found_text,
        required_visual_count=len(spec.required_visual_groups),
        found_visual_count=found_visual,
        forbidden_hit_count=forbidden,
    )


def offline_result() -> dict[str, object]:
    payloads = {condition: [] for condition in CONDITION_ORDER}
    pixels = {condition: [] for condition in CONDITION_ORDER}
    for fixture in FIXTURE_ORDER:
        prepared = prepare_conditions(build_fixture(fixture))
        for condition, result in prepared.items():
            payloads[condition].append(result.output_bytes)
            pixels[condition].append(result.width * result.height)
    conditions = {}
    for condition in CONDITION_ORDER:
        values = sorted(payloads[condition])
        conditions[condition] = {
            "max_output_pixels": CONDITIONS[condition].max_output_pixels,
            "max_output_bytes": CONDITIONS[condition].max_output_bytes,
            "minimum_payload_bytes": values[0],
            "median_payload_bytes": int(statistics.median(values)),
            "maximum_payload_bytes": values[-1],
            "median_payload_pixels": int(statistics.median(pixels[condition])),
        }
    return {
        "schema": SCHEMA,
        "status": "offline_ready",
        "mode": "offline",
        "fixture_count": len(FIXTURE_ORDER),
        "condition_order": list(CONDITION_ORDER),
        "repeat_count": REPEAT_COUNT,
        "scheduled_live_calls": len(call_schedule()),
        "conditions": conditions,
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


def run_confirmation(
    provider: vision.VisionProvider,
    *,
    invoker: ConfirmationInvoker | None = None,
) -> dict[str, object]:
    invoke = invoker or _invoke_provider
    prepared = {
        fixture: prepare_conditions(build_fixture(fixture))
        for fixture in FIXTURE_ORDER
    }
    observations: list[ConfirmationObservation] = []
    for fixture, repeat, condition in call_schedule():
        payload = prepared[fixture][condition]
        recognized, duration_ms = invoke(
            provider,
            payload,
            fixture,
            condition,
            repeat,
        )
        success = recognized.status == "ok" and bool(str(recognized.text or "").strip())
        score = score_provider_text(fixture, recognized.text if success else "")
        observations.append(
            ConfirmationObservation(
                fixture=fixture,
                condition=condition,
                repeat=repeat,
                success=success,
                error=_fixed_error(recognized.error if not success else ""),
                duration_ms=max(0, int(duration_ms)),
                payload_bytes=payload.output_bytes,
                payload_pixels=payload.width * payload.height,
                score=score,
            )
        )
    return _aggregate(observations)


def run_live() -> dict[str, object]:
    return run_confirmation(ocr_payload_benchmark.live_provider_from_env())


def _aggregate(observations: list[ConfirmationObservation]) -> dict[str, object]:
    by_condition = {
        condition: [item for item in observations if item.condition == condition]
        for condition in CONDITION_ORDER
    }
    control_payload = _median(item.payload_bytes for item in by_condition["D0"])
    control_latency = {
        (item.fixture, item.repeat): item.duration_ms
        for item in by_condition["D0"]
    }
    conditions: dict[str, dict[str, object]] = {}
    per_fixture: dict[str, dict[str, dict[str, int]]] = {}
    for index, fixture in enumerate(FIXTURE_ORDER):
        alias = f"F{index}"
        per_fixture[alias] = {}
        for condition in CONDITION_ORDER:
            items = [
                item for item in by_condition[condition] if item.fixture == fixture
            ]
            per_fixture[alias][condition] = {
                "text_required": sum(item.score.required_text_count for item in items),
                "text_found": sum(item.score.found_text_count for item in items),
                "visual_required": sum(
                    item.score.required_visual_count for item in items
                ),
                "visual_found": sum(item.score.found_visual_count for item in items),
                "forbidden_hits": sum(
                    item.score.forbidden_hit_count for item in items
                ),
            }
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
            "median_payload_bytes": _median(item.payload_bytes for item in items),
            "median_payload_pixels": _median(item.payload_pixels for item in items),
            "text_required": text_required,
            "text_found": text_found,
            "text_recall": round(_ratio(text_found, text_required), 4),
            "visual_required": visual_required,
            "visual_found": visual_found,
            "visual_recall": round(_ratio(visual_found, visual_required), 4),
            "forbidden_hits": sum(
                item.score.forbidden_hit_count for item in items
            ),
        }
    treatment = conditions["D1"]
    control = conditions["D0"]
    treatment_payload_reduction = _reduction(
        treatment["median_payload_bytes"],
        control_payload,
    )
    paired_latency_reduction = _median_float(
        _reduction(item.duration_ms, control_latency[(item.fixture, item.repeat)])
        for item in by_condition["D1"]
    )
    fixture_noninferior = all(
        values["D1"]["text_found"] >= values["D0"]["text_found"]
        and values["D1"]["visual_found"] >= values["D0"]["visual_found"]
        for values in per_fixture.values()
    )
    passed = bool(
        control["calls"] == EXPECTED_CALLS_PER_CONDITION
        and treatment["calls"] == EXPECTED_CALLS_PER_CONDITION
        and control["successes"] == control["calls"]
        and treatment["successes"] == treatment["calls"]
        and treatment["text_recall"] >= control["text_recall"]
        and treatment["text_recall"] >= 0.95
        and treatment["visual_recall"] >= control["visual_recall"]
        and treatment["visual_recall"] >= 0.85
        and fixture_noninferior
        and control["forbidden_hits"] == 0
        and treatment["forbidden_hits"] == 0
        and treatment_payload_reduction >= 0.50
        and paired_latency_reduction >= 0.10
    )
    conditions["D1"]["payload_reduction_vs_d0"] = round(
        treatment_payload_reduction, 4
    )
    conditions["D1"]["paired_median_latency_reduction_vs_d0"] = round(
        paired_latency_reduction, 4
    )
    conditions["D1"]["per_fixture_noninferior"] = fixture_noninferior
    conditions["D1"]["gate_passed"] = passed
    conditions["D0"]["gate_passed"] = False
    return {
        "schema": SCHEMA,
        "status": "confirmation_passed" if passed else "confirmation_gate_failed",
        "mode": "live",
        "condition_order": list(CONDITION_ORDER),
        "fixture_count": len(FIXTURE_ORDER),
        "repeat_count": REPEAT_COUNT,
        "provider_calls": len(observations),
        "network_calls": len(observations),
        "conditions": conditions,
        "fixture_counts": per_fixture,
        "selected_condition": "D1" if passed else "none",
        "branch_terminated": not passed,
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "provider_identity_hidden": True,
        "persistent": False,
        "onebot_calls": 0,
        "qq_send_calls": 0,
    }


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
        prompt=CONFIRMATION_PROMPT,
    )
    return result, max(0, int((time.monotonic() - started) * 1000))


def _font(size: int):
    try:
        return ImageFont.truetype(
            str(CJK_FONT_PATH),
            size,
            index=CJK_FONT_INDEX,
        )
    except (OSError, ValueError):
        raise ConfirmationError("font_unavailable")


def _notice_panel(text: str, width: int, height: int, font):
    panel = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(panel)
    draw.rectangle((20, 20, width - 20, height - 20), outline="black", width=12)
    draw.text((100, 135), text, font=font, fill="black")
    return panel


def _star_points(cx: int, cy: int, outer: int, inner: int):
    points = []
    for index in range(10):
        angle = -math.pi / 2 + index * math.pi / 5
        radius = outer if index % 2 == 0 else inner
        points.append(
            (
                int(cx + math.cos(angle) * radius),
                int(cy + math.sin(angle) * radius),
            )
        )
    return tuple(points)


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


def _latency_summary(values: list[int]) -> dict[str, int]:
    if not values:
        return {"p50": 0, "p90": 0, "max": 0}
    ordered = sorted(max(0, int(value)) for value in values)
    return {
        "p50": ordered[math.ceil(len(ordered) * 0.50) - 1],
        "p90": ordered[math.ceil(len(ordered) * 0.90) - 1],
        "max": ordered[-1],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Disjoint semantic OCR payload confirmation."
    )
    parser.add_argument("--live", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        result = run_live() if arguments.live else offline_result()
    except ConfirmationError as exc:
        result = _error_result(arguments.live, exc.code)
        print(ocr_payload_benchmark.canonical_bytes(result).decode(), end="")
        return 2
    except Exception:
        result = _error_result(arguments.live, "unknown")
        print(ocr_payload_benchmark.canonical_bytes(result).decode(), end="")
        return 2
    print(ocr_payload_benchmark.canonical_bytes(result).decode(), end="")
    if arguments.live and result.get("status") != "confirmation_passed":
        return 1
    return 0


def _error_result(live: bool, code: str) -> dict[str, object]:
    return {
        "schema": SCHEMA,
        "status": f"confirmation_error:{code if code in _FIXED_ERRORS else 'unknown'}",
        "mode": "live" if live else "offline",
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "provider_identity_hidden": True,
        "persistent": False,
        "onebot_calls": 0,
        "qq_send_calls": 0,
    }


if __name__ == "__main__":
    raise SystemExit(main())
