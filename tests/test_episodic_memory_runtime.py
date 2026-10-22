from __future__ import annotations

import asyncio
from pathlib import Path

import bridge
from qq_hermes_bridge import chat_archive, episodic_memory_outcome_projector, episodic_memory_projector, episodic_memory_runtime


GROUP_ID = 101


class FakeRequest:
    headers: dict[str, str] = {}

    def __init__(self, payload: dict[str, object]):
        self.payload = payload

    async def json(self) -> dict[str, object]:
        return self.payload


def event(
    text: object,
    *,
    message_id: int = 8_800_001,
    user_id: int = 201,
) -> dict[str, object]:
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": GROUP_ID,
        "user_id": user_id,
        "self_id": 999,
        "message_id": message_id,
        "time": 1_800_000_000,
        "message": text,
        "sender": {"nickname": "Invented member"},
    }


def settings(
    *,
    learning: bool = False,
    reconciliation: bool = False,
    projection: bool = False,
    outcome_projector: bool = False,
):
    return episodic_memory_runtime.load_episodic_memory_settings(
        {
            "EPISODIC_MEMORY_LEARNING_ENABLED": str(learning).lower(),
            "EPISODIC_MEMORY_RECONCILIATION_ENABLED": (
                str(reconciliation).lower()
            ),
            "EPISODIC_MEMORY_PROJECTION_ENABLED": str(projection).lower(),
            "EPISODIC_MEMORY_OUTCOME_PROJECTOR_ENABLED": (
                str(outcome_projector).lower()
            ),
            "EPISODIC_MEMORY_ALLOWED_GROUP_IDS": str(GROUP_ID),
        },
        allowed_group_ids={GROUP_ID},
    )


def test_disabled_learning_does_not_initialize_service(monkeypatch) -> None:
    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", settings())
    monkeypatch.setattr(
        bridge,
        "episodic_memory_service_runtime",
        lambda: (_ for _ in ()).throw(AssertionError("service must stay lazy")),
    )
    assert bridge.schedule_episodic_memory_learning(event("普通消息"), "普通消息") == "disabled"


def test_learning_filters_commands_self_echo_and_credentials(monkeypatch) -> None:
    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", settings(learning=True))
    monkeypatch.setattr(
        bridge,
        "episodic_memory_service_runtime",
        lambda: (_ for _ in ()).throw(AssertionError("filtered input must not initialize")),
    )

    assert bridge.schedule_episodic_memory_learning(event("/context"), "/context") == "filtered"
    assert bridge.schedule_episodic_memory_learning(
        event("普通消息", user_id=999), "普通消息"
    ) == "filtered"
    secret = "api_key=sk-invented-only-123456789"
    assert bridge.schedule_episodic_memory_learning(event(secret), secret) == "filtered"


def test_learning_builds_one_private_candidate_with_explicit_anchor(monkeypatch) -> None:
    current = event(
        [
            {"type": "reply", "data": {"id": "quoted-1"}},
            {"type": "text", "data": {"text": "继续处理发布计划"}},
        ]
    )
    captured: list[dict[str, object]] = []

    class FakeService:
        def candidate(self, **values: object) -> object:
            captured.append(values)
            return object()

    class FakeCoordinator:
        def schedule(self, value: object) -> str:
            assert value is not None
            return "queued"

    stats: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", settings(learning=True))
    monkeypatch.setattr(bridge, "episodic_memory_service_runtime", lambda: FakeService())
    monkeypatch.setattr(bridge, "episodic_memory_coordinator_runtime", lambda: FakeCoordinator())
    monkeypatch.setattr(
        bridge,
        "emit_perf_stat",
        lambda stat, **fields: stats.append((stat, fields)),
    )

    assert bridge.schedule_episodic_memory_learning(
        current,
        "继续处理发布计划",
    ) == "queued"
    assert len(captured) == 1
    assert captured[0]["group_id"] == GROUP_ID
    assert captured[0]["turn_id"] == "8800001"
    assert captured[0]["reply_target_id"] == "quoted-1"
    assert captured[0]["segment_types"] == ("reply", "text")
    assert stats[-1] == ("episodic_memory_candidate", {"status": "queued"})


