"""Stable request templates preserve local target validation and source roles."""
import asyncio
from dataclasses import replace
import json

import pytest

from qq_hermes_bridge import conversation_voice as cv, persona_prompt as pp
from qq_hermes_bridge import model_client, prompt_envelope as pe, reply_compression as rc
from qq_hermes_bridge import transcript_prompt as tp
from test_dialogue_memory_context_repair import request
from test_reply_actions import finish, targets
from test_reply_compression import config, turn
from test_chat_event_input import event_data


def minimal_request(budget=100000, *, summary="较早大家约定周四开会。", custom=False):
    req = request(budget)
    sections = [s for s in req.sections if s.key in {"persona", "current_message", "runtime_date"}]
    summary_section = next(s for s in req.sections if s.key == "summary_context")
    sections.append(replace(summary_section, body=summary))
    if custom:
        sections = [replace(s, body=pp.bundle("按原话核对事实。", pp.GROUP_ROLE_HEADER + "\n虚构的图书馆学徒。"))
                    if s.key == "persona" else s for s in sections]
    return replace(req, sections=sections)


@pytest.mark.parametrize("required,pending", [(False, False), (False, True), (True, False)])
def test_target_changes_do_not_rewrite_tool_schemas(required, pending):
    one = replace(targets(), reply_required=required)
    two = replace(one, people=one.people[:-1], messages=one.messages[:1])
    assert one.schema() == two.schema()
    assert one.control_schemas(participation_pending=pending) == two.control_schemas(participation_pending=pending)
    assert one.control_catalog() != two.control_catalog()
    schemas = one.control_schemas(participation_pending=pending)
    assert ("skip_reply" not in [s["function"]["name"] for s in schemas]) == required
    assert one.resolve_control({"reply_to": "m2"}).reply_id == "50"
    assert two.resolve_control({"reply_to": "m2"}) is None
    assert one.resolve_control({"addressee": "unknown"}) is None
    assert one.resolve_control({"mentions": ["p2"]}) is None  # self is never a target
    assert one.resolve(finish(reply_to="unknown")) is None


@pytest.mark.parametrize("custom", [False, True])
def test_editor_reuses_full_fixed_task_and_voice_before_variable_text(custom):
    seen = []
    voice = cv.VoiceContext("共同规则。", (pp.GROUP_ROLE_HEADER + "\n虚构学徒。") if custom else "本群随和。")
    async def complete(messages, tools, **kwargs):
        assert tools == [] and kwargs["config"].reasoning_effort == "off"
        seen.append(messages)
        return turn(rc.KEEP_DRAFT)
    for question, draft in (("甲问题", "甲草稿及必要条件。"), ("乙问题", "乙草稿和完整代码。")):
        result = asyncio.run(rc.compress(question, draft, config=config(), accept=bool,
                                        voice=voice, delivery_context="交流对象：甲。", complete=complete))
        assert result.text == draft
    assert len(seen) == 2 and seen[0][0] == seen[1][0]
    for messages in seen:
        data = json.loads(messages[1]["content"])
        assert list(data) == ["task", "voice", "delivery_context", "question", "draft"]
        assert data["voice"] == voice.as_data() and data["task"] == rc.EDIT_TASK
    assert seen[0][1]["content"].split(', "question":')[0] == seen[1][1]["content"].split(', "question":')[0]


def test_async_summary_changes_preserve_the_entire_chronological_prefix():
    history = (tp.TranscriptTurn("甲", "周四见。", message_id="1"),
               tp.TranscriptTurn("Esti", "好。", True, "not_used", message_id="2"))
    one = tp.render(minimal_request(summary="旧摘要。"), history)
    two = tp.render(minimal_request(summary="刚完成的摘要。"), history)
    boundary = next(i for i, m in enumerate(one.messages) if "【未确认：较早聊天的归纳摘要】" in m.content)
    assert boundary > 2 and one.messages[:boundary] == two.messages[:boundary]
    assert one.messages[-1] == two.messages[-1]
    assert "刚收到的消息" in one.messages[-1].content


