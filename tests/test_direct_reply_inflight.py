import asyncio
import dataclasses
import importlib.util
from pathlib import Path

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module(*, search_mode=None):
    spec = importlib.util.spec_from_file_location("bridge_under_test", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    if search_mode == "v1":
        module.WEB_SEARCH_RUNTIME._config = dataclasses.replace(
            module.WEB_SEARCH_RUNTIME._config,
            orchestrator="v1",
            orchestrator_config_status="selected_v1",
        )
    return module


def make_at_event(text="Esti 问题", group_id=975688631, user_id=111, nickname="群友", self_id=3975680980, message_id=1):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": self_id,
        "message_id": message_id,
        "sender": {"nickname": nickname},
        "message": [
            {"type": "at", "data": {"qq": str(self_id)}},
            {"type": "text", "data": {"text": text}},
        ],
    }


def configure_bridge(bridge):
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    bridge.USER_COOLDOWN_SECONDS = 0.0
    bridge.MAX_PENDING_DIRECT_REPLIES = 20
    bridge.DIRECT_COALESCE_WINDOW_MS = 0
    bridge.DIRECT_FAST_MODEL_ALIAS = ""
    bridge.DIRECT_STRONG_MODEL_ALIAS = ""
    bridge.DIRECT_CHAT_MODEL_PROVIDER = ""
    bridge.DIRECT_CHAT_MODEL_BASE_URL = ""
    bridge.DIRECT_CHAT_MODEL_API_KEY_ENV = ""
    bridge.DIRECT_MODEL_TIMEOUT_SECONDS = 0
    bridge.DIRECT_MAX_OUTPUT_CHARS = 0
    bridge.PROACTIVE_TRIGGER_THRESHOLD = 70.0
    bridge.PROACTIVE_TRIGGER_THRESHOLDS_BY_GROUP = {}
    bridge.PROACTIVE_GROUP_COOLDOWN_SECONDS = 900.0
    bridge.PROACTIVE_RATE_LIMIT_MAX_REPLIES = 6
    bridge._proactive_state_by_group.clear()
    bridge._recent_activity_by_group.clear()
    if hasattr(bridge, "_proactive_reply_times_by_group"):
        bridge._proactive_reply_times_by_group.clear()
    bridge._recent_messages_by_group.clear()
    bridge._last_user_reply_at.clear()
    bridge._recent_messages.clear()
    bridge._processed_event_keys.clear()
    bridge._processed_event_key_set.clear()
    bridge._proactive_inflight_groups.clear()
    if hasattr(bridge, "_direct_reply_inflight_groups"):
        bridge._direct_reply_inflight_groups.clear()
    if hasattr(bridge, "_reply_queue_by_group"):
        bridge._reply_queue_by_group.clear()
    if hasattr(bridge, "_reply_workers_by_group"):
        bridge._reply_workers_by_group.clear()
    if hasattr(bridge, "_send_locks_by_group"):
        bridge._send_locks_by_group.clear()
    if hasattr(bridge, "_last_reply_at_by_group"):
        bridge._last_reply_at_by_group.clear()
    if hasattr(bridge, "_last_reply_at"):
        bridge._last_reply_at = 0.0
    if hasattr(bridge, "_outbound_inflight_by_group"):
        bridge._outbound_inflight_by_group.clear()


class FakeRequest:
    def __init__(self, event):
        self.event = event

    async def json(self):
        return self.event


def test_same_group_direct_replies_are_queued_and_drained_sequentially(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    calls = []
    outputs = iter(["第一个回答", "第二个回答", "第三个回答"])
    sent = []

    def fake_generate_text(prompt, group_id=None, use_context=True, **kwargs):
        calls.append(prompt)
        return next(outputs)

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_three():
        results = await asyncio.gather(
            bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第一个问题", user_id=1, message_id=101))),
            bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第二个问题", user_id=2, message_id=102))),
            bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第三个问题", user_id=3, message_id=103))),
        )
        await bridge.wait_reply_worker(975688631)
        return results

    results = asyncio.run(run_three())

    assert all(r["queued"] is True for r in results)
    assert len(calls) == 3
    assert sent == [(975688631, "[CQ:reply,id=101]第一个回答"), (975688631, "[CQ:reply,id=102]第二个回答"), (975688631, "[CQ:reply,id=103]第三个回答")]


def test_same_user_burst_is_queued_while_direct_worker_active(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.USER_COOLDOWN_SECONDS = 20.0
    calls = []
    release_first = asyncio.Event()
    sent = []

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, **kwargs):
        calls.append(prompt)
        if len(calls) == 1:
            import time
            deadline = time.time() + 1.0
            while not release_first.is_set() and time.time() < deadline:
                time.sleep(0.01)
            return "第一个回答"
        return "第二个回答"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two():
        first_task = asyncio.create_task(bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第一个问题", user_id=1, message_id=801))))
        await asyncio.sleep(0.05)
        second = await bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第二个问题", user_id=1, message_id=802)))
        release_first.set()
        first = await first_task
        await bridge.wait_reply_worker(975688631)
        return first, second

    first, second = asyncio.run(run_two())

    assert first["queued"] is True
    assert second["queued"] is True
    assert len(calls) == 2
    assert sent == [(975688631, "[CQ:reply,id=801]第一个回答"), (975688631, "[CQ:reply,id=802]第二个回答")]



def test_same_user_sequential_direct_questions_are_not_cooldown_suppressed(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.USER_COOLDOWN_SECONDS = 60.0
    calls = []
    outputs = iter(["第一次回答", "第二次回答"])
    sent = []

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, **kwargs):
        calls.append(prompt)
        return next(outputs)

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two():
        first = await bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第一次", user_id=1, message_id=9011)))
        await bridge.wait_reply_worker(975688631)
        second = await bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第二次", user_id=1, message_id=9012)))
        await bridge.wait_reply_worker(975688631)
        return first, second

    first, second = asyncio.run(run_two())

    assert first["queued"] is True
    assert second["queued"] is True
    assert len(calls) == 2
    assert sent == [(975688631, "[CQ:reply,id=9011]第一次回答"), (975688631, "[CQ:reply,id=9012]第二次回答")]


def test_same_user_direct_burst_can_coalesce_into_one_prompt_and_reply_latest_message(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.DIRECT_COALESCE_WINDOW_MS = 100
    bridge.RUNTIME_STATS_ENABLED = True
    bridge.PERF_OBS_ENABLED = True
    prompts = []
    sent = []
    stats = []

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, purpose="unknown"):
        prompts.append(prompt)
        return "合并回答"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))

    async def run_two():
        first = await bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第一条 SECRET_A", user_id=1, message_id=7101)))
        second = await bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第二条 SECRET_B", user_id=1, message_id=7102)))
        await bridge.wait_reply_worker(975688631)
        return first, second

    first, second = asyncio.run(run_two())

    assert first["queued"] is True
    assert second["queued"] is True
    assert len(prompts) == 1
    assert "同一位群友在短时间内连续发了几条消息" in prompts[0]
    assert prompts[0].index("SECRET_A") < prompts[0].index("SECRET_B")
    assert sent == [(975688631, "[CQ:reply,id=7102]合并回答")]
    queue_events = [item for item in stats if item["stat"] == "queue_event"]
    assert any(item.get("coalesced") is True and item.get("coalesced_count") == 2 for item in queue_events)
    direct_results = [item for item in stats if item["stat"] == "direct_reply_result"]
    assert direct_results[-1]["coalesced_count"] == 2
    rendered_stats = repr(stats)
    assert "SECRET_A" not in rendered_stats
    assert "SECRET_B" not in rendered_stats


