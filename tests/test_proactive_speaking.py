import asyncio
import dataclasses
import importlib.util
from datetime import date
from pathlib import Path

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_event(group_id=975688631, user_id=111, nickname="群友", text="消息", self_id=3975680980):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": self_id,
        "sender": {"nickname": nickname},
        "message": [{"type": "text", "data": {"text": text}}],
    }


def configure_proactive(bridge):
    bridge.PROACTIVE_ENABLED = True
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 70.0
    bridge.PROACTIVE_TRIGGER_THRESHOLDS_BY_GROUP = {}
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 900.0
    bridge.PROACTIVE_DAILY_LIMIT_PER_GROUP = 8
    bridge.PROACTIVE_RATE_LIMIT_WINDOW_SECONDS = 60.0
    bridge.PROACTIVE_RATE_LIMIT_MAX_REPLIES = 6
    bridge.PROACTIVE_BURST_WINDOW_SECONDS = 20.0
    bridge.PROACTIVE_BURST_MESSAGE_THRESHOLD = 6
    bridge.PROACTIVE_BURST_USER_THRESHOLD = 3
    bridge.PROACTIVE_NAME_TRIGGERS = ["Esti", "Estilord", "Esti1ord", "小E"]
    bridge.PROACTIVE_TOPIC_KEYWORDS = ["精神状态", "吃什么", "南航", "中大", "联谊", "实习", "秋招", "保研", "考研", "游戏", "开黑"]
    bridge.PROACTIVE_LIGHT_KEYWORDS = ["笑死", "绷不住", "服了", "寄", "困", "累", "无聊"]
    bridge.PROACTIVE_NIGHT_SCORE_MULTIPLIER = 1.0
    bridge._proactive_state_by_group.clear()
    bridge._recent_activity_by_group.clear()
    if hasattr(bridge, "_processed_event_keys"):
        bridge._processed_event_keys.clear()
    if hasattr(bridge, "_proactive_inflight_groups"):
        bridge._proactive_inflight_groups.clear()
    if hasattr(bridge, "_proactive_reply_times_by_group"):
        bridge._proactive_reply_times_by_group.clear()
    if hasattr(bridge, "_reply_queue_by_group"):
        bridge._reply_queue_by_group.clear()
    if hasattr(bridge, "_reply_workers_by_group"):
        bridge._reply_workers_by_group.clear()


async def run_event_and_drain(bridge, request, group_id=975688631):
    result = await bridge.onebot_event(request)
    await bridge.wait_reply_worker(group_id)
    return result


def test_proactive_bounded_heat_triggers_from_topic_opening_and_multi_users():
    bridge = load_bridge_module()
    configure_proactive(bridge)

    events = [
        make_event(user_id=1, nickname="甲", text="今天精神状态不太行"),
        make_event(user_id=2, nickname="乙", text="笑死我也"),
        make_event(user_id=3, nickname="丙", text="有没有人救一下"),
        make_event(user_id=4, nickname="丁", text="这群怎么回事"),
        make_event(user_id=5, nickname="戊", text="还有人知道吗"),
    ]
    all_reasons = []
    result = None
    for i, event in enumerate(events):
        result = bridge.update_proactive_score(event, now=1000 + i * 5)
        all_reasons.extend(result["reasons"])

    assert result["score"] >= bridge.PROACTIVE_TRIGGER_THRESHOLD
    assert 0.0 <= result["score"] <= 100.0
    assert result["should_trigger"] is True
    assert "topic:精神状态" in all_reasons
    assert "light:笑死" in all_reasons
    assert "open_question" in all_reasons
    assert "heat:hot_chat" in all_reasons
    assert "opening:open_question" in all_reasons


def test_proactive_score_uses_sliding_window_and_is_group_scoped():
    bridge = load_bridge_module()
    configure_proactive(bridge)

    bridge.update_proactive_score(make_event(group_id=975688631, text="精神状态"), now=1000)
    first = bridge.proactive_state_for_group(975688631)["score"]
    bridge.update_proactive_score(make_event(group_id=975688631, text="普通消息"), now=1300)
    later = bridge.proactive_state_for_group(975688631)["score"]

    assert later < first + 1.0
    assert bridge.proactive_state_for_group(1079839771)["score"] == 0.0


