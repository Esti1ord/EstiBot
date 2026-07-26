import hashlib

import pytest

from qq_hermes_bridge import (
    media,
    ocr_model_benchmark as benchmark,
    ocr_output_budget_benchmark,
    ocr_payload_benchmark,
    ocr_payload_confirmation,
    vision,
)


def _primary_provider():
    return vision.OpenAICompatibleVisionProvider(
        base_url="https://same.example.test/v1",
        model="control-model",
        api_key_env="MODEL_TEST_KEY",
        timeout=30,
        max_result_chars=1600,
    )


def _complete_output(fixture: str, *, drop_visual: int | None = None) -> str:
    spec = benchmark.FIXTURES[fixture]
    values = list(spec.required_text)
    for index, group in enumerate(spec.required_visual_groups):
        if index != drop_visual:
            values.append(group[0])
    return " ".join(values)


def _invoker(
    _provider,
    _prepared,
    _prompt,
    fixture,
    condition,
    repeat,
):
    duration = 1000 + repeat * 20 if condition == "M0" else 600 + repeat * 20
    return (
        media.MediaRecognition(
            index=0,
            type="image",
            status="ok",
            text=_complete_output(fixture),
            provider="hidden",
        ),
        duration,
    )


def test_fixture_generation_is_deterministic_disjoint_and_bounded():
    old_text = set()
    for spec in ocr_payload_benchmark.FIXTURES.values():
        old_text.update(spec.required_tokens)
    for spec in ocr_payload_confirmation.FIXTURES.values():
        old_text.update(spec.required_text)
    for spec in ocr_output_budget_benchmark.FIXTURES.values():
        old_text.update(spec.required_text)

    hashes = []
    new_text = set()
    for name in benchmark.FIXTURE_ORDER:
        first = benchmark.build_fixture(name)
        second = benchmark.build_fixture(name)
        assert first.content == second.content
        prepared = benchmark.prepare_fixture(first)
        assert prepared.status == "ok"
        assert prepared.width * prepared.height <= benchmark.CONTROL_MAX_OUTPUT_PIXELS
        assert prepared.output_bytes <= benchmark.CONTROL_MAX_OUTPUT_BYTES
        hashes.append(hashlib.sha256(first.content).hexdigest())
        new_text.update(benchmark.FIXTURES[name].required_text)

    assert len(hashes) == len(set(hashes)) == 6
    assert new_text.isdisjoint(old_text)


def test_schedule_is_exact_and_alternates_conditions():
    schedule = benchmark.call_schedule()

    assert len(schedule) == benchmark.EXPECTED_TOTAL_CALLS == 24
    for fixture in benchmark.FIXTURE_ORDER:
        rows = [row for row in schedule if row[0] == fixture]
        assert rows == [
            (fixture, 0, "M0"),
            (fixture, 0, "M1"),
            (fixture, 1, "M1"),
            (fixture, 1, "M0"),
        ]


def test_offline_result_is_zero_call_deterministic_and_content_hidden():
    first = benchmark.offline_result()
    second = benchmark.offline_result()
    rendered = ocr_payload_benchmark.canonical_bytes(first).decode()

    assert first == second
    assert first["status"] == "offline_ready"
    assert first["scheduled_live_calls"] == 24
    assert first["provider_calls"] == 0
    assert first["network_calls"] == 0
    assert first["onebot_calls"] == 0
    assert first["qq_send_calls"] == 0
    assert first["production_unchanged"] is True
    assert all(
        token not in rendered
        for spec in benchmark.FIXTURES.values()
        for token in spec.required_text + spec.forbidden_terms
        if len(token) >= 4 and not token.isdigit()
    )


def test_scoring_covers_text_visual_forbidden_and_late_sentinel():
    spec = benchmark.FIXTURES["network_diagram"]
    value = _complete_output(spec.name) + " GHOST-000"
    score = benchmark.score_provider_output(spec.name, value)

    assert score.required_text_count == score.found_text_count
    assert score.required_visual_count == score.found_visual_count
    assert score.forbidden_hit_count == 1
    assert score.late_sentinel_found is True
    assert benchmark.score_provider_output("unknown", object()) == benchmark.ModelScore(
        0, 0, 0, 0, 0, False
    )


