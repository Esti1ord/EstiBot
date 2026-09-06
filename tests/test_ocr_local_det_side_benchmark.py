import ast
import hashlib
import inspect
import json

import pytest

from qq_hermes_bridge import local_ocr
from qq_hermes_bridge import ocr_local_det_side_benchmark as benchmark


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
    treatment_failures=frozenset(),
    control_failures=frozenset({"F2", "F3", "F4"}),
    control_ms=140,
    treatment_ms=330,
    control_warmup=True,
    treatment_warmup=True,
):
    fixtures = benchmark.render_fixtures()
    by_payload = {payload: family for family, payload in fixtures.items()}
    definitions = {
        fixture.family: fixture
        for fixture in benchmark.fixture_definitions()
    }

    def factory(config):
        treatment = config.det_max_side == benchmark.TREATMENT_SIDE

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
                family = by_payload[content]
                clock.advance_ms(treatment_ms if treatment else control_ms)
                failures = treatment_failures if treatment else control_failures
                if family in failures:
                    return local_ocr.LocalOCRResult(
                        status="empty",
                        error="no_text",
                        initialized=True,
                        prewarmed=True,
                    )
                fixture = definitions[family]
                return local_ocr.LocalOCRResult(
                    status="ok",
                    text=" ".join(fixture.expected),
                    line_count=2,
                    mean_confidence=0.95,
                    initialized=True,
                    prewarmed=True,
                )

        return Engine()

    return factory


def test_owner_has_no_runtime_network_provider_or_persistence_dependency():
    tree = ast.parse(inspect.getsource(benchmark))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    forbidden = {
        "runtime", "vision", "media", "media_fetch", "model_client",
        "requests", "httpx", "socket", "subprocess", "onebot", "outbound",
        "chat_archive", "sqlite3",
    }
    assert imported.isdisjoint(forbidden)


def test_fixtures_are_deterministic_unique_and_disjoint_from_phase19():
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
        "基准", "倾斜", "旋转", "倒置",
    })
    assert [fixture.size for fixture in definitions] == [
        (1600, 900),
        (2560, 1440),
        (2200, 1400),
        (1200, 3200),
        (3200, 1200),
        (2400, 2400),
    ]


def test_schedule_is_exact_balanced_and_alternates_arm_order():
    schedule = benchmark.fixed_schedule()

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
    assert {tuple(call.arm for call in pair) for pair in pairs} == {
        benchmark.ARMS,
        tuple(reversed(benchmark.ARMS)),
    }


def test_configs_change_only_detector_max_side():
    control = benchmark.control_config()
    treatment = benchmark.treatment_config()

    assert control.det_max_side == 1024
    assert treatment.det_max_side == 1600
    assert control.use_angle_cls is treatment.use_angle_cls is True
    assert control.min_confidence == treatment.min_confidence == 0.50
    assert control.max_lines == treatment.max_lines == 64
    assert control.max_result_chars == treatment.max_result_chars == 800


def test_passing_fake_confirmation_selects_1600_content_safely():
    clock = FakeClock()
    result = benchmark.run_benchmark(fake_factory(clock), clock=clock)

    assert result["status"] == "passed"
    assert result["passed"] is True
    assert result["selected"] == "det_max_side_1600"
    assert all(result["gates"].values())
    assert result["arms"]["side_1024"]["full_recall"] == 9
    assert result["arms"]["side_1600"]["full_recall"] == 18
    assert result["arms"]["side_1024"]["duration_ms"] == {
        "median": 140.0,
        "p90": 140,
        "max": 140,
    }
    assert result["arms"]["side_1600"]["duration_ms"] == {
        "median": 330.0,
        "p90": 330,
        "max": 330,
    }
    assert result["contrasts"] == {
        "full_recall_gain": 0.5,
        "median_overhead_ms": 190.0,
        "resolution_improved_families": 3,
        "easy_non_regression_families": 1,
    }
    rendered = repr(result)
    for fixture in benchmark.fixture_definitions():
        assert all(marker not in rendered for marker in fixture.expected)


