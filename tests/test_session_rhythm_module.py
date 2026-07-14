import copy
import ast
import pickle
from pathlib import Path

import pytest

from qq_hermes_bridge import conversation_state as cs
from qq_hermes_bridge import session_rhythm as sr


GROUP_A = "a" * 16
GROUP_B = "b" * 16
TOPIC_A = "0" * 16
TOPIC_A_NEAR = "0" * 15 + "1"
TOPIC_B = "f" * 16


def signals(
    *,
    length=sr.MessageLength.SHORT,
    expressiveness=sr.Expressiveness.NORMAL,
    speakers=2,
    emotion=sr.EmotionalTemperature.COOL,
    topic=TOPIC_A,
    serious=False,
    sensitive=False,
    hostile=False,
    bot=False,
):
    return sr.SessionSignals(
        message_length=length,
        expressiveness=expressiveness,
        active_speaker_count=speakers,
        emotional_temperature=emotion,
        topic_fingerprint=topic,
        serious=serious,
        sensitive=sensitive,
        hostile=hostile,
        bot_participation=bot,
    )


def brief(
    *,
    mode=cs.ReplyMode.BANTER,
    stance=cs.Stance.PLAYFUL,
    detail=cs.DetailLevel.FRAGMENT,
    risk=cs.SocialRisk.LOW,
    fact=cs.FactMode.LOCAL_CONTEXT,
):
    return cs.ReplyBrief(
        mode=mode,
        addressee=cs.Addressee.CURRENT_SENDER,
        topic="private topic",
        stance=stance,
        detail=detail,
        social_risk=risk,
        fact_mode=fact,
        continuity=cs.Continuity.CONTINUATION,
        confidence=cs.ConfidenceBand.HIGH,
        reasons=(cs.DecisionReason.JOKE_SIGNAL,),
    )


def tracker(**policy_values):
    return sr.SessionRhythmTracker(sr.SessionRhythmPolicy(**policy_values))


def test_pure_module_imports_only_standard_library_and_conversation_contract():
    source_path = Path(sr.__file__)
    source = source_path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imported.add(node.module.split(".", 1)[0])
            else:
                imported.update(alias.name.split(".", 1)[0] for alias in node.names)
    assert imported <= {
        "__future__", "math", "threading", "time", "collections",
        "dataclasses", "enum", "typing", "conversation_state",
    }
    assert not any(token in source for token in ("sqlite3", "Path(", "open(", "requests", "httpx"))


def test_contracts_are_frozen_bounded_and_content_safe_snapshots():
    observation = sr.SessionObservation(signals(topic=TOPIC_B), observed_at=123.0, delta_seconds=4.0)
    state = sr.SessionRhythmState(
        observation_count=2,
        freshness=sr.Freshness.FRESH,
        confidence=sr.ConfidenceBand.MEDIUM,
        topic_fingerprint=TOPIC_B,
        last_observed_at=123.0,
        expires_at=456.0,
    )
    card = sr.SessionStyleCard(
        "private card text",
        active=True,
        confidence=sr.ConfidenceBand.MEDIUM,
        freshness=sr.Freshness.FRESH,
    )
    for value in (observation.signals, observation, state, card):
        rendered = repr(value)
        assert TOPIC_B not in rendered
        assert "123" not in rendered
        assert "private card text" not in rendered
        assert copy.copy(value) == value
        assert copy.deepcopy(value) == value
        assert pickle.loads(pickle.dumps(value)) == value
    with pytest.raises((AttributeError, TypeError)):
        state.observation_count = 5


def test_contracts_reject_untyped_hostile_or_unbounded_values():
    class HostileText(str):
        pass

    with pytest.raises(TypeError):
        sr.SessionSignals(
            message_length="short",
            expressiveness=sr.Expressiveness.NORMAL,
            active_speaker_count=1,
            emotional_temperature=sr.EmotionalTemperature.COOL,
        )
    with pytest.raises(TypeError):
        signals(topic=HostileText(TOPIC_A))
    with pytest.raises(ValueError):
        signals(speakers=99)
    with pytest.raises(ValueError):
        sr.SessionRhythmPolicy(max_groups=0)
    with pytest.raises(ValueError):
        sr.SessionRhythmPolicy(ttl_seconds=float("nan"))
    with pytest.raises(ValueError):
        sr.classify_expressiveness(999, 0, char_count=1)


