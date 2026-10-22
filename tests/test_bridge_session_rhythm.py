import asyncio
import json

import pytest

import bridge
from qq_hermes_bridge import conversation_state, session_rhythm


GROUP_ID = 975688631


class FakeRequest:
    def __init__(self, payload):
        self.payload = payload
        self.headers = {}

    async def json(self):
        return self.payload


def event(text="哈哈这波", *, user_id=101, message_id=1):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": GROUP_ID,
        "user_id": user_id,
        "self_id": 999,
        "message_id": message_id,
        "message": text,
        "sender": {"nickname": "测试群友"},
    }


@pytest.fixture
def enabled(monkeypatch):
    tracker = session_rhythm.SessionRhythmTracker(
        session_rhythm.SessionRhythmPolicy(
            max_groups=8,
            max_observations=8,
            ttl_seconds=60.0,
            rapid_delta_seconds=5.0,
            steady_delta_seconds=20.0,
            topic_switch_distance=64,
        )
    )
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", True)
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {})
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_TRACKER", tracker)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "social_v2")
    monkeypatch.setattr(bridge, "REPLY_STRATEGY", "reply_brief")
    bridge.recent_messages_for_group(GROUP_ID).clear()
    yield tracker
    bridge.recent_messages_for_group(GROUP_ID).clear()


def _observe_chain(times=(0.0, 2.0, 4.0), *, text="哈哈这波", user_id=101):
    current = event(text, user_id=user_id)
    base = bridge.time.monotonic() - max(times, default=0.0)
    for offset in times:
        bridge.observe_session_rhythm_event(GROUP_ID, current, text, now=base + offset)


def test_runtime_uses_opaque_process_local_group_and_topic_keys(enabled):
    group_key = bridge.session_rhythm_group_key(GROUP_ID)
    topic_key = bridge.session_rhythm_topic_fingerprint("private topic 2026 决赛")
    assert len(group_key) == 32 and str(GROUP_ID) not in group_key
    assert len(topic_key) == 16
    now = bridge.time.monotonic()
    state = bridge.observe_session_rhythm_event(
        GROUP_ID,
        event("private topic 2026 决赛"),
        "private topic 2026 决赛",
        now=now,
    )
    rendered = repr((state, enabled, enabled.diagnostics(now=now)))
    assert str(GROUP_ID) not in rendered
    assert "private topic" not in rendered
    assert topic_key not in rendered


def test_topic_features_keep_real_short_topics_and_drop_bounded_followups(enabled):
    assert bridge.session_rhythm_topic_fingerprint("世界杯")
    assert bridge.session_rhythm_topic_fingerprint("显卡")
    assert bridge.session_rhythm_topic_fingerprint("今天的呢") == ""
    assert bridge.session_rhythm_topic_fingerprint("这个怎么修") == ""


def test_soft_disagreement_does_not_create_a_sticky_serious_clamp(enabled):
    soft = bridge.session_rhythm_signals_for_event(
        GROUP_ID,
        event("但是吧，我觉得不一定"),
        "但是吧，我觉得不一定",
    )
    strong = bridge.session_rhythm_signals_for_event(
        GROUP_ID,
        event("我不同意，这个说法不对"),
        "我不同意，这个说法不对",
    )
    joke = bridge.session_rhythm_signals_for_event(
        GROUP_ID,
        event("这波不对吧哈哈"),
        "这波不对吧哈哈",
    )
    assert soft.serious is False
    assert strong.serious is True
    assert joke.serious is False


def test_runtime_signal_aggregation_does_not_coerce_hostile_content_or_identity(enabled):
    class Hostile:
        def __str__(self):
            raise AssertionError("hostile value coerced")

    class HostileText(str):
        def replace(self, *_args, **_kwargs):
            raise AssertionError("str subclass evaluated")

    bridge.recent_messages_for_group(GROUP_ID).extend([
        {"user_id": Hostile(), "role": Hostile()},
        {"user_id": 101, "role": "群友"},
    ])
    value = bridge.session_rhythm_signals_for_event(
        GROUP_ID,
        event("ignored"),
        HostileText("private"),
    )
    assert value.active_speaker_count == 1
    assert value.message_length is session_rhythm.MessageLength.SHORT
    assert value.topic_fingerprint == ""


