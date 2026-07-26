import json
from pathlib import Path

import pytest

from qq_hermes_bridge import ocr_dispatch_shadow as shadow


FIXTURE = Path(__file__).parent / "fixtures" / "ocr_semantic_skip_shadow_cases.json"


def config(**kwargs):
    return shadow.OCRSemanticSkipShadowConfig(enabled=True, **kwargs)


def candidate(**kwargs):
    values = {
        "request_text": "请识别文字，图上写了什么",
        "local_text": "LOCAL PRIVATE 2026 VISIBLE TEXT",
        "local_line_count": 2,
        "local_confidence": 0.92,
        "image_count": 1,
        "inclusion_source": "local",
    }
    values.update(kwargs)
    return shadow.evaluate_candidate(config(), **values)


def test_config_clamps_bounds_and_rejects_hostile_types():
    value = config(
        min_chars=-1,
        min_lines=999,
        min_confidence=-1,
        similarity_threshold=2,
    )
    assert value.min_chars == 1
    assert value.min_lines == 256
    assert value.min_confidence == 0.0
    assert value.similarity_threshold == 1.0

    with pytest.raises(TypeError):
        shadow.OCRSemanticSkipShadowConfig(enabled="yes")
    with pytest.raises(TypeError):
        config(min_chars="12")
    with pytest.raises(ValueError):
        config(min_confidence=float("nan"))


def test_request_classification_is_conservative_and_visual_wins():
    assert shadow.classify_request("帮我识别文字") == "text_only"
    assert shadow.classify_request("what does it say") == "text_only"
    assert shadow.classify_request("识别一下这是什么东西") == "visual"
    assert shadow.classify_request("解释这个梗图上的文字") == "visual"
    assert shadow.classify_request("看看") == "ambiguous"
    assert shadow.classify_request(object()) == "ambiguous"


def test_eligible_candidate_retains_only_repr_hidden_local_text():
    value = candidate()
    assert value.eligible is True
    assert value.reason == "eligible"
    assert value.request_class == "text_only"
    assert value.local_char_bucket == "12-40"
    assert value.local_line_bucket == "2-4"
    assert value.local_confidence_bucket == "high"
    assert "LOCAL PRIVATE" not in repr(value)


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"inclusion_source": "semantic_cache"}, "semantic_cache"),
        ({"inclusion_source": "none"}, "not_local"),
        ({"image_count": 2}, "multiple_images"),
        ({"local_text": "", "local_line_count": 0}, "local_unusable"),
        ({"local_text": "short"}, "local_too_short"),
        ({"local_confidence": 0.7}, "local_low_confidence"),
        ({"request_text": "这是什么东西"}, "visual_request"),
        ({"request_text": "看看"}, "ambiguous_request"),
    ],
)
def test_ineligible_reasons_retain_no_local_text(changes, reason):
    value = candidate(**changes)
    assert value.eligible is False
    assert value.decision == "keep_semantic"
    assert value.reason == reason
    assert value.local_text == ""
    assert "LOCAL PRIVATE" not in repr(value)


def test_similarity_comparison_input_is_bounded_before_sequence_matching():
    private = "PRIVATE_REPEAT_" * 1000
    assert len(shadow._comparison_text(private)) == 1200
    value = shadow.evaluate_candidate(
        config(min_chars=1),
        request_text="please transcribe what is written",
        local_text=private,
        local_line_count=1,
        local_confidence=0.99,
        image_count=1,
        inclusion_source="local",
    )
    observation = shadow.assess_semantic_result(
        config(min_chars=1),
        value,
        semantic_status="ok",
        semantic_text=private + "DIFFERENT",
        semantic_description="",
        duration_ms=1,
    )
    assert observation.comparison in {"exact", "high"}
    assert "PRIVATE_REPEAT" not in repr((value, observation))


