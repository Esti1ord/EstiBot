# Stage 1A: bounded long correction-chain memory projection

## Goal

Implement confirmed finding M10 from `functional-review-validation-and-plan.md`.
Long correction chains must produce valid, bounded projections retaining the
original basis, latest correction and final resolution when supported.

## Design

- Keep the existing eight-source per-slot, twelve-item and 24-source limits.
- When a correction or outcome exceeds eight sources, retain the first source
  and the seven most recent sources, in chronological order. References describe
  selected evidence, not an exhaustive correction history.
- On item overflow, prefer the newest corrections/outcomes, then ordinary items;
  restore chronological slot ordering and consecutive references afterward.
- Preserve existing short-chain structure, provider call count, model, prompt,
  output schema, matching rules, group ownership and deletion behavior.
- Do not add automatic projection recovery (Stage 1B) in this checkpoint.

## Acceptance

- Regression tests fail on the old implementation for source and item overflow.
- Cover eight-source boundary, 8/9/23 corrections, 24 total turns, final outcome,
  real extracted latest-state text, selected source keys, deterministic replay,
  one host provider call and zero deterministic-provider calls.
- A secret in an omitted intermediate source still rejects projection.
- Existing memory projection, replay, repository, reconciliation and runtime
  tests pass, including group isolation and effective deletion.
- Record evidence and a reversible patch without mixing preexisting edits.

## Checkpoint

Local implementation and offline verification only. No deployment, model call,
database migration or next-stage recovery variable is included.
