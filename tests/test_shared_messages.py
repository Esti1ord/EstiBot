"""Invented received records and mocked read-only RPC; no QQ sends."""
import asyncio
from datetime import datetime
import html
import json

import pytest

from qq_hermes_bridge import answer_agent, answer_tools, message_content, native_chat, onebot, reply_resolution, shared_messages


def seg(kind, **data):
    return {"type": kind, "data": data}


def event(message, mid=7, group=101):
    return {"message_type": "group", "group_id": group, "message_id": mid,
            "sender": {"nickname": "分享者"}, "user_id": 22, "message": message}


def owner(message, *, fetch=None, **kwargs):
    async def unavailable(*args):
        raise AssertionError("Unexpected RPC")
    records = shared_messages.records_for_event(event(message), [], 101)
    return shared_messages.SharedMessages(records, group_id=101, fetch_forward=fetch or unavailable, **kwargs)


def run(subject, **args):
    return json.loads(asyncio.run(subject.execute({"record": 1, **args}, 2)))


@pytest.mark.parametrize("kind", ["json", "miniapp"])
@pytest.mark.parametrize("as_object", [False, True])
def test_qq_miniapp_keeps_title_description_and_actual_link(kind, as_object):
    card = {"app": "com.tencent.miniapp_01", "meta": {"detail_1": {
        "title": "分享标题", "desc": "说明摘要", "qqdocurl": "https://example.com/article?x=1&y=2",
        "preview": "https://example.com/thumbnail.png", "appid": "synthetic"}}}
    message = [seg(kind, data=card if as_object else json.dumps(card))]
    text = onebot.message_to_text(message)
    assert "分享标题" in text and "说明摘要" in text and "https://example.com/article?x=1&y=2" in text
    assert "thumbnail" not in text and "synthetic" not in text


def test_cq_encoded_card_share_xml_and_markdown_keep_readable_links():
    raw = json.dumps({"meta": {"news": {"title": "标题", "url": "https://example.com/a?x=1&y=2"}}})
    cq = "看看[CQ:json,data="+html.escape(raw).replace(",", "&#44;")+"]"
    assert "标题" in onebot.message_to_text(cq) and "?x=1&y=2" in onebot.message_to_text(cq)
    xml = '<msg url="https://example.com/xml?a=1&amp;b=2"><item><title>XML标题</title><summary>摘要</summary></item></msg>'
    assert "XML标题" in onebot.message_to_text([seg("xml", data=xml)])
    assert "https://example.com/xml?a=1&b=2" in onebot.message_to_text([seg("xml", data=xml)])
    assert "网址：" in onebot.message_to_text([seg("markdown", content="网址：https://example.com/md")])
    assert "https://example.com/share" in onebot.message_to_text([seg("share", title="分享", url="https://example.com/share")])


@pytest.mark.parametrize("value", [None, 12, [], "[]", "broken", "{"*10000])
def test_malformed_cards_do_not_raise_or_turn_into_empty_messages(value):
    assert "卡片" in onebot.message_to_text([seg("json", data=value)])
    assert onebot.message_to_text([{"type": "json", "data": "wrong shape"}])


def test_xml_dtd_and_entity_payloads_are_not_expanded():
    xml = '<!DOCTYPE msg [<!ENTITY x SYSTEM "file:///etc/passwd">]><msg><title>&x;</title></msg>'
    assert message_content.xml_data(seg("xml", data=xml)) is None
    assert "root:" not in onebot.message_to_text([seg("xml", data=xml)])


def test_inline_nested_forward_retains_authors_times_and_needs_no_rpc():
    nested = seg("forward", id="inner", content=[seg("node", nickname="乙", content=[seg("text", text="乙的更正")])])
    message = [seg("forward", id="outer", content=[{
        "sender": {"nickname": "甲"}, "time": 1800000000,
        "message": [seg("text", text="甲的原话"), nested, seg("markdown", content="[资料](https://example.com/ref)")]}])]
    response = run(owner(message))
    assert response["status"] == "ok" and response["complete"]
    assert "转发作者：甲" in response["text"] and "转发作者：乙" in response["text"]
    assert datetime.fromtimestamp(1800000000).year.__str__() in response["text"]
    assert response["text"].index("甲的原话") < response["text"].index("乙的更正")
    assert "https://example.com/ref" in response["text"]
    assert "不是当前分享者" in response["attribution"]