def test_prompt_build_snapshots_without_recording_a_second_observation(enabled):
    _observe_chain()
    key = bridge.session_rhythm_group_key(GROUP_ID)
    before = enabled.snapshot(key).observation_count
    direct = bridge.build_prompt(event(), "哈哈这波")
    proactive = bridge.build_proactive_prompt(event(), ["burst"])
    after = enabled.snapshot(key).observation_count
    assert before == after == 3
    assert "这轮聊天节奏" in direct
    assert "群里正聊得快" in direct
    assert "这轮聊天节奏" in proactive
    assert "群里正聊得快" in proactive
    assert "和当前群友的互动方式" not in proactive


def test_serious_recent_context_clamps_playful_brief_even_when_profiles_allow_it(enabled, monkeypatch):
    serious_event = event("我不同意，这说法不对")
    now = bridge.time.monotonic()
    bridge.observe_session_rhythm_event(GROUP_ID, serious_event, "我不同意，这说法不对", now=now - 2.0)
    bridge.observe_session_rhythm_event(GROUP_ID, serious_event, "我不同意，这说法不对", now=now)
    monkeypatch.setattr(bridge, "style_learning_card_for_prompt", lambda _group_id: "这个群平时可以熟人式调侃。")
    monkeypatch.setattr(bridge, "user_style_card_for_prompt", lambda *_args: "和这位群友可以轻微调侃。")
    prompt = bridge.build_prompt(event("哈哈笑死"), "哈哈笑死")
    assert "这轮语气克制" in prompt
    brief_section = prompt.split("这次怎么回", 1)[1].split("这轮聊天节奏", 1)[0]
    assert "可以轻微吐槽" not in brief_section
    assert "语气自然" in brief_section
    assert "表情从简" in prompt


def test_rapid_rhythm_does_not_shorten_required_factual_explanation(enabled):
    _observe_chain()
    current = event("Python 接口报错怎么详细解释？")
    current["_conversation_fact_mode"] = conversation_state.FactMode.SEARCHED
    prompt = bridge.build_prompt(
        current,
        "Python 接口报错怎么详细解释？",
        external_search_context="状态：资料与问题较吻合。",
    )
    assert "先给结论，再补一句必要理由" in prompt
    assert "外部证据" in prompt
    assert "必要" in prompt or "解释" in prompt


def test_current_explicit_detailed_request_overrides_rapid_shortening(enabled):
    _observe_chain()
    prompt = bridge.build_prompt(event("这次详细点"), "这次详细点")
    brief_section = prompt.split("这次怎么回", 1)[1].split("这轮聊天节奏", 1)[0]
    assert "先给结论，再补一句必要理由" in brief_section
    assert "解释" in prompt


def test_global_and_per_group_disable_are_exact_phase5_prompt_rollbacks(enabled, monkeypatch):
    _observe_chain()
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", False)
    disabled = bridge.build_prompt(event(), "哈哈这波")
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", True)
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {GROUP_ID: False})
    group_disabled = bridge.build_prompt(event(), "哈哈这波")
    assert group_disabled != disabled
    assert "这轮聊天节奏" not in disabled
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {})
    active = bridge.build_prompt(event(), "哈哈这波")
    assert active != disabled
    assert active == group_disabled  # Deprecated group override has no effect.
    assert "这轮聊天节奏" in active


