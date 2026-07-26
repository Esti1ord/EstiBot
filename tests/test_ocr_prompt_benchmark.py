import hashlib

import pytest

from qq_hermes_bridge import (
    media,
    ocr_model_benchmark,
    ocr_output_budget_benchmark,
    ocr_payload_benchmark,
    ocr_payload_confirmation,
    ocr_prompt_benchmark as benchmark,
    vision,
)


def _complete_output(fixture: str, *, visual_limit: int | None = None) -> str:
    spec = benchmark.FIXTURES[fixture]
    values = list(spec.required_text)
    groups = spec.required_visual_groups
    if visual_limit is not None:
        groups = groups[:visual_limit]
    values.extend(group[0] for group in groups)
    return " ".join(values)


def _invoker(provider, _prepared, prompt, fixture, condition, repeat):
    assert provider is _PROVIDER
    assert prompt in {
        vision.DEFAULT_IMAGE_PROMPT,
        benchmark.TREATMENT_PROMPT,
    }
    if condition == "P0":
        output = _complete_output(fixture, visual_limit=1)
        duration = 1000 + repeat * 20
    else:
        output = _complete_output(fixture)
        duration = 1030 + repeat * 20
    return (
        media.MediaRecognition(
            index=0,
            type="image",
            status="ok",
            text=output,
            provider="hidden",
        ),
        duration,
    )


_PROVIDER = object()


def _old_text_values() -> set[str]:
    values = set()
    for spec in ocr_payload_benchmark.FIXTURES.values():
        values.update(spec.required_tokens)
    for spec in ocr_payload_confirmation.FIXTURES.values():
        values.update(spec.required_text)
    for spec in ocr_output_budget_benchmark.FIXTURES.values():
        values.update(spec.required_text)
    for spec in ocr_model_benchmark.FIXTURES.values():
        values.update(spec.required_text)
    return values


def test_control_prompt_identity_and_treatment_bounds_are_frozen():
    assert len(vision.DEFAULT_IMAGE_PROMPT) == benchmark.CONTROL_PROMPT_CHARS
    assert (
        hashlib.sha256(vision.DEFAULT_IMAGE_PROMPT.encode()).hexdigest()
        == benchmark.CONTROL_PROMPT_SHA256
    )
    assert 0 < len(benchmark.TREATMENT_PROMPT) <= benchmark.MAX_TREATMENT_PROMPT_CHARS
    assert benchmark.TREATMENT_PROMPT != vision.DEFAULT_IMAGE_PROMPT
    assert benchmark.validate_prompt_controls(
        vision.DEFAULT_IMAGE_PROMPT,
        benchmark.TREATMENT_PROMPT,
    ) == {
        "P0": vision.DEFAULT_IMAGE_PROMPT,
        "P1": benchmark.TREATMENT_PROMPT,
    }


@pytest.mark.parametrize(
    ("control", "treatment"),
    [
        ("changed control", benchmark.TREATMENT_PROMPT),
        (vision.DEFAULT_IMAGE_PROMPT, ""),
        (vision.DEFAULT_IMAGE_PROMPT, vision.DEFAULT_IMAGE_PROMPT),
        (vision.DEFAULT_IMAGE_PROMPT, "X" * 241),
        (object(), benchmark.TREATMENT_PROMPT),
    ],
)
def test_prompt_control_mismatch_fails_closed(control, treatment):
    with pytest.raises(benchmark.PromptBenchmarkError, match="control_mismatch"):
        benchmark.validate_prompt_controls(control, treatment)


def test_fixture_generation_is_deterministic_disjoint_and_bounded():
    old_text = _old_text_values()
    new_text = set()
    hashes = []
    for name in benchmark.FIXTURE_ORDER:
        first = benchmark.build_fixture(name)
        second = benchmark.build_fixture(name)
        assert first.content == second.content
        prepared = benchmark.prepare_fixture(first)
        assert prepared.status == "ok"
        assert prepared.width * prepared.height <= ocr_model_benchmark.CONTROL_MAX_OUTPUT_PIXELS
        assert prepared.output_bytes <= ocr_model_benchmark.CONTROL_MAX_OUTPUT_BYTES
        hashes.append(hashlib.sha256(first.content).hexdigest())
        new_text.update(benchmark.FIXTURES[name].required_text)

    assert len(hashes) == len(set(hashes)) == 6
    assert new_text.isdisjoint(old_text)


