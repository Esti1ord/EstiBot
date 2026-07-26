import ast
import inspect

import pytest

from qq_hermes_bridge import (
    ocr_background_confidence_shadow as confidence,
    ocr_dispatch_shadow,
)


def active_observer():
    return confidence.OCRBackgroundConfidenceShadowObserver(
        confidence.OCRBackgroundConfidenceShadowConfig(
            enabled=True,
            upstream_active=True,
            control_ready=True,
        )
    )


def candidate(observer, **changes):
    values = {
        "local_text": "PRIVATE MEDIUM LOCAL TEXT " * 3,
        "local_line_count": 3,
        "local_confidence": 0.70,
        "image_count": 1,
        "inclusion_source": "local",
    }
    values.update(changes)
    return observer.candidate(**values)


def complete(observer, value, **changes):
    values = {
        "semantic_status": "ok",
        "semantic_text": "PRIVATE MEDIUM LOCAL TEXT " * 3,
        "semantic_description": "",
        "duration_ms": 4200,
    }
    values.update(changes)
    return observer.complete(value, **values)


def test_owner_has_no_runtime_provider_prompt_storage_or_outbound_dependency():
    tree = ast.parse(inspect.getsource(confidence))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    forbidden = {
        "runtime", "media_fetch", "vision", "prompt_service", "onebot",
        "outbound", "runtime_stats", "metrics", "sqlite3", "requests",
        "httpx", "subprocess",
    }
    assert imported.isdisjoint(forbidden)


def test_frozen_conditions_differ_only_by_confidence():
    config = confidence.OCRBackgroundConfidenceShadowConfig(
        enabled=True,
        upstream_active=True,
        control_ready=True,
    )
    control = config.control_policy()
    treatment = config.treatment_policy()

    assert config.active is True
    assert control.enabled is treatment.enabled is True
    assert control.min_chars == treatment.min_chars == confidence.MIN_CHARS == 40
    assert control.min_lines == treatment.min_lines == confidence.MIN_LINES == 2
    assert control.similarity_threshold == treatment.similarity_threshold == 0.80
    assert control.min_confidence == confidence.CONTROL_MIN_CONFIDENCE == 0.80
    assert treatment.min_confidence == confidence.TREATMENT_MIN_CONFIDENCE == 0.60
    assert {
        field
        for field in ("enabled", "min_chars", "min_lines", "min_confidence", "similarity_threshold")
        if getattr(control, field) != getattr(treatment, field)
    } == {"min_confidence"}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"enabled": "yes"},
        {"upstream_active": 1},
        {"control_ready": None},
    ],
)
def test_config_rejects_hostile_state_types(kwargs):
    with pytest.raises(TypeError):
        confidence.OCRBackgroundConfidenceShadowConfig(**kwargs)


def test_effective_active_requires_flag_upstream_and_exact_control():
    for enabled, upstream, ready, expected in (
        (False, True, True, False),
        (True, False, True, False),
        (True, True, False, False),
        (True, True, True, True),
    ):
        config = confidence.OCRBackgroundConfidenceShadowConfig(
            enabled=enabled,
            upstream_active=upstream,
            control_ready=ready,
        )
        observer = confidence.OCRBackgroundConfidenceShadowObserver(config)
        assert config.active is expected
        assert (candidate(observer) is not None) is expected


def test_medium_confidence_is_treatment_only_and_repr_hidden():
    observer = active_observer()
    value = candidate(observer, local_confidence=0.70)

    assert value is not None
    assert value.eligibility_pair == "treatment_only"
    assert value.control_reason == "local_low_confidence"
    assert value.treatment_reason == "eligible"
    assert value.local_confidence_bucket == "medium"
    assert value.control_candidate.local_text == ""
    assert value.treatment_candidate.local_text
    assert "PRIVATE" not in repr(value)


