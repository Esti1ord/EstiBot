from __future__ import annotations

import asyncio

import bridge
from qq_hermes_bridge import background_facts_contracts, background_facts_runtime


GROUP_ID = 975688631


class FakeRequest:
    headers: dict[str, str] = {}

    def __init__(self, payload: dict[str, object]):
        self.payload = payload

    async def json(self) -> dict[str, object]:
        return self.payload


def event(text: str, *, message_id: int = 8_800_001, user_id: int = 101) -> dict[str, object]:
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": GROUP_ID,
        "user_id": user_id,
        "self_id": 999,
        "message_id": message_id,
        "message": text,
        "sender": {"nickname": "测试群友"},
    }


def settings(*, learning: bool = False, shadow: bool = False, prompt: bool = False):
    return background_facts_runtime.load_background_fact_settings(
        {
            "BACKGROUND_FACT_LEARNING_ENABLED": str(learning).lower(),
            "BACKGROUND_FACT_RETRIEVAL_SHADOW_ENABLED": str(shadow).lower(),
            "BACKGROUND_FACT_PROMPT_ENABLED": str(prompt).lower(),
            "BACKGROUND_FACT_ALLOWED_GROUP_IDS": str(GROUP_ID),
        },
        allowed_group_ids={GROUP_ID},
    )


def test_learning_candidate_filters_commands_self_echo_and_credentials(monkeypatch):
    monkeypatch.setattr(bridge, "BACKGROUND_FACT_SETTINGS", settings(learning=True))
    monkeypatch.setattr(
        bridge,
        "background_fact_service_runtime",
        lambda: (_ for _ in ()).throw(AssertionError("service must not be created")),
    )

    assert bridge.schedule_background_fact_learning(event("/context"), "/context") == "filtered"
    self_event = event("普通消息", user_id=999)
    assert bridge.schedule_background_fact_learning(self_event, "普通消息") == "filtered"
    assert bridge.schedule_background_fact_learning(
        event("api_key=sk-invented-only-123456789"),
        "api_key=sk-invented-only-123456789",
    ) == "filtered"


def test_onebot_learning_is_nonblocking_and_does_not_change_route_result(monkeypatch):
    current = event("普通群聊消息", message_id=8_800_002)
    scheduled: list[tuple[object, object]] = []
    monkeypatch.setattr(bridge, "require_inbound_auth", lambda _req: None)
    monkeypatch.setattr(bridge, "archive_inbound_event", lambda _event: "stored")
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "select_command_action", lambda *_args: None)
    monkeypatch.setattr(
        bridge,
        "schedule_background_fact_learning",
        lambda incoming, text: scheduled.append((incoming, text)) or "queued",
    )
    monkeypatch.setattr(bridge, "schedule_feedback_for_inbound_event", lambda *_args, **_kwargs: "disabled")
    monkeypatch.setattr(bridge, "should_trigger_direct_reply", lambda _event: False)
    monkeypatch.setattr(bridge, "observe_session_rhythm_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "remember_message_and_schedule_context_ocr", lambda *_args, **_kwargs: None)
    expected = {"ok": True, "ignored": "not_at_me"}
    monkeypatch.setattr(bridge, "select_proactive_route_action", lambda *_args, **_kwargs: expected)

    result = asyncio.run(bridge.onebot_event(FakeRequest(current)))

    assert result is expected
    assert scheduled == [(current, "普通群聊消息")]


def test_retrieval_shadow_and_visible_consumption_use_same_typed_bundle(monkeypatch):
    evidence = background_facts_contracts.BackgroundEvidence(
        fact_key="a" * 64,
        text="小甲 喜欢 无糖咖啡",
        kind=background_facts_contracts.FactKind.PREFERENCE,
        source=background_facts_contracts.EvidenceSource.LEARNED_FACT,
        authority=background_facts_contracts.EvidenceAuthority.SYSTEM_INFERRED,
        confidence=0.60,
        freshness=background_facts_contracts.Freshness.ACTIVE,
        support_count=2,
        distinct_speakers=2,
        deletion_key="a" * 64,
    )
    bundle = background_facts_contracts.BackgroundEvidenceBundle(
        status="selected", evidence=(evidence,), candidate_count=1,
        selected_count=1, rendered_chars=len(evidence.text),
    )

    class FakeService:
        def opaque_key(self, *_args: object) -> str:
            return "b" * 40

        def retrieve(self, _query: object):
            return bundle

    stats: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(bridge, "background_fact_service_runtime", lambda: FakeService())
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda stat, **fields: stats.append((stat, fields)))

    monkeypatch.setattr(bridge, "BACKGROUND_FACT_SETTINGS", settings(shadow=True, prompt=False))
    assert bridge.background_fact_context_for_prompt(event("咖啡呢"), "咖啡呢", route="direct") == ""
    assert stats[-1][1]["consumed"] is False
    assert stats[-1][1]["selected_count"] == 1

    monkeypatch.setattr(bridge, "BACKGROUND_FACT_SETTINGS", settings(shadow=True, prompt=True))
    rendered = bridge.background_fact_context_for_prompt(event("咖啡呢"), "咖啡呢", route="direct")
    assert "小甲 喜欢 无糖咖啡" in rendered
    assert "置信度达到 0.60" in rendered
    assert stats[-1][1]["consumed"] is True


