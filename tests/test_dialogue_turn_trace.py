import asyncio
from dataclasses import FrozenInstanceError
import importlib.util
from pathlib import Path

import pytest

from qq_hermes_bridge import dialogue_turn_trace, runtime_stats


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test_turn_trace", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def valid_interaction_hash(value):
    return runtime_stats.validated_interaction_hash(value)


def test_finalized_trace_is_immutable_ordered_content_free_and_replayable():
    interaction_id = "a" * 20
    observations = (
        dialogue_turn_trace.TurnStageObservation.normalized("generation", "failed", 10**12),
        dialogue_turn_trace.TurnStageObservation.normalized("queue", "ok", 12.9),
        dialogue_turn_trace.TurnStageObservation.normalized("context", "skipped", float("inf")),
    )

    first = dialogue_turn_trace.finalize_turn_trace(
        interaction_id=interaction_id,
        validate_interaction_id=valid_interaction_hash,
        route="direct",
        observations=observations,
        outcome="failure_notice",
    )
    second = dialogue_turn_trace.finalize_turn_trace(
        interaction_id=interaction_id,
        validate_interaction_id=valid_interaction_hash,
        route="direct",
        observations=observations,
        outcome="failure_notice",
    )

    assert tuple(item.stage for item in first.stages) == dialogue_turn_trace.STAGE_ORDER
    assert first.stages[0].duration_ms == 12
    assert first.stages[1].duration_ms == 0
    assert first.stages[4].duration_ms == dialogue_turn_trace.MAX_STAGE_DURATION_MS
    assert first.failed_stage is dialogue_turn_trace.TurnStage.GENERATION
    assert first.canonical_bytes() == second.canonical_bytes()
    assert first.replay_signature() == second.replay_signature()
    assert len(first.replay_signature()) == 64
    assert interaction_id not in repr(first)
    assert "PRIVATE" not in repr(first)
    with pytest.raises(FrozenInstanceError):
        first.outcome = dialogue_turn_trace.TurnOutcome.REPLIED


def test_trace_rejects_invalid_hash_duplicate_stage_and_hostile_iterable():
    queue = dialogue_turn_trace.TurnStageObservation.normalized("queue", "ok", 1)

    with pytest.raises(ValueError, match="invalid_trace"):
        dialogue_turn_trace.finalize_turn_trace(
            interaction_id="raw-private-id",
            validate_interaction_id=valid_interaction_hash,
            route="direct",
            observations=(queue,),
            outcome="replied",
        )
    with pytest.raises(ValueError, match="invalid_trace"):
        dialogue_turn_trace.finalize_turn_trace(
            interaction_id="b" * 20,
            validate_interaction_id=valid_interaction_hash,
            route="direct",
            observations=(queue, queue),
            outcome="replied",
        )

    class HostileIterable:
        def __iter__(self):
            raise RuntimeError("PRIVATE ITERATOR ERROR")

    with pytest.raises(ValueError, match="invalid_trace"):
        dialogue_turn_trace.finalize_turn_trace(
            interaction_id="b" * 20,
            validate_interaction_id=valid_interaction_hash,
            route="direct",
            observations=HostileIterable(),
            outcome="replied",
        )


def test_observation_direct_construction_revalidates_types_and_duration():
    bounded = dialogue_turn_trace.TurnStageObservation(
        dialogue_turn_trace.TurnStage.QUEUE,
        dialogue_turn_trace.TurnStatus.OK,
        10**12,
    )
    assert bounded.duration_ms == dialogue_turn_trace.MAX_STAGE_DURATION_MS

    class ReprTrap:
        def __repr__(self):
            raise AssertionError("repr must not run")

    with pytest.raises(ValueError, match="invalid_observation"):
        dialogue_turn_trace.TurnStageObservation(
            ReprTrap(),
            dialogue_turn_trace.TurnStatus.OK,
            1,
        )
    with pytest.raises(ValueError, match="invalid_observation"):
        dialogue_turn_trace.TurnStageObservation(
            dialogue_turn_trace.TurnStage.QUEUE,
            "ok",
            1,
        )

    long_enum = "q" * (dialogue_turn_trace.MAX_ENUM_VALUE_CHARS + 1)
    normalized = dialogue_turn_trace.TurnStageObservation.normalized(long_enum, "ok", 1)
    assert normalized.stage is dialogue_turn_trace.TurnStage.OUTCOME


