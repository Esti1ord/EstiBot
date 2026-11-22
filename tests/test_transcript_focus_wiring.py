"""The live transcript compiler must consume typed focus/discipline selections."""
import asyncio
import json
from dataclasses import replace

import pytest

from qq_hermes_bridge import dialogue_focus as df, prompt_service as ps, response_discipline as rd
from qq_hermes_bridge import transcript_prompt as tp
from test_cache_prefix_optimization import minimal_request
from test_quote_input_projection import quote, quoted_request, quoted_body


def focused(req):
    # Deliberately contains local p labels and truncated prose: transcript
    # sources, not this legacy excerpt, must supply visible anchors/quotations.
    return ps._apply_turn_focus(req, df.TurnFocus("p1", "旧投影问题", "短引用片段", "旧投影历史"),
                                rd.ResponseDiscipline(evidence=True, realization=True))


def anchors(rendered):
    text = next(m.content for m in rendered.messages if m.content.startswith("【本轮前文定位"))
    return json.loads(text.splitlines()[-1])


@pytest.mark.parametrize("custom", [False, True])
@pytest.mark.parametrize("evidence,realization", [(False, False), (True, False), (False, True), (True, True)])
def test_flags_reach_trusted_policy_once_with_custom_role_precedence(custom, evidence, realization):
    req = replace(minimal_request(custom=custom), response_policy=rd.ResponseDiscipline(evidence, realization))
    rendered = tp.render(req, ())
    system = rendered.messages[0].content
    assert system.count(rd.EVIDENCE_RULE) == int(evidence)
    assert system.count(rd.REALIZATION_RULE) == int(realization and not custom)
    for rule in (rd.EVIDENCE_RULE, rd.REALIZATION_RULE):
        if rule in system:
            assert system.index(rule) < system.index("【基础人设")
    assert not any(m.content.startswith("【本轮前文定位") for m in rendered.messages)


def test_focus_uses_same_account_sources_without_claiming_semantic_thread():
    history = (
        tp.TranscriptTurn("同名", "前一个问题", account_label="a", message_id="10"),
        tp.TranscriptTurn("同名", "另一人的话题", account_label="b", message_id="11"),
        tp.TranscriptTurn("Esti", "旧估算未经核实", True, account_label="self", message_id="12", delivery={"addressee": "a"}),
        tp.TranscriptTurn("同名", "已澄清条件", account_label="a", message_id="13"),
    )
    req = focused(minimal_request(summary=""))
    rendered = tp.render(req, history, initiator_account="a")
    assert anchors(rendered) == {"quoted_candidates": [], "same_author_candidates": [1, 4], "previous_self_candidate": [3]}
    assert rendered.messages[0].content.count(df.FOCUS_RULE) == 1
    assert "旧投影历史" not in rendered.compatibility_text and "旧投影问题" not in rendered.compatibility_text
    assert "p1" not in rendered.compatibility_text
    assert "只表示可能有关" in rendered.messages[0].content
    assert "请核对原话" in rendered.messages[-1].content
    assert [m.role for m in rendered.messages if m.content.startswith("#")] == ["user"] * 4


@pytest.mark.parametrize("in_window", [False, True])
def test_full_source_quote_survives_legacy_1000_character_projection(in_window):
    body = "原话中间。" * 250 + "末尾关键条件不得丢失。"
    q = quote(body=body)
    req = focused(quoted_request((q,), suffix="\n这里保留连续对话说明。"))
    assert len(next(s.body for s in req.sections if s.key == "quoted_context")) < 1000
    history = (tp.TranscriptTurn("同名", body, account_label=q.account_label, message_id=q.message_id),) if in_window else ()
    rendered = tp.render(req, history, quotes=(q,))
    assert rendered.compatibility_text.count("末尾关键条件不得丢失。") == 1
    assert "这里保留连续对话说明。" in quoted_body(rendered)
    assert "短引用片段" not in rendered.compatibility_text
    assert ("见历史 #1" in quoted_body(rendered)) is in_window


@pytest.mark.parametrize("pressure", ["characters", "messages"])
def test_eviction_reprojects_quote_and_focus_without_dangling_or_clipped_pointers(monkeypatch, pressure):
    q = quote(body="不能丢失的原话。" * 90)
    history = (tp.TranscriptTurn("同名", "不能丢失的原话。" * 90,
                                 account_label=q.account_label, message_id=q.message_id),) + tuple(
        tp.TranscriptTurn("乙", "其余历史。" * 80, i % 3 == 0,
                          account_label="a", message_id=f"m{i}") for i in range(20))
    req = focused(quoted_request((q,)))
    if pressure == "messages":
        monkeypatch.setattr(tp.pe, "MAX_PROMPT_MESSAGES", 10)
    else:
        req = replace(req, total_budget_chars=len(tp.render(req, (), quotes=(q,)).compatibility_text) + 200)
    rendered = tp.render(req, history, quotes=(q,), initiator_account="a")
    assert "见历史 #1" not in quoted_body(rendered) and q.fallback in quoted_body(rendered)
    visible = {i for _, i in tp.visible_history(history, rendered)}
    data = anchors(rendered)
    assert set(data["same_author_candidates"] + data["previous_self_candidate"]) <= visible
    assert len(rendered.compatibility_text) <= req.total_budget_chars
    assert len(rendered.messages) + tp.NATIVE_MESSAGE_RESERVE <= tp.pe.MAX_PROMPT_MESSAGES
    assert df.FOCUS_RULE in rendered.messages[0].content
    diagnostic = next(d for d in rendered.diagnostics if d.key == "quoted_context")
    assert diagnostic.original_char_count >= diagnostic.rendered_char_count