def test_proactive_trigger_blocked_by_cooldown_only():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 20.0
    events = [
        make_event(user_id=1, text="00年成都男，可以找到有深圳房子的本地人吗"),
        make_event(user_id=2, text="00港大男，可以找到六段实习吗"),
        make_event(user_id=3, text="00江西男，可以找到0彩礼小仙女吗"),
    ]
    state = bridge.proactive_state_for_group(975688631)
    state["last_proactive_at"] = 1000.0

    result = None
    for i, event in enumerate(events):
        result = bridge.update_proactive_score(event, now=1010.0 + i * 4)
    assert result["should_trigger"] is False
    assert result["blocked"] == "group_cooldown"

    result = bridge.update_proactive_score(make_event(user_id=4, text="00广深AI男，可以找到不骂我的群友吗"), now=1020.1)
    assert result["blocked"] == ""
    assert result["should_trigger"] is True


def test_proactive_group_cooldown_does_not_block_direct_or_commands(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 10.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.proactive_state_for_group(975688631)["last_proactive_at"] = 1000.0
    sent = []

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True, "status": "ok"}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "直回不进主动冷却")

    class DirectRequest:
        async def json(self):
            event = make_event(text="[CQ:at,qq=3975680980] 还在吗")
            event["message_id"] = 2026060301
            event["message"] = [
                {"type": "at", "data": {"qq": "3975680980"}},
                {"type": "text", "data": {"text": " 还在吗"}},
            ]
            return event

    result = asyncio.run(run_event_and_drain(bridge, DirectRequest()))

    assert result["queued"] is True
    assert sent == [(975688631, "[CQ:reply,id=2026060301]直回不进主动冷却")]


def test_proactive_prompt_keeps_trusted_role_separate_from_context(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "social_v2")
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt", lambda _:
                        "基础人设：\n管理员编写的固定身份。\n群聊提示词：\n普通群聊偏好。")
    bridge._recent_messages_by_group.clear()
    bridge._context_summaries_by_group.clear()
    bridge.recent_messages_for_group(975688631).append({"user_id": 1, "name": "甲", "text": "今天群里全员低电量"})
    bridge.context_summaries_for_group(975688631).append("大家刚才在聊精神状态和吃什么。")
    event = make_event(text="有没有人救一下")

    prompt = bridge.build_proactive_prompt(event, ["topic:精神状态", "open_question"])

    assert "像群友一样自然补一句" in prompt
    assert "管理员编写的固定身份" in prompt.messages[0].content
    assert prompt.messages[0].role == "system"
    user_context = "\n".join(m.content for m in prompt.messages if m.role == "user")
    assert "今天群里全员低电量" in user_context
    assert "管理员编写的固定身份" not in user_context
    assert "今天群里全员低电量" in prompt
    assert "大家刚才在聊精神状态和吃什么" not in prompt
    assert "有自然接话就只输出群聊正文" in prompt
    assert "<SILENT>" in prompt


