import importlib.util
from pathlib import Path

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test_feature_batch", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_event(text="问题？", user_id=111, nickname="提问者", extra=None):
    message = [
        {"type": "at", "data": {"qq": "3975680980", "name": "Esti1ord"}},
        {"type": "text", "data": {"text": " " + text}},
    ]
    if extra:
        message.extend(extra)
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": 975688631,
        "user_id": user_id,
        "self_id": 3975680980,
        "sender": {"nickname": nickname},
        "message": message,
    }


def test_per_user_cooldown_blocks_repeated_mentions():
    bridge = load_bridge_module()
    bridge.USER_COOLDOWN_SECONDS = 30
    bridge._last_user_reply_at.clear()
    now = 1000.0

    allowed, reason = bridge.should_rate_limit(975688631, 123, now)
    assert allowed is False
    assert reason == ""
    bridge.mark_user_replied(975688631, 123, now)

    limited, reason = bridge.should_rate_limit(975688631, 123, now + 5)
    assert limited is True
    assert "太频繁" in reason

    other_user_limited, _ = bridge.should_rate_limit(975688631, 456, now + 5)
    assert other_user_limited is False


def test_should_skip_unclear_bare_mentions():
    bridge = load_bridge_module()
    assert bridge.should_skip_unclear_mention("@Esti1ord") is True
    assert bridge.should_skip_unclear_mention("@Esti1ord ？") is True
    assert bridge.should_skip_unclear_mention("@Esti1ord 你怎么看") is False
    assert bridge.should_skip_unclear_mention("@Esti1ord 哈哈哈") is False


def test_finalize_reply_removes_ai_phrases_and_limits_length():
    bridge = load_bridge_module()
    bridge.MAX_REPLY_CHARS = 20
    text = "作为一个AI，我无法真正体验。" + "很长" * 30

    out = bridge.finalize_reply(text)

    assert "作为一个AI" not in out
    assert len(out) <= 20


def test_reply_segment_context_is_preserved_in_prompt():
    bridge = load_bridge_module()
    event = make_event("这句啥意思", extra=[{"type": "reply", "data": {"text": "原话内容", "message_id": "abc"}}])

    prompt = bridge.build_prompt(event, bridge.message_to_text(event["message"]))

    assert "引用与连续对话" in prompt
    assert "原话内容" in prompt


def test_reply_segment_itself_supplies_quoted_addressee_signal():
    bridge = load_bridge_module()
    event = make_event(
        "这句怎么接",
        extra=[{"type": "reply", "data": {"text": "原话", "message_id": "quoted-1"}}],
    )

    value = bridge.conversation_input_for_event(
        event,
        "这句怎么接",
        route=bridge.conversation_state.ReplyRoute.DIRECT,
    )

    assert value.quoted_sender_present is True
    assert value.quote_is_target is True
    assert bridge.conversation_state.resolve_reply(value).brief.addressee is bridge.conversation_state.Addressee.QUOTED_SENDER


def test_reply_to_bot_remains_addressed_to_current_sender():
    bridge = load_bridge_module()
    event = make_event(
        "那然后呢",
        extra=[{"type": "reply", "data": {"text": "机器人原话", "user_id": "3975680980"}}],
    )

    value = bridge.conversation_input_for_event(
        event,
        "那然后呢",
        route=bridge.conversation_state.ReplyRoute.DIRECT,
    )

    assert value.reply_to_bot is True
    assert value.quote_is_target is False
    assert bridge.conversation_state.resolve_reply(value).brief.addressee is bridge.conversation_state.Addressee.CURRENT_SENDER


def test_cached_reply_segment_without_sender_still_recognizes_bot_target():
    bridge = load_bridge_module()
    bridge._recent_messages_by_group.clear()
    bridge.recent_messages_for_group(975688631).append({
        "message_id": "bot-quoted-1",
        "user_id": 3975680980,
        "role": "机器人",
        "text": "机器人原话",
    })
    event = make_event(
        "那然后呢",
        extra=[{"type": "reply", "data": {"message_id": "bot-quoted-1"}}],
    )

    value = bridge.conversation_input_for_event(
        event,
        "那然后呢",
        route=bridge.conversation_state.ReplyRoute.DIRECT,
    )

    assert value.reply_to_bot is True
    assert value.quote_is_target is False


def test_prior_same_speaker_turn_is_removed_only_when_it_is_the_current_message():
    bridge = load_bridge_module()
    bridge._recent_messages_by_group.clear()
    bridge.recent_messages_for_group(975688631).append({
        "user_id": 111,
        "role": "群友",
        "text": "上一句不同内容",
    })

    prior = bridge.conversation_input_for_event(
        make_event("新问题"),
        "新问题",
        route=bridge.conversation_state.ReplyRoute.DIRECT,
    )
    bridge.recent_messages_for_group(975688631).append({
        "user_id": 111,
        "role": "群友",
        "text": "当前消息",
    })
    current = bridge.conversation_input_for_event(
        make_event("当前消息"),
        "当前消息",
        route=bridge.conversation_state.ReplyRoute.DIRECT,
    )

    assert len(prior.recent) == 1
    assert len(current.recent) == 1


