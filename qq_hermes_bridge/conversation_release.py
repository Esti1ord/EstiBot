"""D2/D3 final-body selection; caller owns scope, routing and sending."""
from __future__ import annotations

from dataclasses import dataclass

from . import speech_consistency


@dataclass(frozen=True, repr=False)
class ReleasedBody:
    text: str
    kind: str
    review: speech_consistency.Result | None = None


def select(body, checked, *, available, reply_required, normalize, minimal_ack="嗯，我在。"):
    """Select an already reviewed body without changing a passing result."""
    if not available() or checked.status == "source_changed":
        return ReleasedBody("", "source_changed", checked)
    if checked.status == "consistent":
        return ReleasedBody(checked.text, "substantive_reply", checked)
    if not reply_required:
        return ReleasedBody("", "control_drop", checked)
    if checked.status == "unavailable" and checked.checks <= 1 and not checked.repairs:
        return ReleasedBody(body, "unchecked_reply", checked)
    ack = normalize(minimal_ack)
    return ReleasedBody(ack, "minimal_ack" if ack else "output_rejected", checked)


async def finalize(draft, *, normalize, review, available, reply_required,
                   edit=None, minimal_ack="嗯，我在。") -> ReleasedBody:
    """Edit (optional D2), normalize, review (D3), then freeze exact send text.

    Callbacks own the same request's remaining budget. review must use
    speech_consistency.review(strict_final=True); this function adds no retry.
    A minimal acknowledgment is an explicitly distinct obligation fallback.
    """
    if not available():
        return ReleasedBody("", "source_changed")
    if edit is not None:
        draft = await edit(draft)
        if not available():
            return ReleasedBody("", "source_changed")
    body = normalize(draft)
    if not body:
        if reply_required and available():
            ack = normalize(minimal_ack)
            return ReleasedBody(ack, "minimal_ack" if ack else "output_rejected")
        return ReleasedBody("", "output_rejected")
    checked = await review(body)
    return select(body, checked, available=available, reply_required=reply_required,
                  normalize=normalize, minimal_ack=minimal_ack)
