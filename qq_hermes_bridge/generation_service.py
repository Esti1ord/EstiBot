"""Provider-neutral text generation service contracts."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

from . import conversation_view, conversation_voice, model_output
from .search.evidence_capsule import PublicRecord
from .prompt_envelope import MAX_PROMPT_MESSAGES, PromptMessage


GenerationProfile = Literal["standard", "direct", "direct_strong"]
_SAFE_PURPOSE_RE = re.compile(r"^[a-z][a-z0-9_]{0,79}$")


class StructuredPromptText(str):
    """String-compatible prompt carrying optional structured provider roles."""

    messages: tuple[PromptMessage, ...]
    naturalness_context: model_output.NaturalnessContext | None
    voice_context: conversation_voice.VoiceContext | None
    public_records: tuple[PublicRecord, ...]
    visible_history: tuple[tuple[str, int], ...]
    source_text: str | None
    view_refs: tuple[str, ...]
    view_sources: tuple[conversation_view.SourceRecord, ...]

    def __new__(
        cls,
        compatibility_prompt: str,
        messages: tuple[PromptMessage, ...],
        naturalness_context: model_output.NaturalnessContext | None = None,
        voice_context: conversation_voice.VoiceContext | None = None,
        public_records: tuple[PublicRecord, ...] = (),
        visible_history: tuple[tuple[str, int], ...] = (),
        source_text: str | None = None,
        view_refs: tuple[str, ...] = (),
        view_sources: tuple[conversation_view.SourceRecord, ...] = (),
    ):
        if type(view_refs) is not tuple or any(type(v) is not str for v in view_refs):
            raise TypeError("invalid structured view refs")
        conversation_view.validate_sources(view_sources, view_refs)
        if type(compatibility_prompt) is not str:
            raise TypeError("structured compatibility prompt must be text")
        if source_text is not None and type(source_text) is not str:
            raise TypeError("structured source projection must be text")
        if type(messages) not in {tuple, list}:
            raise TypeError("structured messages must be a tuple or list")
        copied = tuple(messages)
        if len(copied) > MAX_PROMPT_MESSAGES or not all(type(message) is PromptMessage for message in copied):
            raise TypeError("structured messages contain invalid values")
        if naturalness_context is not None and type(naturalness_context) is not model_output.NaturalnessContext:
            raise TypeError("invalid structured prompt naturalness context")
        if voice_context is not None and type(voice_context) is not conversation_voice.VoiceContext:
            raise TypeError("invalid structured prompt voice context")
        if type(public_records) is not tuple or not all(type(r) is PublicRecord for r in public_records):
            raise TypeError("invalid structured public records")
        if type(visible_history) is not tuple or not all(
                type(r) is tuple and len(r) == 2 and type(r[0]) is str and r[0]
                and type(r[1]) is int and 1 <= r[1] <= 100 for r in visible_history):
            raise TypeError("invalid visible history pointers")
        value = str.__new__(cls, compatibility_prompt)
        object.__setattr__(value, "messages", copied)
        object.__setattr__(value, "naturalness_context", naturalness_context)
        object.__setattr__(value, "voice_context", voice_context)
        object.__setattr__(value, "public_records", public_records)
        object.__setattr__(value, "visible_history", visible_history)
        object.__setattr__(value, "source_text", source_text)
        object.__setattr__(value, "view_refs", view_refs)
        object.__setattr__(value, "view_sources", view_sources)
        return value

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("structured prompt is immutable")

    def __reduce_ex__(self, protocol: int) -> tuple[
        object, tuple[str, tuple[PromptMessage, ...], model_output.NaturalnessContext | None,
                      conversation_voice.VoiceContext | None, tuple[PublicRecord, ...], tuple[tuple[str, int], ...], str | None, tuple[str, ...], tuple[conversation_view.SourceRecord, ...]],
    ]:
        return type(self), (str(self), self.messages, self.naturalness_context, self.voice_context, self.public_records, self.visible_history, self.source_text, self.view_refs, self.view_sources)

    def __repr__(self) -> str:
        return (
            "StructuredPromptText("
            f"char_count={len(self)}, message_count={len(self.messages)}, "
            f"naturalness_context={self.naturalness_context is not None}, "
            f"voice_context={self.voice_context is not None})"
        )


@dataclass(frozen=True)
class GenerationRequest:
    prompt: str = field(default="", repr=False)
    messages: tuple[PromptMessage, ...] = ()
    compatibility_prompt: str = field(default="", repr=False)
    group_id: int | None = None
    purpose: str = "unknown"
    use_context: bool = True
    profile: GenerationProfile = "standard"

    def __post_init__(self) -> None:
        if type(self.prompt) is not str or type(self.compatibility_prompt) is not str:
            raise TypeError("generation prompts must be text")
        if type(self.messages) not in {tuple, list}:
            raise TypeError("generation messages must be a tuple or list")
        messages = tuple(self.messages)
        if len(messages) > MAX_PROMPT_MESSAGES or not all(type(message) is PromptMessage for message in messages):
            raise TypeError("generation messages must be PromptMessage values")
        object.__setattr__(self, "messages", messages)
        if not self.prompt and not self.messages and not self.compatibility_prompt:
            raise ValueError("generation request requires prompt content")
        if self.group_id is not None and type(self.group_id) is not int:
            raise TypeError("generation group scope must be an integer")
        if type(self.purpose) is not str or not _SAFE_PURPOSE_RE.fullmatch(self.purpose):
            raise ValueError("invalid generation purpose")
        if type(self.use_context) is not bool:
            raise TypeError("generation context flag must be boolean")
        if type(self.profile) is not str or self.profile not in {"standard", "direct", "direct_strong"}:
            raise ValueError("invalid generation profile")

    def legacy_prompt(self) -> str:
        """Return the explicit safe single-message fallback for old adapters."""
        if self.compatibility_prompt:
            return self.compatibility_prompt
        if self.prompt:
            return self.prompt
        return "\n\n".join(
            f"## {message.role.upper()}\n{message.content}"
            for message in self.messages
        )

    def __repr__(self) -> str:
        return (
            "GenerationRequest("
            f"prompt_chars={len(self.prompt)}, message_count={len(self.messages)}, "
            f"compatibility_prompt_chars={len(self.compatibility_prompt)}, "
            f"group_id_set={self.group_id is not None}, purpose={self.purpose!r}, "
            f"use_context={self.use_context!r}, profile={self.profile!r})"
        )


@dataclass(frozen=True)
class GenerationResult:
    ok: bool
    text: str
    reason: str = ""
    metadata: dict[str, Any] | None = None

    @classmethod
    def from_mapping(cls, value: dict[str, Any] | None) -> "GenerationResult":
        data = dict(value or {})
        text = str(data.pop("text", "") or "")
        ok = bool(data.pop("ok", False) and text.strip())
        reason = str(data.pop("reason", "") or "")
        return cls(ok=ok, text=text, reason=reason, metadata=data or None)

    def to_mapping(self) -> dict[str, Any]:
        result: dict[str, Any] = {"ok": self.ok, "text": self.text, "reason": self.reason}
        if self.metadata:
            result.update(self.metadata)
        return result


GenerationAdapter = Callable[[GenerationRequest], dict[str, Any] | GenerationResult]


class TextGenerationService:
    """Business-facing generation API over a replaceable runtime adapter."""

    def __init__(self, adapter: GenerationAdapter) -> None:
        self._adapter = adapter

    def generate(self, request: GenerationRequest) -> GenerationResult:
        value = self._adapter(request)
        if isinstance(value, GenerationResult):
            return value
        return GenerationResult.from_mapping(value)
