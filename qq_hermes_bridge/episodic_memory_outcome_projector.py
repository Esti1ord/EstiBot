"""Outcome-anchored deterministic extractive projection for episodic memory."""
from __future__ import annotations

from .episodic_memory_contracts import (
    EpisodeItemKind,
    EpisodeProjectionItem,
    EpisodeProjectionProposal,
)
from .episodic_memory_extractive_projector import (
    MAX_ITEM_CHARS,
    MAX_TOTAL_TEXT_CHARS,
    ExtractiveClause,
    _clauses_for_aliases,
    extractive_clauses,
    render_extractive_projection,
)
from .episodic_memory_host_projector import build_host_projection_skeleton
from .episodic_memory_projector import ProjectionRunResult
from .episodic_memory_source_reader import ProjectionSourceSnapshot


OUTCOME_ANCHORED_PROJECTOR_VERSION = (
    "episodic-projector-v5-outcome-anchored-extractive"
)
OUTCOME_ANCHORED_RENDERER_VERSION = "episode-outcome-anchored-renderer-v1"


def _required_source_join(
    clauses: tuple[ExtractiveClause, ...],
    aliases: tuple[str, ...],
    maximum: int,
) -> str:
    if (
        type(aliases) is not tuple
        or len(aliases) < 2
        or type(maximum) is not int
        or type(maximum) is bool
        or maximum < len(aliases) * 2 - 1
    ):
        return ""
    first_clauses = _clauses_for_aliases(clauses, aliases)
    first_by_alias: dict[str, ExtractiveClause] = {}
    for clause in first_clauses:
        first_by_alias.setdefault(clause.source_alias, clause)
    if any(alias not in first_by_alias for alias in aliases):
        return ""

    remaining_chars = maximum - (len(aliases) - 1)
    remaining_sources = len(aliases)
    selected: list[str] = []
    for alias in aliases:
        capacity = remaining_chars // remaining_sources
        text = first_by_alias[alias].text
        fragment = text if len(text) <= capacity else text[:capacity].rstrip()
        if not fragment:
            return ""
        selected.append(fragment)
        remaining_chars -= len(fragment)
        remaining_sources -= 1
    return "；".join(selected)


def render_outcome_anchored_projection(
    snapshot: ProjectionSourceSnapshot,
) -> ProjectionRunResult:
    base = render_extractive_projection(snapshot)
    if base.status != "ok" or base.proposal is None:
        return base
    try:
        skeleton = build_host_projection_skeleton(snapshot)
        clauses = extractive_clauses(snapshot)
        slots = {slot.ref: slot for slot in skeleton.slots}
        items: list[EpisodeProjectionItem] = []
        total_chars = len(base.proposal.topic_label) + len(base.proposal.summary)
        for item in base.proposal.items:
            text = item.text
            if item.kind is EpisodeItemKind.OUTCOME:
                slot = slots.get(item.item_ref)
                if slot is None or slot.kind is not EpisodeItemKind.OUTCOME:
                    return ProjectionRunResult("malformed")
                text = _required_source_join(
                    clauses,
                    slot.source_aliases,
                    MAX_ITEM_CHARS,
                )
                if not text:
                    continue
            total_chars += len(text)
            if total_chars > MAX_TOTAL_TEXT_CHARS:
                return ProjectionRunResult("malformed")
            items.append(
                EpisodeProjectionItem(
                    item_ref=item.item_ref,
                    kind=item.kind,
                    text=text,
                    source_turn_keys=item.source_turn_keys,
                )
            )
        proposal = EpisodeProjectionProposal(
            projector_version=OUTCOME_ANCHORED_PROJECTOR_VERSION,
            episode_key=base.proposal.episode_key,
            topic_label=base.proposal.topic_label,
            summary=base.proposal.summary,
            source_turn_keys=base.proposal.source_turn_keys,
            items=tuple(items),
        )
    except (AttributeError, KeyError, TypeError, ValueError):
        return ProjectionRunResult("malformed")
    return ProjectionRunResult(
        "ok",
        proposal=proposal,
        source_count=base.source_count,
        item_count=len(items),
        response_bytes=0,
    )


class OutcomeAnchoredExtractiveEpisodeProjector:
    """Zero-provider projector with source-complete outcome item text."""

    version = OUTCOME_ANCHORED_PROJECTOR_VERSION

    def project(self, snapshot: ProjectionSourceSnapshot) -> ProjectionRunResult:
        return render_outcome_anchored_projection(snapshot)