def test_control_clone_changes_only_model(monkeypatch):
    monkeypatch.setenv("MODEL_TEST_KEY", "secret")
    primary = _primary_provider()

    providers = benchmark._validate_and_clone_conditions(
        primary,
        secondary_enabled=True,
        secondary_provider="custom",
        secondary_model="candidate-model",
        secondary_base_url="https://same.example.test/v1/chat/completions",
        secondary_api_key_env="MODEL_TEST_KEY",
    )

    assert tuple(providers) == benchmark.CONDITION_ORDER
    assert providers["M0"] is primary
    candidate = providers["M1"]
    assert candidate.model == "candidate-model"
    for field in (
        "base_url", "api_key_env", "timeout", "max_result_chars",
        "max_output_tokens", "name", "transport",
    ):
        assert getattr(candidate, field) == getattr(primary, field)


@pytest.mark.parametrize(
    "changes",
    [
        {"secondary_enabled": False},
        {"secondary_provider": "none"},
        {"secondary_model": "control-model"},
        {"secondary_base_url": "https://other.example.test/v1"},
        {"secondary_api_key_env": "OTHER_KEY"},
    ],
)
def test_control_clone_rejects_any_non_model_drift(monkeypatch, changes):
    monkeypatch.setenv("MODEL_TEST_KEY", "secret")
    monkeypatch.setenv("OTHER_KEY", "secret")
    values = {
        "secondary_enabled": True,
        "secondary_provider": "custom",
        "secondary_model": "candidate-model",
        "secondary_base_url": "https://same.example.test/v1",
        "secondary_api_key_env": "MODEL_TEST_KEY",
    }
    values.update(changes)

    with pytest.raises(benchmark.ModelBenchmarkError, match="control_mismatch"):
        benchmark._validate_and_clone_conditions(_primary_provider(), **values)


def test_control_rejects_nonzero_primary_token_override(monkeypatch):
    monkeypatch.setenv("MODEL_TEST_KEY", "secret")
    primary = vision.OpenAICompatibleVisionProvider(
        base_url="https://same.example.test/v1",
        model="control-model",
        api_key_env="MODEL_TEST_KEY",
        timeout=30,
        max_result_chars=1600,
        max_output_tokens=128,
    )
    with pytest.raises(benchmark.ModelBenchmarkError, match="control_mismatch"):
        benchmark._validate_and_clone_conditions(
            primary,
            secondary_enabled=True,
            secondary_provider="custom",
            secondary_model="candidate-model",
            secondary_base_url="https://same.example.test/v1",
            secondary_api_key_env="MODEL_TEST_KEY",
        )


