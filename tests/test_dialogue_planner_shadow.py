from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from qq_hermes_bridge import dialogue_frame
from qq_hermes_bridge import dialogue_planner_shadow as planner


def turn(
    speaker_id: str,
    name: str,
    text: str,
    *,
    message_id: str = "",
    is_bot: bool = False,
    pending: bool = False,
) -> dialogue_frame.ConversationTurn:
    return dialogue_frame.ConversationTurn(
        speaker_id=speaker_id,
        speaker_name=name,
        message_id=message_id,
        text=text,
        is_bot=is_bot,
        is_pending_bot=pending,
    )


def frame(
    text: str,
    *,
    recent=(),
    reply_context="（当前消息没有引用/回复上下文）",
    reply_to_bot=False,
    route=dialogue_frame.DialogueRoute.DIRECT,
    current_message_id="current",
) -> dialogue_frame.ConversationFrame:
    return dialogue_frame.ConversationFrame(
        schema_version=dialogue_frame.SCHEMA_VERSION,
        builder_version=dialogue_frame.BUILDER_VERSION,
        route=route,
        trigger="at" if route is dialogue_frame.DialogueRoute.DIRECT else "proactive",
        current=dialogue_frame.NormalizedEvent(
            group_id=123,
            user_id="current-user",
            self_id="bot",
            message_id=current_message_id,
            event_time=1_700_000_000,
            sender_name="当前群友",
            text_with_mentions=text,
            text_without_mentions=text,
            segment_types=(dialogue_frame.SegmentTypeCount("text", 1),),
            at_bot=route is dialogue_frame.DialogueRoute.DIRECT,
            reply_to_bot=reply_to_bot,
            name_mention=False,
        ),
        current_user_text=text,
        prompt_user_text=text,
        search_user_text=text,
        base_context_text=text,
        reply_context=reply_context,
        initial_media_context="（当前消息没有图片识别结果）",
        initial_media_state=dialogue_frame.Availability.UNAVAILABLE,
        recent_turns=tuple(recent),
    )


def test_same_frame_control_and_treatment_are_deterministic_and_private():
    value = frame(
        "那个数据库连接后来修好了吗",
        recent=(
            turn("u1", "阿明", "数据库连接一直超时"),
            turn("u2", "小周", "中午吃什么"),
            turn("u3", "小林", "外面开始下雨了"),
        ),
    )

    first = planner.compare_planners(value)
    second = planner.compare_planners(value)

    assert first == second
    assert first.control.planner_version == planner.CONTROL_VERSION
    assert first.treatment.planner_version == planner.TREATMENT_VERSION
    assert first.treatment.thread_relation is planner.ThreadRelation.CALLBACK
    assert first.treatment.thread_anchor_offset == 3
    assert first.treatment.reference_kind is planner.ReferenceKind.DEICTIC_TURN
    rendered = repr((first, first.control, first.treatment))
    for private in ("数据库", "阿明", "小周", "小林", "current-user", "1700000000"):
        assert private not in rendered
    with pytest.raises(FrozenInstanceError):
        first.treatment.intent = planner.DialogueIntent.HELP


def test_quote_target_differs_from_surface_sender_and_matches_anchor():
    value = frame(
        "这句说得对吗",
        recent=(
            turn("quoted", "阿明", "应该先重启连接池"),
            turn("other", "小周", "我先去吃饭"),
        ),
        reply_context="- 引用消息：阿明：应该先重启连接池",
    )

    result = planner.relation_aware_treatment_plan(value)

    assert result.reference_kind is planner.ReferenceKind.QUOTED_TURN
    assert result.reference_anchor_offset == 2
    assert result.primary_addressee is planner.AddresseeKind.QUOTED_SENDER
    assert result.thread_relation is planner.ThreadRelation.CONTINUATION