def test_signal_band_helpers_are_fixed_and_bounded():
    assert sr.classify_message_length(0) is sr.MessageLength.SHORT
    assert sr.classify_message_length(24) is sr.MessageLength.SHORT
    assert sr.classify_message_length(25) is sr.MessageLength.NORMAL
    assert sr.classify_message_length(121) is sr.MessageLength.LONG
    assert sr.classify_expressiveness(0, 0, char_count=20) is sr.Expressiveness.SPARSE
    assert sr.classify_expressiveness(1, 0, char_count=20) is sr.Expressiveness.NORMAL
    assert sr.classify_expressiveness(2, 2, char_count=20) is sr.Expressiveness.HIGH


def test_rapid_light_chain_becomes_hot_short_and_playful_with_bounds():
    value = tracker()
    for now in (100.0, 104.0, 108.0, 112.0, 116.0):
        state = value.observe(GROUP_A, signals(expressiveness=sr.Expressiveness.HIGH), now=now)
    assert state.tempo is sr.Tempo.RAPID
    assert state.participation is sr.Participation.SMALL
    assert state.message_length is sr.MessageLength.SHORT
    assert state.expressiveness is sr.Expressiveness.HIGH
    assert state.topic_heat is sr.TopicHeat.HOT
    assert state.confidence is sr.ConfidenceBand.HIGH
    resolved = sr.resolve_session_style(state, brief())
    assert resolved.card.active
    assert resolved.card.teasing_allowed
    assert resolved.card.emoji_allowed
    assert resolved.brief.detail is cs.DetailLevel.FRAGMENT
    assert resolved.proactive_allowed


def test_quiet_long_or_required_detail_allows_one_short_explanation():
    value = tracker()
    value.observe(GROUP_A, signals(length=sr.MessageLength.LONG, speakers=1), now=100.0)
    state = value.observe(GROUP_A, signals(length=sr.MessageLength.LONG, speakers=1), now=250.0)
    assert state.tempo is sr.Tempo.QUIET
    assert state.message_length is sr.MessageLength.LONG
    original = brief(
        mode=cs.ReplyMode.ANSWER,
        stance=cs.Stance.DIRECT,
        detail=cs.DetailLevel.SHORT_EXPLANATION,
        fact=cs.FactMode.SEARCHED,
    )
    resolved = sr.resolve_session_style(state, original)
    assert resolved.brief.detail is cs.DetailLevel.SHORT_EXPLANATION
    assert "解释" in resolved.card.text
    assert resolved.card.teasing_allowed is False


def test_serious_heated_or_current_risk_clamps_teasing_and_emoji_without_losing_facts():
    value = tracker()
    value.observe(GROUP_A, signals(emotion=sr.EmotionalTemperature.WARM), now=100.0)
    state = value.observe(
        GROUP_A,
        signals(
            expressiveness=sr.Expressiveness.HIGH,
            emotion=sr.EmotionalTemperature.HEATED,
            serious=True,
            hostile=True,
        ),
        now=105.0,
    )
    original = brief(
        detail=cs.DetailLevel.SHORT_EXPLANATION,
        risk=cs.SocialRisk.HIGH,
        fact=cs.FactMode.SEARCHED,
    )
    resolved = sr.resolve_session_style(state, original)
    assert resolved.brief.stance is cs.Stance.NEUTRAL
    assert resolved.brief.detail is cs.DetailLevel.SHORT_EXPLANATION
    assert resolved.brief.fact_mode is cs.FactMode.SEARCHED
    assert not resolved.card.teasing_allowed
    assert not resolved.card.emoji_allowed
    assert not resolved.proactive_allowed
    assert resolved.proactive_block_reason is sr.ProactiveBlockReason.SOCIAL_RISK
    assert "必要事实" in resolved.card.text


def test_rhythm_never_shortens_a_required_factual_answer_even_when_rapid():
    value = tracker()
    for now in (10.0, 12.0, 14.0, 16.0):
        state = value.observe(GROUP_A, signals(), now=now)
    original = brief(
        mode=cs.ReplyMode.ANSWER,
        stance=cs.Stance.DIRECT,
        detail=cs.DetailLevel.SHORT_EXPLANATION,
        fact=cs.FactMode.SEARCHED,
    )
    resolved = sr.resolve_session_style(state, original)
    assert resolved.brief == original
    assert resolved.brief.detail is cs.DetailLevel.SHORT_EXPLANATION
    assert "必要" in resolved.card.text or "解释" in resolved.card.text


