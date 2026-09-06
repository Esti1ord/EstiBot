from __future__ import annotations

from pathlib import Path

import pytest

from qq_hermes_bridge.episodic_memory_repository import EpisodeStoreResult
from qq_hermes_bridge.episodic_memory_segmenter import SegmentationContext
from qq_hermes_bridge.episodic_memory_service import EpisodicMemoryService


def _candidate(owner: EpisodicMemoryService):
    value = owner.candidate(
        group_id=101,
        turn_id="turn-1",
        user_id=201,
        speaker_label="Invented member",
        text="虚构发布计划",
        observed_at=1_800_000_000.0,
        segment_types=("text",),
    )
    assert value is not None
    return value


@pytest.mark.parametrize(
    ("store_status", "expected_status", "rejected", "errors"),
    (
        ("capacity", "error", 0, 1),
        ("tombstoned", "rejected", 1, 0),
        ("conflict", "rejected", 1, 0),
    ),
)
def test_repository_statuses_have_explicit_batch_classification(
    tmp_path: Path,
    monkeypatch,
    store_status: str,
    expected_status: str,
    rejected: int,
    errors: int,
) -> None:
    owner = EpisodicMemoryService(
        tmp_path,
        key_secret=b"invented-status-secret-value",
    )

    class FakeRepository:
        def segmentation_context(self, *, now: float) -> SegmentationContext:
            return SegmentationContext(group_id=101)

        def transition_episode(self, *_args: object, **_kwargs: object) -> str:
            raise AssertionError("new episode has no dormant transition")

        def record_assignment(self, *_args: object, **_kwargs: object) -> EpisodeStoreResult:
            return EpisodeStoreResult(store_status)

    monkeypatch.setattr(owner, "repository_for_group", lambda _group_id: FakeRepository())

    result = owner.learn_batch((_candidate(owner),))

    assert result.status == expected_status
    assert result.rejected_count == rejected
    assert result.error_count == errors
    assert result.stored_count == 0
