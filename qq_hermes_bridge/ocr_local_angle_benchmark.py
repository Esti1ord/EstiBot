"""Deterministic invented-only local OCR angle-classifier confirmation."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from io import BytesIO
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import time
from typing import Any, Protocol

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover - exercised through the fixed availability gate
    Image = None
    ImageDraw = None
    ImageFont = None

from . import local_ocr


SCHEMA = "ocr-local-angle-confirmation-v1"
CONTROL = "control"
TREATMENT = "angle_cls"
ARMS = (CONTROL, TREATMENT)
REPEATS = 3
FONT_PATH = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc")
FONT_INDEX = 0
IMAGE_SIZE = (1100, 380)
FONT_SIZE = 48
MIN_FULL_RECALL_GAIN = 0.20
MAX_TREATMENT_MEDIAN_MS = 250.0
MAX_TREATMENT_P90_MS = 400
MAX_TREATMENT_MS = 1199
MAX_MEDIAN_OVERHEAD_MS = 100.0
FIXTURE_HASHES = {
    "F0": "1ccb8dc6a6dc1f6ee015109a2c29b0adc64f46f823ce3dd7a36a88ad49fe0291",
    "F1": "467f3bf63ff6b2a39fb01023fd3aa7e03eaf572083a5dcf13ddd092d1cb60798",
    "F2": "49b07e637c7890e88c6f01116ca8993be2af8515642dfad337080302df3acf42",
    "F3": "625ef1554a7f09b149dac20cab641da46a924eea6a88aa9b459998657e763dd4",
    "F4": "6d43a7be733d7be8a2ba7f75a3b6b4f8147cdb419a90c090a98a6fb44c3db1a8",
    "F5": "2c8a48a1386958c7b460b2e8b794af2016269b158c9b4522e00ac208d1f69a9c",
}
ORTHOGONAL_FAMILIES = ("F3", "F4", "F5")
NON_REGRESSION_FAMILIES = ("F0", "F1", "F2")
_ERROR_CODES = frozenset({
    "angle_benchmark:type",
    "angle_benchmark:font",
    "angle_benchmark:fixture",
    "angle_benchmark:execution",
    "angle_benchmark:result",
})
_FORBIDDEN_OUTPUT = (
    "ocr_text",
    "image_bytes",
    "fixture_text",
    "expected_tokens",
    "font_path",
    "input_path",
    "group_id",
    "user_id",
    "message_id",
    "provider",
    "endpoint",
    "credential",
    "prompt",
    "AXIS",
    "SLOPE",
    "LEAN",
    "TURN",
    "FLIP",
    "SPIN",
    "基准",
    "倾斜",
    "旋转",
    "倒置",
)


class OCRLocalAngleBenchmarkError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _ERROR_CODES else "angle_benchmark:execution"
        super().__init__(safe)
        self.code = safe


@dataclass(frozen=True, slots=True)
class AngleFixture:
    family: str
    angle: int
    lines: tuple[str, str] = field(repr=False)
    expected: tuple[str, ...] = field(repr=False)

    def __post_init__(self) -> None:
        if self.family not in {f"F{index}" for index in range(6)}:
            raise ValueError("invalid family")
        if type(self.angle) is not int or self.angle < -180 or self.angle > 270:
            raise ValueError("invalid angle")
        if (
            type(self.lines) is not tuple
            or len(self.lines) != 2
            or any(type(value) is not str or not value for value in self.lines)
        ):
            raise TypeError("invalid lines")
        if (
            type(self.expected) is not tuple
            or len(self.expected) != 4
            or any(type(value) is not str or not value for value in self.expected)
        ):
            raise TypeError("invalid expected markers")


@dataclass(frozen=True, slots=True)
class ScheduledCall:
    family: str
    repeat: int
    arm: str

    def __post_init__(self) -> None:
        if self.family not in {f"F{index}" for index in range(6)}:
            raise ValueError("invalid family")
        if type(self.repeat) is not int or self.repeat < 0 or self.repeat >= REPEATS:
            raise ValueError("invalid repeat")
        if self.arm not in ARMS:
            raise ValueError("invalid arm")


class LocalEngine(Protocol):
    def warmup(self) -> local_ocr.LocalOCRResult: ...
    def recognize(self, content: bytes) -> local_ocr.LocalOCRResult: ...


EngineFactory = Callable[[local_ocr.LocalOCRConfig], LocalEngine]
Clock = Callable[[], float]


def fixture_definitions() -> tuple[AngleFixture, ...]:
    return (
        AngleFixture("F0", 0, ("AXIS 731", "基准 文本"), ("AXIS", "731", "基准", "文本")),
        AngleFixture("F1", 12, ("SLOPE 482", "正向 轻斜"), ("SLOPE", "482", "正向", "轻斜")),
        AngleFixture("F2", -12, ("LEAN 915", "反向 轻斜"), ("LEAN", "915", "反向", "轻斜")),
        AngleFixture("F3", 90, ("TURN 364", "九十 转向"), ("TURN", "364", "九十", "转向")),
        AngleFixture("F4", 180, ("FLIP 827", "上下 倒置"), ("FLIP", "827", "上下", "倒置")),
        AngleFixture("F5", 270, ("SPIN 546", "二七零 转向"), ("SPIN", "546", "二七零", "转向")),
    )


def control_config() -> local_ocr.LocalOCRConfig:
    return local_ocr.LocalOCRConfig(
        det_max_side=1024,
        use_angle_cls=False,
        min_confidence=0.50,
        max_lines=64,
        max_result_chars=800,
    )


def treatment_config() -> local_ocr.LocalOCRConfig:
    return local_ocr.LocalOCRConfig(
        det_max_side=1024,
        use_angle_cls=True,
        min_confidence=0.50,
        max_lines=64,
        max_result_chars=800,
    )


def render_fixtures() -> dict[str, bytes]:
    if Image is None or ImageDraw is None or ImageFont is None:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:font")
    try:
        font_available = FONT_PATH.is_file()
    except OSError:
        font_available = False
    if not font_available:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:font")
    try:
        font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE, index=FONT_INDEX)
    except OSError:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:font") from None
    rendered: dict[str, bytes] = {}
    for fixture in fixture_definitions():
        image = Image.new("RGB", IMAGE_SIZE, "white")
        draw = ImageDraw.Draw(image)
        draw.text((55, 65), fixture.lines[0], font=font, fill="black")
        draw.text((55, 175), fixture.lines[1], font=font, fill="black")
        if fixture.angle:
            image = image.rotate(fixture.angle, expand=True, fillcolor="white")
        output = BytesIO()
        image.save(output, format="PNG")
        rendered[fixture.family] = output.getvalue()
    actual_hashes = {
        family: hashlib.sha256(content).hexdigest()
        for family, content in rendered.items()
    }
    if actual_hashes != FIXTURE_HASHES:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:fixture")
    return rendered


def fixed_schedule() -> tuple[ScheduledCall, ...]:
    calls: list[ScheduledCall] = []
    fixtures = fixture_definitions()
    for repeat in range(REPEATS):
        for index, fixture in enumerate(fixtures):
            order = ARMS if (repeat + index) % 2 == 0 else tuple(reversed(ARMS))
            for arm in order:
                calls.append(ScheduledCall(fixture.family, repeat, arm))
    return tuple(calls)


def run_benchmark(
    engine_factory: EngineFactory | None = None,
    *,
    clock: Clock = time.monotonic,
) -> dict[str, Any]:
    factory = (
        engine_factory
        if callable(engine_factory)
        else lambda config: local_ocr.RapidOCRLocalEngine(config)
    )
    configs = {
        CONTROL: control_config(),
        TREATMENT: treatment_config(),
    }
    try:
        fixtures = render_fixtures()
        engines = {arm: factory(configs[arm]) for arm in ARMS}
        warmups = {arm: engines[arm].warmup() for arm in ARMS}
    except OCRLocalAngleBenchmarkError:
        raise
    except Exception:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:execution") from None
    rows: list[dict[str, Any]] = []
    definitions = {item.family: item for item in fixture_definitions()}
    try:
        for call in fixed_schedule():
            started = clock()
            result = engines[call.arm].recognize(fixtures[call.family])
            duration_ms = max(0, min(3_600_000, int(round((clock() - started) * 1000))))
            if type(result) is not local_ocr.LocalOCRResult:
                raise TypeError("invalid local result")
            expected = definitions[call.family].expected
            hits = _marker_hits(result.text, expected) if result.status == "ok" else 0
            rows.append({
                "family": call.family,
                "repeat": call.repeat,
                "arm": call.arm,
                "status": result.status,
                "hits": hits,
                "marker_total": len(expected),
                "duration_ms": duration_ms,
            })
    except Exception:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:execution") from None
    result = _aggregate_result(rows, warmups)
    validate_result(result)
    return result


def validate_result(value: object) -> dict[str, Any]:
    if type(value) is not dict:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    expected_keys = {
        "schema", "status", "passed", "selected", "production_unchanged",
        "content_hidden", "identifiers_hidden", "fixture_count", "repeat_count",
        "schedule_calls", "single_changed_field", "arms", "contrasts", "gates",
    }
    if set(value) != expected_keys:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    if value.get("schema") != SCHEMA:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    if value.get("status") not in {"passed", "gate_failed"}:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    if type(value.get("passed")) is not bool:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    if value.get("selected") not in {"angle_cls", "none"}:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    for key in ("production_unchanged", "content_hidden", "identifiers_hidden", "single_changed_field"):
        if value.get(key) is not True:
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    if (
        value.get("fixture_count") != 6
        or value.get("repeat_count") != REPEATS
        or value.get("schedule_calls") != 36
    ):
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    arms = value.get("arms")
    if type(arms) is not dict or set(arms) != set(ARMS):
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    family_keys = {f"F{index}" for index in range(6)}
    for arm in ARMS:
        stats = arms.get(arm)
        if type(stats) is not dict or set(stats) != {
            "warmup_ok", "calls", "ok", "full_recall", "marker_hits",
            "marker_total", "token_recall", "full_recall_rate", "duration_ms",
            "families",
        }:
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        numeric = ("calls", "ok", "full_recall", "marker_hits", "marker_total")
        if any(type(stats.get(key)) is not int or stats[key] < 0 for key in numeric):
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        if stats["calls"] != 18 or stats["marker_total"] != 72:
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        if not (
            stats["ok"] <= stats["calls"]
            and stats["full_recall"] <= stats["calls"]
            and stats["marker_hits"] <= stats["marker_total"]
        ):
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        if type(stats.get("warmup_ok")) is not bool:
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        expected_token = round(stats["marker_hits"] / stats["marker_total"], 6)
        expected_full = round(stats["full_recall"] / stats["calls"], 6)
        if stats.get("token_recall") != expected_token:
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        if stats.get("full_recall_rate") != expected_full:
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        durations = stats.get("duration_ms")
        if (
            type(durations) is not dict
            or set(durations) != {"median", "p90", "max"}
            or type(durations.get("median")) not in {int, float}
            or not math.isfinite(float(durations["median"]))
            or type(durations.get("p90")) is not int
            or type(durations.get("max")) is not int
            or not 0 <= durations["median"] <= durations["p90"] <= durations["max"] <= 3_600_000
        ):
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        families = stats.get("families")
        if type(families) is not dict or set(families) != family_keys:
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        if any(type(count) is not int or count < 0 or count > REPEATS for count in families.values()):
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
        if sum(families.values()) != stats["full_recall"]:
            raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    contrasts = value.get("contrasts")
    if type(contrasts) is not dict or set(contrasts) != {
        "full_recall_gain", "median_overhead_ms", "orthogonal_improved_families",
        "non_regression_families",
    }:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    control = arms[CONTROL]
    treatment = arms[TREATMENT]
    expected_gain = round(
        treatment["full_recall_rate"] - control["full_recall_rate"],
        6,
    )
    expected_overhead = round(
        float(treatment["duration_ms"]["median"])
        - float(control["duration_ms"]["median"]),
        3,
    )
    expected_improved = sum(
        treatment["families"][family] > control["families"][family]
        for family in ORTHOGONAL_FAMILIES
    )
    expected_non_regression = sum(
        treatment["families"][family] >= control["families"][family]
        for family in NON_REGRESSION_FAMILIES
    )
    if contrasts != {
        "full_recall_gain": expected_gain,
        "median_overhead_ms": expected_overhead,
        "orthogonal_improved_families": expected_improved,
        "non_regression_families": expected_non_regression,
    }:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    expected_gates = _gates(arms, contrasts)
    gates = value.get("gates")
    if gates != expected_gates or any(type(item) is not bool for item in gates.values()):
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    passed = all(gates.values())
    if value["passed"] is not passed:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    if value["status"] != ("passed" if passed else "gate_failed"):
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    if value["selected"] != ("angle_cls" if passed else "none"):
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    if any(item in rendered for item in _FORBIDDEN_OUTPUT):
        raise OCRLocalAngleBenchmarkError("angle_benchmark:result")
    return value


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments:
        print(_error_json("angle_benchmark:type"))
        return 2
    try:
        result = run_benchmark()
    except OCRLocalAngleBenchmarkError as exc:
        print(_error_json(exc.code))
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return 0 if result["passed"] else 1


def _aggregate_result(
    rows: list[dict[str, Any]],
    warmups: dict[str, local_ocr.LocalOCRResult],
) -> dict[str, Any]:
    if len(rows) != 36:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:execution")
    arms = {
        arm: _aggregate_arm(
            [row for row in rows if row.get("arm") == arm],
            warmups.get(arm),
        )
        for arm in ARMS
    }
    contrasts = {
        "full_recall_gain": round(
            arms[TREATMENT]["full_recall_rate"]
            - arms[CONTROL]["full_recall_rate"],
            6,
        ),
        "median_overhead_ms": round(
            float(arms[TREATMENT]["duration_ms"]["median"])
            - float(arms[CONTROL]["duration_ms"]["median"]),
            3,
        ),
        "orthogonal_improved_families": sum(
            arms[TREATMENT]["families"][family]
            > arms[CONTROL]["families"][family]
            for family in ORTHOGONAL_FAMILIES
        ),
        "non_regression_families": sum(
            arms[TREATMENT]["families"][family]
            >= arms[CONTROL]["families"][family]
            for family in NON_REGRESSION_FAMILIES
        ),
    }
    gates = _gates(arms, contrasts)
    passed = all(gates.values())
    return {
        "schema": SCHEMA,
        "status": "passed" if passed else "gate_failed",
        "passed": passed,
        "selected": "angle_cls" if passed else "none",
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "fixture_count": 6,
        "repeat_count": REPEATS,
        "schedule_calls": len(rows),
        "single_changed_field": _single_changed_field(),
        "arms": arms,
        "contrasts": contrasts,
        "gates": gates,
    }


def _aggregate_arm(
    rows: list[dict[str, Any]],
    warmup: local_ocr.LocalOCRResult | None,
) -> dict[str, Any]:
    if len(rows) != 18:
        raise OCRLocalAngleBenchmarkError("angle_benchmark:execution")
    durations = sorted(int(row["duration_ms"]) for row in rows)
    full_by_family = {
        f"F{index}": sum(
            row["family"] == f"F{index}"
            and row["hits"] == row["marker_total"]
            for row in rows
        )
        for index in range(6)
    }
    marker_hits = sum(int(row["hits"]) for row in rows)
    marker_total = sum(int(row["marker_total"]) for row in rows)
    full_recall = sum(full_by_family.values())
    return {
        "warmup_ok": type(warmup) is local_ocr.LocalOCRResult
        and warmup.status == "ok",
        "calls": len(rows),
        "ok": sum(row["status"] == "ok" for row in rows),
        "full_recall": full_recall,
        "marker_hits": marker_hits,
        "marker_total": marker_total,
        "token_recall": round(marker_hits / marker_total, 6),
        "full_recall_rate": round(full_recall / len(rows), 6),
        "duration_ms": {
            "median": float(statistics.median(durations)),
            "p90": _percentile(durations, 0.90),
            "max": max(durations),
        },
        "families": full_by_family,
    }


def _gates(
    arms: dict[str, dict[str, Any]],
    contrasts: dict[str, Any],
) -> dict[str, bool]:
    treatment = arms[TREATMENT]
    return {
        "control_warmup": arms[CONTROL]["warmup_ok"] is True,
        "treatment_warmup": treatment["warmup_ok"] is True,
        "treatment_all_ok": treatment["ok"] == 18,
        "treatment_token_recall": treatment["token_recall"] == 1.0,
        "treatment_full_recall": treatment["full_recall_rate"] == 1.0,
        "non_regression": contrasts["non_regression_families"] == 3,
        "orthogonal_improvement": contrasts["orthogonal_improved_families"] >= 2,
        "full_recall_gain": contrasts["full_recall_gain"] >= MIN_FULL_RECALL_GAIN,
        "treatment_median": (
            treatment["duration_ms"]["median"] <= MAX_TREATMENT_MEDIAN_MS
        ),
        "treatment_p90": treatment["duration_ms"]["p90"] <= MAX_TREATMENT_P90_MS,
        "treatment_max": treatment["duration_ms"]["max"] <= MAX_TREATMENT_MS,
        "median_overhead": (
            contrasts["median_overhead_ms"] <= MAX_MEDIAN_OVERHEAD_MS
        ),
    }


def _single_changed_field() -> bool:
    control = control_config()
    treatment = treatment_config()
    fields = (
        "det_max_side",
        "min_confidence",
        "max_lines",
        "max_result_chars",
    )
    return (
        control.use_angle_cls is False
        and treatment.use_angle_cls is True
        and all(getattr(control, key) == getattr(treatment, key) for key in fields)
    )


def _marker_hits(text: object, expected: tuple[str, ...]) -> int:
    if type(text) is not str:
        return 0
    normalized = "".join(text.upper().split())
    return sum(
        "".join(marker.upper().split()) in normalized
        for marker in expected
    )


def _percentile(values: list[int], fraction: float) -> int:
    if not values:
        return 0
    index = min(len(values) - 1, max(0, math.ceil(len(values) * fraction) - 1))
    return values[index]


def _error_json(code: str) -> str:
    safe = code if code in _ERROR_CODES else "angle_benchmark:execution"
    return json.dumps(
        {
            "schema": SCHEMA,
            "status": "benchmark_error",
            "error": safe,
            "content_hidden": True,
            "identifiers_hidden": True,
            "production_unchanged": True,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


if __name__ == "__main__":
    raise SystemExit(main())
