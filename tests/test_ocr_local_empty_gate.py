import ast
from datetime import datetime, timedelta, timezone
import inspect
import json
import os

import pytest

from qq_hermes_bridge import ocr_local_empty_gate as gate


def _line(
    ts,
    *,
    route="background",
    stage="detector_empty",
    available=True,
    uptime_s=None,
):
    event = {
        "type": "runtime_stat",
        "stat": gate.TARGET_STAT,
        "route": route,
        "stage": stage,
        "diagnostic_available": available,
        "production_result_unchanged": True,
    }
    if uptime_s is not None:
        event["uptime_s"] = uptime_s
    return json.dumps({
        "ts": ts,
        "event": event,
    }, ensure_ascii=False) + "\n"


def _dominant_lines(
    *,
    total=30,
    dominant=30,
    stage="detector_empty",
    span_seconds=604800,
):
    first = datetime(2026, 9, 1, tzinfo=timezone(timedelta(hours=8)))
    alternatives = [item for item in gate.ACTIONABLE_STAGES if item != stage]
    lines = []
    for index in range(total):
        ratio = 0.0 if total <= 1 else index / (total - 1)
        current = first + timedelta(seconds=span_seconds * ratio)
        current_stage = stage if index < dominant else alternatives[index % len(alternatives)]
        lines.append(_line(current.isoformat(), stage=current_stage))
    return lines


def test_owner_has_no_runtime_provider_prompt_outbound_or_process_dependency():
    tree = ast.parse(inspect.getsource(gate))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    forbidden = {
        "runtime", "media", "media_fetch", "vision", "prompt_service",
        "onebot", "outbound", "subprocess", "socket", "requests", "httpx",
        "threading",
    }
    assert imported.isdisjoint(forbidden)


def test_wilson_boundary_is_fixed():
    assert gate.wilson_lower_bound(21, 30) == pytest.approx(
        0.521242125413, abs=1e-12
    )
    assert gate.wilson_lower_bound(20, 30) == pytest.approx(
        0.487800516445, abs=1e-12
    )
    assert gate.wilson_lower_bound(0, 0) == 0.0
    with pytest.raises(gate.OCRLocalEmptyGateError, match="empty_gate_error:type"):
        gate.wilson_lower_bound(True, 30)


@pytest.mark.parametrize(
    ("stage", "next_experiment"),
    tuple(gate.NEXT_EXPERIMENTS.items()),
)
def test_each_dominant_stage_selects_only_matching_offline_experiment(
    stage,
    next_experiment,
):
    result = gate.evaluate_lines(_dominant_lines(stage=stage))

    assert result["status"] == "passed"
    assert result["passed"] is True
    assert result["next_experiment"] == next_experiment
    assert result["dominance"] == {
        "stage": stage,
        "count": 30,
        "total": 30,
        "rate": 1.0,
    }
    assert result["span"]["seconds"] == 604800
    assert all(result["gates"].values())


@pytest.mark.parametrize(
    ("lines", "failed_gate", "status"),
    (
        (_dominant_lines(total=29, dominant=29), "sample_count", "insufficient_evidence"),
        (_dominant_lines(span_seconds=604799), "elapsed_span", "insufficient_evidence"),
        (_dominant_lines(dominant=20), "dominant_rate", "gate_failed"),
    ),
)
def test_sample_span_and_dominance_fail_independently(lines, failed_gate, status):
    result = gate.evaluate_lines(lines)

    assert result["passed"] is False
    assert result["status"] == status
    assert result["next_experiment"] == "none"
    assert result["gates"][failed_gate] is False


def test_direct_samples_are_reported_but_do_not_satisfy_background_gate():
    timestamp = "2026-09-01T00:00:00+08:00"
    result = gate.evaluate_lines([
        _line(timestamp, route="direct")
        for _ in range(40)
    ])

    assert result["counts"]["direct"] == 40
    assert result["counts"]["background"] == 0
    assert result["gates"]["sample_count"] is False
    assert result["next_experiment"] == "none"


def test_runtime_added_uptime_is_accepted_but_invalid_uptime_fails_closed():
    timestamp = "2026-09-01 00:00:00"
    valid = gate.evaluate_lines([
        _line(timestamp, uptime_s=index)
        for index in range(30)
    ])
    invalid = gate.evaluate_lines([
        _line(timestamp, uptime_s=-1)
    ])

    assert valid["counts"]["background"] == 30
    assert valid["counts"]["invalid_target_records"] == 0
    assert invalid["status"] == "invalid_evidence"
    assert invalid["counts"]["invalid_target_records"] == 1


