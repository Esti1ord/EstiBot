import ast
import hashlib
from io import BytesIO
import inspect
import json

import pytest
from PIL import Image

from qq_hermes_bridge import local_ocr
from qq_hermes_bridge import ocr_local_two_tile_benchmark as benchmark


class FakeClock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value

    def advance_ms(self, value):
        self.value += value / 1000.0


def fake_factory(
    clock,
    *,
    control_failures=frozenset({"F1", "F2", "F3", "F4"}),
    treatment_failures=frozenset(),
    treatment_errors=frozenset(),
    control_ms=180,
    treatment_call_ms=260,
    control_warmup=True,
    treatment_warmup=True,
):
    fixtures = benchmark.render_fixtures()
    control_payloads = {
        payload: family for family, payload in fixtures.items()
    }
    treatment_payloads = {
        payload: (family, index)
        for family, source in fixtures.items()
        for index, payload in enumerate(benchmark.render_two_tiles(source))
    }
    definitions = {
        fixture.family: fixture
        for fixture in benchmark.fixture_definitions()
    }
    builds = []

    def factory(config):
        treatment = len(builds) == 1
        builds.append(config)

        class Engine:
            def warmup(self):
                ok = treatment_warmup if treatment else control_warmup
                return local_ocr.LocalOCRResult(
                    status="ok" if ok else "error",
                    error="" if ok else "engine_init_error",
                    initialized=ok,
                    prewarmed=ok,
                )

            def recognize(self, content):
                if treatment:
                    family, tile_index = treatment_payloads[content]
                    clock.advance_ms(treatment_call_ms)
                    if family in treatment_errors and tile_index == 0:
                        return local_ocr.LocalOCRResult(
                            status="error",
                            error="inference_error",
                            initialized=True,
                            prewarmed=True,
                        )
                    if family in treatment_failures:
                        return local_ocr.LocalOCRResult(
                            status="empty",
                            error="no_text",
                            initialized=True,
                            prewarmed=True,
                        )
                    expected = definitions[family].expected
                    markers = expected[:2] if tile_index == 0 else expected[2:]
                else:
                    family = control_payloads[content]
                    clock.advance_ms(control_ms)
                    if family in control_failures:
                        return local_ocr.LocalOCRResult(
                            status="empty",
                            error="no_text",
                            initialized=True,
                            prewarmed=True,
                        )
                    markers = definitions[family].expected
                return local_ocr.LocalOCRResult(
                    status="ok",
                    text=" ".join(markers),
                    line_count=1,
                    mean_confidence=0.95,
                    initialized=True,
                    prewarmed=True,
                )

        return Engine()

    return factory


def timed_tile_renderer(clock, milliseconds=40):
    def render(content):
        clock.advance_ms(milliseconds)
        return benchmark.render_two_tiles(content)

    return render


def test_owner_has_no_runtime_network_provider_or_persistence_dependency():
    tree = ast.parse(inspect.getsource(benchmark))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    forbidden = {
        "runtime", "ocr_scheduler", "vision", "media", "media_fetch",
        "model_client", "requests", "httpx", "socket", "subprocess", "onebot",
        "outbound", "chat_archive", "sqlite3",
    }
    assert imported.isdisjoint(forbidden)


