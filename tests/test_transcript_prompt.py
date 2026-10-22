from dataclasses import replace

import pytest

from qq_hermes_bridge import generation_service as gs, model_client as mc, prompt_envelope as pe
from qq_hermes_bridge import transcript_prompt as tp
from test_dialogue_memory_context_repair import request
from test_chat_event_input import event_data


def test_chronological_roles_current_last_and_source_separation():
    turns = (tp.TranscriptTurn("甲〔成员1〕", "原始约定两点"),
             tp.TranscriptTurn("Esti", "刚才说成了三点", True))
    rendered = tp.render(request(16000), turns)
    assert rendered.messages[0].role == "system"
    assert rendered.messages[-1].role == "user"
    assert "刚收到的消息" in rendered.messages[-1].content
    assert "请核对原话" in rendered.messages[-1].content
    histories = [m for m in rendered.messages if m.role == "assistant" or m.content.startswith("#")]
    assert [m.role for m in histories] == ["user", "user"]
    assert event_data(histories[0].content)["self"] is False
    assert event_data(histories[1].content)["self"] is True
    assert "未确认" in rendered.compatibility_text
    assert "本轮查档与回忆结果" in rendered.compatibility_text
    assert "顺着接一句" not in rendered.compatibility_text
    assert "来源：" not in rendered.compatibility_text


def test_many_turns_survive_real_transport_builder_and_fallback():
    rendered = tp.render(request(16000), tuple(tp.TranscriptTurn(f"成员{i}", f"消息{i}", i % 2 == 1) for i in range(20)))
    prompt = gs.StructuredPromptText(rendered.compatibility_text, rendered.messages)
    req = gs.GenerationRequest(prompt=str(prompt), messages=prompt.messages, compatibility_prompt=str(prompt))
    payload = mc.build_openai_compatible_chat_request(model="invented", messages=req.messages)
    assert len(payload["messages"]) > 8
    assert not any(m["role"] == "assistant" for m in payload["messages"])
    assert sum(event_data(m["content"])["self"] for m in payload["messages"] if m["content"].startswith("#")) == 10
    assert payload["messages"][-1]["content"] == rendered.messages[-1].content
    assert "消息1" not in repr(req)
    assert "消息1" not in repr(rendered)


def test_bounded_capacity_still_rejects_overflow():
    messages = (pe.PromptMessage("user", "invented"),) * (pe.MAX_PROMPT_MESSAGES + 1)
    with pytest.raises(ValueError):
        mc.safe_chat_messages(messages)
    with pytest.raises(TypeError):
        gs.StructuredPromptText("invented", messages)


def test_admin_reports_actual_transcript_compiler_without_content():
    from qq_hermes_bridge import admin_view
    result = admin_view._prompt_kind_overview(
        "direct", group_id=101, context_stats={}, max_prompt_chars=3500,
        ocr_enabled=True, self_learning_enabled=False, direct_prompt_profile="fast",
        direct_prompt_total_budget_chars=16000, prompt_renderer="transcript_v1",
    )
    assert result["compiler_version"] == "transcript_v1"
    assert result["total_budget_chars"] == 16000
    assert all(s["content_hidden"] for s in result["sections"])
    assert "当前问题" not in repr(result)


def test_budget_evicts_whole_older_turns_before_current_quote():
    # Leave room for mandatory shared policies and a recent turn; older history
    # must still be evicted as whole turns under the remaining budget.
    req = request(100000)
    required = replace(req, sections=[s for s in req.sections if s.key in {
        "persona", "current_message", "runtime_date", "quoted_context"}])
    budget = len(tp.render(required, ()).compatibility_text) + 800
    rendered = tp.render(replace(req, total_budget_chars=budget),
                         tuple(tp.TranscriptTurn(f"成员{i}", "消息" * 100) for i in range(20)))
    assert len(rendered.compatibility_text) <= budget
    assert rendered.total_truncated
    assert "完整原话" in rendered.compatibility_text
    assert "请核对原话" in rendered.messages[-1].content
    history = [m for m in rendered.messages if m.content.startswith("#")]
    assert history and "成员19" in history[-1].content


def test_runtime_transcript_path_skips_pending_and_current_duplicate(monkeypatch):
    import bridge
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    source = {"group_id": 101, "user_id": 22, "self_id": 99, "message_id": 3,
              "sender": {"nickname": "乙"}, "message": [{"type": "text", "data": {"text": "请核对原话"}}]}
    items = [
        {"message_id": 1, "user_id": 22, "name": "乙", "text": "约了两点"},
        {"message_id": 2, "user_id": 99, "name": "Esti", "text": "约了三点", "role": "机器人"},
        {"message_id": 3, "user_id": 22, "name": "乙", "text": "请核对原话"},
        {"user_id": 99, "name": "Esti", "text": "正在处理", "role": "机器人，正在生成回复"},
    ]
    monkeypatch.setattr(bridge, "recent_messages_for_group", lambda group: items)
    prompt = bridge.build_prompt(source, "请核对原话")
    assert isinstance(prompt, gs.StructuredPromptText)
    assert [m.role for m in prompt.messages if m.role == "assistant" or m.content.startswith("#")] == ["user", "user"]
    assert not any("正在处理" in m.content for m in prompt.messages)
    assert sum("请核对原话" in m.content for m in prompt.messages) == 1
    assert "刚收到的消息" in prompt.messages[-1].content