def test_retrieval_query_prefers_immutable_conversation_frame_over_mutable_event(monkeypatch):
    source = event("原始消息", user_id=101)
    monkeypatch.setattr(
        bridge,
        "recent_messages_for_group",
        lambda _group_id: [
            {"user_id": 202, "name": "上一位群友", "text": "发布脚本通常周五处理"},
        ],
    )
    intent = {"event": source}
    frame = bridge.build_runtime_conversation_frame(
        intent,
        route=bridge.dialogue_frame.DialogueRoute.DIRECT,
        trigger="at",
        current_user_text="原始消息",
        prompt_user_text="这个发布安排呢",
        search_user_text="搜索投影",
        base_context_text="原始消息",
    )
    assert frame is not None

    captured: list[background_facts_contracts.BackgroundQuery] = []

    class FakeService:
        def opaque_key(self, _group_id: int, _namespace: str, value: object) -> str:
            return f"key-{value}"

        def retrieve(self, query: background_facts_contracts.BackgroundQuery):
            captured.append(query)
            return background_facts_contracts.BackgroundEvidenceBundle.empty()

    mutable = event("后来被修改的文本", user_id=303)
    monkeypatch.setattr(bridge, "background_fact_service_runtime", lambda: FakeService())
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "BACKGROUND_FACT_SETTINGS", settings(shadow=True, prompt=True))

    assert bridge.background_fact_context_for_prompt(
        mutable,
        "后来被修改的文本",
        route="direct",
        frame=frame,
    ) == ""
    assert len(captured) == 1
    assert captured[0].text == "这个发布安排呢"
    assert captured[0].participant_keys == ("key-101",)
    assert "周五" in captured[0].topic_terms


def test_retrieval_rejects_frame_event_group_mismatch_without_query(monkeypatch):
    foreign = event("外群消息")
    foreign["group_id"] = GROUP_ID + 1
    frame = bridge.build_runtime_conversation_frame(
        {"event": foreign},
        route=bridge.dialogue_frame.DialogueRoute.DIRECT,
        trigger="at",
    )
    assert frame is not None

    class FakeService:
        def retrieve(self, _query: object):
            raise AssertionError("cross-group frame must not query a store")

    stats: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(bridge, "background_fact_service_runtime", lambda: FakeService())
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: stats.append((stat, fields)),
    )
    monkeypatch.setattr(bridge, "BACKGROUND_FACT_SETTINGS", settings(shadow=True, prompt=True))

    assert bridge.background_fact_context_for_prompt(
        event("本群消息"),
        "本群消息",
        route="direct",
        frame=frame,
    ) == ""
    assert stats[-1][0] == "background_fact_retrieval"
    assert stats[-1][1]["status"] == "error"
    assert stats[-1][1]["consumed"] is False


def test_disabled_retrieval_does_not_initialize_service(monkeypatch):
    monkeypatch.setattr(bridge, "BACKGROUND_FACT_SETTINGS", settings())
    monkeypatch.setattr(
        bridge,
        "background_fact_service_runtime",
        lambda: (_ for _ in ()).throw(AssertionError("service must not be created")),
    )
    assert bridge.background_fact_context_for_prompt(event("普通消息"), "普通消息", route="direct") == ""
