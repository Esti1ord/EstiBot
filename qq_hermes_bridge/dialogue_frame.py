"""Immutable private dialogue-entry contracts for the strangler migration.

This module owns bounded in-memory values only. Concrete OneBot, runtime, context,
logging, storage, model and tool owners are injected through ``ApplicationContext``.
No frame or private replay payload is serializable by this module.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable


SCHEMA_VERSION = 1
BUILDER_VERSION = "legacy_entry_v1"
MAX_IDENTIFIER_CHARS = 64
MAX_NAME_CHARS = 128
MAX_TEXT_CHARS = 16_384
MAX_CONTEXT_TURN_TEXT_CHARS = 2_048
MAX_TRIGGER_CHARS = 48
MAX_SEGMENT_TYPES = 32
MAX_SEGMENT_TYPE_CHARS = 32
MAX_RECENT_TURNS = 24
MAX_RECENT_SOURCE_TURNS = 128
MAX_SEGMENT_COUNT = 10_000
MAX_EVENT_TIME = 9_223_372_036_854_775_807
MAX_IDENTIFIER_INTEGER = (10**MAX_IDENTIFIER_CHARS) - 1


class DialogueFrameError(ValueError):
    """Fixed content-free contract or port failure."""


class DialogueRoute(str, Enum):
    DIRECT = "direct"
    PROACTIVE = "proactive"


class Availability(str, Enum):
    UNAVAILABLE = "unavailable"
    PENDING = "pending"
    AVAILABLE = "available"


def _error(code: str) -> DialogueFrameError:
    return DialogueFrameError(code)


def _private_text(value: object, *, maximum: int, code: str) -> str:
    if type(value) is not str:
        raise _error(code)
    return value[:maximum]


def _optional_private_text(value: object, *, maximum: int, code: str) -> str:
    if value is None:
        return ""
    return _private_text(value, maximum=maximum, code=code)


def _private_identifier(value: object, *, code: str) -> str:
    if value is None:
        return ""
    if type(value) is int:
        if value < 0 or value > MAX_IDENTIFIER_INTEGER:
            raise _error(code)
        return str(value)[:MAX_IDENTIFIER_CHARS]
    text = _private_text(value, maximum=MAX_IDENTIFIER_CHARS, code=code)
    return "" if text == "" else text


def _optional_group_id(value: object) -> int | None:
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise _error("frame:group_id")
    return value


def _optional_event_time(value: object) -> int | None:
    if value is None:
        return None
    if type(value) is int:
        return max(0, min(MAX_EVENT_TIME, value))
    if type(value) is not float:
        raise _error("frame:event_time")
    if not math.isfinite(value):
        raise _error("frame:event_time")
    return max(0, min(MAX_EVENT_TIME, int(value)))


def _exact_bool(value: object, *, code: str) -> bool:
    if type(value) is not bool:
        raise _error(code)
    return value


def _mapping_message_id(value: dict[str, object]) -> str:
    for key in ("message_id", "id", "msg_id", "message_seq", "real_id"):
        candidate = value.get(key)
        if candidate is None or (type(candidate) is str and candidate == ""):
            continue
        return _private_identifier(candidate, code="frame:turn_message_id")
    return ""


@dataclass(frozen=True, slots=True)
class SegmentTypeCount:
    segment_type: str
    count: int

    def __post_init__(self) -> None:
        segment_type = _private_text(
            self.segment_type,
            maximum=MAX_SEGMENT_TYPE_CHARS,
            code="frame:segment_type",
        ).strip().casefold()
        if not segment_type:
            raise _error("frame:segment_type")
        if type(self.count) is not int or not 0 < self.count <= MAX_SEGMENT_COUNT:
            raise _error("frame:segment_count")
        object.__setattr__(self, "segment_type", segment_type)


def _segment_type_counts(value: object) -> tuple[SegmentTypeCount, ...]:
    if type(value) is not dict or len(value) > MAX_SEGMENT_TYPES:
        raise _error("frame:segment_types")
    counts: list[SegmentTypeCount] = []
    seen: set[str] = set()
    for key, count in value.items():
        if type(key) is not str or type(count) is not int:
            raise _error("frame:segment_types")
        item = SegmentTypeCount(key, count)
        if item.segment_type in seen:
            raise _error("frame:segment_types")
        seen.add(item.segment_type)
        counts.append(item)
    return tuple(sorted(counts, key=lambda item: item.segment_type))


def _validated_segment_types(value: object) -> tuple[SegmentTypeCount, ...]:
    if type(value) is not tuple or len(value) > MAX_SEGMENT_TYPES:
        raise _error("frame:segment_types")
    normalized: list[SegmentTypeCount] = []
    seen: set[str] = set()
    for raw in value:
        if type(raw) is not SegmentTypeCount:
            raise _error("frame:segment_types")
        try:
            item = SegmentTypeCount(raw.segment_type, raw.count)
        except DialogueFrameError:
            raise
        except Exception:
            raise _error("frame:segment_types") from None
        if item.segment_type in seen:
            raise _error("frame:segment_types")
        seen.add(item.segment_type)
        normalized.append(item)
    return tuple(sorted(normalized, key=lambda item: item.segment_type))


@dataclass(frozen=True, slots=True, repr=False)
class NormalizedEvent:
    group_id: int | None
    user_id: str = field(repr=False)
    self_id: str = field(repr=False)
    message_id: str = field(repr=False)
    event_time: int | None = field(repr=False)
    sender_name: str = field(repr=False)
    text_with_mentions: str = field(repr=False)
    text_without_mentions: str = field(repr=False)
    segment_types: tuple[SegmentTypeCount, ...]
    at_bot: bool
    reply_to_bot: bool
    name_mention: bool

    def __post_init__(self) -> None:
        object.__setattr__(self, "group_id", _optional_group_id(self.group_id))
        object.__setattr__(
            self,
            "user_id",
            _private_identifier(self.user_id, code="frame:user_id"),
        )
        object.__setattr__(
            self,
            "self_id",
            _private_identifier(self.self_id, code="frame:self_id"),
        )
        object.__setattr__(
            self,
            "message_id",
            _private_identifier(self.message_id, code="frame:message_id"),
        )
        object.__setattr__(self, "event_time", _optional_event_time(self.event_time))
        object.__setattr__(
            self,
            "sender_name",
            _private_text(
                self.sender_name,
                maximum=MAX_NAME_CHARS,
                code="frame:sender_name",
            ),
        )
        object.__setattr__(
            self,
            "text_with_mentions",
            _private_text(
                self.text_with_mentions,
                maximum=MAX_TEXT_CHARS,
                code="frame:event_text",
            ),
        )
        object.__setattr__(
            self,
            "text_without_mentions",
            _private_text(
                self.text_without_mentions,
                maximum=MAX_TEXT_CHARS,
                code="frame:event_text",
            ),
        )
        object.__setattr__(
            self,
            "segment_types",
            _validated_segment_types(self.segment_types),
        )
        for name in ("at_bot", "reply_to_bot", "name_mention"):
            _exact_bool(getattr(self, name), code=f"frame:{name}")

    def __repr__(self) -> str:
        return (
            "NormalizedEvent("
            f"group_present={self.group_id is not None}, "
            f"segment_type_count={len(self.segment_types)}, "
            f"at_bot={self.at_bot}, reply_to_bot={self.reply_to_bot}, "
            f"name_mention={self.name_mention})"
        )


@dataclass(frozen=True, slots=True, repr=False)
class ConversationTurn:
    speaker_id: str = field(repr=False)
    speaker_name: str = field(repr=False)
    message_id: str = field(repr=False)
    text: str = field(repr=False)
    is_bot: bool
    is_pending_bot: bool

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "speaker_id",
            _private_identifier(self.speaker_id, code="frame:turn_speaker_id"),
        )
        object.__setattr__(
            self,
            "speaker_name",
            _private_text(
                self.speaker_name,
                maximum=MAX_NAME_CHARS,
                code="frame:turn_speaker_name",
            ),
        )
        object.__setattr__(
            self,
            "message_id",
            _private_identifier(self.message_id, code="frame:turn_message_id"),
        )
        object.__setattr__(
            self,
            "text",
            _private_text(
                self.text,
                maximum=MAX_CONTEXT_TURN_TEXT_CHARS,
                code="frame:turn_text",
            ),
        )
        _exact_bool(self.is_bot, code="frame:turn_is_bot")
        _exact_bool(self.is_pending_bot, code="frame:turn_is_pending_bot")

    def __repr__(self) -> str:
        return f"ConversationTurn(is_bot={self.is_bot}, is_pending_bot={self.is_pending_bot})"


@dataclass(frozen=True, slots=True, repr=False)
class ApplicationContext:
    message_to_text: Callable[[object, bool], object] = field(repr=False)
    group_id_from_event: Callable[[dict[str, object]], object] = field(repr=False)
    sender_name_from_event: Callable[[dict[str, object]], object] = field(repr=False)
    message_id_from_event: Callable[[dict[str, object]], object] = field(repr=False)
    reply_context_from_event: Callable[[dict[str, object]], object] = field(repr=False)
    segment_type_counts_from_event: Callable[[dict[str, object]], object] = field(repr=False)
    recent_messages_for_group: Callable[[int], object] = field(repr=False)
    is_bot_context_item: Callable[[dict[str, object]], object] = field(repr=False)
    is_pending_bot_context_item: Callable[[dict[str, object]], object] = field(repr=False)
    is_at_bot: Callable[[dict[str, object]], object] = field(repr=False)
    is_reply_to_bot: Callable[[dict[str, object]], object] = field(repr=False)
    is_name_mention: Callable[[dict[str, object]], object] = field(repr=False)
    media_context_available: Callable[[object], object] = field(repr=False)
    bot_id: str | int = field(default="", repr=False)

    def __post_init__(self) -> None:
        for name in (
            "message_to_text", "group_id_from_event", "sender_name_from_event",
            "message_id_from_event", "reply_context_from_event",
            "segment_type_counts_from_event", "recent_messages_for_group",
            "is_bot_context_item", "is_pending_bot_context_item", "is_at_bot",
            "is_reply_to_bot", "is_name_mention", "media_context_available",
        ):
            if not callable(getattr(self, name)):
                raise _error("frame:application_context")
        object.__setattr__(self, "bot_id", _private_identifier(self.bot_id, code="frame:bot_id"))

    def __repr__(self) -> str:
        return f"ApplicationContext(port_count=13, bot_configured={bool(self.bot_id)})"


def _validated_application_context(value: object) -> ApplicationContext:
    if type(value) is not ApplicationContext:
        raise _error("frame:application_context")
    try:
        return ApplicationContext(
            message_to_text=value.message_to_text,
            group_id_from_event=value.group_id_from_event,
            sender_name_from_event=value.sender_name_from_event,
            message_id_from_event=value.message_id_from_event,
            reply_context_from_event=value.reply_context_from_event,
            segment_type_counts_from_event=value.segment_type_counts_from_event,
            recent_messages_for_group=value.recent_messages_for_group,
            is_bot_context_item=value.is_bot_context_item,
            is_pending_bot_context_item=value.is_pending_bot_context_item,
            is_at_bot=value.is_at_bot,
            is_reply_to_bot=value.is_reply_to_bot,
            is_name_mention=value.is_name_mention,
            media_context_available=value.media_context_available,
            bot_id=value.bot_id,
        )
    except DialogueFrameError:
        raise
    except Exception:
        raise _error("frame:application_context") from None


def _validated_event(value: object) -> NormalizedEvent:
    if type(value) is not NormalizedEvent:
        raise _error("frame:current")
    try:
        return NormalizedEvent(
            group_id=value.group_id,
            user_id=value.user_id,
            self_id=value.self_id,
            message_id=value.message_id,
            event_time=value.event_time,
            sender_name=value.sender_name,
            text_with_mentions=value.text_with_mentions,
            text_without_mentions=value.text_without_mentions,
            segment_types=value.segment_types,
            at_bot=value.at_bot,
            reply_to_bot=value.reply_to_bot,
            name_mention=value.name_mention,
        )
    except DialogueFrameError:
        raise
    except Exception:
        raise _error("frame:current") from None


def _validated_turn(value: object) -> ConversationTurn:
    if type(value) is not ConversationTurn:
        raise _error("frame:recent_turns")
    try:
        return ConversationTurn(
            speaker_id=value.speaker_id,
            speaker_name=value.speaker_name,
            message_id=value.message_id,
            text=value.text,
            is_bot=value.is_bot,
            is_pending_bot=value.is_pending_bot,
        )
    except DialogueFrameError:
        raise
    except Exception:
        raise _error("frame:recent_turns") from None


@dataclass(frozen=True, slots=True, repr=False)
class ConversationFrame:
    schema_version: int
    builder_version: str
    route: DialogueRoute
    trigger: str
    current: NormalizedEvent
    current_user_text: str = field(repr=False)
    prompt_user_text: str = field(repr=False)
    search_user_text: str = field(repr=False)
    base_context_text: str = field(repr=False)
    reply_context: str = field(repr=False)
    initial_media_context: str = field(repr=False)
    initial_media_state: Availability
    recent_turns: tuple[ConversationTurn, ...]

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != SCHEMA_VERSION:
            raise _error("frame:schema_version")
        if type(self.builder_version) is not str or self.builder_version != BUILDER_VERSION:
            raise _error("frame:builder_version")
        if type(self.route) is not DialogueRoute:
            raise _error("frame:route")
        object.__setattr__(
            self,
            "trigger",
            _private_text(
                self.trigger,
                maximum=MAX_TRIGGER_CHARS,
                code="frame:trigger",
            ),
        )
        object.__setattr__(self, "current", _validated_event(self.current))
        for name in (
            "current_user_text", "prompt_user_text", "search_user_text",
            "base_context_text", "reply_context", "initial_media_context",
        ):
            object.__setattr__(
                self,
                name,
                _private_text(
                    getattr(self, name),
                    maximum=MAX_TEXT_CHARS,
                    code=f"frame:{name}",
                ),
            )
        if type(self.initial_media_state) is not Availability:
            raise _error("frame:media_state")
        if (
            type(self.recent_turns) is not tuple
            or len(self.recent_turns) > MAX_RECENT_TURNS
        ):
            raise _error("frame:recent_turns")
        object.__setattr__(
            self,
            "recent_turns",
            tuple(_validated_turn(item) for item in self.recent_turns),
        )

    def __repr__(self) -> str:
        return (
            "ConversationFrame("
            f"schema_version={self.schema_version}, builder_version={self.builder_version!r}, "
            f"route={self.route.value!r}, media_state={self.initial_media_state.value!r}, "
            f"recent_turn_count={len(self.recent_turns)}, "
            f"segment_type_count={len(self.current.segment_types)})"
        )

    def safe_summary(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "builder_version": self.builder_version,
            "route": self.route.value,
            "media_state": self.initial_media_state.value,
            "recent_turn_count": len(self.recent_turns),
            "segment_type_count": len(self.current.segment_types),
            "at_bot": self.current.at_bot,
            "reply_to_bot": self.current.reply_to_bot,
            "name_mention": self.current.name_mention,
        }


def _call_port(call: Callable[..., object], *args: object) -> object:
    try:
        return call(*args)
    except Exception:
        raise _error("frame:port") from None


def _normalized_event(app: ApplicationContext, event: dict[str, object]) -> NormalizedEvent:
    message = event.get("message")
    group_id = _optional_group_id(_call_port(app.group_id_from_event, event))
    sender_name = _call_port(app.sender_name_from_event, event)
    message_id = _call_port(app.message_id_from_event, event)
    with_mentions = _call_port(app.message_to_text, message, True)
    without_mentions = _call_port(app.message_to_text, message, False)
    segment_counts = _call_port(app.segment_type_counts_from_event, event)
    at_bot = _call_port(app.is_at_bot, event)
    reply_to_bot = _call_port(app.is_reply_to_bot, event)
    name_mention = _call_port(app.is_name_mention, event)
    return NormalizedEvent(
        group_id=group_id,
        user_id=_private_identifier(event.get("user_id"), code="frame:user_id"),
        self_id=_private_identifier(event.get("self_id"), code="frame:self_id"),
        message_id=_private_identifier(message_id, code="frame:message_id"),
        event_time=_optional_event_time(event.get("time")),
        sender_name=_private_text(sender_name, maximum=MAX_NAME_CHARS, code="frame:sender_name"),
        text_with_mentions=_private_text(
            with_mentions,
            maximum=MAX_TEXT_CHARS,
            code="frame:event_text",
        ),
        text_without_mentions=_private_text(
            without_mentions,
            maximum=MAX_TEXT_CHARS,
            code="frame:event_text",
        ),
        segment_types=_segment_type_counts(segment_counts),
        at_bot=_exact_bool(at_bot, code="frame:at_bot"),
        reply_to_bot=_exact_bool(reply_to_bot, code="frame:reply_to_bot"),
        name_mention=_exact_bool(name_mention, code="frame:name_mention"),
    )


def _conversation_turn(app: ApplicationContext, item: dict[str, object]) -> ConversationTurn:
    is_bot = _call_port(app.is_bot_context_item, item)
    is_pending = _call_port(app.is_pending_bot_context_item, item)
    return ConversationTurn(
        speaker_id=_private_identifier(item.get("user_id"), code="frame:turn_speaker_id"),
        speaker_name=_optional_private_text(
            item.get("name"),
            maximum=MAX_NAME_CHARS,
            code="frame:turn_speaker_name",
        ),
        message_id=_mapping_message_id(item),
        text=_optional_private_text(
            item.get("text"),
            maximum=MAX_CONTEXT_TURN_TEXT_CHARS,
            code="frame:turn_text",
        ),
        is_bot=_exact_bool(is_bot, code="frame:turn_is_bot"),
        is_pending_bot=_exact_bool(is_pending, code="frame:turn_is_pending_bot"),
    )


def _recent_turns(app: ApplicationContext, group_id: int | None) -> tuple[ConversationTurn, ...]:
    if group_id is None:
        return ()
    source = _call_port(app.recent_messages_for_group, group_id)
    if type(source) not in {tuple, list, deque} or len(source) > MAX_RECENT_SOURCE_TURNS:
        raise _error("frame:recent_source")
    try:
        items = tuple(source)[-MAX_RECENT_TURNS:]
    except Exception:
        raise _error("frame:recent_source") from None
    if any(type(item) is not dict for item in items):
        raise _error("frame:recent_source")
    return tuple(_conversation_turn(app, item) for item in items)


def build_conversation_frame(
    app: ApplicationContext,
    *,
    event: dict[str, object],
    route: DialogueRoute,
    trigger: str,
    current_user_text: str,
    prompt_user_text: str,
    search_user_text: str,
    base_context_text: str,
    initial_media_context: str,
    media_pending: bool,
) -> ConversationFrame:
    """Build one deterministic processing-entry snapshot from injected owners."""
    app = _validated_application_context(app)
    if type(event) is not dict:
        raise _error("frame:event")
    if type(route) is not DialogueRoute:
        raise _error("frame:route")
    _exact_bool(media_pending, code="frame:media_pending")
    current = _normalized_event(app, event)
    reply_context = _call_port(app.reply_context_from_event, event)
    media_available = _call_port(app.media_context_available, initial_media_context)
    media_available = _exact_bool(media_available, code="frame:media_available")
    media_state = (
        Availability.AVAILABLE
        if media_available
        else Availability.PENDING
        if media_pending
        else Availability.UNAVAILABLE
    )
    return ConversationFrame(
        schema_version=SCHEMA_VERSION,
        builder_version=BUILDER_VERSION,
        route=route,
        trigger=trigger,
        current=current,
        current_user_text=current_user_text,
        prompt_user_text=prompt_user_text,
        search_user_text=search_user_text,
        base_context_text=base_context_text,
        reply_context=_private_text(
            reply_context,
            maximum=MAX_TEXT_CHARS,
            code="frame:reply_context",
        ),
        initial_media_context=initial_media_context,
        initial_media_state=media_state,
        recent_turns=_recent_turns(app, current.group_id),
    )
