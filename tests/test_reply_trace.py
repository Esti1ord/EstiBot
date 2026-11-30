import asyncio
import json
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from qq_hermes_bridge import answer_agent, native_chat, reply_trace, admin_view
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native, finish, silent, targets
from test_chat_event_input import event_data


IDENT = "a" * 20
OTHER = "b" * 20


def store(tmp_path, **kwargs):
    return reply_trace.Store(reply_trace.Config(enabled=True, root=tmp_path, **kwargs),
                             secrets=("synthetic-secret-credential",))


def test_trace_redacts_nested_keys_and_values_before_truncating(tmp_path):
    traces = store(tmp_path)
    key_prefix = "field " + "." * 56
    value_prefix = "." * 99990
    assert traces.write(1, IDENT, "received", {
        "nested": {key_prefix + "synthetic-secret-credential": "密码：hiddenPass123"},
        "code": "验证码=936127 口令:otherHiddenCode",
        "long": value_prefix + "密码：boundarySecret",
    })
    data = traces.read(1, IDENT)["events"][0]["data"]
    assert data["nested"] == {key_prefix + "[REDACTED]": "[REDACTED]"}
    assert data["code"] == "[REDACTED] [REDACTED]"
    assert data["long"] == value_prefix + "[REDACTED]"


def test_storage_redacts_secrets_reasoning_and_groups(tmp_path):
    traces = store(tmp_path)
    assert traces.write(1, IDENT, "received", {"text": "hello synthetic-secret-credential",
        "message_id": 9, "message": {"content": "visible", "reasoning_content": "hidden-thought"},
        "headers": {"Authorization": "hidden"}})
    traces.write(1, IDENT, "completed", {"status": "sent"})
    traces.write(2, OTHER, "received", {"text": "other group"})
    data = traces.read(1, IDENT)
    serialized = json.dumps(data)
    assert "synthetic-secret-credential" not in serialized and "hidden-thought" not in serialized
    assert "reasoning_content" not in serialized and "headers" not in serialized
    assert data["complete"] and [e["stage"] for e in data["events"]] == ["received", "completed"]
    assert traces.read(2, IDENT)["events"] == []
    row = traces.recent(1)[0]
    assert row["status"] == "sent" and row["question"] == "hello [REDACTED]"
    assert (tmp_path / "1/chain.jsonl").stat().st_mode & 0o777 == 0o600
    traces.clear(1)
    assert not traces.recent(1) and traces.recent(2)


def test_disabled_and_failed_store_never_block_reply(tmp_path):
    disabled = reply_trace.Store(reply_trace.Config(root=tmp_path))
    assert not disabled.write(1, IDENT, "received", {"text": "invented"})
    assert not list(tmp_path.iterdir())
    root = tmp_path / "linked"
    root.symlink_to(tmp_path, target_is_directory=True)
    traces = store(root)
    assert not traces.write(1, IDENT, "received", {}) and traces.errors == 1
    assert not traces.write(1, "bad id", "received", {})


def test_rotation_is_bounded_and_honestly_reports_incomplete_trace(tmp_path):
    traces = store(tmp_path, max_file_bytes=512 * 1024, backups=1)
    traces.write(1, IDENT, "received", {"text": "original"})
    for i in range(10):
        traces.write(1, OTHER, "model_round_start", {"messages": "资料" * 100000})
    traces.write(1, IDENT, "completed", {"status": "sent"})
    assert len(list((tmp_path / "1").glob("chain.jsonl*"))) == 2
    assert not traces.read(1, IDENT)["complete"]
    assert traces.read(1, IDENT)["bounded_retention"]
    assert all(p.stat().st_size <= 512 * 1024 for p in (tmp_path / "1").iterdir())


def empty(tokens=91):
    return native_chat.parse_turn({"choices": [{"finish_reason": "stop", "message": {
        "content": " \n\t", "reasoning_content": "hidden invented reasoning"}}],
        "usage": {"completion_tokens": tokens, "prompt_tokens": 17}})


def test_empty_diagnostics_preserve_finish_usage_and_whitespace():
    result = empty()
    assert not result.ok and result.reason == "empty_answer"
    assert result.diagnostics == {"finish_reason": "stop", "content_chars": 3,
        "whitespace_only": True, "tool_call_count": 0, "reasoning_chars": 25,
        "completion_tokens": 91, "prompt_tokens": 17, "total_tokens": 108,
        "cache_status": "unknown", "usage_reported": True}


