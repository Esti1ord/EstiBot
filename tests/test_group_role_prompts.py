"""Administrator role reaches every compiler/editor without runtime classifiers."""
import asyncio
import json
from dataclasses import replace

import pytest

from qq_hermes_bridge import group_files, persona_prompt as pp, prompt_service as ps
from qq_hermes_bridge import transcript_prompt as tp, reply_compression as rc, conversation_voice as cv
from test_dialogue_memory_context_repair import request
from test_reply_compression import bridge_for_test, config, turn
from test_direct_reply_inflight import make_at_event


BASE = "默认性格随和，默认称呼测试伙伴；使用纯文本，按真实账号判断人物。"
ROLE = "身份：虚构图书馆学徒。性格：谨慎少言。认知：未接触计算机，会请教。\n"
COMMON = "# 通用回复规则\n按真实记录回应，使用纯文本。"
DEFAULT_CHARACTER = "默认角色为测试喜剧演员；示例：荒诞的玩笑和反击。"
LAYERED_BASE = COMMON + "\n\n" + pp.DEFAULT_ROLE_HEADER + "\n" + DEFAULT_CHARACTER
SHORT_ROLE = pp.GROUP_ROLE_HEADER + "\n" + ROLE + "日常以一句话或两句话为主，必要的详细解答可以展开。"


@pytest.mark.parametrize("role", ["", pp.EMPTY_GROUP, "本群少用流行语。", "# 群聊偏好\n日常简短。"])
def test_missing_or_style_only_role_keeps_default_character(role):
    parts = pp.split(pp.bundle(LAYERED_BASE, role))
    assert parts.base == LAYERED_BASE
    assert DEFAULT_CHARACTER in parts.base
    assert parts.role == ("" if role == pp.EMPTY_GROUP else role)


def test_explicit_role_heading_is_configuration_not_identity_keyword_guessing():
    assert pp.effective_base(LAYERED_BASE, SHORT_ROLE) == COMMON
    assert pp.effective_base(BASE, SHORT_ROLE) == BASE  # old files remain compatible
    assert pp.effective_base(LAYERED_BASE, "身份：另一个人。") == LAYERED_BASE
    assert pp.effective_base(pp.DEFAULT_ROLE_HEADER + "\n默认人物", SHORT_ROLE) == pp.DEFAULT_COMMON
    assert pp.normalize("旧格式未分层的人设") == "旧格式未分层的人设"


@pytest.mark.parametrize("compiler", ["transcript_v1", "social_v2", "envelope", "legacy"])
@pytest.mark.parametrize("prebundled", [False, True])
def test_full_character_excludes_default_examples_for_generation_and_editor(compiler, prebundled):
    # Compatibility callers may construct the old markers themselves. Every
    # renderer must normalize those as well as the file loader's composition.
    text = (f"{pp.BASE_MARKER}\n{LAYERED_BASE}\n\n{pp.GROUP_MARKER}\n{SHORT_ROLE}"
            if prebundled else pp.bundle(LAYERED_BASE, SHORT_ROLE))
    req = configured_request()
    req = replace(req, sections=tuple(replace(s, body=text) if s.key == "persona"
                                     else s for s in req.sections))
    result = render(compiler, req)
    body = getattr(result, "compatibility_text", getattr(result, "text", ""))
    assert COMMON in body and SHORT_ROLE in body
    assert DEFAULT_CHARACTER not in body and pp.DEFAULT_ROLE_HEADER not in body
    voice = tp.voice_for_editor(req, result)
    assert voice.persona == COMMON and voice.group_preferences == SHORT_ROLE
    other = pp.split(pp.bundle(LAYERED_BASE, "另一群只调整称呼。"))
    assert other.base == LAYERED_BASE and "一句话或两句话" not in other.role


