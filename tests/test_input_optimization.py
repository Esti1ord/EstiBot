"""Input reductions preserve selectable targets, provenance and current intent."""
import asyncio
import json

import pytest

from qq_hermes_bridge import answer_agent, conversation_voice, reply_actions
from test_answer_agent import turn


def large_targets():
    return reply_actions.Targets(101, "99", "22", "100",
        (("p1", "22", "同名", "account-a"), ("p2", "99", "Esti", "account-self"),
         ("p3", "33", "同名", "account-b")),
        tuple((f"m{i}", str(i), "p1" if i % 2 else "p3", "original" * 20,
               "current" if i == 100 else "recent") for i in range(1, 101)),
        mentioned_ids=("99", "all"), quoted_message_ids=("1",))


def test_compact_catalog_preserves_all_target_bindings_and_unshown_lookup():
    targets = large_targets()
    visible = tuple((str(i), i) for i in range(1, 96))
    value = json.loads(targets.control_catalog(visible))
    assert set(value["people"]) == {p[3] for p in targets.people}
    assert set(value["messages"]) == {str(i) for i in range(96, 101)}
    assert value["history_messages"] == [[1, 95]]
    assert value["self"] == "account-self" and value["current_author"] == "account-a"
    assert value["people"]["account-a"] == value["people"]["account-b"] == "同名"
    assert value["current_message"] == "100" and value["quoted_messages"] == ["1"]
    assert value["current_mentions"] == ["account-self"] and value["mentions_everyone"]
    people = {h: label for h, _, _, label in targets.people}
    for handle, mid, author, _, _ in targets.messages:
        if int(mid) <= 95:
            assert mid not in value["messages"]
            assert mid not in value["unshown"]
        else:
            assert value["messages"][mid][0] == people[author]
            assert value["unshown"][mid]["lookup_message_id"] == mid
            assert value["unshown"][mid]["truncated"]
        delivery = targets.resolve_control({"reply_to": mid, "addressee": people[author]})
        assert delivery.reply_id == mid
    assert targets.resolve_control({"mentions": ["p2"]}) is None
    # Compare the prior pointer format, not a deliberately inflated raw catalog.
    legacy = json.loads(targets.catalog())
    for item in legacy["messages"]:
        index = dict(visible).get(item["message"][1:])
        if index:
            item.pop("preview")
            item["history"] = "#" + str(index)
    old_size = len(json.dumps(legacy, ensure_ascii=False, separators=(",", ":")))
    assert len(targets.control_catalog(visible)) < old_size * .6


@pytest.mark.parametrize("required", [False, True])
def test_native_policy_is_reused_and_trigger_does_not_change_system(required):
    seen = []
    base = conversation_voice.RULES + "\n" + conversation_voice.PLAIN_TEXT_RULE
    async def complete(messages, tools, *args):
        seen.append(json.loads(json.dumps(messages)))
        return turn("收到。")
    async def execute(*args):
        pytest.fail("No retrieval needed")
    result = asyncio.run(answer_agent.run([
        {"role": "system", "content": base}, {"role": "user", "content": "当前问题"}],
        tools=[], complete=complete, execute=execute, accept=bool, repair=str,
        reply_required=required))
    assert result.text == "收到。"
    system = seen[0][0]["content"]
    assert system.count(conversation_voice.RULES) == 1
    assert system.count(conversation_voice.PLAIN_TEXT_RULE) == 1
    assert reply_actions.REQUIRED_REPLY not in system
    assert (reply_actions.REQUIRED_REPLY in seen[0][-1]["content"]) is required


def test_empty_directories_are_absent_and_nonempty_sources_keep_their_origin():
    from qq_hermes_bridge import answer_tools
    empty = answer_tools.turn_context(current_time="fixture time", images=[], observations=(), links=[], shared=[])
    assert empty == "当前时间：fixture time"
    full = answer_tools.turn_context(current_time="fixture time",
        images=[{"image": 1, "author": "甲", "relation": "quoted"}],
        observations=("这张图写着周四",), links=[{"source": 1, "url": "https://example.com/fixture"}],
        shared=[{"record": 1, "预览": "转发内部原话"}])
    assert "quoted" in full and "这张图写着周四" in full
    assert "未读取" in full and "内部作者不是分享者" in full


