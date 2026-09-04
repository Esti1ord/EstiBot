import ast
from collections import deque
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from qq_hermes_bridge import dialogue_frame


MODULE_PATH = Path(dialogue_frame.__file__)


def make_event():
    return {
        "group_id": 123,
        "user_id": 456,
        "self_id": 789,
        "message_id": 321,
        "time": 1_700_000_000.75,
        "message": [{"type": "text", "data": {"text": "PRIVATE RAW"}}],
    }


def make_app(*, recent=()):
    return dialogue_frame.ApplicationContext(
        message_to_text=lambda _message, include_at: (
            "PRIVATE WITH MENTION" if include_at else "PRIVATE WITHOUT MENTION"
        ),
        group_id_from_event=lambda event: event.get("group_id"),
        sender_name_from_event=lambda _event: "PRIVATE SENDER",
        message_id_from_event=lambda event: event.get("message_id"),
        reply_context_from_event=lambda _event: "PRIVATE QUOTE",
        segment_type_counts_from_event=lambda _event: {"text": 1, "image": 2},
        recent_messages_for_group=lambda _group_id: recent,
        is_bot_context_item=lambda item: item.get("role") == "bot",
        is_pending_bot_context_item=lambda item: item.get("role") == "pending",
        is_at_bot=lambda _event: True,
        is_reply_to_bot=lambda _event: False,
        is_name_mention=lambda _event: True,
        media_context_available=lambda value: value == "PRIVATE MEDIA",
        bot_id=789,
    )


def build_frame(*, app=None, event=None, **overrides):
    values = {
        "event": make_event() if event is None else event,
        "route": dialogue_frame.DialogueRoute.DIRECT,
        "trigger": "at",
        "current_user_text": "PRIVATE CURRENT",
        "prompt_user_text": "PRIVATE PROMPT PROJECTION",
        "search_user_text": "PRIVATE SEARCH PROJECTION",
        "base_context_text": "PRIVATE BASE",
        "initial_media_context": "PRIVATE MEDIA",
        "media_pending": False,
    }
    values.update(overrides)
    return dialogue_frame.build_conversation_frame(
        make_app() if app is None else app,
        **values,
    )


def test_frame_is_immutable_deterministic_bounded_and_copies_recent_context():
    recent = [
        {
            "user_id": index,
            "name": f"PRIVATE NAME {index}",
            "message_id": index + 1000,
            "text": f"PRIVATE TURN {index}" + ("x" * 3000),
            "role": "bot" if index == 29 else "human",
        }
        for index in range(30)
    ]
    first = build_frame(app=make_app(recent=recent))
    second = build_frame(app=make_app(recent=list(recent)))

    assert first == second
    assert first.schema_version == 1
    assert first.builder_version == "legacy_entry_v1"
    assert first.current.group_id == 123
    assert first.current.user_id == "456"
    assert first.current.event_time == 1_700_000_000
    assert tuple(item.segment_type for item in first.current.segment_types) == (
        "image",
        "text",
    )
    assert len(first.recent_turns) == dialogue_frame.MAX_RECENT_TURNS
    assert first.recent_turns[0].speaker_id == "6"
    assert first.recent_turns[-1].speaker_id == "29"
    assert len(first.recent_turns[-1].text) == dialogue_frame.MAX_CONTEXT_TURN_TEXT_CHARS
    assert first.recent_turns[-1].is_bot is True
    recent[-1]["text"] = "MUTATED AFTER BUILD"
    assert "MUTATED" not in first.recent_turns[-1].text

    with pytest.raises(FrozenInstanceError):
        first.trigger = "changed"
    with pytest.raises(FrozenInstanceError):
        first.current.user_id = "changed"


def test_repr_and_safe_summary_expose_only_fixed_content_free_fields():
    frame = build_frame(
        app=make_app(
            recent=(
                {
                    "user_id": "PRIVATE TURN ID",
                    "name": "PRIVATE TURN NAME",
                    "message_id": "PRIVATE TURN MESSAGE",
                    "text": "PRIVATE TURN TEXT",
                },
            )
        )
    )

    rendered = repr((frame, frame.current, frame.recent_turns, make_app()))
    for private in (
        "PRIVATE CURRENT",
        "PRIVATE PROMPT",
        "PRIVATE SEARCH",
        "PRIVATE BASE",
        "PRIVATE MEDIA",
        "PRIVATE QUOTE",
        "PRIVATE SENDER",
        "PRIVATE TURN",
        "456",
        "789",
        "321",
        "1700000000",
    ):
        assert private not in rendered

    assert frame.safe_summary() == {
        "schema_version": 1,
        "builder_version": "legacy_entry_v1",
        "route": "direct",
        "media_state": "available",
        "recent_turn_count": 1,
        "segment_type_count": 2,
        "at_bot": True,
        "reply_to_bot": False,
        "name_mention": True,
    }


