"""Explicit quotes reuse complete source events, with lossless excerpt fallback."""
import asyncio
from dataclasses import replace

import pytest

from qq_hermes_bridge import prompt_envelope as pe, reply_actions, transcript_prompt as tp
from test_answer_agent import turn
from test_cache_prefix_optimization import minimal_request
from test_dialogue_memory_context_repair import request
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native


def quote(mid="q1", author="account-a", body="周四到西门集合。", name="同名", *, own=False):
    description = "正在回复机器人上一条发言" if own else "引用消息"
    text = name + "：" + body
    return tp.TranscriptQuote(mid, author, text, name, f"- {description}：{text}", description)


def quoted_request(quotes, *, budget=100000, custom=False, suffix="\n引用作者不是自动被询问对象。"):
    req = minimal_request(budget, summary="", custom=custom)
    section = next(s for s in request(budget).sections if s.key == "quoted_context")
    return replace(req, sections=[*req.sections, replace(section, body="\n".join(q.fallback for q in quotes) + suffix)])


def quoted_body(rendered):
    return next(m.content for m in rendered.messages if m.content.startswith("【当前提问者引用的原话】"))


@pytest.mark.parametrize("own,custom", [(False, False), (True, False), (False, True), (True, True)])
def test_full_original_appears_once_and_pointer_keeps_identity_and_continuity(own, custom):
    q = quote(own=own)
    history = (tp.TranscriptTurn("同名", "周四到西门集合。", own,
                                account_label=q.account_label, message_id=q.message_id),)
    suffix = "\n用户是在继续上一个话题。\n引用作者不是自动被询问对象。"
    rendered = tp.render(quoted_request((q,), custom=custom, suffix=suffix), history, quotes=(q,))
    assert rendered.compatibility_text.count("周四到西门集合。") == 1
    body = quoted_body(rendered)
    assert '见历史 #1' in body
    assert q.description in body and suffix in body
    assert tp.visible_history(history, rendered) == (("q1", 1),)
    assert not next(d for d in rendered.diagnostics if d.key == "quoted_context").truncated
    assert "刚收到的消息" in rendered.messages[-1].content


def test_identical_display_names_and_bodies_still_point_to_distinct_accounts():
    qs = (quote(), quote("q2", "account-b"))
    history = tuple(tp.TranscriptTurn("同名", "周四到西门集合。", account_label=q.account_label,
                                     message_id=q.message_id) for q in qs)
    rendered = tp.render(quoted_request(qs), history, quotes=qs)
    body = quoted_body(rendered)
    assert body.splitlines()[1:3] == ["- 引用消息：见历史 #1", "- 引用消息：见历史 #2"]
    sources = [m.content for m in rendered.messages if m.content.startswith("#")]
    assert '"q1"' in sources[0] and '"account-a"' in sources[0]
    assert '"q2"' in sources[1] and '"account-b"' in sources[1]


@pytest.mark.parametrize("change", [
    {"message_id": "absent"}, {"account_label": "account-other"}, {"account_label": ""},
    {"text": "不同的正文"}, {"text": "周四到西门集合。[转发详情]"},
    {"text": "周四到西门集合。[图片识别详情]"},
])
def test_unverified_or_incomplete_original_retains_quote(change):
    q = quote()
    source = tp.TranscriptTurn("同名", "周四到西门集合。", account_label="account-a", message_id="q1")
    rendered = tp.render(quoted_request((q,)), (replace(source, **change),), quotes=(q,))
    assert q.fallback in quoted_body(rendered) and "见历史 #" not in quoted_body(rendered)


def test_out_of_window_quote_keeps_rpc_hydrated_body():
    q = quote(body="窗口外仍可获取的完整原话。")
    body = quoted_body(tp.render(quoted_request((q,)), (), quotes=(q,)))
    assert q.fallback in body and "见历史 #" not in body


def test_raw_body_can_start_with_the_authors_name_without_accidental_stripping():
    q = quote(body="同名：正文自己也以名字开头。")
    history = (tp.TranscriptTurn("同名", "同名：正文自己也以名字开头。", account_label="account-a", message_id="q1"),)
    assert "见历史 #1" in quoted_body(tp.render(quoted_request((q,)), history, quotes=(q,)))


@pytest.mark.parametrize("body,own", [("完整原话" * 1001, False), ("**原本的强调格式**", True)])
def test_clipped_or_reformatted_original_cannot_replace_explicit_quote(body, own):
    q = quote(body=body, own=own)
    history = (tp.TranscriptTurn("同名", body, own, account_label="account-a", message_id="q1"),)
    rendered = tp.render(quoted_request((q,)), history, quotes=(q,))
    assert "见历史 #" not in quoted_body(rendered)
    assert ("完整原话" if not own else "**原本的强调格式**") in quoted_body(rendered)


def test_duplicate_source_ids_do_not_select_an_arbitrary_record():
    q = quote()
    t = tp.TranscriptTurn("同名", "周四到西门集合。", account_label="account-a", message_id="q1")
    assert q.fallback in quoted_body(tp.render(quoted_request((q,)), (t, t), quotes=(q,)))


