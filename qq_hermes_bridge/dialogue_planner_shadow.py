"""Typed same-frame dialogue planner comparison with aggregate-only Shadow state.

Both arms consume one deeply revalidated :class:`ConversationFrame`.  The module
has no runtime, environment, model, search, OCR, storage, logging or metrics
dependency, and no treatment value can become a production routing decision.
"""
from __future__ import annotations

import math
import re
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Callable

from . import conversation_state, dialogue_frame


CONTROL_VERSION = "legacy_flat_v1"
TREATMENT_VERSION = "relation_aware_v1"
SCHEMA_VERSION = 1
MAX_ANCHOR_OFFSET = dialogue_frame.MAX_RECENT_TURNS
MAX_ADDRESSEE_CANDIDATES = 4
MAX_REASONS = 10
MAX_LATENCY_MS = 60_000.0
LATENCY_BUCKETS_MS = (0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 25.0, MAX_LATENCY_MS)
_MAX_COUNTER = 2**63 - 1


class DialoguePlannerError(ValueError):
    """Fixed content-free planner contract failure."""


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class ThreadRelation(_ValueEnum):
    NEW_TOPIC = "new_topic"
    CONTINUATION = "continuation"
    CORRECTION = "correction"
    CALLBACK = "callback"
    UNKNOWN = "unknown"


class ReferenceKind(_ValueEnum):
    NONE = "none"
    BOT_REPLY = "bot_reply"
    QUOTED_TURN = "quoted_turn"
    DEICTIC_TURN = "deictic_turn"
    NAMED_PARTICIPANT = "named_participant"
    MULTI_PARTICIPANT = "multi_participant"
    AMBIGUOUS = "ambiguous"


class SpeechAct(_ValueEnum):
    QUESTION = "question"
    REQUEST = "request"
    CLARIFICATION = "clarification"
    CORRECTION = "correction"
    DISAGREEMENT = "disagreement"
    ACKNOWLEDGEMENT = "acknowledgement"
    VENT = "vent"
    JOKE = "joke"
    RHETORICAL = "rhetorical"
    STATEMENT = "statement"
    UNKNOWN = "unknown"


class DialogueIntent(_ValueEnum):
    INFORMATION = "information"
    HELP = "help"
    CLARIFY = "clarify"
    CORRECT = "correct"
    DISAGREE = "disagree"
    COMFORT = "comfort"
    BANTER = "banter"
    ACKNOWLEDGE = "acknowledge"
    SHARE = "share"
    UNKNOWN = "unknown"


class AddresseeKind(_ValueEnum):
    CURRENT_SENDER = "current_sender"
    QUOTED_SENDER = "quoted_sender"
    BOT = "bot"
    GROUP = "group"
    RECENT_PARTICIPANT = "recent_participant"
    UNKNOWN = "unknown"