def test_reply_to_bot_keeps_current_sender_as_addressee():
    value = frame(
        "那然后呢",
        recent=(turn("bot", "Esti", "先检查连接池", is_bot=True),),
        reply_context="- 正在回复机器人上一条发言：先检查连接池",
        reply_to_bot=True,
    )

    result = planner.relation_aware_treatment_plan(value)

    assert result.reference_kind is planner.ReferenceKind.BOT_REPLY
    assert result.primary_addressee is planner.AddresseeKind.CURRENT_SENDER
    assert result.thread_relation is planner.ThreadRelation.CONTINUATION


def test_explicit_multi_person_reference_retains_both_relative_candidates():
    value = frame(
        "阿明和小周刚才谁说得更靠谱",
        recent=(
            turn("u1", "阿明", "应该重启"),
            turn("u2", "小周", "应该先看日志"),
        ),
    )

    result = planner.relation_aware_treatment_plan(value)

    assert result.reference_kind is planner.ReferenceKind.MULTI_PARTICIPANT
    assert result.unresolved_intent is False
    assert result.confidence is not planner.PlannerConfidence.LOW
    assert {item.turn_offset for item in result.addressee_candidates} == {1, 2}


def test_ambiguous_person_pronoun_falls_back_instead_of_guessing_identity():
    value = frame(
        "他说的那个能用吗",
        recent=(
            turn("u1", "阿明", "方案甲能用"),
            turn("u2", "小周", "方案乙也行"),
        ),
    )

    result = planner.compare_planners(value)

    assert result.treatment.reference_kind is planner.ReferenceKind.AMBIGUOUS
    assert result.treatment.unresolved_intent is True
    assert result.treatment.confidence is planner.PlannerConfidence.LOW
    assert result.projected_fallback_to_control is True


@pytest.mark.parametrize(
    ("text", "speech_act", "intent"),
    (
        ("这个报错怎么办？", planner.SpeechAct.REQUEST, planner.DialogueIntent.HELP),
        ("我还能怎么办？", planner.SpeechAct.RHETORICAL, planner.DialogueIntent.COMFORT),
        ("这句啥意思？", planner.SpeechAct.CLARIFICATION, planner.DialogueIntent.CLARIFY),
        ("不是 3.11，是 3.12", planner.SpeechAct.CORRECTION, planner.DialogueIntent.CORRECT),
        ("哈哈这也太离谱了", planner.SpeechAct.JOKE, planner.DialogueIntent.BANTER),
        ("好", planner.SpeechAct.ACKNOWLEDGEMENT, planner.DialogueIntent.ACKNOWLEDGE),
    ),
)
def test_treatment_distinguishes_speech_act_and_intent(text, speech_act, intent):
    value = frame(text, recent=(turn("u1", "阿明", "前一条上下文"),))

    result = planner.relation_aware_treatment_plan(value)

    assert result.speech_act is speech_act
    assert result.intent is intent


def test_exact_current_duplicate_and_pending_bot_are_not_semantic_anchors():
    value = frame(
        "这个呢？",
        current_message_id="same",
        recent=(
            turn("u1", "阿明", "旧问题"),
            turn("bot", "Esti", "等待回复", pending=True),
            turn("current-user", "当前群友", "这个呢？", message_id="same"),
        ),
    )

    result = planner.relation_aware_treatment_plan(value)

    assert result.reference_anchor_offset == 1
    assert result.thread_anchor_offset == 1


def test_missing_deictic_anchor_is_low_confidence_and_control_fallback():
    result = planner.compare_planners(frame("这个呢？"))

    assert result.treatment.thread_relation is planner.ThreadRelation.UNKNOWN
    assert result.treatment.reference_kind is planner.ReferenceKind.AMBIGUOUS
    assert result.treatment.unresolved_intent is True
    assert result.projected_fallback_to_control is True