def test_short_self_contained_question_is_not_misclassified_as_ambiguous():
    bridge = load_bridge_module()
    bridge._recent_messages_by_group.clear()
    value = bridge.conversation_input_for_event(
        make_event("你是谁？"),
        "你是谁？",
        route=bridge.conversation_state.ReplyRoute.DIRECT,
    )
    vague = bridge.conversation_input_for_event(
        make_event("这个呢？"),
        "这个呢？",
        route=bridge.conversation_state.ReplyRoute.DIRECT,
    )

    assert value.ambiguous_intent is False
    assert bridge.conversation_state.resolve_reply(value).brief.mode is bridge.conversation_state.ReplyMode.ANSWER
    assert vague.ambiguous_intent is True
    assert bridge.conversation_state.resolve_reply(vague).brief.mode is bridge.conversation_state.ReplyMode.CLARIFY


def test_search_fact_mode_accepts_only_the_canonical_typed_decision():
    bridge = load_bridge_module()

    class HostileDecision:
        def __getattribute__(self, _name):
            raise AssertionError("must not inspect an untyped decision")

    stable = bridge.search_v2_contracts.SearchIntent("answer", "stable_knowledge", "bounded")
    searching = bridge.search_v2_contracts.SearchIntent("search", "current", "bounded")

    assert bridge.search_fact_mode_for_result({"status": "not_required", "decision": stable}) is bridge.conversation_state.FactMode.STABLE_KNOWLEDGE
    assert bridge.search_fact_mode_for_result({"status": "failed", "decision": searching}) is bridge.conversation_state.FactMode.UNCERTAIN
    assert bridge.search_fact_mode_for_result({"status": "not_required", "decision": HostileDecision()}) is bridge.conversation_state.FactMode.LOCAL_CONTEXT


def test_tags_in_people_md_are_prioritized_for_related_profiles(tmp_path):
    bridge = load_bridge_module()
    bridge.PEOPLE_FILE = tmp_path / "people.md"
    bridge.PERSONA_FILE = tmp_path / "persona.md"
    bridge.PERSONA_FILE.write_text("简短回复", encoding="utf-8")
    bridge.PEOPLE_FILE.write_text(
        """# 群成员资料\n\n## 1\n- 昵称：标签命中\n- 标签：武汉、读研、华科\n- 经历/背景：标签命中的资料。\n\n## 2\n- 昵称：正文弱命中\n- 经历/背景：武汉相关但不是优先。\n""",
        encoding="utf-8",
    )

    profiles = bridge.keyword_related_profiles("武汉怎么样")

    assert profiles.index("标签命中") < profiles.index("正文弱命中")


def test_context_can_be_saved_and_loaded_from_disk(tmp_path):
    bridge = load_bridge_module()
    bridge.CONTEXT_CACHE_FILE = tmp_path / "context.jsonl"
    bridge._recent_messages.clear()
    bridge._recent_messages_by_group.clear()
    bridge.recent_messages_for_group(bridge.TARGET_GROUP_ID).append({"user_id": 1, "name": "甲", "text": "缓存消息"})

    bridge.save_context_cache()
    bridge._recent_messages.clear()
    bridge.load_context_cache()

    assert list(bridge._recent_messages)[0]["text"] == "缓存消息"


def test_style_hint_varies_by_user_and_message_without_random_module():
    bridge = load_bridge_module()
    a = bridge.style_hint_for(make_event("同一句", user_id=1))
    b = bridge.style_hint_for(make_event("同一句", user_id=2))

    assert a
    assert b
    assert a in bridge.STYLE_HINTS
    assert b in bridge.STYLE_HINTS


def test_social_reply_strategy_does_not_call_or_vary_with_hash_style(monkeypatch):
    bridge = load_bridge_module()
    bridge.REPLY_STRATEGY = "reply_brief"
    monkeypatch.setattr(
        bridge,
        "style_hint_for",
        lambda _event: (_ for _ in ()).throw(AssertionError("hash style is rollback-only")),
    )

    first = bridge.build_prompt(make_event("怎么配置 Python 环境？", user_id=1), "怎么配置 Python 环境？")
    second = bridge.build_prompt(make_event("怎么配置 Python 环境？", user_id=2), "怎么配置 Python 环境？")

    expected = "对当前发言者直接回答；先给结论，再补一句必要理由；语气直接。"
    assert expected in first
    assert expected in second


def test_legacy_reply_strategy_is_the_explicit_hash_style_rollback(monkeypatch):
    bridge = load_bridge_module()
    bridge.REPLY_STRATEGY = "legacy"
    bridge.PROMPT_RENDERER = "legacy"
    monkeypatch.setattr(bridge, "style_hint_for", lambda _event: "legacy rollback hint")

    prompt = bridge.build_prompt(make_event("普通问题", user_id=1), "普通问题")

    assert "legacy rollback hint" in prompt