@pytest.mark.parametrize("detailed", [False, True])
def test_same_editor_uses_local_brevity_without_clipping_required_detail(detailed):
    calls = []
    draft = ("第一步准备材料。第二步核实条件。第三步执行。第四步检查结果。"
             if detailed else "我明白了。多余的背景。顺手的建议。最后的总结。")
    edited = draft if detailed else "我明白了。"
    async def complete(messages, tools, **kwargs):
        calls.append(messages)
        payload = json.loads(messages[-1]["content"])
        assert payload["voice"] == {"persona": COMMON, "group_preferences": SHORT_ROLE}
        assert DEFAULT_CHARACTER not in str(messages)
        assert messages[0]["content"] == rc.CUSTOM_POLICY
        assert "明确要求的详细内容" in messages[0]["content"]
        assert not tools and not kwargs["allow_tools"]
        return turn(edited)
    result = asyncio.run(rc.compress("请完整说明步骤" if detailed else "知道了吗？", draft,
        config=config(), accept=bool, voice=cv.VoiceContext(COMMON, SHORT_ROLE),
        complete=complete))
    assert len(calls) == 1 and result.text == edited
    assert result.outcome == ("unchanged" if detailed else "edited")


def configured_request(budget=9000, role=ROLE):
    req = request(budget)
    return replace(req, sections=tuple(replace(s, body=pp.bundle(BASE, role))
                   if s.key == "persona" else s for s in req.sections))


def render(compiler, req):
    if compiler == "transcript_v1":
        return tp.render(req, tuple(tp.TranscriptTurn("测试成员", "旧背景" * 700) for _ in range(12)))
    if compiler == "social_v2":
        return ps.build_rendered_social_prompt(req)
    if compiler == "envelope":
        return ps.render_prompt_envelope(ps.build_prompt_envelope(req))
    return ps.render_prompt(req)


@pytest.mark.parametrize("compiler", ["transcript_v1", "social_v2", "envelope", "legacy"])
def test_full_admin_role_is_required_and_editor_receives_same_content(compiler):
    role = ROLE + "示例仅教角色理解：" + "文学知识。" * 260 + "\n末尾认知设定：不自称工程师。"
    req = configured_request(role=role)
    result = render(compiler, req)
    body = getattr(result, "compatibility_text", getattr(result, "text", ""))
    assert role in body and BASE in body and pp.MERGE_POLICY in body
    assert len(body) <= req.total_budget_chars
    if hasattr(result, "messages"):
        assert role in result.messages[0].content
        assert sum(m.role == "system" for m in result.messages) == 1
        assert all(role not in m.content for m in result.messages[1:])
    voice = tp.voice_for_editor(req, result)
    assert voice.persona == BASE and voice.group_preferences == role
    assert role not in repr(voice)


@pytest.mark.parametrize("compiler", ["transcript_v1", "social_v2", "envelope", "legacy"])
def test_oversize_required_configuration_is_not_silently_dropped_or_sent(compiler):
    with pytest.raises(ValueError, match="^administrator_persona_exceeds_prompt_budget$"):
        render(compiler, configured_request(budget=500, role=ROLE * 100))


def test_group_role_loading_keeps_tool_attitudes_and_group_isolation(tmp_path):
    for gid, text in [(101, ROLE + "遇到陌生知识愿意联网搜索。"), (202, "另一群的虚构航海家。")]:
        root = tmp_path / str(gid)
        root.mkdir()
        (root / "persona.md").write_text(text)
    def bundle(gid):
        return group_files.persona_bundle_for_prompt(gid, base_persona_for_prompt_fn=lambda: BASE,
            group_prompt_for_prompt_fn=lambda n: group_files.group_prompt_for_prompt(n,
                persona_file_for_prompt_fn=lambda n: tmp_path / str(n) / "persona.md",
                load_text_file_fn=group_files.load_text_file))
    first = group_files.normal_chat_persona_bundle_for_prompt(101, persona_bundle_for_prompt_fn=bundle)
    assert "愿意联网搜索" in first and "航海家" not in first
    assert "航海家" in bundle(202) and "学徒" not in bundle(202)
    missing = pp.split(bundle(303))
    assert missing.base == BASE and missing.role == "" and missing.bundled


