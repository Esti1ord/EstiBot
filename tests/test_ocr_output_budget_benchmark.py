import hashlib
import json

from qq_hermes_bridge import (
    media,
    ocr_output_budget_benchmark as benchmark,
    ocr_payload_benchmark as phase7,
    ocr_payload_confirmation as phase8,
    vision,
)


def expected_response(fixture):
    values = {
        "operations_board": (
            "board top 北区调度 OPS-2611 午后两点 SENTRY-884 "
            "南门复核 bottom FINAL-607"
        ),
        "flow_diagram": (
            "flow diagram green circle NODE-427 arrow right blue rectangle "
            "MERGE-918 arrow right orange diamond EXIT-305"
        ),
        "status_grid": (
            "grid cards red upper left CARD-541 87 blue CARD-662 42 "
            "green purple lower right FOOTER-719"
        ),
        "receipt_timeline": (
            "receipt timeline top 起点 08:15 复核 12:40 bottom 总额 73.60 END-953"
        ),
    }
    return values[fixture]


def recognition(prepared, text, *, status="ok", error=""):
    return media.MediaRecognition(
        index=prepared.ref.index,
        type=prepared.ref.type,
        status=status,
        text=text,
        provider="private-provider",
        error=error,
    )


def test_fixture_bank_is_disjoint_deterministic_and_bounded():
    old_seeds = {
        fixture.seed for fixture in phase7.FIXTURES.values()
    } | {
        fixture.seed for fixture in phase8.FIXTURES.values()
    }
    old_text = {
        text
        for fixture in phase7.FIXTURES.values()
        for text in fixture.required_tokens
    } | {
        text
        for fixture in phase8.FIXTURES.values()
        for text in fixture.required_text
    }
    assert {fixture.seed for fixture in benchmark.FIXTURES.values()}.isdisjoint(old_seeds)
    assert all(
        expected not in old_text
        for fixture in benchmark.FIXTURES.values()
        for expected in fixture.required_text
    )

    for fixture_name in benchmark.FIXTURE_ORDER:
        first = benchmark.build_fixture(fixture_name)
        second = benchmark.build_fixture(fixture_name)
        assert hashlib.sha256(first.content).digest() == hashlib.sha256(second.content).digest()
        prepared = benchmark.prepare_fixture(first)
        assert prepared.status == "ok"
        assert prepared.width * prepared.height <= 8_000_000
        assert prepared.output_bytes <= 4_194_304


def test_schedule_is_fixed_rotated_and_balanced():
    schedule = benchmark.call_schedule()

    assert len(schedule) == 24
    assert schedule[:6] == (
        ("operations_board", 0, "W0"),
        ("operations_board", 0, "W1"),
        ("operations_board", 0, "W2"),
        ("operations_board", 1, "W1"),
        ("operations_board", 1, "W2"),
        ("operations_board", 1, "W0"),
    )
    for condition in benchmark.CONDITION_ORDER:
        assert sum(1 for _, _, item in schedule if item == condition) == 8
    first_positions = [schedule[index][2] for index in range(0, len(schedule), 3)]
    assert set(first_positions) == set(benchmark.CONDITION_ORDER)


def test_condition_provider_uses_only_frozen_token_override():
    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://private.invalid/v1",
        model="private-model",
        api_key_env="PRIVATE_KEY",
        timeout=30,
        max_result_chars=1600,
    )
    observed = []

    def invoke(condition_provider, prepared, fixture, condition, repeat):
        del repeat
        observed.append(
            (
                condition,
                condition_provider.max_output_tokens,
                condition_provider.max_result_chars,
                condition_provider.timeout,
            )
        )
        return recognition(prepared, expected_response(fixture)), {
            "W0": 1000,
            "W1": 800,
            "W2": 650,
        }[condition]

    result = benchmark.run_benchmark(provider, invoker=invoke)

    assert result["selected_condition"] == "W2"
    assert {item[:2] for item in observed} == {("W0", 1264), ("W1", 832), ("W2", 640)}
    assert {item[2:] for item in observed} == {(1600, 30)}
    assert provider.max_output_tokens == 0