@pytest.mark.parametrize("pressure", ["characters", "messages"])
def test_eviction_restores_excerpt_and_diagnostics_follow_final_input(monkeypatch, pressure):
    q = quote(body="原话关键条件。" * 90)
    history = (tp.TranscriptTurn("同名", "原话关键条件。" * 90, account_label="account-a", message_id="q1"),) + tuple(
        tp.TranscriptTurn("乙", "其他背景。" * 100, message_id=f"other{i}") for i in range(15))
    req = quoted_request((q,))
    if pressure == "messages":
        monkeypatch.setattr(pe, "MAX_PROMPT_MESSAGES", 8)
    else:
        base = len(tp.render(req, (), quotes=(q,)).compatibility_text)
        req = replace(req, total_budget_chars=base + 100)
    rendered = tp.render(req, history, quotes=(q,))
    assert not next(d for d in rendered.diagnostics if d.key == "history_1").rendered_char_count
    assert q.fallback in quoted_body(rendered) and "见历史 #1" not in quoted_body(rendered)
    diagnostic = next(d for d in rendered.diagnostics if d.key == "quoted_context")
    assert diagnostic.rendered_char_count == len(quoted_body(rendered))
    assert ("q1", 1) not in tp.visible_history(history, rendered)


def test_legacy_no_metadata_and_misaligned_metadata_are_unchanged():
    q = quote()
    req = quoted_request((q,))
    t = tp.TranscriptTurn("同名", "周四到西门集合。", account_label="account-a", message_id="q1")
    old = tp.render(req, (t,))
    assert q.fallback in quoted_body(old)
    different = replace(q, fallback="不能对应到实际引用区块")
    assert quoted_body(tp.render(req, (t,), quotes=(different,))) == quoted_body(old)


def test_one_matching_quote_does_not_overwrite_another_identical_excerpt():
    qs = (quote(author="unknown"), quote("q2", "account-b"))
    t = tp.TranscriptTurn("同名", "周四到西门集合。", account_label="account-b", message_id="q2")
    body = quoted_body(tp.render(quoted_request(qs), (t,), quotes=qs))
    assert qs[0].fallback in body
    assert '见历史 #1' in body
    assert body.count(qs[0].fallback) == 1


def test_plain_embedded_body_needs_no_name_prefix_and_keeps_source_notes_bound():
    q = replace(quote(), text="周四到西门集合。")
    t = tp.TranscriptTurn("同名", q.text, True, "results_received", platform_note="当时回应的是甲。",
                          account_label="account-a", message_id="q1")
    rendered = tp.render(quoted_request((q,)), (t,), quotes=(q,))
    assert "见历史 #1" in quoted_body(rendered)
    source = next(m for m in rendered.messages if m.content.startswith("#1 "))
    assert source.role == "user" and "当时回应的是甲。" in source.content and "【平台检索记录" in source.content


@pytest.mark.parametrize("embedded", [False, True])
def test_runtime_uses_enqueue_snapshot_and_keeps_legacy_excerpt(monkeypatch, embedded):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    source = {"group_id": GROUP, "message_id": "71", "user_id": 333, "name": "同名", "text": "需要保留的关键条件。"}
    bridge.recent_messages_for_group(GROUP).append(source)
    event = make_at_event(text="？", message_id=81)
    data = {"id": "71", **({"qq": "333", "name": "同名", "text": "同名：需要保留的关键条件。"} if embedded else {})}
    event["message"].insert(0, {"type": "reply", "data": data})
    legacy = bridge.reply_context_from_event(event)
    assert "需要保留的关键条件。" in legacy
    selected = bridge.reply_action_targets_for_event(event, "？")
    event["_reply_context_snapshot"] = reply_actions.ContextSnapshot.capture(selected, [source], "")
    bridge.recent_messages_for_group(GROUP).clear()
    bridge.recent_messages_for_group(GROUP).append({**source, "user_id": 444, "text": "后来的不同内容。"})
    rendered = bridge.build_prompt(event, "？")
    text = str(rendered)
    assert text.count("需要保留的关键条件。") == 1
    assert '见历史 #1' in text and '"71"' in text
    assert '引用作者（不是自动被询问对象）' in text
    assert "后来的不同内容。" not in text


def test_quote_projection_reaches_one_model_request_and_one_qq_send(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **k: False)
    event = make_at_event(text="？", message_id=81)
    original = "当时说的是周四，不是周五。"
    bridge.recent_messages_for_group(GROUP).append({"group_id": GROUP, "message_id": "71",
        "user_id": event["self_id"], "name": "Esti", "text": original})
    event["message"].insert(0, {"type": "reply", "data": {"id": "71", "qq": str(event["self_id"]),
        "name": "Esti", "text": "Esti：" + original}})
    calls, sent = [], []
    body = "对，前面说的是周四。\n\n这里补上必要条件。"

    async def complete(session, schemas, **kwargs):
        calls.append(session)
        text = "\n".join(m.get("content") or "" for m in session)
        assert text.count(original) == 1 and "正在回复机器人上一条发言：见历史 #1" in text
        assert "用户这条消息是在接机器人上一条回答" in text
        return turn(body)

    async def send(group_id, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 82}}

    async def forbidden(*args, **kwargs):
        pytest.fail("quote projection must not fetch or edit")

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    monkeypatch.setattr(bridge, "fetch_quoted_message", forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        {"event": event, "user_text": "？", "trigger": "at"}))
    assert result["replied"] and len(calls) == len(sent) == 1
    delivered = "对，前面说的是周四。\n这里补上必要条件。"
    assert sent[0][-1]["data"]["text"].lstrip() == delivered
    assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == delivered