def test_same_user_direct_burst_does_not_coalesce_reply_or_media_messages(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.DIRECT_COALESCE_WINDOW_MS = 100
    prompts = []
    sent = []
    outputs = iter(["第一答", "第二答"])

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, purpose="unknown"):
        prompts.append(prompt)
        return next(outputs)

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    reply_event = make_at_event(text="Esti 第二条", user_id=1, message_id=7202)
    reply_event["message"] = [
        {"type": "reply", "data": {"id": "7200"}},
        {"type": "text", "data": {"text": "Esti 第二条"}},
    ]

    async def run_two():
        first = await bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第一条", user_id=1, message_id=7201)))
        second = await bridge.onebot_event(FakeRequest(reply_event))
        await bridge.wait_reply_worker(975688631)
        return first, second

    first, second = asyncio.run(run_two())

    assert first["queued"] is True
    assert second["queued"] is True
    assert len(prompts) == 2
    assert sent == [(975688631, "[CQ:reply,id=7201]第一答"), (975688631, "[CQ:reply,id=7202]第二答")]


def test_process_direct_reply_intent_can_run_without_queue_wrapper(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    sent = []

    monkeypatch.setattr(bridge, "generate_text_raw", lambda prompt, group_id=None, use_context=True, purpose="unknown": "直接回答")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    event = make_at_event(text="Esti 单独处理", user_id=3, message_id=501)

    result = asyncio.run(bridge.process_direct_reply_intent(975688631, {"kind": "direct", "event": event, "user_text": "Esti 单独处理", "trigger": "at"}))

    assert result["replied"] is True
    assert result["trigger"] == "at"
    assert sent == [(975688631, "[CQ:reply,id=501]直接回答")]


def test_direct_search_orchestration_sanitizes_query_and_emits_safe_metadata(monkeypatch):
    bridge = load_bridge_module(search_mode="v1")
    bridge.WEB_SEARCH_ENABLED = True
    bridge.WEB_SEARCH_MAX_RESULTS = 3
    bridge.WEB_SEARCH_CANDIDATE_RESULTS = 12
    calls = []
    logs = []
    stats = []

    class ProviderService:
        def search(self, request):
            calls.append(request)
            return bridge.search_service.SearchResponse(
                ok=True,
                results=(
                    bridge.search_service.SearchEvidence(
                        title="Official result",
                        url="https://secret.example.test/item",
                        snippet="Verified summary",
                        source="secret.example.test",
                        provider_ids=("private-provider-topology",),
                        provider_rank=99,
                    ),
                ),
            )

    bridge.WEB_SEARCH_SERVICE = ProviderService()
    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))

    result = asyncio.run(
        bridge.orchestrate_direct_search(
            975688631,
            "[CQ:at,qq=3975680980] @群友 查一下最新新闻 QQ: 123456789 群号 975805598",
        )
    )

    assert result["status"] == "ok"
    assert any(request.query == "最新新闻" for request in calls)
    assert all(request.max_results == 12 for request in calls)
    assert 1 <= len(calls) <= 4
    assert "[S1] 标题：Official result" in result["context"]
    assert "https://secret.example.test/item" in result["context"]
    assert "private-provider-topology" not in result["context"]
    assert "provider_rank" not in result["context"]
    metadata = repr(logs + stats)
    assert "查一下最新新闻" not in metadata
    assert "secret.example.test" not in metadata
    assert "Verified summary" not in metadata
    assert "123456789" not in metadata
    assert logs[0]["result_count"] == 1
    assert logs[0]["status"] == "ok"
    assert logs[0]["error_type"] == ""
    assert stats[0]["error_type"] == ""