@pytest.mark.parametrize(
    ("confidence_value", "expected_pair"),
    [
        (0.599, "both_keep"),
        (0.60, "treatment_only"),
        (0.799, "treatment_only"),
        (0.80, "both_eligible"),
        (0.95, "both_eligible"),
    ],
)
def test_confidence_boundary_pairs_are_exact(confidence_value, expected_pair):
    value = candidate(active_observer(), local_confidence=confidence_value)
    assert value is not None
    assert value.eligibility_pair == expected_pair


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"local_text": "", "local_line_count": 0}, "local_unusable"),
        ({"local_text": "short"}, "local_too_short"),
        ({"local_line_count": 1}, "local_too_short"),
        ({"image_count": 2}, "multiple_images"),
        ({"inclusion_source": "semantic_cache"}, "semantic_cache"),
        ({"inclusion_source": "none"}, "not_local"),
    ],
)
def test_frozen_negative_cases_remain_both_keep(changes, reason):
    value = candidate(active_observer(), **changes)
    assert value is not None
    assert value.eligibility_pair == "both_keep"
    assert value.control_reason == reason
    assert value.treatment_reason == reason
    assert value.control_candidate.local_text == ""
    assert value.treatment_candidate.local_text == ""


@pytest.mark.parametrize(
    ("semantic_status", "semantic_text", "expected"),
    [
        ("ok", "PRIVATE MEDIUM LOCAL TEXT " * 3, "exact"),
        ("ok", ("PRIVATE MEDIUM LOCAL TEXT " * 3) + "EXTRA", "high"),
        ("ok", "COMPLETELY DIFFERENT SEMANTIC RESULT", "low"),
        ("empty", "", "semantic_empty"),
        ("error", "PRIVATE ERROR", "semantic_error"),
    ],
)
def test_treatment_only_comparisons_are_attributed_separately(
    semantic_status,
    semantic_text,
    expected,
):
    observer = active_observer()
    value = candidate(observer)
    observation = complete(
        observer,
        value,
        semantic_status=semantic_status,
        semantic_text=semantic_text,
        semantic_description="PRIVATE DESCRIPTION",
    )
    summary = observer.summary()

    assert observation is not None
    assert observation.eligibility_pair == "treatment_only"
    assert observation.comparison == expected
    assert summary["comparisons"][expected] == 1
    assert summary["treatment_only_comparisons"][expected] == 1
    assert summary["eligibility_pairs"]["treatment_only"] == 1
    assert "PRIVATE" not in repr((observation, summary))


def test_both_keep_completion_records_not_eligible_not_treatment_evidence():
    observer = active_observer()
    value = candidate(observer, local_confidence=0.50)
    observation = complete(observer, value)
    summary = observer.summary()

    assert observation is not None
    assert observation.comparison == "not_eligible"
    assert summary["comparisons"]["not_eligible"] == 1
    assert summary["treatment_only_comparisons"]["not_eligible"] == 0


def test_summary_is_fixed_content_free_and_has_no_dispatch_decision():
    observer = active_observer()
    value = candidate(observer)
    complete(observer, value, semantic_description="PRIVATE VISUAL DESCRIPTION")
    summary = observer.summary()

    assert summary["enabled"] is True
    assert summary["active"] is True
    assert summary["control_ready"] is True
    assert summary["production_dispatch_unchanged"] is True
    assert summary["prompt_context_send_unchanged"] is True
    assert summary["content_hidden"] is True
    assert summary["identifiers_hidden"] is True
    assert summary["persistent"] is False
    assert summary["config"] == {
        "min_chars": 40,
        "min_lines": 2,
        "control_min_confidence": 0.80,
        "treatment_min_confidence": 0.60,
        "similarity_threshold": 0.80,
    }
    assert summary["candidates"] == summary["completions"] == 1
    rendered = repr(summary)
    for forbidden in (
        "PRIVATE",
        "local_text",
        "semantic_text",
        "semantic_description",
        "group_id",
        "message_id",
        "provider",
    ):
        assert forbidden not in rendered


def test_aggregate_rejects_wrong_types_and_observer_failure_is_bounded(monkeypatch):
    aggregate = confidence.OCRBackgroundConfidenceShadowAggregate()
    with pytest.raises(TypeError):
        aggregate.record_candidate(object())
    with pytest.raises(TypeError):
        aggregate.record_observation(object())

    observer = active_observer()
    monkeypatch.setattr(
        ocr_dispatch_shadow,
        "evaluate_background_candidate",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
    )
    assert candidate(observer) is None
    assert observer.error_count() == 1
    assert observer.summary()["errors"] == 1
    assert "PRIVATE" not in repr(observer.summary())
