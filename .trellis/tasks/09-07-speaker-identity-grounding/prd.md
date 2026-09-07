# Speaker identity and attribution grounding

## Goal

Implement the first user-approved dialogue-quality priority: distinguish the bot,
other participants, and the owner of statements/resources before polishing style.
The September 7 user request explicitly prioritizes this dialogue work; retain the
OCR experiments and existing frozen planner experiments without modification.

## Requirements

- Inspect the user-designated peer bot's local utterances together with context;
  derive abstract interaction lessons, not copied persona or private examples.
- Trace actual identity/author data into the production prompt; reuse existing
  owners and fix a bounded, testable attribution gap.
- Preserve the ordered roadmap: identity/ownership, thread/current intent,
  fact/guess/joke distinction, participation value/tone, then language style.
- This stage changes only identity/attribution representation, with an explicit
  baseline, rollback, invented regression cases and separate research record.
- Preserve unrelated dirty work, existing Shadow gates, OCR/search/model routes,
  participation decisions and outbound transport.
- No raw archive text, names, private identifiers, prompts or URLs in tracked
  research/tests. No peer dialogue is automatically promoted to background fact.

## Acceptance criteria

- [x] Peer-reference observations and code-backed diagnosis recorded abstractly.
- [x] Single attribution variable, scope and evaluation boundary frozen before code.
- [x] Self versus other speaker data survives the relevant prompt boundary.
- [x] Invented cases cover own alias, another bot, another person's first-person
  statement/resource, ambiguous identity, and adversarial display names.
- [x] Direct/proactive, budget, privacy and rollback regressions pass.
- [x] Record checks, limitations, exact commit and next-stage gate honestly.

## Current checkpoint

Input-contract implementation committed as `306fe35`. The user's subsequent
September 7 instruction approves direct live rollout without an additional
offline effect-test gate. Phase 02 records that amendment separately; the old
proposed gate is waived, not passed. Keep existing renderers/strategies and pause
the old compiler Shadow before admitting its zero-percent Stage 0 control.
The task remains in progress for natural-flow observation; full identity/author
correctness is not yet proven.

## Decisions and scope

The user has already approved the order and implementation. No further preference
question is needed for a bounded first slice. Determine the narrow fix from existing
code before choosing between data repair, a pure attribution owner, and prompt-only
instruction. Do not deploy an unvalidated broad semantic planner or conflate
synthetic tests with measured naturalness improvement.

## Out of scope

New model/provider calls, personality imitation, automatic learning from peer bot
content, changing previous experimental variables, and later roadmap priorities.

## Technical notes

Existing reference planner is frozen Shadow only; existing episodic-memory and
runtime edits belong to parallel work and must not be absorbed into this commit.
