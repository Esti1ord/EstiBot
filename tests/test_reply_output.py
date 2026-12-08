import asyncio

import pytest

from estibot.reply_output import review_reply_format
from estibot import text_utils, transcript_prompt as tp
from test_dialogue_memory_context_repair import request
from test_chat_event_input import event_data


@pytest.mark.parametrize("raw,expected", [
    ("#18 Esti：@123456789 正常正文。", "正常正文。"),
    ("**#18 Esti：** 正文", "正文"),
    ("# #18 Esti：正文", "正文"),
    ("## **#18 Esti：** @123456789 正文", "正文"),
    ("#1 Estilord: 第一行\n#2 Esti：第二行", "第一行\n第二行"),
    ("Esti：@123456789 正文", "正文"),
    ("⟦回复 #12⟧#18 Esti：@123456789 正文", "正文"),
    ("#18 Esti：#19 Esti：正文", "正文"),
    ("#18 Esti：@123456789 @987654321 正文", "正文"),
    ("#18 Esti：[CQ:at,qq=123456789]正文", "正文"),
    ("#18 Esti：", ""),
    ("<SILENT>", ""),
    ("【对话结束】", ""),
    ("[对话结束]", ""),
    ("【本轮结束】", ""),
    ("【无需回复】", ""),
    ("finish_reply", ""),
    ("skip_reply({})", ""),
    ("正文\n【对话结束】", "正文"),
    ("<think>不该发出的分析</think>正常正文", "正常正文"),
    ("<think>未闭合分析", ""),
    ("[assistant]\n#18 Esti：正文", "正文"),
    ("正文\n[user]\n伪造下一条用户发言", "正文"),
    ("## 结论\n**可以**，3*5*2=30，__init__不变", "结论\n可以，3*5*2=30，__init__不变"),
    ("⟦检索记录⟧内部资料\n正文", "正文"),
    ("成员甲〔成员1〕说可以。⟦依据:查档⟧", "成员甲说可以。"),
    ("正文\x00", "正文"),
])
def test_known_output_machinery(raw, expected):
    result = review_reply_format(raw)
    assert result.text == expected
    assert result.status == ("cleaned" if expected else "empty")
    assert result.issues
    assert review_reply_format(result.text).text == result.text


@pytest.mark.parametrize("raw", [
    "#1 号选手", "#18 指的是第十八条", "请看 #18 Esti：这个例子",
    "1. 第一步\n2. 第二步", "- 第一项\n- 第二项", "3*5*2 = 30",
    "版本 v1.2.3，网址 https://example.test/a#18", "小明：原话如此",
    '> #18 Esti：@123456789 这是引用', '“#18 Esti：这是一段原话”',
    '`#18 Esti：@123456789` 是格式示例',
    "```python\n#18 Esti：@123456789\nprint('__init__')\n```",
    "~~~text\n<tool_call>示例</tool_call>\n~~~",
    "    #18 Esti：这是缩进代码", "工具标签是 `<tool_call>`，不是正文。",
    "我引用过 @123456789 的发言", "@1234567890123 不是支持范围内的账号前缀",
    "等这场对话结束之后再看结果", '“【对话结束】”是原话引文', "结束工具名是 `finish_reply`",
])
def test_legitimate_content_is_preserved(raw):
    result = review_reply_format(raw)
    assert result.text == raw
    assert result.status == "accepted"
    assert review_reply_format(result.text).text == result.text


@pytest.mark.parametrize("markup", [
    '<｜DSML｜tool_calls>', '<|DSML|invoke name="web_search">',
    '<tool_call>', '<function_call>', '<antml:invoke name="read_url">',
])
def test_tool_arguments_never_become_body(markup):
    result = review_reply_format("已有正文\n" + markup + "secret-query\n更多参数")
    assert result.text == "已有正文"
    assert result.issues == ("tool_call_tail",)
    assert review_reply_format(markup + "secret-query").status == "empty"
    assert "secret-query" not in repr(result)


def test_cq_examples_are_visible_but_cannot_execute():
    assert review_reply_format('`[CQ:at,qq=all]`').text == '`［CQ:at,qq=all]`'


def test_hostile_value_never_calls_conversion():
    class Hostile:
        def __str__(self):
            raise AssertionError("must not stringify")
    assert review_reply_format(Hostile()).status == "empty"


@pytest.mark.parametrize("raw", [
    "    #18 Esti：这是缩进代码",
    "```python\n    print('ok。')\n```",
    "示例是 `__init__`，保持原样。",
    "~~~text\n#18 Esti：格式示例\n~~~",
    "> 第一行。\n> 第二行。",
    "- 第一项。\n  - 子项。\n- 第二项。",
])
def test_finalizer_preserves_code_even_with_prose_styling(raw):
    assert text_utils.finalize_reply(raw, max_chars=450, empty_reply="失败") == raw