def test_aggregate_selects_w2_when_quality_and_latency_gates_pass():
    def invoke(_provider, prepared, fixture, condition, repeat):
        del repeat
        return recognition(prepared, expected_response(fixture)), {
            "W0": 1000,
            "W1": 820,
            "W2": 650,
        }[condition]

    result = benchmark.run_benchmark(object(), invoker=invoke)

    assert result["status"] == "benchmark_passed"
    assert result["selected_condition"] == "W2"
    assert result["branch_terminated"] is False
    assert result["conditions"]["W1"]["gate_passed"] is True
    assert result["conditions"]["W2"]["gate_passed"] is True
    assert result["conditions"]["W2"]["per_fixture_noninferior"] is True
    assert result["conditions"]["W2"]["returned_length_safe"] is True
    assert result["conditions"]["W2"]["final_sentinels_complete"] is True
    assert result["conditions"]["W2"]["paired_median_latency_reduction_vs_w0"] >= 0.10
    assert tuple(result["fixture_counts"]) == ("F0", "F1", "F2", "F3")
    rendered = phase7.canonical_bytes(result).decode()
    assert "private-provider" not in rendered
    assert all(
        text not in rendered
        for fixture in benchmark.FIXTURES.values()
        for text in fixture.required_text
        if not text.replace(".", "").replace(":", "").isdigit()
    )


def test_w2_per_fixture_regression_falls_back_to_w1():
    def invoke(_provider, prepared, fixture, condition, repeat):
        del repeat
        text = expected_response(fixture)
        if condition == "W2" and fixture == "receipt_timeline":
            text = text.replace("END-953", "")
        return recognition(prepared, text), {"W0": 1000, "W1": 800, "W2": 650}[condition]

    result = benchmark.run_benchmark(object(), invoker=invoke)

    assert result["status"] == "benchmark_passed"
    assert result["selected_condition"] == "W1"
    assert result["conditions"]["W1"]["gate_passed"] is True
    assert result["conditions"]["W2"]["gate_passed"] is False
    assert result["conditions"]["W2"]["per_fixture_noninferior"] is False
    assert result["conditions"]["W2"]["final_sentinels_complete"] is False


def test_length_boundary_forbidden_claim_and_latency_each_fail_closed():
    def long_invoke(_provider, prepared, fixture, condition, repeat):
        del repeat
        text = expected_response(fixture)
        if condition in {"W1", "W2"}:
            text += " x" * 600
        return recognition(prepared, text), {"W0": 1000, "W1": 800, "W2": 650}[condition]

    length_result = benchmark.run_benchmark(object(), invoker=long_invoke)
    assert length_result["selected_condition"] == "none"
    assert length_result["branch_terminated"] is True
    assert length_result["conditions"]["W1"]["returned_length_safe"] is False
    assert length_result["conditions"]["W2"]["returned_length_safe"] is False

    def forbidden_invoke(_provider, prepared, fixture, condition, repeat):
        del repeat
        text = expected_response(fixture)
        if condition in {"W1", "W2"}:
            text += " " + benchmark.FIXTURES[fixture].forbidden_terms[0]
        return recognition(prepared, text), {"W0": 1000, "W1": 800, "W2": 650}[condition]

    forbidden_result = benchmark.run_benchmark(object(), invoker=forbidden_invoke)
    assert forbidden_result["selected_condition"] == "none"
    assert forbidden_result["conditions"]["W1"]["forbidden_hits"] > 0

    def slow_invoke(_provider, prepared, fixture, condition, repeat):
        del repeat
        return recognition(prepared, expected_response(fixture)), 1000

    slow_result = benchmark.run_benchmark(object(), invoker=slow_invoke)
    assert slow_result["selected_condition"] == "none"
    assert slow_result["conditions"]["W1"]["paired_median_latency_reduction_vs_w0"] == 0.0


