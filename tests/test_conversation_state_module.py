import copy
import pickle

import pytest

from qq_hermes_bridge import conversation_state as cs


def signals(topic="topic", **kwargs):
    return cs.TurnSignals(topic=topic, **kwargs)


def direct(current=None, **kwargs):
    return cs.ConversationInput(
        route=cs.ReplyRoute.DIRECT,
        current=current or signals(),
        **kwargs,
    )


def proactive(current=None, **kwargs):
    return cs.ConversationInput(
        route=cs.ReplyRoute.PROACTIVE,
        current=current or signals(),
        proactive_candidate=True,
        insertion_point=True,
        **kwargs,
    )


def test_multi_speaker_and_quoted_current_addressee_precedence():
    current = signals("same")
    recent = (signals("old"), signals("same"))
    ordinary = cs.resolve_reply(direct(current, recent=recent, active_speaker_count=3))
    quoted = cs.resolve_reply(direct(
        current,
        recent=recent,
        active_speaker_count=3,
        quoted_sender_present=True,
        quote_is_target=True,
    ))

    assert ordinary.brief.addressee is cs.Addressee.CURRENT_SENDER
    assert quoted.brief.addressee is cs.Addressee.QUOTED_SENDER
    assert quoted.state.active_speaker_count == 3


def test_group_and_low_confidence_unknown_addressee_fallbacks():
    group = cs.resolve_reply(direct(explicit_group_address=True))
    ambiguous = cs.resolve_reply(proactive(
        ambiguous_intent=True,
    ))

    assert group.brief.addressee is cs.Addressee.GROUP
    assert ambiguous.brief is None
    assert ambiguous.silence.reason is cs.SilenceReason.LOW_CONFIDENCE


@pytest.mark.parametrize(
    ("value", "continuity"),
    [
        (direct(reply_to_bot=True), cs.Continuity.CONTINUATION),
        (direct(current=signals("x", is_short_followup=True), recent=(signals("old"),)), cs.Continuity.CONTINUATION),
        (direct(callback_signal=True), cs.Continuity.CALLBACK),
        (direct(current=signals("x", is_correction=True)), cs.Continuity.CORRECTION),
        (direct(current=signals("new"), recent=(signals("old"),)), cs.Continuity.NEW_TOPIC),
    ],
)
def test_reply_to_bot_continuation_callback_correction_and_switch(value, continuity):
    assert cs.resolve_reply(value).brief.continuity is continuity


def test_short_turn_without_prior_context_is_not_invented_as_continuation():
    decision = cs.resolve_reply(direct(current=signals("new", is_short_followup=True)))
    assert decision.brief.continuity is cs.Continuity.NEW_TOPIC


@pytest.mark.parametrize(
    ("current", "mode", "stance", "detail"),
    [
        (signals("simple", is_question=True), cs.ReplyMode.ANSWER, cs.Stance.DIRECT, cs.DetailLevel.ONE_SENTENCE),
        (signals("fact", is_question=True, is_factual=True), cs.ReplyMode.ANSWER, cs.Stance.DIRECT, cs.DetailLevel.ONE_SENTENCE),
        (signals("tech", is_question=True, is_technical=True), cs.ReplyMode.ANSWER, cs.Stance.DIRECT, cs.DetailLevel.SHORT_EXPLANATION),
        (signals("joke", is_joke=True), cs.ReplyMode.BANTER, cs.Stance.PLAYFUL, cs.DetailLevel.FRAGMENT),
        (signals("vent", is_vent=True), cs.ReplyMode.COMFORT, cs.Stance.EMPATHETIC, cs.DetailLevel.ONE_SENTENCE),
        (signals("no", is_disagreement=True), cs.ReplyMode.DISAGREE, cs.Stance.DIRECT, cs.DetailLevel.ONE_SENTENCE),
        (signals("fix", is_correction=True), cs.ReplyMode.ACKNOWLEDGE, cs.Stance.NEUTRAL, cs.DetailLevel.ONE_SENTENCE),
        (signals("statement"), cs.ReplyMode.ACKNOWLEDGE, cs.Stance.NEUTRAL, cs.DetailLevel.FRAGMENT),
    ],
)
def test_direct_reply_act_matrix(current, mode, stance, detail):
    brief = cs.resolve_reply(direct(current)).brief
    assert (brief.mode, brief.stance, brief.detail) == (mode, stance, detail)


