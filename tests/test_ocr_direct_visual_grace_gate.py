import ast
from datetime import datetime, timedelta, timezone
import inspect
import json
import os

import pytest

from qq_hermes_bridge import ocr_background_confidence_gate as background_gate
from qq_hermes_bridge import ocr_direct_visual_grace_gate as gate
from qq_hermes_bridge import runtime_stat_snapshot


def _line(ts, event):
    return json.dumps({"ts": ts, "event": event}, ensure_ascii=False) + "\n"


def _start(ts="2026-07-01T00:00:00+08:00"):
    return _line(ts, {"type": "runtime_stat", "stat": "bridge_start"})


def _candidate(
    *,
    request_class="visual",
    reason="visual_request",
    decision="keep_semantic",
):
    return {
        "type": "runtime_stat",
        "stat": gate.TARGET_STAT,
        "status": "candidate",
        "decision": decision,
        "reason": reason,
        "request_class": request_class,
        "local_char_bucket": "41-120",
        "local_line_bucket": "2-4",
        "local_confidence_bucket": "high",
        "semantic_status": "pending",
        "comparison": "pending",
        "description_present": False,
        "duration_ms": 0,
    }


def _completion(
    *,
    duration_ms=4000,
    semantic_status="ok",
    request_class="visual",
    reason="visual_request",
    decision="keep_semantic",
):
    value = _candidate(
        request_class=request_class,
        reason=reason,
        decision=decision,
    )
    value.update(
        status="completed",
        semantic_status=semantic_status,
        comparison=(
            "not_eligible"
            if decision == "keep_semantic"
            else "exact"
            if semantic_status == "ok"
            else "semantic_error"
        ),
        description_present=semantic_status == "ok",
        duration_ms=duration_ms,
    )
    return value


def _error():
    value = _candidate()
    value.update(
        status="error",
        semantic_status="error",
        comparison="semantic_error",
        description_present=False,
        duration_ms=0,
    )
    return value


def _paired_lines(
    *,
    total=30,
    capture_successes=27,
    semantic_successes=30,
    span_seconds=604800,
    captured_wait_ms=4000,
    uncaptured_wait_ms=7000,
):
    first = datetime(2026, 7, 1, tzinfo=timezone(timedelta(hours=8)))
    lines = [_start(first.isoformat())]
    for index in range(total):
        ratio = 0.0 if total <= 1 else index / (total - 1)
        current = first + timedelta(seconds=span_seconds * ratio)
        timestamp = current.isoformat()
        lines.append(_line(timestamp, _candidate()))
        semantic_ok = index < semantic_successes
        captured = index < capture_successes and semantic_ok
        duration = captured_wait_ms if captured else uncaptured_wait_ms
        lines.append(
            _line(
                timestamp,
                _completion(
                    duration_ms=duration,
                    semantic_status="ok" if semantic_ok else "error",
                ),
            )
        )
    return lines