def test_fixtures_are_deterministic_unique_and_disjoint():
    first = benchmark.render_fixtures()
    second = benchmark.render_fixtures()
    definitions = benchmark.fixture_definitions()

    assert first == second
    assert set(first) == {f"F{index}" for index in range(6)}
    hashes = {
        family: hashlib.sha256(value).hexdigest()
        for family, value in first.items()
    }
    assert hashes == benchmark.FIXTURE_HASHES
    assert len(set(hashes.values())) == 6
    assert all(0 < len(value) < 4 * 1024 * 1024 for value in first.values())
    markers = {
        marker
        for fixture in definitions
        for marker in fixture.expected
    }
    assert markers.isdisjoint({
        "AXIS", "SLOPE", "LEAN", "TURN", "FLIP", "SPIN",
        "HARBOR", "LUMEN", "MATRIX", "TOWER", "ORBIT", "QUARTZ",
        "基准", "倾斜", "旋转", "倒置", "港湾", "微光", "矩阵", "长图",
        "轨道", "方格",
    })
    assert [fixture.size for fixture in definitions] == [
        (1500, 850),
        (3200, 1200),
        (1200, 3600),
        (3000, 1800),
        (1800, 3600),
        (3200, 2400),
    ]

    for fixture in definitions:
        first, second = benchmark.tile_boxes(*fixture.size)
        width, height = fixture.size
        if width >= height:
            exclusive_regions = (
                (0, 0, second[0], height),
                (first[2], 0, width, height),
            )
        else:
            exclusive_regions = (
                (0, 0, width, second[1]),
                (0, first[3], width, height),
            )
        expected_by_region = []
        for left, top, right, bottom in exclusive_regions:
            expected_by_region.append({
                marker
                for marker in fixture.expected
                if any(
                    left <= placement.x < right
                    and top <= placement.y < bottom
                    and marker in placement.text
                    for placement in fixture.placements
                )
            })
        assert all(expected_by_region)
        assert expected_by_region[0].isdisjoint(expected_by_region[1])
        assert set.union(*expected_by_region) == set(fixture.expected)


def test_tile_geometry_is_exact_overlapping_and_deterministic():
    assert benchmark.tile_boxes(3200, 1200) == (
        (0, 0, 2000, 1200),
        (1200, 0, 3200, 1200),
    )
    assert benchmark.tile_boxes(1200, 3600) == (
        (0, 0, 1200, 2250),
        (0, 1350, 1200, 3600),
    )
    source = benchmark.render_fixtures()["F1"]
    first = benchmark.render_two_tiles(source)
    second = benchmark.render_two_tiles(source)

    assert first == second
    assert first[0] != first[1]
    with Image.open(BytesIO(first[0])) as left:
        assert left.size == (2000, 1200)
        assert left.format == "PNG"
    with Image.open(BytesIO(first[1])) as right:
        assert right.size == (2000, 1200)
        assert right.format == "PNG"


def test_configs_and_schedule_change_only_input_strategy():
    control = benchmark.control_config()
    treatment = benchmark.treatment_config()
    schedule = benchmark.fixed_schedule()

    assert control == treatment
    assert control.det_max_side == 1024
    assert control.use_angle_cls is True
    assert control.min_confidence == 0.50
    assert control.max_lines == 64
    assert control.max_result_chars == 800
    assert len(schedule) == 36
    assert {
        (call.family, call.repeat, call.arm)
        for call in schedule
    } == {
        (f"F{index}", repeat, arm)
        for index in range(6)
        for repeat in range(benchmark.REPEATS)
        for arm in benchmark.ARMS
    }
    pairs = [
        schedule[index:index + 2]
        for index in range(0, len(schedule), 2)
    ]
    assert all(pair[0].family == pair[1].family for pair in pairs)
    assert all(pair[0].repeat == pair[1].repeat for pair in pairs)
    assert {tuple(item.arm for item in pair) for pair in pairs} == {
        benchmark.ARMS,
        tuple(reversed(benchmark.ARMS)),
    }


def test_engine_calls_follow_exact_strategy_and_tile_order():
    fixtures = benchmark.render_fixtures()
    control_payloads = {
        payload: family for family, payload in fixtures.items()
    }
    treatment_payloads = {
        payload: (family, index)
        for family, source in fixtures.items()
        for index, payload in enumerate(benchmark.render_two_tiles(source))
    }
    events = []
    builds = []

    def factory(_config):
        arm = benchmark.ARMS[len(builds)]
        builds.append(arm)

        class Engine:
            def warmup(self):
                return local_ocr.LocalOCRResult(status="ok")

            def recognize(self, content):
                if arm == benchmark.CONTROL:
                    events.append((arm, control_payloads[content], 0))
                else:
                    family, tile_index = treatment_payloads[content]
                    events.append((arm, family, tile_index))
                return local_ocr.LocalOCRResult(status="empty", error="no_text")

        return Engine()

    result = benchmark.run_benchmark(factory)
    expected = []
    for strategy in benchmark.fixed_schedule():
        if strategy.arm == benchmark.CONTROL:
            expected.append((strategy.arm, strategy.family, 0))
        else:
            expected.extend((
                (strategy.arm, strategy.family, 0),
                (strategy.arm, strategy.family, 1),
            ))

    assert builds == list(benchmark.ARMS)
    assert events == expected
    assert len(events) == 54
    assert result["strategy_calls"] == 36
    assert result["engine_calls"] == 54