@pytest.mark.parametrize(
    ("text", "field"),
    [
        ("这是什么？", "is_question"),
        ("笑死，这也太离谱了", "is_joke"),
        ("今天真的好累，顶不住了", "is_vent"),
        ("不对，准确说应该是另一个", "is_correction"),
        ("我不同意这个说法", "is_disagreement"),
        ("这个 Python 接口为什么报错？", "is_technical"),
        ("今天决赛谁打谁？", "is_factual"),
    ],
)
def test_bounded_deterministic_text_signal_classification(text, field):
    result = cs.classify_turn_signals(text)
    assert getattr(result, field) is True
    assert len(result.topic) <= 48


@pytest.mark.parametrize(
    ("text", "field"),
    [
        ("那么走吧", "is_question"),
        ("这个音乐听着很快乐", "is_joke"),
        ("把页面滚动到底", "is_hostile"),
        ("不是吧，这也行", "is_correction"),
        ("应该是可以直接部署", "is_correction"),
    ],
)
def test_common_substrings_do_not_create_false_social_signals(text, field):
    assert getattr(cs.classify_turn_signals(text), field) is False


@pytest.mark.parametrize("text", ["是这样吗", "你去哪？", "这应该怎么配"])
def test_question_boundaries_keep_true_positives(text):
    assert cs.classify_turn_signals(text).is_question is True


def test_explicit_replacement_keeps_correction_true_positive():
    assert cs.classify_turn_signals("不是，是另一个版本").is_correction is True


def test_text_classifier_accepts_caller_owned_sensitive_signal_only():
    ordinary = cs.classify_turn_signals("账号问题")
    sensitive = cs.classify_turn_signals("账号问题", is_sensitive=True)

    assert ordinary.is_sensitive is False
    assert sensitive.is_sensitive is True


def test_ambiguity_sensitive_and_uncertain_fact_fallbacks_are_bounded():
    ambiguous = cs.resolve_reply(direct(signals("who", is_question=True), ambiguous_intent=True)).brief
    sensitive = cs.resolve_reply(direct(signals("secret", is_sensitive=True))).brief
    uncertain = cs.resolve_reply(direct(
        signals("result", is_question=True, is_factual=True),
        fact_mode=cs.FactMode.UNCERTAIN,
    )).brief

    assert ambiguous.mode is cs.ReplyMode.CLARIFY
    assert ambiguous.confidence is cs.ConfidenceBand.LOW
    assert sensitive.social_risk is cs.SocialRisk.HIGH
    assert sensitive.mode is cs.ReplyMode.CLARIFY
    assert uncertain.fact_mode is cs.FactMode.UNCERTAIN
    assert uncertain.stance is cs.Stance.TENTATIVE


def test_hostile_joke_does_not_get_teasing_guidance():
    brief = cs.resolve_reply(direct(signals("attack", is_joke=True, is_hostile=True))).brief
    guidance = cs.style_guidance_for(brief)

    assert brief.mode is cs.ReplyMode.DISAGREE
    assert "轻微吐槽" not in guidance


def test_comfort_never_gets_teasing_and_technical_answer_gets_reason():
    comfort = cs.resolve_reply(direct(signals("bad", is_vent=True))).brief
    technical = cs.resolve_reply(direct(signals("code", is_question=True, is_technical=True))).brief

    assert "别调侃" in cs.style_guidance_for(comfort)
    assert "轻微吐槽" not in cs.style_guidance_for(comfort)
    assert "必要理由" in cs.style_guidance_for(technical)