def test_current_explicit_length_request_is_authoritative_when_safe():
    value = tracker()
    for now in (10.0, 12.0, 14.0, 16.0):
        state = value.observe(GROUP_A, signals(), now=now)
    original = brief(
        mode=cs.ReplyMode.ACKNOWLEDGE,
        stance=cs.Stance.NEUTRAL,
        detail=cs.DetailLevel.FRAGMENT,
    )
    detailed = sr.resolve_session_style(
        state,
        original,
        explicit_detail=cs.DetailLevel.SHORT_EXPLANATION,
    )
    assert detailed.brief.detail is cs.DetailLevel.SHORT_EXPLANATION
    assert "解释" in detailed.card.text

    required = brief(
        mode=cs.ReplyMode.ANSWER,
        stance=cs.Stance.DIRECT,
        detail=cs.DetailLevel.SHORT_EXPLANATION,
        risk=cs.SocialRisk.HIGH,
        fact=cs.FactMode.SEARCHED,
    )
    protected = sr.resolve_session_style(
        state,
        required,
        explicit_detail=cs.DetailLevel.FRAGMENT,
    )
    assert protected.brief.detail is cs.DetailLevel.SHORT_EXPLANATION


def test_topic_switch_resets_but_near_fingerprint_and_blank_followup_do_not():
    value = tracker()
    value.observe(GROUP_A, signals(topic=TOPIC_A), now=100.0)
    state = value.observe(GROUP_A, signals(topic=TOPIC_A_NEAR), now=105.0)
    assert state.observation_count == 2
    state = value.observe(GROUP_A, signals(topic=""), now=110.0)
    assert state.observation_count == 3
    switched = value.observe(GROUP_A, signals(topic=TOPIC_B), now=115.0)
    assert switched.observation_count == 1
    assert value.diagnostics(now=115.0)["topic_reset_count"] == 1


def test_ttl_expiry_and_restart_are_neutral_without_persistence():
    value = tracker(ttl_seconds=60.0)
    value.observe(GROUP_A, signals(), now=100.0)
    assert value.snapshot(GROUP_A, now=159.0).active
    assert not value.snapshot(GROUP_A, now=160.0).active
    assert value.diagnostics(now=160.0)["expired_count"] == 1
    restarted = tracker(ttl_seconds=60.0)
    assert not restarted.snapshot(GROUP_A, now=160.0).active
    assert restarted.diagnostics(now=160.0)["group_state_count"] == 0


def test_capacity_observation_bounds_lru_and_group_isolation():
    value = tracker(max_groups=2, max_observations=3)
    for now in (1.0, 2.0, 3.0, 4.0, 5.0):
        state_a = value.observe(GROUP_A, signals(), now=now)
    assert state_a.observation_count == 3
    value.observe(GROUP_B, signals(topic=TOPIC_B), now=6.0)
    group_c = "c" * 16
    value.observe(group_c, signals(topic="e" * 16), now=7.0)
    assert not value.snapshot(GROUP_A, now=8.0).active
    assert value.snapshot(GROUP_B, now=8.0).active
    diagnostics = value.diagnostics(now=8.0)
    assert diagnostics["group_state_count"] == 2
    assert diagnostics["capacity_eviction_count"] == 1


def test_invalid_or_decreasing_clock_clears_state_and_fails_closed():
    readings = iter((100.0, float("nan"), 200.0, 199.0))
    value = sr.SessionRhythmTracker(monotonic=lambda: next(readings))
    assert value.observe(GROUP_A, signals()).active
    assert not value.snapshot(GROUP_A).active
    assert value.diagnostics(now=200.0)["invalid_clock_count"] == 1
    assert not value.observe(GROUP_A, signals(), now=199.0).active
    assert value.diagnostics(now=200.0)["invalid_clock_count"] == 2


