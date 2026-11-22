# Observer reuse of the live answer source projection

## Goal, baseline and scope

The operator requested reuse of the established answer chain's attribution
handling following the negative candidate review. Baseline: `eba0b63` observer
implementation and the retained review in
`2026-11-22-atmosphere-candidate-review.md`.

Hypothesis: consuming the same account projection, source interpretation policy
and platform notes will reduce drift between ordinary answering and background
observation. This phase changes the observer's source-input contract as one
feature group, not its model, scheduling, desire threshold or sending behavior.
It does not identify which individual input field improves semantic outcomes.

## Implementation

- Reuse `account_roster_for_event` so observer identities match the configured
  group-memory/answer account namespace, including renamed and same-name members.
- Reuse `transcript_prompt.history_from_context` for author, speaker, self flag,
  timestamp, original text and own-message platform notes. The observer keeps
  its compact JSON row carrier and existing source refs; it does not compile
  an entire direct-answer prompt or invoke its tool loop.
- Map quote authors and platform mentions through the same account roster,
  preserving reply IDs and actual-at flags. Unknown authors remain unknown.
- Extract `answer_policy.SOURCE_POLICY` verbatim from the existing live
  conversation policy. Both paths use this single contract. All pre-existing
  answer-policy strings are byte-identical; no new case-specific rule was added.
- Preserve own platform notes, including the distinction between generated-image
  prompt descriptions and actual image recognition. Notes share the existing
  source-text budget and carry an explicit truncation field.
- Label successful private observation traces with
  `input_profile=transcript_sources_v1`; old observations remain intact.

## Boundaries and limitations

No additional model call, history retrieval, image fetch, paid fallback, new
storage or environment setting. Existing group eligibility, blocks, source
revocation, trace retention/deletion and credentials protections remain.
Runtime notes are reset by the normal restart; no persistent memory is rewritten.

The 40-message window can still span older topics. Actual-at messages can still
be scored by the no-send observer. Those are independent remaining concerns;
this change does not enable actual sending or claim to solve them. The full
answer chain also has tool/evidence capabilities the observer does not run.
Reusing inputs cannot guarantee correct interpretation of ambiguous OCR or make
an unsolicited admonishment socially appropriate.

## Validation

Invented fixtures cover identical direct/observer projection, same-name distinct
accounts, rename continuity, a non-bot with the bot's name, quote and mention
identity, group separation, caller immutability and platform-note truncation.
Existing tests retain scheduling, one-call operation, recall and no sending.

A source comparison evaluates the previous and current `answer_policy.py` and
asserts byte equality for `CONVERSATION_POLICY`, `COMMON_POLICY`,
`CONCISE_DELEGATION_POLICY` and `DELEGATION_POLICY`. It passed.

The final focused regression command and result are recorded below after
completion. Mechanical tests establish reuse and unchanged boundaries, not
semantic accuracy. No real private conversations are copied into fixtures or
this report, and no extra live replay is used to manufacture a passing review.

## Rollout and next check

Commit the scoped changes, wait for ordinary reply/media work to be idle, and
restart the existing service. Confirm connection health and observation-only
mode. Review new-profile natural traffic separately from the failed baseline.
Conditional actual-send authorization remains available, but evidence must
support it; do not count successful JSON or high desire scores as naturalness.

Rollback: revert this scoped implementation or disable the existing observer
switch and restart. No schema migration is required. Keep unrelated workspace
changes outside the implementation commit.

## Completed validation

**134 passed in 8.46 seconds**, using:

```sh
LD_PRELOAD=/home/roxy/qq-hermes/deploy/sqlite/.runtime/libsqlite3.so.0 \
venv/bin/python -m pytest -q --tb=short \
  tests/test_atmosphere_observer.py tests/test_atmosphere_observer_runtime.py \
  tests/test_atmosphere_observer_report.py tests/test_transcript_prompt.py \
  tests/test_concise_controller_prompt.py tests/test_speaker_identity.py \
  tests/test_conversation_view_runtime.py tests/test_address_semantics.py \
  tests/test_group_moderation.py
```

Python compilation and scoped diff whitespace checks passed. No separate lint or
type-check command is configured for this scoped change. The working tree has
unrelated prior edits; they are preserved and excluded from the scoped commit.

## Deployment checkpoint

Implementation commit: `71e4d04`. Restarted `qq-bot.service` after confirming no
queued/active replies or busy drawing/voice jobs. At 2026-11-22 10:25:21 +08:00,
the fresh process was connected and online with zero event errors. Its invocation
had zero ERROR/CRITICAL/Traceback/unhandled-task-exception lines at the startup
check. Ordinary proactive speech remained false; the observer was enabled in
`observe_only` with the unchanged model settings and threshold.

There were no post-restart observations yet at this checkpoint. Deployment and
mechanical reuse are verified; semantic improvement and actual-send suitability
remain unproven. Unrelated pre-existing working-tree edits were retained.
