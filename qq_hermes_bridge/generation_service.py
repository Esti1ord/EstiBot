"""Provider-neutral text generation service contracts."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Literal


GenerationProfile = Literal["standard", "direct", "direct_strong"]


@dataclass(frozen=True)
class GenerationRequest:
    prompt: str
    group_id: int | None = None
    purpose: str = "unknown"
    use_context: bool = True
    profile: GenerationProfile = "standard"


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
