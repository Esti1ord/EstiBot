# Cache 02 — stable editor prefix, 2026-10-18

## Goal, baseline and hypothesis

Reuse the editor's fixed task and administrator voice across different questions.
Previously its JSON began with question/draft and placed task/voice afterwards.
The WeiJing reference consistently orders stable instructions before variable
batch data (`qqbot/services/memory_extractor.py`). Apply that ordering to Esti's
existing required editorial request, retaining its behavior and authority.

## Variable and implementation

The same user JSON fields now appear in order: task, optional voice, optional
delivery context, question, draft. Policy remains in the system message; voice
and quoted inputs remain JSON data. The editor retains its full immutable role,
same output/keep-draft protocol, one request, deadline, cancellation semantics,
no tools, and the successful answering route. No persona text is edited.

## Validation and limitations

The new regression changes question/draft under both default and custom roles,
checks the entire preceding task/voice projection is identical, and verifies one
mocked request per edit with the original draft preserved. Existing editorial
tests cover malformed JSON, conditions, necessary long/code responses, safety,
timeout, cancellation, final-only history and fallback reuse.

In the fixed invented short-voice fixture, shared serialized prefix grows from
2,843 to 3,431 characters. A separate local structural audit of 36 retained real
editor pairs predicted a median 2,836 to 6,111 character prefix on field reordering;
that audit did not call a model or rewrite chats. Neither character comparison
measures actual cached tokens or monetary saving. Final checks and deployment
are in `cache-prefix-rollout.md`.

## Rollback and next gate

Pre-change `reply_compression.py` is in the shared phase-entry backup directory
`backups/cache-prefix-20261018-122716/`. Restore the input-construction block at
idle, preserving subsequent work. No database migration or model-route rollback
is needed. Compare cache-reported editor requests on the same endpoint/model;
keep editing success and semantic preservation alongside input cost.