def test_owner_has_no_runtime_provider_prompt_outbound_or_process_dependency():
    forbidden = {
        "runtime", "media", "media_fetch", "vision", "prompt_service",
        "onebot", "outbound", "subprocess", "socket", "requests", "httpx",
        "threading",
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


def test_exact_pass_gate_uses_frozen_six_second_projection():
    result = gate.evaluate_lines(_paired_lines())

    assert result["status"] == "passed"
    assert result["passed"] is True
    assert result["counts"]["eligible_visual_completions"] == 30
    assert result["counts"]["capture_successes"] == 27
    assert result["counts"]["semantic_successes"] == 30
    assert result["counts"]["projected_timeouts"] == 3
    assert result["rates"] == {
        "capture": 0.9,
        "semantic_success": 1.0,
    }
    assert result["projected_wait"]["median_ms"] == 4000.0
    assert result["span"]["seconds"] == 604800
    assert all(result["gates"].values())
    assert result["production_unchanged"] is True


def test_wilson_boundary_is_stricter_than_raw_capture_boundary():
    passing = gate.wilson_lower_bound(27, 30)
    failing = gate.wilson_lower_bound(24, 30)

    assert passing >= gate.MIN_CAPTURE_WILSON_LOWER_BOUND
    assert failing < gate.MIN_CAPTURE_WILSON_LOWER_BOUND
    assert 24 / 30 == gate.MIN_CAPTURE_RATE
    assert gate.wilson_lower_bound(0, 0) == 0.0
    with pytest.raises(gate.OCRDirectVisualGraceGateError, match="gate_error:type"):
        gate.wilson_lower_bound(True, 30)


@pytest.mark.parametrize(
    ("lines", "failed_gate", "expected_status"),
    [
        (
            _paired_lines(total=29, capture_successes=27, semantic_successes=29),
            "sample_count",
            "insufficient_evidence",
        ),
        (
            _paired_lines(span_seconds=604799),
            "elapsed_span",
            "insufficient_evidence",
        ),
        (
            _paired_lines(capture_successes=24),
            "capture_wilson",
            "gate_failed",
        ),
        (
            _paired_lines(capture_successes=23),
            "capture_rate",
            "gate_failed",
        ),
        (
            _paired_lines(capture_successes=28, semantic_successes=28),
            "semantic_success",
            "gate_failed",
        ),
        (
            _paired_lines(
                capture_successes=30,
                semantic_successes=30,
                captured_wait_ms=5500,
            ),
            "projected_median_wait",
            "gate_failed",
        ),
    ],
)
def test_each_quality_and_evidence_gate_fails_independently(
    lines,
    failed_gate,
    expected_status,
):
    result = gate.evaluate_lines(lines)

    assert result["passed"] is False
    assert result["status"] == expected_status
    assert result["gates"][failed_gate] is False


def test_exact_six_second_boundary_captures_and_next_millisecond_times_out():
    timestamp = "2026-07-01T00:00:00+08:00"
    result = gate.evaluate_lines(
        [
            _start(timestamp),
            _line(timestamp, _candidate()),
            _line(timestamp, _completion(duration_ms=6000)),
            _line(timestamp, _candidate()),
            _line(timestamp, _completion(duration_ms=6001)),
        ]
    )

    assert result["counts"]["within_grace_completions"] == 1
    assert result["counts"]["capture_successes"] == 1
    assert result["counts"]["projected_timeouts"] == 1
    assert result["projected_wait"]["total_ms"] == 12000
    assert result["projected_wait"]["max_ms"] == 6000
    assert result["projected_wait"]["median_ms"] == 6000.0


@pytest.mark.parametrize(
    ("request_class", "reason", "decision"),
    [
        ("text_only", "eligible", "eligible"),
        ("ambiguous", "ambiguous_request", "keep_semantic"),
        ("background", "eligible", "eligible"),
        ("visual", "semantic_cache", "keep_semantic"),
        ("visual", "multiple_images", "keep_semantic"),
    ],
)
def test_text_ambiguous_background_cache_and_multi_image_are_controls_only(
    request_class,
    reason,
    decision,
):
    timestamp = "2026-07-01T00:00:00+08:00"
    result = gate.evaluate_lines(
        [
            _start(timestamp),
            _line(
                timestamp,
                _candidate(
                    request_class=request_class,
                    reason=reason,
                    decision=decision,
                ),
            ),
            _line(
                timestamp,
                _completion(
                    request_class=request_class,
                    reason=reason,
                    decision=decision,
                ),
            ),
        ]
    )

    assert result["counts"]["eligible_visual_completions"] == 0
    assert result["counts"]["excluded_completions"] == 1
    assert result["projected_wait"]["count"] == 0


@pytest.mark.parametrize(
    "reason",
    [
        "visual_request",
        "not_local",
        "local_unusable",
        "local_too_short",
        "local_low_confidence",
    ],
)
def test_all_frozen_single_image_visual_reasons_are_eligible(reason):
    timestamp = "2026-07-01T00:00:00+08:00"
    result = gate.evaluate_lines(
        [
            _start(timestamp),
            _line(timestamp, _candidate(reason=reason)),
            _line(timestamp, _completion(reason=reason)),
        ]
    )

    assert result["counts"]["eligible_visual_completions"] == 1
    assert result["counts"]["capture_successes"] == 1


def test_impossible_policy_combinations_are_malformed_target_evidence():
    timestamp = "2026-07-01T00:00:00+08:00"
    visual_marked_eligible = _completion(
        request_class="visual",
        reason="eligible",
        decision="eligible",
    )
    eligible_with_not_eligible_comparison = _completion(
        request_class="text_only",
        reason="eligible",
        decision="eligible",
    )
    eligible_with_not_eligible_comparison["comparison"] = "not_eligible"

    result = gate.evaluate_lines(
        [
            _start(timestamp),
            _line(timestamp, visual_marked_eligible),
            _line(timestamp, eligible_with_not_eligible_comparison),
        ]
    )

    assert result["status"] == "invalid_evidence"
    assert result["counts"]["invalid_target_records"] == 2
    assert result["counts"]["eligible_visual_completions"] == 0


def test_error_and_pairing_fail_closed_across_restart_boundaries():
    timestamp = "2026-07-01T00:00:00+08:00"
    owner_error = gate.evaluate_lines(
        [_start(timestamp), _line(timestamp, _candidate()), _line(timestamp, _error())]
    )
    interrupted = gate.evaluate_lines(
        [
            _start(timestamp),
            _line(timestamp, _candidate()),
            _start("2026-07-02T00:00:00+08:00"),
        ]
    )
    excess = gate.evaluate_lines(
        [_start(timestamp), _line(timestamp, _completion())]
    )
    pending = gate.evaluate_lines(
        [_start(timestamp), _line(timestamp, _candidate())]
    )

    assert owner_error["counts"]["errors"] == 1
    assert owner_error["counts"]["pairing_loss"] == 0
    assert owner_error["gates"]["observer_errors_zero"] is False
    assert interrupted["counts"]["interrupted_candidates"] == 1
    assert excess["counts"]["completion_without_candidate"] == 1
    assert pending["counts"]["pending_candidates"] == 1
    for result in (interrupted, excess, pending):
        assert result["gates"]["pairing_balanced"] is False


def test_malformed_target_and_unrelated_hostile_content_never_echo():
    sentinel = "PRIVATE CHAT OCR PROVIDER PROMPT URL 975688631"
    malformed = _completion()
    malformed["duration_ms"] = "PRIVATE_DURATION"
    unrelated = _line(
        "2026-07-01T00:00:00+08:00",
        {
            "type": "runtime_stat",
            "stat": "unrelated",
            "request_text": sentinel,
            "semantic_text": sentinel,
            "group_id": 975688631,
        },
    )
    result = gate.evaluate_lines(
        [
            "{not json}\n",
            json.dumps({"event": "bad", "private": sentinel}) + "\n",
            unrelated,
            _line("PRIVATE_TIMESTAMP", malformed),
        ]
    )

    rendered = repr(result)
    assert result["status"] == "invalid_evidence"
    assert result["counts"]["invalid_lines"] == 2
    assert result["counts"]["invalid_target_records"] == 1
    assert sentinel not in rendered
    assert "975688631" not in rendered
    assert "PRIVATE_TIMESTAMP" not in rendered


def test_file_cli_and_phase17_reader_regression_are_aggregate_only(tmp_path, capsys):
    visual = tmp_path / "PRIVATE_VISUAL_GATE_PATH.jsonl"
    visual.write_text("".join(_paired_lines()), encoding="utf-8")
    background = tmp_path / "PRIVATE_BACKGROUND_GATE_PATH.jsonl"
    background.write_text("", encoding="utf-8")

    result = gate.evaluate_file(str(visual))
    exit_code = gate.main([str(visual)])
    output = capsys.readouterr().out
    background_result = background_gate.evaluate_file(str(background))

    assert result["passed"] is True
    assert exit_code == 0
    assert json.loads(output)["passed"] is True
    assert str(visual) not in output
    assert "2026-07-01" not in output
    assert background_result["status"] == "insufficient_evidence"
    assert background_result["counts"]["lines_seen"] == 0


def test_shared_file_reader_rejects_links_partial_utf8_and_oversized_lines(tmp_path):
    valid = tmp_path / "valid.jsonl"
    valid.write_text(_start(), encoding="utf-8")
    assert gate.evaluate_file(str(valid))["counts"]["bridge_starts"] == 1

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
        with pytest.raises(
            gate.OCRDirectVisualGraceGateError,
            match="gate_error:input_state",
        ):
            gate.evaluate_file(str(target))
    with pytest.raises(gate.OCRDirectVisualGraceGateError, match="gate_error:read"):
        gate.evaluate_file(str(partial))
    invalid_result = gate.evaluate_file(str(invalid_utf8))
    assert invalid_result["status"] == "invalid_evidence"
    with pytest.raises(
        gate.OCRDirectVisualGraceGateError,
        match="gate_error:input_size",
    ):
        gate.evaluate_file(str(too_long))


def test_cli_errors_and_result_validation_are_fixed_and_content_free(capsys):
    sentinel = "/PRIVATE/SECRET/RUNTIME/STATS"
    assert gate.main([]) == 2
    assert gate.main([sentinel, "extra"]) == 2
    assert gate.main([sentinel]) == 2
    output = capsys.readouterr().out
    assert sentinel not in output
    assert "gate_error:type" in output
    assert "gate_error:input_state" in output

    result = gate.evaluate_lines([])
    forged_key = dict(result)
    forged_key["input_path"] = sentinel
    forged_count = dict(result)
    forged_count["counts"] = dict(result["counts"])
    forged_count["counts"]["capture_successes"] = 1
    for forged in (forged_key, forged_count):
        with pytest.raises(
            gate.OCRDirectVisualGraceGateError,
            match="gate_error:evaluation",
        ):
            gate.validate_result(forged)
