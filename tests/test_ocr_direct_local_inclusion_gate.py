import ast
from datetime import datetime, timedelta, timezone
import inspect
import json
import os

import pytest

from qq_hermes_bridge import ocr_direct_local_inclusion_gate as gate
from qq_hermes_bridge import runtime_stat_snapshot


def _line(ts, event):
    return json.dumps({"ts": ts, "event": event}, ensure_ascii=False) + "\n"


def _start(ts="2026-07-01T00:00:00+08:00"):
    return _line(ts, {"type": "runtime_stat", "stat": "bridge_start"})


def _event(
    stage,
    status,
    *,
    inclusion_source="none",
    control_captured=False,
    projected_captured=False,
    duration_ms=0,
    additional_wait_ms=0,
    error_stage="unknown",
):
    return {
        "type": "runtime_stat",
        "stat": gate.TARGET_STAT,
        "stage": stage,
        "status": status,
        "inclusion_source": inclusion_source,
        "control_captured": control_captured,
        "projected_captured": projected_captured,
        "duration_ms": duration_ms,
        "additional_wait_ms": additional_wait_ms,
        "error_stage": error_stage,
    }


def _candidate():
    return _event("candidate", "pending")


def _control_capture(duration_ms=300, source="local"):
    return _event(
        "prompt_outcome",
        "completed",
        inclusion_source=source,
        control_captured=True,
        projected_captured=True,
        duration_ms=duration_ms,
    )


def _timeout(duration_ms=1200):
    return _event("prompt_outcome", "timeout", duration_ms=duration_ms)


def _late(duration_ms, *, source="local", captured=True):
    return _event(
        "late_completion",
        "completed" if source in {"local", "semantic_cache"} else "empty",
        inclusion_source=source,
        projected_captured=captured,
        duration_ms=duration_ms,
        additional_wait_ms=max(0, duration_ms - gate.CONTROL_WAIT_MS),
    )


def _paired_lines(*, control=21, treatment_waits=(), misses=3, span_seconds=604800):
    total = control + len(treatment_waits) + misses
    first = datetime(2026, 7, 1, tzinfo=timezone(timedelta(hours=8)))
    lines = [_start(first.isoformat())]
    for index in range(total):
        ratio = 0.0 if total <= 1 else index / (total - 1)
        timestamp = (first + timedelta(seconds=span_seconds * ratio)).isoformat()
        lines.append(_line(timestamp, _candidate()))
        if index < control:
            lines.append(_line(timestamp, _control_capture()))
        else:
            lines.append(_line(timestamp, _timeout()))
            treatment_index = index - control
            if treatment_index < len(treatment_waits):
                duration = gate.CONTROL_WAIT_MS + treatment_waits[treatment_index]
                lines.append(_line(timestamp, _late(duration)))
            else:
                lines.append(
                    _line(
                        timestamp,
                        _event(
                            "late_completion",
                            "empty",
                            duration_ms=1800,
                            additional_wait_ms=600,
                        ),
                    )
                )
    return lines


def test_owner_has_no_runtime_provider_media_prompt_network_or_outbound_dependency():
    forbidden = {
        "runtime", "media", "media_fetch", "vision", "prompt_service",
        "onebot", "outbound", "subprocess", "socket", "requests", "httpx",
        "threading", "chat_archive", "context_store",
    }
    for owner in (gate, runtime_stat_snapshot):
        tree = ast.parse(inspect.getsource(owner))
        imported = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
            for alias in node.names
        }
        assert imported.isdisjoint(forbidden)


def test_control_adequate_keeps_1200_even_when_projection_captures_more():
    result = gate.evaluate_lines(
        _paired_lines(control=24, treatment_waits=(100, 150, 200), misses=3)
    )

    assert result["status"] == "control_adequate"
    assert result["passed"] is True
    assert result["treatment_authorized"] is False
    assert result["rates"] == {
        "control_capture": 0.8,
        "projected_capture": 0.9,
        "absolute_gain": 0.1,
    }
    assert result["production_wait_unchanged"] is True


def test_treatment_gate_passes_only_with_frozen_gain_wilson_and_waits():
    result = gate.evaluate_lines(
        _paired_lines(
            control=21,
            treatment_waits=(100, 150, 200, 250, 300, 400),
            misses=3,
        )
    )

    assert result["status"] == "treatment_gate_passed"
    assert result["passed"] is True
    assert result["treatment_authorized"] is True
    assert result["counts"]["candidates"] == 30
    assert result["counts"]["control_captures"] == 21
    assert result["counts"]["projected_captures"] == 27
    assert result["rates"] == {
        "control_capture": 0.7,
        "projected_capture": 0.9,
        "absolute_gain": 0.2,
    }
    assert result["additional_wait"] == {
        "count": 6,
        "total_ms": 1400,
        "max_ms": 400,
        "median_ms": 225.0,
        "p90_ms": 400.0,
    }
    assert result["wilson"]["lower_bound"] >= 0.65