def test_direct_two_turn_event_followup_inherits_only_sanitized_subject(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    searched = []
    subject_calls = []
    subject_memory = bridge.search_service.SearchSubjectMemory(
        today_fn=lambda: bridge.datetime(2026, 7, 12).date(),
    )

    class SubjectRuntime:
        def resolve_subject(self, group_key, user_key, text):
            subject_calls.append(("resolve", group_key, user_key))
            return subject_memory.resolve(group_key, user_key, text)

        def remember_subject(self, group_key, user_key, text):
            subject_calls.append(("remember", group_key, user_key))
            return subject_memory.remember(group_key, user_key, text)

    bridge.WEB_SEARCH_RUNTIME = SubjectRuntime()

    async def fake_search(group_id, user_text):
        searched.append((group_id, user_text))
        return {"status": "not_required", "duration_ms": 0, "context": "无需外部资料。"}

    async def fake_send(_group_id, _message):
        return {"ok": True}

    monkeypatch.setattr(bridge, "orchestrate_direct_search", fake_search)
    monkeypatch.setattr(bridge, "build_prompt", lambda *_args, **_kwargs: "prompt")
    monkeypatch.setattr(
        bridge,
        "generate_direct_reply",
        lambda *_args, **_kwargs: {"ok": True, "generation_failed": False, "reply": "知道了"},
    )
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    first = make_at_event(text="搜一下2026英雄联盟MSI决赛对阵", user_id=7, message_id=601)
    second = make_at_event(text="今天的呢", user_id=7, message_id=602)
    third = make_at_event(text="今天的呢", user_id=8, message_id=603)
    for event, text in (
        (first, "搜一下2026英雄联盟MSI决赛对阵"),
        (second, "今天的呢"),
        (third, "今天的呢"),
    ):
        asyncio.run(bridge.process_direct_reply_intent(
            975688631,
            {"kind": "direct", "event": event, "user_text": text, "trigger": "at"},
        ))

    assert searched[0][1] == "搜一下2026英雄联盟MSI决赛对阵"
    assert searched[1][1].startswith("2026英雄联盟MSI决赛对阵 ")
    assert searched[1][1].endswith("-07-12")
    assert searched[2][1] == "今天的呢"
    assert subject_calls == [
        ("resolve", 975688631, 7),
        ("remember", 975688631, 7),
        ("resolve", 975688631, 7),
        ("resolve", 975688631, 8),
        ("remember", 975688631, 8),
    ]


def test_direct_search_unknown_failure_uses_fixed_fallback_error_type(monkeypatch):
    bridge = load_bridge_module(search_mode="v1")
    bridge.WEB_SEARCH_ENABLED = True
    logs = []
    stats = []

    class ProviderService:
        def search(self, request):
            return bridge.search_service.SearchResponse(
                ok=False,
                error_type="provider-specific-private-detail",
            )

    bridge.WEB_SEARCH_SERVICE = ProviderService()
    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )

    result = asyncio.run(bridge.orchestrate_direct_search(975688631, "查一下最新新闻"))

    assert result["status"] == "failed"
    assert logs[0]["error_type"] == "search_failed"
    assert stats[0]["error_type"] == "search_failed"
    assert "provider-specific-private-detail" not in repr(logs + stats)


def test_direct_no_search_decision_does_not_execute_provider(monkeypatch):
    bridge = load_bridge_module()
    bridge.WEB_SEARCH_ENABLED = True

    class ProviderService:
        def search(self, request):
            raise AssertionError("subjective/local direct reply must not search")

    bridge.WEB_SEARCH_SERVICE = ProviderService()
    monkeypatch.setattr(bridge, "log", lambda _event: None)
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *_args, **_kwargs: None)

    result = asyncio.run(bridge.orchestrate_direct_search(975688631, "你觉得这个梗好笑吗"))

    assert result["status"] == "not_required"
    assert result["decision"].action == "answer"
    assert "无需联网搜索" in result["context"]


def test_direct_weak_high_risk_evidence_keeps_one_natural_uncertainty_context(monkeypatch):
    bridge = load_bridge_module(search_mode="v1")
    bridge.WEB_SEARCH_ENABLED = True

    class ProviderService:
        def search(self, request):
            return bridge.search_service.SearchResponse(
                ok=True,
                results=(bridge.search_service.SearchEvidence(
                    "相关讨论",
                    "https://single-source.example/item",
                    "有人提到 Project 的营收，但没有原始报告或统计口径。",
                ),),
            )

    bridge.WEB_SEARCH_SERVICE = ProviderService()
    monkeypatch.setattr(bridge, "log", lambda _event: None)
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *_args, **_kwargs: None)

    result = asyncio.run(bridge.orchestrate_direct_search(975688631, "Project 最新营收是多少"))

    assert result["status"] == "ok"
    assert result["assessment"].status == "insufficient"
    assert "证据还不足" in result["context"]
    assert "不能硬" not in result["context"]
    assert "根据搜索结果" not in result["context"]


def test_direct_qualified_event_evidence_instructs_answer_with_one_natural_caveat(monkeypatch):
    bridge = load_bridge_module(search_mode="v1")
    bridge.WEB_SEARCH_ENABLED = True

    class ProviderService:
        def search(self, request):
            return bridge.search_service.SearchResponse(
                ok=True,
                results=(bridge.search_service.SearchEvidence(
                    "2026 MSI 决赛对阵",
                    "https://esports-news.example/item",
                    "7月12日的决赛由 Team Alpha 对阵 Team Beta。",
                ),),
            )

    bridge.WEB_SEARCH_SERVICE = ProviderService()
    monkeypatch.setattr(bridge, "log", lambda _event: None)
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *_args, **_kwargs: None)

    result = asyncio.run(
        bridge.orchestrate_direct_search(
            975688631, "搜一下2026年7月12日英雄联盟MSI决赛对阵",
        )
    )

    assert result["assessment"].status == "qualified"
    assert "可以直接给出目前最可信的答案" in result["context"]
    assert "不要用‘无法确认’回避已有答案" in result["context"]
    assert "来源还不够权威" in result["context"]


def test_required_search_failure_produces_one_final_direct_reply(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    sent = []
    prompt_inputs = []

    async def fake_search(group_id, user_text):
        return {
            "status": "failed",
            "duration_ms": 4,
            "context": "状态：本次问题需要外部联网核查，但本次搜索失败，没有可用外部证据。禁止承诺稍后搜索。",
        }

    def fake_build_prompt(event, user_text, media_context, external_search_context):
        prompt_inputs.append(external_search_context)
        return f"最终提示：{external_search_context}"

    def fake_generate(prompt, group_id=None, strong=False):
        assert "没有可用外部证据" in prompt
        return {"ok": True, "generation_failed": False, "reply": "这条我现在没法可靠核实，你有官方链接吗？"}

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "orchestrate_direct_search", fake_search)
    monkeypatch.setattr(bridge, "build_prompt", fake_build_prompt)
    monkeypatch.setattr(bridge, "generate_direct_reply", fake_generate)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    event = make_at_event(text="Esti 查一下最新官宣", user_id=3, message_id=550)

    result = asyncio.run(
        bridge.process_direct_reply_intent(
            975688631,
            {"kind": "direct", "event": event, "user_text": "Esti 查一下最新官宣", "trigger": "at"},
        )
    )

    assert result["replied"] is True
    assert len(prompt_inputs) == 1
    assert sent == [(975688631, "[CQ:reply,id=550]这条我现在没法可靠核实，你有官方链接吗？")]


