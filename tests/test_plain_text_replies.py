"""QQ display formatting must not change literal content or delivery controls."""
import asyncio

import pytest

from qq_hermes_bridge import answer_agent, conversation_voice, reply_compression, reply_actions, prompt_service, transcript_prompt
from qq_hermes_bridge.reply_output import plain_text_reply
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native
from test_prompt_service_module import DIRECT_PROMPT_KWARGS, PROACTIVE_PROMPT_KWARGS


@pytest.mark.parametrize("raw,expected", [
    ("## 结论\n**可以**，但保留条件。\n---", "结论\n可以，但保留条件。"),
    ("普通说明。\n \t\n后续条件。", "普通说明。\n后续条件。"),
    ("hello\r\nworld", "hello\nworld"),
    ("前**重点**后，*可以*，__重点__", "前重点后，可以，重点"),
    ("* 一项\n  + 子项\n1. 操作\n2. 检查", "- 一项\n  - 子项\n1. 操作\n2. 检查"),
    ("[来源](https://example.test/a_(b))", "来源 https://example.test/a_(b)"),
    ("[甲](https://example.test/a)[乙](https://example.test/b)", "甲 https://example.test/a乙 https://example.test/b"),
    ("**[来源](https://example.test/a)**", "来源 https://example.test/a"),
    ("![配图](https://example.test/image.png)", "配图 https://example.test/image.png"),
    ("执行 `git status --short`，保留 **`foo_bar`**", "执行 git status --short，保留 foo_bar"),
    ("字面格式 `**重点**` 和 `# 标题`", "字面格式 **重点** 和 # 标题"),
    ("```python\n# 标题不是装饰\nif x > 0:\n    print('**原样**')\n```",
     "# 标题不是装饰\nif x > 0:\n    print('**原样**')"),
    ("~~~markdown\n## 源码\n**原样**\n~~~", "## 源码\n**原样**"),
    ("```python\nx = 2**3**4\n    y = 'a'", "x = 2**3**4\n    y = 'a'"),
    ("```text\n第一行\n\n\n第二行\n```", "第一行\n\n\n第二行"),
    ("| 项目 | 值 |\n| :--- | ---: |\n| A | `foo` |\n| B | 1\\|2 |",
     "项目：A；值：foo\n项目：B；值：1|2"),
    ("> 他明确说不用改\n我的意见：保留。", "他明确说不用改\n我的意见：保留。"),
])
def test_display_syntax_becomes_plain_text(raw, expected):
    assert plain_text_reply(raw) == expected


@pytest.mark.parametrize("literal", [
    "3*5*2 = 30，2**3**4，__init__，foo_bar，C#，#1 号选手",
    "https://example.test/__中文__/a*7?x=3&y=4#fragment",
    "    # Markdown 代码资料\n    value = '**原样**'",
    "“**别人原话**”", "> 5 才通过",
    "| a | b |\n不是表格分隔行", "已经是纯文本，无需重写。",
    '{"raw": "**字面值**", "link": "[标签](https://example.test/a)"}',
    '["**字面值**", "## 源码"]',
])
def test_literal_data_is_preserved(literal):
    assert plain_text_reply(literal) == literal