@pytest.mark.parametrize("compiler", ["transcript_v1", "social_v2", "envelope", "legacy"])
@pytest.mark.parametrize("guard_enabled", [False, True])
def test_runtime_preserves_role_snapshot_for_existing_single_editor_call(monkeypatch, compiler, guard_enabled):
    bridge = bridge_for_test(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", compiler)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", guard_enabled)
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt", lambda gid: pp.bundle(LAYERED_BASE, SHORT_ROLE))
    monkeypatch.setattr(bridge, "recent_messages_for_group", lambda gid: [])
    event = {"group_id": 101, "message_type": "group", "user_id": 22, "self_id": 999,
             "message_id": 17, "sender": {"nickname": "测试成员"},
             "message": [{"type": "text", "data": {"text": "电脑报错怎么看？"}}]}
    prompt = bridge.build_prompt(event, "电脑报错怎么看？")
    assert prompt.voice_context.group_preferences == SHORT_ROLE
    assert prompt.voice_context.persona == COMMON and DEFAULT_CHARACTER not in str(prompt)
    # A file/config change during generation must not change the editor's role.
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt", lambda gid: pp.bundle(BASE, "替换角色"))
    calls = []
    async def complete(messages, tools, **kwargs):
        calls.append(messages)
        payload = json.loads(messages[-1]["content"])
        assert payload["voice"] == prompt.voice_context.as_data()
        assert "替换角色" not in str(payload) and SHORT_ROLE == payload["voice"]["group_preferences"]
        assert messages[0]["content"] == rc.CUSTOM_POLICY
        assert not tools and not kwargs["allow_tools"]
        return turn(rc.KEEP_DRAFT)
    draft = "这个词我还没接触过，你能先讲讲它是什么意思吗？"
    result = asyncio.run(rc.compress("电脑报错怎么看？", draft, config=config(),
        accept=bool, voice=prompt.voice_context, complete=complete))
    assert len(calls) == 1 and result.text == draft
    assert result.outcome == "unchanged"


@pytest.mark.parametrize("body", ["", "电脑报错怎么看？"])
@pytest.mark.parametrize("compiler", ["transcript_v1", "social_v2", "envelope", "legacy"])
def test_native_generation_and_send_keep_character_without_extra_model_rounds(monkeypatch, body, compiler):
    bridge = bridge_for_test(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", compiler)
    monkeypatch.setattr(bridge, "MODEL_FALLBACK_ENABLED", False)
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt", lambda gid: pp.bundle(LAYERED_BASE, SHORT_ROLE))
    monkeypatch.setattr(bridge, "recent_messages_for_group", lambda gid: [])
    calls, sent = [], []
    draft = "我在。这些术语还没学过，你能讲讲吗？" if body else "我在，你找我？"
    async def complete(messages, tools, **kwargs):
        calls.append(messages)
        if len(calls) == 1:
            assert SHORT_ROLE in messages[0]["content"] and pp.MERGE_POLICY in messages[0]["content"]
            assert DEFAULT_CHARACTER not in str(messages)
            assert cv.CUSTOM_RULES in messages[0]["content"]
            assert cv.REPLY_SCOPE_RULE in messages[0]["content"]
            assert sum(m["role"] == "system" for m in messages) == 1
            return turn(draft, editor=False)
        assert len(calls) == 2 and not tools
        assert messages[0]["content"].startswith(rc.CUSTOM_POLICY)
        assert json.loads(messages[-1]["content"])["voice"] == {"persona": COMMON, "group_preferences": SHORT_ROLE}
        return turn(rc.KEEP_DRAFT)
    async def send(gid, message):
        assert gid == 101
        sent.append(message)
        return {"status": "ok", "retcode": 0}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    event = make_at_event(text=body, group_id=101, user_id=22, self_id=999, message_id=21)
    result = asyncio.run(bridge.process_direct_reply_intent(101,
        {"event": event, "user_text": body, "trigger": "at"}))
    assert result["replied"] and len(calls) == 2 and len(sent) == 1
    assert sent[0].endswith(draft)