def test_semantic_comparison_exact_high_low_empty_and_error():
    value = candidate()
    exact = shadow.assess_semantic_result(
        config(), value,
        semantic_status="ok",
        semantic_text="LOCAL PRIVATE 2026 VISIBLE TEXT",
        semantic_description="",
        duration_ms=123,
    )
    high = shadow.assess_semantic_result(
        config(), value,
        semantic_status="ok",
        semantic_text="LOCAL PRIVATE 2026 VISIBLE TEXT EXTRA",
        semantic_description="semantic private description",
        duration_ms=456,
    )
    low = shadow.assess_semantic_result(
        config(), value,
        semantic_status="ok",
        semantic_text="COMPLETELY DIFFERENT RESULT",
        semantic_description="",
        duration_ms=789,
    )
    empty = shadow.assess_semantic_result(
        config(), value,
        semantic_status="empty",
        semantic_text="",
        semantic_description="",
        duration_ms=1,
    )
    error = shadow.assess_semantic_result(
        config(), value,
        semantic_status="error",
        semantic_text="PRIVATE ERROR TEXT",
        semantic_description="PRIVATE ERROR DESCRIPTION",
        duration_ms=10**12,
    )

    assert exact.comparison == "exact"
    assert high.comparison == "high"
    assert high.description_present is True
    assert low.comparison == "low"
    assert empty.comparison == "semantic_empty"
    assert error.comparison == "semantic_error"
    assert error.duration_ms == 3_600_000
    rendered = repr((exact, high, low, empty, error))
    assert "PRIVATE ERROR" not in rendered
    assert "semantic private description" not in rendered


def test_ineligible_completion_is_not_eligible_proxy():
    value = candidate(request_text="看看")
    result = shadow.assess_semantic_result(
        config(), value,
        semantic_status="ok",
        semantic_text="PRIVATE SEMANTIC",
        semantic_description="PRIVATE DESCRIPTION",
        duration_ms=100,
    )
    assert result.comparison == "not_eligible"
    assert "PRIVATE" not in repr(result)


def test_observer_summary_is_fixed_aggregate_and_content_free():
    observer = shadow.OCRSemanticSkipShadowObserver(config())
    value = observer.candidate(
        request_text="请识别文字 PRIVATE REQUEST",
        local_text="PRIVATE LOCAL VISIBLE TEXT 2026",
        local_line_count=2,
        local_confidence=0.95,
        image_count=1,
        inclusion_source="local",
    )
    assert value is not None
    result = observer.complete(
        value,
        semantic_status="ok",
        semantic_text="PRIVATE LOCAL VISIBLE TEXT 2026",
        semantic_description="PRIVATE DESCRIPTION",
        duration_ms=3200,
    )
    assert result is not None
    summary = observer.summary()

    assert summary["enabled"] is True
    assert summary["production_dispatch_unchanged"] is True
    assert summary["content_hidden"] is True
    assert summary["identifiers_hidden"] is True
    assert summary["persistent"] is False
    assert summary["candidates"] == 1
    assert summary["completions"] == 1
    assert summary["decisions"]["eligible"] == 1
    assert summary["comparisons"]["exact"] == 1
    assert summary["semantic_statuses"]["ok"] == 1
    assert summary["description_present"]["true"] == 1
    rendered = repr(summary)
    assert "PRIVATE" not in rendered
    assert "request_text" not in rendered
    assert "local_text" not in rendered
    assert "semantic_text" not in rendered


def test_frozen_invented_policy_cases_cover_positive_and_visual_negatives():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert payload["schema"] == "ocr-semantic-skip-shadow-cases-v1"
    assert len(payload["cases"]) == 10
    observed_ids = []
    for case in payload["cases"]:
        observed_ids.append(case["id"])
        value = shadow.evaluate_candidate(
            config(),
            request_text=case["request_text"],
            local_text=case["local_text"],
            local_line_count=case["local_line_count"],
            local_confidence=case["local_confidence"],
            image_count=case["image_count"],
            inclusion_source=case["inclusion_source"],
        )
        assert value.decision == case["expected_decision"], case["id"]
        assert value.reason == case["expected_reason"], case["id"]
        observation = shadow.assess_semantic_result(
            config(),
            value,
            semantic_status=case["semantic_status"],
            semantic_text=case["semantic_text"],
            semantic_description=case["semantic_description"],
            duration_ms=1000,
        )
        assert observation.comparison == case["expected_comparison"], case["id"]
    assert len(observed_ids) == len(set(observed_ids))
    negative = [case for case in payload["cases"] if case["expected_decision"] == "keep_semantic"]
    assert negative
    assert all(case["expected_reason"] != "eligible" for case in negative)


