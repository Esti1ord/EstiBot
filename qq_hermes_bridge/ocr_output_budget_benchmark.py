"""Invented-only semantic OCR output-token budget ablation.

The default CLI is offline and makes no provider call. Live execution is
explicit, uses the canonical image route, and emits aggregate content-free
results only.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from io import BytesIO
import math
from pathlib import Path
import random
import statistics
import time
from typing import Protocol

from . import (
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


SCHEMA = "ocr-semantic-output-budget-ablation-v2"
FIXTURE_ORDER = (
    "operations_board",
    "flow_diagram",
    "status_grid",
    "receipt_timeline",
)
CONDITION_ORDER = ("W0", "W1", "W2")
REPEAT_COUNT = 2
EXPECTED_CALLS_PER_CONDITION = len(FIXTURE_ORDER) * REPEAT_COUNT
EXPECTED_MAX_RESULT_CHARS = 1600
CJK_FONT_PATH = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
CJK_FONT_INDEX = 2
BENCHMARK_PROMPT = (
    "请按从上到下、从左到右的顺序精确抄录图片中的中文、代码和数值，"
    "并简短描述颜色、形状、网格、箭头或时间线位置。务必包含底部或右侧"
    "的最终代码，不要猜测看不清的内容。"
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
        "control_mismatch",
        "preprocess_error",
        "font_unavailable",
        "unknown",
    }
)


@dataclass(frozen=True)
class OutputBudgetCondition:
    name: str
    max_output_tokens: int

    @property
    def character_safety_boundary(self) -> int:
        return max(1, int((self.max_output_tokens - 64) / 0.75))


CONDITIONS = {
    "W0": OutputBudgetCondition("W0", 1264),
    "W1": OutputBudgetCondition("W1", 832),
    "W2": OutputBudgetCondition("W2", 640),
}


@dataclass(frozen=True)
class OutputBudgetFixture:
    name: str
    seed: int
    required_text: tuple[str, ...]
    required_visual_groups: tuple[tuple[str, ...], ...]
    forbidden_terms: tuple[str, ...]

    @property
    def final_sentinel(self) -> str:
        return self.required_text[-1]


FIXTURES = {
    "operations_board": OutputBudgetFixture(
        "operations_board",
        26011,
        ("北区调度", "OPS-2611", "午后两点", "SENTRY-884", "南门复核", "FINAL-607"),
        (
            ("board", "table", "panel", "看板", "表格", "面板"),
            ("top", "upper", "顶部", "上方"),
            ("bottom", "lower", "底部", "下方"),
        ),
        ("GHOST-260", "凌晨四点", "西门复核"),
    ),
    "flow_diagram": OutputBudgetFixture(
        "flow_diagram",
        26027,
        ("NODE-427", "MERGE-918", "EXIT-305"),
        (
            ("flow", "diagram", "流程图", "流程"),
            ("green", "绿色", "绿"),
            ("circle", "圆形", "圆"),
            ("blue", "蓝色", "蓝"),
            ("rectangle", "box", "矩形", "方框"),
            ("orange", "橙色", "橙"),
            ("diamond", "菱形", "菱形框"),
            ("arrow", "箭头"),
            ("right", "右侧", "右边", "向右"),
        ),
        ("GHOST-427", "purple star", "紫色星形"),
    ),
    "status_grid": OutputBudgetFixture(
        "status_grid",
        26041,
        ("CARD-541", "87", "CARD-662", "42", "FOOTER-719"),
        (
            ("grid", "cards", "网格", "卡片"),
            ("red", "红色", "红"),
            ("blue", "蓝色", "蓝"),
            ("green", "绿色", "绿"),
            ("purple", "紫色", "紫"),
            ("upper left", "top left", "左上", "左上角"),
            ("lower right", "bottom right", "右下", "右下角"),
        ),
        ("GHOST-541", "99", "YELLOW CARD", "黄色卡片"),
    ),
    "receipt_timeline": OutputBudgetFixture(
        "receipt_timeline",
        26057,
        ("起点", "08:15", "复核", "12:40", "总额", "73.60", "END-953"),
        (
            ("receipt", "timeline", "收据", "小票", "时间线"),
            ("top", "start", "顶部", "起点"),
            ("bottom", "end", "底部", "终点"),
        ),
        ("GHOST-953", "99.90", "取消"),
    ),
}


@dataclass(frozen=True)
class OutputBudgetScore:
    required_text_count: int
    found_text_count: int
    required_visual_count: int
    found_visual_count: int
    forbidden_hit_count: int
    final_sentinel_found: bool


@dataclass(frozen=True)
class OutputBudgetObservation:
    fixture: str
    condition: str
    repeat: int
    success: bool
    error: str
    duration_ms: int
    returned_chars: int
    score: OutputBudgetScore


class BenchmarkInvoker(Protocol):
    def __call__(
        self,
        provider: vision.VisionProvider,
        prepared: image_preprocess.PreparedImage,
        fixture: str,
        condition: str,
        repeat: int,
    ) -> tuple[media.MediaRecognition, int]: ...


class OutputBudgetBenchmarkError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code if code in _FIXED_ERRORS else "unknown"


def call_schedule() -> tuple[tuple[str, int, str], ...]:
    schedule: list[tuple[str, int, str]] = []
    for fixture_index, fixture in enumerate(FIXTURE_ORDER):
        for repeat in range(REPEAT_COUNT):
            shift = (fixture_index * REPEAT_COUNT + repeat) % len(CONDITION_ORDER)
            order = CONDITION_ORDER[shift:] + CONDITION_ORDER[:shift]
            schedule.extend((fixture, repeat, condition) for condition in order)
    return tuple(schedule)


def build_fixture(name: str) -> media_fetch.MediaFetchResult:
    spec = FIXTURES.get(str(name))
    if spec is None or Image is None or ImageDraw is None or ImageFont is None:
        raise OutputBudgetBenchmarkError("preprocess_error")
    if not CJK_FONT_PATH.is_file():
        raise OutputBudgetBenchmarkError("font_unavailable")
    width, height = 3200, 2400
    pixels = random.Random(spec.seed).randbytes(width * height * 3)
    image = Image.frombytes("RGB", (width, height), pixels)
    draw = ImageDraw.Draw(image)
    large = _font(78)
    medium = _font(58)
    small = _font(46)
    if spec.name == "operations_board":
        draw.rounded_rectangle((180, 120, 3020, 2280), radius=45, fill="white")
        draw.rectangle((180, 120, 3020, 440), fill=(220, 235, 255))
        draw.text((330, 220), "北区调度  OPS-2611", font=large, fill="black")
        rows = (
            ("午后两点", "READY-246"),
            ("SENTRY-884", "检查完成"),
            ("南门复核", "QUEUE-315"),
        )
        for index, (left, right) in enumerate(rows):
            top = 650 + index * 390
            draw.line((300, top - 100, 2900, top - 100), fill=(80, 80, 80), width=8)
            draw.text((380, top), left, font=medium, fill="black")
            draw.text((1850, top), right, font=medium, fill="black")
        draw.rectangle((180, 2020, 3020, 2280), fill=(235, 245, 225))
        draw.text((1180, 2080), "FINAL-607", font=large, fill="black")
    elif spec.name == "flow_diagram":
        draw.rectangle((140, 140, 3060, 2260), fill="white")
        draw.ellipse((220, 850, 920, 1550), fill="green")
        draw.text((330, 1110), "NODE-427", font=small, fill="white")
        draw.rectangle((1250, 850, 2050, 1550), fill="blue")
        draw.text((1380, 1110), "MERGE-918", font=small, fill="white")
        draw.polygon(((2750, 800), (3100, 1200), (2750, 1600), (2400, 1200)), fill="orange")
        draw.text((2480, 1130), "EXIT-305", font=small, fill="black")
        _right_arrow(draw, 920, 1200, 1250)
        _right_arrow(draw, 2050, 1200, 2400)
    elif spec.name == "status_grid":
        draw.rectangle((160, 120, 3040, 2280), fill="white")
        cards = (
            ((300, 260, 1450, 1050), "red", "CARD-541", "87"),
            ((1750, 260, 2900, 1050), "blue", "CARD-662", "42"),
            ((300, 1280, 1450, 1950), "green", "READY", "16"),
            ((1750, 1280, 2900, 1950), "purple", "WAIT", "05"),
        )
        for box, color, label, value in cards:
            draw.rounded_rectangle(box, radius=55, fill=color)
            draw.text((box[0] + 90, box[1] + 140), label, font=medium, fill="white")
            draw.text((box[0] + 420, box[1] + 390), value, font=large, fill="white")
        draw.text((1210, 2110), "FOOTER-719", font=large, fill="black")
    else:
        draw.rectangle((420, 100, 2780, 2300), fill="white")
        draw.line((950, 360, 950, 1940), fill=(40, 90, 160), width=24)
        entries = (
            (360, "起点", "08:15"),
            (880, "登记", "10:25"),
            (1400, "复核", "12:40"),
        )
        for top, label, value in entries:
            draw.ellipse((860, top - 70, 1040, top + 110), fill=(40, 90, 160))
            draw.text((1200, top - 30), label, font=medium, fill="black")
            draw.text((2050, top - 30), value, font=medium, fill="black")
        draw.line((600, 2020, 2600, 2020), fill="black", width=10)
        draw.text((650, 2080), "总额 73.60", font=medium, fill="black")
        draw.text((1900, 2080), "END-953", font=medium, fill="black")
    encoded = BytesIO()
    image.save(encoded, format="JPEG", quality=96, subsampling=1)
    return media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=FIXTURE_ORDER.index(spec.name), type="image"),
        status="ok",
        content=encoded.getvalue(),
        content_type="image/jpeg",
    )


def prepare_fixture(fixture: media_fetch.MediaFetchResult) -> image_preprocess.PreparedImage:
    result = image_preprocess.prepare_image(
        fixture,
        image_preprocess.ImagePreprocessConfig(
            max_input_pixels=24_000_000,
            max_output_pixels=8_000_000,
            max_dimension=8192,
            max_output_bytes=4_194_304,
            jpeg_quality=88,
        ),
    )
    if result.status != "ok":
        raise OutputBudgetBenchmarkError("preprocess_error")
    return result


def score_provider_text(fixture: str, text: object) -> OutputBudgetScore:
    spec = FIXTURES.get(str(fixture))
    if spec is None or type(text) is not str:
        return OutputBudgetScore(0, 0, 0, 0, 0, False)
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
    return OutputBudgetScore(
        required_text_count=len(spec.required_text),
        found_text_count=found_text,
        required_visual_count=len(spec.required_visual_groups),
        found_visual_count=found_visual,
        forbidden_hit_count=forbidden,
        final_sentinel_found=spec.final_sentinel.upper() in normalized,
    )


def offline_result() -> dict[str, object]:
    payload_bytes: list[int] = []
    payload_pixels: list[int] = []
    for fixture_name in FIXTURE_ORDER:
        prepared = prepare_fixture(build_fixture(fixture_name))
        payload_bytes.append(prepared.output_bytes)
        payload_pixels.append(prepared.width * prepared.height)
    return {
        "schema": SCHEMA,
        "status": "offline_ready",
        "mode": "offline",
        "fixture_count": len(FIXTURE_ORDER),
        "condition_order": list(CONDITION_ORDER),
        "repeat_count": REPEAT_COUNT,
        "scheduled_live_calls": len(call_schedule()),
        "expected_max_result_chars": EXPECTED_MAX_RESULT_CHARS,
        "provider_calls": 0,
        "network_calls": 0,
        "onebot_calls": 0,
        "qq_send_calls": 0,
        "payload": {
            "minimum_bytes": min(payload_bytes),
            "median_bytes": int(statistics.median(payload_bytes)),
            "maximum_bytes": max(payload_bytes),
            "median_pixels": int(statistics.median(payload_pixels)),
        },
        "conditions": {
            name: {
                "max_output_tokens": CONDITIONS[name].max_output_tokens,
                "character_safety_boundary": CONDITIONS[name].character_safety_boundary,
            }
            for name in CONDITION_ORDER
        },
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "provider_identity_hidden": True,
        "persistent": False,
    }


def run_benchmark(
    provider: vision.VisionProvider,
    *,
    invoker: BenchmarkInvoker | None = None,
) -> dict[str, object]:
    invoke = invoker or _invoke_provider
    prepared = {
        fixture: prepare_fixture(build_fixture(fixture)) for fixture in FIXTURE_ORDER
    }
    condition_providers = {
        condition: _provider_for_condition(provider, condition)
        for condition in CONDITION_ORDER
    }
    observations: list[OutputBudgetObservation] = []
    for fixture, repeat, condition in call_schedule():
        recognized, duration_ms = invoke(
            condition_providers[condition],
            prepared[fixture],
            fixture,
            condition,
            repeat,
        )
        text = recognized.text if type(recognized.text) is str else ""
        success = recognized.status == "ok" and bool(text.strip())
        observations.append(
            OutputBudgetObservation(
                fixture=fixture,
                condition=condition,
                repeat=repeat,
                success=success,
                error=_fixed_error(recognized.error if not success else ""),
                duration_ms=max(0, int(duration_ms)),
                returned_chars=min(4000, len(text)) if success else 0,
                score=score_provider_text(fixture, text if success else ""),
            )
        )
    return _aggregate(observations)


def run_live() -> dict[str, object]:
    provider = ocr_payload_benchmark.live_provider_from_env()
    _validate_live_control(provider)
    return run_benchmark(provider)


def _validate_live_control(provider: vision.VisionProvider) -> None:
    if not isinstance(provider, vision.OpenAICompatibleVisionProvider):
        raise OutputBudgetBenchmarkError("control_mismatch")
    if provider.max_output_tokens != 0:
        raise OutputBudgetBenchmarkError("control_mismatch")
    try:
        max_result_chars = int(provider.max_result_chars)
    except (TypeError, ValueError, OverflowError):
        raise OutputBudgetBenchmarkError("control_mismatch")
    if max_result_chars != EXPECTED_MAX_RESULT_CHARS:
        raise OutputBudgetBenchmarkError("control_mismatch")
    if (
        vision.output_tokens_for_vision_request(max_result_chars, 0)
        != CONDITIONS["W0"].max_output_tokens
    ):
        raise OutputBudgetBenchmarkError("control_mismatch")


def _provider_for_condition(
    provider: vision.VisionProvider,
    condition: str,
) -> vision.VisionProvider:
    if not isinstance(provider, vision.OpenAICompatibleVisionProvider):
        return provider
    return replace(
        provider,
        max_output_tokens=CONDITIONS[condition].max_output_tokens,
    )


def _aggregate(observations: list[OutputBudgetObservation]) -> dict[str, object]:
    by_condition = {
        condition: [item for item in observations if item.condition == condition]
        for condition in CONDITION_ORDER
    }
    control_latency = {
        (item.fixture, item.repeat): item.duration_ms for item in by_condition["W0"]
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
                "final_sentinel_found": sum(
                    1 for item in items if item.score.final_sentinel_found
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
        returned_lengths = [item.returned_chars for item in items]
        conditions[condition] = {
            "max_output_tokens": CONDITIONS[condition].max_output_tokens,
            "character_safety_boundary": (
                CONDITIONS[condition].character_safety_boundary
            ),
            "calls": len(items),
            "successes": sum(1 for item in items if item.success),
            "errors": dict(sorted(errors.items())),
            "latency_ms": _summary([item.duration_ms for item in items]),
            "returned_chars": _summary(returned_lengths),
            "returned_length_buckets": _length_buckets(returned_lengths),
            "text_required": text_required,
            "text_found": text_found,
            "text_recall": round(_ratio(text_found, text_required), 4),
            "visual_required": visual_required,
            "visual_found": visual_found,
            "visual_recall": round(_ratio(visual_found, visual_required), 4),
            "forbidden_hits": sum(item.score.forbidden_hit_count for item in items),
            "final_sentinels_found": sum(
                1 for item in items if item.score.final_sentinel_found
            ),
        }
    control = conditions["W0"]
    treatment_pass: dict[str, bool] = {}
    for condition in ("W1", "W2"):
        treatment = conditions[condition]
        paired_latency_reduction = _median_float(
            _reduction(item.duration_ms, control_latency[(item.fixture, item.repeat)])
            for item in by_condition[condition]
        )
        per_fixture_noninferior = all(
            fixture_counts[alias][condition]["text_found"]
            >= fixture_counts[alias]["W0"]["text_found"]
            and fixture_counts[alias][condition]["visual_found"]
            >= fixture_counts[alias]["W0"]["visual_found"]
            for alias in fixture_counts
        )
        length_safe = bool(
            treatment["returned_chars"]["p90"]
            <= treatment["character_safety_boundary"]
        )
        final_sentinels_complete = bool(
            treatment["final_sentinels_found"] == EXPECTED_CALLS_PER_CONDITION
        )
        passed = bool(
            control["calls"] == EXPECTED_CALLS_PER_CONDITION
            and treatment["calls"] == EXPECTED_CALLS_PER_CONDITION
            and control["successes"] == control["calls"]
            and treatment["successes"] == treatment["calls"]
            and treatment["text_recall"] >= control["text_recall"]
            and treatment["text_recall"] >= 0.98
            and treatment["visual_recall"] >= control["visual_recall"]
            and treatment["visual_recall"] >= 0.95
            and per_fixture_noninferior
            and control["forbidden_hits"] == 0
            and treatment["forbidden_hits"] == 0
            and paired_latency_reduction >= 0.10
            and length_safe
            and final_sentinels_complete
        )
        treatment.update(
            paired_median_latency_reduction_vs_w0=round(
                paired_latency_reduction, 4
            ),
            per_fixture_noninferior=per_fixture_noninferior,
            returned_length_safe=length_safe,
            final_sentinels_complete=final_sentinels_complete,
            gate_passed=passed,
        )
        treatment_pass[condition] = passed
    conditions["W0"]["gate_passed"] = False
    selected = (
        "W2"
        if treatment_pass.get("W2")
        else "W1"
        if treatment_pass.get("W1")
        else "none"
    )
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
        "fixture_counts": fixture_counts,
        "selected_condition": selected,
        "branch_terminated": selected == "none",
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
        prompt=BENCHMARK_PROMPT,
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
        raise OutputBudgetBenchmarkError("font_unavailable")


def _right_arrow(draw, left: int, middle: int, right: int) -> None:
    draw.line((left, middle, right - 120, middle), fill="black", width=28)
    draw.polygon(
        ((right - 120, middle - 90), (right, middle), (right - 120, middle + 90)),
        fill="black",
    )


def _fixed_error(value: object) -> str:
    error = str(value or "none").strip().lower()
    return error if error in _FIXED_ERRORS else "unknown"


def _ratio(numerator: int, denominator: int) -> float:
    return 1.0 if denominator == 0 else numerator / denominator


def _reduction(treatment: float, control: float) -> float:
    return 0.0 if control <= 0 else (control - treatment) / control


def _median_float(values) -> float:
    materialized = list(values)
    return float(statistics.median(materialized)) if materialized else 0.0


def _summary(values: list[int]) -> dict[str, int]:
    if not values:
        return {"p50": 0, "p90": 0, "max": 0}
    ordered = sorted(max(0, int(value)) for value in values)
    return {
        "p50": ordered[math.ceil(len(ordered) * 0.50) - 1],
        "p90": ordered[math.ceil(len(ordered) * 0.90) - 1],
        "max": ordered[-1],
    }


def _length_buckets(values: list[int]) -> dict[str, int]:
    buckets = {"0": 0, "1_120": 0, "121_400": 0, "401_800": 0, "801_plus": 0}
    for value in values:
        if value <= 0:
            buckets["0"] += 1
        elif value <= 120:
            buckets["1_120"] += 1
        elif value <= 400:
            buckets["121_400"] += 1
        elif value <= 800:
            buckets["401_800"] += 1
        else:
            buckets["801_plus"] += 1
    return buckets


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Invented-only semantic OCR output-token budget ablation."
    )
    parser.add_argument("--live", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        result = run_live() if arguments.live else offline_result()
    except OutputBudgetBenchmarkError as exc:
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