@pytest.mark.parametrize("completion", [finish(), silent()])
def test_one_empty_repair_can_speak_or_silence_and_keeps_tool_evidence(completion):
    replies = iter([turn(calls=[("web_search", {"query": "invented"})]), empty(),
                    turn(calls=[("finish_turn", completion)])])
    sessions, events = [], []
    async def complete(session, *args):
        sessions.append(json.loads(json.dumps(session)))
        return next(replies)
    async def execute(*args): return "successful invented evidence"
    result = asyncio.run(answer_agent.run([{"role": "user", "content": "invented question"}],
        tools=answer_agent.TOOLS, complete=complete, execute=execute, accept=bool,
        repair=lambda _: "repair", targets=targets(), observe=lambda stage, data: events.append(stage)))
    assert result.rounds == 3 and result.tool_calls == 1 and result.output_tokens >= 91
    assert result.delivery.action == completion["action"]
    assert sum(e == "empty_output_repair" for e in events) == 1
    assert any(m.get("content") == "successful invented evidence" for m in sessions[-1])
    assert not any(m.get("role") == "assistant" and not (m.get("content", "").strip() or m.get("tool_calls")) for m in sessions[-1])


def test_repeated_empty_stops_after_one_repair_and_observer_failure_is_harmless():
    requests = []
    async def complete(*args): requests.append(args); return empty(800)
    async def execute(*args): pytest.fail("no tool")
    def observe(*args): raise OSError("invented broken observer")
    result = asyncio.run(answer_agent.run([{"role": "user", "content": "question"}],
        tools=[], complete=complete, execute=execute, accept=bool, repair=str, targets=targets(), observe=observe))
    assert result.reason == "empty_answer" and result.rounds == 2 and result.output_tokens == 1600
    assert len(requests) == 2


def test_empty_recovery_respects_token_budget():
    count = 0
    async def complete(*args):
        nonlocal count
        count += 1
        return empty(1024)
    async def execute(*args): return "unused"
    result = asyncio.run(answer_agent.run([], tools=[], complete=complete, execute=execute,
        accept=bool, repair=str, token_budget=1024, targets=targets()))
    assert count == 1 and result.reason == "token_budget"


@pytest.mark.parametrize("last,expected", [(turn(calls=[("finish_turn", finish())]), "sent"),
    (turn(calls=[("finish_turn", silent())]), "direct_model_silent"), (empty(), "failed")])
