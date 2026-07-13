"""Deterministic feedback classification and aggregate-update planning."""
from __future__ import annotations

import re

from .feedback_contracts import (
    AggregateFeedbackUpdate,
    CanonicalFeedbackEvent,
    FeedbackEventKind,
    FeedbackPolarity,
    FeedbackSignal,
    FeedbackSignalKind,
    FeedbackStrength,
    FeedbackTarget,
    StyleApplicationTrace,
)


_APPROVAL_RE = re.compile(
    r"(?:你)?(?:说得好|说得对)|这样挺好|这个风格好|"
    r"这次可以|舒服多了|喜欢这样|"
    r"^(?:就这样|靠谱|不错)[。.!！~～]*$"
)
_POSITIVE_CONTINUATION_RE = re.compile(
    r"(?:这下|这个回答|刚才那句)?(?:真)?有用(?:多了|了)?(?![吗么？?])|"
    r"(?:问题)?解决了|确实如此"
)
_CORRECTION_RE = re.compile(
    r"^(?:不对|错了|说错了|不是这个意思|别乱说|又串了|别这样说|改一下)(?:[，,。.!?！？\s]|$)|"
    r"(?:你|刚才|这个回答|你说的).{0,8}(?:不对|错了|说错了|又串了)"
)
_LAUGHTER_RE = re.compile(r"(?:哈哈+|笑死|hhh+|lol|难绷|乐了)", re.IGNORECASE)
_ACK_RE = re.compile(r"^(?:嗯|哦|噢|行|好|好的|知道了|明白了|懂了|收到|确实|可以|谢了|谢谢|ok|okay)[。.!！~～]?$", re.IGNORECASE)
_REJECTION_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("nickname", re.compile(r"(?:别|不要)(?:这么)?(?:叫|称呼)我|别用这个称呼")),
    ("mild_teasing", re.compile(r"(?:别|不要)(?:调侃|损|拿我开玩笑)")),
    ("answer_detail", re.compile(r"(?:别展开|太啰嗦|废话太多|短点说|别这么短|说详细点)")),
    ("directness", re.compile(r"(?:别这么冲|委婉点|别绕|直接点)")),
    ("emoji_density", re.compile(r"(?:别|不要|少)(?:用|发)?表情")),
    ("code_switching", re.compile(r"(?:别|不要)夹英文|全中文")),
)


def text_feedback_flags(value: object) -> dict[str, object]:
    """Extract transient booleans only; callers must not retain the source text."""
    if type(value) is not str or not value or len(value) > 320:
        return {
            "explicit_approval": False,
            "explicit_correction": False,
            "positive_continuation": False,
            "rejected_preferences": (),
            "laughter": False,
            "acknowledgement": False,
        }
    compact = re.sub(r"\s+", " ", value).strip()
    rejected = tuple(name for name, pattern in _REJECTION_RULES if pattern.search(compact))
    return {
        "explicit_approval": bool(_APPROVAL_RE.search(compact)),
        "explicit_correction": bool(_CORRECTION_RE.search(compact)),
        "positive_continuation": bool(_POSITIVE_CONTINUATION_RE.search(compact)),
        "rejected_preferences": rejected,
        "laughter": bool(_LAUGHTER_RE.search(compact)),
        "acknowledgement": bool(_ACK_RE.fullmatch(compact)),
    }