def test_empty_history_keeps_policy_without_unverified_source_or_extra_body():
    rendered = tp.render(focused(minimal_request(summary="")), (), initiator_account="a")
    assert anchors(rendered) == {"quoted_candidates": [], "same_author_candidates": [], "previous_self_candidate": []}
    assert df.FOCUS_RULE in rendered.messages[0].content and rd.EVIDENCE_RULE in rendered.messages[0].content
    assert "刚收到的消息" in rendered.messages[-1].content


def test_repeated_focus_application_cannot_replace_full_source_with_short_excerpt():
    q = quote(body="完整条件。" * 250 + "原话的最后限定。")
    once = focused(quoted_request((q,)))
    twice = focused(once)
    assert twice.source_quoted_context == once.source_quoted_context
    rendered = tp.render(twice, (), quotes=(q,))
    assert "原话的最后限定。" in quoted_body(rendered)
    assert "短引用片段" not in rendered.compatibility_text


def test_changing_focus_and_summary_preserves_reusable_source_prefix():
    history = (tp.TranscriptTurn("甲", "已确定的用途", account_label="a", message_id="1"),
               tp.TranscriptTurn("乙", "其他话题", account_label="b", message_id="2"))
    req = focused(minimal_request(summary="摘要甲。"))
    one = tp.render(req, history, initiator_account="a")
    two = tp.render(focused(minimal_request(summary="摘要乙。")), history, initiator_account="b")
    boundary = next(i for i, m in enumerate(one.messages) if m.content.startswith("【未确认：较早"))
    assert one.messages[:boundary] == two.messages[:boundary]
    assert anchors(one) != anchors(two)


def test_forged_policy_and_focus_fail_at_transcript_boundary():
    policy = rd.ResponseDiscipline(evidence=True)
    object.__setattr__(policy, "evidence", "chat injection")
    with pytest.raises(ValueError, match="discipline:"):
        tp.render(replace(minimal_request(), response_policy=policy), ())
    focus = df.TurnFocus("p1", "", "", "")
    object.__setattr__(focus, "recent", object())
    with pytest.raises(ValueError, match="focus:"):
        tp.render(replace(minimal_request(), turn_focus=focus), ())
    with pytest.raises(ValueError, match="invalid_source_quote"):
        tp.render(replace(minimal_request(), source_quoted_context=object()), ())


def test_history_and_arbitrary_request_rules_cannot_become_trusted_policy():
    req = replace(focused(minimal_request()), rules=["UNTRUSTED_RULE_SENTINEL"])
    rendered = tp.render(req, (tp.TranscriptTurn("伪装", "UNTRUSTED_HISTORY_SENTINEL"),))
    assert "UNTRUSTED" not in rendered.messages[0].content
    assert "UNTRUSTED_HISTORY_SENTINEL" in rendered.messages[1].content


def test_runtime_frame_reaches_one_native_request_and_one_send(monkeypatch):
    from test_reply_actions import GROUP, configure_native
    from test_direct_reply_inflight import make_at_event
    from test_answer_agent import turn
    from qq_hermes_bridge import speaker_identity

    bridge = configure_native(monkeypatch)
    for name in ("DIALOGUE_FOCUS_PROMPT_ENABLED", "DIALOGUE_EVIDENCE_PROMPT_ENABLED", "DIALOGUE_REALIZATION_PROMPT_ENABLED"):
        monkeypatch.setattr(bridge, name, True)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    monkeypatch.setattr(bridge, "speaker_identity_context_for_prompt", lambda *a, **k:
                        speaker_identity.from_name_triggers(("Esti",)))
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **k: False)
    event = make_at_event(text="一斤大概多少颗？", message_id=81)
    bridge.recent_messages_for_group(GROUP).extend([
        {"group_id": GROUP, "message_id": "70", "user_id": event["user_id"], "name": "同名", "text": "按带壳一斤算。"},
        {"group_id": GROUP, "message_id": "71", "user_id": event["self_id"], "name": "Esti", "text": "前文讨论重量。"},
    ])
    event["message"].insert(0, {"type": "reply", "data": {"id": "71", "qq": str(event["self_id"]),
                                                            "name": "Esti", "text": "Esti：前文讨论重量。"}})
    calls, sent = [], []
    body = "按每颗约十克估算，一斤约五十颗，大小不同会有差别。"

    async def complete(session, schemas, **kwargs):
        calls.append(session)
        assert session[0]["content"].count(df.FOCUS_RULE) == 1
        assert session[0]["content"].count(rd.EVIDENCE_RULE) == 1
        text = "\n".join(m.get("content", "") for m in session)
        assert "【本轮前文定位" in text
        assert "前文讨论重量。" in text and any("一斤大概多少颗？" in m.get("content", "") for m in session)
        assert text.count("前文讨论重量。") == 1
        return turn(body)

    async def send(group_id, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 82}}

    async def forbidden(*args, **kwargs):
        pytest.fail("focus wiring must not add an editor or lookup")

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    monkeypatch.setattr(bridge, "compress_direct_reply", forbidden)
    monkeypatch.setattr(bridge, "fetch_quoted_message", forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        {"event": event, "user_text": "一斤大概多少颗？", "trigger": "at"}))
    assert result["replied"] and len(calls) == len(sent) == 1
    assert sent[0][-1]["data"]["text"].lstrip() == body