def test_unavailable_and_invalid_evidence_fail_closed_without_echo():
    timestamp = "2026-09-01T00:00:00+08:00"
    unavailable = _line(
        timestamp,
        stage="diagnostic_unavailable",
        available=False,
    )
    malformed = json.dumps({
        "ts": timestamp,
        "event": {
            "type": "runtime_stat",
            "stat": gate.TARGET_STAT,
            "route": "background",
            "stage": "PRIVATE_STAGE",
            "diagnostic_available": True,
            "production_result_unchanged": True,
        },
    }) + "\n"

    unavailable_result = gate.evaluate_lines([unavailable])
    invalid_result = gate.evaluate_lines([malformed])

    assert unavailable_result["status"] == "gate_failed"
    assert unavailable_result["counts"]["observer_errors"] == 1
    assert unavailable_result["gates"]["observer_errors_zero"] is False
    assert invalid_result["status"] == "invalid_evidence"
    assert invalid_result["counts"]["invalid_target_records"] == 1
    assert "PRIVATE_STAGE" not in repr(invalid_result)


def test_tied_background_stages_select_none():
    first = datetime(2026, 9, 1, tzinfo=timezone.utc)
    lines = []
    for index in range(30):
        current = first + timedelta(seconds=604800 * index / 29)
        stage = "detector_empty" if index % 2 == 0 else "below_confidence"
        lines.append(_line(current.isoformat(), stage=stage))

    result = gate.evaluate_lines(lines)

    assert result["dominance"]["stage"] == "none"
    assert result["dominance"]["count"] == 0
    assert result["gates"]["dominant_rate"] is False
    assert result["next_experiment"] == "none"


def test_result_validation_rejects_forged_counts_gates_and_private_fields():
    result = gate.evaluate_lines(_dominant_lines())
    for kind in ("count", "gate", "private"):
        forged = json.loads(json.dumps(result))
        if kind == "count":
            forged["counts"]["background"] -= 1
        elif kind == "gate":
            forged["gates"]["dominant_rate"] = False
        else:
            forged["input_path"] = "/private"
        with pytest.raises(
            gate.OCRLocalEmptyGateError,
            match="empty_gate_error:evaluation",
        ):
            gate.validate_result(forged)


def test_file_reader_and_cli_are_aggregate_only(tmp_path, capsys):
    source = tmp_path / "PRIVATE_RUNTIME_STATS.jsonl"
    source.write_text("".join(_dominant_lines()), encoding="utf-8")

    result = gate.evaluate_file(str(source))
    exit_code = gate.main([str(source)])
    output = capsys.readouterr().out

    assert result["passed"] is True
    assert exit_code == 0
    assert json.loads(output)["passed"] is True
    assert str(source) not in output
    assert "2026-09" not in output


def test_reader_rejects_symlink_hardlink_partial_and_long_line(tmp_path):
    valid = tmp_path / "valid.jsonl"
    valid.write_text(_dominant_lines()[0], encoding="utf-8")
    symlink = tmp_path / "symlink.jsonl"
    symlink.symlink_to(valid)
    hardlink = tmp_path / "hardlink.jsonl"
    os.link(valid, hardlink)
    partial = tmp_path / "partial.jsonl"
    partial.write_bytes(b"{}")
    too_long = tmp_path / "long.jsonl"
    too_long.write_bytes(b"x" * (gate.MAX_LINE_BYTES + 1) + b"\n")

    for target in (valid, symlink, hardlink):
        with pytest.raises(
            gate.OCRLocalEmptyGateError,
            match="empty_gate_error:input_state",
        ):
            gate.evaluate_file(str(target))
    with pytest.raises(
        gate.OCRLocalEmptyGateError,
        match="empty_gate_error:read",
    ):
        gate.evaluate_file(str(partial))
    with pytest.raises(
        gate.OCRLocalEmptyGateError,
        match="empty_gate_error:input_size",
    ):
        gate.evaluate_file(str(too_long))


def test_cli_argument_and_evaluation_errors_use_fixed_json(monkeypatch, capsys):
    assert gate.main([]) == 2
    assert json.loads(capsys.readouterr().out)["error"] == "empty_gate_error:type"

    monkeypatch.setattr(
        gate,
        "evaluate_file",
        lambda _path: (_ for _ in ()).throw(
            gate.OCRLocalEmptyGateError("empty_gate_error:read")
        ),
    )
    assert gate.main(["PRIVATE_PATH"]) == 2
    output = capsys.readouterr().out
    assert json.loads(output)["error"] == "empty_gate_error:read"
    assert "PRIVATE_PATH" not in output