@pytest.mark.parametrize(
    ("factory_kwargs", "failed_gate"),
    [
        ({"treatment_failures": frozenset({"F5"})}, "treatment_token_recall"),
        (
            {"treatment_failures": frozenset({"F4", "F5"})},
            "treatment_full_recall",
        ),
        ({"treatment_failures": frozenset({"F0"})}, "easy_non_regression"),
        (
            {"control_failures": frozenset({"F2"})},
            "resolution_improvement",
        ),
        ({"control_failures": frozenset()}, "full_recall_gain"),
        ({"treatment_ms": 451}, "treatment_median"),
        ({"treatment_ms": 901}, "treatment_p90"),
        ({"treatment_ms": 1200}, "treatment_max"),
        (
            {"control_ms": 20, "treatment_ms": 330},
            "median_overhead",
        ),
        ({"treatment_warmup": False}, "treatment_warmup"),
        ({"control_warmup": False}, "control_warmup"),
    ],
)
def test_each_frozen_gate_can_block_selection(factory_kwargs, failed_gate):
    clock = FakeClock()
    result = benchmark.run_benchmark(
        fake_factory(clock, **factory_kwargs),
        clock=clock,
    )

    assert result["passed"] is False
    assert result["status"] == "gate_failed"
    assert result["selected"] == "none"
    assert result["gates"][failed_gate] is False


def test_result_validator_rejects_schema_count_gate_and_content_forgery():
    clock = FakeClock()
    result = benchmark.run_benchmark(fake_factory(clock), clock=clock)
    for mutate in ("key", "count", "gate", "content"):
        forged = json.loads(json.dumps(result))
        if mutate == "key":
            forged["input_path"] = "/private/path"
        elif mutate == "count":
            forged["arms"]["side_1600"]["marker_hits"] -= 1
        elif mutate == "gate":
            forged["gates"]["treatment_full_recall"] = False
        else:
            forged["fixture_text"] = "HARBOR"
        with pytest.raises(
            benchmark.OCRLocalDetSideBenchmarkError,
            match="det_side_benchmark:result",
        ):
            benchmark.validate_result(forged)


def test_main_has_fixed_argument_error_and_aggregate_success(monkeypatch, capsys):
    assert benchmark.main(["unexpected"]) == 2
    error_output = capsys.readouterr().out
    assert json.loads(error_output)["error"] == "det_side_benchmark:type"

    clock = FakeClock()
    result = benchmark.run_benchmark(fake_factory(clock), clock=clock)
    monkeypatch.setattr(benchmark, "run_benchmark", lambda: result)

    assert benchmark.main([]) == 0
    success_output = capsys.readouterr().out
    payload = json.loads(success_output)
    assert payload["passed"] is True
    assert payload["selected"] == "det_max_side_1600"
    assert "HARBOR" not in success_output
    assert "港湾" not in success_output


def test_fixture_hash_drift_fails_before_engine_construction(monkeypatch):
    monkeypatch.setattr(
        benchmark,
        "FIXTURE_HASHES",
        {**benchmark.FIXTURE_HASHES, "F0": "0" * 64},
    )
    builds = []

    with pytest.raises(
        benchmark.OCRLocalDetSideBenchmarkError,
        match="det_side_benchmark:fixture",
    ):
        benchmark.run_benchmark(lambda config: builds.append(config))

    assert builds == []


def test_missing_font_and_engine_failure_use_fixed_errors(monkeypatch):
    monkeypatch.setattr(benchmark, "FONT_PATH", benchmark.Path("/missing/font"))
    with pytest.raises(
        benchmark.OCRLocalDetSideBenchmarkError,
        match="det_side_benchmark:font",
    ):
        benchmark.render_fixtures()

    monkeypatch.undo()

    def failing_factory(_config):
        raise RuntimeError("PRIVATE ENGINE")

    with pytest.raises(
        benchmark.OCRLocalDetSideBenchmarkError,
        match="det_side_benchmark:execution",
    ):
        benchmark.run_benchmark(failing_factory)


def test_missing_pillow_and_hostile_warmup_boolean_fail_closed(monkeypatch):
    monkeypatch.setattr(benchmark, "Image", None)
    with pytest.raises(
        benchmark.OCRLocalDetSideBenchmarkError,
        match="det_side_benchmark:font",
    ):
        benchmark.render_fixtures()

    monkeypatch.undo()
    clock = FakeClock()
    result = benchmark.run_benchmark(fake_factory(clock), clock=clock)
    forged = json.loads(json.dumps(result))
    forged["arms"]["side_1600"]["warmup_ok"] = 1
    with pytest.raises(
        benchmark.OCRLocalDetSideBenchmarkError,
        match="det_side_benchmark:result",
    ):
        benchmark.validate_result(forged)