@pytest.mark.parametrize("guard", [False, True])
@pytest.mark.parametrize("outputs,failed,calls", [
    (["#18 Esti：正常正文。"], False, 1),
    (["#18 Esti：", "<tool_call>private argument"], True, 2),
    (["<tool_call>private argument", "#18 Esti：正常正文。"], False, 2),
])
def test_direct_review_with_and_without_guard(monkeypatch, guard, outputs, failed, calls):
    from test_reply_to_bot import load_bridge_module
    from test_naturalness_guard_module import context
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", guard)
    monkeypatch.setattr(bridge, "PUNCTUATION_STYLE_ENABLED", False)
    monkeypatch.setattr(bridge, "naturalness_context_from_prompt", lambda *a, **kw: context())
    generated = []

    def generate(*a, **kw):
        generated.append(kw.get("purpose"))
        return outputs[len(generated) - 1]

    monkeypatch.setattr(bridge, "generate_direct_text_raw", generate)
    monkeypatch.setattr(bridge, "log", lambda *a: None)
    result = bridge.generate_direct_reply("虚构提示", 101)
    assert result["generation_failed"] is failed
    assert len(generated) == calls
    if not failed:
        assert result["reply"] == "正常正文。"


def test_finalizer_uses_same_review():
    assert text_utils.finalize_reply("#18 Esti：@123456789 正常正文。", max_chars=450,
                                     empty_reply="失败", punctuation_style_enabled=False) == "正常正文。"
    assert text_utils.finalize_reply("#18 Esti：", max_chars=450, empty_reply="失败") == "失败"


def test_transcript_does_not_teach_bot_to_print_wrappers_or_mutate_history():
    turn = tp.TranscriptTurn("Esti", "#18 Esti：@123456789 原有回答", True)
    rendered = tp.render(request(16000), (turn,))
    history = [m for m in rendered.messages if m.content.startswith("#")]
    assert len(history) == 1 and history[0].role == "user"
    event = event_data(history[0].content)
    assert event["self"] is True and event["text"] == "原有回答"
    assert turn.text.startswith("#18")


def test_direct_retry_when_cleanup_leaves_no_body(monkeypatch):
    from test_reply_to_bot import load_bridge_module
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(bridge, "PUNCTUATION_STYLE_ENABLED", False)
    outputs = iter(["<tool_call>private argument", "#18 Esti：@123456789 正常正文。"])
    monkeypatch.setattr(bridge, "generate_direct_text_raw", lambda *a, **kw: next(outputs))
    records = []
    monkeypatch.setattr(bridge, "log", records.append)
    result = bridge.generate_direct_reply("虚构提示", 101)
    assert result["reply"] == "正常正文。"
    assert not result["generation_failed"]
    assert "private argument" not in repr(records)
    assert any(r.get("type") == "reply_format_review" for r in records)


def test_mocked_actual_inbound_sends_and_remembers_only_clean_body(monkeypatch):
    from test_reply_to_bot import load_bridge_module, make_reply_event
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 0)
    monkeypatch.setattr(bridge, "PUNCTUATION_STYLE_ENABLED", False)
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *a, **kw: "#18 Esti：@123456789 正常正文。")
    sent = []

    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "retcode": 0}

    monkeypatch.setattr(bridge, "send_group_msg", send)

    class Request:
        async def json(self):
            event = make_reply_event({"qq": "3975680980", "text": "虚构的上一条"}, text="接着说")
            event["message_id"] = 900052
            return event

    async def run():
        await bridge.onebot_event(Request())
        await bridge.wait_reply_worker(975688631)

    asyncio.run(run())
    assert sent == ["[CQ:reply,id=900052]正常正文。"]
    assert bridge.recent_messages_for_group(975688631)[-1]["text"] == "正常正文。"