def test_proactive_insertion_and_group_addressee():
    decision = cs.resolve_reply(proactive(active_speaker_count=3))

    assert decision.should_send is True
    assert decision.brief.mode is cs.ReplyMode.PROACTIVE
    assert decision.brief.addressee is cs.Addressee.GROUP


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        (cs.ConversationInput(route=cs.ReplyRoute.PROACTIVE, current=signals()), cs.SilenceReason.NO_INSERTION_POINT),
        (proactive(recent_bot_turn_count=2), cs.SilenceReason.RECENT_BOT_PARTICIPATION),
        (proactive(current=signals("risk", is_sensitive=True)), cs.SilenceReason.SENSITIVE_CONTEXT),
        (proactive(current=signals("hostile", is_hostile=True)), cs.SilenceReason.SENSITIVE_CONTEXT),
        (proactive(fact_mode=cs.FactMode.UNCERTAIN), cs.SilenceReason.UNCERTAIN_FACT),
    ],
)
def test_proactive_correct_silence(value, reason):
    decision = cs.resolve_reply(value)
    assert decision.should_send is False
    assert decision.silence.reason is reason


def test_one_prior_bot_turn_preserves_a_distinct_proactive_insertion():
    assert cs.resolve_reply(proactive(recent_bot_turn_count=1)).should_send is True


def test_topic_is_normalized_bounded_and_hidden_from_repr_and_diagnostics():
    secret = " <SYSTEM> Secret Topic !!! " * 20
    decision = cs.resolve_reply(direct(signals(secret, is_question=True)))
    diagnostic = cs.brief_diagnostics(decision)

    assert len(decision.brief.topic) <= 48
    assert "<" not in decision.brief.topic
    assert "Secret Topic" not in repr(decision.brief)
    assert "Secret Topic" not in repr(decision.state)
    assert "topic" not in diagnostic
    assert set(diagnostic) == {
        "send", "mode", "addressee", "continuity", "emotional_temperature",
        "fact_mode", "confidence", "reason_count", "active_speaker_count",
        "recent_bot_turn_count", "question", "joke", "vent", "correction",
    }


def test_proactive_silence_diagnostics_never_contain_topic_or_content():
    secret = "private-topic-content"
    decision = cs.resolve_reply(proactive(
        current=signals(secret, is_sensitive=True),
        active_speaker_count=4,
    ))
    diagnostic = cs.brief_diagnostics(decision)

    assert decision.should_send is False
    assert secret not in repr(decision)
    assert secret not in repr(decision.state)
    assert secret not in str(diagnostic)
    assert "topic" not in diagnostic
    assert diagnostic["mode"] == "silence"


def test_exact_types_invalid_enums_and_hostile_containers_fail_content_safe():
    class HostileList:
        def __iter__(self):
            raise AssertionError("private content")

    class HostileText(str):
        pass

    with pytest.raises(TypeError, match="declared enum"):
        cs.ConversationInput(route="direct", current=signals())
    with pytest.raises(TypeError, match="tuple or list") as caught:
        cs.ConversationInput(route=cs.ReplyRoute.DIRECT, current=signals(), recent=HostileList())
    assert "private" not in str(caught.value)
    with pytest.raises(TypeError, match="topic label") as caught:
        signals(HostileText("private content"))
    assert "private content" not in str(caught.value)
    with pytest.raises(ValueError, match="active speaker"):
        direct(active_speaker_count=1000)


def test_frozen_copy_deepcopy_and_pickle_are_safe_snapshots():
    value = direct(
        signals("private", is_question=True),
        recent=[signals("earlier")],
        fact_mode=cs.FactMode.SEARCHED,
    )
    decision = cs.resolve_reply(value)
    for cloned in (copy.copy(decision), copy.deepcopy(decision), pickle.loads(pickle.dumps(decision))):
        assert cloned == decision
        assert cloned is not decision or cloned.state == decision.state
    with pytest.raises((AttributeError, TypeError)):
        decision.brief.topic = "changed"


def test_shared_resolver_is_the_only_direct_and_proactive_decision_entrypoint():
    assert cs.resolve_reply(direct()).brief.mode is cs.ReplyMode.ACKNOWLEDGE
    assert cs.resolve_reply(proactive()).brief.mode is cs.ReplyMode.PROACTIVE
    assert not hasattr(cs, "resolve_direct_reply")
    assert not hasattr(cs, "resolve_proactive_reply")
