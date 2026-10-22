from qq_hermes_bridge.episodic_memory_contracts import (
    EpisodeItemKind, EpisodeLifecycle, EpisodeProjectionItem, EpisodeProjectionProposal,
)
from test_memory_tools import setup_store, add_turn, NOW


def test_long_overlapping_commitments_do_not_break_next_learning_snapshot(tmp_path):
    service, archive, repo, _ = setup_store(tmp_path)
    candidate = add_turn(service, archive, repo)
    repo.transition_episode("episode-a", EpisodeLifecycle.DORMANT, at=NOW+1)
    text = "虚构采购计划先确认规格再确认到货日期然后核对预算。" * 6
    proposal = EpisodeProjectionProposal(
        projector_version="invented-v1", episode_key="episode-a", topic_label="采购",
        summary="待确认采购计划", source_turn_keys=(candidate.turn_key,),
        items=tuple(EpisodeProjectionItem(item_ref=f"item-{i}", kind=kind,
            text=text, source_turn_keys=(candidate.turn_key,)) for i, kind in enumerate(
                (EpisodeItemKind.COMMITMENT, EpisodeItemKind.OPEN_QUESTION))),
    )
    assert repo.store_projection(proposal, revision_key="revision-a", created_at=NOW+2).status == "stored"
    context = repo.segmentation_context(now=NOW+3)
    terms = context.episodes[0].unresolved_terms
    assert terms and len(terms) <= 32 and len(terms) == len(set(terms))
    assert all(len(term) <= 80 for term in terms)
    assert any(item["item_text"] == text for item in repo.get_episode_private("episode-a")["items"])
