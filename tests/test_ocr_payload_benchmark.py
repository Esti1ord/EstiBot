import hashlib
import json

from qq_hermes_bridge import media, ocr_payload_benchmark as benchmark


def test_fixture_generation_and_payload_conditions_are_deterministic():
    for fixture_name in benchmark.FIXTURE_ORDER:
        first = benchmark.build_fixture(fixture_name)
        second = benchmark.build_fixture(fixture_name)
        assert hashlib.sha256(first.content).digest() == hashlib.sha256(second.content).digest()

        prepared = benchmark.prepare_fixture_conditions(first)
        assert tuple(prepared) == benchmark.CONDITION_ORDER
        for condition_name, item in prepared.items():
            condition = benchmark.CONDITIONS[condition_name]
            assert item.status == "ok"
            assert item.width * item.height <= condition.max_output_pixels
            assert item.output_bytes <= condition.max_output_bytes


def test_call_schedule_is_fixed_and_alternates_repeat_order():
    schedule = benchmark.call_schedule()

    assert len(schedule) == 18
    assert schedule[:3] == (
        ("dense_text", 0, "C0"),
        ("dense_text", 0, "C1"),
        ("dense_text", 0, "C2"),
    )
    assert schedule[3:6] == (
        ("dense_text", 1, "C2"),
        ("dense_text", 1, "C1"),
        ("dense_text", 1, "C0"),
    )
    for condition in benchmark.CONDITION_ORDER:
        assert sum(1 for _, _, item in schedule if item == condition) == 6


def test_quality_scoring_is_fixed_and_content_hidden():
    text = (
        "ORCHID-731 RIVER-204 DELTA-619 MANGO-482 "
        "private.example SECRET RESPONSE"
    )
    score = benchmark.score_provider_text("dense_text", text)

    assert score.required_token_count == 4
    assert score.found_token_count == 4
    assert score.required_visual_count == 0
    assert score.found_visual_count == 0
    assert score.forbidden_hit_count == 0
    assert "private.example" not in repr(score)
    assert "SECRET RESPONSE" not in repr(score)


def test_offline_result_is_deterministic_aggregate_and_zero_call():
    first = benchmark.offline_result()
    second = benchmark.offline_result()

    assert first == second
    assert first["status"] == "offline_ready"
    assert first["provider_calls"] == 0
    assert first["network_calls"] == 0
    assert first["onebot_calls"] == 0
    assert first["qq_send_calls"] == 0
    assert first["production_unchanged"] is True
    rendered = benchmark.canonical_bytes(first).decode()
    assert "ORCHID-731" not in rendered
    assert "private.example" not in rendered
    assert "api_key" not in rendered
    assert "base_url" not in rendered


def test_aggregate_selects_c1_when_c2_fails_quality():
    responses = {
        "dense_text": "ORCHID-731 RIVER-204 DELTA-619 MANGO-482",
        "mixed_scene": "MANGO-482 PINE-315 red square left blue circle right",
        "layout_arrow": "NORTH-318 SOUTH-907 arrow down top bottom",
    }

    def invoke(_provider, prepared, fixture, condition, repeat):
        del repeat
        text = responses[fixture]
        if condition == "C2":
            text = text.replace(benchmark.FIXTURES[fixture].required_tokens[0], "")
        duration = {"C0": 1000, "C1": 800, "C2": 600}[condition]
        return (
            media.MediaRecognition(
                index=prepared.ref.index,
                type=prepared.ref.type,
                status="ok",
                text=text,
                provider="private-provider",
            ),
            duration,
        )

    result = benchmark.run_benchmark(object(), invoker=invoke)

    assert result["status"] == "benchmark_passed"
    assert result["selected_condition"] == "C1"
    assert result["conditions"]["C1"]["gate_passed"] is True
    assert result["conditions"]["C2"]["gate_passed"] is False
    assert result["conditions"]["C1"]["payload_reduction_vs_c0"] >= 0.50
    assert result["conditions"]["C1"]["paired_median_latency_reduction_vs_c0"] >= 0.10
    rendered = benchmark.canonical_bytes(result).decode()
    assert "private-provider" not in rendered
    assert all(token not in rendered for fixture in benchmark.FIXTURES.values() for token in fixture.required_tokens)


def test_cli_defaults_offline_and_live_gate_failure_exits_one(monkeypatch, capsys):
    monkeypatch.setattr(benchmark, "run_live", lambda: {
        "schema": benchmark.SCHEMA,
        "status": "benchmark_gate_failed",
        "mode": "live",
    })

    assert benchmark.main([]) == 0
    offline = json.loads(capsys.readouterr().out)
    assert offline["mode"] == "offline"
    assert offline["provider_calls"] == 0

    assert benchmark.main(["--live"]) == 1
    live = json.loads(capsys.readouterr().out)
    assert live == {
        "mode": "live",
        "schema": benchmark.SCHEMA,
        "status": "benchmark_gate_failed",
    }


def test_cli_unexpected_failure_is_fixed_and_content_safe(monkeypatch, capsys):
    def fail():
        raise RuntimeError("PRIVATE endpoint response")

    monkeypatch.setattr(benchmark, "offline_result", fail)

    assert benchmark.main([]) == 2
    rendered = capsys.readouterr().out
    assert json.loads(rendered) == {
        "content_hidden": True,
        "identifiers_hidden": True,
        "mode": "offline",
        "onebot_calls": 0,
        "persistent": False,
        "production_unchanged": True,
        "provider_identity_hidden": True,
        "qq_send_calls": 0,
        "schema": benchmark.SCHEMA,
        "status": "benchmark_error:unknown",
    }
    assert "PRIVATE" not in rendered
