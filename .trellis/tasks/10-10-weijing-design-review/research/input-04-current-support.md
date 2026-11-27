# Input optimization 4: current-turn supporting data

## Goal and baseline

Remove empty tool-directory boilerplate and exact duplicate image observations
near the current message while preserving source associations.

## Implementation

`answer_tools.turn_context` renders nonempty image, public-link and shared-record
directories only. JSON is compact. Redundant per-turn speech instructions are
owned by shared generation policy instead. The current message remains last.

Cached image deduplication compares the entire numbered observation. Identical
words in different images remain separate observations; a body-only match cannot
remove an image's attribution. Previously available keyed image-memory observations
are omitted only when the identical bound row is already visible.

## Validation and limitations

Tests keep two different image numbers containing the same text, deduplicate the
same numbered observation, retain forward completeness and internal author labels,
and preserve multi-image follow-ups in different groups. Older tests assumed JSON
whitespace and a fixed directory title; they were updated to parse the data while
retaining completeness/author/relation assertions. The focused repair suite passed
54 tests.

No OCR provider, image authorization, archive, extraction or full source content
was changed. Non-identical observations remain visible even if somewhat redundant;
source fidelity is more important than deduplicating similar prose.

## Next gate

Monitor current-message focus and source-specific image/forward follow-ups. No
hard keyword relevance gate or extra summarization model is introduced.

## Shared verification and rollback

Task-entry source snapshots live in the ignored private directory
`backups/input-optimization-20261017-171511`. No source commit was created over
existing user edits. Restore only this phase's changed blocks from that snapshot,
then restart the bot when no reply or nightly work is in flight. Preserve later
unrelated edits and do not restore an entire old environment.

The shared regression run covers generation, editing, participation, account
binding, tools, source attribution, image/forward continuity, transport and UI.
Mocked replies prove transport/invariant preservation, not human naturalness or
real answer accuracy. No raw group messages were replayed to external services,
no QQ test message was sent, and administrator persona files were not changed.

Final combined regression: 645 passed in 33.94 seconds. The guarded bridge
restart and live online/editor/routing checks passed. See
[input-optimization-rollout.md](input-optimization-rollout.md) for the exact
reproduction command, aggregate measurements and the retained upstream limitation.