def test_capability_names_survive_closed_retrieval_without_inventing_tools():
    seen = []
    async def complete(messages, tools, allow_tools, remaining, tokens_left):
        seen.append((str(messages[0]['content']), allow_tools))
        if len(seen) == 1:
            return turn(calls=[('web_search', {'query': 'invented public topic'})])
        return turn('搜索已返回。')
    async def execute(name, args, remaining):
        return '{"status":"ok","results":[]}'
    spec = next(t for t in answer_agent.TOOLS if t['function']['name'] == 'web_search')
    result = asyncio.run(answer_agent.run([{'role': 'user', 'content': '请查一下。'}],
        tools=[spec], complete=complete, execute=execute, accept=bool, repair=str, max_rounds=2))
    assert result.text == '搜索已返回。'
    heading = '本轮已启用功能（按当前阶段的工具列表调用，未调用的不算已执行）：'
    for system, _ in seen:
        assert system.count(heading) == 1
        assert system.split(heading, 1)[1].splitlines()[0] == 'web_search'
    assert seen[0][1] and not seen[-1][1]


def test_long_current_evidence_can_be_expanded_locally_without_refetch_or_loss():
    from datetime import datetime
    from qq_hermes_bridge import answer_tools
    from qq_hermes_bridge.search.contracts import Evidence, PageVerification, SearchOutcome, SearchIntent, SearchResponse, SearchTurn
    text = "原始网页正文。" * 900 + "仅在特定条件下可用，不能保证成功。"
    calls = []
    class Runtime:
        async def read_url_tool(self, turn, url, timeout, **kwargs):
            calls.append(url)
            return SearchOutcome("ok", SearchIntent("search", "unknown", ""), SearchResponse(True, (
                Evidence("fixture", url, text, page_verification=PageVerification("verified", text)),)), None, "")
    owner = answer_tools.PublicResearch("完整核对", SearchTurn("", "direct", datetime.now()), search_runtime=Runtime(), group_id=101)
    view = json.loads(asyncio.run(owner.execute("read_url", {"url": "https://example.com/fixture"}, 1)))
    assert len(view["results"][0]["text"]) == 2400 and view["results"][0]["projection_truncated"]
    assert owner.observations[0]["results"][0]["text"] == text
    complete = json.loads(owner.read_evidence({"source": 1, "limit": 12000}))
    assert complete["text"] == text and complete["next_offset"] is None
    assert complete["origin"] == "current_saved_excerpt" and not complete["fresh_lookup"]
    assert json.loads(owner.read_evidence({"source": 1, "find": "特定条件"}))["text"].endswith("不能保证成功。")
    assert calls == ["https://example.com/fixture"]
    assert len(owner.outcome()["public_evidence"]["sources"][0]["text"]) == 1000
    other = answer_tools.PublicResearch("other", owner.turn, search_runtime=object(), group_id=202)
    assert json.loads(other.read_evidence({"source": 1}))["error"] == "unknown_source"
    assert json.loads(owner.read_evidence({"previous": 0, "source": 1}))["error"] == "unknown_previous"
    assert json.loads(owner.read_evidence({"source": 1, "limit": True}))["error"] == "invalid_limit"


def test_current_evidence_local_read_preserves_prior_success_after_failed_recheck():
    from datetime import datetime
    from qq_hermes_bridge import answer_tools
    from qq_hermes_bridge.search.contracts import Evidence, SearchOutcome, SearchIntent, SearchResponse, SearchTurn
    outcomes = [SearchResponse(True, (Evidence("fixture", "https://example.com/fixture", "原始成功资料"),)),
                SearchResponse(False, error_type="timeout")]
    class Runtime:
        async def read_url_tool(self, *args):
            response = outcomes.pop(0)
            return SearchOutcome("ok" if response.ok else "failed", SearchIntent("search", "unknown", ""), response, None, "")
    owner = answer_tools.PublicResearch("核对", SearchTurn("", "direct", datetime.now()), search_runtime=Runtime())
    for _ in range(2):
        asyncio.run(owner.execute("read_url", {"url": "https://example.com/fixture"}, 1))
    assert json.loads(owner.read_evidence({"source": 1}))["text"] == "原始成功资料"
    assert owner.outcome()["status"] == "ok"


