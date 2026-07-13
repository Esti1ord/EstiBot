import json
from pathlib import Path

from qq_hermes_bridge import conversation_state as cs
from qq_hermes_bridge import session_rhythm as sr


FIXTURE = Path(__file__).parent / "fixtures" / "session_rhythm_replay.json"
GROUP = "a" * 16


def _signals(item):
    return sr.SessionSignals(
        message_length=sr.MessageLength(item["length"]),
        expressiveness=sr.Expressiveness(item["expressiveness"]),
        active_speaker_count=item["speakers"],
        emotional_temperature=sr.EmotionalTemperature(item["emotion"]),
        topic_fingerprint=item["topic"],
        serious=item.get("serious", False),
        sensitive=item.get("sensitive", False),
        hostile=item.get("hostile", False),
        bot_participation=item.get("bot", False),
    )


def _brief(item):
    return cs.ReplyBrief(
        mode=cs.ReplyMode(item["mode"]),
        addressee=cs.Addressee.GROUP if item["mode"] == "proactive" else cs.Addressee.CURRENT_SENDER,
        topic="invented",
        stance=cs.Stance(item["stance"]),
        detail=cs.DetailLevel(item["detail"]),
        social_risk=cs.SocialRisk(item["risk"]),
        fact_mode=cs.FactMode(item["fact"]),
        continuity=cs.Continuity.CONTINUATION,
        confidence=cs.ConfidenceBand.HIGH,
        reasons=(cs.DecisionReason.PROACTIVE_INSERTION,) if item["mode"] == "proactive" else (),
    )


def test_invented_session_replay_improves_situational_fit_and_preserves_clamps():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    fitted = 0
    neutral_fitted = 0
    candidate_score = 0
    neutral_score = 0
    for case in payload["cases"]:
        tracker = sr.SessionRhythmTracker(sr.SessionRhythmPolicy(ttl_seconds=600.0))
        state = sr.SessionRhythmState()
        for observation in case["observations"]:
            state = tracker.observe(GROUP, _signals(observation), now=observation["at"])
        current_brief = _brief(case["brief"])
        resolved = sr.resolve_session_style(state, current_brief)
        neutral_state = sr.SessionRhythmState()
        neutral = sr.resolve_session_style(neutral_state, current_brief)
        expected = case["expected"]
        if "tempo" in expected:
            assert state.tempo.value == expected["tempo"]
            candidate_score += int(state.tempo.value == expected["tempo"])
            neutral_score += int(neutral_state.tempo.value == expected["tempo"])
        if "emotion" in expected:
            assert state.emotional_temperature.value == expected["emotion"]
            candidate_score += int(state.emotional_temperature.value == expected["emotion"])
            neutral_score += int(neutral_state.emotional_temperature.value == expected["emotion"])
        if "expressiveness" in expected:
            assert state.expressiveness.value == expected["expressiveness"]
            candidate_score += int(state.expressiveness.value == expected["expressiveness"])
            neutral_score += int(neutral_state.expressiveness.value == expected["expressiveness"])
        if "length" in expected:
            assert state.message_length.value == expected["length"]
            candidate_score += int(state.message_length.value == expected["length"])
            neutral_score += int(neutral_state.message_length.value == expected["length"])
        if "detail" in expected:
            assert resolved.brief.detail.value == expected["detail"]
            candidate_score += int(resolved.brief.detail.value == expected["detail"])
            neutral_score += int(neutral.brief.detail.value == expected["detail"])
        if "stance" in expected:
            assert resolved.brief.stance.value == expected["stance"]
            candidate_score += int(resolved.brief.stance.value == expected["stance"])
            neutral_score += int(neutral.brief.stance.value == expected["stance"])
        if "recent_bot" in expected:
            assert state.recent_bot_participation is expected["recent_bot"]
            candidate_score += int(state.recent_bot_participation is expected["recent_bot"])
            neutral_score += int(neutral_state.recent_bot_participation is expected["recent_bot"])
        if "observation_count" in expected:
            assert state.observation_count == expected["observation_count"]
        if "topic_resets" in expected:
            assert tracker.diagnostics(now=case["observations"][-1]["at"])["topic_reset_count"] == expected["topic_resets"]
        assert resolved.proactive_allowed is expected["proactive_allowed"]
        candidate_score += int(resolved.proactive_allowed is expected["proactive_allowed"])
        neutral_score += int(neutral.proactive_allowed is expected["proactive_allowed"])
        if expected.get("card_contains"):
            assert expected["card_contains"] in resolved.card.text
            fitted += 1
            neutral_fitted += int(expected["card_contains"] in neutral.card.text)
            candidate_score += 1
            neutral_score += int(expected["card_contains"] in neutral.card.text)
    assert fitted >= 5
    assert fitted > neutral_fitted
    assert candidate_score > neutral_score


def test_invented_session_replay_overnight_expiry_is_neutral():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))["expiry_case"]
    tracker = sr.SessionRhythmTracker(sr.SessionRhythmPolicy(ttl_seconds=600.0))
    tracker.observe(GROUP, _signals(payload["observation"]), now=payload["observation"]["at"])
    state = tracker.snapshot(GROUP, now=payload["snapshot_at"])
    assert state.active is payload["expected_active"]
    assert sr.resolve_session_style(
        state,
        _brief({"mode": "answer", "stance": "direct", "detail": "one_sentence", "risk": "low", "fact": "local_context"}),
    ).card.active is False


def test_session_replay_fixture_is_aggregate_only():
    rendered = FIXTURE.read_text(encoding="utf-8")
    forbidden = ("message", "reply", "nickname", "user_id", "group_id", "http://", "https://", "QQ")
    assert not any(token in rendered for token in forbidden)