def test_anysearch_authentication_failure_is_content_safe_and_keeps_natural_direct_fallback(monkeypatch):
    bridge = load_bridge_module(search_mode="v1")
    configure_bridge(bridge)
    bridge.WEB_SEARCH_ENABLED = True
    logs = []
    stats = []
    prompt_inputs = []
    sent = []

    class ProviderService:
        def search(self, request):
            return bridge.search_service.SearchResponse(
                ok=False,
                error_type="authentication_required",
            )

    bridge.WEB_SEARCH_SERVICE = ProviderService()
    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: stats.append({"stat": stat, **fields}),
    )

    def fake_build_prompt(event, user_text, media_context, external_search_context):
        prompt_inputs.append(external_search_context)
        return f"最终提示：{external_search_context}"

    def fake_generate(prompt, group_id=None, strong=False):
        assert "搜索失败或没有可用结果" in prompt
        return {"ok": True, "generation_failed": False, "reply": "这条目前还核实不了，有官方链接的话我可以帮你一起看。"}

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "build_prompt", fake_build_prompt)
    monkeypatch.setattr(bridge, "generate_direct_reply", fake_generate)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    event = make_at_event(text="Esti 查一下今天最新官宣", user_id=3, message_id=551)

    result = asyncio.run(bridge.process_direct_reply_intent(
        975688631,
        {"kind": "direct", "event": event, "user_text": "Esti 查一下今天最新官宣", "trigger": "at"},
    ))

    assert result["replied"] is True
    assert len(prompt_inputs) == 1
    assert "API" not in prompt_inputs[0]
    assert "注册" not in prompt_inputs[0]
    assert sent == [(975688631, "[CQ:reply,id=551]这条目前还核实不了，有官方链接的话我可以帮你一起看。")]
    search_log = next(event for event in logs if event.get("type") == "web_search_result")
    search_stat = next(event for event in stats if event.get("stat") == "web_search_result")
    assert search_log["error_type"] == "authentication_required"
    assert search_stat["error_type"] == "authentication_required"


def test_direct_search_output_is_naturalized_and_traces_one_real_source(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    sent = []
    real_evidence = bridge.search_service.SearchEvidence(
        "Project 年报",
        "https://project.example/report/annual?utm_source=test#detail",
        "Project 最新营收为 123 亿元。",
        page_fetched=True,
    )

    async def fake_search(group_id, user_text):
        return {
            "status": "ok",
            "duration_ms": 1,
            "decision": bridge.search_service.SearchDecision("search", "high_risk_metric", user_text),
            "response": bridge.search_service.SearchResponse(ok=True, results=(real_evidence,)),
            "assessment": bridge.search_service.EvidenceAssessment("sufficient", "adequate_evidence"),
            "followup_attempted": False,
            "trace_candidate_indices": (0,),
            "context": "bounded evidence",
        }

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "orchestrate_direct_search", fake_search)
    monkeypatch.setattr(bridge, "build_prompt", lambda *_args, **_kwargs: "prompt")
    monkeypatch.setattr(
        bridge,
        "generate_direct_reply",
        lambda *_args, **_kwargs: {
            "ok": True,
            "generation_failed": False,
            "reply": "根据搜索结果，[S1] 最新营收是 123 亿元。\n来源：https://invented.example/a",
        },
    )
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    event = make_at_event(text="Esti Project 最新营收和原文链接", user_id=3, message_id=551)

    result = asyncio.run(bridge.process_direct_reply_intent(
        975688631,
        {"kind": "direct", "event": event, "user_text": "Project 最新营收和原文链接", "trigger": "at"},
    ))

    assert result["replied"] is True
    assert len(sent) == 1
    outbound = sent[0][1]
    assert outbound.startswith("[CQ:reply,id=551]最新营收是 123 亿元。")
    assert outbound.count("https://") == 1
    assert "https://project.example/report/annual" in outbound
    assert "invented.example" not in outbound
    assert "[S1]" not in outbound


def test_direct_search_total_cap_includes_reply_prefix_and_complete_trace(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.DIRECT_MAX_OUTPUT_CHARS = 120
    bridge.REPLY_PREFIX = "Esti: "
    sent = []
    real_evidence = bridge.search_service.SearchEvidence(
        "Project 年报",
        "https://project.example/report/annual?utm_source=test#detail",
        "Project 最新营收为 123 亿元。",
        page_fetched=True,
        original_source=True,
    )

    async def fake_search(group_id, user_text):
        return {
            "status": "ok",
            "duration_ms": 1,
            "decision": bridge.search_service.SearchDecision("search", "high_risk_metric", user_text),
            "response": bridge.search_service.SearchResponse(ok=True, results=(real_evidence,)),
            "assessment": bridge.search_service.EvidenceAssessment("sufficient", "adequate_evidence"),
            "context": "bounded evidence",
        }

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "orchestrate_direct_search", fake_search)
    monkeypatch.setattr(bridge, "build_prompt", lambda *_args, **_kwargs: "prompt")
    monkeypatch.setattr(
        bridge,
        "generate_direct_reply",
        lambda *_args, **_kwargs: {
            "ok": True,
            "generation_failed": False,
            "reply": "最新营收是 123 亿元。" + ("这部分是很长的补充说明。" * 20),
        },
    )
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    event = make_at_event(text="Esti Project 最新营收", user_id=3, message_id=552)

    result = asyncio.run(bridge.process_direct_reply_intent(
        975688631,
        {"kind": "direct", "event": event, "user_text": "Project 最新营收", "trigger": "at"},
    ))

    assert result["replied"] is True
    outbound = sent[0][1]
    assert len(outbound) <= 120
    assert outbound.startswith("[CQ:reply,id=552]Esti: ")
    assert outbound.count("https://") == 1
    assert outbound.endswith("https://project.example/report/annual")


