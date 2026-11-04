"""Pure typed contracts for provider-neutral prompt composition.

The contracts in this module intentionally know nothing about the runtime,
providers, transports, or group storage.  Content-bearing fields are immutable
and hidden from repr so diagnostics and exceptions cannot accidentally expose
chat or prompt text.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal, TYPE_CHECKING

if TYPE_CHECKING:
    from .conversation_view import SourceRecord


PromptKind = Literal["direct", "proactive"]
MessageRole = Literal["system", "user", "assistant"]
# Initial rendered snapshots only; native tool sessions use their character budget.
MAX_PROMPT_MESSAGES = 128
EnvelopeLayer = Literal[
    "hard_invariant",
    "current_task",
    "conversation_state",
    "stable_identity",
    "group_style",
    "user_preference",
    "old_summary",
]
EnvelopeTrust = Literal["trusted", "untrusted"]


# One authoritative precedence contract.  Lower values are stronger.
PROMPT_PRECEDENCE: dict[EnvelopeLayer, int] = {
    "hard_invariant": 0,
    "current_task": 10,
    "conversation_state": 20,
    "stable_identity": 30,
    "user_preference": 40,
    "group_style": 50,
    "old_summary": 60,
}
_SAFE_PART_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_SAFE_PROFILE_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_MAX_ENVELOPE_PARTS = 128


def _safe_tuple(value: object, *, item_type: type, field_name: str, max_items: int) -> tuple:
    """Copy only ordinary bounded containers without invoking hostile iterators."""
    if type(value) not in {tuple, list}:
        raise TypeError(f"{field_name} must be a tuple or list")
    if len(value) > max_items:
        raise ValueError(f"{field_name} has too many items")
    copied = tuple(value)
    if not all(type(item) is item_type for item in copied):
        raise TypeError(f"{field_name} contains invalid values")
    return copied


def _safe_profile(value: object) -> str:
    if type(value) is not str or not _SAFE_PROFILE_RE.fullmatch(value):
        raise ValueError("invalid prompt envelope profile")
    return value


@dataclass(frozen=True)
class PromptEnvelopePart:
    key: str
    layer: EnvelopeLayer
    trust: EnvelopeTrust
    content: str = field(repr=False)
    original_char_count: int | None = None

    def __post_init__(self) -> None:
        if type(self.key) is not str or not _SAFE_PART_KEY_RE.fullmatch(self.key):
            raise ValueError("invalid prompt envelope part key")
        if type(self.layer) is not str or self.layer not in PROMPT_PRECEDENCE:
            raise ValueError("invalid prompt envelope layer")
        if type(self.trust) is not str or self.trust not in {"trusted", "untrusted"}:
            raise ValueError("invalid prompt envelope trust")
        if type(self.content) is not str:
            raise TypeError("prompt envelope content must be text")
        if self.original_char_count is not None and (
            type(self.original_char_count) is not int or self.original_char_count < len(self.content)
        ):
            raise ValueError("invalid prompt envelope original count")

    def __repr__(self) -> str:
        return (
            "PromptEnvelopePart("
            f"key={self.key!r}, layer={self.layer!r}, trust={self.trust!r}, "
            f"char_count={len(self.content)}, original_char_count={self.original_char_count!r})"
        )


@dataclass(frozen=True)
class PromptEnvelope:
    kind: PromptKind
    parts: tuple[PromptEnvelopePart, ...]
    profile: str = "rich"
    total_budget_chars: int | None = None
    total_truncated: bool = False

    def __post_init__(self) -> None:
        if type(self.kind) is not str or self.kind not in {"direct", "proactive"}:
            raise ValueError("invalid prompt envelope kind")
        object.__setattr__(self, "parts", _safe_tuple(
            self.parts,
            item_type=PromptEnvelopePart,
            field_name="prompt envelope parts",
            max_items=_MAX_ENVELOPE_PARTS,
        ))
        object.__setattr__(self, "profile", _safe_profile(self.profile))
        if self.total_budget_chars is not None and (
            type(self.total_budget_chars) is not int or self.total_budget_chars <= 0
        ):
            raise ValueError("invalid prompt envelope total budget")
        if type(self.total_truncated) is not bool:
            raise TypeError("prompt envelope truncation flag must be boolean")

    def __repr__(self) -> str:
        return (
            "PromptEnvelope("
            f"kind={self.kind!r}, part_count={len(self.parts)}, profile={self.profile!r}, "
            f"total_budget_chars={self.total_budget_chars!r}, total_truncated={self.total_truncated!r})"
        )

    def ordered_parts(self) -> tuple[PromptEnvelopePart, ...]:
        indexed = enumerate(self.parts)
        return tuple(
            item
            for _index, item in sorted(
                indexed,
                key=lambda pair: (PROMPT_PRECEDENCE[pair[1].layer], pair[0]),
            )
        )

    def parts_named(self, *keys: str) -> tuple[PromptEnvelopePart, ...]:
        wanted = frozenset(keys)
        return tuple(part for part in self.parts if part.key in wanted)

    @property
    def hard_invariant_policy(self) -> tuple[PromptEnvelopePart, ...]:
        return self.parts_named("hard_invariant_policy")

    @property
    def stable_identity(self) -> tuple[PromptEnvelopePart, ...]:
        return self.parts_named("stable_identity")

    @property
    def reply_brief(self) -> tuple[PromptEnvelopePart, ...]:
        return self.parts_named("reply_brief", "reply_brief_placeholder")

    @property
    def administrator_preferences(self) -> tuple[PromptEnvelopePart, ...]:
        return self.parts_named("persona")

    @property
    def untrusted_chat(self) -> tuple[PromptEnvelopePart, ...]:
        return self.parts_named("current_message", "quoted_context", "recent_context", "summary_context")

    @property
    def untrusted_evidence(self) -> tuple[PromptEnvelopePart, ...]:
        return self.parts_named("external_search", "media_context")

    @property
    def dynamic_style_card(self) -> tuple[PromptEnvelopePart, ...]:
        return self.parts_named("style_card", "self_learning", "style_examples", "proactive_examples")

    @property
    def output_contract(self) -> tuple[PromptEnvelopePart, ...]:
        return self.parts_named("output_contract")


@dataclass(frozen=True)
class PromptMessage:
    role: MessageRole
    content: str = field(repr=False)

    def __post_init__(self) -> None:
        if type(self.role) is not str or self.role not in {"system", "user", "assistant"}:
            raise ValueError("invalid prompt message role")
        if type(self.content) is not str:
            raise TypeError("prompt message content must be text")

    def __repr__(self) -> str:
        return f"PromptMessage(role={self.role!r}, char_count={len(self.content)})"


@dataclass(frozen=True)
class PromptPartDiagnostic:
    key: str
    layer: EnvelopeLayer
    trust: EnvelopeTrust
    precedence: int
    original_char_count: int
    rendered_char_count: int
    truncated: bool

    def __post_init__(self) -> None:
        if type(self.key) is not str or not _SAFE_PART_KEY_RE.fullmatch(self.key):
            raise ValueError("invalid prompt diagnostic key")
        if type(self.layer) is not str or self.layer not in PROMPT_PRECEDENCE:
            raise ValueError("invalid prompt diagnostic layer")
        if type(self.trust) is not str or self.trust not in {"trusted", "untrusted"}:
            raise ValueError("invalid prompt diagnostic trust")
        for value in (self.precedence, self.original_char_count, self.rendered_char_count):
            if type(value) is not int or value < 0:
                raise ValueError("invalid prompt diagnostic count")
        if type(self.truncated) is not bool:
            raise TypeError("prompt diagnostic truncation flag must be boolean")


@dataclass(frozen=True)
class RenderedPromptEnvelope:
    messages: tuple[PromptMessage, ...]
    compatibility_text: str
    diagnostics: tuple[PromptPartDiagnostic, ...]
    profile: str = "rich"
    total_budget_chars: int | None = None
    total_truncated: bool = False
    source_text: str | None = field(default=None, repr=False)
    view_refs: tuple[str, ...] = field(default=(), repr=False)
    # Host-owned records, never recovered by parsing model-visible JSON.
    view_sources: tuple[SourceRecord, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "messages", _safe_tuple(
            self.messages,
            item_type=PromptMessage,
            field_name="rendered messages",
            max_items=MAX_PROMPT_MESSAGES,
        ))
        object.__setattr__(self, "diagnostics", _safe_tuple(
            self.diagnostics,
            item_type=PromptPartDiagnostic,
            field_name="rendered diagnostics",
            max_items=_MAX_ENVELOPE_PARTS,
        ))
        if type(self.compatibility_text) is not str:
            raise TypeError("compatibility prompt must be text")
        if type(self.view_refs) is not tuple or any(type(v) is not str for v in self.view_refs):
            raise TypeError("invalid view refs")
        from .conversation_view import validate_sources
        validate_sources(self.view_sources, self.view_refs)
        if self.source_text is not None and type(self.source_text) is not str:
            raise TypeError("prompt source projection must be text")
        object.__setattr__(self, "profile", _safe_profile(self.profile))
        if self.total_budget_chars is not None and (
            type(self.total_budget_chars) is not int or self.total_budget_chars <= 0
        ):
            raise ValueError("invalid rendered prompt total budget")
        if type(self.total_truncated) is not bool:
            raise TypeError("rendered prompt truncation flag must be boolean")

    def __repr__(self) -> str:
        return (
            "RenderedPromptEnvelope("
            f"message_count={len(self.messages)}, char_count={len(self.compatibility_text)}, "
            f"part_count={len(self.diagnostics)}, profile={self.profile!r}, "
            f"total_budget_chars={self.total_budget_chars!r}, total_truncated={self.total_truncated!r})"
        )