@pytest.mark.parametrize("custom", [False, True])
def test_same_answer_notes_share_one_message_without_merging_other_turns(custom):
    history = (tp.TranscriptTurn("Esti", "仅在周四可用。", True, "results_received", platform_note="交流对象是甲。"),
               tp.TranscriptTurn("甲", "这是谁的结论？", message_id="3"),
               tp.TranscriptTurn("乙", "我也想核对。", message_id="4"))
    rendered = tp.render(minimal_request(custom=custom), history)
    notes = [m for m in rendered.messages if "【平台发送记录" in m.content]
    assert len(notes) == 1 and notes[0].role == "user"
    assert "【平台检索记录" in notes[0].content and "交流对象是甲。" in notes[0].content
    assert event_data(notes[0].content)["text"] == "仅在周四可用。" and event_data(notes[0].content)["self"] is True
    assert sum(m.content.startswith("#") for m in rendered.messages) == 3
    assert not any(m.role == "assistant" for m in rendered.messages)


def test_custom_history_count_uses_coalesced_messages_and_reserves_native_directories():
    history = tuple(tp.TranscriptTurn("Esti", f"答复{i}。", True, "not_used", platform_note="交流对象是甲。")
                    for i in range(100))
    rendered = tp.render(minimal_request(custom=True), history)
    retained = [d for d in rendered.diagnostics if d.key.startswith("history_") and d.rendered_char_count]
    assert len(retained) == 100 and not rendered.total_truncated
    assert len(rendered.messages) + tp.NATIVE_MESSAGE_RESERVE <= pe.MAX_PROMPT_MESSAGES
    model_client.safe_chat_messages((*rendered.messages[:-1],
                                    pe.PromptMessage("user", "本轮发送目录"),
                                    pe.PromptMessage("user", "本轮资料目录"), rendered.messages[-1]))


def test_message_pressure_evicts_whole_blocks_with_answer_notes_attached(monkeypatch):
    # One API message now holds each original answer and all its notes. Use a
    # genuinely smaller transport budget to exercise whole-block eviction.
    monkeypatch.setattr(pe, "MAX_PROMPT_MESSAGES", 65)
    history = tuple(tp.TranscriptTurn("Esti", f"答复{i}。", True, "not_used", platform_note="交流对象是甲。")
                    for i in range(100))
    rendered = tp.render(minimal_request(summary=""), history)
    retained = [d.key for d in rendered.diagnostics if d.key.startswith("history_") and d.rendered_char_count]
    assert retained[0] == "history_41" and retained[-1] == "history_100"
    assert len(retained) == 60 and len(rendered.messages) + tp.NATIVE_MESSAGE_RESERVE <= pe.MAX_PROMPT_MESSAGES
    for i, message in enumerate(rendered.messages):
        if "【平台发送记录" in message.content:
            assert message.role == "user" and event_data(message.content)["self"] is True
    assert "上下文预算有限" in rendered.compatibility_text


def test_late_append_does_not_change_retained_source_notes_or_history(monkeypatch):
    monkeypatch.setattr(pe, "MAX_PROMPT_MESSAGES", 65)
    history = tuple(tp.TranscriptTurn("Esti", f"答复{i}。", True, "not_used", platform_note="交流对象是甲。")
                    for i in range(98))
    one = tp.render(minimal_request(summary=""), history)
    two = tp.render(minimal_request(summary=""), history + (tp.TranscriptTurn("甲", "新问题。"),))
    # Both requests have already evicted the same four old blocks. A new turn
    # appends after all retained historical answers, never inside their notes.
    boundary = next(i for i, m in enumerate(one.messages) if "上下文预算有限" in m.content)
    assert one.messages[:boundary] == two.messages[:boundary]


def test_budget_uses_the_runtime_compaction_block_size(monkeypatch):
    monkeypatch.setattr(pe, "MAX_PROMPT_MESSAGES", 65)
    history = tuple(tp.TranscriptTurn("Esti", f"答复{i}。", True, "not_used") for i in range(100))
    rendered = tp.render(minimal_request(summary=""), history, history_block_size=25)
    retained = [d.key for d in rendered.diagnostics if d.key.startswith("history_") and d.rendered_char_count]
    assert retained[0] == "history_51" and retained[-1] == "history_100"
    with pytest.raises(ValueError, match="history block size"):
        tp.render(minimal_request(), (), history_block_size=True)
