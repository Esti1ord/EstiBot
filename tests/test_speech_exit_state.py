"""Invented F2 speech exit controls and real atmosphere/runtime seams."""
import asyncio
import json

import pytest

from qq_hermes_bridge import answer_agent, atmosphere_observer, conversation_controller as cc, turn_understanding as tu
from test_answer_agent import turn
from test_conversation_controller import submit as controller_submit
from test_conversation_controller_runtime import configure as configure_controller
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, targets
from test_turn_understanding import submit as understand


def install_state(monkeypatch, bridge):
    from qq_hermes_bridge.speech_exit_state import State
    state = State()
    monkeypatch.setattr(bridge, "SPEECH_EXIT_STATE", state)
    return state


def run(responses, *, opportunity=False, required=False, enabled=True, commit_opt_out=None):
    seen = []
    replies = iter(responses)

    async def complete(session, tools, *args):
        seen.append((json.loads(json.dumps(session)), json.loads(json.dumps(tools))))
        return next(replies)

    async def execute(*args):
        raise AssertionError("unexpected tool execution")

    selected = targets(make_at_event(message_id=51) if required else None)
    result = asyncio.run(
        answer_agent.run(
            [{"role": "user", "content": "虚构测试"}],
            tools=[],
            complete=complete,
            execute=execute,
            accept=bool,
            repair=lambda _: "repair",
            targets=selected,
            participation_required=True,
            reply_required=required,
            opportunity=opportunity,
            understanding=tu.Understanding(selected) if enabled else None,
            opt_out_enabled=enabled,
            commit_opt_out=commit_opt_out,
        )
    )
    return result, seen


def configure(monkeypatch, *, enabled=True):
    bridge = configure_controller(monkeypatch)
    monkeypatch.setattr(
        bridge,
        "ATMOSPHERE_SETTINGS",
        atmosphere_observer.Settings(enabled=enabled, send_enabled=enabled),
    )
    monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 0)
    return bridge


def event(*, actual_at=False, message_id=771, text="大家继续聊"):
    value = make_at_event(message_id=message_id, text=text)
    if not actual_at:
        value["message"] = [s for s in value["message"] if s["type"] != "at"]
    return value


def queued(value, *, opportunity=True):
    intent = {
        "event": value,
        "user_text": "大家继续聊",
        "trigger": "at" if any(s.get("type") == "at" for s in value.get("message", ())) else "ambient",
    }
    if opportunity:
        value["_atmosphere_entry"] = "ambient"
        intent["_atmosphere_entry"] = "ambient"
    return intent


def prepare(monkeypatch, *, actual_at=False, enabled=True, quote=False):
    bridge = configure(monkeypatch, enabled=enabled)
    value = event(actual_at=actual_at)
    bridge.remember_message(value)

    async def complete(messages, schemas, **kwargs):
        if any(s["function"]["name"] == "choose_delivery" for s in schemas):
            if quote:
                return controller_submit({"addressed_to_me": True, "reply_to": str(value["message_id"]), "turn_plan": {"point": "简短回应", "focus_refs": ["current"]}})
            return controller_submit()
        return turn("虚构回应。")

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    return bridge, value


def test_state_expiry_isolation_and_restart():
    from qq_hermes_bridge.speech_exit_state import State
    state = State()
    state.set("a" * 16, 1, now=100)
    state.set("b" * 16, 60, now=100)
    assert state.active("a" * 16, now=159.999)
    assert not state.active("a" * 16, now=160)
    assert state.active("b" * 16, now=160)
    state.clear("a" * 16)
    assert state.active("b" * 16, now=160)
    assert not State().active("b" * 16, now=160)
    assert not state.active("b" * 16, now=3700)


def test_new_at_invalidates_only_older_inflight_withdrawals():
    from qq_hermes_bridge.speech_exit_state import State
    state = State()
    state.set("a" * 16, 10, now=100)
    state.clear("a" * 16, now=110)
    assert state.set("a" * 16, 10, now=120, since=105) is None
    assert not state.active("a" * 16, now=120)
    assert state.set("a" * 16, 1, now=121, since=111) == 181
    assert state.active("a" * 16, now=121)
    assert not state.active("b" * 16, now=121)