def test_schedule_is_exact_and_alternates_prompts():
    schedule = benchmark.call_schedule()

    assert len(schedule) == benchmark.EXPECTED_TOTAL_CALLS == 24
    for fixture in benchmark.FIXTURE_ORDER:
        assert [row for row in schedule if row[0] == fixture] == [
            (fixture, 0, "P0"),
            (fixture, 0, "P1"),
            (fixture, 1, "P1"),
            (fixture, 1, "P0"),
        ]


def test_offline_result_is_deterministic_zero_call_and_content_hidden():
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
    assert first["prompt_hidden"] is True
    assert benchmark.TREATMENT_PROMPT not in rendered
    assert all(
        token not in rendered
        for spec in benchmark.FIXTURES.values()
        for token in spec.required_text + spec.forbidden_terms
        if len(token) >= 4 and not token.isdigit()
    )


def test_scoring_covers_text_visual_forbidden_and_sentinel():
    spec = benchmark.FIXTURES["device_dashboard"]
    score = benchmark.score_provider_output(
        spec.name,
        _complete_output(spec.name) + " GHOST-000",
    )

    assert score.required_text_count == score.found_text_count
    assert score.required_visual_count == score.found_visual_count
    assert score.forbidden_hit_count == 1
    assert score.late_sentinel_found is True
    assert benchmark.score_provider_output("unknown", object()) == benchmark.PromptScore(
        0, 0, 0, 0, 0, False
    )


def test_positive_gate_uses_same_provider_and_selects_treatment():
    result = benchmark.run_benchmark(
        _PROVIDER,
        prompts={
            "P0": vision.DEFAULT_IMAGE_PROMPT,
            "P1": benchmark.TREATMENT_PROMPT,
        },
        invoker=_invoker,
    )
    rendered = ocr_payload_benchmark.canonical_bytes(result).decode()

    assert result["status"] == "benchmark_passed"
    assert result["selected_condition"] == "P1"
    assert result["provider_calls"] == 24
    p1 = result["conditions"]["P1"]
    assert p1["text_per_fixture_noninferior"] is True
    assert p1["visual_per_fixture_noninferior"] is True
    assert p1["visual_recall_improvement_vs_p0"] >= 0.20
    assert p1["strictly_improved_visual_fixtures"] == 6
    assert p1["paired_median_latency_reduction_vs_p0"] >= -0.05
    assert p1["gate_passed"] is True
    assert benchmark.TREATMENT_PROMPT not in rendered
    assert set(result["fixture_counts"]) == {f"F{index}" for index in range(6)}