def test_call_failure_fails_treatment_and_uses_fixed_error_only():
    def invoke(_provider, prepared, fixture, condition, repeat):
        if condition == "W1" and fixture == "operations_board" and repeat == 0:
            return recognition(
                prepared,
                "PRIVATE endpoint response",
                status="error",
                error="PRIVATE endpoint response",
            ), 700
        text = expected_response(fixture)
        if condition == "W2":
            text = text.replace(benchmark.FIXTURES[fixture].final_sentinel, "")
        return recognition(prepared, text), {"W0": 1000, "W1": 800, "W2": 650}[condition]

    result = benchmark.run_benchmark(object(), invoker=invoke)

    assert result["selected_condition"] == "none"
    assert result["conditions"]["W1"]["successes"] == 7
    assert result["conditions"]["W1"]["errors"] == {"unknown": 1}
    rendered = phase7.canonical_bytes(result).decode()
    assert "PRIVATE" not in rendered


def test_offline_result_is_deterministic_zero_call_and_content_free():
    first = benchmark.offline_result()
    second = benchmark.offline_result()

    assert first == second
    assert first["status"] == "offline_ready"
    assert first["provider_calls"] == 0
    assert first["network_calls"] == 0
    assert first["onebot_calls"] == 0
    assert first["qq_send_calls"] == 0
    assert first["scheduled_live_calls"] == 24
    assert first["expected_max_result_chars"] == 1600
    assert first["conditions"]["W0"]["max_output_tokens"] == 1264
    rendered = phase7.canonical_bytes(first).decode()
    assert "OPS-2611" not in rendered
    assert "api_key" not in rendered
    assert "base_url" not in rendered


def test_live_control_mismatch_fails_before_benchmark_dispatch(monkeypatch, capsys):
    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://private.invalid/v1",
        model="private-model",
        api_key_env="PRIVATE_KEY",
        timeout=30,
        max_result_chars=800,
    )
    calls = []
    monkeypatch.setattr(
        phase7,
        "live_provider_from_env",
        lambda: provider,
    )
    monkeypatch.setattr(
        benchmark,
        "run_benchmark",
        lambda _provider: calls.append(True),
    )

    assert benchmark.main(["--live"]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "benchmark_error:control_mismatch"
    assert calls == []


def test_live_control_accepts_exact_running_baseline(monkeypatch):
    provider = vision.OpenAICompatibleVisionProvider(
        base_url="https://private.invalid/v1",
        model="private-model",
        api_key_env="PRIVATE_KEY",
        timeout=30,
        max_result_chars=1600,
    )
    expected = {"status": "benchmark_gate_failed"}
    monkeypatch.setattr(phase7, "live_provider_from_env", lambda: provider)
    monkeypatch.setattr(
        benchmark,
        "run_benchmark",
        lambda observed: expected if observed is provider else None,
    )

    assert benchmark.run_live() is expected
    assert provider.max_output_tokens == 0


def test_cli_defaults_offline_and_errors_are_content_safe(monkeypatch, capsys):
    monkeypatch.setattr(
        benchmark,
        "run_live",
        lambda: {
            "schema": benchmark.SCHEMA,
            "status": "benchmark_gate_failed",
            "mode": "live",
        },
    )

    assert benchmark.main([]) == 0
    assert json.loads(capsys.readouterr().out)["provider_calls"] == 0
    assert benchmark.main(["--live"]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "benchmark_gate_failed"

    def fail():
        raise RuntimeError("PRIVATE endpoint response")

    monkeypatch.setattr(benchmark, "offline_result", fail)
    assert benchmark.main([]) == 2
    rendered = capsys.readouterr().out
    assert json.loads(rendered)["status"] == "benchmark_error:unknown"
    assert "PRIVATE" not in rendered
