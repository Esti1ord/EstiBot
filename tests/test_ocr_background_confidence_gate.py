import ast
from datetime import datetime, timedelta, timezone
import inspect
import json
import os

import pytest

from qq_hermes_bridge import ocr_background_confidence_gate as gate


def _line(ts, event):
    return json.dumps({"ts": ts, "event": event}, ensure_ascii=False) + "\n"


def _start(ts="2026-07-01T00:00:00+08:00"):
    return _line(ts, {"type": "runtime_stat", "stat": "bridge_start"})


def _candidate(pair="treatment_only"):
    reasons = {
        "treatment_only": ("local_low_confidence", "eligible", "medium"),
        "both_eligible": ("eligible", "eligible", "high"),
        "both_keep": ("local_low_confidence", "local_low_confidence", "low"),
        "control_only": ("eligible", "local_low_confidence", "medium"),
    }
    control, treatment, confidence = reasons[pair]
    return {
        "type": "runtime_stat",
        "stat": gate.TARGET_STAT,
        "status": "candidate",
        "eligibility_pair": pair,
        "control_reason": control,
        "treatment_reason": treatment,
        "local_char_bucket": "41-120",
        "local_line_bucket": "5-16",
        "local_confidence_bucket": confidence,
        "semantic_status": "pending",
        "comparison": "pending",
        "description_present": False,
        "duration_ms": 0,
    }


def _completion(pair="treatment_only", comparison="exact", semantic_status="ok"):
    value = _candidate(pair)
    value.update(
        status="completed",
        semantic_status=semantic_status,
        comparison=comparison,
        description_present=True,
        duration_ms=4200,
    )
    return value


def _error(stage="candidate_owner", pair="unknown"):
    return {
        "type": "runtime_stat",
        "stat": gate.TARGET_STAT,
        "status": "error",
        "eligibility_pair": pair,
        "control_reason": "unknown",
        "treatment_reason": "unknown",
        "local_char_bucket": "unknown",
        "local_line_bucket": "unknown",
        "local_confidence_bucket": "unknown",
        "semantic_status": "error",
        "comparison": "semantic_error",
        "description_present": False,
        "duration_ms": 0,
        "error_stage": stage,
    }


def _paired_lines(*, total=100, agreement_successes=100, span_seconds=604800):
    first = datetime(2026, 7, 1, tzinfo=timezone(timedelta(hours=8)))
    lines = [_start(first.isoformat())]
    for index in range(total):
        ratio = 0.0 if total <= 1 else index / (total - 1)
        current = first + timedelta(seconds=span_seconds * ratio)
        timestamp = current.isoformat()
        lines.append(_line(timestamp, _candidate()))
        comparison = "exact" if index < agreement_successes else "low"
        lines.append(_line(timestamp, _completion(comparison=comparison)))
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


def test_wilson_exact_frozen_boundary():
    assert gate.wilson_lower_bound(100, 100) == pytest.approx(0.963006501793, abs=1e-12)
    assert gate.wilson_lower_bound(100, 100) >= gate.MIN_WILSON_LOWER_BOUND
    assert gate.wilson_lower_bound(99, 100) == pytest.approx(0.945513803821, abs=1e-12)
    assert gate.wilson_lower_bound(99, 100) < gate.MIN_WILSON_LOWER_BOUND
    assert gate.wilson_lower_bound(0, 0) == 0.0
    assert gate.wilson_lower_bound(2, 1) == 0.0
    with pytest.raises(gate.OCRBackgroundConfidenceGateError, match="gate_error:type"):
        gate.wilson_lower_bound(True, 100)


def test_exact_100_success_seven_day_gate_passes():
    result = gate.evaluate_lines(_paired_lines())

    assert result["status"] == "passed"
    assert result["passed"] is True
    assert result["counts"]["treatment_only_semantic_successes"] == 100
    assert result["counts"]["agreement_successes"] == 100
    assert result["span"]["seconds"] == 604800
    assert result["wilson"]["lower_bound"] == pytest.approx(0.963006501793)
    assert all(result["gates"].values())
    assert result["production_unchanged"] is True


