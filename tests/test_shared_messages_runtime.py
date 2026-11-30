"""Runtime seams with invented messages; no live model, RPC or QQ sends."""
import asyncio
import json

from qq_hermes_bridge import native_chat, message_content
from test_direct_reply_inflight import configure_bridge, load_bridge_module
from test_shared_messages import event, seg


def test_forward_rpc_uses_existing_reverse_transport(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    calls = []
    async def call(action, params, timeout):
        calls.append((action, params, timeout))
        return {"status": "ok", "retcode": 0, "data": {"messages": []}}
    monkeypatch.setattr(bridge, "ONEBOT_REVERSE_WS_ENABLED", True)
    monkeypatch.setattr(bridge.ONEBOT_REVERSE_WS, "call", call)
    response = asyncio.run(bridge.fetch_forward_message("received", 2))
    assert response["status"] == "ok"
    assert calls == [("get_forward_msg", {"message_id": "received"}, 2)]


def test_forward_rpc_http_fallback_keeps_authentication_and_timeout(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    calls = []
    class Response:
        def raise_for_status(self):pass
        def json(self):return {"status": "ok", "retcode": 0, "data": {"messages": []}}
    class Client:
        def __init__(self, **kwargs):calls.append(kwargs)
        async def __aenter__(self):return self
        async def __aexit__(self, *args):pass
        async def post(self, url, **kwargs):calls.append((url, kwargs));return Response()
    monkeypatch.setattr(bridge, "ONEBOT_REVERSE_WS_ENABLED", False)
    monkeypatch.setattr(bridge, "ONEBOT_HTTP_URL", "http://127.0.0.1:3000")
    monkeypatch.setattr(bridge, "ONEBOT_ACCESS_TOKEN", "invented-token")
    monkeypatch.setattr(bridge.httpx, "AsyncClient", Client)
    assert asyncio.run(bridge.fetch_forward_message("received", 2))["status"] == "ok"
    assert calls == [{"timeout": 2, "trust_env": False}, ("http://127.0.0.1:3000/get_forward_msg", {
        "json": {"message_id": "received"}, "headers": {"Authorization": "Bearer invented-token"}})]


def test_rich_content_does_not_create_live_name_or_at_triggers(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "PROACTIVE_NAME_TRIGGERS", ["Esti"])
    incoming = event([seg("json", data=json.dumps({"meta": {"detail": {"title": "Esti 帮忙"}}})),
                      seg("forward", content=[seg("node", nickname="甲", content=[seg("at", qq="999"), seg("text", text="Esti帮忙")])])])
    assert not bridge.is_name_mention(incoming) and not bridge.is_at_me(incoming)
    incoming["message"].append(seg("text", text="Esti 看看这个"))
    assert bridge.is_name_mention(incoming)


def test_shared_snapshot_survives_context_reload_and_group_binding(tmp_path, monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group = bridge.TARGET_GROUP_ID
    monkeypatch.setattr(bridge, "CONTEXT_CACHE_FILE", tmp_path/"context.jsonl")
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", True)
    incoming = {**event([seg("forward", id="retained")], group=group), "post_type": "message"}
    item = bridge.remember_message(incoming)
    assert item["shared_message"]["group_id"] == group
    bridge.load_context_cache()
    restored = bridge.recent_message_by_id(group, "7")
    assert restored["shared_message"] == item["shared_message"]
    # Corrupt/foreign snapshot is not admitted by the cache reader.
    row = {**restored, "group_id": group, "shared_message": message_content.snapshot([seg("share", title="foreign")], group+1)}
    bridge.CONTEXT_CACHE_FILE.write_text(json.dumps(row)+"\n")
    bridge.load_context_cache()
    assert "shared_message" not in bridge.recent_message_by_id(group, "7")


def test_recall_revokes_retained_shared_message_without_feedback_dependency(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group = bridge.TARGET_GROUP_ID
    incoming = {**event([seg("forward", id="revoked")], group=group), "post_type": "message"}
    bridge.remember_message(incoming)
    assert bridge.recent_message_by_id(group, "7")
    asyncio.run(bridge.process_onebot_event({"post_type": "notice", "notice_type": "group_recall", "group_id": group, "message_id": 7}))
    assert bridge.recent_message_by_id(group, "7") is None


def test_recalled_quoted_forward_is_omitted_from_turn_context(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group = bridge.TARGET_GROUP_ID
    snapshot = message_content.snapshot([seg("forward", content=[seg("node", content="已撤回转发原文")])], group)
    incoming = event([seg("reply", id="10", shared_message=snapshot), seg("text", text="怎么看")], group=group)
    bridge.remember_message(incoming)
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **kw: {
        "base_url": "https://example.com/v1", "model": "fixture", "api_key_env": "INVENTED"})
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **kw: False)
    seen = []

    async def complete(session, schemas, **kwargs):
        seen.extend(session)
        return native_chat.Turn(True, {"role": "assistant", "content": "这条转发已不可见。"})

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    asyncio.run(bridge.generate_direct_agent_reply("怎么看", group, incoming, {}, "怎么看"))
    assert seen and "已撤回转发原文" not in str(seen)


def test_native_answer_reads_forward_then_opens_its_image_without_rearchiving_author(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group = bridge.TARGET_GROUP_ID
    incoming = {**event([seg("forward", id="image-record")], group=group), "post_type": "message"}
    bridge.remember_message(incoming)
    calls = []
    seen_tools = []
    answers = iter([
        native_chat.Turn(True, {"role": "assistant", "content": "", "tool_calls": [{"id": "a", "type": "function", "function": {"name": "read_shared_message", "arguments": '{"record":1}'}}]}),
        native_chat.Turn(True, {"role": "assistant", "content": "", "tool_calls": [{"id": "b", "type": "function", "function": {"name": "open_images", "arguments": '{"images":[1],"question":"图中是什么"}'}}]}),
        native_chat.Turn(True, {"role": "assistant", "content": "转发图片里的内容已经核对。"}),
    ])
    async def complete(session, schemas, **kwargs):
        seen_tools.extend(m for m in session if m["role"] == "tool")
        assert "read_shared_message" in [s["function"]["name"] for s in schemas]
        return next(answers)
    async def forward(ident, timeout):
        calls.append(("forward", ident))
        return {"status": "ok", "retcode": 0, "data": {"messages": [seg("node", nickname="原作者", content=[seg("image", file="received-image", url="https://example.com/image.png")])]}}
    async def inspect(gid, refs, question, timeout):
        calls.append(("inspect", gid, [r.file_id for r in refs], question))
        return "图内说明已识别"
    async def forbidden(*args, **kwargs):raise AssertionError("Forwarded image must not be archived as a direct upload")
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **kw: {"base_url": "https://example.com/v1", "model": "fixture", "api_key_env": "INVENTED"})
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **kw: False)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(bridge, "OCR_INCLUDE_IN_PROMPT", True)
    monkeypatch.setattr(bridge, "ocr_enabled_for_route", lambda *a: True)
    monkeypatch.setattr(bridge, "deep_vision_provider", lambda: object())
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "fetch_forward_message", forward)
    monkeypatch.setattr(bridge, "inspect_selected_images", inspect)
    monkeypatch.setattr(bridge, "persist_image_results", forbidden)
    monkeypatch.setattr(bridge, "review_generated_reply", lambda text: text)
    monkeypatch.setattr(bridge, "finalize_direct_reply", lambda text: text)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply("看图", group, incoming, {}, "看图"))
    assert result["ok"]
    assert calls == [("forward", "image-record"), ("inspect", group, ["received-image"], "图中是什么")]
    assert any("open_images 编号 1" in m["content"] for m in seen_tools)
