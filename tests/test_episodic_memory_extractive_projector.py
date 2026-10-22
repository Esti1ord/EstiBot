from __future__ import annotations

from pathlib import Path

import pytest

from qq_hermes_bridge.episodic_memory_contracts import (
    EpisodeDirection,
    EpisodeItemKind,
    EpisodeRelation,
)
from qq_hermes_bridge.episodic_memory_extractive_projector import (
    EXTRACTIVE_PROJECTOR_VERSION,
    DeterministicExtractiveEpisodeProjector,
    extractive_clauses,
    render_extractive_projection,
)
from qq_hermes_bridge.episodic_memory_host_projector import (
    HostSkeletonEpisodeProjector,
    build_host_projection_skeleton,
)
from qq_hermes_bridge.episodic_memory_source_reader import (
    ProjectionSourceSnapshot,
    ProjectionSourceTurn,
)


ROOT = Path(__file__).resolve().parents[1]


def _snapshot(*turns: tuple[str, EpisodeRelation]) -> ProjectionSourceSnapshot:
    source_turns = tuple(
        ProjectionSourceTurn(
            alias=f"s{index:02d}",
            turn_key=f"extractive-turn-{index}",
            speaker_alias=f"p{index:02d}",
            text=text,
            observed_at=1_790_000_000.0 + index,
            direction=EpisodeDirection.INBOUND,
            relation=relation,
        )
        for index, (text, relation) in enumerate(turns, start=1)
    )
    keys = tuple(turn.turn_key for turn in source_turns)
    return ProjectionSourceSnapshot(
        group_id=101,
        episode_key="extractive-episode",
        active_turn_keys=keys,
        source_turn_keys=keys,
        turns=source_turns,
    )


def test_question_and_outcome_are_exact_source_extractions() -> None:
    snapshot = _snapshot(
        ("云帆检修单应该放到哪里？", EpisodeRelation.SEED),
        ("云帆检修单已经送到北柜，归档也完成了。", EpisodeRelation.RESOLUTION),
    )
    result = render_extractive_projection(snapshot)
    assert result.status == "ok"
    assert result.proposal is not None
    assert result.proposal.projector_version == EXTRACTIVE_PROJECTOR_VERSION
    assert result.proposal.topic_label == snapshot.turns[0].text
    assert result.proposal.summary == "；".join(turn.text for turn in snapshot.turns)
    assert tuple((item.kind, item.text) for item in result.proposal.items) == (
        (EpisodeItemKind.OPEN_QUESTION, snapshot.turns[0].text),
        (EpisodeItemKind.OUTCOME, snapshot.turns[1].text),
    )


def test_correction_summary_and_current_decision_exclude_superseded_clause() -> None:
    snapshot = _snapshot(
        ("已经确定云帆导牌采用南柜方案。", EpisodeRelation.SEED),
        ("更正一下，云帆导牌改成北柜方案。", EpisodeRelation.CORRECTION),
    )
    result = DeterministicExtractiveEpisodeProjector().project(snapshot)
    assert result.status == "ok"
    assert result.proposal is not None
    assert result.proposal.summary == snapshot.turns[1].text
    assert "南柜" not in result.proposal.summary
    assert tuple((item.kind, item.text) for item in result.proposal.items) == (
        (EpisodeItemKind.DECISION, snapshot.turns[1].text),
        (
            EpisodeItemKind.CORRECTION,
            f"{snapshot.turns[0].text}；{snapshot.turns[1].text}",
        ),
    )


def test_clause_offsets_reconstruct_exact_source_substrings() -> None:
    snapshot = _snapshot(
        ("先看虚构甲项；再看虚构乙项。最后确认虚构丙项！", EpisodeRelation.SEED),
    )
    clauses = extractive_clauses(snapshot)
    assert len(clauses) == 3
    for clause in clauses:
        source = snapshot.turns[0].text
        assert " ".join(source[clause.start:clause.end].split()) == clause.text