def test_finalize_normalizes_validator_failures_and_requires_exact_string():
    queue = dialogue_turn_trace.TurnStageObservation.normalized("queue", "ok", 1)

    def failing_validator(_value):
        raise RuntimeError("PRIVATE VALIDATOR ERROR")

    with pytest.raises(ValueError, match="^invalid_trace$") as raised:
        dialogue_turn_trace.finalize_turn_trace(
            interaction_id="a" * 20,
            validate_interaction_id=failing_validator,
            route="direct",
            observations=(queue,),
            outcome="replied",
        )
    assert raised.value.__cause__ is None

    class HashSubclass(str):
        pass

    class BoolTrap:
        def __bool__(self):
            raise AssertionError("bool must not run")

    for returned in (HashSubclass("a" * 20), BoolTrap()):
        with pytest.raises(ValueError, match="^invalid_trace$"):
            dialogue_turn_trace.finalize_turn_trace(
                interaction_id="a" * 20,
                validate_interaction_id=lambda _value, returned=returned: returned,
                route="direct",
                observations=(queue,),
                outcome="replied",
            )


def test_finalize_revalidates_forged_observation_fields_without_repr():
    class ReprTrap:
        def __repr__(self):
            raise AssertionError("repr must not run")

    forged = dialogue_turn_trace.TurnStageObservation.normalized("queue", "ok", 1)
    object.__setattr__(forged, "stage", ReprTrap())

    with pytest.raises(ValueError, match="^invalid_trace$"):
        dialogue_turn_trace.finalize_turn_trace(
            interaction_id="a" * 20,
            validate_interaction_id=valid_interaction_hash,
            route="direct",
            observations=(forged,),
            outcome="replied",
        )


def test_observer_failure_is_fail_open():
    trace = dialogue_turn_trace.finalize_turn_trace(
        interaction_id="c" * 20,
        validate_interaction_id=valid_interaction_hash,
        route="proactive",
        observations=(),
        outcome="silent",
    )

    def fail(_fields):
        raise RuntimeError("PRIVATE OBSERVER ERROR")

    assert dialogue_turn_trace.observe_finalized_trace(trace, fail) is False


def test_dialogue_turn_trace_sanitizer_has_exact_allowlist_and_fixed_values():
    raw_identifier = "998877665544"
    safe = runtime_stats.sanitize_stat_fields(
        "dialogue_turn_trace",
        {
            "schema_version": 999,
            "interaction_id": "d" * 20,
            "route": "direct",
            "outcome": "replied",
            "failed_stage": "none",
            "stage_count": 999,
            "replay_signature": "e" * 64,
            "queue_status": "ok",
            "queue_duration_ms": 10**12,
            "context_status": "skipped",
            "context_duration_ms": -5,
            "retrieval_status": "ok",
            "retrieval_duration_ms": 20,
            "planning_status": "ok",
            "planning_duration_ms": 30,
            "generation_status": "ok",
            "generation_duration_ms": 40,
            "validation_status": "ok",
            "validation_duration_ms": 50,
            "send_status": "ok",
            "send_duration_ms": 60,
            "outcome_status": "ok",
            "outcome_duration_ms": 0,
            "message": "PRIVATE MESSAGE",
            "prompt": "PRIVATE PROMPT",
            "reply": "PRIVATE REPLY",
            "provider": "PRIVATE PROVIDER",
            "group_id": raw_identifier,
            "user_id": raw_identifier,
            "arbitrary": "PRIVATE VALUE",
        },
    )

    assert safe["schema_version"] == 1
    assert safe["interaction_id"] == "d" * 20
    assert safe["replay_signature"] == "e" * 64
    assert safe["stage_count"] == len(runtime_stats.DIALOGUE_TURN_TRACE_STAGES)
    assert safe["queue_duration_ms"] == dialogue_turn_trace.MAX_STAGE_DURATION_MS
    assert safe["context_duration_ms"] == 0
    assert set(safe) == {
        "type",
        "stat",
        "schema_version",
        "interaction_id",
        "route",
        "outcome",
        "failed_stage",
        "stage_count",
        "replay_signature",
        *{
            f"{stage}_{suffix}"
            for stage in runtime_stats.DIALOGUE_TURN_TRACE_STAGES
            for suffix in ("status", "duration_ms")
        },
    }
    rendered = repr(safe)
    assert "PRIVATE" not in rendered
    assert raw_identifier not in rendered

    hostile = runtime_stats.sanitize_stat_fields(
        "dialogue_turn_trace",
        {
            "interaction_id": raw_identifier,
            "route": "PRIVATE ROUTE",
            "outcome": "PRIVATE OUTCOME",
            "failed_stage": "PRIVATE STAGE",
            "replay_signature": "PRIVATE SIGNATURE",
            "queue_status": "PRIVATE STATUS",
            "queue_duration_ms": float("inf"),
        },
    )
    assert hostile == {
        "type": "runtime_stat",
        "stat": "dialogue_turn_trace",
        "route": "unknown",
        "outcome": "unknown",
        "failed_stage": "unknown",
        "queue_status": "unknown",
        "queue_duration_ms": 0,
    }


