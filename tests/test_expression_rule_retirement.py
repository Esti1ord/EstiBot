"""Prompt contracts and unchanged delivery; no model quality claims."""
from pathlib import Path

import pytest

from qq_hermes_bridge import conversation_voice, persona_prompt, prompt_service, transcript_prompt
from qq_hermes_bridge.conversation_expression import ExpressionContextController
from test_answer_agent import turn
from test_conversation_controller import run, submit
from test_conversation_social_plan import proposal, targets
from test_prompt_service_module import DIRECT_PROMPT_KWARGS


RETIRED = (
    "不知道就说不知道", "不知道也可以直接说不知道",
    "缺少资料或自己不知道时可以直接说明", "不能确认的如实说明",
    "简短说明无法核查", "注明缺口", "缺口如实说明",
    "point、action 和 unresolved 是已选表达约束",
    "只给一句自然、简短的不确定说明或追问", "结尾最多补一句自然的保留说明",
    "以荒诞且明显的玩笑调侃回应",
    "信息不足时保留不确定", "不作无依据的判断",
    "不要主动复刻、复读或强化群友话术、口癖、梗词",
    "问类别或名称就列名称", "问类别、名称或有哪些，只列类别或名称",
    "例如问熟鸡肉换什么吃法",
)


@pytest.mark.parametrize("renderer", ["legacy", "envelope", "social", "transcript"])
@pytest.mark.parametrize("custom", [False, True])
def test_live_prompt_paths_do_not_instruct_unsolicited_disclaimers(renderer, custom):
    base = (Path(__file__).resolve().parents[1] / "qq_hermes_bridge/base_persona.md").read_text()
    role = persona_prompt.GROUP_ROLE_HEADER + "\n虚构管理员角色。" if custom else ""
    options = {**DIRECT_PROMPT_KWARGS, "persona": persona_prompt.bundle(base, role),
               "total_budget_chars": 48000}
    if renderer == "transcript":
        request = prompt_service.build_direct_prompt_request(**options)
        rendered = transcript_prompt.render(request, ())
    else:
        method = {"legacy": "build_rendered_chat_prompt", "envelope": "build_rendered_chat_envelope",
                  "social": "build_rendered_chat_social_v2"}[renderer]
        rendered = getattr(prompt_service, method)(**options)
    text = rendered.text if hasattr(rendered, "text") else rendered.compatibility_text
    assert not any(rule in text for rule in RETIRED)
    assert "不编造" in text
    assert conversation_voice.REPLY_SCOPE_RULE.split('\n', 1)[1] in text


@pytest.mark.parametrize("body", ["这下热闹了。", "这个我不知道。", "你想比较哪两个选项？",
                                 "我更喜欢第二个。", "可能是周五，日期还没确认。"])
def test_unresolved_is_retained_as_data_without_body_or_word_filter(body):
    state = ExpressionContextController(targets(True), view_refs=("s1",))
    value = proposal(action="banter", kind="group", ref="")
    value["turn_plan"]["unresolved"] = ["虚构且与这次接话无关的日期缺口"]
    result, seen, executed, _ = run([submit(value), turn(body)], state=state, required=True)
    assert result.text == body and result.rounds == 2 and not executed
    assert state.plan.unresolved == ("虚构且与这次接话无关的日期缺口",)
    expression = "\n".join(m.get("content", "") for m in seen[-1][0])
    assert "unresolved 是内部事实缺口，不是正文待答清单" in expression
    assert not any(rule in expression for rule in RETIRED)


@pytest.mark.parametrize("status", ["disabled", "failed"])
def test_search_status_does_not_prescribe_a_disclaimer_or_question(status):
    from qq_hermes_bridge.search.rendering import render_context
    text = render_context(status=status, response=None, assessment=None)
    assert not any(rule in text for rule in RETIRED)
    assert "不虚构核查结果" in text
