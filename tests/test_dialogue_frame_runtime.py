import asyncio
from collections import deque
import importlib.util
from pathlib import Path


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module(name="bridge_under_test_dialogue_frame"):
    spec = importlib.util.spec_from_file_location(name, BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def direct_event(*, text="PRIVATE FINAL", message_id=42):
    return {
        "group_id": 123,
        "user_id": 456,
        "self_id": 789,
        "message_id": message_id,
        "time": 1_700_000_000,
        "sender": {"nickname": "PRIVATE SENDER"},
        "message": [{"type": "text", "data": {"text": text}}],
    }


def configure_direct_success(bridge, monkeypatch, calls):
    monkeypatch.setattr(bridge, "OCR_INCLUDE_IN_PROMPT", False)
    monkeypatch.setattr(bridge, "REPLY_PREFIX", "")
    monkeypatch.setattr(bridge, "DIRECT_STRONG_MODEL_ALIAS", "")
    monkeypatch.setattr(bridge, "remember_bot_pending_reply", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "replace_last_bot_pending_reply", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "mark_user_replied", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        bridge,
        "content_analysis_log",
        lambda *args, **kwargs: calls["analysis"].append((args, kwargs)),
    )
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
        calls["search"].append((group_id, text))
        return {"status": "not_required", "duration_ms": 0, "context": ""}

    async def fake_send(group_id, message, once=False):
        calls["send"].append((group_id, message, once))
        return {"ok": True}, False

    def fake_prompt(event, user_text, media_context, external_search_context):
        calls["prompt"].append(
            (event, user_text, media_context, external_search_context)
        )
        return "PRIVATE COMPILED PROMPT"

    def fake_generate(prompt, group_id, strong=False):
        calls["generate"].append((prompt, group_id, strong))
        return {
            "ok": True,
            "generation_failed": False,
            "reply": "visible answer",
            "guard_action": "none",
            "guard_reason": "none",
        }

    monkeypatch.setattr(bridge, "orchestrate_direct_search", fake_search)
    monkeypatch.setattr(bridge, "search_fact_mode_for_result", lambda result: "normal")
    monkeypatch.setattr(bridge, "build_prompt", fake_prompt)
    monkeypatch.setattr(bridge, "direct_profile_for_intent", lambda *args, **kwargs: "standard")
    monkeypatch.setattr(bridge, "generate_direct_reply", fake_generate)
    monkeypatch.setattr(bridge, "search_result_has_usable_evidence", lambda result: False)
    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", fake_send)
    monkeypatch.setattr(bridge, "send_group_msg_succeeded", lambda data: True)
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: calls["stats"].append({"stat": stat, **fields}),
    )


def new_calls():
    return {
        "analysis": [],
        "search": [],
        "prompt": [],
        "generate": [],
        "send": [],
        "stats": [],
        "build": [],
    }