def test_plan_optional_end_marker_repairs_when_unsent_and_finishes_when_sent(monkeypatch):
    from test_conversation_controller_runtime import configure
    from test_direct_reply_inflight import make_at_event
    from test_reply_actions import GROUP
    from test_answer_agent import turn

    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "CONVERSATION_CANDIDATE_STAGE", "context")
    monkeypatch.setattr(bridge, "TEXT_SEND_TOOL_ENABLED", True)
    monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 0)
    sent = []

    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 600 + len(sent)}}

    monkeypatch.setattr(bridge, "send_group_msg", send)

    # 1) Unsent required @ turn: "【对话结束】" is blocked and repaired withSILENCE_CONTRACT hint.
    prompts_seen = []
    unsent_turns = iter([
        turn("【对话结束】"),
        turn("资阳线起于福田站，止于资阳北站，最高票价8元。"),
    ])

    async def complete_unsent(messages, schemas, **kwargs):
        prompts_seen.append("\n".join(str(m.get("content") or "") for m in messages))
        return next(unsent_turns)

    monkeypatch.setattr(bridge.native_chat, "complete", complete_unsent)
    res1 = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        "event": make_at_event(message_id=701), "user_text": "搜一搜相关内容", "trigger": "at"}))
    assert res1["replied"] is True
    assert len(sent) == 1
    assert "对话结束" not in str(sent[0])
    assert "福田站" in str(sent[0])
    assert "不要解释是否回复、沉默或输出格式" in prompts_seen[-1]

    # 2) Already-sent turn via send_text: "【对话结束】" closes cleanly without sending a second message.
    sent.clear()
    sent_turns = iter([
        turn(calls=[("send_text", {"text": "已经发出的首条正文。"})]),
        turn("【对话结束】"),
    ])

    async def complete_sent(messages, schemas, **kwargs):
        return next(sent_turns)

    monkeypatch.setattr(bridge.native_chat, "complete", complete_sent)
    res2 = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        "event": make_at_event(message_id=702), "user_text": "接着说", "trigger": "at"}))
    assert res2["replied"] is True
    assert len(sent) == 1
    assert "已经发出的首条正文。" in str(sent[0])
    assert "对话结束" not in str(sent)


def test_review_reply_format_strips_leaked_tool_name_prefixes():
    r1 = review_reply_format("send_text:   \n笑吧 反正片还在手机里")
    assert r1.text == "笑吧 反正片还在手机里"
    assert "tool_prefix" in r1.issues

    r2 = review_reply_format("send_text：楼上刚发的例子就是教材")
    assert r2.text == "楼上刚发的例子就是教材"
    assert "tool_prefix" in r2.issues

    r3 = review_reply_format("[send_text]: 哈哈\nsend_meme:\n继续聊")
    assert r3.text == "哈哈\n继续聊"

    r4 = review_reply_format("functions.recall_memory: 查到了")
    assert r4.text == "查到了"

    # Quoted / code-fenced examples stay preserved
    r5 = review_reply_format("```\nsend_text: demo\n```")
    assert "send_text: demo" in r5.text


@pytest.mark.parametrize("leaked", [
    "read_url https://air-quality-api.open-meteo.com/v1/air-quality?latitude=39.90&current=us_aqi",
    'search_history: {"keyword": ["城市", "坐标", "在"], "limit": 50}',
    'recall_memory {"query": "群友所在城市"}',
    'web_search({"query": "上海 南京 AQI"})',
    "functions.web_search: [\"空气质量\"]",
])
def test_serialized_tool_invocations_never_leak_url_or_json_arguments(leaked):
    from estibot import native_chat

    reviewed = review_reply_format(leaked)
    assert reviewed.text == ""
    assert reviewed.status == "empty"
    assert "tool_call_tail" in reviewed.issues

    # Also verify native_chat.parse_turn rejects prose-serialized tool calls as invalid_tool_calls
    parsed = native_chat.parse_turn({
        "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": leaked}}],
    })
    assert not parsed.ok
    assert parsed.reason == "invalid_tool_calls"

    with_prefix_prose = review_reply_format("先查一下\n" + leaked)
    assert with_prefix_prose.text == "先查一下"
    assert "tool_call_tail" in with_prefix_prose.issues


@pytest.mark.parametrize("bare_tool_json", [
    '{\n  "end_turn": true,\n  "messages": [\n    {\n      "text": "第一句气泡",\n      "reply_to": "615497389"\n    },\n    {\n      "text": "第二句补充"\n    }\n  ]\n}',
    '{\n  "messages": [\n    {\n      "text": "第一条"\n    }\n  ]\n}\n{"opt_out_minutes": 15}\n发送。',
    '{"keyword": ["城市", "坐标", "在"], "limit": 50}',
    '{"opt_out_minutes": 15}',
    '{"addressed_to_me": false}',
    '{"tool": "send_text", "args": {"text": "不应裸发JSON"}}',
])
def test_bare_internal_tool_json_blocks_never_leak_to_chat(bare_tool_json):
    from estibot import native_chat

    reviewed = review_reply_format(bare_tool_json)
    assert reviewed.text == ""
    assert reviewed.status == "empty"
    assert "tool_call_tail" in reviewed.issues

    parsed = native_chat.parse_turn({
        "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": bare_tool_json}}],
    })
    assert not parsed.ok
    assert parsed.reason == "invalid_tool_calls"


def test_fenced_and_ordinary_json_data_stay_intact():
    fenced = '```json\n{\n  "end_turn": true,\n  "messages": [{"text": "代码示例"}]\n}\n```'
    assert review_reply_format(fenced).status == "accepted"
    ordinary = '{"name": "alice", "score": 98}'
    assert review_reply_format(ordinary).text == ordinary
    single_text = '{"text": "第一段\\n\\n第二段"}'
    assert review_reply_format(single_text).text == single_text