@pytest.mark.parametrize(
    ("lines", "failed_gate", "expected_status"),
    [
        (_paired_lines(total=99, agreement_successes=99), "sample_count", "insufficient_evidence"),
        (_paired_lines(span_seconds=604799), "elapsed_span", "insufficient_evidence"),
        (_paired_lines(agreement_successes=99), "wilson_agreement", "gate_failed"),
    ],
)
def test_sample_span_and_wilson_fail_independently(lines, failed_gate, expected_status):
    result = gate.evaluate_lines(lines)

    assert result["passed"] is False
    assert result["status"] == expected_status
    assert result["gates"][failed_gate] is False


def test_control_only_candidate_blocks_gate_without_content():
    lines = _paired_lines()
    timestamp = "2026-07-08T00:00:01+08:00"
    lines.extend(
        [
            _line(timestamp, _candidate("control_only")),
            _line(timestamp, _completion("control_only", comparison="low")),
        ]
    )

    result = gate.evaluate_lines(lines)

    assert result["status"] == "gate_failed"
    assert result["counts"]["control_only_candidates"] == 1
    assert result["gates"]["control_only_zero"] is False


def test_persistent_owner_error_blocks_gate_and_completion_error_consumes_pending():
    timestamp = "2026-07-01T00:00:00+08:00"
    candidate_owner = gate.evaluate_lines(
        [_start(timestamp), _line(timestamp, _error("candidate_owner"))]
    )
    completion_owner = gate.evaluate_lines(
        [
            _start(timestamp),
            _line(timestamp, _candidate()),
            _line(timestamp, _error("completion_owner", pair="treatment_only")),
        ]
    )

    assert candidate_owner["counts"]["errors"] == 1
    assert candidate_owner["gates"]["observer_errors_zero"] is False
    assert completion_owner["counts"]["errors"] == 1
    assert completion_owner["counts"]["pairing_loss"] == 0
    assert completion_owner["gates"]["observer_errors_zero"] is False


def test_pairing_detects_completion_excess_restart_interruption_and_final_pending():
    timestamp = "2026-07-01T00:00:00+08:00"
    excess = gate.evaluate_lines([_start(timestamp), _line(timestamp, _completion())])
    interrupted = gate.evaluate_lines(
        [_start(timestamp), _line(timestamp, _candidate()), _start("2026-07-02T00:00:00+08:00")]
    )
    pending = gate.evaluate_lines([_start(timestamp), _line(timestamp, _candidate())])

    assert excess["counts"]["completion_without_candidate"] == 1
    assert interrupted["counts"]["interrupted_candidates"] == 1
    assert pending["counts"]["pending_candidates"] == 1
    assert excess["gates"]["pairing_balanced"] is False
    assert interrupted["gates"]["pairing_balanced"] is False
    assert pending["gates"]["pairing_balanced"] is False


def test_malformed_lines_and_target_records_fail_closed_without_echo():
    sentinel = "PRIVATE_PATH_TOKEN_SENTINEL"
    malformed_target = _candidate()
    malformed_target["local_char_bucket"] = sentinel
    result = gate.evaluate_lines(
        [
            "{not json}\n",
            json.dumps({"event": "bad", "private": sentinel}) + "\n",
            _line("PRIVATE_TIMESTAMP_SENTINEL", malformed_target),
        ]
    )

    rendered = repr(result)
    assert result["status"] == "invalid_evidence"
    assert result["counts"]["invalid_lines"] == 2
    assert result["counts"]["invalid_target_records"] == 1
    assert result["gates"]["evidence_valid"] is False
    assert sentinel not in rendered
    assert "PRIVATE_TIMESTAMP" not in rendered


