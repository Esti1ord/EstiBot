import asyncio
from copy import deepcopy

import pytest

from qq_hermes_bridge import conversation_state as cs, prompt_service as ps
from qq_hermes_bridge import reply_resolution, user_controls


def event():
    return {"group_id": 101, "message_type": "group", "self_id": 99,
            "user_id": 22, "message": [{"type": "reply", "data": {"id": "7"}},
                                      {"type": "text", "data": {"text": "你说反了吧？"}}]}


@pytest.mark.parametrize("text", ["@Esti1ord有没有办法提前下班", "@Esti今天吃啥", "@小E这是怎么回事", "@Esti 讲讲论文"])
def test_question_survives_mention(text):
    assert not user_controls.should_skip_unclear_mention(text)


@pytest.mark.parametrize("text", ["@Esti", "@Esti ？？！", "？", ""])
def test_bare_mention_remains_ignored(text):
    assert user_controls.should_skip_unclear_mention(text)


@pytest.mark.parametrize("text", ["这不是矛盾了吗？", "你串疯了", "你搞混了", "你理解反了"])
def test_challenge_rechecks_prior_answer(text):
    signal = cs.classify_turn_signals(text)
    assert signal.is_correction
    result = cs.resolve_reply(cs.ConversationInput(route=cs.ReplyRoute.DIRECT, current=signal))
    assert "核对自己先前的回答" in cs.style_guidance_for(result.brief)


def test_cached_quote_needs_no_rpc():
    source = event()

    async def forbidden(mid):
        pytest.fail("cache hit must not fetch")

    result = asyncio.run(reply_resolution.hydrate_quotes(
        source, cached=lambda group, mid: {"text": "原话", "user_id": 99, "name": "Esti"}, fetch=forbidden))
    assert result == "resolved"
    assert source["message"][0]["data"]["qq"] == "99"
    assert "原话" in source["message"][0]["data"]["text"]


@pytest.mark.parametrize("change,status", [
    ({}, "resolved"), ({"group_id": 202}, "scope_mismatch"),
    ({"message_type": "private"}, "scope_mismatch"),
    ({"message_id": 8}, "scope_mismatch"), ({"group_id": None}, "scope_mismatch"),
])
def test_rpc_quote_group_and_message_binding(change, status):
    source = event()
    before = deepcopy(source)
    calls = []

    async def fetch(mid):
        calls.append(mid)
        data = {"group_id": 101, "message_id": 7, "message_type": "group",
                "sender": {"user_id": 99, "nickname": "Esti"},
                "message": [{"type": "text", "data": {"text": "完整原话"}}]}
        return {"status": "ok", "retcode": 0, "data": {**data, **change}}

    assert asyncio.run(reply_resolution.hydrate_quotes(source, cached=lambda *a: None, fetch=fetch)) == status
    assert calls == ["7"]
    if status != "resolved":
        assert source == before
    else:
        assert source["message"][0]["data"]["text"] == "Esti：完整原话"


def test_rpc_quote_timeout_and_cancellation():
    async def slow(mid):
        await asyncio.sleep(60)

    assert asyncio.run(reply_resolution.hydrate_quotes(event(), cached=lambda *a: None, fetch=slow, timeout=.001)) == "timeout"

    async def cancelled(mid):
        raise asyncio.CancelledError

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(reply_resolution.hydrate_quotes(event(), cached=lambda *a: None, fetch=cancelled))


def test_actual_runtime_quote_is_evidence_not_addressee(monkeypatch):
    import bridge
    monkeypatch.setattr(bridge, "recent_messages_for_group", lambda group: [])
    source = event()
    source["message"][0]["data"]["qq"] = "33"
    value = bridge.conversation_input_for_event(source, "这是什么意思", route=cs.ReplyRoute.DIRECT)
    assert value.quoted_sender_present and not value.quote_is_target
    assert cs.resolve_reply(value).brief.addressee is cs.Addressee.CURRENT_SENDER


def test_structured_at_is_removed_without_swallowing_question(monkeypatch):
    import bridge
    monkeypatch.setattr(bridge, "SKIP_UNCLEAR_MENTIONS", True)
    monkeypatch.setattr(bridge, "should_rate_limit_direct_enqueue", lambda *a: (False, ""))
    monkeypatch.setattr(bridge, "enqueue_reply_intent", lambda *a: {"queued": True})
    source = event()
    source["message"] = [{"type": "at", "data": {"qq": "99", "name": "小E"}}]
    assert bridge.select_direct_route_action(source, "@小E", group_id=101)["ignored"] == "unclear_mention"
    source["message"].append({"type": "text", "data": {"text": "有没有办法提前下班"}})
    assert "ignored" not in bridge.select_direct_route_action(source, "@小E有没有办法提前下班", group_id=101)