def test_marker_scoring_unions_and_deduplicates_overlap_text():
    expected = benchmark.fixture_definitions()[0].expected
    text = " ".join((expected[0], expected[0], *expected[1:], expected[-1]))

    assert benchmark._marker_hits(text, expected) == len(expected)


def test_passing_fake_confirmation_selects_shadow_content_safely():
    clock = FakeClock()
    result = benchmark.run_benchmark(
        fake_factory(clock),
        clock=clock,
        tile_renderer=timed_tile_renderer(clock),
    )

    assert result["status"] == "passed"
    assert result["passed"] is True
    assert result["selected"] == "two_tile_shadow"
    assert result["strategy_calls"] == 36
    assert result["engine_calls"] == 54
    assert result["arms"]["full_frame"]["full_recall"] == 6
    assert result["arms"]["two_tiles"]["full_recall"] == 18
    assert result["arms"]["full_frame"]["duration_ms"] == {
        "median": 180.0,
        "p90": 180,
        "max": 180,
    }
    assert result["arms"]["two_tiles"]["duration_ms"] == {
        "median": 560.0,
        "p90": 560,
        "max": 560,
    }
    assert result["contrasts"] == {
        "full_recall_gain": 0.666667,
        "median_overhead_ms": 380.0,
        "recovery_improved_families": 4,
        "easy_non_regression_families": 1,
    }
    assert all(result["gates"].values())
    rendered = repr(result)
    for fixture in benchmark.fixture_definitions():
        assert all(marker not in rendered for marker in fixture.expected)


@pytest.mark.parametrize(
    ("factory_kwargs", "tile_ms", "failed_gate"),
    [
        ({"treatment_errors": frozenset({"F5"})}, 40, "treatment_all_ok"),
        ({"treatment_failures": frozenset({"F5"})}, 40, "treatment_token_recall"),
        (
            {"treatment_failures": frozenset({"F4", "F5"})},
            40,
            "treatment_full_recall",
        ),
        ({"treatment_failures": frozenset({"F0"})}, 40, "easy_non_regression"),
        (
            {"control_failures": frozenset({"F1", "F2"})},
            40,
            "recovery_improvement",
        ),
        (
            {"control_failures": frozenset({"F1"})},
            40,
            "full_recall_gain",
        ),
        ({"treatment_call_ms": 381}, 40, "treatment_median"),
        ({"treatment_call_ms": 531}, 40, "treatment_p90"),
        ({"treatment_call_ms": 580}, 40, "treatment_max"),
        (
            {"control_ms": 20, "treatment_call_ms": 320},
            40,
            "median_overhead",
        ),
        ({"treatment_warmup": False}, 40, "treatment_warmup"),
        ({"control_warmup": False}, 40, "control_warmup"),
    ],
)
def test_each_frozen_gate_can_block_selection(
    factory_kwargs,
    tile_ms,
    failed_gate,
):
    clock = FakeClock()
    result = benchmark.run_benchmark(
        fake_factory(clock, **factory_kwargs),
        clock=clock,
        tile_renderer=timed_tile_renderer(clock, tile_ms),
    )

    assert result["passed"] is False
    assert result["status"] == "gate_failed"
    assert result["selected"] == "none"
    assert result["gates"][failed_gate] is False


def test_tile_generation_latency_is_inside_treatment_measurement():
    clock = FakeClock()
    result = benchmark.run_benchmark(
        fake_factory(
            clock,
            control_ms=100,
            treatment_call_ms=100,
        ),
        clock=clock,
        tile_renderer=timed_tile_renderer(clock, 75),
    )

    assert result["arms"]["full_frame"]["duration_ms"]["median"] == 100.0
    assert result["arms"]["two_tiles"]["duration_ms"]["median"] == 275.0
    assert result["contrasts"]["median_overhead_ms"] == 175.0


