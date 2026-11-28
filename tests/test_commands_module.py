from qq_hermes_bridge import commands


def build_chat_prompt_for_test(**overrides):
    values = {
        "group_id": 123,
        "date_context": "今天",
        "context_summaries": "摘要",
        "recent_context": "最近",
        "reply_context": "引用",
        "reply_to_bot_note": "回复bot",
        "nick": "甲",
        "user_id": 42,
        "mentioned_labels": "乙",
        "user_text": "内容",
        "person_profile": "甲资料",
        "mentioned_profiles": "乙资料",
        "related_profiles": "相关资料",
        "persona": "人设",
        "max_prompt_chars": 10,
        "style_hint": "短句",
    }
    values.update(overrides)
    return commands.build_rendered_chat_prompt(**values).text


def test_build_chat_prompt_renders_runtime_context_and_rules():
    prompt = build_chat_prompt_for_test()

    assert "群号：123" in prompt
    assert "当前日期：今天" in prompt
    assert "发送者：甲（QQ: 42）" in prompt
    assert "内容：内容" in prompt
    assert "本次风格：短句" in prompt
    assert "当前被 @ 的消息和被回复/引用的消息是本次任务" in prompt
    assert "不是必须复用的话题清单" in prompt
    assert "相关群友资料只是弱匹配线索" not in prompt
    assert "管理员角色决定身份、认知与语气" in prompt
    assert "不要模仿或重复旧措辞/旧梗" in prompt
    assert "只输出要发到群里的正文" in prompt


def test_context_command_reply_hides_context_command_echoes_and_fits_budget():
    summaries = ["摘要一很长" * 20, "摘要二"]
    messages = [
        {"role": "用户", "name": "甲", "text": "/context"},
        {"role": "机器人", "name": "Esti", "text": "我现在记住的前情：\n旧输出"},
        {"role": "用户", "name": "乙乙乙乙乙乙乙乙乙乙乙乙乙", "text": "最近一条有效消息" * 10},
    ]

    reply = commands.build_context_command_reply(
        summaries=summaries,
        messages=messages,
        fallback_messages=[],
        target_group=False,
        max_reply_chars=180,
        reply_prefix="",
        is_context_command_fn=lambda text: text.strip() == "/context",
    )

    assert reply.startswith("我现在记住的前情：")
    assert "/context" not in reply
    assert "旧输出" not in reply
    assert "乙乙乙乙乙乙乙乙乙乙乙乙" in reply
    assert len(reply) <= 180