class PlannerConfidence(_ValueEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class PlannerReason(_ValueEnum):
    DIRECT_ROUTE = "direct_route"
    PROACTIVE_ROUTE = "proactive_route"
    REPLY_TO_BOT = "reply_to_bot"
    EXPLICIT_QUOTE = "explicit_quote"
    QUOTE_ANCHOR_MATCH = "quote_anchor_match"
    UNIQUE_NAME = "unique_name"
    MULTIPLE_NAMES = "multiple_names"
    DEICTIC_REFERENCE = "deictic_reference"
    PERSON_PRONOUN = "person_pronoun"
    SHORT_FOLLOWUP = "short_followup"
    IMMEDIATE_TOPIC_MATCH = "immediate_topic_match"
    OLDER_TOPIC_MATCH = "older_topic_match"
    CORRECTION_SIGNAL = "correction_signal"
    CALLBACK_SIGNAL = "callback_signal"
    RHETORICAL_SIGNAL = "rhetorical_signal"
    HELP_SIGNAL = "help_signal"
    CLARIFICATION_SIGNAL = "clarification_signal"
    MULTIPLE_ANCHORS = "multiple_anchors"
    MISSING_ANCHOR = "missing_anchor"


_NO_REPLY_CONTEXT = "（当前消息没有引用/回复上下文）"
_SPACE_RE = re.compile(r"\s+")
_TOKEN_RE = re.compile(r"[a-z0-9+#.]{2,}|[\u3400-\u9fff]{2,}", re.IGNORECASE)
_AMBIGUOUS_FOLLOWUP_RE = re.compile(
    r"^(?:这个|那个|哪个|哪一个|谁|多少|然后|接着|今天|昨天|明天|咋办|怎么办)"
    r"(?:的)?(?:呢|啊|呀|吗|么)?[?？]?$"
)
_DEICTIC_RE = re.compile(
    r"(?:这个|那个|这件事|那件事|这事|那事|它|这条|那条|这句|那句|刚才|前面|上次|之前)"
)
_PERSON_PRONOUN_RE = re.compile(r"(?:他们|她们|那个人|这人|(?<!其)[他她])")
_CALLBACK_RE = re.compile(r"(?:刚才|上次|之前|前面|回到|说回|再说那个|还记得)")
_CLARIFY_RE = re.compile(r"(?:啥意思|什么意思|指谁|说的是谁|哪个意思|你说的是|能说明白|展开说说)")
_HELP_RE = re.compile(r"(?:怎么办|咋办|怎么修|怎么解决|如何处理|能帮|帮我|求助|救一下|该怎么)")
_TECH_HELP_RE = re.compile(r"(?:报错|错误|异常|代码|接口|配置|部署|数据库|连接|编译|运行|安装|环境)")
_RHETORICAL_RE = re.compile(
    r"(?:还能怎么办|我能怎么办|谁受得了|这谁顶得住|谁顶得住|还能咋办|有完没完|谁懂啊|这合理吗)"
)
_STRUCTURED_CORRECTION_RE = re.compile(r"^(?:不是|并非).{1,120}?[，,；;]\s*(?:是|而是)")
_ACK_RE = re.compile(r"^(?:好|好的|行|行吧|懂了|知道了|收到|确实|也是|嗯+|哦+|ok|okay)[。.!！~～]*$", re.IGNORECASE)
_GROUP_ADDRESS_RE = re.compile(r"(?:大家|你们|群里|各位)")


def _error(code: str) -> DialoguePlannerError:
    return DialoguePlannerError(code)


def _require_enum(value: object, enum_type: type[_ValueEnum], code: str) -> None:
    if type(value) is not enum_type:
        raise _error(code)


def _optional_anchor(value: object, code: str) -> int | None:
    if value is None:
        return None
    if type(value) is not int or not 1 <= value <= MAX_ANCHOR_OFFSET:
        raise _error(code)
    return value


@dataclass(frozen=True, slots=True)
class AddresseeCandidate:
    kind: AddresseeKind
    turn_offset: int | None = None

    def __post_init__(self) -> None:
        _require_enum(self.kind, AddresseeKind, "planner:addressee_kind")
        object.__setattr__(
            self,
            "turn_offset",
            _optional_anchor(self.turn_offset, "planner:addressee_anchor"),
        )
        if self.kind is AddresseeKind.RECENT_PARTICIPANT:
            if self.turn_offset is None:
                raise _error("planner:addressee_anchor")
        elif self.turn_offset is not None:
            raise _error("planner:addressee_anchor")


def _validated_candidate(value: object) -> AddresseeCandidate:
    if type(value) is not AddresseeCandidate:
        raise _error("planner:addressee_candidates")
    try:
        return AddresseeCandidate(value.kind, value.turn_offset)
    except DialoguePlannerError:
        raise
    except Exception:
        raise _error("planner:addressee_candidates") from None


@dataclass(frozen=True, slots=True, repr=False)
class DialogueSemanticPlan:
    schema_version: int
    planner_version: str
    route: dialogue_frame.DialogueRoute
    thread_relation: ThreadRelation
    thread_anchor_offset: int | None
    reference_kind: ReferenceKind
    reference_anchor_offset: int | None
    speech_act: SpeechAct
    intent: DialogueIntent
    addressee_candidates: tuple[AddresseeCandidate, ...]
    unresolved_intent: bool
    confidence: PlannerConfidence
    reasons: tuple[PlannerReason, ...]

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != SCHEMA_VERSION:
            raise _error("planner:schema_version")
        if type(self.planner_version) is not str or self.planner_version not in {
            CONTROL_VERSION,
            TREATMENT_VERSION,
        }:
            raise _error("planner:version")
        if type(self.route) is not dialogue_frame.DialogueRoute:
            raise _error("planner:route")
        for name, enum_type in (
            ("thread_relation", ThreadRelation),
            ("reference_kind", ReferenceKind),
            ("speech_act", SpeechAct),
            ("intent", DialogueIntent),
            ("confidence", PlannerConfidence),
        ):
            _require_enum(getattr(self, name), enum_type, f"planner:{name}")
        object.__setattr__(
            self,
            "thread_anchor_offset",
            _optional_anchor(self.thread_anchor_offset, "planner:thread_anchor"),
        )
        object.__setattr__(
            self,
            "reference_anchor_offset",
            _optional_anchor(self.reference_anchor_offset, "planner:reference_anchor"),
        )
        if type(self.addressee_candidates) is not tuple or not (
            1 <= len(self.addressee_candidates) <= MAX_ADDRESSEE_CANDIDATES
        ):
            raise _error("planner:addressee_candidates")
        candidates = tuple(_validated_candidate(item) for item in self.addressee_candidates)
        if len(set(candidates)) != len(candidates):
            raise _error("planner:addressee_candidates")
        object.__setattr__(self, "addressee_candidates", candidates)
        if type(self.unresolved_intent) is not bool:
            raise _error("planner:unresolved")
        if type(self.reasons) is not tuple or len(self.reasons) > MAX_REASONS:
            raise _error("planner:reasons")
        reasons = tuple(self.reasons)
        if any(type(reason) is not PlannerReason for reason in reasons):
            raise _error("planner:reasons")
        if len(set(reasons)) != len(reasons):
            raise _error("planner:reasons")
        object.__setattr__(self, "reasons", reasons)

    def __repr__(self) -> str:
        return (
            "DialogueSemanticPlan("
            f"planner_version={self.planner_version!r}, route={self.route.value!r}, "
            f"thread_relation={self.thread_relation.value!r}, "
            f"reference_kind={self.reference_kind.value!r}, "
            f"speech_act={self.speech_act.value!r}, intent={self.intent.value!r}, "
            f"candidate_count={len(self.addressee_candidates)}, "
            f"unresolved_intent={self.unresolved_intent}, "
            f"confidence={self.confidence.value!r}, reason_count={len(self.reasons)})"
        )

    @property
    def primary_addressee(self) -> AddresseeKind:
        return self.addressee_candidates[0].kind

    def safe_summary(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "planner_version": self.planner_version,
            "route": self.route.value,
            "thread_relation": self.thread_relation.value,
            "thread_anchored": self.thread_anchor_offset is not None,
            "reference_kind": self.reference_kind.value,
            "reference_anchored": self.reference_anchor_offset is not None,
            "speech_act": self.speech_act.value,
            "intent": self.intent.value,
            "primary_addressee": self.primary_addressee.value,
            "candidate_count": len(self.addressee_candidates),
            "unresolved_intent": self.unresolved_intent,
            "confidence": self.confidence.value,
            "reason_count": len(self.reasons),
        }


def _comparison_flags(
    control: DialogueSemanticPlan,
    treatment: DialogueSemanticPlan,
) -> tuple[bool, bool, bool, bool, bool]:
    thread_match = (
        control.thread_relation is treatment.thread_relation
        and control.thread_anchor_offset == treatment.thread_anchor_offset
    )
    reference_match = (
        control.reference_kind is treatment.reference_kind
        and control.reference_anchor_offset == treatment.reference_anchor_offset
    )
    addressee_match = control.primary_addressee is treatment.primary_addressee
    intent_match = (
        control.speech_act is treatment.speech_act
        and control.intent is treatment.intent
        and control.unresolved_intent is treatment.unresolved_intent
    )
    projected_fallback = (
        treatment.confidence is PlannerConfidence.LOW
        or treatment.unresolved_intent
    )
    return (
        thread_match,
        reference_match,
        addressee_match,
        intent_match,
        projected_fallback,
    )


@dataclass(frozen=True, slots=True)
class PlannerComparison:
    control: DialogueSemanticPlan = field(repr=False)
    treatment: DialogueSemanticPlan = field(repr=False)
    thread_match: bool
    reference_match: bool
    addressee_match: bool
    intent_match: bool
    projected_fallback_to_control: bool

    def __post_init__(self) -> None:
        for name in (
            "thread_match",
            "reference_match",
            "addressee_match",
            "intent_match",
            "projected_fallback_to_control",
        ):
            if type(getattr(self, name)) is not bool:
                raise _error("planner:comparison")
        control = _validated_plan(self.control)
        treatment = _validated_plan(self.treatment)
        object.__setattr__(self, "control", control)
        object.__setattr__(self, "treatment", treatment)
        if control.planner_version != CONTROL_VERSION:
            raise _error("planner:control_version")
        if treatment.planner_version != TREATMENT_VERSION:
            raise _error("planner:treatment_version")
        if control.route is not treatment.route:
            raise _error("planner:comparison")
        if (
            self.thread_match,
            self.reference_match,
            self.addressee_match,
            self.intent_match,
            self.projected_fallback_to_control,
        ) != _comparison_flags(control, treatment):
            raise _error("planner:comparison")

    @property
    def any_disagreement(self) -> bool:
        return not all((
            self.thread_match,
            self.reference_match,
            self.addressee_match,
            self.intent_match,
        ))


def _validated_plan(value: object) -> DialogueSemanticPlan:
    if type(value) is not DialogueSemanticPlan:
        raise _error("planner:plan")
    try:
        return DialogueSemanticPlan(
            schema_version=value.schema_version,
            planner_version=value.planner_version,
            route=value.route,
            thread_relation=value.thread_relation,
            thread_anchor_offset=value.thread_anchor_offset,
            reference_kind=value.reference_kind,
            reference_anchor_offset=value.reference_anchor_offset,
            speech_act=value.speech_act,
            intent=value.intent,
            addressee_candidates=value.addressee_candidates,
            unresolved_intent=value.unresolved_intent,
            confidence=value.confidence,
            reasons=value.reasons,
        )
    except DialoguePlannerError:
        raise
    except Exception:
        raise _error("planner:plan") from None


def _validated_frame(value: object) -> dialogue_frame.ConversationFrame:
    if type(value) is not dialogue_frame.ConversationFrame:
        raise _error("planner:frame")
    try:
        return dialogue_frame.ConversationFrame(
            schema_version=value.schema_version,
            builder_version=value.builder_version,
            route=value.route,
            trigger=value.trigger,
            current=value.current,
            current_user_text=value.current_user_text,
            prompt_user_text=value.prompt_user_text,
            search_user_text=value.search_user_text,
            base_context_text=value.base_context_text,
            reply_context=value.reply_context,
            initial_media_context=value.initial_media_context,
            initial_media_state=value.initial_media_state,
            recent_turns=value.recent_turns,
        )
    except dialogue_frame.DialogueFrameError:
        raise _error("planner:frame") from None
    except Exception:
        raise _error("planner:frame") from None


def _clean(text: str, maximum: int = 2_048) -> str:
    return _SPACE_RE.sub(" ", text.replace("\x00", " ")).strip()[:maximum]


def _semantic_turns(frame: dialogue_frame.ConversationFrame) -> tuple[dialogue_frame.ConversationTurn, ...]:
    turns = tuple(turn for turn in frame.recent_turns if not turn.is_pending_bot)
    if not turns:
        return ()
    last = turns[-1]
    current = frame.current
    same_message = bool(
        current.message_id
        and last.message_id
        and current.message_id == last.message_id
    )
    same_content = bool(
        current.user_id
        and last.speaker_id == current.user_id
        and _clean(last.text) == _clean(frame.current_user_text)
    )
    return turns[:-1] if same_message or same_content else turns


def _offset_for_index(turns: tuple[dialogue_frame.ConversationTurn, ...], index: int) -> int:
    return len(turns) - index


def _has_quote(frame: dialogue_frame.ConversationFrame) -> bool:
    value = _clean(frame.reply_context)
    return bool(value and value != _NO_REPLY_CONTEXT)


def _topic_features(text: str) -> frozenset[str]:
    clean = _clean(text, 600).casefold()
    features: set[str] = set()
    for token in _TOKEN_RE.findall(clean):
        if re.fullmatch(r"[a-z0-9+#.]{2,}", token, re.IGNORECASE):
            features.add(token[:32])
            continue
        if len(token) <= 3:
            features.add(token)
        else:
            features.update(token[index:index + 2] for index in range(len(token) - 1))
    return frozenset(features)


def _topic_score(current: frozenset[str], prior: frozenset[str]) -> float:
    if not current or not prior:
        return 0.0
    shared = len(current & prior)
    return shared / max(1, min(len(current), len(prior)))


def _best_topic_anchors(
    text: str,
    turns: tuple[dialogue_frame.ConversationTurn, ...],
) -> tuple[tuple[int, float], ...]:
    current = _topic_features(text)
    scored: list[tuple[int, float]] = []
    for index, turn in enumerate(turns):
        score = _topic_score(current, _topic_features(turn.text))
        if score >= 0.34:
            scored.append((_offset_for_index(turns, index), score))
    return tuple(sorted(scored, key=lambda item: (-item[1], item[0])))


def _quote_anchor(
    frame: dialogue_frame.ConversationFrame,
    turns: tuple[dialogue_frame.ConversationTurn, ...],
) -> int | None:
    context = _clean(frame.reply_context, dialogue_frame.MAX_TEXT_CHARS)
    if not context or context == _NO_REPLY_CONTEXT:
        return None
    matches: list[int] = []
    for index, turn in enumerate(turns):
        turn_text = _clean(turn.text, 512)
        if len(turn_text) >= 2 and turn_text in context:
            matches.append(_offset_for_index(turns, index))
    return min(matches) if len(matches) == 1 else None


def _named_anchors(
    text: str,
    turns: tuple[dialogue_frame.ConversationTurn, ...],
) -> tuple[int, ...]:
    matches: dict[str, int] = {}
    folded = text.casefold()
    for index, turn in enumerate(turns):
        name = _clean(turn.speaker_name, dialogue_frame.MAX_NAME_CHARS)
        if not name or len(name) < 2 or turn.is_bot:
            continue
        if name.casefold() in folded:
            matches.setdefault(turn.speaker_id or name, _offset_for_index(turns, index))
    return tuple(sorted(matches.values()))


def _recent_nonbot_speakers(
    turns: tuple[dialogue_frame.ConversationTurn, ...],
) -> tuple[tuple[str, int], ...]:
    result: dict[str, int] = {}
    for index in range(len(turns) - 1, -1, -1):
        turn = turns[index]
        if turn.is_bot:
            continue
        source = turn.speaker_id or turn.speaker_name
        if source and source not in result:
            result[source] = _offset_for_index(turns, index)
    return tuple(result.items())


def _control_speech_intent(signals: conversation_state.TurnSignals) -> tuple[SpeechAct, DialogueIntent]:
    if signals.is_correction:
        return SpeechAct.CORRECTION, DialogueIntent.CORRECT
    if signals.is_vent:
        return SpeechAct.VENT, DialogueIntent.COMFORT
    if signals.is_joke:
        return SpeechAct.JOKE, DialogueIntent.BANTER
    if signals.is_disagreement:
        return SpeechAct.DISAGREEMENT, DialogueIntent.DISAGREE
    if signals.is_question:
        return SpeechAct.QUESTION, DialogueIntent.INFORMATION
    return SpeechAct.STATEMENT, DialogueIntent.ACKNOWLEDGE


def legacy_control_plan(frame: object) -> DialogueSemanticPlan:
    value = _validated_frame(frame)
    turns = _semantic_turns(value)
    text = _clean(value.current_user_text, 300)
    signals = conversation_state.classify_turn_signals(text)
    quote = _has_quote(value)
    reasons = [
        PlannerReason.DIRECT_ROUTE
        if value.route is dialogue_frame.DialogueRoute.DIRECT
        else PlannerReason.PROACTIVE_ROUTE
    ]
    if signals.is_correction:
        relation = ThreadRelation.CORRECTION
        thread_anchor = 1 if turns else None
        reasons.append(PlannerReason.CORRECTION_SIGNAL)
    elif _CALLBACK_RE.search(text):
        relation = ThreadRelation.CALLBACK
        thread_anchor = 1 if turns else None
        reasons.append(PlannerReason.CALLBACK_SIGNAL)
    else:
        recent_topics = {
            conversation_state.classify_turn_signals(turn.text, is_bot_turn=turn.is_bot).topic
            for turn in turns[-4:]
            if not turn.is_bot
        }
        if value.current.reply_to_bot or (signals.is_short_followup and turns) or signals.topic in recent_topics:
            relation = ThreadRelation.CONTINUATION
            thread_anchor = 1 if turns else None
            if signals.is_short_followup:
                reasons.append(PlannerReason.SHORT_FOLLOWUP)
        else:
            relation = ThreadRelation.NEW_TOPIC
            thread_anchor = None
    if value.current.reply_to_bot:
        reference = ReferenceKind.BOT_REPLY
        reference_anchor = _quote_anchor(value, turns)
        candidates = (AddresseeCandidate(AddresseeKind.CURRENT_SENDER),)
        reasons.append(PlannerReason.REPLY_TO_BOT)
    elif quote:
        reference = ReferenceKind.QUOTED_TURN
        reference_anchor = _quote_anchor(value, turns)
        candidates = (AddresseeCandidate(AddresseeKind.QUOTED_SENDER),)
        reasons.append(PlannerReason.EXPLICIT_QUOTE)
    elif _GROUP_ADDRESS_RE.search(text):
        reference = ReferenceKind.NONE
        reference_anchor = None
        candidates = (AddresseeCandidate(AddresseeKind.GROUP),)
    elif value.route is dialogue_frame.DialogueRoute.DIRECT:
        reference = ReferenceKind.NONE
        reference_anchor = None
        candidates = (AddresseeCandidate(AddresseeKind.CURRENT_SENDER),)
    else:
        speakers = _recent_nonbot_speakers(turns)
        reference = ReferenceKind.NONE
        reference_anchor = None
        candidates = (
            AddresseeCandidate(AddresseeKind.GROUP)
            if len(speakers) > 1
            else AddresseeCandidate(AddresseeKind.UNKNOWN)
        ,)
    speech_act, intent = _control_speech_intent(signals)
    compact = _SPACE_RE.sub("", text)[:80]
    unresolved = bool(
        signals.is_question
        and signals.is_short_followup
        and not quote
        and not turns
        and _AMBIGUOUS_FOLLOWUP_RE.fullmatch(compact)
    )
    return DialogueSemanticPlan(
        schema_version=SCHEMA_VERSION,
        planner_version=CONTROL_VERSION,
        route=value.route,
        thread_relation=relation,
        thread_anchor_offset=thread_anchor,
        reference_kind=reference,
        reference_anchor_offset=reference_anchor,
        speech_act=speech_act,
        intent=DialogueIntent.UNKNOWN if unresolved else intent,
        addressee_candidates=candidates,
        unresolved_intent=unresolved,
        confidence=PlannerConfidence.LOW if unresolved else PlannerConfidence.HIGH,
        reasons=tuple(reasons[:MAX_REASONS]),
    )


def _treatment_speech_intent(text: str, signals: conversation_state.TurnSignals) -> tuple[SpeechAct, DialogueIntent, PlannerReason | None]:
    technical_help = bool(_TECH_HELP_RE.search(text) and _HELP_RE.search(text))
    if signals.is_correction or _STRUCTURED_CORRECTION_RE.search(text):
        return SpeechAct.CORRECTION, DialogueIntent.CORRECT, PlannerReason.CORRECTION_SIGNAL
    if not technical_help and (_RHETORICAL_RE.search(text) or (signals.is_vent and signals.is_question)):
        return SpeechAct.RHETORICAL, DialogueIntent.COMFORT, PlannerReason.RHETORICAL_SIGNAL
    if signals.is_joke:
        return SpeechAct.JOKE, DialogueIntent.BANTER, None
    if _CLARIFY_RE.search(text):
        return SpeechAct.CLARIFICATION, DialogueIntent.CLARIFY, PlannerReason.CLARIFICATION_SIGNAL
    if _HELP_RE.search(text):
        return SpeechAct.REQUEST, DialogueIntent.HELP, PlannerReason.HELP_SIGNAL
    if signals.is_disagreement:
        return SpeechAct.DISAGREEMENT, DialogueIntent.DISAGREE, None
    if _ACK_RE.fullmatch(text):
        return SpeechAct.ACKNOWLEDGEMENT, DialogueIntent.ACKNOWLEDGE, None
    if signals.is_vent:
        return SpeechAct.VENT, DialogueIntent.COMFORT, None
    if signals.is_question:
        return SpeechAct.QUESTION, DialogueIntent.INFORMATION, None
    return SpeechAct.STATEMENT, DialogueIntent.SHARE, None


def relation_aware_treatment_plan(frame: object) -> DialogueSemanticPlan:
    value = _validated_frame(frame)
    turns = _semantic_turns(value)
    text = _clean(value.current_user_text, 600)
    signals = conversation_state.classify_turn_signals(text)
    reasons: list[PlannerReason] = [
        PlannerReason.DIRECT_ROUTE
        if value.route is dialogue_frame.DialogueRoute.DIRECT
        else PlannerReason.PROACTIVE_ROUTE
    ]
    quote = _has_quote(value)
    quote_anchor = _quote_anchor(value, turns)
    named_anchors = _named_anchors(text, turns)
    person_pronoun = bool(_PERSON_PRONOUN_RE.search(f" {text} "))
    deictic = bool(_DEICTIC_RE.search(text))
    speakers = _recent_nonbot_speakers(turns)
    reference_anchor: int | None = None
    unresolved = False

    if value.current.reply_to_bot:
        reference = ReferenceKind.BOT_REPLY
        reference_anchor = quote_anchor
        candidates = (AddresseeCandidate(AddresseeKind.CURRENT_SENDER),)
        reasons.append(PlannerReason.REPLY_TO_BOT)
    elif quote:
        reference = ReferenceKind.QUOTED_TURN
        reference_anchor = quote_anchor
        candidates = (AddresseeCandidate(AddresseeKind.QUOTED_SENDER),)
        reasons.append(PlannerReason.EXPLICIT_QUOTE)
        if quote_anchor is not None:
            reasons.append(PlannerReason.QUOTE_ANCHOR_MATCH)
    elif len(named_anchors) == 1:
        reference = ReferenceKind.NAMED_PARTICIPANT
        reference_anchor = named_anchors[0]
        candidates = (
            AddresseeCandidate(AddresseeKind.RECENT_PARTICIPANT, named_anchors[0]),
            AddresseeCandidate(AddresseeKind.CURRENT_SENDER),
        )
        reasons.append(PlannerReason.UNIQUE_NAME)
    elif len(named_anchors) > 1:
        reference = ReferenceKind.MULTI_PARTICIPANT
        candidates = tuple(
            AddresseeCandidate(AddresseeKind.RECENT_PARTICIPANT, offset)
            for offset in named_anchors[:MAX_ADDRESSEE_CANDIDATES]
        )
        reasons.append(PlannerReason.MULTIPLE_NAMES)
    elif person_pronoun:
        reasons.append(PlannerReason.PERSON_PRONOUN)
        if len(speakers) == 1:
            reference = ReferenceKind.DEICTIC_TURN
            reference_anchor = speakers[0][1]
            candidates = (
                AddresseeCandidate(AddresseeKind.RECENT_PARTICIPANT, reference_anchor),
            )
        elif len(speakers) > 1:
            reference = ReferenceKind.AMBIGUOUS
            candidates = (AddresseeCandidate(AddresseeKind.UNKNOWN),)
            unresolved = True
            reasons.append(PlannerReason.MULTIPLE_ANCHORS)
        else:
            reference = ReferenceKind.AMBIGUOUS
            candidates = (AddresseeCandidate(AddresseeKind.UNKNOWN),)
            unresolved = True
            reasons.append(PlannerReason.MISSING_ANCHOR)
    elif deictic:
        reasons.append(PlannerReason.DEICTIC_REFERENCE)
        anchors = _best_topic_anchors(text, turns)
        if anchors and (len(anchors) == 1 or anchors[0][1] > anchors[1][1]):
            reference = ReferenceKind.DEICTIC_TURN
            reference_anchor = anchors[0][0]
        elif turns:
            reference = ReferenceKind.DEICTIC_TURN
            reference_anchor = 1
        else:
            reference = ReferenceKind.AMBIGUOUS
            unresolved = True
            reasons.append(PlannerReason.MISSING_ANCHOR)
        candidates = (
            AddresseeCandidate(AddresseeKind.CURRENT_SENDER)
            if value.route is dialogue_frame.DialogueRoute.DIRECT
            else AddresseeCandidate(AddresseeKind.GROUP)
        ,)
    elif _GROUP_ADDRESS_RE.search(text):
        reference = ReferenceKind.NONE
        candidates = (AddresseeCandidate(AddresseeKind.GROUP),)
    elif value.route is dialogue_frame.DialogueRoute.DIRECT:
        reference = ReferenceKind.NONE
        candidates = (AddresseeCandidate(AddresseeKind.CURRENT_SENDER),)
    else:
        reference = ReferenceKind.NONE
        candidates = (
            AddresseeCandidate(AddresseeKind.GROUP)
            if len(speakers) > 1
            else AddresseeCandidate(AddresseeKind.UNKNOWN)
        ,)

    topic_anchors = _best_topic_anchors(text, turns)
    unique_topic_anchor = None
    if topic_anchors and (len(topic_anchors) == 1 or topic_anchors[0][1] > topic_anchors[1][1]):
        unique_topic_anchor = topic_anchors[0][0]
    structured_correction = bool(
        signals.is_correction or _STRUCTURED_CORRECTION_RE.search(text)
    )
    if structured_correction:
        relation = ThreadRelation.CORRECTION
        thread_anchor = reference_anchor or unique_topic_anchor or (1 if turns else None)
        reasons.append(PlannerReason.CORRECTION_SIGNAL)
    elif reference is ReferenceKind.MULTI_PARTICIPANT:
        relation = ThreadRelation.CONTINUATION
        thread_anchor = min(named_anchors) if named_anchors else None
    elif reference is ReferenceKind.NAMED_PARTICIPANT:
        thread_anchor = reference_anchor
        relation = (
            ThreadRelation.CALLBACK
            if reference_anchor is not None
            and reference_anchor > 1
            and _CALLBACK_RE.search(text)
            else ThreadRelation.CONTINUATION
        )
    elif _CALLBACK_RE.search(text) or (unique_topic_anchor is not None and unique_topic_anchor > 1):
        relation = ThreadRelation.CALLBACK
        thread_anchor = reference_anchor or unique_topic_anchor
        reasons.append(PlannerReason.OLDER_TOPIC_MATCH if unique_topic_anchor else PlannerReason.CALLBACK_SIGNAL)
        if thread_anchor is None:
            relation = ThreadRelation.UNKNOWN
            unresolved = True
            reasons.append(PlannerReason.MISSING_ANCHOR)
    elif value.current.reply_to_bot or quote:
        relation = ThreadRelation.CONTINUATION
        thread_anchor = reference_anchor or (1 if turns else None)
    elif signals.is_short_followup or deictic:
        relation = ThreadRelation.CONTINUATION if turns else ThreadRelation.UNKNOWN
        thread_anchor = reference_anchor or (1 if turns else None)
        reasons.append(PlannerReason.SHORT_FOLLOWUP)
        if not turns:
            unresolved = True
            reasons.append(PlannerReason.MISSING_ANCHOR)
    elif unique_topic_anchor == 1:
        relation = ThreadRelation.CONTINUATION
        thread_anchor = 1
        reasons.append(PlannerReason.IMMEDIATE_TOPIC_MATCH)
    elif unique_topic_anchor is not None:
        relation = ThreadRelation.CALLBACK
        thread_anchor = unique_topic_anchor
        reasons.append(PlannerReason.OLDER_TOPIC_MATCH)
    else:
        relation = ThreadRelation.NEW_TOPIC
        thread_anchor = None

    speech_act, intent, speech_reason = _treatment_speech_intent(text, signals)
    if speech_reason is not None:
        reasons.append(speech_reason)
    if reference is ReferenceKind.AMBIGUOUS:
        unresolved = True
    if unresolved:
        confidence = PlannerConfidence.LOW
    elif reference_anchor is not None or thread_anchor is not None or speech_act in {
        SpeechAct.CORRECTION,
        SpeechAct.REQUEST,
        SpeechAct.CLARIFICATION,
        SpeechAct.RHETORICAL,
    }:
        confidence = PlannerConfidence.HIGH
    else:
        confidence = PlannerConfidence.MEDIUM
    return DialogueSemanticPlan(
        schema_version=SCHEMA_VERSION,
        planner_version=TREATMENT_VERSION,
        route=value.route,
        thread_relation=relation,
        thread_anchor_offset=thread_anchor,
        reference_kind=reference,
        reference_anchor_offset=reference_anchor,
        speech_act=speech_act,
        intent=DialogueIntent.UNKNOWN if unresolved and intent is DialogueIntent.INFORMATION else intent,
        addressee_candidates=candidates,
        unresolved_intent=unresolved,
        confidence=confidence,
        reasons=tuple(dict.fromkeys(reasons))[:MAX_REASONS],
    )


def compare_planners(frame: object) -> PlannerComparison:
    value = _validated_frame(frame)
    control = legacy_control_plan(value)
    treatment = relation_aware_treatment_plan(value)
    (
        thread_match,
        reference_match,
        addressee_match,
        intent_match,
        projected_fallback,
    ) = _comparison_flags(control, treatment)
    return PlannerComparison(
        control=control,
        treatment=treatment,
        thread_match=thread_match,
        reference_match=reference_match,
        addressee_match=addressee_match,
        intent_match=intent_match,
        projected_fallback_to_control=projected_fallback,
    )


def is_shadow_candidate(frame: object) -> bool:
    value = _validated_frame(frame)
    text = _clean(value.current_user_text, 600)
    signals = conversation_state.classify_turn_signals(text)
    turns = _semantic_turns(value)
    return bool(
        _has_quote(value)
        or value.current.reply_to_bot
        or signals.is_correction
        or signals.is_short_followup
        or _DEICTIC_RE.search(text)
        or _PERSON_PRONOUN_RE.search(f" {text} ")
        or _CALLBACK_RE.search(text)
        or _CLARIFY_RE.search(text)
        or _HELP_RE.search(text)
        or _RHETORICAL_RE.search(text)
        or len(_named_anchors(text, turns)) > 0
    )


@dataclass(frozen=True, slots=True)
class DialoguePlannerShadowConfig:
    enabled: bool = False
    allowed_group_ids: frozenset[int] = field(default_factory=frozenset, repr=False)

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool:
            raise _error("planner:config")
        if type(self.allowed_group_ids) is not frozenset or any(
            type(value) is not int or value <= 0 for value in self.allowed_group_ids
        ):
            raise _error("planner:config")

    @property
    def active(self) -> bool:
        return self.enabled and bool(self.allowed_group_ids)

    def allows(self, group_id: object) -> bool:
        return self.active and type(group_id) is int and group_id in self.allowed_group_ids


@dataclass(frozen=True, slots=True)
class DialoguePlannerShadowObservation:
    eligible: bool
    comparison: PlannerComparison = field(repr=False)
    latency_ms: float
    utc_date: str = field(repr=False)

    def __post_init__(self) -> None:
        if type(self.eligible) is not bool:
            raise _error("planner:observation")
        if type(self.comparison) is not PlannerComparison:
            raise _error("planner:observation")
        object.__setattr__(
            self,
            "comparison",
            PlannerComparison(
                control=self.comparison.control,
                treatment=self.comparison.treatment,
                thread_match=self.comparison.thread_match,
                reference_match=self.comparison.reference_match,
                addressee_match=self.comparison.addressee_match,
                intent_match=self.comparison.intent_match,
                projected_fallback_to_control=self.comparison.projected_fallback_to_control,
            ),
        )
        if type(self.latency_ms) not in {int, float} or not math.isfinite(float(self.latency_ms)):
            raise _error("planner:latency")
        object.__setattr__(
            self,
            "latency_ms",
            round(max(0.0, min(MAX_LATENCY_MS, float(self.latency_ms))), 3),
        )
        if type(self.utc_date) is not str or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", self.utc_date):
            raise _error("planner:date")
        try:
            parsed_date = datetime.strptime(self.utc_date, "%Y-%m-%d").date()
        except ValueError:
            raise _error("planner:date") from None
        if parsed_date.isoformat() != self.utc_date:
            raise _error("planner:date")

    def stat_fields(self) -> dict[str, object]:
        treatment = self.comparison.treatment
        return {
            "route": treatment.route.value,
            "eligible": self.eligible,
            "thread_match": self.comparison.thread_match,
            "reference_match": self.comparison.reference_match,
            "addressee_match": self.comparison.addressee_match,
            "intent_match": self.comparison.intent_match,
            "projected_fallback": self.comparison.projected_fallback_to_control,
            "confidence": treatment.confidence.value,
            "thread_relation": treatment.thread_relation.value,
            "reference_kind": treatment.reference_kind.value,
            "speech_act": treatment.speech_act.value,
            "intent": treatment.intent.value,
            "duration_ms": self.latency_ms,
        }


class DialoguePlannerShadowAggregate:
    """Fixed-size process-local counters without content or identifiers."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.reset()

    @staticmethod
    def _increment(value: int, amount: int = 1) -> int:
        return min(_MAX_COUNTER, max(0, value) + max(0, amount))

    def reset(self) -> None:
        with getattr(self, "_lock", threading.RLock()):
            self._observations = 0
            self._eligible = 0
            self._errors = 0
            self._routes = Counter({route.value: 0 for route in dialogue_frame.DialogueRoute})
            self._agreement = Counter({
                "thread_match": 0,
                "reference_match": 0,
                "addressee_match": 0,
                "intent_match": 0,
                "any_disagreement": 0,
            })
            self._fallbacks = 0
            self._confidence = Counter({item.value: 0 for item in PlannerConfidence})
            self._thread = Counter({item.value: 0 for item in ThreadRelation})
            self._reference = Counter({item.value: 0 for item in ReferenceKind})
            self._speech_act = Counter({item.value: 0 for item in SpeechAct})
            self._intent = Counter({item.value: 0 for item in DialogueIntent})
            self._latency_count = 0
            self._latency_total_ms = 0.0
            self._latency_max_ms = 0.0
            self._latency_buckets = Counter({str(bound): 0 for bound in LATENCY_BUCKETS_MS})
            self._dates: set[str] = set()

    def record_error(self) -> None:
        with self._lock:
            self._errors = self._increment(self._errors)

    def record(self, value: DialoguePlannerShadowObservation) -> None:
        if type(value) is not DialoguePlannerShadowObservation:
            raise _error("planner:observation")
        with self._lock:
            comparison = value.comparison
            treatment = comparison.treatment
            self._observations = self._increment(self._observations)
            self._eligible = self._increment(self._eligible, int(value.eligible))
            self._routes[treatment.route.value] = self._increment(self._routes[treatment.route.value])
            for name in ("thread_match", "reference_match", "addressee_match", "intent_match"):
                self._agreement[name] = self._increment(
                    self._agreement[name],
                    int(getattr(comparison, name)),
                )
            self._agreement["any_disagreement"] = self._increment(
                self._agreement["any_disagreement"],
                int(comparison.any_disagreement),
            )
            self._fallbacks = self._increment(
                self._fallbacks,
                int(comparison.projected_fallback_to_control),
            )
            self._confidence[treatment.confidence.value] = self._increment(
                self._confidence[treatment.confidence.value]
            )
            self._thread[treatment.thread_relation.value] = self._increment(
                self._thread[treatment.thread_relation.value]
            )
            self._reference[treatment.reference_kind.value] = self._increment(
                self._reference[treatment.reference_kind.value]
            )
            self._speech_act[treatment.speech_act.value] = self._increment(
                self._speech_act[treatment.speech_act.value]
            )
            self._intent[treatment.intent.value] = self._increment(
                self._intent[treatment.intent.value]
            )
            self._latency_count = self._increment(self._latency_count)
            self._latency_total_ms = min(
                float(_MAX_COUNTER),
                self._latency_total_ms + value.latency_ms,
            )
            self._latency_max_ms = max(self._latency_max_ms, value.latency_ms)
            for bound in LATENCY_BUCKETS_MS:
                if value.latency_ms <= bound:
                    key = str(bound)
                    self._latency_buckets[key] = self._increment(self._latency_buckets[key])
            if len(self._dates) < 32:
                self._dates.add(value.utc_date)

    def snapshot(self, config: DialoguePlannerShadowConfig) -> dict[str, object]:
        if type(config) is not DialoguePlannerShadowConfig:
            raise _error("planner:config")
        with self._lock:
            mean = self._latency_total_ms / self._latency_count if self._latency_count else 0.0
            return {
                "schema_version": SCHEMA_VERSION,
                "control_version": CONTROL_VERSION,
                "treatment_version": TREATMENT_VERSION,
                "enabled": config.enabled,
                "active": config.active,
                "allowlisted_group_count": len(config.allowed_group_ids),
                "content_hidden": True,
                "identifiers_hidden": True,
                "persistent_aggregate": False,
                "production_routing_unchanged": True,
                "prompt_generation_send_unchanged": True,
                "remote_calls": 0,
                "observations": self._observations,
                "eligible": self._eligible,
                "errors": self._errors,
                "distinct_utc_dates": len(self._dates),
                "routes": {route.value: self._routes[route.value] for route in dialogue_frame.DialogueRoute},
                "agreement": dict(self._agreement),
                "projected_fallbacks": self._fallbacks,
                "confidence": {item.value: self._confidence[item.value] for item in PlannerConfidence},
                "thread_relation": {item.value: self._thread[item.value] for item in ThreadRelation},
                "reference_kind": {item.value: self._reference[item.value] for item in ReferenceKind},
                "speech_act": {item.value: self._speech_act[item.value] for item in SpeechAct},
                "intent": {item.value: self._intent[item.value] for item in DialogueIntent},
                "latency_ms": {
                    "count": self._latency_count,
                    "mean": round(mean, 3),
                    "max": round(self._latency_max_ms, 3),
                    "cumulative_buckets": {
                        str(bound): self._latency_buckets[str(bound)]
                        for bound in LATENCY_BUCKETS_MS
                    },
                },
            }


class DialoguePlannerShadowObserver:
    """Run one local comparison and return the exact input frame on every path."""

    def __init__(
        self,
        config: DialoguePlannerShadowConfig = DialoguePlannerShadowConfig(),
        *,
        on_observation: Callable[[DialoguePlannerShadowObservation], None] | None = None,
        on_error: Callable[[], None] | None = None,
        monotonic: Callable[[], float] = time.perf_counter,
        utc_now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        if type(config) is not DialoguePlannerShadowConfig:
            raise _error("planner:config")
        self.config = config
        self.aggregate = DialoguePlannerShadowAggregate()
        self._on_observation = on_observation
        self._on_error = on_error
        self._monotonic = monotonic
        self._utc_now = utc_now

    def allows(self, group_id: object) -> bool:
        return self.config.allows(group_id)

    def reset(self) -> None:
        self.aggregate.reset()

    def record_error(self) -> None:
        self.aggregate.record_error()
        try:
            if self._on_error is not None:
                self._on_error()
        except Exception:
            pass

    def summary(self) -> dict[str, object]:
        return self.aggregate.snapshot(self.config)

    def observe(
        self,
        *,
        group_id: object,
        frame: dialogue_frame.ConversationFrame,
    ) -> dialogue_frame.ConversationFrame:
        if not self.config.allows(group_id):
            return frame
        try:
            started = self._monotonic()
            comparison = compare_planners(frame)
            elapsed_ms = (self._monotonic() - started) * 1000.0
            now = self._utc_now()
            if type(now) is not datetime or now.tzinfo is None:
                raise _error("planner:clock")
            observation = DialoguePlannerShadowObservation(
                eligible=is_shadow_candidate(frame),
                comparison=comparison,
                latency_ms=elapsed_ms,
                utc_date=now.astimezone(timezone.utc).date().isoformat(),
            )
            self.aggregate.record(observation)
            try:
                if self._on_observation is not None:
                    self._on_observation(observation)
            except Exception:
                self.record_error()
        except Exception:
            self.record_error()
        return frame