@pytest.mark.parametrize("editor_mode", ["disabled", "unchanged", "failed"])
def test_final_conversion_once_before_native_send_and_history(monkeypatch, editor_mode):
    bridge = configure_native(monkeypatch)
    raw = "## 说明\n**结论**\n```markdown\n## 用户要的源码\n**保持不变**\n```"
    expected = "说明\n结论\n## 用户要的源码\n**保持不变**"
    calls, sent = [], []
    delivery = reply_actions.Delivery("speak", "222", "51", ("222",))
    async def generate(*args, **kwargs):
        calls.append("generate")
        return {"ok": True, "generation_failed": False, "reply": raw, "delivery": delivery}, {}
    async def edit(draft, *args, **kwargs):
        calls.append("editor")
        assert draft == raw
        if editor_mode == "failed":
            raise TimeoutError
        return draft  # KEEP_DRAFT / unchanged still requires display cleanup.
    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge, "DIRECT_REPLY_COMPRESSION_ENABLED", editor_mode != "disabled")
    monkeypatch.setattr(bridge, "generate_direct_agent_reply", generate)
    monkeypatch.setattr(bridge, "compress_direct_reply", edit)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    monkeypatch.setattr(bridge.native_chat, "complete", lambda *a, **k: pytest.fail("no extra model request"))
    event = make_at_event(message_id=51, text="给出 Markdown 源码")
    event["user_id"] = 222
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event,
        "user_text": "给出 Markdown 源码", "trigger": "at",
        "_reply_action_targets": bridge.reply_action_targets_for_event(event, "给出 Markdown 源码")}))
    assert result["replied"] and calls == (["generate"] if editor_mode == "disabled" else ["generate", "editor"])
    assert len(sent) == 1 and [s["type"] for s in sent[0]] == ["reply", "at", "text"]
    assert sent[0][-1]["data"]["text"].lstrip() == expected
    assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == expected


def test_format_policy_reaches_generation_editor_and_legacy_compilers():
    rule = conversation_voice.PLAIN_TEXT_RULE
    assert rule in transcript_prompt.SYSTEM and rule in answer_agent.POLICY and rule in reply_compression.POLICY
    direct = prompt_service.build_direct_prompt_request(**DIRECT_PROMPT_KWARGS)
    proactive = prompt_service.build_proactive_prompt_request(**PROACTIVE_PROMPT_KWARGS)
    for request in (direct, proactive):
        assert rule in request.output_contract
        assert rule in prompt_service.render_prompt(request).text
        envelope = prompt_service.build_social_prompt_envelope(request)
        assert rule in prompt_service.render_social_prompt_envelope(envelope).compatibility_text


def test_needed_long_plain_text_is_not_truncated():
    text = "必要条件与数据。\n" * 1500
    assert plain_text_reply(text) == text.rstrip("\n")


@pytest.mark.parametrize('raw,expected', [
    (r'第一段。\n\n第二段。', '第一段。\n第二段。'),
    (r'先说结论。\n补充一句。', '先说结论。\n补充一句。'),
    (r'First.\n\nSecond.', 'First.\nSecond.'),
    (r'第一段。\r\n\r\n第二段。', '第一段。\n第二段。'),
    ('已有换行。\n' + r'下一段。\n\n最后一段。', '已有换行。\n下一段。\n最后一段。'),
    (r'第一段。\n\n## 第二段', '第一段。\n第二段'),
    (r'格式写作 `\n\n`。\n\n正常正文。', '格式写作 \\n\\n。\n正常正文。'),
    (r'格式写作“\n\n”。\n\n正常正文。', '格式写作“\\n\\n”。\n正常正文。'),
])
def test_escaped_prose_linebreaks_keep_paragraph_boundaries(raw, expected):
    assert plain_text_reply(raw) == expected


@pytest.mark.parametrize('literal', [
    r'字符串中的\n表示换行。',
    r'把\n当作普通字符显示。',
    r'前一个 \n 换行，双反斜线会原样输出。',
    r'这个 \r\n 也是字面符号。',
    r'它写作 \n。',
    r"print的默认值是 end='\n'。",
    r'目录 C:\new\notes，公式 \nabla 与 \neq 保持原样。',
    r'字面的双重反斜线：\\n\\n',
    r'不要解码 \t、\u4e2d、\x41 或 \"引号\"。',
    r'数据 {"text":"a\n\nb"} 保留字符串原文。',
    r'字符写作 "\n\n"。',
    r'{"text":"第一段\n\n第二段"}',
    r'["第一段\n\n第二段"]',
    '    print("a\\n\\nb")',
    '“原话\\n\\n内容”',
])
def test_linebreak_fix_never_decodes_literal_examples(literal):
    assert plain_text_reply(literal) == literal


def test_fenced_code_retains_literal_escape_but_following_prose_is_fixed():
    text = '```python\nprint("a\\n\\nb")\n```\n' + r'结论。\n\n补充。'
    assert plain_text_reply(text) == 'print("a\\n\\nb")\n结论。\n补充。'