def test_lazy_rpc_uses_received_handle_and_pagination_reuses_complete_record():
    calls = []
    async def fetch(ident, timeout):
        calls.append(ident)
        return {"status": "ok", "retcode": 0, "data": {"messages": [{
            "sender": {"nickname": "原作者"}, "content": [seg("text", text="背景"*9000+"最终更正：答案是42")]}]}}
    subject = owner([seg("forward", id="received-handle")], fetch=fetch)
    assert not calls
    first = run(subject)
    assert first["next_offset"] and "最终更正" not in first["text"]
    second = run(subject, offset=first["next_offset"])
    assert "最终更正：答案是42" in second["text"]
    located = run(subject, find="最终更正")
    assert located["match_found"] and located["offset"] > 10000
    assert located["continued_authors"][0]["author"] == "原作者"
    assert second["continued_authors"][0]["author"] == "原作者"
    assert calls == ["received-handle"]


@pytest.mark.parametrize("message", [
    [seg("json", data=json.dumps({"app": "com.tencent.multimsg", "meta": {"detail": {"resid": "record-resource"}}}))],
    [seg("xml", data='<msg serviceID="35" m_resid="record-resource"><item><title>聊天记录</title></item></msg>')],
    "[CQ:forward,id=record-resource]",
])
def test_forward_resource_cards_and_cq_invoke_same_napcat_interface(message):
    calls = []
    async def fetch(ident, timeout):
        calls.append(ident)
        return {"status": "ok", "retcode": 0, "data": {"messages": [seg("node", nickname="节点作者", message=[seg("text", text="完整正文")])]}}
    assert "完整正文" in run(owner(message, fetch=fetch))["text"]
    assert calls == ["record-resource"]


def test_failure_in_one_nested_record_preserves_successful_siblings():
    async def fetch(*args):
        return {"status": "failed", "retcode": 1200}
    message = [seg("forward", content=[seg("node", nickname="甲", content=[
        seg("text", text="已可读内容"), seg("forward", id="expired"), seg("text", text="后文仍可读")])])]
    response = run(owner(message, fetch=fetch))
    assert response["status"] == "partial" and not response["complete"]
    assert "已可读内容" in response["text"] and "后文仍可读" in response["text"]
    assert "forward_unavailable" in response["errors"]


def test_cycle_timeout_cancel_and_unknown_selector_do_not_overread():
    calls = []
    async def loop(ident, timeout):
        calls.append(ident)
        return {"status": "ok", "retcode": 0, "data": {"messages": [seg("node", nickname="甲", content=[seg("forward", id=ident)])]}}
    response = run(owner([seg("forward", id="cycle")], fetch=loop))
    assert "forward_cycle" in response["errors"] and calls == ["cycle"]
    subject = owner([seg("forward", id="unknown")], fetch=loop)
    assert json.loads(asyncio.run(subject.execute({"record": 100}, 1)))["status"] == "not_executed"
    async def cancelled(*args):
        raise asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        run(owner([seg("forward", id="cancel")], fetch=cancelled))
    async def slow(*args):
        await asyncio.sleep(1)
    subject = owner([seg("forward", id="slow")], fetch=slow)
    response = json.loads(asyncio.run(subject.execute({"record": 1}, .001)))
    assert response["status"] == "partial"


def test_group_binding_and_revocation_apply_to_cached_contents():
    snapshot = message_content.snapshot([seg("forward", content=[seg("node", nickname="甲", content="原文")])], 101)
    recent = [{"message_id": 10, "name": "本群", "shared_message": snapshot},
              {"message_id": 11, "name": "另一群", "shared_message": message_content.snapshot([seg("share", title="别群")], 202)}]
    assert not shared_messages.records_for_event({**event([]), "message_type": "private"}, recent, 101)
    records = shared_messages.records_for_event(event([]), recent, 101)
    assert len(records) == 1
    available = [True]
    subject = shared_messages.SharedMessages(records, group_id=101, fetch_forward=None, available=lambda _: available[0])
    assert run(subject)["status"] == "ok"
    available[0] = False
    assert run(subject)["error"] == "message_no_longer_available" and not subject.cache


@pytest.mark.parametrize("revoked_id", ["7", "10"])
def test_quoted_forward_revokes_prepared_and_cached_content(revoked_id):
    snapshot = message_content.snapshot([seg("forward", content=[seg("node", nickname="甲", content="原文")])], 101)
    quoted = event([seg("reply", id="10", shared_message=snapshot)])
    records = shared_messages.records_for_event(quoted, [], 101)
    assert records[0].required_ids == ("7", "10")
    available = {"7", "10"}
    subject = shared_messages.SharedMessages(records, group_id=101, fetch_forward=None, available=available.__contains__)
    asyncio.run(subject.prepare_inline())
    assert "原文" in subject.catalog()[0]["预览"]
    assert run(subject)["status"] == "ok"
    available.remove(revoked_id)
    assert subject.catalog() == []
    assert run(subject)["error"] == "message_no_longer_available"