def test_background_candidate_reuses_local_sufficiency_without_request_classification():
    value = shadow.evaluate_background_candidate(
        config(min_chars=40, min_lines=2),
        local_text="PRIVATE BACKGROUND LOCAL TEXT " * 3,
        local_line_count=3,
        local_confidence=0.94,
        image_count=1,
        inclusion_source="local",
    )

    assert value.eligible is True
    assert value.request_class == "background"
    assert value.reason == "eligible"
    assert value.local_char_bucket == "41-120"
    assert value.local_line_bucket == "2-4"
    assert value.local_confidence_bucket == "high"
    assert "PRIVATE" not in repr(value)


def test_background_candidate_does_not_depend_on_direct_request_cues(monkeypatch):
    monkeypatch.setattr(
        shadow,
        "classify_request",
        lambda _value: (_ for _ in ()).throw(AssertionError("classifier must not run")),
    )

    value = shadow.evaluate_background_candidate(
        config(min_chars=40, min_lines=2),
        local_text="BACKGROUND LOCAL TEXT LONG ENOUGH " * 3,
        local_line_count=3,
        local_confidence=0.94,
        image_count=1,
        inclusion_source="local",
    )

    assert value.eligible is True
    assert value.request_class == "background"


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"image_count": 2}, "multiple_images"),
        ({"inclusion_source": "semantic_cache"}, "semantic_cache"),
        ({"local_text": "", "local_line_count": 0}, "local_unusable"),
        ({"local_text": "short"}, "local_too_short"),
        ({"local_line_count": 1}, "local_too_short"),
        ({"local_confidence": 0.79}, "local_low_confidence"),
    ],
)
def test_background_candidate_rejections_are_content_free(changes, reason):
    values = {
        "local_text": "BACKGROUND LOCAL TEXT LONG ENOUGH " * 3,
        "local_line_count": 3,
        "local_confidence": 0.94,
        "image_count": 1,
        "inclusion_source": "local",
    }
    values.update(changes)

    value = shadow.evaluate_background_candidate(
        config(min_chars=40, min_lines=2),
        **values,
    )

    assert value.eligible is False
    assert value.request_class == "background"
    assert value.reason == reason
    assert value.local_text == ""


def test_separate_background_observer_records_visual_layout_disagreement():
    observer = shadow.OCRSemanticSkipShadowObserver(
        config(min_chars=40, min_lines=2)
    )
    value = observer.background_candidate(
        local_text="PRIVATE BACKGROUND LOCAL TEXT " * 3,
        local_line_count=3,
        local_confidence=0.95,
        image_count=1,
        inclusion_source="local",
    )
    assert value is not None
    result = observer.complete(
        value,
        semantic_status="ok",
        semantic_text="UNRELATED VISUAL LAYOUT DESCRIPTION",
        semantic_description="",
        duration_ms=4200,
    )
    summary = observer.summary()

    assert result is not None
    assert result.comparison == "low"
    assert summary["candidates"] == 1
    assert summary["completions"] == 1
    assert summary["request_classes"]["background"] == 1
    assert summary["comparisons"]["low"] == 1
    assert "PRIVATE" not in repr(summary)


def test_disabled_observer_is_inert():
    observer = shadow.OCRSemanticSkipShadowObserver()
    assert observer.candidate(
        request_text="PRIVATE",
        local_text="PRIVATE",
        local_line_count=1,
        local_confidence=1,
        image_count=1,
        inclusion_source="local",
    ) is None
    assert observer.summary()["candidates"] == 0
