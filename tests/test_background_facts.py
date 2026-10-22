from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import threading
from pathlib import Path

import pytest

from qq_hermes_bridge import dialogue_frame
from qq_hermes_bridge.background_facts_contracts import (
    BackgroundQuery,
    ClaimPolarity,
    EvidenceSource,
    ExtractionCertainty,
    FactKind,
    FactLifecycle,
    FactObservation,
    Freshness,
    confidence_is_eligible,
    fact_is_eligible,
)
from qq_hermes_bridge.background_facts_adapters import (
    ExistingBackgroundInputs,
    adapt_existing_background,
    merge_evidence_bundles,
    query_from_conversation_frame,
)
from qq_hermes_bridge.background_facts_extractor import (
    SemanticFactExtractor,
    contains_authentication_secret,
    parse_extractor_output,
)
from qq_hermes_bridge.background_facts_replay import (
    BackgroundReplayCase,
    evaluate_background_replay,
)
from qq_hermes_bridge.background_facts_runtime import load_background_fact_settings
from qq_hermes_bridge.background_facts_repository import BackgroundFactRepository
from qq_hermes_bridge.background_facts_service import (
    BackgroundFactCoordinator,
    BackgroundFactPolicy,
    BackgroundFactService,
    render_evidence_bundle,
)


def observation(
    key: str,
    *,
    subject: str = "subject-a",
    subject_text: str = "小甲",
    predicate: str = "喜欢",
    object_text: str = "无糖咖啡",
    speaker: str = "speaker-a",
    at: float = 1_800_000_000.0,
    confidence: float = 0.9,
    certainty: ExtractionCertainty = ExtractionCertainty.EXPLICIT,
    self_claim: bool = False,
    polarity: ClaimPolarity = ClaimPolarity.SUPPORTS,
    correction: bool = False,
    expires_at: float | None = None,
) -> FactObservation:
    return FactObservation(
        observation_key=key,
        subject_key=subject,
        subject_text=subject_text,
        predicate=predicate,
        object_text=object_text,
        kind=FactKind.PREFERENCE,
        polarity=polarity,
        speaker_key=speaker,
        source_turn_key=f"turn-{key}",
        observed_at=at,
        extractor_confidence=confidence,
        certainty=certainty,
        self_claim=self_claim,
        correction=correction,
        extractor_version="test-v1",
        expires_at=expires_at,
    )


def claim_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "source_ref": "s0",
        "subject_ref": "s0",
        "subject_text": "小甲",
        "predicate": "喜欢",
        "object": "无糖咖啡",
        "kind": "preference",
        "polarity": "supports",
        "certainty": "explicit",
        "confidence": 0.9,
        "self_claim": True,
        "correction": False,
    }
    payload.update(overrides)
    return payload


def semantic_service(tmp_path: Path, claims: list[dict[str, object]]) -> BackgroundFactService:
    raw = json.dumps({"version": 1, "claims": claims}, ensure_ascii=False)
    extractor = SemanticFactExtractor(lambda _prompt, _group_id: raw)
    return BackgroundFactService(tmp_path, extractor, key_secret=b"invented-test-secret-material")


def test_confidence_boundary_and_private_repr_are_exact():
    assert not confidence_is_eligible(0.599999)
    assert confidence_is_eligible(0.60)
    assert not confidence_is_eligible(float("nan"))
    assert not confidence_is_eligible(float("inf"))
    assert not confidence_is_eligible("0.9")
    assert fact_is_eligible(0.60, FactLifecycle.ELIGIBLE, Freshness.ACTIVE)
    assert not fact_is_eligible(0.60, FactLifecycle.CANDIDATE, Freshness.ACTIVE)
    assert not fact_is_eligible(0.99, FactLifecycle.ELIGIBLE, Freshness.EXPIRED)
    value = observation("secret-observation", object_text="私有事实", self_claim=True)
    rendered = repr(value)
    assert "私有事实" not in rendered
    assert "subject-a" not in rendered
    assert "speaker-a" not in rendered


def test_repository_single_third_party_claim_stays_candidate_then_diverse_support_qualifies(tmp_path: Path):
    repository = BackgroundFactRepository(tmp_path / "101")
    first = repository.store_observation(observation("one", self_claim=False, speaker="speaker-a"))
    assert first.status == "stored"
    assert first.confidence < 0.60
    assert first.lifecycle == FactLifecycle.CANDIDATE.value

    second = repository.store_observation(observation("two", self_claim=False, speaker="speaker-b", at=1_800_000_001.0))
    assert second.confidence >= 0.60
    assert second.lifecycle == FactLifecycle.ELIGIBLE.value
    assert repository.database_path.name == "background_facts.sqlite3"
    assert os.stat(repository.database_path).st_mode & 0o077 == 0
    assert repository.diagnostics().eligible_count == 1