def test_full_runtime_trace_and_recovery_fallback(monkeypatch, tmp_path, last, expected):
    bridge = configure_native(monkeypatch)
    monkeypatch.setenv("NATIVE_TEST_KEY", "invented")
    traces = store(tmp_path)
    monkeypatch.setattr(bridge, "REPLY_TRACE_STORE", traces)
    config = {"model": "first", "provider": "custom", "base_url": "https://api.deepseek.com/v1", "api_key_env": "NATIVE_TEST_KEY"}
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **kw: config)
    monkeypatch.setattr(bridge, "fallback_text_http_config", lambda: {**config, "model": "second"})
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **kw: True)
    replies = iter([empty(), empty(), last])
    calls, sent = [], []
    async def complete(session, *args, **kwargs):
        calls.append((kwargs["config"].model, json.loads(json.dumps(session))))
        return next(replies)
    async def send(group, text): sent.append(text); return {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    event = make_at_event(message_id=51)
    if expected == "direct_model_silent":
        # Name-only candidates can stay silent; an actual @ requires a reply.
        event["message"] = [segment for segment in event["message"] if segment["type"] != "at"]
    from test_direct_reply_inflight import FakeRequest
    async def run():
        result = await bridge.onebot_event(FakeRequest(event))
        await bridge.wait_reply_worker(GROUP)
        return result
    asyncio.run(run())
    assert [c[0] for c in calls] == ["first", "first", "second"]
    assert calls[1][1] == calls[2][1]
    assert any("上次返回只有空白" in m.get("content", "") for m in calls[1][1])
    record = traces.read(GROUP, bridge.runtime_interaction_id(event))
    stages = [e["stage"] for e in record["events"]]
    assert record["complete"] and stages[0] == "received" and stages[-1] == "completed"
    assert {"route", "queue", "dequeued", "context", "model_round_start", "model_attempt_result", "empty_output_repair"} <= set(stages)
    assert traces.recent(GROUP)[0]["status"] == expected
    assert "hidden invented reasoning" not in json.dumps(record)
    if expected == "direct_model_silent":
        assert not sent and "editor" not in stages and "send_start" not in stages
    else:
        assert len(sent) == 1 and {"validation", "send_start", "send_result"} <= set(stages)
        if expected == "failed":
            assert record["events"][-1]["data"]["result"]["error"] == "empty_answer"
            assert "平台错误提示" in bridge.recent_messages_for_group(GROUP)[-1]["annotation"]
        else:
            assert "editor" in stages


@pytest.mark.parametrize("reason", ["timeout", "empty_answer", "http_status", "completion_format", "output_guard", "direct_naturalness_failed"])
def test_failure_reason_is_not_mislabeled(monkeypatch, reason):
    bridge = configure_native(monkeypatch)
    assert bridge._failed_direct_generation(GROUP, reason)["reason"] == reason
    assert bridge._failed_direct_generation(GROUP, "unexpected-detail")["reason"] == "direct_generation_failed"


def test_recall_clears_group_trace_and_invalidates_active_context(monkeypatch, tmp_path):
    bridge = configure_native(monkeypatch)
    traces = store(tmp_path)
    monkeypatch.setattr(bridge, "REPLY_TRACE_STORE", traces)
    event = make_at_event()
    event["_reply_trace_epoch"] = 0
    bridge.trace_reply_event(event, "received", text="invented")
    traces.write(2, OTHER, "received", {"text": "other"})
    asyncio.run(bridge.process_onebot_event({"post_type": "notice", "notice_type": "group_recall",
        "group_id": GROUP, "message_id": 1}))
    bridge.trace_reply_event(event, "model_round_start", messages=[{"content": "old context"}])
    assert not traces.recent(GROUP) and traces.recent(2)
    new_event = make_at_event(message_id=2)
    new_event["_reply_trace_epoch"] = 1
    bridge.trace_reply_event(new_event, "received", text="new")
    assert traces.recent(GROUP)[0]["question"] == "new"


def test_admin_trace_endpoints_require_local_access_and_group(monkeypatch, tmp_path):
    bridge = configure_native(monkeypatch)
    traces = store(tmp_path)
    traces.write(GROUP, IDENT, "received", {"text": "invented"})
    monkeypatch.setattr(bridge, "REPLY_TRACE_STORE", traces)
    local = SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"))
    result = asyncio.run(bridge.admin_reply_traces(local, GROUP))
    assert result["traces"][0]["trace_id"] == IDENT
    assert asyncio.run(bridge.admin_reply_trace(local, IDENT, GROUP))["events"]
    with pytest.raises(HTTPException) as exc:
        asyncio.run(bridge.admin_reply_trace(local, IDENT, 2))
    assert exc.value.status_code == 404  # No trace in this group; access is uniform.
    with pytest.raises(HTTPException) as exc:
        asyncio.run(bridge.admin_reply_trace(local, "../bad", GROUP))
    assert exc.value.status_code == 400
    remote = SimpleNamespace(client=SimpleNamespace(host="203.0.113.1"))
    with pytest.raises(HTTPException) as exc:
        asyncio.run(bridge.admin_reply_traces(remote, GROUP))
    assert exc.value.status_code == 403


def test_trace_ui_is_manual_and_renders_content_as_text():
    html = admin_view.build_admin_html()
    assert "读取记录" in html and "el('pre',JSON.stringify(data,null,2))" in html
    assert "n.textContent=String(text)" in html and "'trace-refresh').addEventListener('click',loadTraces)" in html
    assert "scheduleRefresh();refreshAll();" in html
    assert "Promise.allSettled([loadState(),loadUsage(),loadAvailability()])" in html
    refresh_body = html.split("async function refreshAll()", 1)[1].split("function scheduleRefresh()", 1)[0]
    assert "loadTraces()" not in refresh_body
    assert "innerHTML" not in html


def test_tool_and_failed_send_share_one_trace(monkeypatch, tmp_path):
    bridge = configure_native(monkeypatch)
    traces = store(tmp_path)
    monkeypatch.setattr(bridge, "REPLY_TRACE_STORE", traces)
    config = {"model": "synthetic", "base_url": "https://api.deepseek.com/v1", "api_key_env": "NATIVE_TEST_KEY"}
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **kw: config)
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **kw: False)
    from dataclasses import replace
    monkeypatch.setattr(bridge, "WEB_SEARCH_CONFIG", replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
    replies = iter([turn(calls=[("web_search", {"query": "invented query"})]),
        turn("已有证据支持的结论。")])
    async def complete(*args, **kwargs): return next(replies)
    async def execute(*args): return "invented successful evidence"
    async def send(*args): return {"status": "failed", "retcode": 100, "wording": "invented failure"}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge.answer_tools.PublicResearch, "execute", execute)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    event = make_at_event(message_id=51)
    bridge.trace_reply_event(event, "received", text="invented")
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        {"event": event, "user_text": "Esti怎么看", "trigger": "at"}))
    assert result["error"] == "send_failed"
    record = traces.read(GROUP, bridge.runtime_interaction_id(event))
    stages = [e["stage"] for e in record["events"]]
    assert {"tool_start", "tool_result", "editor"} <= set(stages)
    assert record["events"][-1]["data"]["status"] == "failed"
    assert "invented successful evidence" in json.dumps(record)
    assert "transient reasoning" not in json.dumps(record)