def test_dialogue_turn_trace_sanitizer_never_coerces_hostile_values():
    class HostileValue:
        def __str__(self):
            raise AssertionError("str must not run")

        def __bool__(self):
            raise AssertionError("bool must not run")

        def __float__(self):
            raise AssertionError("float must not run")

    class HostileString(str):
        def __str__(self):
            raise AssertionError("str must not run")

        def __bool__(self):
            raise AssertionError("bool must not run")

    safe = runtime_stats.sanitize_stat_fields(
        "dialogue_turn_trace",
        {
            "route": HostileValue(),
            "outcome": HostileString("replied"),
            "failed_stage": "x" * 81,
            "queue_status": HostileValue(),
            "stage_count": HostileValue(),
            "queue_duration_ms": HostileValue(),
            "context_duration_ms": True,
            "retrieval_duration_ms": "123",
        },
    )

    assert safe == {
        "type": "runtime_stat",
        "stat": "dialogue_turn_trace",
        "route": "unknown",
        "outcome": "unknown",
        "failed_stage": "unknown",
        "queue_status": "unknown",
        "stage_count": 0,
        "queue_duration_ms": 0,
        "context_duration_ms": 0,
        "retrieval_duration_ms": 0,
    }


def test_direct_runtime_emits_one_trace_without_changing_reply(monkeypatch):
    bridge = load_bridge_module()
    stats = []
    sent = []
    event = {
        "group_id": 123,
        "user_id": 456,
        "self_id": 789,
        "message_id": 42,
        "message": [{"type": "text", "data": {"text": "PRIVATE INPUT"}}],
    }

    monkeypatch.setattr(bridge, "OCR_INCLUDE_IN_PROMPT", False)
    monkeypatch.setattr(bridge, "REPLY_PREFIX", "")
    monkeypatch.setattr(bridge, "DIRECT_STRONG_MODEL_ALIAS", "")
    monkeypatch.setattr(bridge, "remember_bot_pending_reply", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "replace_last_bot_pending_reply", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "mark_user_replied", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "_observe_rollout_runtime_outcome", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "_observe_rollout_search_result", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "increment_runtime_counter", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        bridge.WEB_SEARCH_RUNTIME,
        "resolve_subject",
        lambda group_id, user_id, text: (text, False),
    )
    monkeypatch.setattr(bridge.WEB_SEARCH_RUNTIME, "remember_subject", lambda *args: None)

    async def fake_search(group_id, text):
        return {"status": "not_required", "duration_ms": 0, "context": ""}

    async def fake_send(group_id, message, once=False):
        sent.append((group_id, message, once))
        return {"ok": True}, False

    monkeypatch.setattr(bridge, "orchestrate_direct_search", fake_search)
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
    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", fake_send)
    monkeypatch.setattr(bridge, "send_group_msg_succeeded", lambda data: True)
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )

    result = asyncio.run(
        bridge.process_direct_reply_intent(
            123,
            {
                "event": event,
                "user_text": "PRIVATE INPUT",
                "trigger": "at",
                "_perf_interaction_id": "f" * 20,
            },
        )
    )

    assert result == {"ok": True, "replied": True, "trigger": "at", "queue_remaining": 0}
    assert sent == [(123, "[CQ:reply,id=42]visible answer", True)]
    traces = [item for item in stats if item["stat"] == "dialogue_turn_trace"]
    assert len(traces) == 1
    assert traces[0]["route"] == "direct"
    assert traces[0]["outcome"] == "replied"
    assert traces[0]["retrieval_status"] == "skipped"
    assert traces[0]["generation_status"] == "ok"
    assert traces[0]["validation_status"] == "ok"
    assert traces[0]["send_status"] == "ok"
    assert "PRIVATE" not in repr(traces)


