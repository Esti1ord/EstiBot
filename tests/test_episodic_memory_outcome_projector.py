from __future__ import annotations

from pathlib import Path

from qq_hermes_bridge.episodic_memory_contracts import (
    EpisodeDirection,
    EpisodeItemKind,
    EpisodeRelation,
)
from qq_hermes_bridge.episodic_memory_extractive_projector import (
    render_extractive_projection,
)
from qq_hermes_bridge.episodic_memory_outcome_projector import (
    OUTCOME_ANCHORED_PROJECTOR_VERSION,
    OutcomeAnchoredExtractiveEpisodeProjector,
    render_outcome_anchored_projection,
)
from qq_hermes_bridge.episodic_memory_source_reader import (
    ProjectionSourceSnapshot,
    ProjectionSourceTurn,
)


ROOT = Path(__file__).resolve().parents[1]


def _snapshot(*turns: tuple[str, EpisodeRelation]) -> ProjectionSourceSnapshot:
    values = tuple(
        ProjectionSourceTurn(
            alias=f"s{index:02d}",
            turn_key=f"outcome-turn-{index}",
            speaker_alias=f"p{index:02d}",
            text=text,
            observed_at=1_810_000_000.0 + index,
            direction=EpisodeDirection.INBOUND,
            relation=relation,
        )
        for index, (text, relation) in enumerate(turns, start=1)
    )
    keys = tuple(turn.turn_key for turn in values)
    return ProjectionSourceSnapshot(
        group_id=101,
        episode_key="outcome-episode",
        active_turn_keys=keys,
        source_turn_keys=keys,
        turns=values,
    )


def test_omitted_subject_outcome_contains_opening_and_resolution_sources() -> None:
    snapshot = _snapshot(
        ("由我核验霁川包装目录。", EpisodeRelation.SEED),
        ("这件事现在结束了。", EpisodeRelation.RESOLUTION),
    )
    result = render_outcome_anchored_projection(snapshot)
    assert result.status == "ok"
    assert result.proposal is not None
    outcome = next(
        item for item in result.proposal.items
        if item.kind is EpisodeItemKind.OUTCOME
    )
    assert outcome.text == "由我核验霁川包装目录。；这件事现在结束了。"
    assert outcome.source_turn_keys == tuple(turn.turn_key for turn in snapshot.turns)


def test_long_opening_cannot_starve_resolution_source() -> None:
    opening = "我负责核验霁川目录" * 80
    resolution = "核验工作已经结束。"
    snapshot = _snapshot(
        (opening, EpisodeRelation.SEED),
        (resolution, EpisodeRelation.RESOLUTION),
    )
    result = OutcomeAnchoredExtractiveEpisodeProjector().project(snapshot)
    assert result.status == "ok"
    assert result.proposal is not None
    outcome = next(
        item for item in result.proposal.items
        if item.kind is EpisodeItemKind.OUTCOME
    )
    assert len(outcome.text) <= 360
    assert outcome.text.startswith(opening[:20])
    assert outcome.text.endswith(resolution)
    assert "；" in outcome.text


def test_non_outcome_fields_and_items_remain_d10_equivalent() -> None:
    snapshot = _snapshot(
        ("已经确定霁川导牌采用东廊方案。", EpisodeRelation.SEED),
        ("更正一下，霁川导牌改成西廊方案。", EpisodeRelation.CORRECTION),
    )
    control = render_extractive_projection(snapshot)
    treatment = render_outcome_anchored_projection(snapshot)
    assert control.status == treatment.status == "ok"
    assert control.proposal is not None
    assert treatment.proposal is not None
    assert treatment.proposal.projector_version == OUTCOME_ANCHORED_PROJECTOR_VERSION
    assert treatment.proposal.topic_label == control.proposal.topic_label
    assert treatment.proposal.summary == control.proposal.summary
    assert treatment.proposal.source_turn_keys == control.proposal.source_turn_keys
    assert treatment.proposal.items == control.proposal.items


def test_long_corrected_decision_preserves_basis_latest_change_and_resolution() -> None:
    snapshot = _snapshot(
        ("确定霁川导牌采用东廊。", EpisodeRelation.SEED),
        *(
            (f"霁川导牌改成西廊{index}。", EpisodeRelation.CORRECTION)
            for index in range(1, 23)
        ),
        ("霁川导牌完成了。", EpisodeRelation.RESOLUTION),
    )
    result = render_outcome_anchored_projection(snapshot)

    assert result.status == "ok"
    assert result.response_bytes == 0
    assert result.proposal is not None
    assert result.proposal.summary == "；".join(turn.text for turn in snapshot.turns[-2:])
    outcome = next(
        item for item in result.proposal.items if item.kind is EpisodeItemKind.OUTCOME
    )
    assert len(outcome.source_turn_keys) == 8
    assert outcome.source_turn_keys[0] == snapshot.turns[0].turn_key
    assert outcome.source_turn_keys[-2:] == tuple(
        turn.turn_key for turn in snapshot.turns[-2:]
    )
    assert snapshot.turns[0].text in outcome.text
    assert snapshot.turns[-2].text in outcome.text
    assert outcome.text.endswith(snapshot.turns[-1].text)
    assert outcome.source_turn_keys != snapshot.source_turn_keys


def test_secret_rejection_and_determinism_remain_exact() -> None:
    secret = _snapshot(
        ("api_key=sk-invented-d11-only-123456789", EpisodeRelation.SEED),
    )
    rejected = render_outcome_anchored_projection(secret)
    assert rejected.status == "rejected_secret"
    assert rejected.proposal is None

    ordinary = _snapshot(("讨论霁川纹样。", EpisodeRelation.SEED))
    first = render_outcome_anchored_projection(ordinary)
    second = render_outcome_anchored_projection(ordinary)
    assert first == second
    assert first.response_bytes == 0


def test_outcome_projector_has_no_runtime_provider_or_external_imports() -> None:
    source = (ROOT / "qq_hermes_bridge/episodic_memory_outcome_projector.py").read_text(
        encoding="utf-8"
    )
    for forbidden in (
        "ProjectionProviderResult",
        "SemanticEpisodeProjector",
        "HostSkeletonEpisodeProjector",
        "runtime",
        "httpx",
        "requests",
        "subprocess",
        "socket",
        "urllib",
        "onebot",
        "model_client",
    ):
        assert forbidden not in source