def test_quoted_forward_recalled_during_rpc_does_not_write_back():
    snapshot = message_content.snapshot([seg("forward", id="received")], 101)
    records = shared_messages.records_for_event(event([seg("reply", id="10", shared_message=snapshot)]), [], 101)
    available = {"7", "10"}

    async def fetch(*args):
        available.remove("10")
        return {"status": "ok", "retcode": 0, "data": {"messages": [seg("node", content="被撤回原文")]}}

    async def on_read(*args):
        pytest.fail("revoked forward must not be written back")

    subject = shared_messages.SharedMessages(records, group_id=101, fetch_forward=fetch,
                                             available=available.__contains__, on_read=on_read)
    assert run(subject)["error"] == "message_no_longer_available"
    assert not subject.catalog() and not subject.cache


@pytest.mark.parametrize("change", [{}, {"group_id": 202}, {"message_type": "private"}, {"message_id": 999}])
def test_legacy_placeholder_reads_known_message_and_validates_its_group(change):
    seen = []
    records = shared_messages.records_for_event(event([]), [{"message_id": 6, "name": "以前分享者", "text": "[json]"}], 101)
    async def fetch_message(mid):
        seen.append(mid)
        return {"status": "ok", "retcode": 0, "data": {**event([seg("share", title="旧分享正文", url="https://example.com/old")], mid=6), **change}}
    subject = shared_messages.SharedMessages(records, group_id=101, fetch_forward=None, fetch_message=fetch_message)
    result = run(subject)
    assert seen == ["6"]
    if change:
        assert result["error"] == "original_message_scope_mismatch"
    else:
        assert result["status"] == "ok" and "旧分享正文" in result["text"]


def test_quote_hydration_retains_shared_payload_after_scope_validation():
    message = [seg("forward", id="quote-resource")]
    incoming = event([seg("reply", id="6"), seg("text", text="看这段转发")])
    async def fetch(mid):
        return {"status": "ok", "retcode": 0, "data": event(message, mid=6)}
    assert asyncio.run(reply_resolution.hydrate_quotes(incoming, cached=lambda *args: None, fetch=fetch)) == "resolved"
    records = shared_messages.records_for_event(incoming, [], 101)
    assert len(records) == 1 and "quote-resource" in records[0].payload
    assert records[0].parent_id == "7"


def test_cq_quote_hydrates_rich_original_and_preserves_actual_current_text():
    incoming = event("[CQ:reply,id=6]看看这个分享")
    async def fetch(mid):
        return {"status": "ok", "retcode": 0, "data": event([seg("json", data={"meta": {"news": {"title": "原分享", "url": "https://example.com/article"}}})], mid=6)}
    assert asyncio.run(reply_resolution.hydrate_quotes(incoming, cached=lambda *args: None, fetch=fetch)) == "resolved"
    assert "看看这个分享" in onebot.message_to_text(incoming["message"])
    assert shared_messages.records_for_event(incoming, [], 101)


def test_share_then_page_read_uses_same_answer_session():
    subject = owner([seg("share", title="资料", url="https://example.com/actual")])
    seen = []
    replies = iter([
        native_chat.Turn(True, {"role": "assistant", "content": "", "tool_calls": [{"id": "a", "type": "function", "function": {"name": "read_shared_message", "arguments": '{"record":1}'}}]}),
        native_chat.Turn(True, {"role": "assistant", "content": "", "tool_calls": [{"id": "b", "type": "function", "function": {"name": "read_url", "arguments": '{"url":"https://example.com/actual"}'}}]}),
        native_chat.Turn(True, {"role": "assistant", "content": "网页核实的答案。"}),
    ])
    async def complete(*args):
        return next(replies)
    async def execute(name, args, timeout):
        seen.append(name)
        return await subject.execute(args, timeout) if name == "read_shared_message" else '{"status":"ok","text":"网页核实的答案"}'
    result = asyncio.run(answer_agent.run([], tools=answer_tools.enabled_tools(web=True, memory=False, images=False, shared=True), complete=complete, execute=execute, accept=bool, repair=lambda _: "retry"))
    assert result.text == "网页核实的答案。" and seen == ["read_shared_message", "read_url"]
