from __future__ import annotations

import json

import pytest

from qq_hermes_bridge.episodic_memory_contracts import (
    EpisodeDirection,
    EpisodeItemKind,
    EpisodeRelation,
)
from qq_hermes_bridge.episodic_memory_host_projector import (
    HOST_OUTPUT_SCHEMA_VERSION,
    HOST_PROJECTOR_VERSION,
    HostProjectionSkeleton,
    HostProjectionSlot,
    HostSkeletonEpisodeProjector,
    build_host_projection_prompt,
    build_host_projection_skeleton,
    parse_host_projection_output,
)
from qq_hermes_bridge.episodic_memory_projector import ProjectionProviderResult
from qq_hermes_bridge.episodic_memory_source_reader import (
    ProjectionSourceSnapshot,
    ProjectionSourceTurn,
)


def _snapshot(*turns: tuple[str, EpisodeRelation]) -> ProjectionSourceSnapshot:
    source_turns = tuple(
        ProjectionSourceTurn(
            alias=f"s{index:02d}",
            turn_key=f"private-turn-{index}",
            speaker_alias=f"p{((index - 1) % 3) + 1:02d}",
            text=text,
            observed_at=1_780_000_000.0 + index,
            direction=EpisodeDirection.INBOUND,
            relation=relation,
        )
        for index, (text, relation) in enumerate(turns, start=1)
    )
    keys = tuple(turn.turn_key for turn in source_turns)
    return ProjectionSourceSnapshot(
        group_id=101,
        episode_key="private-episode",
        active_turn_keys=keys,
        source_turn_keys=keys,
        turns=source_turns,
    )