def test_repository_self_claim_retrieval_group_isolation_expiry_and_tombstone(tmp_path: Path):
    first = BackgroundFactRepository(tmp_path / "101")
    second = BackgroundFactRepository(tmp_path / "202")
    stored = first.store_observation(observation("self", self_claim=True, expires_at=1_900_000_000.0))
    assert stored.lifecycle == FactLifecycle.ELIGIBLE.value
    second.store_observation(observation("other", self_claim=True, object_text="红茶"))

    query = BackgroundQuery(group_id=101, text="小甲平时喝什么咖啡", participant_keys=("subject-a",))
    bundle = first.retrieve(query, now=1_800_000_100.0)
    assert bundle.selected_count == 1
    assert "无糖咖啡" in bundle.evidence[0].text
    assert "红茶" not in render_evidence_bundle(bundle)

    expired = first.retrieve(query, now=1_900_000_001.0)
    assert expired.selected_count == 0
    assert first.get_fact(stored.fact_key, now=1_900_000_001.0).freshness is Freshness.EXPIRED

    assert first.delete_fact(stored.fact_key, now=1_800_000_200.0) == "deleted"
    replay = first.store_observation(observation("new-source", self_claim=True, at=1_800_000_300.0))
    assert replay.status == "tombstoned"
    assert first.diagnostics().tombstone_count == 1


def test_repository_conflict_and_correction_preserve_history(tmp_path: Path):
    repository = BackgroundFactRepository(tmp_path / "101")
    old = repository.store_observation(observation("old", self_claim=True, object_text="住在北城"))
    competing = repository.store_observation(
        observation("competing", speaker="speaker-b", object_text="住在南城", at=1_800_000_010.0)
    )
    assert repository.get_fact(old.fact_key).lifecycle is FactLifecycle.CONTRADICTED
    assert repository.get_fact(competing.fact_key).lifecycle is FactLifecycle.CONTRADICTED

    corrected = repository.store_observation(
        observation(
            "corrected", speaker="speaker-a", object_text="住在东城", at=1_800_000_020.0,
            self_claim=True, polarity=ClaimPolarity.CORRECTION, correction=True,
        )
    )
    assert corrected.lifecycle == FactLifecycle.ELIGIBLE.value
    assert repository.get_fact(old.fact_key).lifecycle is FactLifecycle.SUPERSEDED
    assert repository.get_fact(competing.fact_key).lifecycle is FactLifecycle.SUPERSEDED
    assert len(repository.list_private(limit=10)) == 3