@pytest.mark.parametrize("corrections", [7, 8, 9, 23])
def test_long_chain_renders_latest_state_with_selected_sources(corrections: int) -> None:
    snapshot = _snapshot(
        ("确定云帆导牌采用南柜。", EpisodeRelation.SEED),
        *(
            (f"云帆导牌改成北柜{index}。", EpisodeRelation.CORRECTION)
            for index in range(1, corrections + 1)
        ),
    )
    result = DeterministicExtractiveEpisodeProjector().project(snapshot)

    assert result.status == "ok"
    assert result.response_bytes == 0
    assert result.proposal is not None
    assert result.proposal.summary == snapshot.turns[-1].text
    assert "南柜" not in result.proposal.summary
    latest = next(
        item for item in result.proposal.items
        if item.kind is EpisodeItemKind.CORRECTION
        and item.source_turn_keys[-1] == snapshot.turns[-1].turn_key
    )
    assert snapshot.turns[0].text in latest.text
    assert snapshot.turns[-1].text in latest.text
    assert len(latest.source_turn_keys) == min(8, len(snapshot.turns))
    assert all(len(item.source_turn_keys) <= 8 for item in result.proposal.items)
    assert result == DeterministicExtractiveEpisodeProjector().project(snapshot)


def test_secret_in_unselected_intermediate_correction_still_rejects() -> None:
    snapshot = _snapshot(
        ("确定云帆导牌采用南柜。", EpisodeRelation.SEED),
        (
            "云帆导牌改成北柜。api_key=sk-invented-only-123456789",
            EpisodeRelation.CORRECTION,
        ),
        *(
            (f"云帆导牌改成北柜{index}。", EpisodeRelation.CORRECTION)
            for index in range(2, 24)
        ),
    )
    assert "s02" not in build_host_projection_skeleton(snapshot).top_source_aliases
    result = render_extractive_projection(snapshot)
    assert result.status == "rejected_secret"
    assert result.proposal is None

    def forbidden_provider(_prompt: str, _group_id: int):
        pytest.fail("secret source must be rejected before provider invocation")

    host_result = HostSkeletonEpisodeProjector(forbidden_provider).project(snapshot)
    assert host_result.status == "rejected_secret"
    assert host_result.proposal is None


def test_summary_preserves_all_clauses_in_authorized_source_order() -> None:
    snapshot = _snapshot(
        (
            "先确认岚舟入口。再记录秋檀出口。最后保留澄沙提示！",
            EpisodeRelation.SEED,
        ),
        ("鹭羽补充第一项。墨池补充第二项。", EpisodeRelation.CONTINUATION),
    )
    result = render_extractive_projection(snapshot)
    assert result.status == "ok"
    assert result.proposal is not None
    assert result.proposal.summary == (
        "先确认岚舟入口。；再记录秋檀出口。；最后保留澄沙提示！；"
        "鹭羽补充第一项。；墨池补充第二项。"
    )


def test_long_source_is_bounded_at_exact_substring_boundary() -> None:
    text = "虚构长句" * 400
    snapshot = _snapshot((text, EpisodeRelation.SEED))
    clauses = extractive_clauses(snapshot)
    assert clauses
    assert all(1 <= len(clause.text) <= 600 for clause in clauses)
    result = render_extractive_projection(snapshot)
    assert result.status == "ok"
    assert result.proposal is not None
    assert len(result.proposal.topic_label) <= 120
    assert len(result.proposal.summary) <= 600
    assert result.proposal.topic_label in text
    assert result.proposal.summary in text


def test_secret_source_and_invalid_snapshot_store_no_text() -> None:
    secret = _snapshot(
        ("api_key=sk-invented-only-123456789", EpisodeRelation.SEED),
    )
    rejected = render_extractive_projection(secret)
    assert rejected.status == "rejected_secret"
    assert rejected.proposal is None
    invalid = render_extractive_projection(object())
    assert invalid.status == "invalid"
    assert invalid.proposal is None


def test_projection_is_deterministic_and_has_zero_response_bytes() -> None:
    snapshot = _snapshot(("我负责整理云帆图册。", EpisodeRelation.SEED))
    first = render_extractive_projection(snapshot)
    second = render_extractive_projection(snapshot)
    assert first == second
    assert first.response_bytes == 0


def test_extractive_owner_has_no_provider_runtime_or_external_imports() -> None:
    source = (ROOT / "qq_hermes_bridge/episodic_memory_extractive_projector.py").read_text(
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
        "onebot",
        "model_client",
    ):
        assert forbidden not in source