def test_recent_bot_participation_and_saturation_only_reduce_proactive_eagerness():
    value = tracker()
    value.observe(GROUP_A, signals(bot=False), now=10.0)
    state = value.observe(GROUP_A, signals(bot=True), now=12.0)
    resolved = sr.resolve_session_style(state, brief(mode=cs.ReplyMode.PROACTIVE))
    assert not resolved.proactive_allowed
    assert resolved.proactive_block_reason is sr.ProactiveBlockReason.RECENT_BOT_PARTICIPATION
    direct_brief = brief(mode=cs.ReplyMode.ANSWER)
    direct = sr.resolve_session_style(state, direct_brief)
    assert direct.brief == direct_brief
    assert not direct.card.active

    other = tracker()
    for now in (20.0, 22.0, 24.0, 26.0, 28.0):
        crowded = other.observe(GROUP_A, signals(speakers=6), now=now)
    saturated = sr.resolve_session_style(crowded, brief(mode=cs.ReplyMode.PROACTIVE))
    assert not saturated.proactive_allowed
    assert saturated.proactive_block_reason is sr.ProactiveBlockReason.SATURATED


def test_bot_turn_is_only_a_participation_signal_not_self_style_training():
    value = tracker()
    value.observe(
        GROUP_A,
        signals(
            length=sr.MessageLength.NORMAL,
            expressiveness=sr.Expressiveness.SPARSE,
            emotion=sr.EmotionalTemperature.COOL,
        ),
        now=10.0,
    )
    before = value.observe(
        GROUP_A,
        signals(
            length=sr.MessageLength.NORMAL,
            expressiveness=sr.Expressiveness.SPARSE,
            emotion=sr.EmotionalTemperature.COOL,
        ),
        now=30.0,
    )
    after = value.observe(
        GROUP_A,
        signals(
            length=sr.MessageLength.LONG,
            expressiveness=sr.Expressiveness.HIGH,
            emotion=sr.EmotionalTemperature.HEATED,
            serious=True,
            hostile=True,
            bot=True,
        ),
        now=31.0,
    )
    assert after.recent_bot_participation
    assert after.tempo is before.tempo
    assert after.message_length is before.message_length
    assert after.expressiveness is before.expressiveness
    assert after.emotional_temperature is before.emotional_temperature
    assert after.serious_sensitive_clamp is before.serious_sensitive_clamp is False
    assert after.confidence is before.confidence


def test_stable_factual_explanation_cannot_be_reduced_to_fragment():
    value = tracker()
    for now in (10.0, 12.0, 14.0):
        state = value.observe(GROUP_A, signals(), now=now)
    original = brief(
        mode=cs.ReplyMode.ANSWER,
        stance=cs.Stance.DIRECT,
        detail=cs.DetailLevel.SHORT_EXPLANATION,
        fact=cs.FactMode.STABLE_KNOWLEDGE,
    )
    resolved = sr.resolve_session_style(
        state,
        original,
        explicit_detail=cs.DetailLevel.FRAGMENT,
    )
    assert resolved.brief.detail is cs.DetailLevel.SHORT_EXPLANATION


def test_tracker_cannot_be_copied_or_pickled_and_repr_has_only_counts():
    value = tracker()
    value.observe(GROUP_A, signals(topic=TOPIC_B), now=100.0)
    rendered = repr(value)
    assert GROUP_A not in rendered
    assert TOPIC_B not in rendered
    with pytest.raises(TypeError, match="cannot be copied"):
        copy.copy(value)
    with pytest.raises(TypeError, match="cannot be copied"):
        copy.deepcopy(value)
    with pytest.raises(TypeError, match="cannot be pickled"):
        pickle.dumps(value)


def test_diagnostics_are_fixed_content_free_bands_only():
    value = tracker()
    state = value.observe(GROUP_A, signals(topic=TOPIC_B), now=100.0)
    state_data = sr.state_diagnostics(state)
    tracker_data = value.diagnostics(now=100.0)
    combined = repr((state_data, tracker_data))
    assert GROUP_A not in combined
    assert TOPIC_B not in combined
    assert "topic_fingerprint" not in combined
    assert "last_observed" not in combined
    assert "expires_at" not in combined
    assert state_data["observation_count_bucket"] == "1-4"
    assert tracker_data["persistent"] is False


def test_preview_snapshot_does_not_mutate_clock_lru_expiry_or_counters():
    value = tracker()
    expected = value.observe(GROUP_A, signals(topic=TOPIC_B), now=100.0)
    before = value.diagnostics(now=100.0)
    preview = value.preview_snapshot(GROUP_A, now=100.0)
    after = value.diagnostics(now=100.0)
    assert preview == expected
    assert after == before
    assert value.preview_snapshot(GROUP_A, now=10_000.0) == sr.SessionRhythmState()
    assert value.diagnostics(now=100.0) == before