def test_proactive_runtime_emits_one_trace_without_changing_reply(monkeypatch):
    bridge = load_bridge_module()
    stats = []
    sent = []
    event = {
        "group_id": 321,
        "user_id": 654,
        "self_id": 987,
        "message": [{"type": "text", "data": {"text": "PRIVATE CHAT"}}],
    }
    proactive = {
        "should_trigger": True,
        "score": 88.0,
        "reasons": ["opening:open_question"],
        "direct_name_trigger": False,
    }

    monkeypatch.setattr(bridge, "REPLY_PREFIX", "")
    monkeypatch.setattr(bridge, "proactive_queue_skip_reason", lambda *args, **kwargs: "")
    monkeypatch.setattr(bridge, "revalidate_proactive_score", lambda *args, **kwargs: dict(proactive))
    monkeypatch.setattr(bridge, "_observe_rollout_runtime_outcome", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "_observe_rollout_search_result", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "increment_runtime_counter", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "remember_bot_reply", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "mark_proactive_replied", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "log", lambda *args, **kwargs: None)

    async def fake_search(group_id, text, route):
        return {"status": "not_required", "duration_ms": 0, "context": ""}

    async def fake_send(group_id, message, once=False):
        sent.append((group_id, message, once))
        return {"ok": True}, False

    monkeypatch.setattr(bridge, "orchestrate_search", fake_search)
    monkeypatch.setattr(bridge, "run_proactive_reply", lambda *args, **kwargs: "visible proactive")
    monkeypatch.setattr(bridge, "search_result_has_usable_evidence", lambda result: False)
    monkeypatch.setattr(
        bridge,
        "search_reply_visible_envelope",
        lambda *args, **kwargs: ("", "", 500),
    )
    monkeypatch.setattr(
        bridge,
        "naturalize_search_backed_reply",
        lambda reply, **kwargs: reply,
    )
    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", fake_send)
    monkeypatch.setattr(bridge, "send_group_msg_succeeded", lambda data: True)
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )

    result = asyncio.run(
        bridge.process_proactive_reply_intent(
            321,
            {
                "event": event,
                "proactive": proactive,
                "_perf_interaction_id": "1" * 20,
            },
        )
    )

    assert result["ok"] is True
    assert result["proactive_replied"] is True
    assert sent == [(321, "visible proactive", True)]
    traces = [item for item in stats if item["stat"] == "dialogue_turn_trace"]
    assert len(traces) == 1
    assert traces[0]["route"] == "proactive"
    assert traces[0]["outcome"] == "replied"
    assert traces[0]["planning_status"] == "ok"
    assert traces[0]["retrieval_status"] == "skipped"
    assert traces[0]["generation_status"] == "ok"
    assert traces[0]["validation_status"] == "ok"
    assert traces[0]["send_status"] == "ok"
    assert "PRIVATE" not in repr(traces)


def test_runtime_trace_emission_failure_is_observer_only(monkeypatch):
    bridge = load_bridge_module()
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
    )

    emitted = bridge.emit_dialogue_turn_trace(
        interaction_id="2" * 20,
        route="direct",
        perf={
            "queue_wait_ms": 1,
            "trace_queue_status": "ok",
            "trace_context_status": "skipped",
            "trace_retrieval_status": "skipped",
            "trace_planning_status": "ok",
            "trace_generation_status": "ok",
            "trace_validation_status": "ok",
            "trace_send_status": "ok",
        },
        outcome="replied",
        outcome_status="ok",
    )

    assert emitted is False
