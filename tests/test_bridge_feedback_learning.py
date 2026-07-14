import asyncio
import importlib.util
import threading
import time
from pathlib import Path
from types import SimpleNamespace

from qq_hermes_bridge import style_learning


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge():
    spec = importlib.util.spec_from_file_location("bridge_feedback_test", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def configure(bridge, tmp_path, *, mode=style_learning.FeedbackMode.OBSERVE):
    group_id = 975688631
    policy = style_learning.StyleLearningPolicy(
        min_samples=2,
        min_distinct_speakers=2,
        confidence_threshold=0.5,
        user_min_samples=2,
        user_min_span_seconds=60,
        user_confidence_threshold=0.5,
    )
    feedback_policy = style_learning.FeedbackPolicy(
        pending_ttl_seconds=60,
        max_pending=8,
        bot_origin_window_seconds=10,
        echo_adoption_ttl_seconds=100,
        repair_threshold=2,
        ambiguous_min_distinct_speakers=2,
    )
    bridge.STYLE_LEARNING_POLICY = policy
    bridge.FEEDBACK_LEARNING_POLICY = feedback_policy
    bridge.STYLE_LEARNING_SERVICE = style_learning.GroupStyleLearningService(
        tmp_path,
        policy=policy,
        default_mode=style_learning.LearningMode.INJECT,
        default_user_mode=style_learning.LearningMode.INJECT,
        default_feedback_mode=mode,
        feedback_policy=feedback_policy,
    )
    bridge.PENDING_FEEDBACK_TRACKER = style_learning.PendingFeedbackTracker(feedback_policy)
    bridge.BOT_ORIGIN_LEDGER = style_learning.BotOriginLedger(feedback_policy)
    bridge._STYLE_LEARNING_SPEAKER_SECRET = b"feedback-test-secret-material-32"
    bridge._feedback_learning_tasks.clear()
    bridge._feedback_learning_workers.clear()
    bridge._style_learning_card_cache.clear()
    bridge._style_learning_card_cached_at.clear()
    bridge._user_style_card_cache.clear()
    bridge._user_style_card_cached_at.clear()
    for name in bridge._feedback_counters:
        bridge._feedback_counters[name] = 0
    return group_id


def reply_event(group_id, user_id, message_id, reply_id, text):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": 3975680980,
        "message_id": message_id,
        "message": [
            {"type": "reply", "data": {"id": str(reply_id), "qq": "3975680980"}},
            {"type": "text", "data": {"text": text}},
        ],
    }


def application_trace(bridge, group_id, user_id):
    return bridge.style_application_trace(
        group_card=style_learning.StyleCard(
            "这个群偏好短句。",
            active=True,
            qualified_signal_count=1,
            applied_features=(("message_length", "short"),),
        ),
        user_card=style_learning.UserStyleCard(
            "直接说重点。",
            preferences=(("directness", "direct"),),
            active=True,
            qualified_signal_count=1,
        ),
        session_card=bridge.session_rhythm.SessionStyleCard(),
        route="direct",
        user_key=bridge.style_learning_speaker_key(group_id, user_id),
    )


def direct_event(group_id, user_id=111, message_id=8001, text="Esti 说一句"):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": 3975680980,
        "message_id": message_id,
        "sender": {"nickname": "群友"},
        "message": [
            {"type": "at", "data": {"qq": "3975680980"}},
            {"type": "text", "data": {"text": text}},
        ],
    }


