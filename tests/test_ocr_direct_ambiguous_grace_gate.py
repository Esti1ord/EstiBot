import ast
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import inspect
import json
import os

import pytest

from qq_hermes_bridge import ocr_direct_ambiguous_grace_gate as gate
from qq_hermes_bridge import ocr_direct_visual_grace_gate as visual_gate
from qq_hermes_bridge import runtime_stat_snapshot


def _line(ts, event):
    return json.dumps({"ts": ts, "event": event}, ensure_ascii=False) + "\n"


def _start(ts="2026-07-01T00:00:00+08:00"):
    return _line(ts, {"type": "runtime_stat", "stat": "bridge_start"})


def _candidate(
    *,
    request_class="ambiguous",
    reason="not_local",
    decision="keep_semantic",
):
    return {
        "type": "runtime_stat",
        "stat": gate.TARGET_STAT,
        "status": "candidate",
        "decision": decision,
        "reason": reason,
        "request_class": request_class,
        "local_char_bucket": "0",
        "local_line_bucket": "0",
        "local_confidence_bucket": "none",
        "semantic_status": "pending",
        "comparison": "pending",
        "description_present": False,
        "duration_ms": 0,
    }


def _completion(
    *,
    duration_ms=4000,
    semantic_status="ok",
    request_class="ambiguous",
    reason="not_local",
    decision="keep_semantic",
):
    result = _candidate(
        request_class=request_class,
        reason=reason,
        decision=decision,
    )
    result.update(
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
    return result


def _error():
    result = _candidate()
    result.update(
        status="error",
        semantic_status="error",
        comparison="semantic_error",
        description_present=False,
        duration_ms=0,
    )
    return result


def _paired_lines(
    *,
    total=30,
    capture_successes=27,
    semantic_successes=30,
    span_seconds=604800,
    captured_wait_ms=4000,
    uncaptured_wait_ms=7000,
    request_class="ambiguous",
    reason="not_local",
):
    first = datetime(2026, 7, 1, tzinfo=timezone(timedelta(hours=8)))
    lines = [_start(first.isoformat())]
    for index in range(total):
        ratio = 0.0 if total <= 1 else index / (total - 1)
        timestamp = (first + timedelta(seconds=span_seconds * ratio)).isoformat()
        lines.append(
            _line(
                timestamp,
                _candidate(request_class=request_class, reason=reason),
            )
        )
        semantic_ok = index < semantic_successes
        captured = index < capture_successes and semantic_ok
        lines.append(
            _line(
                timestamp,
                _completion(
                    duration_ms=(captured_wait_ms if captured else uncaptured_wait_ms),
                    semantic_status="ok" if semantic_ok else "error",
                    request_class=request_class,
                    reason=reason,
                ),
            )
        )
    return lines


def _canonical(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def test_evaluator_reuses_phase18_owner_and_has_no_runtime_or_external_dependency():
    forbidden = {
        "runtime",
        "media",
        "media_fetch",
        "vision",
        "prompt_service",
        "onebot",
        "outbound",
        "subprocess",
        "socket",
        "requests",
        "httpx",
        "threading",
    }
    tree = ast.parse(inspect.getsource(gate))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert imported.isdisjoint(forbidden)
    assert gate.GRACE_MS == visual_gate.GRACE_MS == 6000
    assert gate.MIN_ELIGIBLE_COMPLETIONS == visual_gate.MIN_ELIGIBLE_COMPLETIONS
    assert gate.MIN_SPAN_SECONDS == visual_gate.MIN_SPAN_SECONDS


def test_phase18_default_api_and_canonical_bytes_remain_exact():
    timestamp = "2026-07-01T00:00:00+08:00"
    lines = [
        _start(timestamp),
        _line(
            timestamp,
            _candidate(
                request_class="visual",
                reason="visual_request",
            ),
        ),
        _line(
            timestamp,
            _completion(
                request_class="visual",
                reason="visual_request",
            ),
        ),
    ]

    result = visual_gate.evaluate_lines(lines)

    assert sha256(_canonical(result)).hexdigest() == (
        "70101a2f28d6c5ebd4dcc4e234bdcbdc610db78c4d58117972e718a7871cc8cf"
    )
    assert visual_gate._Accumulator()._eligible_completion is (
        visual_gate._eligible_visual_completion
    )
    with pytest.raises(TypeError, match="eligibility predicate required"):
        visual_gate._Accumulator(eligibility=True)


def test_exact_ambiguous_treatment_pass_gate_is_independent_of_visual_reference():
    result = gate.evaluate_lines(_paired_lines())

    assert result["status"] == "passed"
    assert result["treatment_authorized"] is True
    assert result["counts"]["ambiguous_treatment_completions"] == 30
    assert result["counts"]["visual_reference_completions"] == 0
    treatment = result["arms"]["ambiguous_treatment"]
    assert treatment["counts"]["capture_successes"] == 27
    assert treatment["counts"]["semantic_successes"] == 30
    assert treatment["rates"] == {"capture": 0.9, "semantic_success": 1.0}
    assert treatment["span"]["seconds"] == 604800
    assert result["arms"]["ambiguous_treatment"]["projected_wait"]["median_ms"] == 4000.0
    assert all(treatment["gates"].values())


@pytest.mark.parametrize(
    "reason",
    [
        "ambiguous_request",
        "not_local",
        "local_unusable",
        "local_too_short",
        "local_low_confidence",
    ],
)
def test_every_frozen_ambiguous_reason_is_treatment_eligible(reason):
    timestamp = "2026-07-01T00:00:00+08:00"
    result = gate.evaluate_lines(
        [
            _start(timestamp),
            _line(timestamp, _candidate(reason=reason)),
            _line(timestamp, _completion(reason=reason)),
        ]
    )

    assert result["counts"]["ambiguous_treatment_completions"] == 1
    assert result["counts"]["visual_reference_completions"] == 0


@pytest.mark.parametrize(
    ("request_class", "reason", "decision"),
    [
        ("text_only", "eligible", "eligible"),
        ("background", "eligible", "eligible"),
        ("ambiguous", "semantic_cache", "keep_semantic"),
        ("ambiguous", "multiple_images", "keep_semantic"),
    ],
)
def test_non_treatment_completions_are_excluded_from_both_arms(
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

    assert result["counts"]["ambiguous_treatment_completions"] == 0
    assert result["counts"]["visual_reference_completions"] == 0
    assert result["counts"]["excluded_from_both_completions"] == 1


def test_visual_reference_cannot_satisfy_or_dilute_treatment_gate():
    result = gate.evaluate_lines(
        _paired_lines(request_class="visual", reason="visual_request")
        + _paired_lines(total=1, capture_successes=0, semantic_successes=1)
    )

    assert result["counts"]["visual_reference_completions"] == 30
    assert result["counts"]["ambiguous_treatment_completions"] == 1
    assert result["arms"]["visual_reference"]["gates"]["sample_count"] is True
    assert result["arms"]["ambiguous_treatment"]["gates"]["sample_count"] is False
    assert result["status"] == "insufficient_evidence"
    assert result["treatment_authorized"] is False


def test_exact_six_second_boundary_and_next_millisecond_are_separate():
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
    treatment = result["arms"]["ambiguous_treatment"]

    assert treatment["counts"]["within_grace_completions"] == 1
    assert treatment["counts"]["capture_successes"] == 1
    assert treatment["counts"]["projected_timeouts"] == 1
    assert result["arms"]["ambiguous_treatment"]["projected_wait"]["median_ms"] == 6000.0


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
        (_paired_lines(capture_successes=24), "capture_wilson", "gate_failed"),
        (_paired_lines(capture_successes=23), "capture_rate", "gate_failed"),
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
def test_each_treatment_gate_fails_independently(lines, failed_gate, expected_status):
    result = gate.evaluate_lines(lines)

    assert result["status"] == expected_status
    assert result["treatment_authorized"] is False
    assert result["arms"]["ambiguous_treatment"]["gates"][failed_gate] is False


def test_owner_errors_malformed_records_and_pairing_loss_fail_closed():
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
    unmatched = gate.evaluate_lines(
        [_start(timestamp), _line(timestamp, _completion())]
    )
    pending = gate.evaluate_lines(
        [_start(timestamp), _line(timestamp, _candidate())]
    )
    malformed = _completion()
    malformed["duration_ms"] = "PRIVATE_DURATION"
    invalid = gate.evaluate_lines([_line(timestamp, malformed)])

    assert owner_error["status"] == "invalid_evidence"
    assert owner_error["global_gates"]["observer_errors_zero"] is False
    assert invalid["status"] == "invalid_evidence"
    assert invalid["counts"]["invalid_target_records"] == 1
    for result in (interrupted, unmatched, pending):
        assert result["status"] == "invalid_evidence"
        assert result["global_gates"]["pairing_balanced"] is False


def test_hostile_unrelated_content_and_exact_timestamps_never_echo():
    sentinel = "PRIVATE CHAT OCR PROVIDER PROMPT URL 975688631"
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
    result = gate.evaluate_lines([unrelated])
    rendered = repr(result)

    assert sentinel not in rendered
    assert "975688631" not in rendered
    assert "2026-07-01" not in rendered


def test_file_cli_and_safe_snapshot_failures_are_content_free(tmp_path, capsys):
    target = tmp_path / "PRIVATE_AMBIGUOUS_GATE_PATH.jsonl"
    target.write_text("".join(_paired_lines()), encoding="utf-8")
    result = gate.evaluate_file(str(target))
    exit_code = gate.main([str(target)])
    output = capsys.readouterr().out

    assert result["treatment_authorized"] is True
    assert exit_code == 0
    assert json.loads(output)["treatment_authorized"] is True
    assert str(target) not in output
    assert "2026-07-01" not in output

    symlink = tmp_path / "linked.jsonl"
    symlink.symlink_to(target)
    hardlink = tmp_path / "hard.jsonl"
    os.link(target, hardlink)
    partial = tmp_path / "partial.jsonl"
    partial.write_bytes(b"{}")
    too_long = tmp_path / "long.jsonl"
    too_long.write_bytes(b"x" * (gate.MAX_LINE_BYTES + 1) + b"\n")
    for unsafe in (target, hardlink, symlink):
        with pytest.raises(
            gate.OCRDirectAmbiguousGraceGateError,
            match="gate_error:input_state",
        ):
            gate.evaluate_file(str(unsafe))
    with pytest.raises(
        gate.OCRDirectAmbiguousGraceGateError,
        match="gate_error:read",
    ):
        gate.evaluate_file(str(partial))
    with pytest.raises(
        gate.OCRDirectAmbiguousGraceGateError,
        match="gate_error:input_size",
    ):
        gate.evaluate_file(str(too_long))


def test_cli_errors_and_forged_results_are_fixed_and_rejected(capsys):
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
    forged_count["counts"]["ambiguous_treatment_completions"] = 1
    for forged in (forged_key, forged_count):
        with pytest.raises(
            gate.OCRDirectAmbiguousGraceGateError,
            match="gate_error:evaluation",
        ):
            gate.validate_result(forged)


def test_phase21_consumes_input_iterable_once():
    class OneShot:
        def __init__(self, values):
            self.values = values
            self.used = False

        def __iter__(self):
            if self.used:
                raise AssertionError("iterated twice")
            self.used = True
            return iter(self.values)

    source = OneShot(_paired_lines(total=1, capture_successes=1, semantic_successes=1))
    result = gate.evaluate_lines(source)

    assert source.used is True
    assert result["counts"]["ambiguous_treatment_completions"] == 1
    assert runtime_stat_snapshot.MAX_LINE_BYTES == gate.MAX_LINE_BYTES
