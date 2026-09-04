import ast
from datetime import datetime, timedelta, timezone
import inspect
import json

import pytest

from qq_hermes_bridge import dialogue_planner_gate as gate


def line(timestamp, event):
    return (
        json.dumps(
            {"ts": timestamp, "event": event},
            ensure_ascii=False,
        )
        + "\n"
    ).encode()


def observation(
    *,
    eligible=True,
    confidence="medium",
    fallback=False,
    duration_ms=1,
):
    return {
        "type": "runtime_stat",
        "stat": gate.TARGET_STAT,
        "status": "observed",
        "route": "direct",
        "eligible": eligible,
        "thread_match": False,
        "reference_match": False,
        "addressee_match": True,
        "intent_match": False,
        "projected_fallback": fallback,
        "confidence": confidence,
        "thread_relation": "continuation",
        "reference_kind": "deictic_turn",
        "speech_act": "question",
        "intent": "information",
        "duration_ms": duration_ms,
    }


def error():
    value = observation(eligible=False, confidence="low", fallback=True, duration_ms=0)
    value.update(
        status="error",
        route="unknown",
        confidence="unknown",
        thread_relation="unknown",
        reference_kind="unknown",
        speech_act="unknown",
        intent="unknown",
    )
    return value


def passing_lines():
    start = datetime(2026, 9, 1, tzinfo=timezone.utc)
    result = []
    for index in range(100):
        timestamp = start + timedelta(days=index % 7, seconds=index)
        result.append(
            line(
                timestamp.isoformat(),
                observation(
                    confidence="low" if index < 20 else "medium",
                    fallback=index < 20,
                    duration_ms=5 if index == 99 else 1,
                ),
            )
        )
    return result


def test_owner_is_read_only_and_has_no_runtime_provider_prompt_or_outbound_dependency():
    tree = ast.parse(inspect.getsource(gate))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    forbidden = {
        "runtime",
        "httpx",
        "requests",
        "socket",
        "subprocess",
        "onebot",
        "outbound",
        "prompt_service",
        "vision",
    }
    assert imported.isdisjoint(forbidden)


def test_exact_sample_date_latency_error_and_fallback_gate_passes():
    result = gate.evaluate_lines(passing_lines())

    assert result["status"] == "passed"
    assert result["passed"] is True
    assert result["counts"]["eligible"] == 100
    assert result["cross_time"]["distinct_utc_dates"] == 7
    assert result["rates"]["error"] == 0.0
    assert result["rates"]["low_confidence_fallback"] == 1.0
    assert result["latency_ms"]["p95"] == 1.0
    assert result["remote_calls"] == 0
    assert all(result["gates"].values())


@pytest.mark.parametrize(
    ("lines", "gate_name", "status"),
    (
        (passing_lines()[:99], "sample_count", "insufficient_evidence"),
        (
            [
                line(
                    datetime(2026, 9, 1, tzinfo=timezone.utc).isoformat(),
                    observation(),
                )
                for _ in range(100)
            ],
            "distinct_utc_dates",
            "insufficient_evidence",
        ),
        (
            [
                *passing_lines()[:-1],
                line(
                    datetime(2026, 9, 7, tzinfo=timezone.utc).isoformat(),
                    observation(duration_ms=6),
                ),
            ],
            "p95_latency",
            "passed",
        ),
    ),
)
def test_independent_runtime_gate_boundaries(lines, gate_name, status):
    result = gate.evaluate_lines(lines)

    assert result["status"] == status
    if gate_name == "p95_latency":
        assert result["gates"][gate_name] is True
    else:
        assert result["gates"][gate_name] is False


def test_error_rate_and_low_confidence_fallback_fail_after_sample_gate():
    lines = passing_lines()
    lines.extend(
        line(
            datetime(2026, 9, 7, tzinfo=timezone.utc).isoformat(),
            error(),
        )
        for _ in range(2)
    )
    lines[0] = line(
        datetime(2026, 9, 1, tzinfo=timezone.utc).isoformat(),
        observation(confidence="low", fallback=False),
    )
    lines[1] = line(
        datetime(2026, 9, 2, tzinfo=timezone.utc).isoformat(),
        observation(confidence="low", fallback=False),
    )

    result = gate.evaluate_lines(lines)

    assert result["status"] == "gate_failed"
    assert result["gates"]["error_rate"] is False
    assert result["gates"]["low_confidence_fallback"] is False


def test_six_slowest_observations_make_nearest_rank_p95_fail():
    lines = passing_lines()
    for index in range(94, 100):
        lines[index] = line(
            datetime(2026, 9, 1 + index % 7, tzinfo=timezone.utc).isoformat(),
            observation(duration_ms=6),
        )

    result = gate.evaluate_lines(lines)

    assert result["status"] == "gate_failed"
    assert result["latency_ms"]["p95"] == 6.0
    assert result["gates"]["p95_latency"] is False


def test_result_validator_recomputes_counts_rates_gates_and_status():
    result = gate.evaluate_lines(passing_lines())

    mutations = (
        ("counts", "eligible", 99),
        ("rates", "error", 0.5),
        ("latency_ms", "eligible_count", 99),
        ("gates", "sample_count", False),
    )
    for section, key, replacement in mutations:
        forged = json.loads(json.dumps(result))
        forged[section][key] = replacement
        with pytest.raises(gate.DialoguePlannerGateError, match="gate_error:evaluation"):
            gate.validate_result(forged)

    forged = json.loads(json.dumps(result))
    forged["status"] = "gate_failed"
    with pytest.raises(gate.DialoguePlannerGateError, match="gate_error:evaluation"):
        gate.validate_result(forged)


def test_malformed_target_is_invalid_without_echoing_private_content():
    private = "PRIVATE CHAT CONTENT"
    malformed = observation()
    malformed["confidence"] = private
    result = gate.evaluate_lines(
        [
            b"{bad json}\n",
            line("2026-09-01T00:00:00+00:00", malformed),
            line(
                "2026-09-01T00:00:00+00:00",
                {"type": "runtime_stat", "stat": "unrelated", "message": private},
            ),
        ]
    )

    assert result["status"] == "invalid_evidence"
    assert result["counts"]["invalid_lines"] == 1
    assert result["counts"]["invalid_target_records"] == 1
    assert private not in repr(result)


def test_regular_file_reader_and_cli_are_aggregate_only(tmp_path, capsys):
    source = tmp_path / "private-runtime-stats.jsonl"
    source.write_bytes(b"".join(passing_lines()))

    result = gate.evaluate_file(str(source))
    exit_code = gate.main([str(source)])
    output = capsys.readouterr().out

    assert result["passed"] is True
    assert exit_code == 0
    assert json.loads(output)["passed"] is True
    assert str(source) not in output
    assert "2026-09-01" not in output


def test_cli_type_and_missing_path_errors_are_fixed(capsys):
    private = "/PRIVATE/SECRET/PATH"

    assert gate.main([]) == 2
    assert gate.main([private]) == 2
    output = capsys.readouterr().out

    assert private not in output
    assert "gate_error:type" in output
    assert "gate_error:input_state" in output