def classify_feedback(event: CanonicalFeedbackEvent) -> FeedbackSignal:
    if type(event) is not CanonicalFeedbackEvent:
        return FeedbackSignal()
    related = bool(event.reply_key or event.direct_to_bot or event.reply_to_bot or event.kind in {
        FeedbackEventKind.ADMIN, FeedbackEventKind.GUARD,
    })
    if not related:
        return FeedbackSignal()
    if event.kind is FeedbackEventKind.ADMIN and event.administrator and event.admin_disable:
        return FeedbackSignal(FeedbackSignalKind.ADMIN_DISABLE, FeedbackPolarity.NEGATIVE, FeedbackStrength.HIGH)
    if event.kind is FeedbackEventKind.DELETE and event.deleted and event.reply_key:
        return FeedbackSignal(FeedbackSignalKind.MESSAGE_DELETION, FeedbackPolarity.NEGATIVE, FeedbackStrength.HIGH)
    if event.rejected_preferences:
        return FeedbackSignal(
            FeedbackSignalKind.PREFERENCE_REJECTION,
            FeedbackPolarity.NEGATIVE,
            FeedbackStrength.HIGH,
            event.rejected_preferences,
        )
    if event.explicit_correction:
        return FeedbackSignal(FeedbackSignalKind.EXPLICIT_CORRECTION, FeedbackPolarity.NEGATIVE, FeedbackStrength.HIGH)
    if event.kind is FeedbackEventKind.GUARD and event.guard_action == "retry":
        return FeedbackSignal(FeedbackSignalKind.NATURALNESS_REPAIR, FeedbackPolarity.NEGATIVE, FeedbackStrength.WEAK)
    if event.kind is FeedbackEventKind.ADMIN and event.administrator and event.admin_reinforce:
        return FeedbackSignal(FeedbackSignalKind.ADMIN_REINFORCE, FeedbackPolarity.POSITIVE, FeedbackStrength.HIGH)
    if event.explicit_approval:
        return FeedbackSignal(FeedbackSignalKind.EXPLICIT_APPROVAL, FeedbackPolarity.POSITIVE, FeedbackStrength.HIGH)
    if event.positive_quote and event.reply_to_bot and event.same_topic:
        return FeedbackSignal(FeedbackSignalKind.POSITIVE_QUOTE, FeedbackPolarity.POSITIVE, FeedbackStrength.HIGH)
    if event.reply_to_bot and event.same_topic and event.positive_continuation and not event.topic_change:
        return FeedbackSignal(FeedbackSignalKind.POSITIVE_CONTINUATION, FeedbackPolarity.POSITIVE, FeedbackStrength.HIGH)
    if event.laughter:
        return FeedbackSignal(FeedbackSignalKind.AMBIGUOUS_LAUGHTER, FeedbackPolarity.AMBIGUOUS, FeedbackStrength.WEAK)
    if event.acknowledgement:
        return FeedbackSignal(FeedbackSignalKind.AMBIGUOUS_ACKNOWLEDGEMENT, FeedbackPolarity.AMBIGUOUS, FeedbackStrength.WEAK)
    if event.topic_change:
        return FeedbackSignal(FeedbackSignalKind.AMBIGUOUS_TOPIC_CHANGE, FeedbackPolarity.AMBIGUOUS, FeedbackStrength.WEAK)
    if event.immediate_followup:
        return FeedbackSignal(FeedbackSignalKind.AMBIGUOUS_FOLLOWUP, FeedbackPolarity.AMBIGUOUS, FeedbackStrength.WEAK)
    if event.continued_activity:
        return FeedbackSignal(FeedbackSignalKind.AMBIGUOUS_ACTIVITY, FeedbackPolarity.AMBIGUOUS, FeedbackStrength.WEAK)
    if event.silence:
        return FeedbackSignal(FeedbackSignalKind.AMBIGUOUS_SILENCE, FeedbackPolarity.AMBIGUOUS, FeedbackStrength.WEAK)
    return FeedbackSignal()


def aggregate_updates(signal: FeedbackSignal, trace: StyleApplicationTrace) -> tuple[AggregateFeedbackUpdate, ...]:
    if type(signal) is not FeedbackSignal or type(trace) is not StyleApplicationTrace:
        return ()
    if signal.polarity is FeedbackPolarity.NONE:
        return ()
    updates: list[AggregateFeedbackUpdate] = []
    selected_user = set(signal.rejected_preferences)
    preference_rejection = signal.kind is FeedbackSignalKind.PREFERENCE_REJECTION
    if not preference_rejection:
        for name, value in trace.group_features:
            updates.append(_update(FeedbackTarget.GROUP, name, value, signal))
    for name, value in trace.user_preferences:
        if preference_rejection and name not in selected_user:
            continue
        updates.append(_update(FeedbackTarget.USER, name, value, signal))
    if not preference_rejection:
        for name, value in trace.session_bands:
            updates.append(_update(FeedbackTarget.SESSION, name, value, signal))
    return tuple(updates[:64])


def _update(target: FeedbackTarget, name: str, value: str, signal: FeedbackSignal) -> AggregateFeedbackUpdate:
    if signal.kind is FeedbackSignalKind.NATURALNESS_REPAIR:
        return AggregateFeedbackUpdate(target, name, value, repair_increment=1)
    if signal.polarity is FeedbackPolarity.POSITIVE:
        return AggregateFeedbackUpdate(target, name, value, positive_weight=1.0)
    if signal.polarity is FeedbackPolarity.NEGATIVE:
        return AggregateFeedbackUpdate(target, name, value, negative_weight=1.0)
    return AggregateFeedbackUpdate(target, name, value, ambiguous_weight=0.1)
