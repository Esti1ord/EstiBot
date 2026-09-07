"""Synthetic records only; never reads retained runtime evidence."""
import copy
import json

import pytest

from qq_hermes_bridge import ocr_local_empty_gate as legacy
from qq_hermes_bridge import ocr_local_empty_native_gate as native
from qq_hermes_bridge.ocr_local_empty_shadow import NATIVE_COHORT_STAT
from test_ocr_local_empty_gate import _dominant_lines, _line


def native_lines(**kwargs):
    for line in _dominant_lines(**kwargs):
        value = json.loads(line)
        value["event"]["stat"] = NATIVE_COHORT_STAT
        yield json.dumps(value) + "\n"


def test_cohorts_do_not_borrow_historical_samples_or_errors():
    old = _dominant_lines()
    old.append(_line("2026-09-08T00:00:00+08:00",
                     stage="diagnostic_unavailable", available=False))
    new = list(native_lines())
    mixed = old + new
    before = copy.deepcopy(mixed)
    old_result = legacy.evaluate_lines(mixed)
    new_result = native.evaluate_lines(mixed)
    assert old_result["counts"]["background"] == 31
    assert old_result["counts"]["observer_errors"] == 1
    assert old_result["passed"] is False
    assert new_result["gate"]["counts"]["background"] == 30
    assert new_result["gate"]["counts"]["observer_errors"] == 0
    assert new_result["gate"]["passed"] is True
    assert new_result["legacy_evidence_reused"] is False
    assert mixed == before
    assert native.evaluate_lines(old)["gate"]["counts"]["observations"] == 0
    assert legacy.evaluate_lines(new)["counts"]["observations"] == 0


@pytest.mark.parametrize("kwargs", (
    {}, {"total": 29, "dominant": 29}, {"span_seconds": 604799},
    {"dominant": 20}, {"stage": "recognizer_empty"},
    {"stage": "below_confidence"}, {"stage": "sanitizer_empty"},
))
def test_fixed_formulas_and_all_gate_results_match_legacy(kwargs):
    assert native.evaluate_lines(native_lines(**kwargs))["gate"] == (
        legacy.evaluate_lines(_dominant_lines(**kwargs))
    )


@pytest.mark.parametrize("kind", ("unavailable", "invalid", "direct", "bad_line"))
def test_new_cohort_errors_and_direct_samples_cannot_pass(kind):
    line = json.loads(next(native_lines()))
    if kind == "unavailable":
        line["event"].update(stage="diagnostic_unavailable", diagnostic_available=False)
    elif kind == "invalid":
        line["event"]["stage"] = "PRIVATE_INVALID_STAGE"
    elif kind == "direct":
        line["event"]["route"] = "direct"
    rows = [json.dumps(line)] if kind != "bad_line" else ["PRIVATE_INVALID_JSON"]
    result = native.evaluate_lines(rows)["gate"]
    assert result["passed"] is False
    assert result["next_experiment"] == "none"
    if kind == "unavailable":
        assert result["counts"]["observer_errors"] == 1
    if kind == "direct":
        assert result["counts"]["background"] == 0
    assert "PRIVATE" not in repr(result)


@pytest.mark.parametrize("field", (
    "schema", "source_stat", "repair_commit", "legacy_evidence_reused", "gate",
))
def test_result_binding_and_nested_validation_are_strict(field):
    result = native.evaluate_lines([])
    result[field] = True if field == "legacy_evidence_reused" else "PRIVATE"
    with pytest.raises(legacy.OCRLocalEmptyGateError):
        native.validate_result(result)


def test_shared_target_helper_rejects_unregistered_cohorts():
    for target in ("renamed_after_failure", True, None):
        with pytest.raises(legacy.OCRLocalEmptyGateError):
            legacy._evaluate_target_lines([], target_stat=target)


def test_readonly_cli_snapshot_binding_and_fixed_exit_codes(tmp_path, capsys):
    source = tmp_path / "PRIVATE_INPUT.jsonl"
    source.write_text("".join(native_lines()), encoding="utf-8")
    before = source.read_bytes()
    assert native.main([str(source)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["schema"] == "ocr-local-empty-native-cohort-v1"
    assert result["repair_commit"] == "f060077af52e2a9cce1c39e018f8392781cd0390"
    assert result["source_stat"] == "ocr_local_empty_native_shadow"
    assert "PRIVATE" not in repr(result)
    assert "2026-09" not in repr(result)
    assert source.read_bytes() == before
    source.write_text("", encoding="utf-8")
    assert native.main([str(source)]) == 1
    capsys.readouterr()
    assert native.main([]) == 2
    assert "empty_gate_error:type" in capsys.readouterr().out
    assert native.main([str(source), "--since=PRIVATE"]) == 2
    assert "PRIVATE" not in capsys.readouterr().out
    alias = tmp_path / "alias"
    alias.symlink_to(source)
    assert native.main([str(alias)]) == 2
    assert "empty_gate_error:input_state" in capsys.readouterr().out
