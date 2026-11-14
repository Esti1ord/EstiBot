import asyncio
import importlib.util
from pathlib import Path

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_event(text="今天新闻是真的吗", group_id=975688631, user_id=111, self_id=3975680980):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": self_id,
        "sender": {"nickname": "群友"},
        "message": [{"type": "text", "data": {"text": text}}],
    }


def test_persona_is_split_into_base_and_group_prompt(tmp_path):
    bridge = load_bridge_module()
    bridge.BASE_PERSONA_FILE = tmp_path / "base_persona.md"
    bridge.GROUP_CONFIG_DIR = tmp_path / "groups"
    group_dir = bridge.GROUP_CONFIG_DIR / "975688631"
    group_dir.mkdir(parents=True)
    bridge.BASE_PERSONA_FILE.write_text("基础人设：像朋友。", encoding="utf-8")
    (group_dir / "persona.md").write_text("本群提示：足球群。", encoding="utf-8")

    combined = bridge.persona_bundle_for_prompt(975688631)

    assert "基础人设：像朋友。" in combined
    assert "本群提示：足球群。" in combined
    assert combined.index("基础人设") < combined.index("本群提示")


def test_build_prompt_labels_base_and_group_persona(tmp_path):
    bridge = load_bridge_module()
    bridge.BASE_PERSONA_FILE = tmp_path / "base_persona.md"
    bridge.GROUP_CONFIG_DIR = tmp_path / "groups"
    group_dir = bridge.GROUP_CONFIG_DIR / "975688631"
    group_dir.mkdir(parents=True)
    bridge.BASE_PERSONA_FILE.write_text("基础人设：Esti。", encoding="utf-8")
    (group_dir / "persona.md").write_text("本群提示：技术群。", encoding="utf-8")

    prompt = bridge.build_prompt(make_event(text="怎么看这个"), "怎么看这个")

    assert "基础人设" in prompt
    assert "基础人设：Esti。" in prompt
    assert "本群提示：技术群。" in prompt
    assert prompt.count("基础人设：Esti。") == 1


def test_group_knowledge_is_not_in_normal_prompts(tmp_path):
    bridge = load_bridge_module()
    bridge.GROUP_CONFIG_DIR = tmp_path / "groups"
    group_dir = bridge.GROUP_CONFIG_DIR / "1079839771"
    group_dir.mkdir(parents=True)
    (group_dir / "knowledge.md").write_text("## 热门足球社区\n- 虎扑足球：https://bbs.hupu.com/soccer", encoding="utf-8")

    direct_prompt = bridge.build_prompt(make_event(text="虎扑怎么看", group_id=1079839771), "虎扑怎么看")
    proactive_prompt = bridge.build_proactive_prompt(make_event(text="聊足球", group_id=1079839771), ["topic:足球"])

    assert "虎扑足球" not in direct_prompt
    assert "虎扑足球" not in proactive_prompt


def test_missing_group_knowledge_uses_safe_fallback(tmp_path):
    bridge = load_bridge_module()
    bridge.GROUP_CONFIG_DIR = tmp_path / "groups"

    prompt = bridge.build_prompt(make_event(text="这个消息是真的吗"), "这个消息是真的吗")

    assert "本群没有配置知识库" not in prompt
    assert "涉及事实请优先依靠联网搜索" not in prompt


def test_reply_prompts_require_low_bot_feeling_without_fake_human_claims():
    bridge = load_bridge_module()

    prompts = [
        bridge.build_prompt(make_event(text="你怎么看"), "你怎么看"),
        bridge.build_proactive_prompt(make_event(text="Esti 评价一下"), ["name:Esti"]),
    ]

    for prompt in prompts:
        assert "基础规则与群角色的关系" in prompt
        assert "自然" in prompt
        assert "不冒充真人经历" in prompt
        assert "标点风格强约束" not in prompt
        assert "少用句号和逗号" not in prompt
        assert "不要使用句号和引号" not in prompt


def test_finalize_reply_preserves_punctuation_by_default():
    bridge = load_bridge_module()

    assert bridge.PUNCTUATION_STYLE_ENABLED is False
    assert bridge.finalize_reply('"这个确实可以，不过别急。"') == '"这个确实可以，不过别急。"'
    assert bridge.finalize_reply("来源：https://code.claude.com/docs/en/fast-mode。") == "来源：https://code.claude.com/docs/en/fast-mode。"


