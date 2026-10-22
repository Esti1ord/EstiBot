"""Read-only adapters from existing background owners into typed evidence.

The adapters accept already-loaded owner values. They never read or rewrite the
persona, people, knowledge, context, style, or archive stores themselves.
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field
from typing import Callable

from . import dialogue_frame
from .background_facts_contracts import (
    MAX_QUERY_CHARS,
    BackgroundEvidence,
    BackgroundEvidenceBundle,
    BackgroundQuery,
    EvidenceAuthority,
    EvidenceSource,
    FactKind,
    Freshness,
)
from .background_facts_repository import lexical_tokens


_MAX_SOURCE_CHARS = 20_000
_MAX_ITEMS_PER_SOURCE = 128
_MAX_FRAME_TOPIC_TURNS = 4
_MAX_FRAME_TOPIC_TERMS = 16
_MAX_CURRENT_TOPIC_TOKENS = 16


def query_from_conversation_frame(
    frame: object,
    *,
    opaque_key: Callable[[int, str, object], str],
    max_facts: int = 8,
    max_chars: int = 1200,
) -> BackgroundQuery:
    """Derive one bounded retrieval query from the immutable entry snapshot."""
    if type(frame) is not dialogue_frame.ConversationFrame:
        raise TypeError("invalid conversation frame")
    group_id = frame.current.group_id
    if type(group_id) is not int or group_id <= 0 or not callable(opaque_key):
        raise ValueError("invalid conversation frame")

    text = (
        frame.prompt_user_text
        if frame.route is dialogue_frame.DialogueRoute.DIRECT
        else frame.current_user_text
    ).strip()
    if not text:
        text = frame.current.text_without_mentions.strip()
    text = text[:MAX_QUERY_CHARS]

    participant_values: list[str] = []
    if frame.current.user_id:
        participant_values.append(frame.current.user_id)

    participant_keys: list[str] = []
    for value in dict.fromkeys(participant_values):
        try:
            key = opaque_key(group_id, "speaker", value)
        except Exception:
            continue
        if type(key) is str and key:
            participant_keys.append(key)

    current_tokens = set(lexical_tokens(text))
    topic_terms: list[str] = []
    if len(current_tokens) <= _MAX_CURRENT_TOPIC_TOKENS:
        for turn in reversed(frame.recent_turns[-_MAX_FRAME_TOPIC_TURNS:]):
            if turn.is_pending_bot:
                continue
            for token in lexical_tokens(turn.text):
                if token in current_tokens or token in topic_terms:
                    continue
                topic_terms.append(token)
                if len(topic_terms) >= _MAX_FRAME_TOPIC_TERMS:
                    break
            if len(topic_terms) >= _MAX_FRAME_TOPIC_TERMS:
                break

    return BackgroundQuery(
        group_id=group_id,
        text=text,
        participant_keys=tuple(participant_keys),
        topic_terms=tuple(topic_terms),
        max_facts=max_facts,
        max_chars=max_chars,
    )


@dataclass(frozen=True, slots=True)
class ExistingBackgroundInputs:
    group_id: int
    persona: str = field(default="", repr=False)
    people: str = field(default="", repr=False)
    knowledge: str = field(default="", repr=False)
    recent_turns: tuple[str, ...] = field(default=(), repr=False)
    summaries: tuple[str, ...] = field(default=(), repr=False)
    style_state_available: bool = False
    archive_index_available: bool = False

    def __post_init__(self) -> None:
        if type(self.group_id) is not int or self.group_id <= 0:
            raise ValueError("invalid group")
        for value in (self.persona, self.people, self.knowledge):
            if type(value) is not str or len(value) > _MAX_SOURCE_CHARS:
                raise ValueError("invalid owner text")
        for values in (self.recent_turns, self.summaries):
            if type(values) is not tuple or len(values) > _MAX_ITEMS_PER_SOURCE:
                raise ValueError("invalid owner items")
            if any(type(item) is not str or len(item) > 4000 for item in values):
                raise ValueError("invalid owner item")
        if type(self.style_state_available) is not bool or type(self.archive_index_available) is not bool:
            raise TypeError("invalid owner availability")


@dataclass(frozen=True, slots=True)
class ExistingBackgroundSnapshot:
    bundle: BackgroundEvidenceBundle = field(repr=False)
    persona_available: bool
    people_available: bool
    knowledge_available: bool
    recent_count: int
    summary_count: int
    style_state_available: bool
    archive_index_available: bool

    def safe_summary(self) -> dict[str, object]:
        return {
            "status": self.bundle.status,
            "candidate_count": self.bundle.candidate_count,
            "selected_count": self.bundle.selected_count,
            "rendered_chars": self.bundle.rendered_chars,
            "persona_available": self.persona_available,
            "people_available": self.people_available,
            "knowledge_available": self.knowledge_available,
            "recent_count": self.recent_count,
            "summary_count": self.summary_count,
            "style_state_available": self.style_state_available,
            "archive_index_available": self.archive_index_available,
            "content_hidden": True,
        }


def _lines(value: str) -> tuple[str, ...]:
    result: list[str] = []
    for raw in value.splitlines():
        line = " ".join(raw.replace("\r", " ").split())
        if not line or line.startswith("#"):
            continue
        result.append(line[:800])
        if len(result) >= _MAX_ITEMS_PER_SOURCE:
            break
    return tuple(result)


def _opaque_key(secret: bytes, group_id: int, source: EvidenceSource, text: str) -> str:
    payload = f"{group_id}:{source.value}:{text}".encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


def adapt_existing_background(
    inputs: ExistingBackgroundInputs,
    query: BackgroundQuery,
    *,
    key_secret: bytes,
) -> ExistingBackgroundSnapshot:
    """Normalize current owners without mutating or duplicating their stores."""
    if type(inputs) is not ExistingBackgroundInputs or type(query) is not BackgroundQuery:
        raise TypeError("invalid background adapter input")
    if query.group_id != inputs.group_id:
        raise ValueError("cross-group adapter query")
    if type(key_secret) is not bytes or len(key_secret) < 16:
        raise ValueError("invalid adapter key secret")

    candidates: list[tuple[float, BackgroundEvidence]] = []
    query_tokens = set(lexical_tokens(query.text, *query.topic_terms))
    sources = (
        (EvidenceSource.PERSONA, _lines(inputs.persona), FactKind.GROUP_NORM,
         EvidenceAuthority.ADMINISTRATOR_CURATED, 1.0, Freshness.TIMELESS),
        (EvidenceSource.PEOPLE, _lines(inputs.people), FactKind.PERSON_ATTRIBUTE,
         EvidenceAuthority.ADMINISTRATOR_CURATED, 1.0, Freshness.TIMELESS),
        (EvidenceSource.KNOWLEDGE, _lines(inputs.knowledge), FactKind.EXTERNAL_CLAIM,
         EvidenceAuthority.ADMINISTRATOR_CURATED, 1.0, Freshness.TIMELESS),
        (EvidenceSource.RECENT_TURN, inputs.recent_turns, FactKind.GROUP_EVENT,
         EvidenceAuthority.PARTICIPANT_OBSERVED, 0.8, Freshness.ACTIVE),
        (EvidenceSource.SUMMARY, inputs.summaries, FactKind.RECURRING_TOPIC,
         EvidenceAuthority.SYSTEM_INFERRED, 0.65, Freshness.AGING),
    )
    for source, items, kind, authority, confidence, freshness in sources:
        for index, raw in enumerate(items[:_MAX_ITEMS_PER_SOURCE]):
            text = " ".join(raw.replace("\r", " ").replace("\n", " ").split())[:800]
            if not text:
                continue
            item_tokens = set(lexical_tokens(text))
            overlap = len(query_tokens & item_tokens)
            if query_tokens and overlap == 0:
                continue
            key = _opaque_key(key_secret, inputs.group_id, source, f"{index}:{text}")
            evidence = BackgroundEvidence(
                fact_key=key,
                text=text,
                kind=kind,
                source=source,
                authority=authority,
                confidence=confidence,
                freshness=freshness,
                support_count=1,
                distinct_speakers=1,
                deletion_key=key,
            )
            candidates.append((overlap * 2.0 + confidence, evidence))
    candidates.sort(key=lambda item: (-item[0], item[1].source.value, item[1].fact_key))

    selected: list[BackgroundEvidence] = []
    rendered_chars = 0
    for _score, evidence in candidates:
        cost = len(evidence.text) + (1 if selected else 0)
        if rendered_chars + cost > query.max_chars:
            continue
        selected.append(evidence)
        rendered_chars += cost
        if len(selected) >= query.max_facts:
            break
    bundle = BackgroundEvidenceBundle(
        status="selected" if selected else "empty",
        evidence=tuple(selected),
        candidate_count=len(candidates),
        selected_count=len(selected),
        rendered_chars=rendered_chars,
    )
    return ExistingBackgroundSnapshot(
        bundle=bundle,
        persona_available=bool(inputs.persona.strip()),
        people_available=bool(inputs.people.strip()),
        knowledge_available=bool(inputs.knowledge.strip()),
        recent_count=len(inputs.recent_turns),
        summary_count=len(inputs.summaries),
        style_state_available=inputs.style_state_available,
        archive_index_available=inputs.archive_index_available,
    )


def merge_evidence_bundles(
    query: BackgroundQuery,
    *bundles: BackgroundEvidenceBundle,
) -> BackgroundEvidenceBundle:
    """Merge already-ranked source bundles into one bounded, deduplicated bundle."""
    if type(query) is not BackgroundQuery or any(type(bundle) is not BackgroundEvidenceBundle for bundle in bundles):
        raise TypeError("invalid evidence bundle")
    selected: list[BackgroundEvidence] = []
    seen: set[str] = set()
    rendered_chars = 0
    candidate_count = 0
    for bundle in bundles:
        candidate_count += max(0, bundle.candidate_count)
        for evidence in bundle.evidence:
            if evidence.fact_key in seen:
                continue
            cost = len(evidence.text) + (1 if selected else 0)
            if rendered_chars + cost > query.max_chars:
                continue
            seen.add(evidence.fact_key)
            selected.append(evidence)
            rendered_chars += cost
            if len(selected) >= query.max_facts:
                break
        if len(selected) >= query.max_facts:
            break
    return BackgroundEvidenceBundle(
        status="selected" if selected else "empty",
        evidence=tuple(selected),
        candidate_count=candidate_count,
        selected_count=len(selected),
        rendered_chars=rendered_chars,
    )