def request(budget):
    return ps.build_direct_prompt_request(
        group_id=101, date_context="今天", context_summaries="旧摘要" * 600,
        recent_context="成员甲：旧回答\n成员乙：你说反了吧？", reply_context="成员甲：完整原话",
        reply_to_bot_note="正在回复机器人", nick="成员乙", user_id=22,
        mentioned_labels="无", user_text="请核对原话", person_profile="资料" * 600,
        mentioned_profiles="", related_profiles="", persona="你是 Esti",
        max_prompt_chars=3500, style_hint="简短自然", media_context="", learning_context="",
        episodic_context="回忆片段" * 1500, total_budget_chars=budget, direct_prompt_profile="fast",
    )


def test_legacy_budget_reduces_memory_before_quote_and_recent():
    rendered = ps.render_prompt(request(6500))
    assert "完整原话" in rendered.text
    assert "成员乙：你说反了吧？" in rendered.text
    assert "请核对原话" in rendered.text
    assert rendered.char_count <= 6500


def test_social_budget_reduces_memory_before_quote_and_recent():
    rendered = ps.build_rendered_social_prompt(request(1600))
    assert "完整原话" in rendered.compatibility_text
    assert "成员乙：你说反了吧？" in rendered.compatibility_text
    assert "请核对原话" in rendered.compatibility_text
    assert len(rendered.compatibility_text) <= 1600


def test_both_renderers_distinguish_memories_quotes_and_public_identity():
    for text in (ps.render_prompt(request(16000)).text,
                 ps.build_rendered_social_prompt(request(16000)).compatibility_text):
        assert "引用作者不等于本次回复对象" in text
        assert "网页资料不证明群内身份或关系" in text
        assert "不盲从也不硬辩" in text
        assert "不能凭哪句更新就选哪句" in text


def test_correction_is_not_overridden_by_laughter_or_disagreement():
    signal = cs.classify_turn_signals("哈哈，你说反了，我不同意")
    result = cs.resolve_reply(cs.ConversationInput(route=cs.ReplyRoute.DIRECT, current=signal))
    assert result.brief.mode is cs.ReplyMode.ANSWER
    assert result.brief.detail is cs.DetailLevel.SHORT_EXPLANATION


def test_clipping_preserves_latest_speaker_and_message_together():
    from dataclasses import replace
    original = request(16000)
    content = "注意：逐条理解\n" + "\n".join(
        f"[{i}] 发言人：成员{i}\n[{i}] 内容：" + "内容" * 40 for i in range(1, 30))
    section = next(s for s in original.sections if s.key == "recent_context")
    clipped, truncated = ps._truncate_section_body("direct", replace(section, body=content), content, 250)
    assert truncated and len(clipped) <= 250
    assert "[29] 发言人：成员29" in clipped and "[29] 内容：" in clipped
    for line in clipped.splitlines():
        if "] 内容：" in line:
            marker = line.split("]")[0] + "]"
            assert marker + " 发言人：" in clipped


def test_resolved_quote_can_trigger_actual_inbound_without_at(monkeypatch):
    from test_reply_to_bot import load_bridge_module
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, "is_allowed_group", lambda event: True)
    monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 0)
    monkeypatch.setattr(bridge, "select_command_action", lambda *a: None)
    monkeypatch.setattr(bridge, "select_direct_route_action", lambda *a, **kw: {"kind": "verified_direct"})
    calls = []

    async def fetch(mid):
        calls.append(mid)
        return {"status": "ok", "retcode": 0, "data": {
            "group_id": 101, "message_id": 7,
            "sender": {"user_id": 99, "nickname": "Esti"}, "message": "先前的回答"}}

    monkeypatch.setattr(bridge, "fetch_quoted_message", fetch)
    monkeypatch.setattr(bridge, "schedule_direct_ocr_for_event", lambda *a, **kw: None)

    class Request:
        async def json(self):
            source = event()
            source.update(post_type="message", message_id=900001)
            return source

    result = asyncio.run(bridge.onebot_event(Request()))
    assert result["kind"] == "verified_direct"
    assert calls == ["7"]