def test_finalize_reply_applies_punctuation_style_when_enabled():
    bridge = load_bridge_module()
    bridge.PUNCTUATION_STYLE_ENABLED = True

    assert bridge.finalize_reply('"这个确实可以，不过别急。"') == "这个确实可以 不过别急"
    assert bridge.finalize_reply("A、B、C。") == "A B C"


def test_current_date_context_is_injected_into_reply_prompts():
    bridge = load_bridge_module()

    direct_prompt = bridge.build_prompt(make_event(text="昨晚欧冠谁赢了"), "昨晚欧冠谁赢了")
    proactive_prompt = bridge.build_proactive_prompt(make_event(text="昨晚欧冠谁赢了"), ["topic:足球"])

    for text in [direct_prompt, proactive_prompt]:
        assert "当前时间" in text
        assert "今天=" in text
        assert "昨天=" in text
        assert "联网搜索结果" not in text
        assert "不要用去年" not in text


def test_normal_reply_prompts_do_not_inject_search_context():
    bridge = load_bridge_module()

    prompt = bridge.build_prompt(make_event(text="这条最新比赛延期消息是真的吗"), "这条最新比赛延期消息是真的吗")

    assert "联网搜索结果" not in prompt
    assert "官方确认比赛延期" not in prompt



def test_proactive_prompt_does_not_inject_search_context():
    bridge = load_bridge_module()

    prompt = bridge.build_proactive_prompt(make_event(text="这个最新转会瓜好像很真"), ["topic:足球"])

    assert "联网搜索结果" not in prompt
    assert "转会还未官宣" not in prompt


def test_direct_and_proactive_prompts_use_bridge_owned_search_sections():
    bridge = load_bridge_module()

    direct_prompt = bridge.build_prompt(make_event(text="这条最新比赛延期消息是真的吗"), "这条最新比赛延期消息是真的吗")
    proactive_prompt = bridge.build_proactive_prompt(make_event(text="这个最新转会瓜好像很真"), ["topic:足球"])

    assert "\n外部证据\n" not in direct_prompt
    assert "\n外部证据\n" not in proactive_prompt
    assert "skill/工具" not in direct_prompt
    assert "skill/工具" not in proactive_prompt
    assert "触发信号" not in proactive_prompt

    for prompt in [direct_prompt, proactive_prompt]:
        assert "联网搜索结果" not in prompt
        assert "官方确认比赛延期" not in prompt
        assert "转会还未官宣" not in prompt


def test_jrrp_tool_sends_deterministic_once_per_day_without_extra_llm(monkeypatch, tmp_path):
    bridge = load_bridge_module()
    bridge.JRRP_STATE_FILE = tmp_path / "jrrp_state.json"
    bridge.JRRP_RESULTS_FILE = tmp_path / "jrrp_results.json"
    bridge.JRRP_RESULTS_FILE.write_text("""
{
  "levels": [
    {
      "name": "测试吉",
      "min": 0,
      "max": 100,
      "faces": ["(・ω・)ノ"],
      "comments": ["测试评语：稳定覆盖全部分数。"],
      "fortunes": ["测试签：稳中求进。"]
    }
  ]
}
""".strip(), encoding="utf-8")
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge._last_reply_at = 0.0
    sent = []
    model_calls = []

    monkeypatch.setattr(bridge, "generate_text", lambda *args, **kwargs: model_calls.append(args) or "不该调用")
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: model_calls.append(args) or "不该调用")

    class FixedDateTime(bridge.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 6, 2, 21, 5, 25, tzinfo=tz)

    monkeypatch.setattr(bridge, "datetime", FixedDateTime)

    async def fake_send(group_id, message):
        sent.append((group_id, "".join(s["data"]["text"] for s in message if s["type"] == "text")))
        return {"status": "ok", "data": {"message_id": 91 + len(sent)}}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        def __init__(self, text):
            self.text = text
        async def json(self):
            event = make_event(text=self.text, user_id=44866989)
            event["sender"] = {"nickname": "曲"}
            event["message_id"] = self.text + "-" + str(id(self))
            return event

    from test_action_tools import execute_tool_for_event
    async def invoke():
        return await execute_tool_for_event(bridge, await FakeRequest("jrrp").json(), 'jrrp')
    first = asyncio.run(invoke())
    second = asyncio.run(invoke())

    assert first["status"] == second["status"] == "sent"
    assert sent[0][1].startswith("【今日人品签】\n")
    assert "/100" in sent[0][1]
    assert "【签诗】" in sent[0][1]
    assert "【宜】" in sent[0][1]
    assert "种子" not in sent[0][1]
    assert "2026060221052544866989" not in sent[0][1]
    assert sent[1][1] == "今朝签已定，翌日卦重求"
    assert model_calls == []