def test_result_validator_rejects_schema_count_gate_and_content_forgery():
    clock = FakeClock()
    result = benchmark.run_benchmark(
        fake_factory(clock),
        clock=clock,
        tile_renderer=timed_tile_renderer(clock),
    )
    for mutate in ("key", "count", "inconsistent", "gate", "content"):
        forged = json.loads(json.dumps(result))
        if mutate == "key":
            forged["input_path"] = "/private/path"
        elif mutate == "count":
            forged["arms"]["two_tiles"]["engine_calls"] -= 1
        elif mutate == "inconsistent":
            forged["arms"]["two_tiles"]["ok"] = 0
        elif mutate == "gate":
            forged["gates"]["treatment_full_recall"] = False
        else:
            forged["fixture_text"] = "ANCHOR"
        with pytest.raises(
            benchmark.OCRLocalTwoTileBenchmarkError,
            match="two_tile_benchmark:result",
        ):
            benchmark.validate_result(forged)


def test_main_has_fixed_argument_error_and_aggregate_success(monkeypatch, capsys):
    assert benchmark.main(["unexpected"]) == 2
    error_output = capsys.readouterr().out
    assert json.loads(error_output)["error"] == "two_tile_benchmark:type"

    clock = FakeClock()
    result = benchmark.run_benchmark(
        fake_factory(clock),
        clock=clock,
        tile_renderer=timed_tile_renderer(clock),
    )
    monkeypatch.setattr(benchmark, "run_benchmark", lambda: result)

    assert benchmark.main([]) == 0
    success_output = capsys.readouterr().out
    payload = json.loads(success_output)
    assert payload["passed"] is True
    assert payload["selected"] == "two_tile_shadow"
    assert "ANCHOR" not in success_output
    assert "基线" not in success_output


def test_fixture_hash_drift_fails_before_engine_construction(monkeypatch):
    monkeypatch.setattr(
        benchmark,
        "FIXTURE_HASHES",
        {**benchmark.FIXTURE_HASHES, "F0": "0" * 64},
    )
    builds = []

    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:fixture",
    ):
        benchmark.run_benchmark(lambda config: builds.append(config))

    assert builds == []


def test_tile_and_engine_failures_use_fixed_errors(monkeypatch):
    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:tile",
    ):
        benchmark.render_two_tiles(b"not-an-image")
    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:tile",
    ):
        benchmark.tile_boxes(1, 1)

    def failing_factory(_config):
        raise RuntimeError("PRIVATE ENGINE")

    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:execution",
    ):
        benchmark.run_benchmark(failing_factory)

    monkeypatch.setattr(benchmark, "Image", None)
    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:font",
    ):
        benchmark.render_fixtures()


def test_hostile_tile_renderer_and_result_type_fail_closed():
    clock = FakeClock()

    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:tile",
    ):
        benchmark.run_benchmark(
            fake_factory(clock),
            clock=clock,
            tile_renderer=lambda _content: [b"a", b"b"],
        )

    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:tile",
    ):
        benchmark.run_benchmark(
            fake_factory(clock),
            clock=clock,
            tile_renderer=lambda _content: (_ for _ in ()).throw(
                ValueError("private tile detail")
            ),
        )

    oversized = b"x" * (benchmark.MAX_TILE_BYTES + 1)
    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:tile",
    ):
        benchmark.run_benchmark(
            fake_factory(clock),
            clock=clock,
            tile_renderer=lambda _content: (oversized, b"ok"),
        )

    class InvalidEngine:
        def warmup(self):
            return local_ocr.LocalOCRResult(status="ok")

        def recognize(self, _content):
            return {"private": "value"}

    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:execution",
    ):
        benchmark.run_benchmark(lambda _config: InvalidEngine())

    class InvalidWarmupEngine:
        def warmup(self):
            return {"private": "value"}

        def recognize(self, _content):
            return local_ocr.LocalOCRResult(status="empty", error="no_text")

    with pytest.raises(
        benchmark.OCRLocalTwoTileBenchmarkError,
        match="two_tile_benchmark:execution",
    ):
        benchmark.run_benchmark(lambda _config: InvalidWarmupEngine())