def test_control_schema_is_opt_in_and_bounded():
    selected = targets()
    baseline = selected.control_schemas()
    assert "opt_out_minutes" not in json.dumps(baseline)
    enabled = selected.control_schemas(opt_out_enabled=True)
    for schema in enabled:
        params = schema["function"]["parameters"]
        field = params["properties"]["opt_out_minutes"]
        assert field["type"] == "integer" and field["minimum"] == 1 and field["maximum"] == 60
        assert "opt_out_minutes" not in params.get("required", [])
    assert selected.control_schemas() == baseline


@pytest.mark.parametrize("minutes", [0, 61, -1, True, 1.5, "10", None])
def test_invalid_exit_field_is_repaired_without_committing(minutes):
    committed = []
    result, _ = run([
        understand(), turn(calls=[("skip_reply", {"opt_out_minutes": minutes})]),
        turn(calls=[("skip_reply", {})]),
    ], opportunity=True, commit_opt_out=committed.append)
    assert not result.text and result.delivery.action == "silence" and not committed


@pytest.mark.parametrize("control,minutes", [("skip_reply", 1), ("skip_reply", 60), ("choose_delivery", 10)])
def test_valid_exit_control_commits_only_after_acceptance(control, minutes):
    committed = []
    responses = [understand(), turn(calls=[(control, {"opt_out_minutes": minutes})])]
    if control == "choose_delivery":
        responses.append(turn("虚构退场说明"))
    result, _ = run(responses, opportunity=True, commit_opt_out=committed.append)
    assert committed == [minutes]
    assert bool(result.text) == (control == "choose_delivery")


@pytest.mark.parametrize("bad", [
    turn("混合正文", calls=[("skip_reply", {"opt_out_minutes": 10})]),
    turn(calls=[("choose_delivery", {"opt_out_minutes": 10})], truncated=True),
    turn(calls=[("choose_delivery", {"opt_out_minutes": 10, "reply_to": "invented-foreign"})]),
])
def test_invalid_control_cannot_commit_exit(bad):
    committed = []
    result, _ = run([understand(), bad, turn(calls=[("skip_reply", {})])],
                    opportunity=True, commit_opt_out=committed.append)
    assert not result.text and not committed


@pytest.mark.parametrize("enabled", [False, True])
def test_absent_field_never_commits_and_disabled_schemas_are_unchanged(enabled):
    committed = []
    replies = ([understand()] if enabled else []) + [turn(calls=[("skip_reply", {})])]
    result, seen = run(replies, enabled=enabled, commit_opt_out=committed.append)
    assert result.delivery.action == "silence" and not committed
    if not enabled:
        assert "opt_out_minutes" not in json.dumps(seen)


def test_disabled_path_rejects_invented_exit_field():
    committed = []
    result, _ = run([turn(calls=[("skip_reply", {"opt_out_minutes": 10})]),
                     turn(calls=[("skip_reply", {})])],
                    enabled=False, commit_opt_out=committed.append)
    assert result.delivery.action == "silence" and not committed


def test_real_at_can_commit_exit_and_speak_without_extra_round():
    committed = []
    result, seen = run([understand(),
        turn("虚构退场说明", calls=[("choose_delivery", {"opt_out_minutes": 10})])],
        required=True, commit_opt_out=committed.append)
    assert result.text == "虚构退场说明" and len(seen) == 2 and committed == [10]


def test_real_at_cannot_commit_exit_through_forbidden_silence():
    committed = []
    result, _ = run([understand(),
        turn(calls=[("skip_reply", {"opt_out_minutes": 10})]), turn("虚构回应")],
        required=True, commit_opt_out=committed.append)
    assert result.text == "虚构回应" and not committed


@pytest.mark.parametrize("trigger", ["ambient", "name"])
def test_active_exit_blocks_atmosphere_dispatch_before_model(monkeypatch, trigger):
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    value = event()
    value["_reply_trace_epoch"] = bridge._reply_trace_epochs.get(GROUP, 0)
    bridge.remember_message(value)
    state.set(bridge.speech_group_hash(GROUP), 10, now=bridge.time.time())

    async def forbidden(*args, **kwargs):
        pytest.fail("withdrawn group cannot generate or send")

    monkeypatch.setattr(bridge.native_chat, "complete", forbidden)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    result = bridge.atmosphere_dispatch(GROUP, value, trigger)
    assert result["ignored"] == "speech_opt_out" and not result.get("queued")
    assert bridge._runtime_counters["speech_opt_out_skip"] == 1


