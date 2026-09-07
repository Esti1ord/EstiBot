"""No provider, lifespan, persistence or outbound execution."""
import json

import pytest

from qq_hermes_bridge import local_ocr, metrics, ocr_local_empty_shadow, runtime_stats
from qq_hermes_bridge import ocr_local_empty_native_gate as native
from test_bridge_ocr import load_bridge_module, configure_bridge


STAT = ocr_local_empty_shadow.NATIVE_COHORT_STAT


@pytest.fixture
def bridge():
    value = load_bridge_module()
    configure_bridge(value)
    value.RUNTIME_STATS_ENABLED = True
    value.PERF_OBS_ENABLED = True
    value.PERF_OBS_SAMPLE_RATE = 1.0
    value.OCR_LOCAL_ENABLED = True
    value.OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED = True
    value.OCR_LOCAL_EMPTY_STAGE_SHADOW = ocr_local_empty_shadow.OCRLocalEmptyShadowObserver(
        ocr_local_empty_shadow.OCRLocalEmptyShadowConfig(enabled=True),
    )
    return value


def empty_result():
    return local_ocr.LocalOCRResult(
        status="empty", error="no_text", empty_stage="below_confidence",
        diagnostic_available=True,
    )


def test_default_disabled_then_exact_same_observation_and_legacy_return(bridge, monkeypatch):
    observed = []
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda stat, **fields: observed.append((stat, fields)))
    assert bridge.OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED is False
    assert bridge.emit_ocr_local_empty_stage_shadow(empty_result(), route="direct") is True
    assert [stat for stat, _ in observed] == ["ocr_local_empty_stage_shadow"]
    observed.clear()
    bridge.OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED = True
    assert bridge.emit_ocr_local_empty_stage_shadow(empty_result(), route="direct") is True
    assert [stat for stat, _ in observed] == ["ocr_local_empty_stage_shadow", STAT]
    assert observed[0][1] == observed[1][1]
    summary = bridge.ocr_local_empty_stage_shadow_summary()
    assert summary["native_cohort_configured"] is True
    assert summary["native_cohort_active"] is True
    assert summary["observations"] == 2  # Once per original observation, not per stat.


@pytest.mark.parametrize("disabled", (
    "OCR_LOCAL_ENABLED", "OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED",
))
def test_native_cohort_requires_original_probe_prerequisites(bridge, monkeypatch, disabled):
    bridge.OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED = True
    setattr(bridge, disabled, False)
    observed = []
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *args, **kwargs: observed.append(args))
    assert bridge.ocr_local_empty_native_cohort_active() is False
    assert bridge.emit_ocr_local_empty_stage_shadow(empty_result(), route="background") is False
    assert observed == []


@pytest.mark.parametrize("disabled", (
    "RUNTIME_STATS_ENABLED", "PERF_OBS_ENABLED", "PERF_OBS_SAMPLE_RATE",
))
def test_disabled_persistence_is_not_reported_as_active(bridge, monkeypatch, disabled):
    bridge.OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED = True
    setattr(bridge, disabled, False if disabled != "PERF_OBS_SAMPLE_RATE" else 0.0)
    observed = []
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda stat, **kw: observed.append(stat))
    assert bridge.ocr_local_empty_native_cohort_active() is False
    assert bridge.emit_ocr_local_empty_stage_shadow(empty_result(), route="direct") is True
    assert observed == ["ocr_local_empty_stage_shadow"]


@pytest.mark.parametrize("status", ("ok", "error", "unavailable"))
def test_nonempty_outcomes_never_emit_native_samples(bridge, monkeypatch, status):
    bridge.OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED = True
    observed = []
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *args, **kwargs: observed.append(args))
    assert bridge.emit_ocr_local_empty_stage_shadow(local_ocr.LocalOCRResult(status=status), route="direct") is False
    assert observed == []


@pytest.mark.parametrize("failure", ("throw", "none"))
def test_observer_failure_is_retained_as_native_unavailable(bridge, monkeypatch, failure):
    bridge.OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED = True
    class BrokenObserver:
        def observe(self, _result, *, route):
            if failure == "throw":
                raise RuntimeError("PRIVATE")
            return None

        def record_error(self):
            raise RuntimeError("PRIVATE")

    bridge.OCR_LOCAL_EMPTY_STAGE_SHADOW = BrokenObserver()
    rows = []
    def emit(stat, **fields):
        rows.append(json.dumps({
            "ts": "2026-09-10T00:00:00+00:00",
            "event": runtime_stats.sanitize_stat_fields(stat, fields),
        }))
    monkeypatch.setattr(bridge, "emit_perf_stat", emit)
    assert bridge.emit_ocr_local_empty_stage_shadow(empty_result(), route="background") is False
    result = native.evaluate_lines(rows)["gate"]
    assert result["counts"]["observer_errors"] == 1
    assert result["status"] == "gate_failed"
    assert "PRIVATE" not in repr(rows)


def test_native_writer_failure_does_not_change_legacy_success(bridge, monkeypatch):
    bridge.OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED = True
    observed = []
    def emit(stat, **fields):
        observed.append(stat)
        if stat == STAT:
            raise RuntimeError("PRIVATE")
    monkeypatch.setattr(bridge, "emit_perf_stat", emit)
    assert bridge.emit_ocr_local_empty_stage_shadow(empty_result(), route="direct") is True
    assert observed == ["ocr_local_empty_stage_shadow", STAT]
    assert bridge.ocr_local_empty_stage_shadow_summary()["errors"] == 0


def test_stat_schema_is_fixed_and_new_stat_does_not_double_count_metrics(monkeypatch):
    fields = {
        "route": "background", "stage": "below_confidence",
        "diagnostic_available": True, "production_result_unchanged": True,
        "ocr_text": "PRIVATE", "group_id": "PRIVATE", "confidence_value": 0.49,
    }
    event = runtime_stats.sanitize_stat_fields(STAT, fields)
    assert set(event) == {
        "type", "stat", "route", "stage", "diagnostic_available",
        "production_result_unchanged",
    }
    assert "PRIVATE" not in repr(event)
    malformed = runtime_stats.sanitize_stat_fields(STAT, {
        "route": "PRIVATE", "stage": "PRIVATE", "diagnostic_available": "true",
        "production_result_unchanged": "true",
    })
    assert malformed["route"] == malformed["stage"] == "unknown"
    assert malformed["diagnostic_available"] is False
    assert malformed["production_result_unchanged"] is False
    calls = []
    monkeypatch.setattr(metrics._registry, "counter", lambda *args, **kwargs: calls.append(args))
    metrics.observe_runtime_stat(STAT, fields)
    assert calls == []
    metrics.observe_runtime_stat("ocr_local_empty_stage_shadow", fields)
    assert len(calls) == 1


def test_invalid_native_config_defaults_off(monkeypatch):
    monkeypatch.setenv("OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED", "invalid")
    assert load_bridge_module().OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED is False