def test_search_envelope_drops_oversized_decoration_instead_of_empty_answer(monkeypatch):
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, "REPLY_PREFIX", "very-long-prefix")

    prefix, reply_segment, body_budget = bridge.search_reply_visible_envelope(
        {"message_id": "an-even-longer-message-id"},
        route="direct",
        total_max_chars=8,
    )

    assert prefix == ""
    assert reply_segment == ""
    assert body_budget == 8


def test_non_search_direct_output_is_not_rewritten_by_search_policy(monkeypatch):
    bridge = load_bridge_module()
    stats = []
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *args, **kwargs: stats.append((args, kwargs)))
    original = "根据搜索结果这个梗当反讽用还挺自然"

    result = bridge.naturalize_search_backed_reply(
        original,
        user_text="你觉得这个梗呢",
        search_result={"status": "not_required"},
        route="direct",
        max_chars=450,
    )

    assert result == original
    assert stats == []


def test_direct_send_failure_log_does_not_include_response_or_reply_text(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    logs = []

    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))
    monkeypatch.setattr(bridge, "generate_text_raw", lambda prompt, group_id=None, use_context=True, purpose="unknown": "PRIVATE MODEL REPLY")

    async def fake_send_rate_limited(group_id, message, once=False):
        return {"status_code": 500, "text": "SECRET PROVIDER RESPONSE BODY", "error": "send_failed"}, False

    monkeypatch.setattr(bridge, "send_group_msg_rate_limited", fake_send_rate_limited)
    event = make_at_event(text="Esti send fail", user_id=3, message_id=502)

    result = asyncio.run(bridge.process_direct_reply_intent(975688631, {"kind": "direct", "event": event, "user_text": "Esti send fail", "trigger": "at"}))

    assert result["error"] == "send_failed"
    rendered = repr(logs)
    assert "PRIVATE MODEL REPLY" not in rendered
    assert "SECRET PROVIDER RESPONSE BODY" not in rendered
    failure_log = next(item for item in logs if item.get("type") == "direct_reply_send_failed")
    assert failure_log["error"] == "send_failed"
    assert failure_log["status_code"] == 500
    assert "response" not in failure_log


def test_compatible_generate_text_raw_typeerror_is_not_masked(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    logs = []
    sent = []

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, purpose="unknown"):
        raise TypeError("internal purpose processing failed")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))
    event = make_at_event(text="Esti 内部异常", user_id=1, message_id=307)

    result = asyncio.run(bridge.process_direct_reply_intent(975688631, {"kind": "direct", "event": event, "user_text": "Esti 内部异常", "trigger": "at"}))

    assert result["generation_failed"] is True
    assert result["failure_notice_sent"] is True
    assert any(item.get("type") == "direct_reply_error" and item.get("error") == "TypeError" for item in logs)
    assert sent == [(975688631, "[CQ:reply,id=307][CQ:at,qq=1] 没有油烧了谁给我加加油")]


def test_slow_group_direct_worker_does_not_block_other_group_direct_send(monkeypatch):
    import threading

    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.ALLOWED_GROUP_IDS = {975805598, 1079839771}
    release_group_a = threading.Event()
    group_a_started = threading.Event()
    sent = []

    def fake_run_direct(prompt, group_id=None, use_context=True, purpose="unknown", strong=False):
        if group_id == 975805598:
            group_a_started.set()
            release_group_a.wait(1.0)
            return "A回答"
        return "B回答"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_direct_text_raw", fake_run_direct)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two_groups():
        group_a_task = asyncio.create_task(
            bridge.onebot_event(FakeRequest(make_at_event(group_id=975805598, text="Esti A慢问题", user_id=1, message_id=9101)))
        )
        try:
            await asyncio.to_thread(group_a_started.wait, 0.5)
            assert group_a_started.is_set()
            group_b = await bridge.onebot_event(FakeRequest(make_at_event(group_id=1079839771, text="Esti B问题", user_id=2, message_id=9201)))

            group_b_timeout = False
            try:
                group_b_worker = bridge._reply_workers_by_group.get(1079839771)
                assert group_b_worker is not None
                await asyncio.wait_for(asyncio.shield(group_b_worker), timeout=0.5)
            except asyncio.TimeoutError:
                group_b_timeout = True
            sent_before_release = list(sent)
            if group_b_timeout:
                raise AssertionError("group B direct worker did not drain while group A generation was blocked")
            return group_b, sent_before_release
        finally:
            release_group_a.set()
            await group_a_task
            await asyncio.wait_for(bridge.wait_reply_worker(975805598), timeout=1.0)
            if 1079839771 in bridge._reply_workers_by_group:
                await asyncio.wait_for(bridge.wait_reply_worker(1079839771), timeout=1.0)

    group_b, sent_before_release = asyncio.run(run_two_groups())

    assert group_b["queued"] is True
    assert sent_before_release == [(1079839771, "[CQ:reply,id=9201]B回答")]
    assert sent == [(1079839771, "[CQ:reply,id=9201]B回答"), (975805598, "[CQ:reply,id=9101]A回答")]