def test_model_skip_commits_state_and_blocks_next_atmosphere_admission(monkeypatch):
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    value = event()
    value["_reply_trace_epoch"] = 0
    bridge.remember_message(value)

    async def complete(*args, **kwargs):
        return turn(calls=[("skip_reply", {"opt_out_minutes": 10})])

    async def forbidden(*args, **kwargs):
        pytest.fail("skip cannot send")

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    outcome = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert outcome["ignored"] == "direct_model_silent"
    assert state.active(bridge.speech_group_hash(GROUP), now=bridge.time.time())
    second = event(message_id=772)
    second["_reply_trace_epoch"] = 0
    bridge.remember_message(second)
    assert bridge.atmosphere_dispatch(GROUP, second, "ambient")["ignored"] == "speech_opt_out"


def test_real_at_clears_exit_at_arrival_and_still_sends(monkeypatch):
    bridge, value = prepare(monkeypatch, actual_at=True)
    state = install_state(monkeypatch, bridge)
    key = bridge.speech_group_hash(GROUP)
    state.set(key, 10, now=bridge.time.time())
    sent = []

    async def send(*args):
        sent.append(args)
        return {"status": "ok", "data": {"message_id": 991}}

    monkeypatch.setattr(bridge, "send_group_msg", send)

    async def scenario():
        await bridge.process_onebot_event(value)
        assert not state.active(key, now=bridge.time.time())
        await bridge.wait_reply_worker(GROUP)

    asyncio.run(scenario())
    assert len(sent) == 1


def test_exit_set_during_rate_wait_suppresses_queued_atmosphere_candidate(monkeypatch):
    bridge, value = prepare(monkeypatch)
    state = install_state(monkeypatch, bridge)
    before = bridge.time.time()
    monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 10)
    monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, before)

    async def wait(_):
        state.set(bridge.speech_group_hash(GROUP), 10, now=bridge.time.time())

    async def forbidden(*args, **kwargs):
        pytest.fail("queued candidate must recheck exit before QQ")

    monkeypatch.setattr(bridge.asyncio, "sleep", wait)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    traces = []
    monkeypatch.setattr(bridge, "emit_dialogue_turn_trace", lambda **kw: traces.append(kw))
    outcome = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert outcome["ignored"] == "speech_opt_out" and outcome["ok"]
    assert bridge._last_reply_at_by_group[GROUP] == before
    assert traces[-1]["outcome"] is bridge.dialogue_turn_trace.TurnOutcome.SILENT
    assert traces[-1]["outcome_status"] is bridge.dialogue_turn_trace.TurnStatus.OK


def test_disabled_exit_has_no_effect_on_direct_send(monkeypatch):
    bridge, value = prepare(monkeypatch, actual_at=True, enabled=False)
    state = install_state(monkeypatch, bridge)
    state.set(bridge.speech_group_hash(GROUP), 10, now=bridge.time.time())
    sent = []

    async def send(*args):
        sent.append(args)
        return {"status": "ok", "data": {"message_id": 991}}

    monkeypatch.setattr(bridge, "send_group_msg", send)
    assert asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value, opportunity=False)))["replied"]
    assert len(sent) == 1


def test_expired_state_and_other_group_state_do_not_block_atmosphere_dispatch(monkeypatch):
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    state.set(bridge.speech_group_hash(GROUP), 1, now=bridge.time.time() - 61)
    state.set(bridge.speech_group_hash(7), 10, now=bridge.time.time())
    value = event()
    value["_reply_trace_epoch"] = 0
    bridge.remember_message(value)
    monkeypatch.setattr(bridge, "ensure_reply_worker", lambda gid: {"ok": True, "queued": True})
    assert bridge.atmosphere_dispatch(GROUP, value, "ambient")["queued"]


def test_actual_at_remains_exempt_if_state_changes_during_rate_wait(monkeypatch):
    bridge, value = prepare(monkeypatch, actual_at=True)
    state = install_state(monkeypatch, bridge)
    monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 10)
    monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())

    async def wait(_):
        state.set(bridge.speech_group_hash(GROUP), 10, now=bridge.time.time())

    sent = []

    async def send(*args):
        sent.append(args)
        return {"status": "ok", "data": {"message_id": 991}}

    monkeypatch.setattr(bridge.asyncio, "sleep", wait)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    assert asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value, opportunity=False)))["replied"]
    assert len(sent) == 1