@pytest.mark.parametrize(
    ("lines", "failed_gate", "status"),
    [
        (
            _paired_lines(control=21, treatment_waits=(100, 150, 200, 250), misses=5),
            "treatment_only_count",
            "gate_failed",
        ),
        (
            _paired_lines(
                control=21,
                treatment_waits=(251, 300, 350, 375, 400, 400),
                misses=3,
            ),
            "treatment_only_median_wait",
            "gate_failed",
        ),
        (
            _paired_lines(
                control=21,
                treatment_waits=(100, 150, 200, 250, 300, 400),
                misses=3,
                span_seconds=604799,
            ),
            "elapsed_span",
            "insufficient_evidence",
        ),
    ],
)
def test_frozen_treatment_and_maturity_gates_fail_independently(
    lines,
    failed_gate,
    status,
):
    result = gate.evaluate_lines(lines)

    assert result["status"] == status
    assert result["passed"] is False
    assert result["gates"][failed_gate] is False


def test_exact_1200_and_1600_boundaries_are_conservative_and_inclusive():
    timestamp = "2026-07-01T00:00:00+08:00"
    lines = [_start(timestamp)]
    for duration, captured in ((1200, False), (1600, True), (1601, False)):
        lines.extend((
            _line(timestamp, _candidate()),
            _line(timestamp, _timeout()),
            _line(timestamp, _late(duration, captured=captured)),
        ))
    result = gate.evaluate_lines(lines)

    assert result["counts"]["treatment_only_captures"] == 1
    assert result["additional_wait"]["max_ms"] == 400


def test_error_and_anonymous_pairing_fail_closed_across_restart_boundaries():
    timestamp = "2026-07-01T00:00:00+08:00"
    owner_error = gate.evaluate_lines([
        _start(timestamp),
        _line(timestamp, _candidate()),
        _line(
            timestamp,
            _event(
                "error",
                "error",
                inclusion_source="unknown",
                error_stage="outcome_owner",
            ),
        ),
    ])
    interrupted_prompt = gate.evaluate_lines([
        _start(timestamp),
        _line(timestamp, _candidate()),
        _start("2026-07-02T00:00:00+08:00"),
    ])
    interrupted_late = gate.evaluate_lines([
        _start(timestamp),
        _line(timestamp, _candidate()),
        _line(timestamp, _timeout()),
        _start("2026-07-02T00:00:00+08:00"),
    ])
    excess = gate.evaluate_lines([
        _start(timestamp),
        _line(timestamp, _control_capture()),
        _line(timestamp, _late(1400)),
    ])

    assert owner_error["counts"]["errors"] == 1
    assert owner_error["counts"]["pairing_loss"] == 0
    assert owner_error["status"] == "gate_failed"
    assert interrupted_prompt["counts"]["interrupted_prompt"] == 1
    assert interrupted_late["counts"]["interrupted_late"] == 1
    assert excess["counts"]["outcome_without_candidate"] == 1
    assert excess["counts"]["late_without_timeout"] == 1
    for result in (interrupted_prompt, interrupted_late, excess):
        assert result["gates"]["pairing_balanced"] is False


def test_malformed_target_and_unrelated_private_content_never_echo():
    sentinel = "PRIVATE CHAT OCR PROMPT URL 975688631"
    malformed = _late(1400)
    malformed["projected_captured"] = True
    malformed["inclusion_source"] = "none"
    result = gate.evaluate_lines([
        "{not json}\n",
        _line(
            "2026-07-01T00:00:00+08:00",
            {
                "type": "runtime_stat",
                "stat": "unrelated",
                "request_text": sentinel,
                "group_id": 975688631,
            },
        ),
        _line("PRIVATE_TIMESTAMP", malformed),
    ])

    rendered = repr(result)
    assert result["status"] == "invalid_evidence"
    assert result["counts"]["invalid_lines"] == 1
    assert result["counts"]["invalid_target_records"] == 1
    assert sentinel not in rendered
    assert "975688631" not in rendered
    assert "PRIVATE_TIMESTAMP" not in rendered


def test_file_cli_snapshot_safety_and_output_are_aggregate_only(tmp_path, capsys):
    target = tmp_path / "PRIVATE_DIRECT_LOCAL_GATE.jsonl"
    target.write_text(
        "".join(
            _paired_lines(
                control=21,
                treatment_waits=(100, 150, 200, 250, 300, 400),
                misses=3,
            )
        ),
        encoding="utf-8",
    )

    result = gate.evaluate_file(str(target))
    exit_code = gate.main([str(target)])
    output = capsys.readouterr().out

    assert result["status"] == "treatment_gate_passed"
    assert exit_code == 0
    assert json.loads(output)["treatment_authorized"] is True
    assert str(target) not in output
    assert "2026-07-01" not in output

    symlink = tmp_path / "linked.jsonl"
    symlink.symlink_to(target)
    hardlink = tmp_path / "hard.jsonl"
    os.link(target, hardlink)
    for value in (target, symlink, hardlink):
        with pytest.raises(
            gate.OCRDirectLocalInclusionGateError,
            match="gate_error:input_state",
        ):
            gate.evaluate_file(str(value))


def test_cli_errors_and_result_validation_are_fixed_and_content_free(capsys):
    sentinel = "/PRIVATE/SECRET/RUNTIME/STATS"
    assert gate.main([]) == 2
    assert gate.main([sentinel]) == 2
    output = capsys.readouterr().out
    assert sentinel not in output
    assert "gate_error:type" in output
    assert "gate_error:input_state" in output

    result = gate.evaluate_lines([])
    forged = dict(result)
    forged["input_path"] = sentinel
    with pytest.raises(
        gate.OCRDirectLocalInclusionGateError,
        match="gate_error:evaluation",
    ):
        gate.validate_result(forged)