@pytest.mark.parametrize("text", ["这次详细点", "一句话说完", "简单点"])
def test_disabled_mode_does_not_rewrite_phase5_brief_for_explicit_length_requests(
    enabled,
    monkeypatch,
    text,
):
    _observe_chain()
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", False)
    actual_direct = bridge.build_prompt(event(text), text)
    actual_proactive = bridge.build_proactive_prompt(event(text), ["burst"])
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", True)
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {GROUP_ID: False})
    group_direct = bridge.build_prompt(event(text), text)
    group_proactive = bridge.build_proactive_prompt(event(text), ["burst"])

    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {})
    assert group_direct == bridge.build_prompt(event(text), text)
    assert group_proactive == bridge.build_proactive_prompt(event(text), ["burst"])

    def phase5_resolution(_group_id, current_brief, **_kwargs):
        return session_rhythm.resolve_session_style(session_rhythm.SessionRhythmState(), current_brief)

    monkeypatch.setattr(bridge, "session_rhythm_resolution_for_group", phase5_resolution)
    expected_direct = bridge.build_prompt(event(text), text)
    expected_proactive = bridge.build_proactive_prompt(event(text), ["burst"])
    assert actual_direct == expected_direct
    assert actual_proactive == expected_proactive
    assert "这轮聊天节奏" not in actual_direct
    assert "这轮聊天节奏" not in actual_proactive


def test_proactive_session_clamp_is_suppress_only_and_keeps_score(enabled):
    key = bridge.session_rhythm_group_key(GROUP_ID)
    now = bridge.time.monotonic()
    for offset in range(5):
        enabled.observe(
            key,
            session_rhythm.SessionSignals(
                message_length=session_rhythm.MessageLength.SHORT,
                expressiveness=session_rhythm.Expressiveness.HIGH,
                active_speaker_count=6,
                emotional_temperature=session_rhythm.EmotionalTemperature.WARM,
                topic_fingerprint="a" * 16,
            ),
            now=now - 4.0 + offset,
        )
    original = {"score": 88.0, "should_trigger": True, "blocked": "", "reasons": ["burst"]}
    clamped = bridge.apply_session_rhythm_proactive_clamp(GROUP_ID, original)
    assert clamped["score"] == original["score"]
    assert clamped["reasons"] == original["reasons"]
    assert clamped["should_trigger"] is False
    assert clamped["blocked"] == "session_rhythm"
    assert original["should_trigger"] is True


def test_proactive_session_block_happens_before_search_or_model(enabled, monkeypatch):
    key = bridge.session_rhythm_group_key(GROUP_ID)
    now = bridge.time.monotonic()
    for offset in range(5):
        enabled.observe(
            key,
            session_rhythm.SessionSignals(
                message_length=session_rhythm.MessageLength.SHORT,
                expressiveness=session_rhythm.Expressiveness.HIGH,
                active_speaker_count=6,
                emotional_temperature=session_rhythm.EmotionalTemperature.WARM,
                topic_fingerprint="a" * 16,
            ),
            now=now - 4.0 + offset,
        )
    monkeypatch.setattr(
        bridge.proactive,
        "update_score_core",
        lambda *_args, **_kwargs: {
            "score": 88.0,
            "should_trigger": True,
            "blocked": "",
            "reasons": ["burst"],
        },
    )

    async def forbidden_search(*_args, **_kwargs):
        raise AssertionError("session block must precede search")

    monkeypatch.setattr(bridge, "orchestrate_search", forbidden_search)
    monkeypatch.setattr(
        bridge,
        "generate_text_raw",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("session block must precede model")
        ),
    )
    queued = {
        "event": event("普通群聊"),
        "proactive": {"score": 88.0, "should_trigger": True, "reasons": ["burst"]},
    }
    result = asyncio.run(bridge.process_proactive_reply_intent(GROUP_ID, queued))
    assert result["ok"] is True
    assert result["ignored"] == "proactive_revalidated_blocked"
    assert result["blocked"] == "session_rhythm"


def test_recent_successful_bot_reply_blocks_proactive_but_not_direct_style(enabled):
    _observe_chain(times=(0.0, 2.0))
    bridge.remember_bot_reply(GROUP_ID, "我刚接了一句", self_id=999)
    state = bridge.session_rhythm_state_for_group(GROUP_ID)
    assert state.recent_bot_participation
    assert bridge.session_rhythm_proactive_block_for_group(GROUP_ID) is session_rhythm.ProactiveBlockReason.RECENT_BOT_PARTICIPATION
    direct = bridge.build_prompt(event("再说一句"), "再说一句")
    assert "这轮聊天节奏" in direct


