"""Pure deterministic social-state and reply-brief resolution.

Callers own transport parsing, author attribution, search policy, and bounded
text classification.  This module receives only typed signals and turns them
into one immutable decision shared by direct and proactive reply paths.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class ReplyRoute(_ValueEnum):
    DIRECT = "direct"


class ReplyMode(_ValueEnum):
    ANSWER = "answer"
    ACKNOWLEDGE = "acknowledge"
    BANTER = "banter"
    COMFORT = "comfort"
    CLARIFY = "clarify"
    DISAGREE = "disagree"


class Addressee(_ValueEnum):
    CURRENT_SENDER = "current_sender"
    QUOTED_SENDER = "quoted_sender"
    GROUP = "group"
    UNKNOWN = "unknown"


class Stance(_ValueEnum):
    DIRECT = "direct"
    TENTATIVE = "tentative"
    PLAYFUL = "playful"
    EMPATHETIC = "empathetic"
    NEUTRAL = "neutral"


class DetailLevel(_ValueEnum):
    FRAGMENT = "fragment"
    ONE_SENTENCE = "one_sentence"
    SHORT_EXPLANATION = "short_explanation"


class SocialRisk(_ValueEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class FactMode(_ValueEnum):
    LOCAL_CONTEXT = "local_context"
    STABLE_KNOWLEDGE = "stable_knowledge"
    SEARCHED = "searched"
    UNCERTAIN = "uncertain"


class Continuity(_ValueEnum):
    NEW_TOPIC = "new_topic"
    CONTINUATION = "continuation"
    CORRECTION = "correction"
    CALLBACK = "callback"


class EmotionalTemperature(_ValueEnum):
    COOL = "cool"
    WARM = "warm"
    HEATED = "heated"


class ConfidenceBand(_ValueEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class DecisionReason(_ValueEnum):
    DIRECT_QUESTION = "direct_question"
    SIMPLE_STATEMENT = "simple_statement"
    JOKE_SIGNAL = "joke_signal"
    VENT_SIGNAL = "vent_signal"
    CORRECTION_SIGNAL = "correction_signal"
    DISAGREEMENT_SIGNAL = "disagreement_signal"
    AMBIGUOUS_INTENT = "ambiguous_intent"
    SENSITIVE_FALLBACK = "sensitive_fallback"
    QUOTED_TARGET = "quoted_target"
    CURRENT_TARGET = "current_target"
    GROUP_TARGET = "group_target"
    UNKNOWN_TARGET = "unknown_target"
    SEARCH_UNCERTAIN = "search_uncertain"


_TOPIC_SPACE_RE = re.compile(r"\s+")
_TOPIC_SAFE_RE = re.compile(r"[^\w\u3400-\u9fff.+#-]+", re.UNICODE)
_MAX_TOPIC_CHARS = 48
_MAX_RECENT_TURNS = 16
_MAX_REASONS = 8
_JOKE_PHRASES = ("哈哈", "笑死", "绷不住", "离谱", "蚌埠住了","闹麻")
_VENT_PHRASES = ("累死", "好累", "困死", "烦死", "难受", "崩溃", "顶不住", "麻了", "不想干了")
_CORRECTION_PHRASES = (
    "不对", "说错了", "更正", "准确说", "你串疯了", "你串了", "你搞混了",
    "你弄反了", "你理解反了", "你说反了", "你看错了", "前后矛盾", "自相矛盾", "这不是矛盾",
)
_DISAGREE_PHRASES = ("不同意", "不认同", "不一定", "我觉得不", "扯淡", "但是吧")
_HOSTILE_PHRASES = ("傻逼", "废物", "去死", "妈的","fw")
_TECHNICAL_PHRASES = (
    "代码", "报错", "异常", "接口", "api", "python", "javascript", "配置", "环境变量",
    "数据库", "算法", "模型", "版本", "编译", "部署", "服务器",
)
_FACTUAL_PHRASES = (
    "谁", "什么", "多少", "哪天", "几点", "什么时候", "是真的吗", "结果", "对阵", "版本", "最新", "今天", "昨天",
)
_QUESTION_PHRASES = (
    "谁", "什么", "怎么", "为何", "为什么", "多少", "哪里", "哪个", "哪天",
    "哪位", "哪种", "几点", "何时", "是否", "能否", "可否",
)
_QUESTION_END_RE = re.compile(r"(?:吗|么|嘛)\s*[?？]?$")
_CORRECTION_RE = re.compile(r"(?:^|[，,。；;：:\s])不是[，,：:\s]+(?:是|应该|准确说)|应该改成")
_BARE_JOKE_RE = re.compile(r"^(?:乐+|草+)[!！?？~～。\s]*$")
_HOSTILE_ROLL_RE = re.compile(r"(?:^|[，,。；;！!：:\s])(?:你|给我)?滚(?:蛋|开|出去|一边去)?(?:$|[，,。；;！!：:\s])")


def _require_enum(value: object, enum_type: type[_ValueEnum], field_name: str) -> None:
    if type(value) is not enum_type:
        raise TypeError(f"{field_name} must use its declared enum")


def _bounded_bool(value: object, field_name: str) -> None:
    if type(value) is not bool:
        raise TypeError(f"{field_name} must be boolean")


def _bounded_int(value: object, field_name: str, maximum: int) -> None:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"invalid {field_name}")


def normalize_topic_label(value: object) -> str:
    if type(value) is not str:
        raise TypeError("topic label must be text")
    clean = _TOPIC_SPACE_RE.sub(" ", value.replace("\x00", " ")).strip().casefold()
    clean = _TOPIC_SAFE_RE.sub(" ", clean)
    clean = _TOPIC_SPACE_RE.sub(" ", clean).strip(" .+-#")
    return (clean or "general")[:_MAX_TOPIC_CHARS]


def _contains(text: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase.casefold() in text.casefold() for phrase in phrases)


def classify_turn_signals(
    text: str,
    *,
    is_bot_turn: bool = False,
    is_sensitive: bool = False,
) -> "TurnSignals":
    """Classify bounded canonical text without parsing transport or search state."""
    if type(text) is not str:
        raise TypeError("turn text must be text")
    _bounded_bool(is_bot_turn, "is_bot_turn")
    _bounded_bool(is_sensitive, "is_sensitive")
    clean = re.sub(r"\s+", " ", text.replace("\x00", " ")).strip()[:300]
    topic = re.sub(r"[@＠]\S+", " ", clean)
    topic = re.sub(r"[?？!！。,.，、:：;；~～]+", " ", topic)
    topic = re.sub(r"\b(?:esti|estilord|esti1ord|bot)\b", " ", topic, flags=re.IGNORECASE)
    topic = re.sub(r"\s+", " ", topic).strip() or "general"
    question = bool("?" in clean or "？" in clean or _QUESTION_END_RE.search(clean) or _contains(clean, _QUESTION_PHRASES))
    compact = re.sub(r"\s+", "", clean)
    return TurnSignals(
        topic=topic[:_MAX_TOPIC_CHARS],
        is_question=question,
        is_joke=_contains(clean, _JOKE_PHRASES) or bool(_BARE_JOKE_RE.fullmatch(clean)),
        is_vent=_contains(clean, _VENT_PHRASES),
        is_correction=_contains(clean, _CORRECTION_PHRASES) or bool(_CORRECTION_RE.search(clean)),
        is_disagreement=_contains(clean, _DISAGREE_PHRASES),
        is_hostile=_contains(clean, _HOSTILE_PHRASES) or bool(_HOSTILE_ROLL_RE.search(clean)),
        is_sensitive=is_sensitive,
        is_factual=question and _contains(clean, _FACTUAL_PHRASES),
        is_technical=_contains(clean, _TECHNICAL_PHRASES),
        is_short_followup=len(compact) <= 12,
        is_bot_turn=is_bot_turn,
    )


@dataclass(frozen=True, slots=True, repr=False)
class TurnSignals:
    """Bounded caller-classified signals for one already-attributed turn."""

    topic: str = field(repr=False)
    is_question: bool = False
    is_joke: bool = False
    is_vent: bool = False
    is_correction: bool = False
    is_disagreement: bool = False
    is_hostile: bool = False
    is_sensitive: bool = False
    is_factual: bool = False
    is_technical: bool = False
    is_short_followup: bool = False
    is_bot_turn: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "topic", normalize_topic_label(self.topic))
        for name in (
            "is_question", "is_joke", "is_vent", "is_correction",
            "is_disagreement", "is_hostile", "is_sensitive", "is_factual",
            "is_technical", "is_short_followup", "is_bot_turn",
        ):
            _bounded_bool(getattr(self, name), name)

    def __repr__(self) -> str:
        enabled = sum(
            bool(getattr(self, name))
            for name in self.__dataclass_fields__
            if name != "topic"
        )
        return f"TurnSignals(signal_count={enabled}, topic_chars={len(self.topic)})"


def _safe_turns(value: object) -> tuple[TurnSignals, ...]:
    if type(value) not in {tuple, list}:
        raise TypeError("recent turns must be a tuple or list")
    if len(value) > _MAX_RECENT_TURNS:
        raise ValueError("too many recent turns")
    copied = tuple(value)
    if not all(type(item) is TurnSignals for item in copied):
        raise TypeError("recent turns contain invalid values")
    return copied


@dataclass(frozen=True, slots=True, repr=False)
class ConversationInput:
    route: ReplyRoute
    current: TurnSignals
    recent: tuple[TurnSignals, ...] = ()
    fact_mode: FactMode = FactMode.LOCAL_CONTEXT
    quoted_sender_present: bool = False
    quote_is_target: bool = False
    reply_to_bot: bool = False
    explicit_group_address: bool = False
    ambiguous_intent: bool = False
    callback_signal: bool = False
    active_speaker_count: int = 1
    recent_bot_turn_count: int = 0

    def __post_init__(self) -> None:
        _require_enum(self.route, ReplyRoute, "route")
        if type(self.current) is not TurnSignals:
            raise TypeError("current turn must be TurnSignals")
        object.__setattr__(self, "recent", _safe_turns(self.recent))
        _require_enum(self.fact_mode, FactMode, "fact_mode")
        for name in (
            "quoted_sender_present", "quote_is_target", "reply_to_bot",
            "explicit_group_address", "ambiguous_intent", "callback_signal",
        ):
            _bounded_bool(getattr(self, name), name)
        _bounded_int(self.active_speaker_count, "active speaker count", 32)
        _bounded_int(self.recent_bot_turn_count, "recent bot turn count", 16)

    def __repr__(self) -> str:
        return (
            "ConversationInput("
            f"route={self.route.value!r}, recent_count={len(self.recent)}, "
            f"active_speaker_count={self.active_speaker_count}, "
            f"recent_bot_turn_count={self.recent_bot_turn_count})"
        )


@dataclass(frozen=True, slots=True, repr=False)
class ConversationState:
    addressee: Addressee
    continuity: Continuity
    emotional_temperature: EmotionalTemperature
    active_speaker_count: int
    recent_bot_turn_count: int
    question: bool
    joke: bool
    vent: bool
    correction: bool
    topic: str = field(repr=False)

    def __post_init__(self) -> None:
        for name, enum_type in (
            ("addressee", Addressee), ("continuity", Continuity),
            ("emotional_temperature", EmotionalTemperature),
        ):
            _require_enum(getattr(self, name), enum_type, name)
        _bounded_int(self.active_speaker_count, "active speaker count", 32)
        _bounded_int(self.recent_bot_turn_count, "recent bot turn count", 16)
        for name in ("question", "joke", "vent", "correction"):
            _bounded_bool(getattr(self, name), name)
        object.__setattr__(self, "topic", normalize_topic_label(self.topic))

    def __repr__(self) -> str:
        return (
            "ConversationState("
            f"addressee={self.addressee.value!r}, continuity={self.continuity.value!r}, "
            f"emotional_temperature={self.emotional_temperature.value!r}, "
            f"active_speaker_count={self.active_speaker_count}, "
            f"recent_bot_turn_count={self.recent_bot_turn_count})"
        )


def _safe_reasons(value: object) -> tuple[DecisionReason, ...]:
    if type(value) not in {tuple, list}:
        raise TypeError("decision reasons must be a tuple or list")
    if len(value) > _MAX_REASONS:
        raise ValueError("too many decision reasons")
    copied = tuple(value)
    if not all(type(item) is DecisionReason for item in copied):
        raise TypeError("decision reasons contain invalid values")
    return copied


@dataclass(frozen=True, slots=True, repr=False)
class ReplyBrief:
    mode: ReplyMode
    addressee: Addressee
    topic: str = field(repr=False)
    stance: Stance = Stance.NEUTRAL
    detail: DetailLevel = DetailLevel.ONE_SENTENCE
    social_risk: SocialRisk = SocialRisk.LOW
    fact_mode: FactMode = FactMode.LOCAL_CONTEXT
    continuity: Continuity = Continuity.NEW_TOPIC
    confidence: ConfidenceBand = ConfidenceBand.MEDIUM
    reasons: tuple[DecisionReason, ...] = ()

    def __post_init__(self) -> None:
        for name, enum_type in (
            ("mode", ReplyMode), ("addressee", Addressee), ("stance", Stance),
            ("detail", DetailLevel), ("social_risk", SocialRisk),
            ("fact_mode", FactMode), ("continuity", Continuity),
            ("confidence", ConfidenceBand),
        ):
            _require_enum(getattr(self, name), enum_type, name)
        object.__setattr__(self, "topic", normalize_topic_label(self.topic))
        object.__setattr__(self, "reasons", _safe_reasons(self.reasons))

    def __repr__(self) -> str:
        return (
            "ReplyBrief("
            f"mode={self.mode.value!r}, addressee={self.addressee.value!r}, "
            f"stance={self.stance.value!r}, detail={self.detail.value!r}, "
            f"social_risk={self.social_risk.value!r}, fact_mode={self.fact_mode.value!r}, "
            f"continuity={self.continuity.value!r}, confidence={self.confidence.value!r}, "
            f"reason_count={len(self.reasons)}, topic_chars={len(self.topic)})"
        )


@dataclass(frozen=True, slots=True, repr=False)
class ReplyDecision:
    state: ConversationState
    brief: ReplyBrief
    silence: None = None

    def __post_init__(self) -> None:
        if type(self.state) is not ConversationState:
            raise TypeError("state must be ConversationState")
        if type(self.brief) is not ReplyBrief:
            raise TypeError("brief must be ReplyBrief")
        if self.silence is not None:
            raise TypeError("silence is not supported")

    def __repr__(self) -> str:
        return "ReplyDecision(send=True, has_silence=False)"

    @property
    def should_send(self) -> bool:
        return True


def _derive_addressee(value: ConversationInput) -> tuple[Addressee, DecisionReason]:
    if value.explicit_group_address:
        return Addressee.GROUP, DecisionReason.GROUP_TARGET
    if value.quote_is_target and value.quoted_sender_present:
        return Addressee.QUOTED_SENDER, DecisionReason.QUOTED_TARGET
    if value.route is ReplyRoute.DIRECT:
        return Addressee.CURRENT_SENDER, DecisionReason.CURRENT_TARGET
    if value.active_speaker_count > 1:
        return Addressee.GROUP, DecisionReason.GROUP_TARGET
    return Addressee.UNKNOWN, DecisionReason.UNKNOWN_TARGET


def _derive_continuity(value: ConversationInput) -> Continuity:
    if value.current.is_correction:
        return Continuity.CORRECTION
    if value.callback_signal:
        return Continuity.CALLBACK
    prior_topics = {turn.topic for turn in value.recent[-4:] if not turn.is_bot_turn}
    if (
        value.reply_to_bot
        or (value.current.is_short_followup and bool(value.recent))
        or value.current.topic in prior_topics
    ):
        return Continuity.CONTINUATION
    return Continuity.NEW_TOPIC


def _derive_temperature(value: ConversationInput) -> EmotionalTemperature:
    signals = (value.current, *value.recent[-3:])
    if any(turn.is_hostile or turn.is_sensitive for turn in signals):
        return EmotionalTemperature.HEATED
    if value.current.is_joke or value.current.is_vent:
        return EmotionalTemperature.WARM
    return EmotionalTemperature.COOL


def derive_conversation_state(value: ConversationInput) -> ConversationState:
    if type(value) is not ConversationInput:
        raise TypeError("conversation input must be ConversationInput")
    addressee, _reason = _derive_addressee(value)
    return ConversationState(
        addressee=addressee,
        continuity=_derive_continuity(value),
        emotional_temperature=_derive_temperature(value),
        active_speaker_count=value.active_speaker_count,
        recent_bot_turn_count=value.recent_bot_turn_count,
        question=value.current.is_question,
        joke=value.current.is_joke,
        vent=value.current.is_vent,
        correction=value.current.is_correction,
        topic=value.current.topic,
    )


def _direct_brief(value: ConversationInput, state: ConversationState) -> ReplyBrief:
    addressee, target_reason = _derive_addressee(value)
    reasons: list[DecisionReason] = [target_reason]
    risk = SocialRisk.HIGH if value.current.is_sensitive else (
        SocialRisk.MEDIUM if value.current.is_hostile or value.current.is_disagreement else SocialRisk.LOW
    )
    confidence = ConfidenceBand.HIGH
    if value.ambiguous_intent:
        mode, stance, detail = ReplyMode.CLARIFY, Stance.NEUTRAL, DetailLevel.ONE_SENTENCE
        confidence = ConfidenceBand.LOW
        reasons.append(DecisionReason.AMBIGUOUS_INTENT)
    elif value.current.is_sensitive:
        mode, stance, detail = ReplyMode.CLARIFY, Stance.TENTATIVE, DetailLevel.ONE_SENTENCE
        confidence = ConfidenceBand.MEDIUM
        reasons.append(DecisionReason.SENSITIVE_FALLBACK)
    elif value.current.is_hostile:
        mode, stance, detail = ReplyMode.DISAGREE, Stance.DIRECT, DetailLevel.ONE_SENTENCE
        reasons.append(DecisionReason.DISAGREEMENT_SIGNAL)
    elif value.current.is_correction:
        mode, stance, detail = ReplyMode.ANSWER, Stance.NEUTRAL, DetailLevel.SHORT_EXPLANATION
        reasons.append(DecisionReason.CORRECTION_SIGNAL)
    elif value.current.is_vent and not value.current.is_hostile:
        mode, stance, detail = ReplyMode.COMFORT, Stance.EMPATHETIC, DetailLevel.ONE_SENTENCE
        reasons.append(DecisionReason.VENT_SIGNAL)
    elif value.current.is_joke and not value.current.is_hostile:
        mode, stance, detail = ReplyMode.BANTER, Stance.PLAYFUL, DetailLevel.FRAGMENT
        reasons.append(DecisionReason.JOKE_SIGNAL)
    elif value.current.is_disagreement:
        mode, stance, detail = ReplyMode.DISAGREE, Stance.DIRECT, DetailLevel.ONE_SENTENCE
        reasons.append(DecisionReason.DISAGREEMENT_SIGNAL)
    elif value.current.is_question:
        mode, stance = ReplyMode.ANSWER, Stance.DIRECT
        detail = DetailLevel.SHORT_EXPLANATION if value.current.is_technical else DetailLevel.ONE_SENTENCE
        reasons.append(DecisionReason.DIRECT_QUESTION)
    else:
        mode, stance, detail = ReplyMode.ACKNOWLEDGE, Stance.NEUTRAL, DetailLevel.FRAGMENT
        reasons.append(DecisionReason.SIMPLE_STATEMENT)
    if value.fact_mode is FactMode.UNCERTAIN:
        stance = Stance.TENTATIVE
        confidence = ConfidenceBand.LOW
        reasons.append(DecisionReason.SEARCH_UNCERTAIN)
    return ReplyBrief(
        mode=mode,
        addressee=addressee,
        topic=state.topic,
        stance=stance,
        detail=detail,
        social_risk=risk,
        fact_mode=value.fact_mode,
        continuity=state.continuity,
        confidence=confidence,
        reasons=tuple(reasons),
    )


def resolve_reply(value: ConversationInput) -> ReplyDecision:
    """Resolve direct reply social state and brief through one deterministic owner."""
    if type(value) is not ConversationInput:
        raise TypeError("conversation input must be ConversationInput")
    state = derive_conversation_state(value)
    return ReplyDecision(state=state, brief=_direct_brief(value, state))


_MODE_GUIDANCE = {
    ReplyMode.ANSWER: "先直接回答",
    ReplyMode.ACKNOWLEDGE: "顺着接一句",
    ReplyMode.BANTER: "顺着玩笑轻轻接梗",
    ReplyMode.COMFORT: "先接住情绪，温和回应",
    ReplyMode.CLARIFY: "只追问最关键的歧义",
    ReplyMode.DISAGREE: "直接表达不同看法，但别拱火",
}
_DETAIL_GUIDANCE = {
    DetailLevel.FRAGMENT: "用一个自然短句或短语",
    DetailLevel.ONE_SENTENCE: "控制在一句话",
    DetailLevel.SHORT_EXPLANATION: "先给结论，再补一句必要理由",
}


def style_guidance_for(brief: ReplyBrief) -> str:
    """Return deterministic positive wording guidance for the selected act."""
    if type(brief) is not ReplyBrief:
        raise TypeError("brief must be ReplyBrief")
    parts = [_MODE_GUIDANCE[brief.mode], _DETAIL_GUIDANCE[brief.detail]]
    if brief.continuity is Continuity.CORRECTION:
        parts.append("先核对自己先前的回答、引用原文和说话人；有错直接改，没有依据不反驳，也不盲目附和")
    if brief.stance is Stance.PLAYFUL:
        parts.append("可以轻微吐槽，但不攻击人")
    elif brief.stance is Stance.EMPATHETIC:
        parts.append("别调侃，也别急着讲道理")
    elif brief.stance is Stance.TENTATIVE:
        parts.append("不把推测说成确定事实")
    else:
        parts.append("语气自然，不写成报告")
    return "；".join(parts) + "。"


def brief_diagnostics(decision: ReplyDecision) -> dict[str, object]:
    """Return content-free, identifier-free passive diagnostics."""
    if type(decision) is not ReplyDecision:
        raise TypeError("decision must be ReplyDecision")
    brief = decision.brief
    return {
        "send": decision.should_send,
        "mode": brief.mode.value if brief else "silence",
        "addressee": decision.state.addressee.value,
        "continuity": decision.state.continuity.value,
        "emotional_temperature": decision.state.emotional_temperature.value,
        "fact_mode": brief.fact_mode.value,
        "confidence": brief.confidence.value,
        "reason_count": len(brief.reasons),
        "active_speaker_count": decision.state.active_speaker_count,
        "recent_bot_turn_count": decision.state.recent_bot_turn_count,
        "question": decision.state.question,
        "joke": decision.state.joke,
        "vent": decision.state.vent,
        "correction": decision.state.correction,
    }
