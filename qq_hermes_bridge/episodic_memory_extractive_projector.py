"""Deterministic source-extractive projection for episodic memory."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .background_facts_extractor import contains_authentication_secret
from .episodic_memory_contracts import (
    EpisodeItemKind,
    EpisodeProjectionItem,
    EpisodeProjectionProposal,
    EpisodeRelation,
)
from .episodic_memory_host_projector import (
    HostProjectionSkeleton,
    build_host_projection_skeleton,
)
from .episodic_memory_projector import ProjectionRunResult
from .episodic_memory_source_reader import ProjectionSourceSnapshot


EXTRACTIVE_PROJECTOR_VERSION = "episodic-projector-v4-deterministic-extractive"
EXTRACTIVE_RENDERER_VERSION = "episode-extractive-renderer-v1"
MAX_TOPIC_CHARS = 120
MAX_SUMMARY_CHARS = 600
MAX_ITEM_CHARS = 360
MAX_TOTAL_TEXT_CHARS = 3_200
MAX_CLAUSES_PER_SOURCE = 12
MAX_CLAUSE_CHARS = 600
_CLAUSE_RE = re.compile(r"[^。！？!?；;\n]+[。！？!?；;]?")


@dataclass(frozen=True, slots=True, repr=False)
class ExtractiveClause:
    source_alias: str
    start: int
    end: int
    text: str = field(repr=False)

    def __post_init__(self) -> None:
        if type(self.source_alias) is not str or re.fullmatch(r"s[0-9]{2}", self.source_alias) is None:
            raise ValueError("invalid extractive source")
        if (
            type(self.start) is not int
            or type(self.end) is not int
            or type(self.start) is bool
            or type(self.end) is bool
            or not 0 <= self.start < self.end
        ):
            raise ValueError("invalid extractive offsets")
        if type(self.text) is not str or not 1 <= len(self.text) <= MAX_CLAUSE_CHARS:
            raise ValueError("invalid extractive text")


def _normalized(value: str) -> str:
    return " ".join(value.replace("\r", " ").replace("\n", " ").split())


def _source_clauses(text: str, alias: str) -> tuple[ExtractiveClause, ...]:
    clauses: list[ExtractiveClause] = []
    for match in _CLAUSE_RE.finditer(text):
        start, end = match.span()
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        while start < end and len(clauses) < MAX_CLAUSES_PER_SOURCE:
            chunk_end = min(end, start + MAX_CLAUSE_CHARS)
            raw = text[start:chunk_end]
            normalized = _normalized(raw)
            if normalized:
                clauses.append(
                    ExtractiveClause(
                        source_alias=alias,
                        start=start,
                        end=chunk_end,
                        text=normalized,
                    )
                )
            start = chunk_end
        if len(clauses) >= MAX_CLAUSES_PER_SOURCE:
            break
    return tuple(clauses)


def extractive_clauses(
    snapshot: ProjectionSourceSnapshot,
) -> tuple[ExtractiveClause, ...]:
    build_host_projection_skeleton(snapshot)
    clauses: list[ExtractiveClause] = []
    for turn in snapshot.turns:
        clauses.extend(_source_clauses(turn.text, turn.alias))
    return tuple(clauses)


def _bounded_join(clauses: tuple[ExtractiveClause, ...], maximum: int) -> str:
    selected: list[str] = []
    used = 0
    for clause in clauses:
        separator = 1 if selected else 0
        available = maximum - used - separator
        if available <= 0:
            break
        text = clause.text
        if len(text) > available:
            text = _normalized(text[:available])
        if not text:
            continue
        selected.append(text)
        used += separator + len(text)
    return "；".join(selected)


def _clauses_for_aliases(
    clauses: tuple[ExtractiveClause, ...],
    aliases: tuple[str, ...],
) -> tuple[ExtractiveClause, ...]:
    by_alias: dict[str, list[ExtractiveClause]] = {}
    for clause in clauses:
        if clause.source_alias in aliases:
            by_alias.setdefault(clause.source_alias, []).append(clause)
    return tuple(
        clause
        for alias in aliases
        for clause in by_alias.get(alias, ())
    )


def _summary_aliases(
    snapshot: ProjectionSourceSnapshot,
    skeleton: HostProjectionSkeleton,
) -> tuple[str, ...]:
    top = skeleton.top_source_aliases
    relation_by_alias = {turn.alias: turn.relation for turn in snapshot.turns}
    correction_indices = [
        index
        for index, alias in enumerate(top)
        if relation_by_alias[alias]
        in {EpisodeRelation.CORRECTION, EpisodeRelation.SUPERSESSION}
    ]
    if not correction_indices:
        return top
    return top[correction_indices[-1]:]


def _item_aliases(kind: EpisodeItemKind, aliases: tuple[str, ...]) -> tuple[str, ...]:
    if kind in {EpisodeItemKind.DECISION, EpisodeItemKind.OUTCOME}:
        return aliases[-1:]
    if kind in {EpisodeItemKind.OPEN_QUESTION, EpisodeItemKind.COMMITMENT}:
        return aliases[:1]
    return aliases


def render_extractive_projection(
    snapshot: ProjectionSourceSnapshot,
) -> ProjectionRunResult:
    try:
        skeleton = build_host_projection_skeleton(snapshot)
        clauses = extractive_clauses(snapshot)
    except (AttributeError, TypeError, ValueError):
        return ProjectionRunResult("invalid")
    if any(contains_authentication_secret(turn.text) for turn in snapshot.turns):
        return ProjectionRunResult("rejected_secret")
    top_clauses = _clauses_for_aliases(clauses, skeleton.top_source_aliases)
    topic = _bounded_join(top_clauses[:1], MAX_TOPIC_CHARS)
    summary = _bounded_join(
        _clauses_for_aliases(clauses, _summary_aliases(snapshot, skeleton)),
        MAX_SUMMARY_CHARS,
    )
    if not topic or not summary:
        return ProjectionRunResult("abstained")
    alias_to_key = {turn.alias: turn.turn_key for turn in snapshot.turns}
    items: list[EpisodeProjectionItem] = []
    total_chars = len(topic) + len(summary)
    try:
        for slot in skeleton.slots:
            selected_aliases = _item_aliases(slot.kind, slot.source_aliases)
            text = _bounded_join(
                _clauses_for_aliases(clauses, selected_aliases),
                MAX_ITEM_CHARS,
            )
            if not text:
                continue
            total_chars += len(text)
            if total_chars > MAX_TOTAL_TEXT_CHARS:
                return ProjectionRunResult("malformed")
            items.append(
                EpisodeProjectionItem(
                    item_ref=slot.ref,
                    kind=slot.kind,
                    text=text,
                    source_turn_keys=tuple(
                        alias_to_key[alias] for alias in slot.source_aliases
                    ),
                )
            )
        proposal = EpisodeProjectionProposal(
            projector_version=EXTRACTIVE_PROJECTOR_VERSION,
            episode_key=snapshot.episode_key,
            topic_label=topic,
            summary=summary,
            source_turn_keys=tuple(
                alias_to_key[alias] for alias in skeleton.top_source_aliases
            ),
            items=tuple(items),
        )
    except (KeyError, TypeError, ValueError):
        return ProjectionRunResult("malformed")
    return ProjectionRunResult(
        "ok",
        proposal=proposal,
        source_count=len(skeleton.top_source_aliases),
        item_count=len(items),
        response_bytes=0,
    )


class DeterministicExtractiveEpisodeProjector:
    """Zero-provider projector that renders only authorized source substrings."""

    version = EXTRACTIVE_PROJECTOR_VERSION

    def project(self, snapshot: ProjectionSourceSnapshot) -> ProjectionRunResult:
        return render_extractive_projection(snapshot)
