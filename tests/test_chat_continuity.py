"""Invented local-only cases for timestamped recaps and mid-tool arrivals."""
import asyncio
import json
from dataclasses import replace

import pytest

from qq_hermes_bridge import answer_agent, chat_arrivals, context_store, reply_actions, speaker_identity, transcript_prompt
from test_answer_agent import turn
from test_chat_event_input import STAMP, event_data
from test_direct_reply_inflight import make_at_event
from test_dialogue_memory_context_repair import request
from test_reply_actions import GROUP, configure_native, targets


def row(mid, text="补充：应按周五的新安排。", *, uid=111, **extra):
    return {"group_id": GROUP, "message_id": mid, "user_id": uid, "name": "同名", "text": text,
            "timestamp": STAMP, **extra}


def reader(initial=()):
    return chat_arrivals.Reader(GROUP, speaker_identity.GroupAccounts(GROUP, "999"), list(initial))


def added_events(text):
    return [event_data(line) for line in text.splitlines() if line.startswith("+")]


def test_recap_source_interval_and_original_ids_are_observed_not_model_generated():
    source = [row("-8", timestamp=STAMP + 20), row("3", timestamp=STAMP), row("-4", timestamp=None)]
    record = context_store.summary_record("原安排后来有更正。", source)
    assert record["source"] == {"message_count": 3, "first_message": "-8", "last_message": "-4",
                                "start": STAMP, "end": STAMP + 20, "time_count": 2}
    label = context_store.summary_source_label(record)
    assert "部分消息已知时间" in label and "首尾消息=-8～-4" in label
    assert context_store.summary_source_label("旧文本摘要") == ""
    unknown = context_store.summary_record("旧片段。", [row("1", timestamp=None)])
    assert "时间未记录" in context_store.summary_source_label(unknown)
    assert "start" not in unknown["source"]


@pytest.mark.parametrize("bad", [{"message_count": True}, {"message_count": -1},
    {"message_count": 2, "start": STAMP + 1, "end": STAMP, "time_count": 2},
    {"message_count": 2, "start": STAMP, "end": STAMP, "time_count": 3}])
def test_malformed_source_metadata_cannot_supply_a_false_known_interval(bad):
    record = context_store.normalize_summary({"text": "正文。", "source": bad}, max_chars=100)
    assert context_store.summary_text(record) == "正文。"
    if type(record) is dict:
        assert "start" not in record["source"]


def test_recap_cache_roundtrip_keeps_original_text_and_group_source_metadata(monkeypatch, tmp_path):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", False)
    monkeypatch.setattr(bridge, "CONTEXT_CACHE_FILE", tmp_path / "cache.jsonl")
    bridge._context_summaries_by_group.clear()
    record = context_store.summary_record("一个较早安排，后来有人更正。", [row("1"), row("2", timestamp=STAMP + 5)])
    bridge.context_summaries_for_group(GROUP).extend(["没有来源时间的旧摘要", record])
    bridge.context_summaries_for_group(7).append("别群摘要")
    bridge.remember_message_item(GROUP, row("3"))
    bridge.save_context_cache()
    saved = [json.loads(line) for line in bridge.CONTEXT_CACHE_FILE.read_text().splitlines()]
    assert all("_context_observation" not in line for line in saved)
    bridge.load_context_cache()
    assert list(bridge.context_summaries_for_group(GROUP)) == ["没有来源时间的旧摘要", record]
    formatted = bridge.format_context_summaries(GROUP)
    assert "首尾消息=1～2" in formatted and "别群摘要" not in formatted
    assert formatted.index("没有来源时间") < formatted.index("一个较早安排")
    assert bridge._admin_context_stats_for_group(GROUP)["summary_total_chars"] == len("没有来源时间的旧摘要") + len(record["text"])