def test_direct_only_knobs_do_not_affect_jrrp_tool(monkeypatch, tmp_path):
    bridge = load_bridge_module()
    bridge.JRRP_STATE_FILE = tmp_path / "jrrp_state.json"
    bridge.JRRP_RESULTS_FILE = tmp_path / "jrrp_results.json"
    bridge.JRRP_RESULTS_FILE.write_text("""
{
  "levels": [
    {"name": "天选之人", "min": 100, "max": 100, "faces": ["✧*｡٩(ˊᗜˋ*)و✧*｡"], "comments": ["今日运势突破上限，随机数都在偏爱你。"]},
    {"name": "小吉", "min": 60, "max": 74, "faces": ["(・ω・)ノ"], "comments": ["小有好运，适合做点轻松的事。"]}
  ]
}
""".strip(), encoding="utf-8")
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge._last_reply_at = 0.0
    bridge.DIRECT_FAST_MODEL_ALIAS = "direct-fast-test"
    bridge.DIRECT_STRONG_MODEL_ALIAS = "direct-strong-test"
    bridge.DIRECT_CHAT_MODEL_PROVIDER = "custom"
    bridge.DIRECT_CHAT_MODEL_BASE_URL = "configured-direct-base-url"
    bridge.DIRECT_CHAT_MODEL_API_KEY_ENV = "DIRECT_TEST_KEY"
    bridge.DIRECT_MODEL_TIMEOUT_SECONDS = 3
    bridge.DIRECT_MAX_OUTPUT_CHARS = 24
    sent = []
    model_calls = []

    monkeypatch.setattr(bridge, "generate_text", lambda *args, **kwargs: model_calls.append(("text", args, kwargs)) or "不该调用")
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: model_calls.append(("raw", args, kwargs)) or "不该调用")
    monkeypatch.setattr(bridge, "generate_direct_text_raw", lambda *args, **kwargs: model_calls.append(("direct", args, kwargs)) or "不该调用")

    async def fake_send(group_id, message):
        sent.append((group_id, "".join(s["data"]["text"] for s in message if s["type"] == "text")))
        return {"status": "ok", "data": {"message_id": 91 + len(sent)}}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        async def json(self):
            event = make_event(text="jrrp", user_id=44866989)
            event["sender"] = {"nickname": "曲"}
            event["message_id"] = "direct-knobs-jrrp"
            return event

    from test_action_tools import execute_tool_for_event
    async def invoke():
        return await execute_tool_for_event(bridge, await FakeRequest().json(), 'jrrp')
    result = asyncio.run(invoke())
    assert result['status'] == 'sent'
    assert sent[0][1].startswith("【今日人品签】\n")
    assert model_calls == []


def test_jrrp_command_requires_exact_message():
    bridge = load_bridge_module()

    assert bridge.is_jrrp_command("jrrp") is True
    assert bridge.is_jrrp_command("JRRP") is True
    assert bridge.is_jrrp_command("jrro") is True
    assert bridge.is_jrrp_command("JRRO") is True
    assert bridge.is_jrrp_command(" jrrp ") is True
    assert bridge.is_jrrp_command("今天jrrp") is False
    assert bridge.is_jrrp_command("jrrp一下") is False
    assert bridge.is_jrrp_command("我的 jrrp 怎么样") is False
    assert bridge.is_jrrp_command("@Esti jrrp") is False