def test_learning_uses_exact_archive_source_for_v2_candidate(monkeypatch) -> None:
    current = event("运行时文本", message_id=8_800_010)
    source = chat_archive.ArchiveRecord(
        ts="2027-01-15T08:00:00+08:00",
        month="2027-01",
        day="2027-01-15",
        direction="inbound",
        group_id=GROUP_ID,
        user_id=201,
        message_id="8800010",
        name="Invented archive member",
        text="归档规范化文本[图片]",
        segment_types=("text", "image"),
    )
    captured: list[dict[str, object]] = []

    class FakeService:
        def candidate(self, **values: object) -> object:
            captured.append(values)
            return object()

    class FakeCoordinator:
        def schedule(self, value: object) -> str:
            assert value is not None
            return "queued"

    monkeypatch.setattr(
        bridge,
        "EPISODIC_MEMORY_SETTINGS",
        settings(learning=True),
    )
    monkeypatch.setattr(bridge, "episodic_memory_service_runtime", lambda: FakeService())
    monkeypatch.setattr(
        bridge, "episodic_memory_coordinator_runtime", lambda: FakeCoordinator()
    )
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *_args, **_kwargs: None)

    assert bridge.schedule_episodic_memory_learning(
        current,
        "运行时文本",
        source,
    ) == "queued"
    assert captured == [
        {
            "group_id": GROUP_ID,
            "turn_id": "8800010",
            "user_id": 201,
            "speaker_label": "Invented archive member",
            "text": "运行时文本",
            "observed_at": 1_799_971_200.0,
            "reply_target_id": "",
            "segment_types": ("text", "image"),
            "source_text": "归档规范化文本[图片]",
            "source_segment_types": ("text", "image"),
        }
    ]


def test_runtime_selects_d11_projector_without_constructing_semantic_generator(
    tmp_path: Path,
    monkeypatch,
) -> None:
    configured = settings(projection=True, outcome_projector=True)
    episodic = bridge.episodic_memory_service.EpisodicMemoryService(
        tmp_path / "groups",
        key_secret=b"invented-runtime-projector-secret",
    )
    archive_config = chat_archive.config_from_values(
        "false",
        "jsonl",
        str(tmp_path / "archives"),
        "12000",
    )
    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", configured)
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_CONFIG", archive_config)
    monkeypatch.setattr(bridge, "_EPISODIC_MEMORY_PROJECTION_SERVICE", None)
    monkeypatch.setattr(
        bridge,
        "episodic_memory_service_runtime",
        lambda: episodic,
    )
    monkeypatch.setattr(
        bridge,
        "_episodic_projection_generate",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("D11 must not construct or call semantic generation")
        ),
    )

    service = bridge.episodic_memory_projection_service_runtime()

    assert type(service._projector) is (
        episodic_memory_outcome_projector.OutcomeAnchoredExtractiveEpisodeProjector
    )


def test_projection_generator_uses_one_primary_attempt_and_no_fallback(
    monkeypatch,
) -> None:
    calls: list[dict[str, object]] = []
    config = object()
    monkeypatch.setattr(
        bridge,
        "EPISODIC_MEMORY_SETTINGS",
        settings(projection=True),
    )
    monkeypatch.setattr(
        bridge,
        "primary_text_http_config_for_group",
        lambda group_id: config if group_id == GROUP_ID else None,
    )
    monkeypatch.setattr(
        bridge,
        "run_text_http_result",
        lambda prompt, **kwargs: (
            calls.append({"prompt": prompt, **kwargs})
            or {"ok": True, "text": "{}"}
        ),
    )
    monkeypatch.setattr(
        bridge,
        "run_model_fallback_result",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("projection must not use fallback")
        ),
    )

    result = bridge._episodic_projection_generate("private projection prompt", GROUP_ID)

    assert result == episodic_memory_projector.ProjectionProviderResult("ok", "{}")
    assert len(calls) == 1
    assert calls[0]["config"] is config
    assert calls[0]["purpose"] == "episodic_projection"
    assert calls[0]["phase"] == "primary"
    assert calls[0]["timeout_s"] == 15
    assert calls[0]["max_reply_chars"] == 12_000