def test_live_compaction_binds_summary_to_actual_removed_batch(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", False)
    monkeypatch.setattr(bridge, "CONTEXT_MAX_MESSAGES", 2)
    monkeypatch.setattr(bridge, "CONTEXT_SUMMARIZE_BATCH", 2)
    monkeypatch.setattr(bridge, "CONTEXT_SUMMARIZE_ENABLED", True)
    bridge._context_summaries_by_group.clear()
    monkeypatch.setattr(bridge, "summarize_context_messages", lambda group, messages: "较早约定。")
    for i in range(4):
        bridge.remember_message_item(GROUP, row(str(i), timestamp=STAMP + i))
    summary = bridge.context_summaries_for_group(GROUP)[0]
    assert summary["source"]["first_message"] == "0" and summary["source"]["last_message"] == "1"
    assert summary["source"]["start"] == STAMP and summary["source"]["end"] == STAMP + 1
    assert [r["message_id"] for r in bridge.recent_messages_for_group(GROUP)] == ["2", "3"]


def test_recap_metadata_updates_do_not_rewrite_the_raw_history_prefix():
    req = request(20000)
    history = (transcript_prompt.TranscriptTurn("甲", "最近原话。", account_label="account-a", message_id="5", timestamp=STAMP),)
    outputs = []
    for offset in (0, 86400):
        summary = context_store.summary_record("较早约定。", [row("1", timestamp=STAMP - 86400 - offset)])
        req = replace(req, sections=[replace(s, body=context_store.summary_source_label(summary)+summary["text"])
            if s.key == "summary_context" else s for s in req.sections])
        outputs.append(transcript_prompt.render(req, history))
    boundary = next(i for i,m in enumerate(outputs[0].messages) if "【未确认：较早聊天的归纳摘要】" in m.content)
    assert outputs[0].messages[:boundary] == outputs[1].messages[:boundary]
    assert outputs[0].messages[boundary] != outputs[1].messages[boundary]
    assert "原话窗口之前" in outputs[0].messages[boundary].content
    assert outputs[0].messages[-1] == outputs[1].messages[-1]


def test_arrivals_keep_order_identity_and_do_not_merge_foreign_groups_or_pending_rows():
    old = row("-99")
    source = reader([old])
    records = [old, row("-8", uid=222), row("3", uid=333), row("7", uid=999),
               row("10", group_id=7), row("11", message_type="private"), row("12", role="机器人，正在生成回复")]
    text = source.collect(records, 10000)
    rows = added_events(text)
    assert [r["message"] for r in rows] == ["-8", "3", "7"]
    assert rows[0]["name"] == rows[1]["name"] and rows[0]["author"] != rows[1]["author"]
    assert [r["self"] for r in rows] == [False, False, True]
    assert source.collect(records, 10000) == ""
    assert "仍只处理最初那条消息" in text and "不为这些记录另发消息" in text
    assert "同名" not in repr(source)


def test_current_id_duplicates_and_recalled_records_are_not_new_arrivals():
    source = chat_arrivals.Reader(GROUP, speaker_identity.GroupAccounts(GROUP, "999"), [row("1")], "2")
    assert source.collect([row("1"), row("2")], 10000) == ""
    # A received record removed before the next model boundary must not reappear.
    records = [row("1"), row("3")]
    records.pop()
    assert source.collect(records, 10000) == ""


def test_identical_no_id_posts_have_distinct_local_observations(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", False)
    first = row("")
    bridge.remember_message_item(GROUP, first)
    source = reader([dict(first)])  # Same deepcopy behavior as queued snapshots.
    second = row("")
    bridge.remember_message_item(GROUP, second)
    assert first["_context_observation"] != second["_context_observation"]
    rows = added_events(source.collect(list(bridge.recent_messages_for_group(GROUP)), 10000))
    assert len(rows) == 1 and rows[0]["message"] == "未记录"


def test_arrival_budget_keeps_json_valid_reports_omission_and_never_replays_evicted_lines():
    source = reader([row("1")])
    records = [row("20", text='\\"\n' * 5000), row("21", text="后来的一条。")]
    text = source.collect(records, 1200)
    assert len(json.dumps({"role": "user", "content": text}, ensure_ascii=False)) <= 1200
    assert added_events(text) and "未完整展示" in text
    assert source.collect(records, 1200) == ""
    assert reader().collect(records, 10) == ""


def test_tool_batch_is_fully_resolved_before_arrivals_and_prefix_is_unchanged():
    records, seen, calls = [row("1")], [], []
    source = reader(records)
    replies = iter([turn(calls=[("web_search", {"query": "安排"}), ("read_url", {"source": 1})]),
                    turn(calls=[("web_search", {"query": "核对"})]), turn("按补充条件回答。")])
    async def complete(session, *args):
        seen.append(json.loads(json.dumps(session)))
        return next(replies)
    async def execute(name, *args):
        calls.append(name)
        if len(calls) == 1:
            records.append(row("2"))
        return "成功资料。"
    result = asyncio.run(answer_agent.run([{"role": "user", "content": "原问题。"}], tools=answer_agent.TOOLS,
        complete=complete, execute=execute, accept=bool, repair=lambda _: "修正文。",
        arrivals=lambda budget: source.collect(records, budget)))
    assert result.text == "按补充条件回答。" and result.rounds == len(seen) == 3 and result.tool_calls == 3
    assert seen[0] == seen[1][:len(seen[0])]
    extra_index = next(i for i, m in enumerate(seen[1]) if "【处理期间新增" in m.get("content", ""))
    assert [m["role"] for m in seen[1][extra_index-2:extra_index]] == ["tool", "tool"]
    assert sum("【处理期间新增" in m.get("content", "") for m in seen[2]) == 1
    assert len([m for m in seen[2] if m["role"] == "tool"]) == 3


@pytest.mark.parametrize("mode", ["error", "oversize", "budget"])
def test_arrival_failure_or_budget_does_not_discard_tool_evidence_or_add_rounds(mode):
    seen, polled = [], []
    replies = iter([turn(calls=[("web_search", {"query": "资料"})]), turn("已有资料的回答。")])
    async def complete(session, *args):
        seen.append(json.loads(json.dumps(session)))
        return next(replies)
    async def execute(*args):
        return "已成功获取。"
    def collect(budget):
        polled.append(budget)
        if mode == "error":
            raise RuntimeError("private detail")
        return "超出预算" * 100000
    result = asyncio.run(answer_agent.run([{"role": "user", "content": "原问题。"}], tools=answer_agent.TOOLS,
        complete=complete, execute=execute, accept=bool, repair=lambda _: "修正。", arrivals=collect,
        context_budget=100 if mode == "budget" else 100000))
    assert result.text == "已有资料的回答。" and len(seen) == 2
    assert any(m["role"] == "tool" for m in seen[1])
    assert not polled if mode == "budget" else polled
    assert "private detail" not in str(seen)


def test_optional_silence_never_polls_arrivals_or_calls_retrieval():
    async def complete(*args):
        return turn(calls=[("skip_reply", {})])
    async def forbidden(*args):
        pytest.fail("silence must not retrieve")
    result = asyncio.run(answer_agent.run([], tools=answer_agent.TOOLS, complete=complete, execute=forbidden,
        accept=bool, repair=lambda _: "修正。", targets=targets(), participation_required=True,
        arrivals=lambda _: pytest.fail("silence must not poll")))
    assert result.delivery.action == "silence" and result.rounds == 1


def test_delivery_only_round_can_include_new_context_before_its_existing_body_round():
    seen, polls = [], []
    replies = iter([turn(calls=[("choose_delivery", {"addressed_to_me": True})]), turn("接住补充。")])
    async def complete(session, *args):
        seen.append(json.loads(json.dumps(session)))
        return next(replies)
    async def forbidden(*args):
        pytest.fail("delivery alone must not retrieve")
    result = asyncio.run(answer_agent.run([], tools=answer_agent.TOOLS, complete=complete, execute=forbidden,
        accept=bool, repair=lambda _: "修正。", targets=targets(), participation_required=True,
        arrivals=lambda budget: polls.append(budget) or "新增资料。"))
    assert result.text == "接住补充。" and result.rounds == 2 and len(polls) == 1
    assert seen[1][-2]["role"] == "tool" and seen[1][-1]["content"] == "新增资料。"


def test_runtime_tool_arrival_informs_one_answer_without_consuming_next_queued_intent(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", False)
    monkeypatch.setattr(bridge, "is_allowed_group", lambda e: True)
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **k: False)
    monkeypatch.setattr(bridge, "WEB_SEARCH_CONFIG", replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
    event = make_at_event(text="查一下约定是否变了", message_id=51)
    event["time"] = STAMP
    bridge.remember_message(event)
    selected = bridge.reply_action_targets_for_event(event, "查一下约定是否变了")
    snapshot = reply_actions.ContextSnapshot.capture(selected, list(bridge.recent_messages_for_group(GROUP)), "")
    future_intent = {"kind": "direct", "event": {"message_id": 52}}
    from collections import deque
    bridge._reply_queue_by_group[(GROUP, "direct")] = deque([future_intent])
    sessions, sent = [], []
    async def complete(session, schemas, **kwargs):
        sessions.append(json.loads(json.dumps(session)))
        if len(sessions) == 1:
            return turn(calls=[("web_search", {"query": "固定查询"})])
        extra = next(m["content"] for m in session if m.get("role") == "user" and "【处理期间新增" in m.get("content", ""))
        assert added_events(extra)[0]["text"] == "补充条件：要看周五的安排。"
        assert added_events(extra)[0]["message"] == "52"
        directory = next(m["content"] for m in session if "本轮可选发送目录" in m.get("content", ""))
        assert '"current_message":"51"' in directory
        return turn("按你补充的周五安排核对。\n\n需要保留的条件。")
    async def research(self, name, args, timeout):
        late = make_at_event(text="补充条件：要看周五的安排。", message_id=52)
        late["time"] = STAMP + 1
        bridge.remember_message(late)
        return "本次查询的有效资料。"
    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge.answer_tools.PublicResearch, "execute", research)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        {"event": event, "user_text": "查一下约定是否变了", "trigger": "at",
         "_reply_action_targets": selected, "_reply_context_snapshot": snapshot}))
    assert result["replied"] and len(sent) == 1 and len(sessions) == 2
    assert bridge._reply_queue_by_group[(GROUP, "direct")][0] is future_intent
    assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == "按你补充的周五安排核对。\n\n需要保留的条件。"