def test_coalesced_and_rejected_queue_traces_are_terminal(monkeypatch, tmp_path):
    bridge = configure_native(monkeypatch)
    traces = store(tmp_path)
    monkeypatch.setattr(bridge, "REPLY_TRACE_STORE", traces)
    monkeypatch.setattr(bridge, "DIRECT_COALESCE_WINDOW_MS", 1000)
    monkeypatch.setattr(bridge, "MAX_PENDING_DIRECT_REPLIES", 1)
    events = [make_at_event(message_id=i) for i in (1, 2, 3)]
    for event in events:
        bridge.trace_reply_event(event, "received", text="invented")
    for event in events[:2]:
        bridge.enqueue_reply_intent(GROUP, {"kind": "direct", "event": event,
            "user_text": "Esti short statement", "trigger": "name"})
    first = traces.read(GROUP, bridge.runtime_interaction_id(events[0]))
    assert first["events"][-1]["data"]["status"] == "coalesced"
    assert first["events"][-1]["data"]["merged_into"] == bridge.runtime_interaction_id(events[1])
    events[2]["user_id"] = 222  # Different speaker cannot coalesce.
    bridge.trace_reply_event(events[2], "received", text="invented")
    bridge.enqueue_reply_intent(GROUP, {"kind": "direct", "event": events[2], "user_text": "Esti third", "trigger": "name"})
    third = traces.read(GROUP, bridge.runtime_interaction_id(events[2]))
    assert third["events"][-1]["data"]["status"] == "queue_rejected"


def test_provider_error_is_available_only_to_redacted_local_trace(monkeypatch, tmp_path):
    import httpx
    from qq_hermes_bridge.model_client import OpenAICompatibleTextConfig
    monkeypatch.setenv("TRACE_TEST_KEY", "synthetic-secret-credential")
    async def handler(request):
        return httpx.Response(400, json={"error": {"message": "bad synthetic-secret-credential", "type": "invalid_request"}})
    response = asyncio.run(native_chat.complete([], [],
        config=OpenAICompatibleTextConfig("https://api.deepseek.com/v1", "synthetic", "TRACE_TEST_KEY", 2, 0, 8192, "off"),
        transport=httpx.MockTransport(handler)))
    assert response.reason == "http_status" and response.diagnostics["http_status"] == 400
    traces = store(tmp_path)
    traces.write(1, IDENT, "model_attempt_result", {"diagnostics": response.diagnostics})
    text = json.dumps(traces.read(1, IDENT))
    assert "invalid_request" in text and "synthetic-secret-credential" not in text


def test_last_round_empty_still_uses_fallback(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setenv("NATIVE_TEST_KEY", "invented")
    monkeypatch.setattr(bridge, "DIRECT_AGENT_MAX_ROUNDS", 2)
    config = {"model": "first", "provider": "custom", "base_url": "https://api.deepseek.com/v1", "api_key_env": "NATIVE_TEST_KEY"}
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **kw: config)
    monkeypatch.setattr(bridge, "fallback_text_http_config", lambda: {**config, "model": "second"})
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **kw: True)
    replies = iter([turn(calls=[("choose_delivery", {"reply_to": "m1"})]), empty(), turn("具体结论。")])
    models = []
    async def complete(*args, **kwargs):
        models.append(kwargs["config"].model)
        return next(replies)
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    event = make_at_event(message_id=51)
    generated, _ = asyncio.run(bridge.generate_direct_agent_reply("invented", GROUP, event,
        {"_reply_action_targets": targets(event)}, "invented"))
    assert generated["ok"] and models == ["first", "first", "second"]


def test_failure_platform_note_reaches_live_transcript(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    bridge.remember_bot_reply(GROUP, "没有油烧了谁给我加加油", 3975680980)
    bridge.recent_messages_for_group(GROUP)[-1]["annotation"] = "平台错误提示：本轮回答生成失败（empty_answer），没有生成有效正文。"
    prompt = bridge.build_prompt(make_at_event(text="Esti你刚才报错了", message_id=51), "Esti你刚才报错了")
    messages = bridge.model_client.safe_chat_messages(prompt.messages)
    notice = next(m for m in messages if m["content"].startswith("#") and "没有油烧了谁给我加加油" in m["content"])
    assert notice["role"] == "user" and event_data(notice["content"])["self"] is True
    assert "平台错误提示" in notice["content"] and "empty_answer" in notice["content"]
