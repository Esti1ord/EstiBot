import asyncio

from qq_hermes_bridge.background_facts_runtime import load_background_fact_settings
from qq_hermes_bridge.episodic_memory_projection_service import EpisodicMemoryProjectionService, EpisodicMemoryProjectionCoordinator
from qq_hermes_bridge.episodic_memory_reconciliation import EpisodicMemoryReconciliationService, EpisodicMemoryReconciliationCoordinator
from qq_hermes_bridge.episodic_memory_outcome_projector import OutcomeAnchoredExtractiveEpisodeProjector
from test_memory_tools import setup_store


def test_all_group_fact_memory_learning_and_consumption():
    settings = load_background_fact_settings({
        "BACKGROUND_FACT_ALL_GROUPS": "true",
        "BACKGROUND_FACT_LEARNING_ENABLED": "true",
        "BACKGROUND_FACT_PROMPT_ENABLED": "true",
        "BACKGROUND_FACT_RETRIEVAL_SHADOW_ENABLED": "true",
    }, allowed_group_ids={101})
    assert settings.learning_active(202)
    assert settings.prompt_active(202)
    assert settings.retrieval_shadow_active(202)
    for invalid in (True, 0, -1, "202"):
        assert not settings.permits(invalid)


def test_future_group_projection_and_reconciliation_are_admitted(tmp_path):
    service, archive, repo, tools = setup_store(tmp_path)
    projection = EpisodicMemoryProjectionService(service, tools.reader, OutcomeAnchoredExtractiveEpisodeProjector())
    recovery = EpisodicMemoryReconciliationService(service, tools.reader._config)

    async def run():
        for cls, owner in [(EpisodicMemoryProjectionCoordinator, projection),
                           (EpisodicMemoryReconciliationCoordinator, recovery)]:
            coordinator = cls(owner, enabled=True, allowed_group_ids=frozenset({101}), all_groups=True)
            assert coordinator.schedule(202) == "queued"
            assert coordinator.schedule(True) == "filtered"
            await coordinator.shutdown()
    asyncio.run(run())