def test_multiple_reply_anchors_fail_closed_to_no_anchor() -> None:
    current = event(
        [
            {"type": "reply", "data": {"id": "quoted-1"}},
            {"type": "reply", "data": {"id": "quoted-2"}},
        ]
    )
    assert bridge.episodic_reply_target_id(current) == ""


def test_onebot_schedules_after_archive_attempt_without_route_change(monkeypatch) -> None:
    current = event("普通群聊消息", message_id=8_800_002)
    order: list[str] = []
    monkeypatch.setattr(bridge, "require_inbound_auth", lambda _request: None)
    monkeypatch.setattr(bridge, "is_allowed_group", lambda _event: True)
    monkeypatch.setattr(bridge, "archive_inbound_event", lambda _event: order.append("archive") or "stored")
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "select_command_action", lambda *_args: None)
    monkeypatch.setattr(
        bridge,
        "schedule_background_fact_learning",
        lambda *_args: order.append("background") or "disabled",
    )
    monkeypatch.setattr(
        bridge,
        "schedule_episodic_memory_learning",
        lambda *_args: order.append("episodic") or "queued",
    )
    monkeypatch.setattr(bridge, "schedule_feedback_for_inbound_event", lambda *_args, **_kwargs: "disabled")
    monkeypatch.setattr(bridge, "should_trigger_direct_reply", lambda _event: False)
    monkeypatch.setattr(bridge, "observe_session_rhythm_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "remember_message_and_schedule_context_ocr", lambda *_args, **_kwargs: None)
    expected = {"ok": True, "ignored": "not_at_me"}
    monkeypatch.setattr(bridge, "select_proactive_route_action", lambda *_args, **_kwargs: expected)

    result = asyncio.run(bridge.onebot_event(FakeRequest(current)))

    assert result is expected
    assert order == ["archive", "background", "episodic"]


def test_archive_failure_prevents_derived_learning(monkeypatch) -> None:
    current = event("普通群聊消息", message_id=8_800_003)
    scheduled: list[str] = []
    monkeypatch.setattr(bridge, "require_inbound_auth", lambda _request: None)
    monkeypatch.setattr(bridge, "is_allowed_group", lambda _event: True)
    monkeypatch.setattr(bridge, "archive_inbound_event", lambda _event: "error")
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "select_command_action", lambda *_args: None)
    monkeypatch.setattr(bridge, "schedule_background_fact_learning", lambda *_args: scheduled.append("background"))
    monkeypatch.setattr(bridge, "schedule_episodic_memory_learning", lambda *_args: scheduled.append("episodic"))
    monkeypatch.setattr(bridge, "schedule_feedback_for_inbound_event", lambda *_args, **_kwargs: "disabled")
    monkeypatch.setattr(bridge, "should_trigger_direct_reply", lambda _event: False)
    monkeypatch.setattr(bridge, "observe_session_rhythm_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "remember_message_and_schedule_context_ocr", lambda *_args, **_kwargs: None)
    expected = {"ok": True, "ignored": "not_at_me"}
    monkeypatch.setattr(bridge, "select_proactive_route_action", lambda *_args, **_kwargs: expected)

    assert asyncio.run(bridge.onebot_event(FakeRequest(current))) is expected
    assert scheduled == []


def test_lifespan_shuts_down_episodic_reconciliation_then_projection_coordinator(
    monkeypatch,
) -> None:
    calls: list[tuple[str, float]] = []

    class FakeCoordinator:
        def __init__(self, owner: str) -> None:
            self.owner = owner

        async def shutdown(self, *, timeout_seconds: float) -> None:
            calls.append((self.owner, timeout_seconds))

    async def noop(*_args: object, **_kwargs: object) -> None:
        return None

    monkeypatch.setattr(bridge, "_BACKGROUND_FACT_COORDINATOR", None)
    monkeypatch.setattr(
        bridge, "_EPISODIC_MEMORY_COORDINATOR", FakeCoordinator("structural")
    )
    monkeypatch.setattr(
        bridge,
        "_EPISODIC_MEMORY_RECONCILIATION_COORDINATOR",
        FakeCoordinator("reconciliation"),
    )
    monkeypatch.setattr(
        bridge,
        "_EPISODIC_MEMORY_PROJECTION_COORDINATOR",
        FakeCoordinator("projection"),
    )
    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", settings())
    monkeypatch.setattr(bridge, "warm_style_learning_cards", noop)
    monkeypatch.setattr(bridge, "warm_local_ocr_runtime", noop)
    monkeypatch.setattr(bridge, "wait_ocr_semantic_tasks", noop)
    monkeypatch.setattr(bridge, "wait_feedback_learning_tasks", noop)
    monkeypatch.setattr(bridge, "wait_style_learning_tasks", noop)
    monkeypatch.setattr(bridge, "_admin_operation_tasks", set())

    async def scenario() -> None:
        async with bridge.app_lifespan(bridge.app):
            pass

    asyncio.run(scenario())
    assert calls == [
        ("structural", settings().shutdown_timeout_seconds),
        ("reconciliation", settings().shutdown_timeout_seconds),
        ("projection", settings().shutdown_timeout_seconds),
    ]


def test_lifespan_starts_projection_recovery_without_reconciliation(monkeypatch) -> None:
    calls = []

    class Coordinator:
        async def recover_groups(self, groups):
            calls.append(tuple(groups))

        async def shutdown(self, *, timeout_seconds):
            calls.append("shutdown")

    coordinator = Coordinator()

    async def noop(*_args, **_kwargs):
        pass

    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", settings(projection=True))
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {101, 202})
    monkeypatch.setattr(bridge, "episodic_memory_projection_coordinator_runtime", lambda: coordinator)
    monkeypatch.setattr(bridge, "_EPISODIC_MEMORY_PROJECTION_COORDINATOR", coordinator)
    monkeypatch.setattr(bridge, "_EPISODIC_MEMORY_COORDINATOR", None)
    monkeypatch.setattr(bridge, "_EPISODIC_MEMORY_RECONCILIATION_COORDINATOR", None)
    monkeypatch.setattr(bridge, "_BACKGROUND_FACT_COORDINATOR", None)
    monkeypatch.setattr(bridge, "_MEMORY_ORGANIZATION_COORDINATOR", None)
    monkeypatch.setattr(bridge, "start_memory_organization", lambda: None)
    for name in (
        "warm_style_learning_cards", "warm_local_ocr_runtime", "wait_ocr_semantic_tasks",
        "wait_feedback_learning_tasks", "wait_style_learning_tasks",
    ):
        monkeypatch.setattr(bridge, name, noop)
    monkeypatch.setattr(bridge, "_admin_operation_tasks", set())

    async def scenario():
        async with bridge.app_lifespan(bridge.app):
            await asyncio.sleep(0)
            assert calls == [(101, 202)]

    asyncio.run(scenario())
    assert calls == [(101, 202), "shutdown"]


def test_reconciliation_schedule_is_lazy_and_requires_archive_jsonl(monkeypatch) -> None:
    monkeypatch.setattr(
        bridge,
        "EPISODIC_MEMORY_SETTINGS",
        settings(reconciliation=True),
    )
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_CONFIG", chat_archive.ArchiveConfig())
    monkeypatch.setattr(
        bridge,
        "episodic_memory_reconciliation_coordinator_runtime",
        lambda: (_ for _ in ()).throw(AssertionError("must stay lazy")),
    )
    assert bridge.schedule_episodic_memory_reconciliation(GROUP_ID) == "disabled"