def test_exact_types_and_hostile_scalars_are_rejected_without_coercion():
    calls = []

    class Hostile:
        def __eq__(self, _other):
            calls.append("eq")
            raise AssertionError("eq must not run")

        def __str__(self):
            calls.append("str")
            raise AssertionError("str must not run")

        def __bool__(self):
            calls.append("bool")
            raise AssertionError("bool must not run")

        def __float__(self):
            calls.append("float")
            raise AssertionError("float must not run")

        def __repr__(self):
            calls.append("repr")
            raise AssertionError("repr must not run")

    event = make_event()
    event["user_id"] = Hostile()
    with pytest.raises(dialogue_frame.DialogueFrameError, match="^frame:user_id$"):
        build_frame(event=event)
    assert calls == []

    recent = ({"user_id": 1, "name": "n", "text": "t", "message_id": Hostile()},)
    with pytest.raises(
        dialogue_frame.DialogueFrameError,
        match="^frame:turn_message_id$",
    ):
        build_frame(app=make_app(recent=recent))
    assert calls == []

    class EventSubclass(dict):
        pass

    with pytest.raises(dialogue_frame.DialogueFrameError, match="^frame:event$"):
        build_frame(event=EventSubclass(make_event()))

    class TextSubclass(str):
        pass

    with pytest.raises(
        dialogue_frame.DialogueFrameError,
        match="^frame:current_user_text$",
    ):
        build_frame(current_user_text=TextSubclass("PRIVATE"))

    huge_id_event = make_event()
    huge_id_event["user_id"] = 10 ** (dialogue_frame.MAX_IDENTIFIER_CHARS + 1)
    with pytest.raises(dialogue_frame.DialogueFrameError, match="^frame:user_id$"):
        build_frame(event=huge_id_event)


def test_port_failure_and_unbounded_or_hostile_recent_sources_are_fixed_errors():
    def fail(_event):
        raise RuntimeError("PRIVATE PORT ERROR")

    app = make_app()
    object.__setattr__(app, "sender_name_from_event", fail)
    with pytest.raises(dialogue_frame.DialogueFrameError, match="^frame:port$") as raised:
        build_frame(app=app)
    assert raised.value.__cause__ is None
    assert "PRIVATE" not in repr(raised.value)

    class HostileIterable:
        def __iter__(self):
            raise AssertionError("unbounded iterable must not be consumed")

    with pytest.raises(
        dialogue_frame.DialogueFrameError,
        match="^frame:recent_source$",
    ):
        build_frame(app=make_app(recent=HostileIterable()))

    with pytest.raises(
        dialogue_frame.DialogueFrameError,
        match="^frame:recent_source$",
    ):
        build_frame(app=make_app(recent=deque({"user_id": i} for i in range(129))))


def test_forged_frozen_values_are_deeply_revalidated():
    class Hostile:
        def __str__(self):
            raise AssertionError("str must not run")

    forged_segment = dialogue_frame.SegmentTypeCount("text", 1)
    object.__setattr__(forged_segment, "count", Hostile())
    with pytest.raises(
        dialogue_frame.DialogueFrameError,
        match="^frame:segment_count$",
    ):
        dialogue_frame.NormalizedEvent(
            group_id=1,
            user_id="1",
            self_id="2",
            message_id="3",
            event_time=4,
            sender_name="n",
            text_with_mentions="w",
            text_without_mentions="x",
            segment_types=(forged_segment,),
            at_bot=False,
            reply_to_bot=False,
            name_mention=False,
        )

    frame = build_frame()
    forged_event = frame.current
    object.__setattr__(forged_event, "user_id", Hostile())
    with pytest.raises(dialogue_frame.DialogueFrameError, match="^frame:user_id$"):
        dialogue_frame.ConversationFrame(
            schema_version=1,
            builder_version="legacy_entry_v1",
            route=dialogue_frame.DialogueRoute.DIRECT,
            trigger="at",
            current=forged_event,
            current_user_text="a",
            prompt_user_text="b",
            search_user_text="c",
            base_context_text="d",
            reply_context="e",
            initial_media_context="f",
            initial_media_state=dialogue_frame.Availability.UNAVAILABLE,
            recent_turns=(),
        )

    forged_app = object.__new__(dialogue_frame.ApplicationContext)
    with pytest.raises(
        dialogue_frame.DialogueFrameError,
        match="^frame:application_context$",
    ):
        build_frame(app=forged_app)


def test_event_time_bounds_and_media_state_are_deterministic():
    high = make_event()
    high["time"] = 10**10_000
    assert build_frame(event=high).current.event_time == dialogue_frame.MAX_EVENT_TIME

    low = make_event()
    low["time"] = -999
    pending = build_frame(
        event=low,
        initial_media_context="（当前消息没有图片识别结果）",
        media_pending=True,
    )
    assert pending.current.event_time == 0
    assert pending.initial_media_state is dialogue_frame.Availability.PENDING

    unavailable = build_frame(
        initial_media_context="（当前消息没有图片识别结果）",
        media_pending=False,
    )
    assert unavailable.initial_media_state is dialogue_frame.Availability.UNAVAILABLE


def test_dialogue_frame_owner_has_no_forbidden_runtime_dependencies():
    tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".", 1)[0])

    assert imported.isdisjoint(
        {
            "runtime",
            "os",
            "logging",
            "fastapi",
            "httpx",
            "requests",
            "onebot",
            "context_store",
            "runtime_stats",
            "metrics",
            "vision",
            "search",
            "prompt_service",
        }
    )
