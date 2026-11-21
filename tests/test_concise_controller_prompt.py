"""Scoped prompt composition, with invented roles and mocked model/send I/O."""
import asyncio
from copy import deepcopy
from dataclasses import replace

import pytest

from qq_hermes_bridge import answer_policy, conversation_voice, persona_prompt
from qq_hermes_bridge import transcript_prompt as tp, response_discipline as rd, dialogue_focus
from test_answer_agent import turn
from test_conversation_controller import submit
from test_conversation_controller_runtime import configure
from test_conversation_view import context, original_messages
from test_dialogue_memory_context_repair import request
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


@pytest.mark.parametrize("custom", [False, True])
@pytest.mark.parametrize("extra", [False, True])
def test_only_complete_compiler_prefix_changes_and_role_is_byte_identical(custom, extra):
    # Even literal copies of host policy within an administrator role survive.
    role = (persona_prompt.GROUP_ROLE_HEADER if custom else "角色设定") + "\n爱讲故事。\n" + tp.reply_actions.POLICY
    role += "\n" + tp.reply_actions.REQUIRED_REPLY + "\n" + conversation_voice.RULES
    req = request(80000)
    req = replace(req, sections=tuple(replace(s, body=persona_prompt.bundle("基础配置", role))
        if s.key == "persona" else s for s in req.sections),
        response_policy=rd.ResponseDiscipline(evidence=extra, realization=extra))
    rendered = tp.render(req, (), view_context=context())
    baseline = tp.render(req, ())
    assert original_messages(rendered) == baseline.messages
    source = rendered.messages[0].content
    before, heading, configured = source.partition(tp.IDENTITY_HEADING)
    compact = tp.concise_controller_system(source)
    after, new_heading, preserved = compact.partition(tp.IDENTITY_HEADING)
    assert heading == new_heading and preserved == configured
    assert len(after) < len(before) / 2
    assert compact.count(answer_policy.CONVERSATION_POLICY) == 1
    assert tp.concise_controller_system(compact) == compact
    assert tp.concise_controller_system("custom system\n" + source) == "custom system\n" + source
    malformed = source.replace(tp.IDENTITY_HEADING, "\nunknown boundary\n", 1)
    assert tp.concise_controller_system(malformed) == malformed


def test_optional_focus_prefix_is_recognized_without_touching_role():
    prefix = "\n".join((tp.SYSTEM, answer_policy.COMMON_POLICY,
        tp.reply_actions.CONTEXT_POLICY, tp.reply_actions.POLICY,
        dialogue_focus.FOCUS_RULE, rd.EVIDENCE_RULE, rd.REALIZATION_RULE,
        persona_prompt.MERGE_POLICY, conversation_voice.RULES))
    suffix = tp.IDENTITY_HEADING + "虚构角色\n" + prefix
    compact = tp.concise_controller_system(prefix + suffix)
    assert compact.endswith(suffix)
    assert compact.startswith(tp.CONCISE_SYSTEM)


@pytest.mark.parametrize("custom", [False, True])
def test_actual_enrolled_request_uses_short_policy_once_and_keeps_sources(monkeypatch, custom):
    bridge = configure(monkeypatch)
    role = persona_prompt.GROUP_ROLE_HEADER + "\n虚构角色，喜欢简洁表达。" if custom else ""
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt",
                        lambda gid: persona_prompt.bundle("基础配置：不编造经历。", role))
    event = make_at_event(message_id=51)
    prompt = bridge.build_prompt(event, "看看这段材料")
    source_system = prompt.messages[0].content
    source_tail = source_system.partition(tp.IDENTITY_HEADING)[2]
    before = deepcopy(prompt.messages)
    seen = []
    sequence = iter([submit(), turn("这段说的是两个人的选择。")])

    async def complete(messages, tools, **kwargs):
        seen.append((deepcopy(messages), deepcopy(tools)))
        return next(sequence)

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    result = asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, "看看这段材料"))
    assert result
    assert len(seen) == 2 and prompt.messages == before
    system = seen[0][0][0]["content"]
    assert system.startswith(tp.CONCISE_SYSTEM)
    assert system.count(answer_policy.CONVERSATION_POLICY) == 1
    for messages, _ in seen:
        # The concise replacement must retain expression guidance in both
        # planning and final answering, including independent group roles.
        assert messages[0]["content"].count(conversation_voice.DIRECTNESS_RULE) == 1
        assert messages[0]["content"].count(conversation_voice.REPLY_SCOPE_RULE) == 1
        assert answer_policy.CAPABILITY_POLICY in messages[0]["content"]
    assert source_tail in system
    host_prefix = system.partition(tp.IDENTITY_HEADING)[0]
    assert answer_policy.COMMON_POLICY not in host_prefix
    assert conversation_voice.RESPONSE_ORGANIZATION_RULE not in host_prefix
    assert tp.reply_actions.CONTEXT_POLICY not in host_prefix
    assert all(t["function"]["name"] != "skip_reply" for t in seen[0][1])
    choose = next(t['function'] for t in seen[0][1] if t['function']['name'] == 'choose_delivery')
    point_description = choose['parameters']['properties']['turn_plan']['properties']['point']['description']
    assert '本轮明确索取的内容和层级' in point_description
    assert '问类别或名称就只写名称' in point_description
    # All original material remains in the request. Only the compiler's legacy
    # real-at reminder is removed as before; source refs/selection are unchanged.
    for message in prompt.messages[1:]:
        expected = message.content.replace(tp.reply_actions.REQUIRED_REPLY, "")
        assert any(expected in m.get("content", "") for m in seen[0][0])
