import ast
import inspect

import pytest

from qq_hermes_bridge import local_ocr
from qq_hermes_bridge import ocr_local_empty_shadow as shadow


def test_owner_has_no_runtime_provider_network_storage_or_outbound_dependency():
    tree = ast.parse(inspect.getsource(shadow))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    forbidden = {
        "runtime", "vision", "media", "media_fetch", "ocr_scheduler",
        "model_client", "requests", "httpx", "socket", "subprocess",
        "sqlite3", "onebot", "outbound",
    }
    assert imported.isdisjoint(forbidden)


def _empty(stage="detector_empty", available=True):
    return local_ocr.LocalOCRResult(
        status="empty",
        error="no_text",
        empty_stage=stage,
        diagnostic_available=available,
    )


def test_default_off_and_nonempty_results_emit_nothing():
    disabled = shadow.OCRLocalEmptyShadowObserver()
    enabled = shadow.OCRLocalEmptyShadowObserver(
        shadow.OCRLocalEmptyShadowConfig(enabled=True)
    )

    assert disabled.observe(_empty(), route="direct") is None
    assert enabled.observe(local_ocr.LocalOCRResult(status="ok"), route="direct") is None
    assert enabled.observe(local_ocr.LocalOCRResult(status="error"), route="direct") is None
    assert disabled.summary()["observations"] == 0
    assert enabled.summary()["observations"] == 0


@pytest.mark.parametrize("stage", shadow.STAGES)
def test_fixed_empty_stages_are_content_safe(stage):
    observer = shadow.OCRLocalEmptyShadowObserver(
        shadow.OCRLocalEmptyShadowConfig(enabled=True)
    )
    available = stage != "diagnostic_unavailable"

    event = observer.observe(_empty(stage, available), route="background")

    assert event is not None
    assert event.stat_fields() == {
        "route": "background",
        "stage": stage,
        "diagnostic_available": available,
        "production_result_unchanged": True,
    }
    assert "PRIVATE" not in repr(event)


def test_invalid_route_normalizes_and_inconsistent_stage_fails_closed():
    observer = shadow.OCRLocalEmptyShadowObserver(
        shadow.OCRLocalEmptyShadowConfig(enabled=True)
    )

    normalized = observer.observe(_empty(), route="PRIVATE_GROUP")
    inconsistent = observer.observe(
        _empty("detector_empty", available=False),
        route="direct",
    )

    assert normalized is not None and normalized.route == "unknown"
    assert inconsistent is not None
    assert inconsistent.stage == "diagnostic_unavailable"
    assert inconsistent.diagnostic_available is False
    summary = observer.summary()
    assert summary["observations"] == 2
    assert summary["errors"] == 1
    assert summary["routes"] == {"direct": 1, "background": 0, "unknown": 1}


def test_aggregate_summary_is_fixed_and_counts_availability():
    observer = shadow.OCRLocalEmptyShadowObserver(
        shadow.OCRLocalEmptyShadowConfig(enabled=True)
    )
    observer.observe(_empty("detector_empty", True), route="direct")
    observer.observe(
        _empty("diagnostic_unavailable", False),
        route="background",
    )
    observer.record_error()

    summary = observer.summary()

    assert summary == {
        "configured": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "production_result_unchanged": True,
        "process_local_aggregate": True,
        "persistent_runtime_stat": True,
        "observations": 2,
        "diagnostic_available": 1,
        "diagnostic_unavailable": 1,
        "errors": 1,
        "routes": {"direct": 1, "background": 1, "unknown": 0},
        "stages": {
            "below_confidence": 0,
            "detector_empty": 1,
            "diagnostic_unavailable": 1,
            "recognizer_empty": 0,
            "sanitizer_empty": 0,
        },
    }
    assert "PRIVATE" not in repr(summary)


def test_event_contract_rejects_inconsistent_or_nonfixed_values():
    with pytest.raises(ValueError, match="invalid route"):
        shadow.OCRLocalEmptyShadowEvent("private", "detector_empty", True)
    with pytest.raises(ValueError, match="invalid stage"):
        shadow.OCRLocalEmptyShadowEvent("direct", "private", True)
    with pytest.raises(ValueError, match="inconsistent"):
        shadow.OCRLocalEmptyShadowEvent(
            "direct", "diagnostic_unavailable", True
        )