@pytest.mark.parametrize(
    "failure",
    [
        "text",
        "visual_delta",
        "per_fixture",
        "improved_count",
        "forbidden",
        "sentinel",
        "length",
        "median_latency",
        "p90_latency",
        "call",
    ],
)
def test_treatment_failure_families_select_none(failure):
    def invoke(provider, prepared, prompt, fixture, condition, repeat):
        result, duration = _invoker(
            provider, prepared, prompt, fixture, condition, repeat
        )
        if condition == "P1":
            output = result.text
            if failure == "text" and fixture == "menu_poster":
                output = output.replace("MENU-437", "")
            elif failure == "visual_delta":
                output = _complete_output(fixture, visual_limit=1)
            elif failure == "per_fixture" and fixture == "transit_map":
                output = " ".join(benchmark.FIXTURES[fixture].required_text)
            elif failure == "improved_count" and benchmark.FIXTURE_ORDER.index(fixture) >= 3:
                output = _complete_output(fixture, visual_limit=1)
            elif failure == "forbidden":
                output += " GHOST-000"
            elif failure == "sentinel":
                output = output.replace(
                    benchmark.FIXTURES[fixture].late_sentinel,
                    "",
                )
            elif failure == "length":
                output += " X" * 700
            elif failure == "call" and fixture == "line_chart" and repeat == 0:
                return (
                    media.MediaRecognition(
                        index=0,
                        type="image",
                        status="error",
                        error="timeout",
                        provider="hidden",
                    ),
                    duration,
                )
            result = media.MediaRecognition(
                index=0,
                type="image",
                status="ok",
                text=output,
                provider="hidden",
            )
            if failure == "median_latency":
                duration = 1100 + repeat * 20
            elif failure == "p90_latency" and fixture == "object_shelf":
                duration = 1500
        return result, duration

    result = benchmark.run_benchmark(
        _PROVIDER,
        prompts={
            "P0": vision.DEFAULT_IMAGE_PROMPT,
            "P1": benchmark.TREATMENT_PROMPT,
        },
        invoker=invoke,
    )

    assert result["status"] == "benchmark_gate_failed"
    assert result["selected_condition"] == "none"
    assert result["branch_terminated"] is True
    assert result["production_unchanged"] is True


def test_live_inputs_use_one_primary_provider_and_prompt_only_conditions(monkeypatch):
    primary = vision.OpenAICompatibleVisionProvider(
        base_url="https://same.example.test/v1",
        model="primary-model",
        api_key_env="PROMPT_TEST_KEY",
        timeout=30,
        max_result_chars=1600,
    )
    monkeypatch.setattr(
        ocr_payload_benchmark,
        "live_provider_from_env",
        lambda: primary,
    )
    monkeypatch.setattr(
        ocr_model_benchmark,
        "_validate_preprocess_control",
        lambda: None,
    )
    monkeypatch.setenv("OCR_IMAGE_PROMPT", vision.DEFAULT_IMAGE_PROMPT)

    provider, prompts = benchmark.live_inputs_from_env()

    assert provider is primary
    assert prompts == {
        "P0": vision.DEFAULT_IMAGE_PROMPT,
        "P1": benchmark.TREATMENT_PROMPT,
    }


def test_nonzero_token_override_or_empty_prompt_dict_rejects_before_dispatch(monkeypatch):
    primary = vision.OpenAICompatibleVisionProvider(
        base_url="https://same.example.test/v1",
        model="primary-model",
        api_key_env="PROMPT_TEST_KEY",
        max_output_tokens=128,
    )
    monkeypatch.setattr(
        ocr_payload_benchmark,
        "live_provider_from_env",
        lambda: primary,
    )
    with pytest.raises(benchmark.PromptBenchmarkError, match="control_mismatch"):
        benchmark.live_inputs_from_env()

    with pytest.raises(benchmark.PromptBenchmarkError, match="control_mismatch"):
        benchmark.run_benchmark(
            object(),
            prompts={"P0": vision.DEFAULT_IMAGE_PROMPT, "P1": ""},
            invoker=lambda *_args: pytest.fail("must not dispatch"),
        )


def test_live_preflight_failure_is_zero_dispatch_and_content_safe(monkeypatch, capsys):
    monkeypatch.setattr(
        benchmark,
        "live_inputs_from_env",
        lambda: (_ for _ in ()).throw(
            benchmark.PromptBenchmarkError("control_mismatch")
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
    assert benchmark.TREATMENT_PROMPT not in output


def test_default_cli_and_unknown_exception_are_content_safe(monkeypatch, capsys):
    assert benchmark.main([]) == 0
    assert '"status":"offline_ready"' in capsys.readouterr().out

    monkeypatch.setattr(
        benchmark,
        "offline_result",
        lambda: (_ for _ in ()).throw(RuntimeError("PRIVATE PROMPT OUTPUT")),
    )
    assert benchmark.main([]) == 2
    output = capsys.readouterr().out
    assert "benchmark_error:unknown" in output
    assert "PRIVATE" not in output
