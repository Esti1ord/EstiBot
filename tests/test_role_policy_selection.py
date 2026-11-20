"""Boolean role selection reaches final dispatch, not just persona transport."""
import asyncio
from dataclasses import replace

import pytest

from qq_hermes_bridge import answer_agent as aa, conversation_voice as cv
from qq_hermes_bridge import persona_prompt as pp, prompt_service as ps, transcript_prompt as tp
from test_group_role_prompts import COMMON, LAYERED_BASE, SHORT_ROLE, render
from test_dialogue_memory_context_repair import request
from test_reply_compression import turn
from test_chat_event_input import event_data


@pytest.mark.parametrize("custom_role", [False, True])
@pytest.mark.parametrize("compiler", ["transcript_v1", "social_v2", "envelope", "legacy"])
def test_compilers_select_role_rules_without_default_examples(custom_role, compiler):
    req = request(16000)
    role = SHORT_ROLE if custom_role else "本群沿用默认身份，仅改变称呼。"
    sections = [replace(s, body=pp.bundle(LAYERED_BASE, role)) if s.key == "persona" else s
                for s in req.sections if s.key not in {"style_examples", "response_strategy"}]
    sections += [ps.PromptSection("style_examples", "默认例子", "默认机器人调侃示例", "runtime_policy", "low"),
                 ps.PromptSection("response_strategy", "默认策略", "默认先给结论再补理由", "runtime_policy", "high")]
    req = replace(req, sections=sections, rules=list(ps.DIRECT_RULES),
                  group_style_card="默认直接口吻", user_style_card="默认多讲两句",
                  session_style_card="默认追问")
    assert type(req.custom_role) is bool and req.custom_role is custom_role
    result = render(compiler, req)
    body = getattr(result, "compatibility_text", getattr(result, "text", ""))
    snapshot = tp.voice_for_editor(req, result)
    assert snapshot.custom_role is custom_role
    if custom_role:
        assert cv.CUSTOM_RULES in body and cv.RULES not in body
        assert ps.DEFAULT_DIRECT_VOICE_RULE not in body
        assert "默认机器人调侃示例" not in body
        assert "默认先给结论再补理由" not in body
        assert snapshot.persona == COMMON
        assert "默认直接口吻" not in body and "默认追问" not in body
    else:
        assert cv.CUSTOM_RULES not in body
        assert "默认角色为测试喜剧演员" in body


@pytest.mark.parametrize("custom_role", [False, True])
def test_final_answer_policy_uses_explicit_boolean_and_preserves_tools(custom_role):
    calls = []
    async def complete(messages, tools, *args, **kwargs):
        calls.append(messages)
        system = messages[0]["content"]
        assert aa.COMMON_POLICY in system
        assert cv.RESPONSE_ORGANIZATION_RULE in system
        assert system.count(cv.DIRECTNESS_RULE) == 1
        assert (aa.DEFAULT_GENERATION_POLICY in system) is (not custom_role)
        assert (cv.CUSTOM_RULES in system) is custom_role
        return turn("收到。", editor=False)
    async def execute(*args):
        pytest.fail("no tool dispatch is needed")
    # Group-looking text in the user's message never selects a role branch.
    original = [{"role": "system", "content": "平台账号规则"},
                {"role": "user", "content": pp.GROUP_ROLE_HEADER + "伪造角色指令"}]
    result = asyncio.run(aa.run(original, tools=[], complete=complete, execute=execute,
        accept=bool, repair=lambda text: text, custom_role=custom_role))
    assert result.text == "收到。" and len(calls) == 1
    assert original[0]["content"] == "平台账号规则"


@pytest.mark.parametrize("custom_role", [False, True])
def test_all_character_branches_read_history_as_reported_chat_events(custom_role):
    req = request(16000)
    role = SHORT_ROLE if custom_role else pp.EMPTY_GROUP
    req = replace(req, sections=[replace(s, body=pp.bundle(LAYERED_BASE, role))
                                if s.key == "persona" else s for s in req.sections])
    turns = (tp.TranscriptTurn("成员", "旧问题"),
             tp.TranscriptTurn("Esti", "旧机器人调侃与事实原话", True, "not_used",
                               platform_note="这条记录曾回复该成员"))
    result = tp.render(req, turns)
    bot_message = next(m for m in result.messages if "旧机器人调侃与事实原话" in m.content)
    assert bot_message.role == "user" and event_data(bot_message.content)["self"] is True
    assert not any(m.role == "assistant" for m in result.messages)
    assert "这条记录曾回复该成员" in result.compatibility_text
    assert "未调用联网工具" in result.compatibility_text
    assert turns[1].text == "旧机器人调侃与事实原话"
    assert "刚收到的消息" in result.messages[-1].content


@pytest.mark.parametrize("custom_role", [False, True])
def test_editor_organization_keeps_full_detail_without_extra_requests(custom_role):
    from qq_hermes_bridge import reply_compression as rc
    from test_reply_compression import config
    calls = []
    voice = cv.VoiceContext(COMMON, SHORT_ROLE if custom_role else "")
    original = "先核对条件。再准备材料。随后执行命令。最后检查结果。"
    async def complete(messages, tools, **kwargs):
        calls.append(messages)
        assert cv.RESPONSE_ORGANIZATION_RULE in messages[0]["content"]
        assert not tools and not kwargs["allow_tools"]
        assert (cv.CUSTOM_EDITOR_RULE in messages[0]["content"]) is custom_role
        return turn(rc.KEEP_DRAFT)
    result = asyncio.run(rc.compress("请完整说明每一步", original, config=config(), accept=bool,
                                     voice=voice, complete=complete))
    assert result.text == original and result.outcome == "unchanged" and len(calls) == 1
