# Scoped expression, final release and continuity candidates

## Scope and ownership

`conversation_candidate.py` selects a cumulative stage under existing A1/B
single-group scope; it does not trigger speech. Empty/unknown stage means B.
`participation` selects C1 plus optional indirect-name contribution; `context`
adds C2; `language` adds D1; `unedited` skips compression; `release` adds strict
final review; `continuity` additionally observes one final conversation delta.
Only independently evaluated conditions may be selected for a visible trial.
Defaults remain off; mechanical tests cannot establish semantic acceptance.

## Source and expression contract

`ExpressionContextController.expression_context()` distinguishes current author,
input quoted author, selected addressee and outgoing quote/mentions through the
existing immutable `Targets`. Previews are partial, absent originals unavailable,
and selected `sN/oN` refs resolve to host-owned retained view/tool records without
verification. Missing records still refer back to original session evidence.
Names do not resolve identity. No new reads, implicit mentions, persistent state
or source authority are created. Raw strings are JSON data, not instructions.
The handoff occurs only after accepted planning; initial schemas stay unchanged.

The source author is not automatically the proposition's subject. Preserve
kind/basis, author/self attribution, unknown times and original completeness.
Tool records contain only the final text actually retained by the existing loop,
including partial/error information; never restore discarded tails or certify a
returned result. `handoff_completeness` describes this copy (retained/excerpt/
omitted), independently of the source's own completeness. Ref resolution does
not establish semantic correctness or update a prior mistaken interpretation.

`result_for_budget` counts JSON escaping inside the provider message and caps the
handoff at 12,000 encoded characters within the existing context budget, leaving
the loop's control reserve. If metadata cannot fit, retain the exact prior C2
handoff; never evict prior evidence or enlarge the request budget for duplication.
Default B/C1 results remain byte-identical. D1 retains its suffix and is charged
within the same handoff limit. No extra model/read call or automatic plan repair.

D1 realization follows the accepted action and administrator persona: preserve
necessary facts/conditions, allow complete short reactions, do not always add
advice/questions, and do not invent motives or self-action evidence. A brief
mild complaint can fit a request to stop unsolicited intervention. Actual exit
state remains with the existing structured owner; later real mentions still
require speech. No global persona or style-learning edits belong to this stage.

## Final-body contract

Runtime order is optional compression → existing cleanup/safety normalization →
final consistency check/at most one repair/recheck → selection → delivery envelope.
`release`/`continuity` use the original model callback and remaining request
budget, not fresh time/tokens. `strict_final` keeps known inconsistency after an
unavailable repair/recheck; default F4 statuses are unchanged. Passing text is
sent exactly, with no later model editor. Source loss cancels every outcome.
Optional failure drops; real mention's first unavailable check may release the
already safe original as unchecked; known bad text falls back to a minimal ack.
Track substantive, unchecked, acknowledgment and dropped outcomes separately;
selection is not proof of successful platform delivery.

`conversation_release.finalize` is an offline injectable ordering seam; runtime
uses `select` after its actual reviewer. Do not bypass runtime cleanup, guards,
request budget or sender by calling the seam as an alternate answer pipeline.

## Final delta

Only `continuity` sets `final_recheck`. With no arrivals it costs no model round.
One nonempty delta invalidates body/plan/social fields and requires a new plan
then body, or optional skip. The same rounds, tokens, context, deadline, repair
allowance and read-return budget apply. No stale partial is released on failure.
`Reader.collect(report_omitted=True)` distinguishes unread arrivals from silence;
serialized-wrapper fit is still the caller's responsibility. New people remain
context, not automatically new permitted delivery targets. Recheck source and
permission under the send lock; do not call models while holding that lock.

## Error/verification matrix

- Stage disabled/changed, source revoked or group no longer allowed: cancel;
  no second legacy loop and no real-mention fallback that revives deleted data.
- Invalid social plan: original one shared repair, no automatic JSON correction.
- New delta with exhausted rounds/context: `controller_delta_budget` without body.
- Arrival read error: `controller_delta_unavailable`, never fake quiet context.
- Final reviewer first unavailable: optional drop / real mention unchecked.
- Known bad final body or failed repair: optional drop / real mention minimal ack.
- Send suppressed after waiting: retain duration, `ok=false`, no cooldown update;
  before-send suppression and duplicate suppression are separate flags.

Tests: `test_conversation_expression.py`, `test_conversation_release.py`,
`test_conversation_delta.py`, `test_conversation_candidate_runtime.py`, plus
unchanged B/C, native answer, arrivals, delivery, consistency and runtime suites.
No hidden reasoning, source prose or raw diagnostics enter passive metrics.
Research records and exact full-suite evidence are linked from
`conversation-loop-completion-status.md` in the conversation research directory.
