import asyncio
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test_turn_outcomes", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def base_perf(interaction_id):
    return {
        "interaction_id": interaction_id,
        "queue_wait_ms": 1,
        "trace_queue_status": "ok",
        "trace_context_status": "skipped",
        "trace_retrieval_status": "skipped",
        "trace_planning_status": "ok",
        "trace_generation_status": "ok",
        "trace_validation_status": "ok",
        "trace_send_status": "ok",
        "trace_context_ms": 0,
        "trace_validation_ms": 0,
        "trace_send_ms": 1,
    }


def configure_recorders(monkeypatch, bridge, stats):
    monkeypatch.setattr(bridge, "increment_runtime_counter", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "reply_queue_size", lambda group_id: 0)
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )


def configure_direct_path(monkeypatch, bridge, stats):
    configure_recorders(monkeypatch, bridge, stats)
    monkeypatch.setattr(bridge, "OCR_INCLUDE_IN_PROMPT", False)
    monkeypatch.setattr(bridge, "REPLY_PREFIX", "")
    monkeypatch.setattr(bridge, "DIRECT_STRONG_MODEL_ALIAS", "")
    monkeypatch.setattr(bridge, "remember_bot_pending_reply", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "mark_user_replied", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        bridge.WEB_SEARCH_RUNTIME,
        "resolve_subject",
        lambda group_id, user_id, text: (text, False),
    )
    monkeypatch.setattr(bridge.WEB_SEARCH_RUNTIME, "remember_subject", lambda *args: None)

    async def no_search(group_id, text):
        return {"status": "not_required", "duration_ms": 0, "context": ""}

    monkeypatch.setattr(bridge, "orchestrate_direct_search", no_search)
    monkeypatch.setattr(bridge, "search_fact_mode_for_result", lambda result: "normal")
    monkeypatch.setattr(bridge, "build_prompt", lambda *args, **kwargs: "PRIVATE PROMPT")
    monkeypatch.setattr(bridge, "direct_profile_for_intent", lambda *args, **kwargs: "standard")
    monkeypatch.setattr(
        bridge,
        "generate_direct_reply",
        lambda *args, **kwargs: {
            "ok": True,
            "generation_failed": False,
            "reply": "visible answer",
            "guard_action": "none",
            "guard_reason": "none",
        },
    )
    monkeypatch.setattr(bridge, "search_result_has_usable_evidence", lambda result: False)


@pytest.mark.parametrize(
    ("result", "status_changes", "expected_outcome", "expected_failed_stage"),
    (
        (
            {
                "ok": False,
                "replied": False,
                "generation_failed": True,
                "failure_notice_sent": True,
                "error": "direct_model_empty",
            },
            {"trace_generation_status": "failed"},
            "failure_notice",
            "generation",
        ),
        (
            {"ok": True, "replied": False, "ignored": "duplicate_outbound"},
            {"trace_send_status": "suppressed"},
            "suppressed",
            "send",
        ),
        (
            {"ok": False, "replied": False, "error": "send_failed"},
            {"trace_send_status": "failed"},
            "failed",
            "send",
        ),
    ),
)
def test_direct_terminal_outcomes_are_attributed(
    monkeypatch,
    result,
    status_changes,
    expected_outcome,
    expected_failed_stage,
):
    bridge = load_bridge_module()
    stats = []
    configure_recorders(monkeypatch, bridge, stats)
    perf = base_perf("4" * 20)
    perf.update(status_changes)

    bridge.record_direct_reply_runtime_result(
        123,
        {"user_id": 456},
        trigger="at",
        result=result,
        output_len=12,
        duration_start=bridge.runtime_now(),
        perf=perf,
    )

    traces = [item for item in stats if item["stat"] == "dialogue_turn_trace"]
    assert len(traces) == 1
    assert traces[0]["outcome"] == expected_outcome
    assert traces[0]["failed_stage"] == expected_failed_stage


def test_direct_escaping_send_exception_emits_trace_and_reraises(monkeypatch):
    bridge = load_bridge_module()
    stats = []
    configure_direct_path(monkeypatch, bridge, stats)
    owner_error = RuntimeError("PRIVATE SEND ERROR")

    async def send(group_id, message, once=False):
        raise owner_error

    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", send)

    with pytest.raises(RuntimeError) as raised:
        asyncio.run(
            bridge.process_direct_reply_intent(
                123,
                {
                    "event": {
                        "group_id": 123,
                        "user_id": 456,
                        "self_id": 789,
                        "message_id": 42,
                        "message": [],
                    },
                    "user_text": "PRIVATE INPUT",
                    "trigger": "at",
                    "_perf_interaction_id": "8" * 20,
                },
            )
        )

    assert raised.value is owner_error
    traces = [item for item in stats if item["stat"] == "dialogue_turn_trace"]
    assert len(traces) == 1
    assert traces[0]["route"] == "direct"
    assert traces[0]["outcome"] == "failed"
    assert traces[0]["failed_stage"] == "send"
    assert "PRIVATE" not in repr(traces)
