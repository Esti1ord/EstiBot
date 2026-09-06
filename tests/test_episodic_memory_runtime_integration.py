from __future__ import annotations

import asyncio
from pathlib import Path

import bridge
from qq_hermes_bridge import chat_archive, episodic_memory_runtime
from qq_hermes_bridge.episodic_memory_outcome_projector import (
    OutcomeAnchoredExtractiveEpisodeProjector,
)
from qq_hermes_bridge.episodic_memory_projection_service import (
    EpisodicMemoryProjectionCoordinator,
    EpisodicMemoryProjectionService,
)
from qq_hermes_bridge.episodic_memory_contracts import EpisodeLifecycle
from qq_hermes_bridge.episodic_memory_source_reader import (
    EpisodicMemorySourceReader,
    SOURCE_CANDIDATE_VERSION,
)
from qq_hermes_bridge.episodic_memory_service import (
    EpisodicMemoryCoordinator,
    EpisodicMemoryPolicy,
    EpisodicMemoryService,
)


GROUP_ID = 101


class FakeRequest:
    headers: dict[str, str] = {}

    def __init__(self, payload: dict[str, object]):
        self.payload = payload

    async def json(self) -> dict[str, object]:
        return self.payload


def test_accepted_ingress_writes_structure_without_changing_route(
    tmp_path: Path,
    monkeypatch,
) -> None:
    settings = episodic_memory_runtime.load_episodic_memory_settings(
        {
            "EPISODIC_MEMORY_LEARNING_ENABLED": "true",
            "EPISODIC_MEMORY_ALLOWED_GROUP_IDS": str(GROUP_ID),
            "EPISODIC_MEMORY_BATCH_WINDOW_MS": "0",
        },
        allowed_group_ids={GROUP_ID},
    )
    service = EpisodicMemoryService(
        tmp_path,
        key_secret=b"invented-runtime-episode-secret",
        policy=EpisodicMemoryPolicy(batch_window_seconds=0.0),
    )
    coordinator = EpisodicMemoryCoordinator(
        service,
        enabled=True,
        allowed_group_ids=frozenset({GROUP_ID}),
    )
    current = {
        "post_type": "message",
        "message_type": "group",
        "group_id": GROUP_ID,
        "user_id": 201,
        "self_id": 999,
        "message_id": 8_900_001,
        "time": 1_800_000_000,
        "message": "虚构发布计划和回滚安排继续确认",
        "sender": {"nickname": "Invented member"},
    }
    expected = {"ok": True, "ignored": "not_at_me"}
    remote_calls: list[str] = []

    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", settings)
    monkeypatch.setattr(bridge, "episodic_memory_service_runtime", lambda: service)
    monkeypatch.setattr(bridge, "episodic_memory_coordinator_runtime", lambda: coordinator)
    monkeypatch.setattr(bridge, "require_inbound_auth", lambda _request: None)
    monkeypatch.setattr(bridge, "is_allowed_group", lambda _event: True)
    monkeypatch.setattr(bridge, "archive_inbound_event", lambda _event: "stored")
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "select_command_action", lambda *_args: None)
    monkeypatch.setattr(bridge, "schedule_background_fact_learning", lambda *_args: "disabled")
    monkeypatch.setattr(bridge, "schedule_feedback_for_inbound_event", lambda *_args, **_kwargs: "disabled")
    monkeypatch.setattr(bridge, "should_trigger_direct_reply", lambda _event: False)
    monkeypatch.setattr(bridge, "observe_session_rhythm_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "remember_message_and_schedule_context_ocr", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "select_proactive_route_action", lambda *_args, **_kwargs: expected)
    monkeypatch.setattr(
        bridge,
        "generate_text_raw",
        lambda *_args, **_kwargs: remote_calls.append("model") or "forbidden",
    )
    monkeypatch.setattr(
        bridge,
        "send_group_msg",
        lambda *_args, **_kwargs: remote_calls.append("send") or {},
    )

    async def scenario() -> object:
        result = await bridge.onebot_event(FakeRequest(current))
        await coordinator.shutdown(timeout_seconds=1.0)
        return result

    result = asyncio.run(scenario())

    assert result is expected
    assert remote_calls == []
    diagnostics = service.repository_for_group(GROUP_ID).diagnostics()
    assert diagnostics.episode_count == 1
    assert diagnostics.turn_count == 1
    assert diagnostics.item_count == 0


def test_real_archive_ingress_persists_reconstructible_v2_source(
    tmp_path: Path,
    monkeypatch,
) -> None:
    settings = episodic_memory_runtime.load_episodic_memory_settings(
        {
            "EPISODIC_MEMORY_LEARNING_ENABLED": "true",
            "EPISODIC_MEMORY_ALLOWED_GROUP_IDS": str(GROUP_ID),
            "EPISODIC_MEMORY_BATCH_WINDOW_MS": "0",
        },
        allowed_group_ids={GROUP_ID},
    )
    episodic = EpisodicMemoryService(
        tmp_path / "groups",
        key_secret=b"invented-runtime-v2-secret",
        policy=EpisodicMemoryPolicy(batch_window_seconds=0.0),
    )
    coordinator = EpisodicMemoryCoordinator(
        episodic,
        enabled=True,
        allowed_group_ids=frozenset({GROUP_ID}),
    )
    archive_config = chat_archive.config_from_values(
        "true",
        "jsonl",
        str(tmp_path / "archives"),
        "12000",
    )
    archive = chat_archive.ChatArchive(archive_config)
    current = {
        "post_type": "message",
        "message_type": "group",
        "group_id": GROUP_ID,
        "user_id": 201,
        "self_id": 999,
        "message_id": 8_900_011,
        "time": 1_800_000_000,
        "message": [
            {"type": "text", "data": {"text": "虚构发布计划"}},
            {"type": "image", "data": {"url": "https://private.invalid/image"}},
        ],
        "sender": {"nickname": "Invented member"},
    }
    expected = {"ok": True, "ignored": "not_at_me"}

    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", settings)
    monkeypatch.setattr(bridge, "episodic_memory_service_runtime", lambda: episodic)
    monkeypatch.setattr(
        bridge, "episodic_memory_coordinator_runtime", lambda: coordinator
    )
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_CONFIG", archive_config)
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_SERVICE", archive)
    monkeypatch.setattr(bridge, "require_inbound_auth", lambda _request: None)
    monkeypatch.setattr(bridge, "is_allowed_group", lambda _event: True)
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "select_command_action", lambda *_args: None)
    monkeypatch.setattr(
        bridge, "schedule_background_fact_learning", lambda *_args: "disabled"
    )
    monkeypatch.setattr(
        bridge,
        "schedule_feedback_for_inbound_event",
        lambda *_args, **_kwargs: "disabled",
    )
    monkeypatch.setattr(bridge, "should_trigger_direct_reply", lambda _event: False)
    monkeypatch.setattr(
        bridge, "observe_session_rhythm_event", lambda *_args, **_kwargs: None
    )
    monkeypatch.setattr(
        bridge,
        "remember_message_and_schedule_context_ocr",
        lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(
        bridge, "select_proactive_route_action", lambda *_args, **_kwargs: expected
    )

    async def scenario() -> object:
        result = await bridge.onebot_event(FakeRequest(current))
        await coordinator.shutdown(timeout_seconds=1)
        return result

    assert asyncio.run(scenario()) is expected
    repository = episodic.repository_for_group(GROUP_ID)
    private = repository.list_private()
    assert len(private) == 1
    episode_key = str(private[0]["episode_key"])
    details = repository.get_episode_private(episode_key)
    assert details is not None
    assert details["turns"][0]["candidate_version"] == SOURCE_CANDIDATE_VERSION
    assert details["turns"][0]["content_digest"]
    assert repository.transition_episode(
        episode_key,
        EpisodeLifecycle.DORMANT,
        at=1_800_000_001,
    ) == "dormant"
    reader = EpisodicMemorySourceReader(
        archive_config,
        keyer=episodic.opaque_key,
    )
    work = repository.projection_candidates()
    assert len(work) == 1
    source = reader.read(work[0])
    assert source.status == "ok"
    assert source.snapshot is not None
    assert source.snapshot.turns[0].text == "虚构发布计划[图片]"


def test_d11_controlled_write_only_projection_smoke_has_zero_reply_effect(
    tmp_path: Path,
    monkeypatch,
) -> None:
    groups_root = tmp_path / "groups"
    archive_root = tmp_path / "archives"
    archive_config = chat_archive.config_from_values(
        "true",
        "jsonl",
        str(archive_root),
        "12000",
    )
    archive = chat_archive.ChatArchive(archive_config)
    episodic = EpisodicMemoryService(
        groups_root,
        key_secret=b"invented-d11-smoke-secret",
        policy=EpisodicMemoryPolicy(batch_window_seconds=0.0),
    )
    structural = EpisodicMemoryCoordinator(
        episodic,
        enabled=True,
        allowed_group_ids=frozenset({GROUP_ID}),
    )
    current = {
        "post_type": "message",
        "message_type": "group",
        "group_id": GROUP_ID,
        "user_id": 201,
        "self_id": 999,
        "message_id": 8_900_021,
        "time": 1_800_000_000,
        "message": "霁川索引页需要在周五确认吗？",
        "sender": {"nickname": "Invented member"},
    }
    expected = {"ok": True, "ignored": "not_at_me"}
    remote_or_send_calls: list[str] = []

    learning_settings = episodic_memory_runtime.load_episodic_memory_settings(
        {
            "EPISODIC_MEMORY_LEARNING_ENABLED": "true",
            "EPISODIC_MEMORY_PROJECTION_ENABLED": "false",
            "EPISODIC_MEMORY_OUTCOME_PROJECTOR_ENABLED": "true",
            "EPISODIC_MEMORY_ALLOWED_GROUP_IDS": str(GROUP_ID),
            "EPISODIC_MEMORY_BATCH_WINDOW_MS": "0",
        },
        allowed_group_ids={GROUP_ID},
    )
    monkeypatch.setattr(bridge, "EPISODIC_MEMORY_SETTINGS", learning_settings)
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_CONFIG", archive_config)
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_SERVICE", archive)
    monkeypatch.setattr(bridge, "episodic_memory_service_runtime", lambda: episodic)
    monkeypatch.setattr(bridge, "episodic_memory_coordinator_runtime", lambda: structural)
    monkeypatch.setattr(bridge, "require_inbound_auth", lambda _request: None)
    monkeypatch.setattr(bridge, "is_allowed_group", lambda _event: True)
    monkeypatch.setattr(bridge, "content_analysis_log", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "select_command_action", lambda *_args: None)
    monkeypatch.setattr(bridge, "schedule_background_fact_learning", lambda *_args: "disabled")
    monkeypatch.setattr(bridge, "schedule_feedback_for_inbound_event", lambda *_args, **_kwargs: "disabled")
    monkeypatch.setattr(bridge, "should_trigger_direct_reply", lambda _event: False)
    monkeypatch.setattr(bridge, "observe_session_rhythm_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "remember_message_and_schedule_context_ocr", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(bridge, "select_proactive_route_action", lambda *_args, **_kwargs: expected)
    monkeypatch.setattr(
        bridge,
        "run_text_http_result",
        lambda *_args, **_kwargs: remote_or_send_calls.append("model"),
    )
    monkeypatch.setattr(
        bridge,
        "send_group_msg",
        lambda *_args, **_kwargs: remote_or_send_calls.append("send"),
    )

    async def scenario() -> object:
        result = await bridge.onebot_event(FakeRequest(current))
        await structural.shutdown(timeout_seconds=1.0)
        repository = episodic.repository_for_group(GROUP_ID)
        episode_key = str(repository.list_private()[0]["episode_key"])
        assert repository.transition_episode(
            episode_key,
            EpisodeLifecycle.DORMANT,
            at=1_800_000_001,
        ) == "dormant"
        reader = EpisodicMemorySourceReader(
            archive_config,
            keyer=episodic.opaque_key,
        )
        projection = EpisodicMemoryProjectionService(
            episodic,
            reader,
            OutcomeAnchoredExtractiveEpisodeProjector(),
        )
        coordinator = EpisodicMemoryProjectionCoordinator(
            projection,
            enabled=True,
            allowed_group_ids=frozenset({GROUP_ID}),
        )
        assert coordinator.schedule(GROUP_ID) == "queued"
        await coordinator.shutdown(timeout_seconds=1.0)
        return result

    assert asyncio.run(scenario()) is expected
    assert remote_or_send_calls == []
    diagnostics = episodic.repository_for_group(GROUP_ID).diagnostics()
    assert diagnostics.item_count >= 1


def test_stage_c_owners_do_not_import_prompt_provider_or_outbound_modules() -> None:
    for module in (
        "qq_hermes_bridge/episodic_memory_runtime.py",
        "qq_hermes_bridge/episodic_memory_service.py",
    ):
        source = Path(module).read_text(encoding="utf-8")
        for forbidden in (
            "model_client",
            "generation_service",
            "prompt_service",
            "httpx",
            "requests",
            "outbound",
            "onebot",
        ):
            assert forbidden not in source