def test_image_context_deduplicates_only_same_numbered_observation(monkeypatch):
    from qq_hermes_bridge import media
    from test_reply_actions import configure_native, GROUP
    from test_direct_reply_inflight import make_at_event
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "OCR_INCLUDE_IN_PROMPT", True)
    monkeypatch.setattr(bridge, "ocr_enabled_for_route", lambda *a: True)
    monkeypatch.setattr(bridge, "IMAGE_MEMORY_ENABLED", False)
    monkeypatch.setattr(bridge, "cached_ocr_reference_result", lambda *a, **k:
        media.MediaRecognition(0, "image", "ok", text="同样的文字"))
    seen = []
    async def complete(messages, tools, **kwargs):
        seen.append(json.loads(json.dumps(messages)))
        return turn("两张图片都有这些字。")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **k: False)
    event = make_at_event(text="两张图写了什么？")
    event["message"] += [{"type": "image", "data": {"file": name}} for name in ("first", "second")]
    prompt = "已有识别：\n" + media.format_media_context(
        [media.MediaRecognition(0, "image", "ok", text="同样的文字")], max_chars=0)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, "两张图写了什么？"))
    assert result["ok"] and len(seen) == 1
    joined = "\n".join(m.get("content", "") for m in seen[0])
    assert joined.count("- 图片1：文字：同样的文字") == 1
    assert joined.count("- 图片2：文字：同样的文字") == 1


def test_editor_reuses_successful_backup_without_retrying_failed_primary(monkeypatch):
    from qq_hermes_bridge import native_chat, reply_compression
    from test_reply_compression import bridge_for_test, turn as edit_turn
    from test_direct_reply_inflight import make_at_event
    bridge = bridge_for_test(monkeypatch)
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **k:
        {"model": "free", "base_url": "http://127.0.0.1:18890/v1", "api_key_env": "SYNTHETIC_KEY"})
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "fallback_text_http_config", lambda:
        {"model": "deepseek-flash", "base_url": "https://api.deepseek.com/v1", "api_key_env": "BACKUP_KEY"})
    responses = iter([native_chat.Turn(False, reason="http_status"), turn("必要的回答。"), edit_turn(reply_compression.KEEP_DRAFT)])
    calls, sent = [], []
    async def complete(messages, tools, **kwargs):
        calls.append((kwargs["config"].model, kwargs["config"].usage_phase))
        return next(responses)
    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "retcode": 0}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    event = make_at_event(message_id=7654)
    result = asyncio.run(bridge.process_direct_reply_intent(975688631,
        {"event": event, "user_text": "当前问题", "trigger": "at"}))
    assert result["replied"] and len(sent) == 1
    assert calls == [("free", "primary"), ("deepseek-flash", "fallback"), ("deepseek-flash", "fallback")]


def test_saved_result_pagination_accounts_for_escaped_json_before_native_cap():
    from datetime import datetime
    from qq_hermes_bridge import answer_tools
    from qq_hermes_bridge.search.contracts import Evidence, SearchTurn
    owner = answer_tools.PublicResearch("query", SearchTurn("", "direct", datetime.now()), search_runtime=object())
    owner.sources.append(Evidence("fixture", "https://example.com/fixture", ""))
    text = '\\"\n' * 6000
    owner.captured["https://example.com/fixture"] = {"url": "https://example.com/fixture", "title": "fixture",
        "text": text, "published_at": "", "retrieved_at": 1800000000, "truncated": True}
    parts, offset = [], 0
    while offset is not None:
        raw = owner.read_evidence({"source": 1, "offset": offset, "limit": 12000})
        assert len(raw) <= 13000
        value = json.loads(raw)
        parts.append(value["text"])
        assert value["next_offset"] is None or value["next_offset"] > offset
        offset = value["next_offset"]
    assert "".join(parts) == text