def _output(
    skeleton: HostProjectionSkeleton,
    *,
    item_actions: tuple[str, ...] | None = None,
) -> str:
    actions = item_actions or tuple("emit" for _slot in skeleton.slots)
    return json.dumps(
        {
            "schema_version": HOST_OUTPUT_SCHEMA_VERSION,
            "topic": {"action": "emit", "text": "虚构航标板安排"},
            "summary": {"action": "emit", "text": "航标板安排已有明确进展。"},
            "fills": [
                {
                    "ref": slot.ref,
                    "action": action,
                    "text": None if action == "abstain" else f"槽位{slot.ref}的受限文本。",
                }
                for slot, action in zip(skeleton.slots, actions)
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def test_host_skeleton_owns_question_resolution_topology_and_sources() -> None:
    snapshot = _snapshot(
        ("航标板最后放到哪间库房？", EpisodeRelation.SEED),
        ("航标板已经送到东库，验收也完成了。", EpisodeRelation.RESOLUTION),
    )

    skeleton = build_host_projection_skeleton(snapshot)

    assert skeleton.top_source_aliases == ("s01", "s02")
    assert tuple((slot.ref, slot.kind, slot.source_aliases) for slot in skeleton.slots) == (
        ("i01", EpisodeItemKind.OPEN_QUESTION, ("s01",)),
        ("i02", EpisodeItemKind.OUTCOME, ("s01", "s02")),
    )
    assert "航标板" not in repr(skeleton)
    assert "private-episode" not in repr(skeleton)


def test_host_skeleton_updates_decision_provenance_and_adds_correction() -> None:
    snapshot = _snapshot(
        ("已经确定巡检牌采用青色底板。", EpisodeRelation.SEED),
        ("更正一下，巡检牌改成白色底板。", EpisodeRelation.CORRECTION),
    )

    skeleton = build_host_projection_skeleton(snapshot)

    assert tuple((slot.kind, slot.source_aliases) for slot in skeleton.slots) == (
        (EpisodeItemKind.DECISION, ("s01", "s02")),
        (EpisodeItemKind.CORRECTION, ("s01", "s02")),
    )


def test_ambiguous_omitted_subject_outcome_does_not_create_a_slot() -> None:
    snapshot = _snapshot(
        ("窗贴编号怎么安排？", EpisodeRelation.SEED),
        ("门牌顺序怎么安排？", EpisodeRelation.CONTINUATION),
        ("已经完成了。", EpisodeRelation.RESOLUTION),
    )

    skeleton = build_host_projection_skeleton(snapshot)

    assert tuple(slot.kind for slot in skeleton.slots) == (
        EpisodeItemKind.OPEN_QUESTION,
        EpisodeItemKind.OPEN_QUESTION,
    )
    assert all(slot.kind is not EpisodeItemKind.OUTCOME for slot in skeleton.slots)


@pytest.mark.parametrize("corrections", [7, 8, 9, 23])
def test_long_correction_chain_has_bounded_current_provenance(corrections: int) -> None:
    snapshot = _snapshot(
        ("确定巡检牌采用初版。", EpisodeRelation.SEED),
        *(
            (f"巡检牌改成第{index}版。", EpisodeRelation.CORRECTION)
            for index in range(1, corrections + 1)
        ),
    )

    skeleton = build_host_projection_skeleton(snapshot)

    assert skeleton == build_host_projection_skeleton(snapshot)
    assert len(skeleton.slots) <= 12
    assert len(skeleton.top_source_aliases) <= 24
    assert all(1 <= len(slot.source_aliases) <= 8 for slot in skeleton.slots)
    latest_alias = snapshot.turns[-1].alias
    latest = [
        slot for slot in skeleton.slots
        if slot.kind is EpisodeItemKind.CORRECTION
        and slot.source_aliases[-1] == latest_alias
    ]
    assert len(latest) == 1
    expected_indices = [0, *range(max(1, len(snapshot.turns) - 7), len(snapshot.turns))]
    assert latest[0].source_aliases == tuple(
        snapshot.turns[index].alias for index in expected_indices
    )
    for slot in skeleton.slots:
        assert set(slot.source_aliases) <= set(skeleton.top_source_aliases)
        if slot.kind is EpisodeItemKind.DECISION:
            assert slot.source_aliases[-1] == latest_alias

    calls: list[int] = []

    def generator(_prompt: str, group_id: int) -> ProjectionProviderResult:
        calls.append(group_id)
        return ProjectionProviderResult("ok", _output(skeleton))

    result = HostSkeletonEpisodeProjector(generator).project(snapshot)
    assert result.status == "ok"
    assert calls == [101]
    assert result.proposal is not None
    alias_to_key = {turn.alias: turn.turn_key for turn in snapshot.turns}
    assert tuple(item.source_turn_keys for item in result.proposal.items) == tuple(
        tuple(alias_to_key[alias] for alias in slot.source_aliases)
        for slot in skeleton.slots
    )


def test_item_overflow_keeps_newest_correction_and_final_outcome() -> None:
    # A question keeps every slot below eight sources: this isolates
    # the item-overflow bug from the cumulative-source overflow bug.
    snapshot = _snapshot(
        ("巡检牌版本如何安排？", EpisodeRelation.SEED),
        *(
            (f"巡检牌改成第{index}版。", EpisodeRelation.CORRECTION)
            for index in range(1, 14)
        ),
        ("巡检牌完成了。", EpisodeRelation.RESOLUTION),
    )

    skeleton = build_host_projection_skeleton(snapshot)

    assert len(skeleton.slots) == 12
    assert any(
        slot.kind is EpisodeItemKind.CORRECTION and slot.source_aliases[-1] == "s14"
        for slot in skeleton.slots
    )
    assert any(
        slot.kind is EpisodeItemKind.OUTCOME and slot.source_aliases[-1] == "s15"
        for slot in skeleton.slots
    )


def test_full_top_source_budget_preserves_each_independent_correction_pair() -> None:
    turns = []
    for index in range(12):
        turns.extend((
            (f"标记token{index}放在哪里？", EpisodeRelation.SEED),
            (f"标记token{index}改成北柜。", EpisodeRelation.CORRECTION),
        ))
    snapshot = _snapshot(*turns)

    skeleton = build_host_projection_skeleton(snapshot)

    assert skeleton.top_source_aliases == tuple(turn.alias for turn in snapshot.turns)
    assert len(skeleton.slots) == 12
    assert all(slot.kind is EpisodeItemKind.CORRECTION for slot in skeleton.slots)
    assert tuple(slot.source_aliases for slot in skeleton.slots) == tuple(
        (f"s{index:02d}", f"s{index + 1:02d}") for index in range(1, 24, 2)
    )


def test_parser_materializes_only_host_kind_ref_and_sources() -> None:
    snapshot = _snapshot(
        ("谁来整理虚构的值班卡？", EpisodeRelation.SEED),
        ("我来整理值班卡。", EpisodeRelation.CONTINUATION),
    )
    skeleton = build_host_projection_skeleton(snapshot)

    result = parse_host_projection_output(
        _output(skeleton), snapshot=snapshot, skeleton=skeleton
    )

    assert result.status == "ok"
    assert result.proposal is not None
    assert result.proposal.projector_version == HOST_PROJECTOR_VERSION
    assert result.proposal.source_turn_keys == (
        "private-turn-1",
        "private-turn-2",
    )
    assert tuple(item.kind for item in result.proposal.items) == (
        EpisodeItemKind.OPEN_QUESTION,
        EpisodeItemKind.COMMITMENT,
    )
    assert tuple(item.source_turn_keys for item in result.proposal.items) == (
        ("private-turn-1",),
        ("private-turn-2",),
    )


def test_parser_rejects_every_provider_attempt_to_change_authority() -> None:
    snapshot = _snapshot(("是否需要复核虚构清单？", EpisodeRelation.SEED))
    skeleton = build_host_projection_skeleton(snapshot)
    baseline = json.loads(_output(skeleton))

    for field, value in (("kind", "decision"), ("sources", ["s01"])):
        hostile = json.loads(_output(skeleton))
        hostile["fills"][0][field] = value
        assert parse_host_projection_output(
            json.dumps(hostile, ensure_ascii=False),
            snapshot=snapshot,
            skeleton=skeleton,
        ).status == "malformed"

    for mutate in (
        lambda value: value["fills"].append(
            {"ref": "i99", "action": "emit", "text": "额外条目"}
        ),
        lambda value: value["fills"][0].__setitem__("ref", "i99"),
        lambda value: value["fills"][0].__setitem__("action", "unknown"),
        lambda value: value["fills"][0].__setitem__("text", None),
    ):
        hostile = json.loads(json.dumps(baseline, ensure_ascii=False))
        mutate(hostile)
        assert parse_host_projection_output(
            json.dumps(hostile, ensure_ascii=False),
            snapshot=snapshot,
            skeleton=skeleton,
        ).status == "malformed"

    duplicate = _output(skeleton).replace(
        '"schema_version":', '"schema_version":"duplicate","schema_version":', 1
    )
    assert parse_host_projection_output(
        duplicate, snapshot=snapshot, skeleton=skeleton
    ).status == "malformed"


def test_item_abstention_is_bounded_but_topic_abstention_rejects_proposal() -> None:
    snapshot = _snapshot(("能否确认虚构铭牌？", EpisodeRelation.SEED))
    skeleton = build_host_projection_skeleton(snapshot)
    item_abstain = parse_host_projection_output(
        _output(skeleton, item_actions=("abstain",)),
        snapshot=snapshot,
        skeleton=skeleton,
    )
    assert item_abstain.status == "ok"
    assert item_abstain.proposal is not None
    assert item_abstain.proposal.items == ()

    payload = json.loads(_output(skeleton))
    payload["topic"] = {"action": "abstain", "text": None}
    all_abstain = parse_host_projection_output(
        json.dumps(payload, ensure_ascii=False),
        snapshot=snapshot,
        skeleton=skeleton,
    )
    assert all_abstain.status == "abstained"
    assert all_abstain.proposal is None


def test_secret_and_forged_skeleton_fail_closed() -> None:
    snapshot = _snapshot(("如何放置虚构路签？", EpisodeRelation.SEED))
    skeleton = build_host_projection_skeleton(snapshot)
    payload = json.loads(_output(skeleton))
    payload["summary"]["text"] = "api_key=sk-invented-only-123456789"
    assert parse_host_projection_output(
        json.dumps(payload, ensure_ascii=False),
        snapshot=snapshot,
        skeleton=skeleton,
    ).status == "rejected_secret"

    object.__setattr__(skeleton.slots[0], "kind", EpisodeItemKind.TOPIC)
    assert parse_host_projection_output(
        _output(skeleton), snapshot=snapshot, skeleton=skeleton
    ).status == "malformed"

    valid_but_noncanonical = HostProjectionSkeleton(
        episode_key=snapshot.episode_key,
        top_source_aliases=("s01",),
        slots=(),
    )
    assert parse_host_projection_output(
        json.dumps(
            {
                "schema_version": HOST_OUTPUT_SCHEMA_VERSION,
                "topic": {"action": "emit", "text": "虚构主题"},
                "summary": {"action": "emit", "text": "虚构摘要"},
                "fills": [],
            },
            ensure_ascii=False,
        ),
        snapshot=snapshot,
        skeleton=valid_but_noncanonical,
    ).status == "malformed"


def test_prompt_exposes_frozen_input_structure_but_output_has_no_authority_fields() -> None:
    snapshot = _snapshot(("我负责整理虚构图册。", EpisodeRelation.SEED))
    skeleton = build_host_projection_skeleton(snapshot)
    prompt = build_host_projection_prompt(snapshot, skeleton)

    assert '"host_structure"' in prompt
    assert '"kind":"commitment"' in prompt
    assert "不得新增、删除、重排或修改任何槽位" in prompt
    assert "不要输出 kind、sources" in prompt


def test_host_projector_uses_one_call_and_preserves_fixed_failures() -> None:
    snapshot = _snapshot(("哪天复核虚构货签？", EpisodeRelation.SEED))
    skeleton = build_host_projection_skeleton(snapshot)
    calls: list[tuple[str, int]] = []

    def generator(prompt: str, group_id: int) -> ProjectionProviderResult:
        calls.append((prompt, group_id))
        return ProjectionProviderResult("ok", _output(skeleton))

    result = HostSkeletonEpisodeProjector(generator).project(snapshot)
    assert result.status == "ok"
    assert len(calls) == 1
    assert calls[0][1] == 101

    assert HostSkeletonEpisodeProjector(
        lambda _prompt, _group: ProjectionProviderResult("error")
    ).project(snapshot).status == "provider_error"

    def timeout_generator(_prompt: str, _group: int) -> ProjectionProviderResult:
        raise TimeoutError

    assert HostSkeletonEpisodeProjector(timeout_generator).project(snapshot).status == "timeout"


def test_slot_contract_rejects_nonsequential_and_foreign_sources() -> None:
    with pytest.raises(ValueError):
        HostProjectionSlot(
            ref="free-form",
            kind=EpisodeItemKind.DECISION,
            source_aliases=("s01",),
        )
    with pytest.raises(ValueError):
        HostProjectionSkeleton(
            episode_key="episode",
            top_source_aliases=("s01",),
            slots=(
                HostProjectionSlot(
                    ref="i02",
                    kind=EpisodeItemKind.DECISION,
                    source_aliases=("s01",),
                ),
            ),
        )
    with pytest.raises(ValueError):
        HostProjectionSkeleton(
            episode_key="episode",
            top_source_aliases=("s01",),
            slots=(
                HostProjectionSlot(
                    ref="i01",
                    kind=EpisodeItemKind.DECISION,
                    source_aliases=("s02",),
                ),
            ),
        )