def test_proactive_prompt_logs_section_diagnostics(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge._recent_messages_by_group.clear()
    bridge._context_summaries_by_group.clear()
    logs = []

    monkeypatch.setattr(bridge, "log", lambda obj: logs.append(obj))
    monkeypatch.setattr(bridge, "format_context_summaries", lambda group_id=None: "摘" * 1000)
    monkeypatch.setattr(bridge, "format_proactive_recent_context", lambda group_id=None: "[1] 合成群友：有没有人救一下")
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt", lambda group_id: "人设")

    prompt = bridge.build_proactive_prompt(make_event(text="有没有人救一下"), ["burst"])

    record = next(item for item in logs if item["type"] == "prompt_rendered")
    assert record["kind"] == "proactive"
    assert record["group_id"] == 975688631
    assert record["char_count"] == len(prompt)
    assert record["truncated_sections"] == []
    assert record["compiler_version"] == "social_v2"
    assert all(section["key"] != "summary_context" for section in record["sections"])
    recent = next(section for section in record["sections"] if section["key"] == "recent_context")
    assert recent["priority"] == 20
    assert recent["truncated"] is False
    assert "prompt" not in record


def test_proactive_context_decay_prioritizes_recent_human_messages():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge._recent_messages_by_group.clear()
    group_id = 975688631
    bridge.remember_message(make_event(group_id=group_id, user_id=1, nickname="甲", text="旧话题：精神状态不太行"))
    bridge.remember_bot_reply(group_id, "精神状态这个梗我刚才接过了", 3975680980)
    bridge.remember_message(make_event(group_id=group_id, user_id=2, nickname="乙", text="刚刚开始聊火锅了"))
    bridge.remember_message(make_event(group_id=group_id, user_id=3, nickname="丙", text="毛肚要七上八下"))
    bridge.remember_message(make_event(group_id=group_id, user_id=4, nickname="丁", text="鸳鸯锅还是辣锅"))

    context = bridge.format_proactive_recent_context(group_id)
    prompt = bridge.build_proactive_prompt(make_event(group_id=group_id, text="还有人来吗"), ["open_question"])

    assert "主动发言有上下文权重衰减" in context
    assert "低权重：较早上下文" in context
    assert "毛肚要七上八下" in context
    assert "鸳鸯锅还是辣锅" in context
    assert "精神状态这个梗我刚才接过了" not in context
    assert context.index("高权重：最近群友消息") < context.index("低权重：较早上下文")
    assert "高权重最近群友消息" in prompt
    assert "候选信号" not in prompt
    assert "内部 skill/工具" not in prompt
    assert "\n外部证据\n" not in prompt
    assert "像群友一样自然补一句" in prompt
    assert "<SILENT>" in prompt


def test_mark_proactive_replied_resets_score_and_counts_day():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    state = bridge.proactive_state_for_group(975688631)
    state["score"] = 20.0

    bridge.mark_proactive_replied(975688631, now=1000.0)

    assert state["score"] == 0.0
    assert state["last_proactive_at"] == 1000.0
    assert state["daily_count"] == 1


def test_non_at_group_message_can_trigger_proactive_reply(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge._recent_messages_by_group.clear()
    sent = []

    monkeypatch.setattr(bridge, "generate_text_raw", lambda prompt, *args, **kwargs: "这群今天像集体低电量。")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True, "status": "ok"}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        async def json(self):
            return make_event(text="精神状态不太行")

    result = asyncio.run(run_event_and_drain(bridge, FakeRequest()))

    assert result["queued"] is True
    assert sent == [(975688631, "这群今天像集体低电量。")]
    context = bridge.format_recent_context(975688631)
    assert "发言人：Esti（QQ: 3975680980，机器人）" in context
    assert "内容：这群今天像集体低电量。" in context


def test_proactive_uses_standard_generation_when_direct_only_knobs_are_set(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.DIRECT_FAST_MODEL_ALIAS = "direct-fast-test"
    bridge.DIRECT_STRONG_MODEL_ALIAS = "direct-strong-test"
    bridge.DIRECT_CHAT_MODEL_PROVIDER = "custom"
    bridge.DIRECT_CHAT_MODEL_BASE_URL = "configured-direct-base-url"
    bridge.DIRECT_CHAT_MODEL_API_KEY_ENV = "DIRECT_TEST_KEY"
    bridge.DIRECT_MODEL_TIMEOUT_SECONDS = 3
    bridge.DIRECT_MAX_OUTPUT_CHARS = 24
    sent = []
    model_calls = []

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, purpose="unknown"):
        model_calls.append({"group_id": group_id, "use_context": use_context, "purpose": purpose})
        return "这群今天像集体低电量。"

    def fail_direct(*args, **kwargs):
        raise AssertionError("proactive must not use direct generation")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True, "status": "ok"}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "generate_direct_text_raw", fail_direct)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        async def json(self):
            return make_event(text="精神状态不太行")

    result = asyncio.run(run_event_and_drain(bridge, FakeRequest()))

    assert result["queued"] is True
    assert sent == [(975688631, "这群今天像集体低电量。")]
    assert model_calls == [{"group_id": 975688631, "use_context": False, "purpose": "proactive_reply"}]