def test_repository_rejects_partial_future_and_unsafe_database_shapes(tmp_path: Path):
    directory = tmp_path / "101"
    directory.mkdir()
    database = directory / "background_facts.sqlite3"
    connection = sqlite3.connect(database)
    connection.execute("CREATE TABLE schema_meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    connection.execute("INSERT INTO schema_meta VALUES ('schema_version','2')")
    connection.execute("PRAGMA user_version=2")
    connection.commit()
    connection.close()
    os.chmod(database, 0o600)
    repository = BackgroundFactRepository(directory)
    assert repository.diagnostics().status == "unhealthy"
    with pytest.raises(sqlite3.DatabaseError):
        repository.store_observation(observation("blocked", self_claim=True))


def test_extractor_strict_schema_duplicate_keys_and_secret_rejection():
    valid = json.dumps({"version": 1, "claims": [claim_payload()]}, ensure_ascii=False)
    result = parse_extractor_output(valid)
    assert result.status == "ok"
    assert len(result.proposals) == 1
    assert "无糖咖啡" not in repr(result)
    assert parse_extractor_output('{"version":1,"version":1,"claims":[]}').status == "malformed"
    assert parse_extractor_output("```json\n{}\n```").status == "malformed"
    assert contains_authentication_secret("api_key=sk-invented-only-123456789")
    secret = claim_payload(object="password=not-a-real-password")
    rejected = parse_extractor_output(json.dumps({"version": 1, "claims": [secret]}))
    assert rejected.status == "ok"
    assert rejected.rejected_count == 1
    assert rejected.proposals == ()


def test_service_model_score_is_untrusted_and_runtime_coordinator_is_bounded(tmp_path: Path):
    service = semantic_service(tmp_path, [claim_payload(confidence=1.0, self_claim=False)])
    first = service.candidate(
        group_id=101, turn_id="turn-a", user_id="user-a", speaker_label="小甲",
        text="小乙喜欢无糖咖啡", observed_at=1_800_000_000.0,
    )
    assert first is not None
    result = service.learn_batch((first,))
    assert result.stored_count == 1
    fact = service.repository_for_group(101).list_private(limit=1)[0]
    assert fact["confidence"] < 0.60
    assert fact["lifecycle"] == FactLifecycle.CANDIDATE.value

    async def scenario() -> None:
        policy = BackgroundFactPolicy(
            max_pending_global=1, max_pending_per_group=1, batch_window_seconds=0.01,
            extraction_timeout_seconds=2.0,
        )
        async_service = BackgroundFactService(
            tmp_path / "async",
            SemanticFactExtractor(lambda _prompt, _group_id: json.dumps({"version": 1, "claims": []})),
            key_secret=b"another-invented-test-secret",
            policy=policy,
        )
        coordinator = BackgroundFactCoordinator(
            async_service, enabled=True, allowed_group_ids=frozenset({101}),
        )
        one = async_service.candidate(
            group_id=101, turn_id="one", user_id="a", speaker_label="甲",
            text="今天准备整理项目文档", observed_at=1_800_000_000.0,
        )
        two = async_service.candidate(
            group_id=101, turn_id="two", user_id="b", speaker_label="乙",
            text="明天继续整理项目文档", observed_at=1_800_000_001.0,
        )
        assert coordinator.schedule(one) == "queued"
        assert coordinator.schedule(two) == "busy"
        await coordinator.shutdown(timeout_seconds=2.0)
        health = coordinator.health()
        assert health["pending_count"] == 0
        assert health["counters"]["queued"] == 1
        assert health["counters"]["busy"] == 1

    asyncio.run(scenario())


def test_no_send_replay_improves_recall_without_false_retrieval(tmp_path: Path):
    repository = BackgroundFactRepository(tmp_path / "101")
    stored = repository.store_observation(observation("replay", self_claim=True))
    query = BackgroundQuery(group_id=101, text="小甲喜欢喝什么", participant_keys=("subject-a",))
    case = BackgroundReplayCase(
        case_id="preference-callback",
        query=query,
        relevant_fact_keys=frozenset({stored.fact_key}),
        forbidden_fact_keys=frozenset({"never-selected"}),
        control_fact_keys=frozenset(),
    )
    result = evaluate_background_replay((case,), lambda item: repository.retrieve(item, now=1_800_000_100.0))
    assert result.passed
    assert result.control_recall == 0.0
    assert result.treatment_recall == 1.0


def test_runtime_settings_ignore_allowlist_and_keep_global_switches():
    empty = load_background_fact_settings({}, allowed_group_ids={101, 202})
    assert empty.allowed_group_ids == frozenset()
    assert not empty.learning_active(101)

    settings = load_background_fact_settings(
        {
            "BACKGROUND_FACT_LEARNING_ENABLED": "true",
            "BACKGROUND_FACT_RETRIEVAL_SHADOW_ENABLED": "true",
            "BACKGROUND_FACT_PROMPT_ENABLED": "true",
            "BACKGROUND_FACT_ALLOWED_GROUP_IDS": "101,303,invalid",
        },
        allowed_group_ids={101, 202},
    )
    assert settings.allowed_group_ids == frozenset()
    assert settings.learning_active(101)
    assert settings.retrieval_shadow_active(101)
    assert settings.prompt_active(101)
    assert settings.learning_active(202)
    assert settings.safe_summary()["allowlist_count"] == 0
    assert "101" not in repr(settings.safe_summary())


def test_coordinator_observes_timeout_provider_and_storage_errors_and_clears_queue(
    tmp_path: Path,
    monkeypatch,
):
    async def scenario() -> None:
        observed: list[dict[str, object]] = []
        release = threading.Event()
        timed_out = asyncio.Event()

        def observe(fields):
            observed.append(fields)
            if fields.get("status") == "timeout":
                timed_out.set()

        def generate(_prompt, _group_id):
            assert release.wait(2)
            return json.dumps({"version": 1, "claims": []})

        slow_service = BackgroundFactService(
            tmp_path / "slow",
            SemanticFactExtractor(generate),
            key_secret=b"slow-invented-test-secret",
            policy=BackgroundFactPolicy(
                max_pending_global=2,
                max_pending_per_group=2,
                batch_window_seconds=0.0,
                extraction_timeout_seconds=0.01,
            ),
        )
        coordinator = BackgroundFactCoordinator(
            slow_service,
            enabled=True,
            allowed_group_ids=frozenset({101}),
            observer=observe,
        )
        candidate = slow_service.candidate(
            group_id=101, turn_id="slow", user_id="a", speaker_label="甲",
            text="下周继续整理资料", observed_at=1_800_000_000.0,
        )
        assert coordinator.schedule(candidate) == "queued"
        try:
            await asyncio.wait_for(timed_out.wait(), 2)
            job = coordinator._active_jobs[101]
            await coordinator.shutdown(timeout_seconds=0.0)
            assert coordinator.health()["pending_count"] == 1
            assert coordinator.health()["active_job_count"] == 1
        finally:
            release.set()
        await asyncio.wait_for(asyncio.shield(job), 2)
        assert coordinator.health()["pending_count"] == 0
        assert any(item.get("status") == "timeout" for item in observed)

        provider_service = BackgroundFactService(
            tmp_path / "provider",
            SemanticFactExtractor(lambda _prompt, _group_id: (_ for _ in ()).throw(RuntimeError("private"))),
            key_secret=b"provider-invented-secret",
            policy=BackgroundFactPolicy(batch_window_seconds=0.0),
        )
        provider = BackgroundFactCoordinator(
            provider_service, enabled=True, allowed_group_ids=frozenset({101}), observer=observed.append,
        )
        provider_candidate = provider_service.candidate(
            group_id=101, turn_id="provider", user_id="a", speaker_label="甲",
            text="明天继续整理资料", observed_at=1_800_000_001.0,
        )
        assert provider.schedule(provider_candidate) == "queued"
        await provider.shutdown(timeout_seconds=2.0)
        assert any(item.get("status") == "provider_error" for item in observed)

        storage_service = semantic_service(tmp_path / "storage", [claim_payload()])
        repository = storage_service.repository_for_group(101)
        monkeypatch.setattr(
            repository,
            "store_observation",
            lambda _observation, **_kwargs: (_ for _ in ()).throw(sqlite3.OperationalError("private")),
        )
        storage_result = storage_service.learn_batch((storage_service.candidate(
            group_id=101, turn_id="storage", user_id="a", speaker_label="甲",
            text="我喜欢无糖咖啡", observed_at=1_800_000_002.0,
        ),))
        assert storage_result.status == "storage_error"

    asyncio.run(scenario())


def test_frozen_invented_replay_fixture_passes_all_background_gates(tmp_path: Path):
    fixture_path = Path(__file__).parent / "fixtures" / "background_facts_replay_v1.json"
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    group_ids = {"g1": 101, "g2": 202}
    repositories = {
        name: BackgroundFactRepository(tmp_path / str(group_id))
        for name, group_id in group_ids.items()
    }
    fact_keys: dict[str, str] = {}
    for item in payload["observations"]:
        result = repositories[item["group"]].store_observation(FactObservation(
            observation_key=f"fixture-{item['id']}",
            subject_key=item["subject"],
            subject_text=item["subject_text"],
            predicate=item["predicate"],
            object_text=item["object"],
            kind=FactKind(item["kind"]),
            polarity=ClaimPolarity.SUPPORTS,
            speaker_key=item["speaker"],
            source_turn_key=f"turn-{item['id']}",
            observed_at=item["at"],
            extractor_confidence=0.9,
            certainty=ExtractionCertainty.EXPLICIT,
            self_claim=item["self_claim"],
            correction=False,
            extractor_version="fixture-v1",
            expires_at=item.get("expires_at"),
        ))
        fact_keys[item["id"]] = result.fact_key

    cases: list[BackgroundReplayCase] = []
    for item in payload["cases"]:
        group_id = group_ids[item["group"]]
        participant_keys = tuple(item["participants"])
        cases.append(BackgroundReplayCase(
            case_id=item["id"],
            query=BackgroundQuery(
                group_id=group_id,
                text=item["query"],
                participant_keys=participant_keys,
            ),
            relevant_fact_keys=frozenset(fact_keys[key] for key in item["relevant"]),
            forbidden_fact_keys=frozenset(fact_keys[key] for key in item["forbidden"]),
            control_fact_keys=frozenset(),
        ))

    result = evaluate_background_replay(
        tuple(cases),
        lambda query: repositories["g1" if query.group_id == 101 else "g2"].retrieve(
            query, now=payload["now"],
        ),
        max_p95_latency_ms=25.0,
    )
    assert result.passed
    assert result.case_count == 6
    assert result.treatment_recall == 1.0
    assert result.treatment_false_count == 0
    assert result.max_selected_facts <= 8
    assert result.max_rendered_chars <= 1200
    assert result.p95_latency_ms <= 25.0
    assert all(contains_authentication_secret(value) for value in payload["credential_samples"])


def test_existing_owner_adapters_are_read_only_group_isolated_and_bounded():
    inputs = ExistingBackgroundInputs(
        group_id=101,
        persona="# Persona\n本群偏好简短回复",
        people="# People\n小甲喜欢无糖咖啡",
        knowledge="# Knowledge\n发布窗口通常在周五",
        recent_turns=("刚才在讨论发布脚本",),
        summaries=("大家经常聊发布流程",),
        style_state_available=True,
        archive_index_available=False,
    )
    query = BackgroundQuery(group_id=101, text="发布脚本什么时候处理", max_facts=3, max_chars=200)
    snapshot = adapt_existing_background(
        inputs, query, key_secret=b"adapter-invented-test-secret",
    )
    assert snapshot.bundle.selected_count <= 3
    assert snapshot.bundle.rendered_chars <= 200
    assert {item.source for item in snapshot.bundle.evidence} <= {
        EvidenceSource.PERSONA, EvidenceSource.PEOPLE, EvidenceSource.KNOWLEDGE,
        EvidenceSource.RECENT_TURN, EvidenceSource.SUMMARY,
    }
    safe = snapshot.safe_summary()
    assert safe["style_state_available"] is True
    assert safe["archive_index_available"] is False
    assert "发布" not in repr(safe)
    with pytest.raises(ValueError):
        adapt_existing_background(
            inputs,
            BackgroundQuery(group_id=202, text="发布"),
            key_secret=b"adapter-invented-test-secret",
        )

    merged = merge_evidence_bundles(query, snapshot.bundle, snapshot.bundle)
    assert merged.selected_count == snapshot.bundle.selected_count
    assert len({item.fact_key for item in merged.evidence}) == merged.selected_count


def test_conversation_frame_query_uses_frozen_prompt_participants_and_recent_topic():
    frame = dialogue_frame.ConversationFrame(
        schema_version=dialogue_frame.SCHEMA_VERSION,
        builder_version=dialogue_frame.BUILDER_VERSION,
        route=dialogue_frame.DialogueRoute.DIRECT,
        trigger="reply_to_bot",
        current=dialogue_frame.NormalizedEvent(
            group_id=101,
            user_id="501",
            self_id="999",
            message_id="7001",
            event_time=1_800_000_000,
            sender_name="当前群友",
            text_with_mentions="这个呢",
            text_without_mentions="这个呢",
            segment_types=(),
            at_bot=True,
            reply_to_bot=True,
            name_mention=False,
        ),
        current_user_text="可变入口文本",
        prompt_user_text="这个发布安排呢",
        search_user_text="另一个搜索投影",
        base_context_text="基础上下文",
        reply_context="引用了上一位群友",
        initial_media_context="无图片",
        initial_media_state=dialogue_frame.Availability.UNAVAILABLE,
        recent_turns=(
            dialogue_frame.ConversationTurn(
                speaker_id="502",
                speaker_name="上一位群友",
                message_id="7000",
                text="发布脚本通常周五处理",
                is_bot=False,
                is_pending_bot=False,
            ),
        ),
    )
    observed: list[tuple[int, str, object]] = []

    def opaque_key(group_id: int, namespace: str, value: object) -> str:
        observed.append((group_id, namespace, value))
        return f"key-{value}"

    query = query_from_conversation_frame(
        frame,
        opaque_key=opaque_key,
        max_facts=5,
        max_chars=600,
    )

    assert query.group_id == 101
    assert query.text == "这个发布安排呢"
    assert query.participant_keys == ("key-501",)
    assert observed == [(101, "speaker", "501")]
    assert "周五" in query.topic_terms
    assert query.max_facts == 5
    assert query.max_chars == 600
    with pytest.raises(TypeError, match="invalid conversation frame"):
        query_from_conversation_frame(object(), opaque_key=opaque_key)