def test_application_context_ports_resolve_current_bridge_globals(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_dialogue_frame_dynamic")
    app = bridge.runtime_dialogue_application_context()

    monkeypatch.setattr(
        bridge,
        "message_to_text",
        lambda message, include_at=True: f"dynamic:{include_at}:{message}",
    )
    monkeypatch.setattr(bridge, "group_id_from_event", lambda event, default=None: 909)
    monkeypatch.setattr(
        bridge,
        "recent_messages_for_group",
        lambda group_id: deque(({"user_id": group_id, "name": "n", "text": "t"},)),
    )

    assert app.message_to_text("payload", False) == "dynamic:False:payload"
    assert app.group_id_from_event({}) == 909
    assert list(app.recent_messages_for_group(7))[0]["user_id"] == 7


def test_runtime_builder_copies_final_event_and_exact_text_projections(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_dialogue_frame_builder")
    event = direct_event()
    recent = deque(
        ({"user_id": 1, "name": "PRIVATE OLD", "text": "PRIVATE OLD TEXT"},)
    )
    monkeypatch.setattr(bridge, "recent_messages_for_group", lambda _group_id: recent)
    intent = {"event": event}

    frame = bridge.build_runtime_conversation_frame(
        intent,
        route=bridge.dialogue_frame.DialogueRoute.DIRECT,
        trigger="reply_to_bot",
        current_user_text="PRIVATE CURRENT",
        prompt_user_text="PRIVATE PROMPT PROJECTION",
        search_user_text="PRIVATE SEARCH PROJECTION",
        base_context_text="PRIVATE BASE",
        initial_media_context="PRIVATE MEDIA",
        media_pending=True,
    )

    assert frame is intent["_conversation_frame"]
    assert frame.current.message_id == "42"
    assert frame.current_user_text == "PRIVATE CURRENT"
    assert frame.prompt_user_text == "PRIVATE PROMPT PROJECTION"
    assert frame.search_user_text == "PRIVATE SEARCH PROJECTION"
    assert frame.base_context_text == "PRIVATE BASE"
    assert frame.initial_media_state is bridge.dialogue_frame.Availability.AVAILABLE
    event["message_id"] = 999
    recent[0]["text"] = "MUTATED"
    assert frame.current.message_id == "42"
    assert frame.recent_turns[0].text == "PRIVATE OLD TEXT"


def test_direct_entry_builds_once_after_coalescing_without_changing_calls(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_dialogue_frame_direct")
    calls = new_calls()
    configure_direct_success(bridge, monkeypatch, calls)
    original_builder = bridge.build_runtime_conversation_frame

    def observe_builder(intent, **kwargs):
        calls["build"].append((intent.get("event"), dict(kwargs)))
        return original_builder(intent, **kwargs)

    monkeypatch.setattr(bridge, "build_runtime_conversation_frame", observe_builder)
    event = direct_event(text="PRIVATE FINAL", message_id=99)
    intent = {
        "event": event,
        "user_text": "PRIVATE FINAL",
        "trigger": "at",
        "base_context_text": "PRIVATE FINAL BASE",
        "_coalesced_items": [
            {"user_text": "PRIVATE FIRST"},
            {"user_text": "PRIVATE FINAL"},
        ],
        "_coalesced_count": 2,
        "_perf_interaction_id": "f" * 20,
    }
    expected_prompt = bridge.reply_queue.coalesced_user_text_for_prompt(
        intent,
        default="PRIVATE FINAL",
    )
    expected_search = bridge.reply_queue.coalesced_user_text_for_search(
        intent,
        default="PRIVATE FINAL",
    )

    result = asyncio.run(bridge.process_direct_reply_intent(123, intent))

    assert result == {
        "ok": True,
        "replied": True,
        "trigger": "at",
        "queue_remaining": 0,
    }
    assert len(calls["build"]) == 1
    built_event, build_kwargs = calls["build"][0]
    assert built_event is event
    assert build_kwargs["current_user_text"] == "PRIVATE FINAL"
    assert build_kwargs["prompt_user_text"] == expected_prompt
    assert build_kwargs["search_user_text"] == expected_search
    assert build_kwargs["base_context_text"] == "PRIVATE FINAL BASE"
    frame = intent["_conversation_frame"]
    assert frame.current.message_id == "99"
    assert frame.prompt_user_text == expected_prompt
    assert frame.search_user_text == expected_search
    assert calls["prompt"][0][0]["_conversation_frame"] is frame
    assert calls["search"] == [(123, expected_search)]
    assert calls["prompt"][0][1:] == (
        expected_prompt,
        "（当前消息没有图片识别结果）",
        "",
    )
    assert calls["generate"] == [("PRIVATE COMPILED PROMPT", 123, False)]
    assert calls["send"] == [(123, "[CQ:reply,id=99]visible answer", True)]
    assert "_conversation_frame" not in repr(calls["analysis"])
    assert "_conversation_frame" not in repr(calls["stats"])


def test_pure_builder_failure_is_fail_open_for_direct_reply(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_dialogue_frame_fail_open")
    calls = new_calls()
    configure_direct_success(bridge, monkeypatch, calls)
    attempts = []

    def fail(*args, **kwargs):
        attempts.append((args, kwargs))
        raise RuntimeError("PRIVATE FRAME FAILURE")

    monkeypatch.setattr(bridge.dialogue_frame, "build_conversation_frame", fail)
    intent = {
        "event": direct_event(message_id=77),
        "user_text": "PRIVATE FINAL",
        "trigger": "at",
        "_conversation_frame": object(),
        "_perf_interaction_id": "e" * 20,
    }

    result = asyncio.run(bridge.process_direct_reply_intent(123, intent))

    assert len(attempts) == 1
    assert "_conversation_frame" not in intent
    assert result == {
        "ok": True,
        "replied": True,
        "trigger": "at",
        "queue_remaining": 0,
    }
    assert calls["search"] == [(123, "PRIVATE FINAL")]
    assert calls["prompt"][0][1] == "PRIVATE FINAL"
    assert calls["generate"] == [("PRIVATE COMPILED PROMPT", 123, False)]
    assert calls["send"] == [(123, "[CQ:reply,id=77]visible answer", True)]


def test_hostile_observer_inputs_do_not_escape_before_fail_open(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_dialogue_frame_hostile")
    calls = []

    class Hostile:
        def __str__(self):
            calls.append("str")
            raise AssertionError("str must not run")

        def __bool__(self):
            calls.append("bool")
            raise AssertionError("bool must not run")

    intent = {"event": direct_event(), "_conversation_frame": object()}
    assert bridge.build_runtime_conversation_frame(
        intent,
        route=bridge.dialogue_frame.DialogueRoute.DIRECT,
        trigger=Hostile(),
        current_user_text="safe",
        prompt_user_text="safe",
        search_user_text="safe",
        base_context_text=Hostile(),
    ) is None
    assert "_conversation_frame" not in intent
    assert calls == []


def test_invalid_event_clears_a_stale_private_frame():
    bridge = load_bridge_module("bridge_under_test_dialogue_frame_stale")
    intent = {"event": object(), "_conversation_frame": object()}

    assert bridge.build_runtime_conversation_frame(
        intent,
        route=bridge.dialogue_frame.DialogueRoute.DIRECT,
        trigger="at",
    ) is None
    assert "_conversation_frame" not in intent


def test_proactive_entry_attempts_one_frame_before_queue_skip(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_dialogue_frame_proactive")
    attempts = []
    original_builder = bridge.dialogue_frame.build_conversation_frame

    def observe(*args, **kwargs):
        attempts.append((args, kwargs))
        return original_builder(*args, **kwargs)

    monkeypatch.setattr(bridge.dialogue_frame, "build_conversation_frame", observe)
    monkeypatch.setattr(bridge, "proactive_queue_skip_reason", lambda *args, **kwargs: "stale")
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "increment_runtime_counter", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *args, **kwargs: None)
    event = direct_event(text="PRIVATE PROACTIVE")
    intent = {
        "event": event,
        "proactive": {"score": 10.0, "reasons": ["burst"]},
        "_perf_interaction_id": "d" * 20,
    }

    result = asyncio.run(bridge.process_proactive_reply_intent(123, intent))

    assert len(attempts) == 1
    assert intent["_conversation_frame"].route is bridge.dialogue_frame.DialogueRoute.PROACTIVE
    assert intent["_conversation_frame"].current.text_without_mentions == "PRIVATE PROACTIVE"
    assert result["ignored"] == "stale"


def test_direct_planner_shadow_observes_once_before_search_without_call_drift(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_dialogue_planner_direct")
    calls = new_calls()
    configure_direct_success(bridge, monkeypatch, calls)
    order = []

    class Observer:
        def observe(self, *, group_id, frame):
            order.append(("observe", group_id, frame))
            return frame

        def record_error(self):
            order.append(("error",))

    original_search = bridge.orchestrate_direct_search

    async def ordered_search(group_id, text):
        assert order and order[0][0] == "observe"
        order.append(("search", group_id, text))
        return await original_search(group_id, text)

    monkeypatch.setattr(bridge, "DIALOGUE_PLANNER_SHADOW", Observer())
    monkeypatch.setattr(bridge, "orchestrate_direct_search", ordered_search)
    intent = {
        "event": direct_event(text="PRIVATE FINAL", message_id=201),
        "user_text": "PRIVATE FINAL",
        "trigger": "at",
        "_perf_interaction_id": "a" * 20,
    }

    result = asyncio.run(bridge.process_direct_reply_intent(123, intent))

    assert result == {
        "ok": True,
        "replied": True,
        "trigger": "at",
        "queue_remaining": 0,
    }
    assert [item[0] for item in order] == ["observe", "search"]
    assert order[0][1] == 123
    assert order[0][2] is intent["_conversation_frame"]
    assert calls["prompt"][0][1] == "PRIVATE FINAL"
    assert calls["generate"] == [("PRIVATE COMPILED PROMPT", 123, False)]
    assert calls["send"] == [(123, "[CQ:reply,id=201]visible answer", True)]


def test_runtime_planner_shadow_failure_cannot_change_direct_reply(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_dialogue_planner_failure")
    calls = new_calls()
    configure_direct_success(bridge, monkeypatch, calls)

    class FailingObserver:
        def observe(self, **_kwargs):
            raise RuntimeError("PRIVATE OBSERVER FAILURE")

        def record_error(self):
            raise RuntimeError("PRIVATE ERROR CALLBACK FAILURE")

    monkeypatch.setattr(bridge, "DIALOGUE_PLANNER_SHADOW", FailingObserver())
    intent = {
        "event": direct_event(text="PRIVATE FINAL", message_id=202),
        "user_text": "PRIVATE FINAL",
        "trigger": "at",
        "_perf_interaction_id": "b" * 20,
    }

    result = asyncio.run(bridge.process_direct_reply_intent(123, intent))

    assert result["replied"] is True
    assert calls["search"] == [(123, "PRIVATE FINAL")]
    assert calls["prompt"][0][1] == "PRIVATE FINAL"
    assert calls["generate"] == [("PRIVATE COMPILED PROMPT", 123, False)]
    assert calls["send"] == [(123, "[CQ:reply,id=202]visible answer", True)]


def test_proactive_planner_shadow_observes_before_existing_queue_skip(monkeypatch):
    bridge = load_bridge_module("bridge_under_test_dialogue_planner_proactive")
    observed = []

    class Observer:
        def observe(self, *, group_id, frame):
            observed.append((group_id, frame))
            return frame

        def record_error(self):
            raise AssertionError("observer must not fail")

    monkeypatch.setattr(bridge, "DIALOGUE_PLANNER_SHADOW", Observer())
    monkeypatch.setattr(bridge, "proactive_queue_skip_reason", lambda *args, **kwargs: "stale")
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "increment_runtime_counter", lambda *args, **kwargs: None)
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *args, **kwargs: None)
    event = direct_event(text="PRIVATE PROACTIVE")
    intent = {
        "event": event,
        "proactive": {"score": 10.0, "reasons": ["burst"]},
        "_perf_interaction_id": "c" * 20,
    }

    result = asyncio.run(bridge.process_proactive_reply_intent(123, intent))

    assert len(observed) == 1
    assert observed[0][0] == 123
    assert observed[0][1] is intent["_conversation_frame"]
    assert result["ignored"] == "stale"
