"""Deterministic invented-only local OCR detector max-side confirmation."""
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
except ImportError:  # pragma: no cover - exercised through the fixed gate
    Image = None
    ImageDraw = None
    ImageFont = None

from . import local_ocr


SCHEMA = "ocr-local-det-side-confirmation-v1"
CONTROL = "side_1024"
TREATMENT = "side_1600"
ARMS = (CONTROL, TREATMENT)
REPEATS = 3
FONT_PATH = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc")
FONT_INDEX = 0
CONTROL_SIDE = 1024
TREATMENT_SIDE = 1600
MIN_TREATMENT_TOKEN_RECALL = 0.95
MIN_TREATMENT_FULL_RECALL = 0.833333
MIN_FULL_RECALL_GAIN = 0.15
MAX_TREATMENT_MEDIAN_MS = 450.0
MAX_TREATMENT_P90_MS = 900
MAX_TREATMENT_MS = 1199
MAX_MEDIAN_OVERHEAD_MS = 300.0
FIXTURE_HASHES = {
    "F0": "9e159ca07375a862dc98807d3c0acc86eb3e55f6e4d3226ba2c5646c2ca1cc5a",
    "F1": "d9d324dc5579fa875e34734035616a6a79cbe43bbdf7a68ae70a693aa3f9d623",
    "F2": "91a42d10435f6f78d993225d38d50a9b24d7a75dc851bfa4397c9d1394297144",
    "F3": "d4604904710d57ac5f457fb8a8aff9b3453a6d2f725bcc46359a820577323075",
    "F4": "59418ba9b0164750e457837044cc9c72d744c464716c6a8dc0898256b4d0692d",
    "F5": "13b8a5040831bbe5de3818da5a82c9775cecc6e6dd9f6661c867effd241145e2",
}
RESOLUTION_FAMILIES = ("F2", "F3", "F4", "F5")
EASY_FAMILIES = ("F0",)
_ERROR_CODES = frozenset({
    "det_side_benchmark:type",
    "det_side_benchmark:font",
    "det_side_benchmark:fixture",
    "det_side_benchmark:execution",
    "det_side_benchmark:result",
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
    "HARBOR",
    "LUMEN",
    "MATRIX",
    "TOWER",
    "ORBIT",
    "QUARTZ",
    "港湾",
    "微光",
    "矩阵",
    "长图",
    "轨道",
    "方格",
)


class OCRLocalDetSideBenchmarkError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _ERROR_CODES else "det_side_benchmark:execution"
        super().__init__(safe)
        self.code = safe


@dataclass(frozen=True, slots=True)
class TextPlacement:
    x: int
    y: int
    text: str = field(repr=False)

    def __post_init__(self) -> None:
        if type(self.x) is not int or type(self.y) is not int:
            raise TypeError("invalid placement")
        if self.x < 0 or self.y < 0 or type(self.text) is not str or not self.text:
            raise ValueError("invalid placement")


@dataclass(frozen=True, slots=True)
class DetSideFixture:
    family: str
    size: tuple[int, int]
    font_size: int
    placements: tuple[TextPlacement, ...] = field(repr=False)
    expected: tuple[str, ...] = field(repr=False)

    def __post_init__(self) -> None:
        if self.family not in {f"F{index}" for index in range(6)}:
            raise ValueError("invalid family")
        if (
            type(self.size) is not tuple
            or len(self.size) != 2
            or any(type(value) is not int for value in self.size)
            or not 640 <= self.size[0] <= 4096
            or not 640 <= self.size[1] <= 4096
        ):
            raise ValueError("invalid size")
        if type(self.font_size) is not int or not 16 <= self.font_size <= 96:
            raise ValueError("invalid font size")
        if (
            type(self.placements) is not tuple
            or not 2 <= len(self.placements) <= 12
            or any(type(value) is not TextPlacement for value in self.placements)
        ):
            raise TypeError("invalid placements")
        if any(
            placement.x >= self.size[0] or placement.y >= self.size[1]
            for placement in self.placements
        ):
            raise ValueError("placement out of bounds")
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


def fixture_definitions() -> tuple[DetSideFixture, ...]:
    return (
        DetSideFixture(
            "F0",
            (1600, 900),
            52,
            (
                TextPlacement(80, 120, "HARBOR 731"),
                TextPlacement(80, 270, "港湾 清单"),
            ),
            ("HARBOR", "731", "港湾", "清单"),
        ),
        DetSideFixture(
            "F1",
            (2560, 1440),
            28,
            (
                TextPlacement(100, 110, "LUMEN 482"),
                TextPlacement(100, 260, "微光 面板"),
                TextPlacement(100, 470, "ALPHA 17"),
                TextPlacement(100, 620, "状态 正常"),
            ),
            ("LUMEN", "482", "微光", "面板"),
        ),
        DetSideFixture(
            "F2",
            (2200, 1400),
            26,
            (
                TextPlacement(90, 90, "MATRIX 915"),
                TextPlacement(90, 230, "矩阵 双栏"),
                TextPlacement(90, 470, "LEFT 204"),
                TextPlacement(1190, 90, "RIGHT 608"),
                TextPlacement(1190, 230, "布局 稳定"),
                TextPlacement(1190, 470, "QUEUE 33"),
            ),
            ("MATRIX", "915", "矩阵", "双栏"),
        ),
        DetSideFixture(
            "F3",
            (1200, 3200),
            30,
            (
                TextPlacement(70, 90, "TOWER 364"),
                TextPlacement(70, 260, "长图 节点"),
                TextPlacement(70, 1080, "MIDDLE 57"),
                TextPlacement(70, 2020, "LOWER 86"),
                TextPlacement(70, 2860, "END 12"),
            ),
            ("TOWER", "364", "长图", "节点"),
        ),
        DetSideFixture(
            "F4",
            (3200, 1200),
            30,
            (
                TextPlacement(90, 100, "ORBIT 827"),
                TextPlacement(90, 270, "轨道 看板"),
                TextPlacement(1120, 100, "CENTER 45"),
                TextPlacement(2170, 100, "RIGHT 73"),
                TextPlacement(2170, 270, "状态 平稳"),
            ),
            ("ORBIT", "827", "轨道", "看板"),
        ),
        DetSideFixture(
            "F5",
            (2400, 2400),
            25,
            (
                TextPlacement(80, 90, "QUARTZ 546"),
                TextPlacement(80, 230, "方格 索引"),
                TextPlacement(80, 710, "CELL 18"),
                TextPlacement(1240, 710, "CELL 29"),
                TextPlacement(80, 1420, "CELL 37"),
                TextPlacement(1240, 1420, "CELL 41"),
            ),
            ("QUARTZ", "546", "方格", "索引"),
        ),
    )


def control_config() -> local_ocr.LocalOCRConfig:
    return local_ocr.LocalOCRConfig(
        det_max_side=CONTROL_SIDE,
        use_angle_cls=True,
        min_confidence=0.50,
        max_lines=64,
        max_result_chars=800,
    )


def treatment_config() -> local_ocr.LocalOCRConfig:
    return local_ocr.LocalOCRConfig(
        det_max_side=TREATMENT_SIDE,
        use_angle_cls=True,
        min_confidence=0.50,
        max_lines=64,
        max_result_chars=800,
    )


def _render_fixture_bytes() -> dict[str, bytes]:
    if Image is None or ImageDraw is None or ImageFont is None:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:font")
    try:
        font_available = FONT_PATH.is_file()
    except OSError:
        font_available = False
    if not font_available:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:font")
    rendered: dict[str, bytes] = {}
    for fixture in fixture_definitions():
        try:
            font = ImageFont.truetype(
                str(FONT_PATH),
                fixture.font_size,
                index=FONT_INDEX,
            )
        except OSError:
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:font") from None
        image = Image.new("RGB", fixture.size, "white")
        draw = ImageDraw.Draw(image)
        for placement in fixture.placements:
            draw.text(
                (placement.x, placement.y),
                placement.text,
                font=font,
                fill="black",
            )
        output = BytesIO()
        image.save(output, format="PNG")
        rendered[fixture.family] = output.getvalue()
    return rendered


def render_fixtures() -> dict[str, bytes]:
    rendered = _render_fixture_bytes()
    actual_hashes = {
        family: hashlib.sha256(content).hexdigest()
        for family, content in rendered.items()
    }
    if actual_hashes != FIXTURE_HASHES:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:fixture")
    return rendered


def fixed_schedule() -> tuple[ScheduledCall, ...]:
    calls: list[ScheduledCall] = []
    for repeat in range(REPEATS):
        for index, fixture in enumerate(fixture_definitions()):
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
    except OCRLocalDetSideBenchmarkError:
        raise
    except Exception:
        raise OCRLocalDetSideBenchmarkError(
            "det_side_benchmark:execution"
        ) from None
    rows: list[dict[str, Any]] = []
    definitions = {item.family: item for item in fixture_definitions()}
    try:
        for call in fixed_schedule():
            started = clock()
            result = engines[call.arm].recognize(fixtures[call.family])
            duration_ms = max(
                0,
                min(3_600_000, int(round((clock() - started) * 1000))),
            )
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
        raise OCRLocalDetSideBenchmarkError(
            "det_side_benchmark:execution"
        ) from None
    result = _aggregate_result(rows, warmups)
    validate_result(result)
    return result


def validate_result(value: object) -> dict[str, Any]:
    if type(value) is not dict:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    expected_keys = {
        "schema", "status", "passed", "selected", "production_unchanged",
        "content_hidden", "identifiers_hidden", "fixture_count", "repeat_count",
        "schedule_calls", "single_changed_field", "arms", "contrasts", "gates",
    }
    if set(value) != expected_keys or value.get("schema") != SCHEMA:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    if value.get("status") not in {"passed", "gate_failed"}:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    if type(value.get("passed")) is not bool:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    if value.get("selected") not in {"det_max_side_1600", "none"}:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    for key in (
        "production_unchanged",
        "content_hidden",
        "identifiers_hidden",
        "single_changed_field",
    ):
        if value.get(key) is not True:
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    if (
        value.get("fixture_count") != 6
        or value.get("repeat_count") != REPEATS
        or value.get("schedule_calls") != 36
    ):
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    arms = value.get("arms")
    if type(arms) is not dict or set(arms) != set(ARMS):
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    family_keys = {f"F{index}" for index in range(6)}
    for arm in ARMS:
        stats = arms.get(arm)
        if type(stats) is not dict or set(stats) != {
            "warmup_ok", "calls", "ok", "full_recall", "marker_hits",
            "marker_total", "token_recall", "full_recall_rate", "duration_ms",
            "families",
        }:
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        numeric = ("calls", "ok", "full_recall", "marker_hits", "marker_total")
        if any(
            type(stats.get(key)) is not int or stats[key] < 0
            for key in numeric
        ):
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        if stats["calls"] != 18 or stats["marker_total"] != 72:
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        if not (
            stats["ok"] <= stats["calls"]
            and stats["full_recall"] <= stats["calls"]
            and stats["marker_hits"] <= stats["marker_total"]
        ):
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        if type(stats.get("warmup_ok")) is not bool:
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        if stats.get("token_recall") != round(
            stats["marker_hits"] / stats["marker_total"],
            6,
        ):
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        if stats.get("full_recall_rate") != round(
            stats["full_recall"] / stats["calls"],
            6,
        ):
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        durations = stats.get("duration_ms")
        if (
            type(durations) is not dict
            or set(durations) != {"median", "p90", "max"}
            or type(durations.get("median")) not in {int, float}
            or not math.isfinite(float(durations["median"]))
            or type(durations.get("p90")) is not int
            or type(durations.get("max")) is not int
            or not (
                0
                <= durations["median"]
                <= durations["p90"]
                <= durations["max"]
                <= 3_600_000
            )
        ):
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        families = stats.get("families")
        if type(families) is not dict or set(families) != family_keys:
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        if any(
            type(count) is not int or count < 0 or count > REPEATS
            for count in families.values()
        ):
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
        if sum(families.values()) != stats["full_recall"]:
            raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    contrasts = value.get("contrasts")
    if type(contrasts) is not dict or set(contrasts) != {
        "full_recall_gain",
        "median_overhead_ms",
        "resolution_improved_families",
        "easy_non_regression_families",
    }:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    control = arms[CONTROL]
    treatment = arms[TREATMENT]
    expected_contrasts = {
        "full_recall_gain": round(
            treatment["full_recall_rate"] - control["full_recall_rate"],
            6,
        ),
        "median_overhead_ms": round(
            float(treatment["duration_ms"]["median"])
            - float(control["duration_ms"]["median"]),
            3,
        ),
        "resolution_improved_families": sum(
            treatment["families"][family] > control["families"][family]
            for family in RESOLUTION_FAMILIES
        ),
        "easy_non_regression_families": sum(
            treatment["families"][family] >= control["families"][family]
            for family in EASY_FAMILIES
        ),
    }
    if contrasts != expected_contrasts:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    expected_gates = _gates(arms, contrasts)
    gates = value.get("gates")
    if (
        gates != expected_gates
        or any(type(item) is not bool for item in gates.values())
    ):
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    passed = all(gates.values())
    if value["passed"] is not passed:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    if value["status"] != ("passed" if passed else "gate_failed"):
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    expected_selection = "det_max_side_1600" if passed else "none"
    if value["selected"] != expected_selection:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    if any(item in rendered for item in _FORBIDDEN_OUTPUT):
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:result")
    return value


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments:
        print(_error_json("det_side_benchmark:type"))
        return 2
    try:
        result = run_benchmark()
    except OCRLocalDetSideBenchmarkError as exc:
        print(_error_json(exc.code))
        return 2
    print(json.dumps(
        result,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ))
    return 0 if result["passed"] else 1


def _aggregate_result(
    rows: list[dict[str, Any]],
    warmups: dict[str, local_ocr.LocalOCRResult],
) -> dict[str, Any]:
    if len(rows) != 36:
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:execution")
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
        "resolution_improved_families": sum(
            arms[TREATMENT]["families"][family]
            > arms[CONTROL]["families"][family]
            for family in RESOLUTION_FAMILIES
        ),
        "easy_non_regression_families": sum(
            arms[TREATMENT]["families"][family]
            >= arms[CONTROL]["families"][family]
            for family in EASY_FAMILIES
        ),
    }
    gates = _gates(arms, contrasts)
    passed = all(gates.values())
    return {
        "schema": SCHEMA,
        "status": "passed" if passed else "gate_failed",
        "passed": passed,
        "selected": "det_max_side_1600" if passed else "none",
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
        raise OCRLocalDetSideBenchmarkError("det_side_benchmark:execution")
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
        "warmup_ok": (
            type(warmup) is local_ocr.LocalOCRResult
            and warmup.status == "ok"
        ),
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
        "treatment_token_recall": (
            treatment["token_recall"] >= MIN_TREATMENT_TOKEN_RECALL
        ),
        "treatment_full_recall": (
            treatment["full_recall_rate"] >= MIN_TREATMENT_FULL_RECALL
        ),
        "easy_non_regression": (
            contrasts["easy_non_regression_families"] == len(EASY_FAMILIES)
        ),
        "resolution_improvement": (
            contrasts["resolution_improved_families"] >= 2
        ),
        "full_recall_gain": (
            contrasts["full_recall_gain"] >= MIN_FULL_RECALL_GAIN
        ),
        "treatment_median": (
            treatment["duration_ms"]["median"] <= MAX_TREATMENT_MEDIAN_MS
        ),
        "treatment_p90": (
            treatment["duration_ms"]["p90"] <= MAX_TREATMENT_P90_MS
        ),
        "treatment_max": (
            treatment["duration_ms"]["max"] <= MAX_TREATMENT_MS
        ),
        "median_overhead": (
            contrasts["median_overhead_ms"] <= MAX_MEDIAN_OVERHEAD_MS
        ),
    }


def _single_changed_field() -> bool:
    control = control_config()
    treatment = treatment_config()
    fixed_fields = (
        "use_angle_cls",
        "min_confidence",
        "max_lines",
        "max_result_chars",
    )
    return (
        control.det_max_side == CONTROL_SIDE
        and treatment.det_max_side == TREATMENT_SIDE
        and all(
            getattr(control, key) == getattr(treatment, key)
            for key in fixed_fields
        )
        and control.use_angle_cls is True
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
    index = min(
        len(values) - 1,
        max(0, math.ceil(len(values) * fraction) - 1),
    )
    return values[index]


def _error_json(code: str) -> str:
    safe = code if code in _ERROR_CODES else "det_side_benchmark:execution"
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