def test_sent_interaction_then_positive_reply_is_observed_without_content(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    user_id = 111
    trace = application_trace(bridge, group_id, user_id)

    async def scenario():
        assert bridge.register_sent_feedback_interaction(
            group_id,
            user_id=user_id,
            data={"status": "ok", "data": {"message_id": 9001}},
            trace=trace,
            outbound_text="短句",
        )
        status = bridge.schedule_feedback_for_inbound_event(
            group_id,
            reply_event(group_id, user_id, 9002, 9001, "这样挺好，谢了"),
            "这样挺好，谢了",
            direct_to_bot=True,
        )
        assert status == "queued"
        await bridge.wait_feedback_learning_tasks(timeout_seconds=2)

    asyncio.run(scenario())
    diagnostics = bridge.STYLE_LEARNING_SERVICE.repository_for_group(group_id).feedback_diagnostics()
    assert diagnostics["positive_count"] >= 1
    rendered = repr(bridge._feedback_counters)
    assert "这样挺好" not in rendered
    assert "9001" not in rendered


def test_unrelated_third_party_event_cannot_update_pending_interaction(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    trace = application_trace(bridge, group_id, 111)
    assert bridge.register_sent_feedback_interaction(
        group_id,
        user_id=111,
        data={"status": "ok", "data": {"message_id": 9001}},
        trace=trace,
        outbound_text="短句",
    )
    event = reply_event(group_id, 222, 9002, 9999, "说得好")
    assert bridge.schedule_feedback_for_inbound_event(group_id, event, "说得好", direct_to_bot=False) == "unrelated"
    assert bridge.STYLE_LEARNING_SERVICE.repository_for_group(group_id).feedback_diagnostics()["event_count"] == 0


def test_ordinary_same_user_message_is_not_attached_to_latest_pending_reply(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    trace = application_trace(bridge, group_id, 111)
    assert bridge.register_sent_feedback_interaction(
        group_id,
        user_id=111,
        data={"status": "ok", "data": {"message_id": 9001}},
        trace=trace,
        outbound_text="短句",
    )
    ordinary = direct_event(group_id, user_id=111, message_id=9002, text="这个方案不错")
    ordinary["message"] = [{"type": "text", "data": {"text": "这个方案不错"}}]

    assert bridge.schedule_feedback_for_inbound_event(
        group_id,
        ordinary,
        "这个方案不错",
        direct_to_bot=False,
    ) == "unrelated"


def test_third_party_reply_can_affect_group_trace_but_not_original_user_preferences(tmp_path, monkeypatch):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    trace = application_trace(bridge, group_id, 111)
    assert bridge.register_sent_feedback_interaction(
        group_id,
        user_id=111,
        data={"status": "ok", "data": {"message_id": 9001}},
        trace=trace,
        outbound_text="短句",
    )
    captured = []
    monkeypatch.setattr(
        bridge,
        "schedule_feedback_update",
        lambda group_id, **kwargs: captured.append((group_id, kwargs)) or "queued",
    )

    status = bridge.schedule_feedback_for_inbound_event(
        group_id,
        reply_event(group_id, 222, 9002, 9001, "说得好"),
        "说得好",
        direct_to_bot=False,
    )

    assert status == "queued"
    assert captured[0][1]["trace"].group_features == trace.group_features
    assert captured[0][1]["trace"].user_preferences == ()


def test_delete_notice_is_tied_to_exact_pending_bot_message(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    trace = application_trace(bridge, group_id, 111)

    async def scenario():
        bridge.register_sent_feedback_interaction(
            group_id,
            user_id=111,
            data={"status": "ok", "data": {"message_id": 9001}},
            trace=trace,
            outbound_text="短句",
        )
        assert bridge.schedule_feedback_for_delete_notice({
            "post_type": "notice", "notice_type": "group_recall",
            "group_id": group_id, "message_id": 9001,
        }) == "queued"
        await bridge.wait_feedback_learning_tasks(timeout_seconds=2)

    asyncio.run(scenario())
    diagnostics = bridge.STYLE_LEARNING_SERVICE.repository_for_group(group_id).feedback_diagnostics()
    assert diagnostics["negative_count"] >= 1


def test_bot_origin_token_is_held_then_independently_adopted(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path, mode=style_learning.FeedbackMode.APPLY)
    trace = application_trace(bridge, group_id, 111)
    assert bridge.register_sent_feedback_interaction(
        group_id,
        user_id=111,
        data={"status": "ok", "data": {"message_id": 9001}},
        trace=trace,
        outbound_text="好家伙，这也行",
    )
    held = bridge.style_observation_without_bot_echo(group_id, 111, "好家伙，这也行")
    assert held is not None
    assert "好家伙" not in held.discourse_tokens
    assert bridge._feedback_counters["echo_held"] >= 1


def test_runtime_echo_adoption_requires_two_speakers_after_bot_window(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path, mode=style_learning.FeedbackMode.APPLY)
    base = time.monotonic()
    clock = [base]
    bridge.BOT_ORIGIN_LEDGER = style_learning.BotOriginLedger(
        bridge.FEEDBACK_LEARNING_POLICY,
        monotonic=lambda: clock[0],
    )
    trace = application_trace(bridge, group_id, 111)
    assert bridge.register_sent_feedback_interaction(
        group_id,
        user_id=111,
        data={"status": "ok", "data": {"message_id": 9001}},
        trace=trace,
        outbound_text="好家伙，这也行",
    )

    clock[0] = base + bridge.FEEDBACK_LEARNING_POLICY.bot_origin_window_seconds + 1
    first = bridge.style_observation_without_bot_echo(group_id, 222, "好家伙，这也行")
    second = bridge.style_observation_without_bot_echo(group_id, 333, "好家伙，这也行")

    assert first is not None and "好家伙" not in first.discourse_tokens
    assert second is not None and "好家伙" in second.discourse_tokens
    assert bridge.BOT_ORIGIN_LEDGER.diagnostics()["adopted_count"] >= 1


def test_observe_mode_records_echo_diagnostics_without_changing_observation(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path, mode=style_learning.FeedbackMode.OBSERVE)
    trace = application_trace(bridge, group_id, 111)
    assert bridge.register_sent_feedback_interaction(
        group_id,
        user_id=111,
        data={"status": "ok", "data": {"message_id": 9001}},
        trace=trace,
        outbound_text="好家伙，这也行",
    )

    observed = bridge.style_observation_without_bot_echo(group_id, 111, "好家伙，这也行")

    assert observed is not None
    assert "好家伙" in observed.discourse_tokens
    assert bridge._feedback_counters["echo_held"] >= 1


def test_current_explicit_user_override_is_not_written_into_feedback_trace(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    card = style_learning.UserStyleCard(
        "这次直接说。",
        preferences=(("directness", "direct"),),
        active=True,
        qualified_signal_count=0,
        current_override_count=1,
    )

    trace = bridge.style_application_trace(
        group_card=style_learning.StyleCard(),
        user_card=card,
        session_card=bridge.session_rhythm.SessionStyleCard(),
        route="direct",
        user_key=bridge.style_learning_speaker_key(group_id, 111),
    )

    assert trace.user_preferences == ()


def test_feedback_task_failure_is_queued_without_blocking_caller(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)

    class BrokenService:
        def feedback_mode_for_group(self, _group_id):
            return style_learning.FeedbackMode.OBSERVE

        def process_feedback(self, *_args, **_kwargs):
            time.sleep(0.05)
            raise RuntimeError("private failure detail")

    bridge.STYLE_LEARNING_SERVICE = BrokenService()
    trace = application_trace(bridge, group_id, 111)
    signal = style_learning.FeedbackSignal(
        style_learning.FeedbackSignalKind.EXPLICIT_APPROVAL,
        style_learning.FeedbackPolarity.POSITIVE,
        style_learning.FeedbackStrength.HIGH,
    )

    async def scenario():
        started = time.monotonic()
        status = bridge.schedule_feedback_update(
            group_id,
            event_key="a" * 32,
            speaker_key="b" * 32,
            signal=signal,
            trace=trace,
        )
        elapsed = time.monotonic() - started
        assert status == "queued"
        assert elapsed < 0.03
        await bridge.wait_feedback_learning_tasks(timeout_seconds=1)

    asyncio.run(scenario())
    assert bridge._feedback_counters["error"] >= 1
    assert "private failure detail" not in repr(bridge._feedback_counters)


def test_successful_apply_invalidates_group_and_user_caches_after_exact_update(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path, mode=style_learning.FeedbackMode.APPLY)
    user_key = bridge.style_learning_speaker_key(group_id, 111)

    class AppliedService:
        def feedback_mode_for_group(self, _group_id):
            return style_learning.FeedbackMode.APPLY

        def process_feedback(self, *_args, **_kwargs):
            return style_learning.FeedbackResult(
                style_learning.FeedbackResultStatus.APPLIED,
                style_learning.FeedbackSignalKind.EXPLICIT_APPROVAL,
                update_count=1,
                applied_count=1,
            )

    bridge.STYLE_LEARNING_SERVICE = AppliedService()
    bridge._style_learning_card_cache[group_id] = style_learning.StyleCard(
        "旧群卡",
        active=True,
        qualified_signal_count=1,
        applied_features=(("message_length", "short"),),
    )
    bridge._style_learning_card_cached_at[group_id] = time.monotonic()
    bridge._user_style_card_cache[(group_id, user_key)] = style_learning.UserStyleCard(
        "旧用户卡",
        preferences=(("directness", "direct"),),
        active=True,
        qualified_signal_count=1,
    )
    bridge._user_style_card_cached_at[(group_id, user_key)] = time.monotonic()
    signal = style_learning.FeedbackSignal(
        style_learning.FeedbackSignalKind.EXPLICIT_APPROVAL,
        style_learning.FeedbackPolarity.POSITIVE,
        style_learning.FeedbackStrength.HIGH,
    )
    current_trace = application_trace(bridge, group_id, 111)

    async def scenario():
        assert bridge.schedule_feedback_update(
            group_id,
            event_key="a" * 32,
            speaker_key=user_key,
            signal=signal,
            trace=current_trace,
        ) == "queued"
        await bridge.wait_feedback_learning_tasks(timeout_seconds=1)

    asyncio.run(scenario())

    assert group_id in bridge._style_learning_dirty_groups
    assert (group_id, user_key) in bridge._user_style_dirty_keys
    assert group_id not in bridge._style_learning_card_cache
    assert (group_id, user_key) not in bridge._user_style_card_cache


def test_feedback_task_cap_and_shutdown_cancellation_are_bounded(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    release = threading.Event()

    class SlowService:
        def feedback_mode_for_group(self, _group_id):
            return style_learning.FeedbackMode.OBSERVE

        def process_feedback(self, *_args, **_kwargs):
            release.wait(timeout=1)
            return style_learning.FeedbackResult(style_learning.FeedbackResultStatus.OBSERVED)

    bridge.STYLE_LEARNING_SERVICE = SlowService()
    bridge.FEEDBACK_LEARNING_MAX_PENDING_TASKS = 1
    trace = application_trace(bridge, group_id, 111)
    signal = style_learning.FeedbackSignal(
        style_learning.FeedbackSignalKind.EXPLICIT_APPROVAL,
        style_learning.FeedbackPolarity.POSITIVE,
        style_learning.FeedbackStrength.HIGH,
    )

    async def scenario():
        first = bridge.schedule_feedback_update(
            group_id, event_key="a" * 32, speaker_key="b" * 32,
            signal=signal, trace=trace,
        )
        await asyncio.sleep(0)
        second = bridge.schedule_feedback_update(
            group_id, event_key="c" * 32, speaker_key="d" * 32,
            signal=signal, trace=trace,
        )
        await bridge.wait_feedback_learning_tasks(timeout_seconds=0.01)
        worker_count = len(bridge._feedback_learning_workers)
        release.set()
        await bridge.wait_feedback_learning_tasks(timeout_seconds=1)
        return first, second, worker_count

    first, second, worker_count = asyncio.run(scenario())

    assert first == "queued"
    assert second == "busy"
    assert worker_count == 1
    assert not bridge._feedback_learning_tasks
    assert not bridge._feedback_learning_workers
    assert bridge._feedback_counters["busy"] >= 1


def test_disabled_mode_keeps_no_pending_feedback_state(tmp_path):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path, mode=style_learning.FeedbackMode.DISABLED)
    trace = application_trace(bridge, group_id, 111)
    assert bridge.register_sent_feedback_interaction(
        group_id,
        user_id=111,
        data={"status": "ok", "data": {"message_id": 9001}},
        trace=trace,
        outbound_text="短句",
    ) is False
    assert bridge.PENDING_FEEDBACK_TRACKER.diagnostics()["pending_count"] == 0


def test_feedback_trace_is_internal_and_disabled_rollback_is_byte_identical(tmp_path, monkeypatch):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    bridge.NATURALNESS_GUARD_ENABLED = False
    mode = [style_learning.FeedbackMode.OBSERVE]
    monkeypatch.setattr(bridge, "feedback_mode_for_group", lambda _group_id: mode[0])

    direct = direct_event(group_id)
    observed_direct = bridge.build_prompt(direct, "说一句")
    assert type(direct.get("_style_application_trace")) is style_learning.StyleApplicationTrace
    mode[0] = style_learning.FeedbackMode.DISABLED
    disabled_direct = bridge.build_prompt(direct, "说一句")
    assert str(disabled_direct) == str(observed_direct)
    assert "_style_application_trace" not in direct

    proactive = {
        "post_type": "message", "message_type": "group", "group_id": group_id,
        "user_id": 222, "self_id": 3975680980,
        "sender": {"nickname": "另一位群友"},
        "message": [{"type": "text", "data": {"text": "这波有点离谱"}}],
    }
    mode[0] = style_learning.FeedbackMode.APPLY
    observed_proactive = bridge.build_proactive_prompt(proactive, ["heat:activity"])
    assert type(proactive.get("_style_application_trace")) is style_learning.StyleApplicationTrace
    mode[0] = style_learning.FeedbackMode.DISABLED
    disabled_proactive = bridge.build_proactive_prompt(proactive, ["heat:activity"])
    assert str(disabled_proactive) == str(observed_proactive)
    assert "_style_application_trace" not in proactive


def test_successful_direct_send_registers_pending_trace_and_guard_feedback(tmp_path, monkeypatch):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    bridge.NATURALNESS_GUARD_ENABLED = False
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    event = direct_event(group_id)
    feedback_calls = []

    async def fake_search(_group_id, _text):
        return {
            "status": "not_required", "duration_ms": 0,
            "context": "状态：本次问题无需联网搜索。不要声称搜索过。",
            "decision": SimpleNamespace(action="answer"),
        }

    async def fake_send(_group_id, _message, **_kwargs):
        return {"status": "ok", "data": {"message_id": 9001}}, False

    monkeypatch.setattr(bridge, "orchestrate_direct_search", fake_search)
    monkeypatch.setattr(
        bridge,
        "generate_direct_reply",
        lambda *_args, **_kwargs: {
            "ok": True, "generation_failed": False, "reply": "好家伙，这也行",
            "guard_reason": "report_framing", "guard_action": "retry",
        },
    )
    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", fake_send)
    monkeypatch.setattr(
        bridge,
        "schedule_feedback_update",
        lambda group_id, **kwargs: feedback_calls.append((group_id, kwargs)) or "queued",
    )

    result = asyncio.run(bridge.process_direct_reply_intent(
        group_id,
        {"kind": "direct", "event": event, "user_text": "Esti 说一句", "trigger": "at"},
    ))

    assert result["replied"] is True
    assert bridge.PENDING_FEEDBACK_TRACKER.diagnostics()["pending_count"] == 1
    pending = bridge.PENDING_FEEDBACK_TRACKER.match(
        group_key=bridge.feedback_opaque_key(group_id, "group"),
        reply_key=bridge.feedback_opaque_key(group_id, "reply", "9001"),
    )
    assert type(pending) is style_learning.PendingInteraction
    assert pending.trace.route == "direct"
    assert pending.trace.guard_action == "retry"
    assert len(feedback_calls) == 1
    assert feedback_calls[0][1]["signal"].kind is style_learning.FeedbackSignalKind.NATURALNESS_REPAIR


def test_successful_proactive_send_registers_pending_trace(tmp_path, monkeypatch):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    bridge.NATURALNESS_GUARD_ENABLED = False
    bridge.REPLY_STRATEGY = "legacy"
    event = {
        "post_type": "message", "message_type": "group", "group_id": group_id,
        "user_id": 222, "self_id": 3975680980,
        "sender": {"nickname": "群友"},
        "message": [{"type": "text", "data": {"text": "今天群里挺热闹"}}],
    }

    async def fake_search(_group_id, _text, *, route):
        assert route == "proactive"
        return {
            "status": "not_required", "duration_ms": 0,
            "context": "状态：本次主动候选无需联网搜索。不要声称搜索过。",
            "decision": SimpleNamespace(action="answer"),
        }

    async def fake_send(_group_id, _message, **_kwargs):
        return {"status": "ok", "data": {"message_id": 9101}}, False

    monkeypatch.setattr(bridge, "proactive_queue_skip_reason", lambda *_args, **_kwargs: "")
    monkeypatch.setattr(
        bridge, "revalidate_proactive_score",
        lambda _group_id, proactive, _now=None: {**proactive, "should_trigger": True, "blocked": ""},
    )
    monkeypatch.setattr(bridge, "orchestrate_search", fake_search)
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *_args, **_kwargs: "这群今天确实挺热闹")
    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", fake_send)

    result = asyncio.run(bridge.process_proactive_reply_intent(
        group_id,
        {"kind": "proactive", "event": event, "proactive": {"score": 90, "reasons": ["heat:activity"]}},
    ))

    assert result["proactive_replied"] is True
    pending = bridge.PENDING_FEEDBACK_TRACKER.match(
        group_key=bridge.feedback_opaque_key(group_id, "group"),
        reply_key=bridge.feedback_opaque_key(group_id, "reply", "9101"),
    )
    assert type(pending) is style_learning.PendingInteraction
    assert pending.trace.route == "proactive"
    assert pending.trace.user_key == ""


def test_onebot_reply_event_classifies_tied_feedback_before_routing(tmp_path, monkeypatch):
    bridge = load_bridge()
    group_id = configure(bridge, tmp_path)
    user_id = 111
    trace = application_trace(bridge, group_id, user_id)
    assert bridge.register_sent_feedback_interaction(
        group_id,
        user_id=user_id,
        data={"status": "ok", "data": {"message_id": 9201}},
        trace=trace,
        outbound_text="短句",
    )
    event = reply_event(group_id, user_id, 9202, 9201, "这样挺好")

    class FakeRequest:
        headers = {}

        async def json(self):
            return event

    monkeypatch.setattr(bridge, "require_inbound_auth", lambda _req: None)
    monkeypatch.setattr(bridge, "schedule_user_style_learning_for_event", lambda *_args, **_kwargs: "disabled")
    monkeypatch.setattr(bridge, "schedule_direct_ocr_for_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "select_direct_route_action", lambda *_args, **_kwargs: {"ok": True, "ignored": "test"})

    async def scenario():
        response = await bridge.onebot_event(FakeRequest())
        await bridge.wait_feedback_learning_tasks(timeout_seconds=2)
        return response

    response = asyncio.run(scenario())

    assert response["ignored"] == "test"
    diagnostics = bridge.STYLE_LEARNING_SERVICE.repository_for_group(group_id).feedback_diagnostics()
    assert diagnostics["positive_count"] >= 1