def test_preprocess_control_rejects_live_drift(monkeypatch):
    for name in (
        "OCR_PREPROCESS_MAX_INPUT_PIXELS",
        "OCR_PREPROCESS_MAX_OUTPUT_PIXELS",
        "OCR_PREPROCESS_MAX_DIMENSION",
        "OCR_PREPROCESS_MAX_BYTES",
        "OCR_PREPROCESS_JPEG_QUALITY",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OCR_PREPROCESS_ENABLED", "true")
    benchmark._validate_preprocess_control()

    monkeypatch.setenv("OCR_PREPROCESS_MAX_OUTPUT_PIXELS", "4000000")
    with pytest.raises(benchmark.ModelBenchmarkError, match="control_mismatch"):
        benchmark._validate_preprocess_control()


def test_aggregate_selects_candidate_only_when_every_gate_passes():
    result = benchmark.run_benchmark(
        {"M0": object(), "M1": object()},
        prompt="effective production prompt",
        invoker=_invoker,
    )
    rendered = ocr_payload_benchmark.canonical_bytes(result).decode()

    assert result["status"] == "benchmark_passed"
    assert result["selected_condition"] == "M1"
    assert result["provider_calls"] == 24
    assert result["conditions"]["M1"]["paired_median_latency_reduction_vs_m0"] >= 0.20
    assert result["conditions"]["M1"]["per_fixture_noninferior"] is True
    assert result["conditions"]["M1"]["gate_passed"] is True
    assert set(result["fixture_counts"]) == {f"F{index}" for index in range(6)}
    assert all(
        token not in rendered
        for spec in benchmark.FIXTURES.values()
        for token in spec.required_text + spec.forbidden_terms
        if len(token) >= 4 and not token.isdigit()
    )


@pytest.mark.parametrize(
    "failure",
    ["quality", "call", "forbidden", "sentinel", "latency"],
)
def test_candidate_failure_families_select_none(failure):
    def invoke(provider, prepared, prompt, fixture, condition, repeat):
        result, duration = _invoker(
            provider, prepared, prompt, fixture, condition, repeat
        )
        if condition == "M1" and fixture == "network_diagram":
            if failure == "quality":
                result = media.MediaRecognition(
                    index=0,
                    type="image",
                    status="ok",
                    text=_complete_output(fixture, drop_visual=0),
                    provider="hidden",
                )
            elif failure == "call" and repeat == 0:
                result = media.MediaRecognition(
                    index=0,
                    type="image",
                    status="error",
                    error="timeout",
                    provider="hidden",
                )
            elif failure == "forbidden":
                result = media.MediaRecognition(
                    index=0,
                    type="image",
                    status="ok",
                    text=_complete_output(fixture) + " GHOST-000",
                    provider="hidden",
                )
            elif failure == "sentinel":
                sentinel = benchmark.FIXTURES[fixture].late_sentinel
                result = media.MediaRecognition(
                    index=0,
                    type="image",
                    status="ok",
                    text=_complete_output(fixture).replace(sentinel, ""),
                    provider="hidden",
                )
        if failure == "latency" and condition == "M1":
            duration = 900 + repeat * 20
        return result, duration

    result = benchmark.run_benchmark(
        {"M0": object(), "M1": object()},
        prompt="effective production prompt",
        invoker=invoke,
    )

    assert result["status"] == "benchmark_gate_failed"
    assert result["selected_condition"] == "none"
    assert result["branch_terminated"] is True
    assert result["production_unchanged"] is True


def test_empty_prompt_fails_before_invoker_dispatch():
    with pytest.raises(benchmark.ModelBenchmarkError, match="control_mismatch"):
        benchmark.run_benchmark(
            {"M0": object(), "M1": object()},
            prompt="",
            invoker=lambda *_args: pytest.fail("must not dispatch"),
        )


def test_live_preflight_failure_has_zero_dispatch_and_redacts_exception(monkeypatch, capsys):
    monkeypatch.setattr(
        benchmark,
        "live_conditions_from_env",
        lambda: (_ for _ in ()).throw(
            benchmark.ModelBenchmarkError("control_mismatch")
        ),
    )
    monkeypatch.setattr(
        benchmark,
        "run_benchmark",
        lambda *_args, **_kwargs: pytest.fail("must not dispatch"),
    )

    assert benchmark.main(["--live"]) == 2
    output = capsys.readouterr().out
    assert "benchmark_error:control_mismatch" in output
    assert '"provider_calls":0' in output
    assert "secret" not in output


def test_default_cli_is_offline_and_unknown_exception_is_content_safe(monkeypatch, capsys):
    assert benchmark.main([]) == 0
    assert '"status":"offline_ready"' in capsys.readouterr().out

    monkeypatch.setattr(
        benchmark,
        "offline_result",
        lambda: (_ for _ in ()).throw(RuntimeError("PRIVATE MODEL OUTPUT")),
    )
    assert benchmark.main([]) == 2
    output = capsys.readouterr().out
    assert "benchmark_error:unknown" in output
    assert "PRIVATE" not in output
