"""Deterministic invented-only local OCR two-tile recovery confirmation."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import statistics
import sys
import time
from typing import Any, Protocol

try:
    from PIL import Image, ImageDraw, ImageFont, UnidentifiedImageError
except ImportError:  # pragma: no cover - exercised through the fixed gate
    Image = None
    ImageDraw = None
    ImageFont = None
    UnidentifiedImageError = OSError

from . import local_ocr


SCHEMA = "ocr-local-two-tile-confirmation-v1"
CONTROL = "full_frame"
TREATMENT = "two_tiles"
ARMS = (CONTROL, TREATMENT)
REPEATS = 3
FONT_PATH = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc")
FONT_INDEX = 0
OVERLAP_DIVISOR = 8
MAX_SOURCE_PIXELS = 8_000_000
MAX_SOURCE_DIMENSION = 4096
MAX_TILE_BYTES = 4_194_304
MIN_TREATMENT_TOKEN_RECALL = 0.95
MIN_TREATMENT_FULL_RECALL = 0.833333
MIN_FULL_RECALL_GAIN = 0.25
MAX_TREATMENT_MEDIAN_MS = 800.0
MAX_TREATMENT_P90_MS = 1100
MAX_TREATMENT_MS = 1199
MAX_MEDIAN_OVERHEAD_MS = 650.0
FIXTURE_HASHES = {
    "F0": "5119c61d4796662ee37ad5b7fc85704c8ba80f55493b186ad45417a7c03bcec2",
    "F1": "8e2d2193f8a96d424eb04e108560edb739d3a3f0862f7fd116c9b1fcdc151137",
    "F2": "e1cf4e58351169e64713beeccd214e6204a7b861da5baf99bbea204a2f791e88",
    "F3": "5802fb16d9f07e5b39811687ea054952d123a679412c34eb4ff704e9050c0dee",
    "F4": "1d9d2bd58ded93eb8c77581ad00d7f7aaaa1ef1347150216fd0fcfc2e45fef49",
    "F5": "76cf515652961d908ca5efe2bc41e898b332d39deac289cacbe6f5f5768bcfb5",
}
RECOVERY_FAMILIES = ("F1", "F2", "F3", "F4", "F5")
EASY_FAMILIES = ("F0",)
_ERROR_CODES = frozenset({
    "two_tile_benchmark:type",
    "two_tile_benchmark:font",
    "two_tile_benchmark:fixture",
    "two_tile_benchmark:tile",
    "two_tile_benchmark:execution",
    "two_tile_benchmark:result",
})
_FORBIDDEN_OUTPUT = (
    "ocr_text",
    "image_bytes",
    "tile_bytes",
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
    "ANCHOR",
    "STEADY",
    "NEBULA",
    "RIGHT",
    "CANYON",
    "BOTTOM",
    "VECTOR",
    "QUEUE",
    "CASCADE",
    "END",
    "MOSAIC",
    "ROW",
    "LOWER",
    "TAIL",
    "CELL",
    "基线",
    "清晰",
    "明亮",
    "星云",
    "面板",
    "状态",
    "稳定",
    "峡谷",
    "时间",
    "末端",
    "正常",
    "向量",
    "双列",
    "右列",
    "完成",
    "瀑布",
    "长表",
    "拼图",
    "网格",
    "右格",
)


class OCRLocalTwoTileBenchmarkError(RuntimeError):
    def __init__(self, code: str):
        safe = code if code in _ERROR_CODES else "two_tile_benchmark:execution"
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
class TileFixture:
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
            or not 640 <= self.size[0] <= MAX_SOURCE_DIMENSION
            or not 640 <= self.size[1] <= MAX_SOURCE_DIMENSION
            or self.size[0] * self.size[1] > MAX_SOURCE_PIXELS
        ):
            raise ValueError("invalid size")
        if type(self.font_size) is not int or not 14 <= self.font_size <= 96:
            raise ValueError("invalid font size")
        if (
            type(self.placements) is not tuple
            or not 2 <= len(self.placements) <= 16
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
class ScheduledStrategy:
    family: str
    repeat: int
    arm: str

    def __post_init__(self) -> None:
        if self.family not in {f"F{index}" for index in range(6)}:
            raise ValueError("invalid family")
        if type(self.repeat) is not int or not 0 <= self.repeat < REPEATS:
            raise ValueError("invalid repeat")
        if self.arm not in ARMS:
            raise ValueError("invalid arm")


class LocalEngine(Protocol):
    def warmup(self) -> local_ocr.LocalOCRResult: ...
    def recognize(self, content: bytes) -> local_ocr.LocalOCRResult: ...


EngineFactory = Callable[[local_ocr.LocalOCRConfig], LocalEngine]
Clock = Callable[[], float]
TileRenderer = Callable[[bytes], tuple[bytes, bytes]]


def fixture_definitions() -> tuple[TileFixture, ...]:
    return (
        TileFixture(
            "F0",
            (1500, 850),
            48,
            (
                TextPlacement(70, 105, "ANCHOR 418"),
                TextPlacement(70, 245, "基线 清晰"),
                TextPlacement(1050, 105, "STEADY 529"),
                TextPlacement(1050, 245, "右侧 明亮"),
            ),
            ("ANCHOR", "基线", "STEADY", "明亮"),
        ),
        TileFixture(
            "F1",
            (3200, 1200),
            18,
            (
                TextPlacement(70, 90, "NEBULA 263"),
                TextPlacement(70, 230, "星云 面板"),
                TextPlacement(2300, 90, "RIGHT 51"),
                TextPlacement(2300, 230, "状态 稳定"),
            ),
            ("NEBULA", "星云", "RIGHT", "状态"),
        ),
        TileFixture(
            "F2",
            (1200, 3600),
            20,
            (
                TextPlacement(65, 80, "CANYON 574"),
                TextPlacement(65, 220, "峡谷 时间"),
                TextPlacement(65, 3100, "BOTTOM 67"),
                TextPlacement(65, 3260, "末端 正常"),
            ),
            ("CANYON", "峡谷", "BOTTOM", "末端"),
        ),
        TileFixture(
            "F3",
            (3000, 1800),
            18,
            (
                TextPlacement(70, 80, "VECTOR 691"),
                TextPlacement(70, 220, "向量 双列"),
                TextPlacement(2200, 80, "QUEUE 42"),
                TextPlacement(2200, 220, "右列 完成"),
                TextPlacement(70, 1280, "LOWER 15"),
                TextPlacement(2200, 1280, "TAIL 28"),
            ),
            ("VECTOR", "向量", "QUEUE", "右列"),
        ),
        TileFixture(
            "F4",
            (1800, 3600),
            20,
            (
                TextPlacement(70, 80, "CASCADE 835"),
                TextPlacement(70, 220, "瀑布 长表"),
                TextPlacement(70, 1120, "ROW 31"),
                TextPlacement(70, 2080, "ROW 46"),
                TextPlacement(70, 3200, "END 79"),
            ),
            ("CASCADE", "瀑布", "END", "长表"),
        ),
        TileFixture(
            "F5",
            (3200, 2400),
            18,
            (
                TextPlacement(70, 80, "MOSAIC 947"),
                TextPlacement(70, 220, "拼图 网格"),
                TextPlacement(2300, 80, "CELL 24"),
                TextPlacement(2300, 220, "右格 正常"),
                TextPlacement(70, 1660, "CELL 38"),
                TextPlacement(2300, 1660, "CELL 62"),
            ),
            ("MOSAIC", "拼图", "右格", "正常"),
        ),
    )


def local_config() -> local_ocr.LocalOCRConfig:
    return local_ocr.LocalOCRConfig(
        det_max_side=1024,
        use_angle_cls=True,
        min_confidence=0.50,
        max_lines=64,
        max_result_chars=800,
    )


def control_config() -> local_ocr.LocalOCRConfig:
    return local_config()


def treatment_config() -> local_ocr.LocalOCRConfig:
    return local_config()


def _render_fixture_bytes() -> dict[str, bytes]:
    if Image is None or ImageDraw is None or ImageFont is None:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:font")
    try:
        font_available = FONT_PATH.is_file()
    except OSError:
        font_available = False
    if not font_available:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:font")
    rendered: dict[str, bytes] = {}
    for fixture in fixture_definitions():
        try:
            font = ImageFont.truetype(
                str(FONT_PATH),
                fixture.font_size,
                index=FONT_INDEX,
            )
        except OSError:
            raise OCRLocalTwoTileBenchmarkError(
                "two_tile_benchmark:font"
            ) from None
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
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:fixture")
    return rendered


def tile_boxes(width: int, height: int) -> tuple[tuple[int, int, int, int], ...]:
    if (
        type(width) is not int
        or type(height) is not int
        or not 640 <= width <= MAX_SOURCE_DIMENSION
        or not 640 <= height <= MAX_SOURCE_DIMENSION
        or width * height > MAX_SOURCE_PIXELS
    ):
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:tile")
    if width >= height:
        midpoint = width // 2
        overlap = max(1, width // OVERLAP_DIVISOR)
        boxes = (
            (0, 0, midpoint + overlap, height),
            (midpoint - overlap, 0, width, height),
        )
    else:
        midpoint = height // 2
        overlap = max(1, height // OVERLAP_DIVISOR)
        boxes = (
            (0, 0, width, midpoint + overlap),
            (0, midpoint - overlap, width, height),
        )
    if any(
        left < 0
        or top < 0
        or right > width
        or bottom > height
        or left >= right
        or top >= bottom
        for left, top, right, bottom in boxes
    ):
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:tile")
    return boxes


def render_two_tiles(content: bytes) -> tuple[bytes, bytes]:
    if type(content) is not bytes or not content or Image is None:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:tile")
    try:
        with Image.open(BytesIO(content)) as opened:
            if str(opened.format or "").upper() != "PNG":
                raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:tile")
            opened.load()
            image = opened.convert("RGB")
            boxes = tile_boxes(image.width, image.height)
            rendered: list[bytes] = []
            for box in boxes:
                output = BytesIO()
                image.crop(box).save(output, format="PNG")
                tile = output.getvalue()
                if not tile or len(tile) > MAX_TILE_BYTES:
                    raise OCRLocalTwoTileBenchmarkError(
                        "two_tile_benchmark:tile"
                    )
                rendered.append(tile)
    except OCRLocalTwoTileBenchmarkError:
        raise
    except (OSError, ValueError, UnidentifiedImageError):
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:tile") from None
    except Exception:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:tile") from None
    if len(rendered) != 2 or rendered[0] == rendered[1]:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:tile")
    return rendered[0], rendered[1]


def fixed_schedule() -> tuple[ScheduledStrategy, ...]:
    calls: list[ScheduledStrategy] = []
    for repeat in range(REPEATS):
        for index, fixture in enumerate(fixture_definitions()):
            order = ARMS if (repeat + index) % 2 == 0 else tuple(reversed(ARMS))
            for arm in order:
                calls.append(ScheduledStrategy(fixture.family, repeat, arm))
    return tuple(calls)


def run_benchmark(
    engine_factory: EngineFactory | None = None,
    *,
    clock: Clock = time.monotonic,
    tile_renderer: TileRenderer = render_two_tiles,
) -> dict[str, Any]:
    factory = (
        engine_factory
        if callable(engine_factory)
        else lambda config: local_ocr.RapidOCRLocalEngine(config)
    )
    try:
        fixtures = render_fixtures()
        engines = {
            CONTROL: factory(control_config()),
            TREATMENT: factory(treatment_config()),
        }
        warmups = {arm: engines[arm].warmup() for arm in ARMS}
        if any(
            type(result) is not local_ocr.LocalOCRResult
            for result in warmups.values()
        ):
            raise TypeError("invalid warmup result")
    except OCRLocalTwoTileBenchmarkError:
        raise
    except Exception:
        raise OCRLocalTwoTileBenchmarkError(
            "two_tile_benchmark:execution"
        ) from None
    definitions = {item.family: item for item in fixture_definitions()}
    rows: list[dict[str, Any]] = []
    try:
        for call in fixed_schedule():
            started = clock()
            if call.arm == CONTROL:
                results = (engines[CONTROL].recognize(fixtures[call.family]),)
            else:
                try:
                    tiles = tile_renderer(fixtures[call.family])
                except OCRLocalTwoTileBenchmarkError:
                    raise
                except Exception:
                    raise OCRLocalTwoTileBenchmarkError(
                        "two_tile_benchmark:tile"
                    ) from None
                if (
                    type(tiles) is not tuple
                    or len(tiles) != 2
                    or any(
                        type(tile) is not bytes
                        or not tile
                        or len(tile) > MAX_TILE_BYTES
                        for tile in tiles
                    )
                ):
                    raise OCRLocalTwoTileBenchmarkError(
                        "two_tile_benchmark:tile"
                    )
                results = tuple(
                    engines[TREATMENT].recognize(tile)
                    for tile in tiles
                )
            duration_ms = max(
                0,
                min(3_600_000, int(round((clock() - started) * 1000))),
            )
            if any(type(result) is not local_ocr.LocalOCRResult for result in results):
                raise TypeError("invalid local result")
            statuses = tuple(result.status for result in results)
            owner_failure = any(
                status not in {"ok", "empty"} for status in statuses
            )
            ok = not owner_failure and any(status == "ok" for status in statuses)
            combined = "" if owner_failure else "\n".join(
                result.text for result in results
                if result.status == "ok" and result.text
            )
            expected = definitions[call.family].expected
            rows.append({
                "family": call.family,
                "repeat": call.repeat,
                "arm": call.arm,
                "status": "ok" if ok else ("error" if owner_failure else "empty"),
                "hits": _marker_hits(combined, expected),
                "marker_total": len(expected),
                "duration_ms": duration_ms,
                "engine_calls": len(results),
            })
    except OCRLocalTwoTileBenchmarkError:
        raise
    except Exception:
        raise OCRLocalTwoTileBenchmarkError(
            "two_tile_benchmark:execution"
        ) from None
    result = _aggregate_result(rows, warmups)
    validate_result(result)
    return result


def validate_result(value: object) -> dict[str, Any]:
    if type(value) is not dict:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    expected_keys = {
        "schema", "status", "passed", "selected", "production_unchanged",
        "content_hidden", "identifiers_hidden", "fixture_count", "repeat_count",
        "strategy_calls", "engine_calls", "single_changed_variable", "arms",
        "contrasts", "gates",
    }
    if set(value) != expected_keys or value.get("schema") != SCHEMA:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    if value.get("status") not in {"passed", "gate_failed"}:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    if type(value.get("passed")) is not bool:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    if value.get("selected") not in {"two_tile_shadow", "none"}:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    for key in (
        "production_unchanged",
        "content_hidden",
        "identifiers_hidden",
        "single_changed_variable",
    ):
        if value.get(key) is not True:
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    if (
        value.get("fixture_count") != 6
        or value.get("repeat_count") != REPEATS
        or value.get("strategy_calls") != 36
        or value.get("engine_calls") != 54
    ):
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    arms = value.get("arms")
    if type(arms) is not dict or set(arms) != set(ARMS):
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    family_keys = {f"F{index}" for index in range(6)}
    for arm, expected_engine_calls in ((CONTROL, 18), (TREATMENT, 36)):
        stats = arms.get(arm)
        if type(stats) is not dict or set(stats) != {
            "warmup_ok", "strategies", "engine_calls", "ok", "full_recall",
            "marker_hits", "marker_total", "token_recall", "full_recall_rate",
            "duration_ms", "families",
        }:
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
        numeric = (
            "strategies", "engine_calls", "ok", "full_recall",
            "marker_hits", "marker_total",
        )
        if any(type(stats.get(key)) is not int or stats[key] < 0 for key in numeric):
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
        if (
            stats["strategies"] != 18
            or stats["engine_calls"] != expected_engine_calls
            or stats["marker_total"] != 72
            or stats["ok"] > 18
            or stats["full_recall"] > 18
            or stats["marker_hits"] > 72
            or stats["full_recall"] > stats["ok"]
            or stats["marker_hits"] > stats["ok"] * 4
            or stats["marker_hits"] < stats["full_recall"] * 4
            or type(stats.get("warmup_ok")) is not bool
        ):
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
        if stats.get("token_recall") != round(
            stats["marker_hits"] / stats["marker_total"],
            6,
        ):
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
        if stats.get("full_recall_rate") != round(
            stats["full_recall"] / stats["strategies"],
            6,
        ):
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
        durations = stats.get("duration_ms")
        if (
            type(durations) is not dict
            or set(durations) != {"median", "p90", "max"}
            or type(durations.get("median")) not in {int, float}
            or not math.isfinite(float(durations["median"]))
            or type(durations.get("p90")) is not int
            or type(durations.get("max")) is not int
            or not 0 <= durations["median"] <= durations["p90"]
            <= durations["max"] <= 3_600_000
        ):
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
        families = stats.get("families")
        if type(families) is not dict or set(families) != family_keys:
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
        if any(
            type(count) is not int or not 0 <= count <= REPEATS
            for count in families.values()
        ):
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
        if sum(families.values()) != stats["full_recall"]:
            raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    contrasts = value.get("contrasts")
    if type(contrasts) is not dict or set(contrasts) != {
        "full_recall_gain",
        "median_overhead_ms",
        "recovery_improved_families",
        "easy_non_regression_families",
    }:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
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
        "recovery_improved_families": sum(
            treatment["families"][family] > control["families"][family]
            for family in RECOVERY_FAMILIES
        ),
        "easy_non_regression_families": sum(
            treatment["families"][family] >= control["families"][family]
            for family in EASY_FAMILIES
        ),
    }
    if contrasts != expected_contrasts:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    gates = value.get("gates")
    expected_gates = _gates(arms, contrasts)
    if (
        gates != expected_gates
        or any(type(item) is not bool for item in gates.values())
    ):
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    passed = all(gates.values())
    if value["passed"] is not passed:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    if value["status"] != ("passed" if passed else "gate_failed"):
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    selected = "two_tile_shadow" if passed else "none"
    if value["selected"] != selected:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    if any(item in rendered for item in _FORBIDDEN_OUTPUT):
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:result")
    return value


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments:
        print(_error_json("two_tile_benchmark:type"))
        return 2
    try:
        result = run_benchmark()
    except OCRLocalTwoTileBenchmarkError as exc:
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
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:execution")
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
        "recovery_improved_families": sum(
            arms[TREATMENT]["families"][family]
            > arms[CONTROL]["families"][family]
            for family in RECOVERY_FAMILIES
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
        "selected": "two_tile_shadow" if passed else "none",
        "production_unchanged": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "fixture_count": 6,
        "repeat_count": REPEATS,
        "strategy_calls": len(rows),
        "engine_calls": sum(int(row["engine_calls"]) for row in rows),
        "single_changed_variable": _single_changed_variable(),
        "arms": arms,
        "contrasts": contrasts,
        "gates": gates,
    }


def _aggregate_arm(
    rows: list[dict[str, Any]],
    warmup: local_ocr.LocalOCRResult | None,
) -> dict[str, Any]:
    if len(rows) != 18:
        raise OCRLocalTwoTileBenchmarkError("two_tile_benchmark:execution")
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
        "strategies": len(rows),
        "engine_calls": sum(int(row["engine_calls"]) for row in rows),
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
        "recovery_improvement": (
            contrasts["recovery_improved_families"] >= 3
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


def _single_changed_variable() -> bool:
    control = control_config()
    treatment = treatment_config()
    return (
        control == treatment
        and control.det_max_side == 1024
        and control.use_angle_cls is True
        and control.min_confidence == 0.50
        and control.max_lines == 64
        and control.max_result_chars == 800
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
    safe = code if code in _ERROR_CODES else "two_tile_benchmark:execution"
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