def test_unrelated_stats_and_hostile_content_are_ignored():
    sentinel = "PRIVATE CHAT OCR SEMANTIC PROVIDER URL"
    unrelated = _line(
        "2026-07-01T00:00:00+08:00",
        {
            "type": "runtime_stat",
            "stat": "unrelated_stat",
            "local_text": sentinel,
            "semantic_text": sentinel,
            "provider": sentinel,
            "group_id": 123,
        },
    )
    result = gate.evaluate_lines([unrelated])

    assert result["status"] == "insufficient_evidence"
    assert result["counts"]["phase16_records"] == 0
    assert sentinel not in repr(result)
    assert "123" not in repr(result)


def test_file_reader_accepts_regular_single_link_and_cli_is_aggregate_only(tmp_path, capsys):
    source = tmp_path / "PRIVATE_RUNTIME_STATS_PATH.jsonl"
    source.write_text("".join(_paired_lines()), encoding="utf-8")

    result = gate.evaluate_file(str(source))
    exit_code = gate.main([str(source)])
    output = capsys.readouterr().out

    assert result["passed"] is True
    assert exit_code == 0
    assert json.loads(output)["passed"] is True
    assert str(source) not in output
    assert "2026-07-01" not in output
    assert "2026-07-08" not in output


def test_file_reader_rejects_symlink_hardlink_partial_invalid_utf8_and_long_line(tmp_path):
    valid = tmp_path / "valid.jsonl"
    valid.write_text(_start(), encoding="utf-8")
    symlink = tmp_path / "symlink.jsonl"
    symlink.symlink_to(valid)
    hardlink = tmp_path / "hardlink.jsonl"
    os.link(valid, hardlink)
    partial = tmp_path / "partial.jsonl"
    partial.write_bytes(b"{}")
    invalid_utf8 = tmp_path / "invalid.jsonl"
    invalid_utf8.write_bytes(b"\xff\n")
    too_long = tmp_path / "long.jsonl"
    too_long.write_bytes(b"x" * (gate.MAX_LINE_BYTES + 1) + b"\n")
    real_parent = tmp_path / "real-parent"
    real_parent.mkdir()
    nested = real_parent / "nested.jsonl"
    nested.write_text(_start(), encoding="utf-8")
    linked_parent = tmp_path / "linked-parent"
    linked_parent.symlink_to(real_parent, target_is_directory=True)

    for target in (valid, hardlink, symlink, linked_parent / "nested.jsonl"):
        with pytest.raises(gate.OCRBackgroundConfidenceGateError, match="gate_error:input_state"):
            gate.evaluate_file(str(target))
    with pytest.raises(gate.OCRBackgroundConfidenceGateError, match="gate_error:read"):
        gate.evaluate_file(str(partial))
    invalid_result = gate.evaluate_file(str(invalid_utf8))
    assert invalid_result["status"] == "invalid_evidence"
    with pytest.raises(gate.OCRBackgroundConfidenceGateError, match="gate_error:input_size"):
        gate.evaluate_file(str(too_long))


def test_cli_errors_are_fixed_and_never_echo_arguments(capsys):
    sentinel = "/PRIVATE/SECRET/RUNTIME/STATS"

    assert gate.main([]) == 2
    assert gate.main([sentinel, "extra"]) == 2
    assert gate.main([sentinel]) == 2
    output = capsys.readouterr().out

    assert sentinel not in output
    assert "gate_error:type" in output
    assert "gate_error:input_state" in output


def test_result_validator_rejects_synchronized_content_and_count_injection():
    result = gate.evaluate_lines([])
    content_forged = dict(result)
    content_forged["input_path"] = "/private/path"
    count_forged = dict(result)
    count_forged["counts"] = dict(result["counts"])
    count_forged["counts"]["agreement_successes"] = 1

    for forged in (content_forged, count_forged):
        with pytest.raises(
            gate.OCRBackgroundConfidenceGateError,
            match="gate_error:evaluation",
        ):
            gate.validate_result(forged)