def test_duplicate_onebot_events_do_not_send_duplicate_proactive_replies(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    sent = []
    monkeypatch.setattr(bridge, "generate_text_raw", lambda prompt, *args, **kwargs: "这群今天像集体低电量。")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    duplicate = make_event(text="精神状态不太行")
    duplicate["message_id"] = 424242

    class FakeRequest:
        async def json(self):
            return duplicate

    first = asyncio.run(run_event_and_drain(bridge, FakeRequest()))
    second = asyncio.run(bridge.onebot_event(FakeRequest()))

    assert first["queued"] is True
    assert second["ignored"] == "duplicate_event"
    assert sent == [(975688631, "这群今天像集体低电量。")]


def test_parallel_proactive_triggers_are_queued_not_dropped(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    sent = []

    def slow_reply(event, reasons, external_search_context=""):
        import time
        time.sleep(0.05)
        return f"这群今天像集体低电量 {event.get('user_id')}"

    monkeypatch.setattr(bridge, "run_proactive_reply", slow_reply)

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        def __init__(self, event):
            self.event = event
        async def json(self):
            return self.event

    async def run_two():
        results = await asyncio.gather(
            bridge.onebot_event(FakeRequest(make_event(user_id=1, text="精神状态不太行"))),
            bridge.onebot_event(FakeRequest(make_event(user_id=2, text="有没有人救一下"))),
        )
        await bridge.wait_reply_worker(975688631)
        return results

    results = asyncio.run(run_two())

    assert all(r.get("queued") for r in results)
    assert len(sent) == 2


def test_parallel_identical_proactive_replies_suppress_duplicate_send(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    sent = []

    monkeypatch.setattr(bridge, "run_proactive_reply", lambda event, reasons, external_search_context="": "气溶质上听着像把姓氏学做成了化学题")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        def __init__(self, event):
            self.event = event
        async def json(self):
            return self.event

    async def run_two():
        results = await asyncio.gather(
            bridge.onebot_event(FakeRequest(make_event(user_id=1, text="气溶质上"))),
            bridge.onebot_event(FakeRequest(make_event(user_id=2, text="气溶质上"))),
        )
        await bridge.wait_reply_worker(975688631)
        return results

    results = asyncio.run(run_two())

    assert all(r.get("queued") for r in results)
    assert sent == [(975688631, "气溶质上听着像把姓氏学做成了化学题")]


def test_proactive_realtime_topic_is_silent_when_required_search_is_disabled(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    sent = []

    monkeypatch.setattr(bridge, "generate_text_raw", lambda prompt, *args, **kwargs: (_ for _ in ()).throw(AssertionError("disabled required search must skip model generation")))

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        async def json(self):
            return make_event(text="这个最新转会瓜好像很真")

    result = asyncio.run(run_event_and_drain(bridge, FakeRequest()))

    assert result["queued"] is True
    assert result["worker"] in {"scheduled", "already_running"}
    assert sent == []


def test_proactive_typed_search_output_strips_artifacts_and_never_links(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    sent = []
    evidence = bridge.search_v2_contracts.Evidence(
        "官方公告", "https://project.example/news/release", "Project 已官宣。",
        original_source=True,
    )

    async def fake_search(_group_id, user_text, route):
        return {
            "status": "ok", "duration_ms": 1,
            "decision": bridge.search_v2_contracts.SearchIntent(
                "search", "external_fact", user_text,
                risk="external_fact", answer_slot="announcement", source_requested=True,
            ),
            "response": bridge.search_v2_contracts.SearchResponse(True, (evidence,)),
            "assessment": bridge.search_v2_contracts.EvidenceAssessment(
                "sufficient", "adequate_evidence",
            ),
            "followup_attempted": False, "context": "bounded evidence",
        }

    monkeypatch.setattr(bridge, "orchestrate_search", fake_search)
    monkeypatch.setattr(
        bridge, "revalidate_proactive_score",
        lambda *_args, **_kwargs: {
            "should_trigger": True, "score": 99,
            "reasons": ["opening:open_question"], "blocked": "",
        },
    )
    monkeypatch.setattr(
        bridge, "run_proactive_reply",
        lambda *_args: "以下是详细分析：官宣了。[S1]\n来源：https://invented.example/a",
    )

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    result = asyncio.run(bridge.process_proactive_reply_intent(
        975688631,
        {"kind": "proactive", "event": make_event(text="这个官宣是真的吗，原文链接呢"),
         "proactive": {"should_trigger": True, "score": 99, "reasons": ["opening:open_question"]}},
    ))

    assert result["proactive_replied"] is True
    assert sent == [(975688631, "官宣了。")]


















def test_proactive_no_search_fast_path_does_not_call_provider(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.WEB_SEARCH_ENABLED = True
    contexts = []
    frames = []
    sent = []

    def fake_proactive(event, reasons, external_search_context):
        contexts.append(external_search_context)
        frames.append(event.get("_conversation_frame"))
        return "这群确实集体低电量"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "run_proactive_reply", fake_proactive)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        async def json(self):
            return make_event(text="精神状态不太行")

    asyncio.run(run_event_and_drain(bridge, FakeRequest()))

    assert "无需联网搜索" in contexts[0]
    assert type(frames[0]) is bridge.dialogue_frame.ConversationFrame
    assert sent == [(975688631, "这群确实集体低电量")]


def test_proactive_rate_limit_allows_at_most_six_replies_per_minute():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    for i in range(6):
        assert bridge.can_send_proactive_now(975688631, now=1000.0 + i * 5) == ""
        bridge.mark_proactive_replied(975688631, now=1000.0 + i * 5)

    result = bridge.update_proactive_score(make_event(user_id=1, text="00年成都男，可以找到有深圳房子的本地人吗"), now=1030.0)
    assert result["should_trigger"] is False
    assert result["blocked"] == "rate_limit"

    events = [
        make_event(user_id=2, text="00港大男，可以找到六段实习吗"),
        make_event(user_id=3, text="00江西男，可以找到0彩礼小仙女吗"),
        make_event(user_id=4, text="00年AI男，可以找到不骂我的群友吗"),
    ]
    result = None
    for i, event in enumerate(events):
        result = bridge.update_proactive_score(event, now=1061.0 + i * 4)
    assert result["blocked"] == ""
    assert result["should_trigger"] is True


def test_name_trigger_is_case_insensitive_but_does_not_bypass_heat_threshold():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 999.0

    for text in ["esti 在吗", "Esti 怎么不说话", "estilord 出来一下", "ESTILORD 看看"]:
        result = bridge.update_proactive_score(make_event(text=text), now=1000.0)
        assert result["should_trigger"] is False, text
        assert result["direct_name_trigger"] is True, text
        assert any(r.startswith("name:") for r in result["reasons"]), text
        bridge._proactive_state_by_group.clear()
        bridge._recent_activity_by_group.clear()


def test_generic_labels_are_not_text_name_routes_but_qq_at_still_is_direct():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 999.0
    bridge.PROACTIVE_NAME_TRIGGERS = ["Esti,机器人，bot,BOT", "Estilord", "小E"]

    for text in ["机器人 出来一下", "bot 出来一下", "BOT 出来一下"]:
        event = make_event(text=text)
        assert bridge.is_name_mention(event) is False
        assert bridge.should_trigger_direct_reply(event) is False
        result = bridge.update_proactive_score(event, now=1000.0)
        assert result["direct_name_trigger"] is False
        assert all(not reason.startswith("name:") for reason in result["reasons"])
        bridge._proactive_state_by_group.clear()
        bridge._recent_activity_by_group.clear()

    at_event = make_event(text="机器人 出来一下")
    at_event["message"] = [
        {"type": "at", "data": {"qq": "3975680980"}},
        {"type": "text", "data": {"text": " 机器人 出来一下"}},
    ]
    assert bridge.is_name_mention(at_event) is False
    assert bridge.is_at_me(at_event) is True
    assert bridge.should_trigger_direct_reply(at_event) is True


def test_plain_generic_label_does_not_enqueue_direct_text_reply(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 999.0
    bridge.PROACTIVE_NAME_TRIGGERS = ["Esti", "机器人，bot，BOT"]
    monkeypatch.setattr(
        bridge,
        "generate_text_raw",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("generic label must not generate a direct reply")),
    )

    class GenericLabelRequest:
        async def json(self):
            event = make_event(text="bot 出来一下")
            event["message_id"] = 2026071701
            return event

    result = asyncio.run(bridge.onebot_event(GenericLabelRequest()))

    assert result["ignored"] == "not_at_me"
    assert bridge.reply_queue_size_by_kind(975688631, "direct") == 0


def test_non_at_estilord_message_sends_direct_qq_reply(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 999.0
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    sent = []
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "我在，怎么了")
    monkeypatch.setattr(bridge, "run_proactive_reply", lambda event, reasons, external_search_context="": (_ for _ in ()).throw(AssertionError("name mentions should route as direct replies")))

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        async def json(self):
            event = make_event(text="estilord 在吗")
            event["message_id"] = 987654
            return event

    result = asyncio.run(run_event_and_drain(bridge, FakeRequest()))

    assert result["queued"] is True
    assert sent == [(975688631, "[CQ:reply,id=987654]我在，怎么了")]


def test_name_trigger_records_metadata_but_keeps_rate_limit():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 999.0
    result = bridge.update_proactive_score(make_event(text="Esti 怎么不说话了"), now=1000.0)

    assert result["should_trigger"] is False
    assert result["direct_name_trigger"] is True
    assert any(r.startswith("name:") for r in result["reasons"])

    for i in range(bridge.PROACTIVE_RATE_LIMIT_MAX_REPLIES):
        bridge.mark_proactive_replied(975688631, now=1000.0 + i)
    result = bridge.update_proactive_score(make_event(text="Esti 出来一下"), now=1030.0)
    assert result["should_trigger"] is False
    assert result["blocked"] == "rate_limit"


def test_proactive_daily_limit_blocks_even_after_high_score_or_name_trigger():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.PROACTIVE_DAILY_LIMIT_PER_GROUP = 1
    state = bridge.proactive_state_for_group(975688631)
    state["daily_count"] = 1
    state["score"] = 100.0

    result = bridge.update_proactive_score(make_event(text="Esti 精神状态"), now=1000.0)

    assert result["blocked"] == "daily_limit"
    assert result["should_trigger"] is False
    assert result["direct_name_trigger"] is True


def test_proactive_daily_limit_zero_disables_cap():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.PROACTIVE_DAILY_LIMIT_PER_GROUP = 0
    state = bridge.proactive_state_for_group(975688631)
    state["daily_count"] = 999
    state["score"] = 100.0

    result = bridge.update_proactive_score(make_event(text="精神状态"), now=1000.0)

    assert result["blocked"] == ""
    assert result["should_trigger"] is True


def test_proactive_reply_treats_silent_marker_as_silent_and_uses_no_session(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    calls = []

    def fake_run(prompt, group_id=None, use_context=True, purpose="unknown"):
        calls.append({"prompt": prompt, "group_id": group_id, "use_context": use_context, "purpose": purpose})
        return "<SILENT>"

    monkeypatch.setattr(bridge, "generate_text_raw", fake_run)

    reply = bridge.run_proactive_reply(make_event(text="普通热闹消息"), ["burst"])

    assert reply == ""
    assert calls[0]["group_id"] == 975688631
    assert calls[0]["use_context"] is False
    assert calls[0]["purpose"] == "proactive_reply"


def test_proactive_reply_treats_output_silent_instruction_as_silent(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "输出 <SILENT>")

    reply = bridge.run_proactive_reply(make_event(text="普通热闹消息"), ["burst"])

    assert reply == ""


def test_proactive_reply_treats_fallback_templates_as_silent(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "我有点卡住了 等会再说")

    reply = bridge.run_proactive_reply(make_event(text="普通热闹消息"), ["burst"])

    assert reply == ""


def test_proactive_reply_treats_silence_rationale_as_silent(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    leaked = "空的输出是正确的——这个主动发言判断的结果就是当前话题已经是持续讨论 群友之间在不断回应，所以没有新的接话点不需要再输出什么了"
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: leaked)

    reply = bridge.run_proactive_reply(make_event(text="普通热闹消息"), ["burst"])

    assert reply == ""


def test_proactive_naturalness_failure_is_suppressed_without_retry(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    calls = []
    monkeypatch.setattr(
        bridge,
        "generate_text_raw",
        lambda *args, **kwargs: calls.append((args, kwargs)) or "根据搜索结果，以下是详细分析",
    )

    reply = bridge.run_proactive_reply(make_event(text="普通热闹消息"), ["burst"])

    assert reply == ""
    assert len(calls) == 1


def test_proactive_naturalness_guard_off_restores_phase6_output(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.NATURALNESS_GUARD_ENABLED = False
    calls = []
    monkeypatch.setattr(
        bridge,
        "generate_text_raw",
        lambda *args, **kwargs: calls.append((args, kwargs)) or "根据搜索结果，以下是详细分析",
    )

    reply = bridge.run_proactive_reply(make_event(text="普通热闹消息"), ["burst"])

    assert reply == "根据搜索结果，以下是详细分析"
    assert len(calls) == 1


def test_proactive_reply_repeated_recent_bot_wording_is_silent(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge._recent_messages_by_group.clear()
    bridge.remember_bot_reply(975688631, "这群今天像集体低电量", 3975680980)
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "这群今天像集体低电量。")

    reply = bridge.run_proactive_reply(make_event(text="又开始热闹了"), ["burst"])

    assert reply == ""


def test_proactive_trigger_with_repeated_bot_wording_does_not_send(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge._recent_messages_by_group.clear()
    bridge.remember_bot_reply(975688631, "这群今天像集体低电量", 3975680980)
    sent = []
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "这群今天像集体低电量。")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True, "status": "ok"}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        async def json(self):
            event = make_event(text="精神状态不太行")
            event["message_id"] = 22334455
            return event

    result = asyncio.run(run_event_and_drain(bridge, FakeRequest()))

    assert result["queued"] is True
    assert sent == []


def test_distinct_proactive_reply_after_bot_history_still_sends(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge._recent_messages_by_group.clear()
    bridge.remember_bot_reply(975688631, "这群今天像集体低电量", 3975680980)
    sent = []
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "那还是先看晚上吃什么")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True, "status": "ok"}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        async def json(self):
            event = make_event(text="晚上吃啥")
            event["message_id"] = 22334456
            return event

    result = asyncio.run(run_event_and_drain(bridge, FakeRequest()))

    assert result["queued"] is True
    assert sent == [(975688631, "那还是先看晚上吃什么")]


def test_reply_brief_silences_repeated_recent_bot_participation_before_model(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.REPLY_STRATEGY = "reply_brief"
    bridge._recent_messages_by_group.clear()
    bridge.remember_bot_reply(975688631, "第一句", 3975680980)
    bridge.remember_bot_reply(975688631, "第二句", 3975680980)
    monkeypatch.setattr(
        bridge,
        "generate_text_raw",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("silence must precede the model call")),
    )

    reply = bridge.run_proactive_reply(make_event(text="普通候选消息"), ["heat:activity"])

    assert reply == ""


def test_reply_brief_silences_uncertain_fact_mode_before_model(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.REPLY_STRATEGY = "reply_brief"
    event = make_event(text="今天谁赢了")
    event["_conversation_fact_mode"] = bridge.conversation_state.FactMode.UNCERTAIN
    monkeypatch.setattr(
        bridge,
        "generate_text_raw",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("uncertain fact must be silent before model")),
    )

    assert bridge.run_proactive_reply(event, ["opening:open_question"]) == ""


def test_legacy_strategy_bypasses_reply_brief_pre_model_silence(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.REPLY_STRATEGY = "legacy"
    bridge._recent_messages_by_group.clear()
    bridge.remember_bot_reply(975688631, "第一句", 3975680980)
    bridge.remember_bot_reply(975688631, "第二句", 3975680980)
    calls = []
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *_args, **_kwargs: calls.append(True) or "还能接一句")

    reply = bridge.run_proactive_reply(make_event(text="普通候选消息"), ["heat:activity"])

    assert reply == "还能接一句"
    assert calls == [True]


def test_other_group_direct_backlog_does_not_skip_proactive_as_direct_pending(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    sent = []
    calls = []

    bridge.enqueue_reply_intent(
        975805598,
        {
            "kind": "direct",
            "event": make_event(group_id=975805598, user_id=1, text="Esti A积压"),
            "user_text": "Esti A积压",
            "trigger": "at",
        },
    )

    monkeypatch.setattr(
        bridge,
        "revalidate_proactive_score",
        lambda group_id, proactive_data, now=None: {"should_trigger": True, "score": 99, "reasons": ["hot"], "blocked": ""},
    )
    monkeypatch.setattr(bridge, "run_proactive_reply", lambda event, reasons, external_search_context="": calls.append((event.get("group_id"), reasons)) or "B主动回答")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    result = asyncio.run(
        bridge.process_proactive_reply_intent(
            1079839771,
            {
                "kind": "proactive",
                "event": make_event(group_id=1079839771, user_id=2, text="B热闹话题"),
                "proactive": {"should_trigger": True, "score": 99, "reasons": ["hot"]},
            },
        )
    )

    assert result["proactive_replied"] is True
    assert result.get("ignored") != "direct_pending"
    assert calls == [(1079839771, ["hot"])]
    assert sent == [(1079839771, "B主动回答")]
    assert bridge.reply_queue_size_by_kind(975805598, "direct") == 1



def test_queued_proactive_revalidates_cooldown_before_generation(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 20.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.proactive_state_for_group(975688631)["last_proactive_at"] = 1000.0
    monkeypatch.setattr(bridge.time, "time", lambda: 1005.0)
    monkeypatch.setattr(bridge, "run_proactive_reply", lambda event, reasons, external_search_context="": (_ for _ in ()).throw(AssertionError("blocked proactive intent must not generate")))
    monkeypatch.setattr(bridge, "orchestrate_search", lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("blocked proactive intent must not search")))

    result = asyncio.run(bridge.process_proactive_reply_intent(
        975688631,
        {"kind": "proactive", "event": make_event(text="普通热闹消息"), "proactive": {"score": 20.0, "reasons": ["burst"]}},
    ))

    assert result["ignored"] == "proactive_revalidated_blocked"
    assert result["blocked"] == "group_cooldown"


def test_queued_proactive_revalidates_sliding_window_before_generation(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    events = [
        make_event(user_id=1, text="今天精神状态不太行"),
        make_event(user_id=2, text="笑死我也"),
        make_event(user_id=3, text="有没有人救一下"),
        make_event(user_id=4, text="这群怎么回事"),
        make_event(user_id=5, text="还有人知道吗"),
    ]
    queued_proactive = None
    for i, event in enumerate(events):
        queued_proactive = bridge.update_proactive_score(event, now=1000.0 + i * 4)
    assert queued_proactive["should_trigger"] is True

    monkeypatch.setattr(bridge.time, "time", lambda: 1040.0)
    monkeypatch.setattr(bridge, "run_proactive_reply", lambda event, reasons, external_search_context="": (_ for _ in ()).throw(AssertionError("stale proactive intent must not generate")))
    monkeypatch.setattr(bridge, "orchestrate_search", lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("score-low proactive intent must not search")))

    result = asyncio.run(bridge.process_proactive_reply_intent(
        975688631,
        {"kind": "proactive", "event": events[-1], "proactive": queued_proactive},
    ))

    assert result["ignored"] == "proactive_revalidated_score_low"
    assert result["score"] < bridge.PROACTIVE_TRIGGER_THRESHOLD

def test_proactive_trigger_with_fallback_output_does_not_send(monkeypatch):
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 1.0
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    sent = []
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "我还没组织好")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True, "status": "ok"}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    class FakeRequest:
        async def json(self):
            event = make_event(text="精神状态不太行")
            event["message_id"] = 123456789
            return event

    result = asyncio.run(run_event_and_drain(bridge, FakeRequest()))

    assert result["queued"] is True
    assert sent == []


def test_proactive_prompt_allows_silence_or_natural_new_topic_not_fallback():
    bridge = load_bridge_module()
    configure_proactive(bridge)

    prompt = bridge.build_proactive_prompt(make_event(text="无敌了icbm"), ["burst"])

    assert "<SILENT>" in prompt
    assert prompt.count("<SILENT>") == 1
    assert "空输出是正确的" not in prompt
    assert "解释沉默原因" not in prompt
    assert "触发信号" not in prompt
    assert "工具不可用" not in prompt
    assert "有自然接话就只输出群聊正文" in prompt

def test_group_specific_proactive_threshold_overrides_global_threshold():
    bridge = load_bridge_module()
    configure_proactive(bridge)
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 70.0
    bridge.PROACTIVE_TRIGGER_THRESHOLDS_BY_GROUP = {1079839771: 999.0, 975688631: 70.0}
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 0.0

    hang_events = [
        make_event(group_id=1079839771, user_id=1, text="00年成都男，可以找到有深圳房子的本地人吗"),
        make_event(group_id=1079839771, user_id=2, text="00港大男，可以找到六段实习吗"),
        make_event(group_id=1079839771, user_id=3, text="00江西男，可以找到0彩礼小仙女吗"),
    ]
    hang = None
    for i, event in enumerate(hang_events):
        hang = bridge.update_proactive_score(event, now=1000.0 + i * 5)
    assert hang["score"] < 999.0
    assert hang["should_trigger"] is False

    ning_events = [
        make_event(group_id=975688631, user_id=1, text="00年成都男，可以找到有深圳房子的本地人吗"),
        make_event(group_id=975688631, user_id=2, text="00港大男，可以找到六段实习吗"),
        make_event(group_id=975688631, user_id=3, text="00江西男，可以找到0彩礼小仙女吗"),
    ]
    ning = None
    for i, event in enumerate(ning_events):
        ning = bridge.update_proactive_score(event, now=1000.0 + i * 5)
    assert ning["score"] >= 70.0
    assert ning["should_trigger"] is True


def test_parse_group_thresholds_env_format():
    bridge = load_bridge_module()

    parsed = bridge.parse_group_float_map("1079839771=999,975688631:16, bad, 123=oops")

    assert parsed == {1079839771: 999.0, 975688631: 16.0}