def test_admin_summary_is_fixed_content_free_and_nonpersistent(enabled):
    bridge.observe_session_rhythm_event(
        GROUP_ID,
        event("private topic 2026 决赛"),
        "private topic 2026 决赛",
        now=bridge.time.monotonic(),
    )
    summary = bridge._admin_session_rhythm_summary_for_group(GROUP_ID)
    rendered = json.dumps(summary, ensure_ascii=False, sort_keys=True)
    assert summary["enabled"] is True
    assert summary["persistent"] is False
    assert summary["content_hidden"] is True
    assert summary["topic_hidden"] is True
    assert str(GROUP_ID) not in rendered
    assert "private topic" not in rendered
    assert "fingerprint" not in rendered
    assert "last_observed" not in rendered and "expires_at" not in rendered
    assert summary["timestamps_hidden"] is True
    assert "card" not in rendered or summary["card_hidden"] is True


def test_session_observation_never_calls_context_or_style_persistence(enabled, monkeypatch):
    monkeypatch.setattr(bridge, "save_context_cache", lambda: (_ for _ in ()).throw(AssertionError("persisted")))
    monkeypatch.setattr(
        bridge.STYLE_LEARNING_SERVICE,
        "observe",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("style storage called")),
    )
    state = bridge.observe_session_rhythm_event(GROUP_ID, event(), "哈哈这波", now=100.0)
    assert state.active


def test_runtime_observation_fails_closed_if_injected_clock_decreases(enabled, monkeypatch):
    readings = iter((100.0, 99.0, 101.0))
    tracker = session_rhythm.SessionRhythmTracker(monotonic=lambda: next(readings))
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_TRACKER", tracker)
    state = bridge.observe_session_rhythm_event(GROUP_ID, event(), "哈哈这波")
    assert not state.active
    diagnostics = tracker.diagnostics(now=101.0)
    assert diagnostics["group_state_count"] == 0
    assert diagnostics["invalid_clock_count"] == 1


def test_onebot_records_one_human_observation_and_prompt_build_does_not_repeat_it(enabled, monkeypatch):
    calls = []
    real_observe = bridge.observe_session_rhythm_event

    def counted(group_id, current_event, text, **kwargs):
        calls.append((group_id, text))
        return real_observe(group_id, current_event, text, **kwargs)

    monkeypatch.setattr(bridge, "observe_session_rhythm_event", counted)
    monkeypatch.setattr(bridge, "select_command_action", lambda *_args: None)
    monkeypatch.setattr(bridge, "should_trigger_direct_reply", lambda _event: True)
    monkeypatch.setattr(bridge, "remember_message", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "schedule_user_style_learning_for_event", lambda *_args, **_kwargs: "disabled")
    monkeypatch.setattr(bridge, "schedule_direct_ocr_for_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        bridge,
        "select_direct_route_action",
        lambda *_args, **_kwargs: {"ok": True, "ignored": "test_no_queue"},
    )
    current = event("只记录一次", message_id=991001)
    result = asyncio.run(bridge.onebot_event(FakeRequest(current)))
    assert result["ignored"] == "test_no_queue"
    assert calls == [(GROUP_ID, "只记录一次")]
    before = enabled.diagnostics()["observation_count_bucket"]
    bridge.build_prompt(current, "只记录一次")
    after = enabled.diagnostics()["observation_count_bucket"]
    assert after == before


def test_onebot_command_does_not_enter_session_rhythm(enabled, monkeypatch):
    calls = []
    monkeypatch.setattr(
        bridge,
        "observe_session_rhythm_event",
        lambda *args, **kwargs: calls.append((args, kwargs)),
    )
    monkeypatch.setattr(
        bridge,
        "select_command_action",
        lambda *_args: {"reply": "ok", "trigger": "test", "log_type": "test", "extra": {}},
    )
    monkeypatch.setattr(bridge, "remember_message_and_schedule_context_ocr", lambda *_args: None)

    async def fake_execute(*_args, **_kwargs):
        return {"ok": True, "replied": True}

    monkeypatch.setattr(bridge, "execute_command_action", fake_execute)
    result = asyncio.run(bridge.onebot_event(FakeRequest(event("/context", message_id=991002))))
    assert result["ok"] is True
    assert calls == []
    assert enabled.diagnostics()["group_state_count"] == 0