def test_observer_is_default_off_allowlisted_content_free_and_returns_exact_frame():
    value = frame("这个报错怎么办？", recent=(turn("u1", "阿明", "安装失败"),))
    disabled = planner.DialoguePlannerShadowObserver()
    assert disabled.observe(group_id=123, frame=value) is value
    assert disabled.summary()["observations"] == 0

    seen = []
    observer = planner.DialoguePlannerShadowObserver(
        planner.DialoguePlannerShadowConfig(True, frozenset({123})),
        on_observation=seen.append,
        monotonic=iter((1.0, 1.001)).__next__,
        utc_now=lambda: datetime(2026, 9, 4, tzinfo=timezone.utc),
    )

    assert observer.observe(group_id=123, frame=value) is value
    assert len(seen) == 1
    summary = observer.summary()
    assert summary["observations"] == 1
    assert summary["eligible"] == 1
    assert summary["distinct_utc_dates"] == 1
    assert summary["remote_calls"] == 0
    assert summary["production_routing_unchanged"] is True
    rendered = repr((seen, summary, seen[0].stat_fields()))
    for private in ("报错", "安装失败", "阿明", "current-user"):
        assert private not in rendered


def test_observer_callback_and_forged_frame_fail_open():
    errors = []
    observer = planner.DialoguePlannerShadowObserver(
        planner.DialoguePlannerShadowConfig(True, frozenset({123})),
        on_observation=lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
        on_error=lambda: errors.append("error"),
    )
    value = frame("这个呢？")
    assert observer.observe(group_id=123, frame=value) is value
    assert observer.summary()["errors"] >= 1
    assert errors

    object.__setattr__(value, "current_user_text", object())
    assert observer.observe(group_id=123, frame=value) is value
    assert observer.summary()["errors"] >= 2


def test_safe_summary_and_stat_fields_have_fixed_schema_only():
    value = frame(
        "阿明说的这个怎么办",
        recent=(turn("private-id", "阿明", "连接失败"),),
    )
    comparison = planner.compare_planners(value)
    observation = planner.DialoguePlannerShadowObservation(
        eligible=True,
        comparison=comparison,
        latency_ms=1.25,
        utc_date="2026-09-04",
    )

    assert set(comparison.treatment.safe_summary()) == {
        "schema_version",
        "planner_version",
        "route",
        "thread_relation",
        "thread_anchored",
        "reference_kind",
        "reference_anchored",
        "speech_act",
        "intent",
        "primary_addressee",
        "candidate_count",
        "unresolved_intent",
        "confidence",
        "reason_count",
    }
    assert "utc_date" not in observation.stat_fields()
    assert "turn_offset" not in repr(observation.stat_fields())


def test_comparison_flags_and_observation_date_are_derived_contracts():
    comparison = planner.compare_planners(frame("这个呢？", recent=(turn("u1", "阿明", "旧话题"),)))

    with pytest.raises(planner.DialoguePlannerError, match="^planner:comparison$"):
        planner.PlannerComparison(
            control=comparison.control,
            treatment=comparison.treatment,
            thread_match=not comparison.thread_match,
            reference_match=comparison.reference_match,
            addressee_match=comparison.addressee_match,
            intent_match=comparison.intent_match,
            projected_fallback_to_control=comparison.projected_fallback_to_control,
        )

    with pytest.raises(planner.DialoguePlannerError, match="^planner:date$"):
        planner.DialoguePlannerShadowObservation(
            eligible=True,
            comparison=comparison,
            latency_ms=1.0,
            utc_date="2026-99-99",
        )


def test_runtime_admin_summary_exposes_only_aggregate_planner_state():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "bridge.py"
    spec = importlib.util.spec_from_file_location(
        "bridge_under_test_dialogue_planner_admin",
        path,
    )
    bridge = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(bridge)

    summary = bridge.build_admin_state()["dialogue_planner_shadow"]

    assert summary["content_hidden"] is True
    assert summary["identifiers_hidden"] is True
    assert summary["production_routing_unchanged"] is True
    assert summary["remote_calls"] == 0
    assert "allowed_group_ids" not in summary