def test_group_worker_generation_and_send_failure_does_not_stop_other_group_drain(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.ALLOWED_GROUP_IDS = {975805598, 1079839771}
    calls = []
    sent = []

    def fake_run_direct(prompt, group_id=None, use_context=True, purpose="unknown", strong=False):
        calls.append((group_id, purpose))
        if group_id == 975805598 and purpose == "direct_reply":
            raise RuntimeError("group A generation failed")
        return "B回答"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        if group_id == 975805598:
            return {"status_code": 500, "error": "send_failed"}
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_direct_text_raw", fake_run_direct)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two_groups():
        results = await asyncio.gather(
            bridge.onebot_event(FakeRequest(make_at_event(group_id=975805598, text="Esti A失败", user_id=1, message_id=9301))),
            bridge.onebot_event(FakeRequest(make_at_event(group_id=1079839771, text="Esti B正常", user_id=2, message_id=9401))),
        )
        await asyncio.gather(
            bridge.wait_reply_worker(975805598),
            bridge.wait_reply_worker(1079839771),
        )
        return results

    results = asyncio.run(run_two_groups())

    assert all(result["queued"] is True for result in results)
    assert (1079839771, "[CQ:reply,id=9401]B回答") in sent
    assert any(group_id == 975805598 and "没有油烧了谁给我加加油" in message for group_id, message in sent)
    assert bridge.reply_queue_size(1079839771) == 0
    assert bridge.reply_worker_idle(1079839771) is True



def test_direct_reply_empty_model_output_sends_visible_failure_notice(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    sent = []

    monkeypatch.setattr(bridge, "generate_text_raw", lambda prompt, group_id=None, use_context=True, **kwargs: "")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    event = make_at_event(text="Esti 空输出问题", user_id=1, message_id=301)

    result = asyncio.run(bridge.process_direct_reply_intent(975688631, {"kind": "direct", "event": event, "user_text": "Esti 空输出问题", "trigger": "at"}))

    assert result["replied"] is False
    assert result["generation_failed"] is True
    assert result["failure_notice_sent"] is True
    assert result["error"] == "direct_model_empty"
    assert sent == [(975688631, "[CQ:reply,id=301][CQ:at,qq=1] 没有油烧了谁给我加加油")]
    assert "机器人，正在生成回复" not in bridge.format_recent_context(975688631)


def test_direct_reply_empty_first_output_retries_without_context(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    calls = []
    outputs = iter(["", "重试后回答"])
    sent = []

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, purpose="unknown"):
        calls.append({"prompt": prompt, "group_id": group_id, "use_context": use_context, "purpose": purpose})
        return next(outputs)

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    event = make_at_event(text="Esti 空输出后重试", user_id=1, message_id=304)

    result = asyncio.run(bridge.process_direct_reply_intent(975688631, {"kind": "direct", "event": event, "user_text": "Esti 空输出后重试", "trigger": "at"}))

    assert result["replied"] is True
    assert result.get("generation_failed") is not True
    assert len(calls) == 2
    assert calls[0]["purpose"] == "direct_reply"
    assert calls[0]["use_context"] is True
    assert calls[1]["purpose"] == "direct_reply_retry"
    assert calls[1]["use_context"] is False
    assert "必须输出一条" in calls[1]["prompt"]
    assert sent == [(975688631, "[CQ:reply,id=304]重试后回答")]


def test_direct_reply_fallback_like_successful_output_is_not_suppressed(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    sent = []

    monkeypatch.setattr(bridge, "generate_text_raw", lambda prompt, group_id=None, use_context=True, **kwargs: "这下没处理好 先缓一下")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    event = make_at_event(text="Esti fallback 问题", user_id=1, message_id=302)

    result = asyncio.run(bridge.process_direct_reply_intent(975688631, {"kind": "direct", "event": event, "user_text": "Esti fallback 问题", "trigger": "at"}))

    assert result["replied"] is True
    assert sent == [(975688631, "[CQ:reply,id=302]这下没处理好 先缓一下")]


def test_direct_reply_same_as_recent_bot_wording_is_not_suppressed(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    sent = []

    bridge.remember_bot_reply(975688631, "这群今天像集体低电量", 3975680980)
    monkeypatch.setattr(bridge, "generate_text_raw", lambda prompt, group_id=None, use_context=True, **kwargs: "这群今天像集体低电量")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    event = make_at_event(text="Esti 刚才那句再说一下", user_id=1, message_id=303)

    result = asyncio.run(bridge.process_direct_reply_intent(975688631, {"kind": "direct", "event": event, "user_text": "Esti 刚才那句再说一下", "trigger": "at"}))

    assert result["replied"] is True
    assert sent == [(975688631, "[CQ:reply,id=303]这群今天像集体低电量")]


def test_failed_direct_reply_generation_drains_next_queued_reply(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    outputs = iter(["", "", "恢复后的回答"])
    calls = []
    sent = []

    def fake_generate_text_raw(prompt, group_id=None, use_context=True, purpose="unknown"):
        calls.append({"prompt": prompt, "use_context": use_context, "purpose": purpose})
        return next(outputs)

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "generate_text_raw", fake_generate_text_raw)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two():
        first = await bridge.onebot_event(FakeRequest(make_at_event(text="Esti 会空的问题", user_id=1, message_id=811)))
        second = await bridge.onebot_event(FakeRequest(make_at_event(text="Esti 后续问题", user_id=2, message_id=812)))
        await bridge.wait_reply_worker(975688631)
        return first, second

    first, second = asyncio.run(run_two())

    assert first["queued"] is True
    assert second["queued"] is True
    assert len(calls) == 3
    assert calls[0]["purpose"] == "direct_reply"
    assert calls[1]["purpose"] == "direct_reply_retry"
    assert calls[1]["use_context"] is False
    assert calls[2]["purpose"] == "direct_reply"
    assert sent == [(975688631, "[CQ:reply,id=811][CQ:at,qq=1] 没有油烧了谁给我加加油"), (975688631, "[CQ:reply,id=812]恢复后的回答")]


def test_repeated_direct_generation_failures_are_not_duplicate_suppressed(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    sent = []

    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two():
        await asyncio.gather(
            bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第一个失败", user_id=1, message_id=901))),
            bridge.onebot_event(FakeRequest(make_at_event(text="Esti 第二个失败", user_id=2, message_id=902))),
        )
        await bridge.wait_reply_worker(975688631)

    asyncio.run(run_two())

    assert sent == [
        (975688631, "[CQ:reply,id=901][CQ:at,qq=1] 没有油烧了谁给我加加油"),
        (975688631, "[CQ:reply,id=902][CQ:at,qq=2] 没有油烧了谁给我加加油"),
    ]


def test_direct_priority_drains_before_proactive_backlog(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    sent = []

    bridge.PROACTIVE_TRIGGER_THRESHOLD = 0.0
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "直接回答")
    monkeypatch.setattr(bridge, "run_proactive_reply", lambda event, reasons, external_search_context="": f"主动回答 {event.get('user_id')}")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)
    bridge.enqueue_reply_intent(975688631, {"kind": "proactive", "event": make_at_event(user_id=10, message_id=10), "proactive": {"score": 20, "reasons": ["hot"]}})
    bridge.enqueue_reply_intent(975688631, {"kind": "direct", "event": make_at_event(user_id=1, message_id=11), "user_text": "Esti 直接问题", "trigger": "at"})

    asyncio.run(bridge.process_reply_intent(975688631, {"kind": "direct"}))
    asyncio.run(bridge.process_reply_intent(975688631, {"kind": "proactive"}))

    assert sent == [(975688631, "[CQ:reply,id=11]直接回答"), (975688631, "主动回答 10")]




def test_proactive_generation_skips_when_direct_is_pending(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    calls = []

    monkeypatch.setattr(bridge, "run_proactive_reply", lambda event, reasons, external_search_context="": calls.append((event, reasons)) or "不该生成")
    bridge.enqueue_reply_intent(
        975688631,
        {"kind": "direct", "event": make_at_event(user_id=1, message_id=7101), "user_text": "Esti 直接问题", "trigger": "at"},
    )
    proactive_event = make_at_event(text="普通热闹话题", user_id=2, message_id=7102)

    result = asyncio.run(
        bridge.process_proactive_reply_intent(
            975688631,
            {"kind": "proactive", "event": proactive_event, "proactive": {"should_trigger": True, "score": 99, "reasons": ["hot"]}},
        )
    )

    assert result["ignored"] == "direct_pending"
    assert calls == []


def test_proactive_generation_skips_stale_queue_item(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.PROACTIVE_QUEUE_MAX_AGE_SECONDS = 10.0
    calls = []

    monkeypatch.setattr(bridge, "run_proactive_reply", lambda event, reasons, external_search_context="": calls.append((event, reasons)) or "不该生成")
    now = bridge.runtime_now()
    event = make_at_event(text="旧主动话题", user_id=3, message_id=7103)

    result = asyncio.run(
        bridge.process_proactive_reply_intent(
            975688631,
            {
                "kind": "proactive",
                "event": event,
                "proactive": {"should_trigger": True, "score": 99, "reasons": ["hot"]},
                "_perf_enqueued_at": now - 11.0,
            },
        )
    )

    assert result["ignored"] == "stale"
    assert calls == []


def test_send_group_msg_rate_limited_serializes_same_group_concurrent_sends(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 2.0
    bridge._last_reply_at_by_group[1] = 100.0
    now = {"value": 101.0}
    sleeps = []
    sent = []

    monkeypatch.setattr(bridge.time, "time", lambda: now["value"])

    async def fake_sleep(delay):
        sleeps.append(delay)
        now["value"] += delay

    async def fake_send(group_id, message):
        sent.append((group_id, message, now["value"]))
        return {"status": "ok", "retcode": 0}

    monkeypatch.setattr(bridge.asyncio, "sleep", fake_sleep)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two():
        return await asyncio.gather(
            bridge.send_group_msg_rate_limited(1, "one"),
            bridge.send_group_msg_rate_limited(1, "two"),
        )

    results = asyncio.run(run_two())

    assert results == [({"status": "ok", "retcode": 0}, False), ({"status": "ok", "retcode": 0}, False)]
    assert sleeps == [1.0, 2.0]
    assert sent == [(1, "one", 102.0), (1, "two", 104.0)]


def test_send_group_msg_rate_limited_does_not_share_cooldown_between_groups(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 2.0
    now = {"value": 100.0}
    sleeps = []
    sent = []

    monkeypatch.setattr(bridge.time, "time", lambda: now["value"])

    async def fake_sleep(delay):
        sleeps.append(delay)
        now["value"] += delay

    async def fake_send(group_id, message):
        sent.append((group_id, message, now["value"]))
        return {"status": "ok", "retcode": 0}

    monkeypatch.setattr(bridge.asyncio, "sleep", fake_sleep)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two():
        first = await bridge.send_group_msg_rate_limited(1, "one")
        second = await bridge.send_group_msg_rate_limited(2, "two")
        return first, second

    results = asyncio.run(run_two())

    assert results == (({"status": "ok", "retcode": 0}, False), ({"status": "ok", "retcode": 0}, False))
    assert sleeps == []
    assert sent == [(1, "one", 100.0), (2, "two", 100.0)]


def test_send_group_msg_rate_limited_blocked_group_does_not_block_other_group(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0.0
    release_group_a = asyncio.Event()
    sent = []

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        if group_id == 1:
            await release_group_a.wait()
        return {"status": "ok", "retcode": 0}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two_groups():
        group_a_task = asyncio.create_task(bridge.send_group_msg_rate_limited(1, "one"))
        await asyncio.sleep(0)
        group_b = await asyncio.wait_for(bridge.send_group_msg_rate_limited(2, "two"), timeout=0.2)
        assert not group_a_task.done()
        release_group_a.set()
        group_a = await asyncio.wait_for(group_a_task, timeout=0.2)
        return group_a, group_b

    group_a, group_b = asyncio.run(run_two_groups())

    assert group_a == ({"status": "ok", "retcode": 0}, False)
    assert group_b == ({"status": "ok", "retcode": 0}, False)
    assert sent == [(1, "one"), (2, "two")]


def test_send_group_msg_exception_log_does_not_include_url_token_or_message(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.ONEBOT_HTTP_URL = "https://secret-onebot.example.test/api"
    bridge.ONEBOT_ACCESS_TOKEN = "SECRET_ACCESS_TOKEN"
    logs = []

    async def failing_send_group_msg(*args, **kwargs):
        raise RuntimeError("SECRET_ACCESS_TOKEN https://secret-onebot.example.test/api private message")

    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))
    monkeypatch.setattr(bridge.outbound, "send_group_msg", failing_send_group_msg)

    data = asyncio.run(bridge.send_group_msg(975688631, "PRIVATE OUTBOUND MESSAGE"))

    assert data == {"error": "RuntimeError"}
    rendered = repr(logs)
    assert "SECRET_ACCESS_TOKEN" not in rendered
    assert "secret-onebot.example.test" not in rendered
    assert "PRIVATE OUTBOUND MESSAGE" not in rendered
    assert "private message" not in rendered




def test_direct_strong_model_profile_applies_to_reply_to_bot_and_media_only(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.RUNTIME_STATS_ENABLED = True
    bridge.PERF_OBS_ENABLED = True
    bridge.DIRECT_STRONG_MODEL_ALIAS = "secret-strong-direct-model"
    calls = []
    stats = []
    sent = []

    def fake_run_direct(prompt, group_id=None, use_context=True, purpose="unknown", strong=False):
        calls.append({"group_id": group_id, "purpose": purpose, "use_context": use_context, "strong": strong})
        return f"回答{len(calls)}"

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))
    monkeypatch.setattr(bridge, "generate_direct_text_raw", fake_run_direct)
    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    standard_event = make_at_event(text="Esti 普通直接问题", user_id=1, message_id=610)
    reply_event = make_at_event(text="回复机器人", user_id=2, message_id=611)
    reply_event["message"] = [
        {"type": "reply", "data": {"qq": str(reply_event["self_id"]), "id": "previous-bot-message"}},
        {"type": "at", "data": {"qq": str(reply_event["self_id"])}},
        {"type": "text", "data": {"text": "回复机器人"}},
    ]
    media_event = make_at_event(text="Esti 看图", user_id=3, message_id=612)
    media_event["message"].append({"type": "image", "data": {"file": "opaque-file-id", "url": "https://image-secret.example/pic.png"}})

    async def run_three():
        await bridge.process_direct_reply_intent(975688631, {"kind": "direct", "event": standard_event, "user_text": "Esti 普通直接问题", "trigger": "at"})
        await bridge.process_direct_reply_intent(975688631, {"kind": "direct", "event": reply_event, "user_text": "回复机器人", "trigger": "at"})
        await bridge.process_direct_reply_intent(
            975688631,
            {
                "kind": "direct",
                "event": media_event,
                "user_text": "Esti 看图",
                "trigger": "at",
                "media_context": "（当前消息没有图片识别结果）",
            },
        )

    asyncio.run(run_three())

    assert [call["strong"] for call in calls] == [False, True, True]
    assert sent == [
        (975688631, "[CQ:reply,id=610]回答1"),
        (975688631, "[CQ:reply,id=611]回答2"),
        (975688631, "[CQ:reply,id=612]回答3"),
    ]
    direct_results = [item for item in stats if item["stat"] == "direct_reply_result"]
    assert [item["direct_model_profile"] for item in direct_results] == ["standard", "strong", "strong"]
    assert [item["direct_model_override"] for item in direct_results] == [False, True, True]
    rendered_stats = repr(direct_results)
    assert "secret-strong-direct-model" not in rendered_stats
    assert "image-secret.example" not in rendered_stats


def test_direct_reply_emits_content_safe_performance_stats(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.RUNTIME_STATS_ENABLED = True
    bridge.PERF_OBS_ENABLED = True
    stats = []
    sent = []

    monkeypatch.setattr(bridge, "runtime_stat", lambda stat, **fields: stats.append({"stat": stat, **fields}))
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: "性能观测回答")

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_once():
        result = await bridge.onebot_event(FakeRequest(make_at_event(text="Esti SECRET_CHAT_TEXT_123", user_id=77, message_id=777)))
        await bridge.wait_reply_worker(975688631)
        return result

    result = asyncio.run(run_once())

    assert result["queued"] is True
    assert sent == [(975688631, "[CQ:reply,id=777]性能观测回答")]
    names = {item["stat"] for item in stats}
    assert "interaction_received" in names
    assert "route_decision" in names
    assert "queue_event" in names
    assert "reply_intent_dequeued" in names
    assert "send_group_msg_rate_limited" in names
    assert "direct_reply_result" in names
    rendered = repr(stats)
    assert "SECRET_CHAT_TEXT_123" not in rendered
    direct_result = next(item for item in stats if item["stat"] == "direct_reply_result")
    assert direct_result["interaction_id"]
    assert direct_result["queue_wait_ms"] >= 0
    assert direct_result["e2e_ms"] >= 0


def test_send_group_msg_once_suppresses_concurrent_duplicate_inflight(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    release = asyncio.Event()
    sent = []

    async def fake_send(group_id, message):
        sent.append((group_id, message))
        await release.wait()
        return {"status": "ok", "retcode": 0}

    monkeypatch.setattr(bridge, "send_group_msg", fake_send)

    async def run_two():
        first_task = asyncio.create_task(bridge.send_group_msg_once(1, "重复消息"))
        await asyncio.sleep(0)
        second_task = asyncio.create_task(bridge.send_group_msg_once(1, "重复 消息"))
        await asyncio.sleep(0)
        release.set()
        return await asyncio.gather(first_task, second_task)

    first, second = asyncio.run(run_two())

    assert first == ({"status": "ok", "retcode": 0}, False)
    assert second == ({"ok": True, "suppressed": "duplicate_outbound"}, True)
    assert sent == [(1, "重复消息")]


def test_execute_route_action_schedules_reply_worker(monkeypatch):
    bridge = load_bridge_module()
    calls = []

    monkeypatch.setattr(bridge, "ensure_reply_worker", lambda group_id: calls.append(group_id) or {"ok": True, "queued": True, "worker": "scheduled"})

    result = asyncio.run(bridge.execute_route_action({"kind": "process_reply_intent", "group_id": 123, "intent": {"kind": "direct"}}))

    assert result == {"ok": True, "queued": True, "worker": "scheduled"}
    assert calls == [123]


def test_execute_route_action_returns_non_process_action_unchanged():
    bridge = load_bridge_module()
    action = {"ok": True, "ignored": "not_at_me"}

    assert asyncio.run(bridge.execute_route_action(action)) is action


def test_pending_bot_reply_context_is_replaced_after_success():
    bridge = load_bridge_module()
    configure_bridge(bridge)

    bridge.remember_message(make_at_event(text="Esti 第一个问题", user_id=1, message_id=301))
    bridge.remember_bot_pending_reply(975688631, "Esti 第一个问题", 3975680980)
    pending_context = bridge.format_recent_context(975688631)

    assert "机器人，正在生成回复" in pending_context
    assert "正在处理：Esti 第一个问题" in pending_context

    bridge.replace_last_bot_pending_reply(975688631, "第一个回答", 3975680980)
    final_context = bridge.format_recent_context(975688631)

    assert "机器人，正在生成回复" not in final_context
    assert "正在处理：Esti 第一个问题" not in final_context
    assert "发言人：Esti（QQ: 3975680980，机器人）" in final_context
    assert "内容：第一个回答" in final_context