def test_at_dequeue_clears_exit_committed_by_older_queued_work(monkeypatch):
    bridge, value = prepare(monkeypatch, actual_at=True)
    state = install_state(monkeypatch, bridge)
    key = bridge.speech_group_hash(GROUP)
    bridge.resume_speech_on_at(value)
    state.set(key, 10, now=bridge.time.time())

    async def send(*args):
        assert not state.active(key, now=bridge.time.time())
        return {"status": "ok", "data": {"message_id": 991}}

    monkeypatch.setattr(bridge, "send_group_msg", send)
    assert asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value, opportunity=False)))["replied"]


def test_recall_clears_only_affected_group_exit(monkeypatch):
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    key = bridge.speech_group_hash(GROUP)
    other = bridge.speech_group_hash(7)
    state.set(key, 10, now=bridge.time.time())
    state.set(other, 10, now=bridge.time.time())
    asyncio.run(bridge.process_onebot_event({
        "post_type": "notice", "notice_type": "group_recall",
        "group_id": GROUP, "message_id": 771, "user_id": 111,
    }))
    assert not state.active(key, now=bridge.time.time())
    assert state.active(other, now=bridge.time.time())


def test_disabled_recall_does_not_collect_group_timestamps(monkeypatch):
    bridge = configure(monkeypatch, enabled=False)
    state = install_state(monkeypatch, bridge)
    asyncio.run(bridge.process_onebot_event({
        "post_type": "notice", "notice_type": "group_recall",
        "group_id": GROUP, "message_id": 771, "user_id": 111,
    }))
    assert not state._until and not state._cleared_at


def test_exit_logs_are_content_safe_after_real_sanitizers(monkeypatch):
    bridge = configure(monkeypatch)
    logged, stats = [], []
    monkeypatch.setattr(bridge.logging_utils, "log", lambda obj, **kwargs: logged.append(obj))
    monkeypatch.setattr(bridge, "runtime_stat", lambda name, **fields:
        stats.append(bridge.runtime_stats.sanitize_stat_fields(name, fields)))
    bridge.record_speech_opt_out(GROUP, "set")
    bridge.record_speech_opt_out(GROUP, "skip")
    assert len(logged) == len(stats) == 2
    assert all(set(row) == {"type", "group_hash", "count"} for row in logged)
    assert all(set(row) == {"type", "stat", "group_hash", "count"} for row in stats)
    assert str(GROUP) not in json.dumps([logged, stats])
    assert logged[0]["group_hash"] == stats[0]["group_hash"]


def test_new_exit_during_quote_fallback_revokes_current_statement_exemption(monkeypatch):
    bridge, value = prepare(monkeypatch, quote=True)
    state = install_state(monkeypatch, bridge)
    original_generate = bridge.generate_direct_agent_reply
    key = bridge.speech_group_hash(GROUP)

    async def generate(*args, **kwargs):
        result, search = await original_generate(*args, **kwargs)
        result["_speech_opt_out_until"] = state.set(key, 10, now=bridge.time.time())
        return result, search

    sent = []

    async def send(*args):
        sent.append(args)
        state.set(key, 20, now=bridge.time.time())
        return {"status": "failed", "retcode": 1200}

    monkeypatch.setattr(bridge, "generate_direct_agent_reply", generate)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert result["ignored"] == "speech_opt_out" and len(sent) == 1


def test_queued_optional_work_does_not_generate_after_another_exit(monkeypatch):
    bridge, value = prepare(monkeypatch)
    state = install_state(monkeypatch, bridge)
    state.set(bridge.speech_group_hash(GROUP), 10, now=bridge.time.time())

    async def forbidden(*args, **kwargs):
        pytest.fail("queued optional work must recheck withdrawal before generation")

    monkeypatch.setattr(bridge, "generate_direct_agent_reply", forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert result["ignored"] == "speech_opt_out"


@pytest.mark.parametrize("kind", ["self", "all", "other", "embedded"])
def test_non_obligatory_mentions_cannot_clear_withdrawal(monkeypatch, kind):
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    key = bridge.speech_group_hash(GROUP)
    state.set(key, 10, now=bridge.time.time())
    value = event(actual_at=kind == "self")
    if kind == "self":
        value["user_id"] = value["self_id"]
    elif kind in {"all", "other"}:
        value["message"].append({"type": "at", "data": {"qq": "all" if kind == "all" else "222"}})
    else:
        value["message"] = [{"type": "text", "data": {"text": "esti，文字里的@esti"}}]
    bridge.resume_speech_on_at(value)
    assert state.active(key, now=bridge.time.time())
