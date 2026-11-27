# Input/output redesign 01: main-model finalization — 2026-10-21

## Goal, hypothesis and scope

The user approved progressing in order through main-model finalization,
model-planned message batches, unified chat input, and historical/context
placement. This phase implements only the first variable: remove the routinely
enabled independent editing request from successful direct answers. The model
which has the conversation and tool results owns the final body. Expected
benefits are preservation of intent, qualifications and attribution, and removal
of one sequential editing request from ordinary successful replies.

This directly addresses a language-output handoff defect. It does not change
participation, social actions, addressee selection, retrieval decisions, persona,
model routes, context layout or the single-message delivery protocol. There is
no paid probe, private-chat replay to a provider, new classifier or extra model
evaluation. No answer-quality improvement is claimed from synthetic tests.

## Baseline and conditions

The phase-entry deployment enabled native answering and independent editing.
The configured presentation limit was positive, but enabling editing made its
effective value zero. Merely disabling editing would have reactivated clipping.
In addition, a configured zero previously fell back to the shorter general
reply limit in runtime/HTTP handling. These are prerequisites for preserving
the same effective output bounds while switching finalization ownership.

Content-free accounting inspected before deployment, from the previous local
calendar day through the inspection time, contained 78 editing attempts and
75 successes. Successful editing input totaled 296,583 tokens; median successful
editing-request duration was approximately 1,170 ms. These are request-level
observations, not end-to-end latency, monetary savings or randomized quality
measurements. The historical observations are frozen rather than rewritten.

The reference design is the current upstream send-messages architecture,
revision `1fc5d60e3ac8db5ac4ab7bddc7e59b3e3393e0b2`. Its final-output ownership
is relevant here; batching is explicitly deferred to a separate phase.

## Implementation and decisions

- Keep the existing editor switch and implementation as explicit opt-in rollback.
  When disabled, skip entering the editor function and constructing its context.
  Preserve the accepted main answer through the existing local validation,
  source cleanup, plain-text conversion, delivery and successful-send storage.
- Make zero an intentional no-character-cap setting independently of editing.
  The routing default and example now use zero. HTTP direct primary/fallback
  handling no longer turns zero into a general reply limit. Explicit positive
  settings still work when editing is disabled. The legacy editor retains its
  existing zero-cap behavior when re-enabled.
- Set only the two relevant deployment keys: disable editing and use zero
  presentation cap. The production effective character cap therefore stays
  unchanged. Existing output-token, deadline and tool-round budgets remain.
- Keep the existing editor trace stage for timeline compatibility, but mark a
  disabled editor with a fixed outcome and zero duration, without redundant
  before/after body copies. Enabled editor diagnostics are unchanged.
- Derive admin cap activity from the effective cap. The dashboard displays
  main-model finalization or active optional editing using existing state.
- Update the existing reply rules, prompt spec and dashboard documentation.
  No administrator base persona or group persona file is edited.

## Boundaries, observability and rollback

Existing group separation, deletion, credentials protection, output validation,
transport permissions, rate limits and persistence owners remain in place.
Tests disable private persistent owners and replace trace storage with temporary
directories. Synthetic bodies and source observations stay in offline fixtures;
none are sent to QQ or a model provider. This document stores no raw chat,
identifiers, prompts, search evidence or provider destinations.

The existing usage ledger continues to classify main and optional editor
requests separately. Config state alone proves activation, not real semantic
quality or per-reply cost savings. Disabled editor traces give a direct runtime
check when natural traffic arrives.

Phase-entry source, tests, specs and configuration copies are in the ignored
local backup directory `backups/main-model-finalization-20261021-115310/` with
a checksum manifest; the private configuration copy is restricted. No commit
was created in the pre-existing dirty worktree. To restore the old production
finalization behavior, re-enable the existing editor switch and reload only the
bridge while idle. Restore source blocks selectively if needed; do not overwrite
later user edits or restore the full private environment indiscriminately.

## Verification

Initial focused run: 73 passed and two failed because the invented long-body
fixture was only 2,475 characters, below its declared 3,000-character boundary.
Increase the fixture to cross that boundary without changing production code.
Focused rerun: **75 passed in 4.03 seconds**.

Related cross-layer regression: **722 passed in 63.19 seconds**, covering main
finalization, native and compatibility answering, primary/fallback HTTP,
configuration, long answers, output guards, optional editor rollback, search,
evidence, cache layout, required mentions/discretionary silence, delivery,
trace records, admin and proactive behavior. After expanding existing format
coverage to disabled/unchanged/failed editing, its module separately passed
**30 tests in 1.18 seconds**. Counts overlap; do not add the totals.

New integration coverage proves:

- A complete answer above the former presentation boundary reaches send and
  retained history unchanged, with either naturalness-guard setting.
- Disabled editing never enters the editor callback or requests its model;
  native output-token bounds remain intact.
- A lookup result remains in the same main-model session that supplies the
  final body and quotation; the qualified body reaches QQ unchanged.
- Direct HTTP zero-cap propagation works for primary/fallback purposes while
  ordinary non-direct caps and explicit direct positive caps still work.
- Admin cap activity follows the effective value, independently of editing.
- Literal code and prose formatting are converted once before send/history in
  all three editor modes.

Dashboard script syntax passes `node --check`. Scoped `git diff --check` passes.
Verification uses mocks and local reads only; it establishes protocol and
preservation properties, not generated-answer correctness or naturalness.

The bridge was idle before reloading. Only `qq-bot.service` was restarted,
at 11:59:58 local time.
Post-reload health passed; the dashboard contains the finalization label and
admin reports editing disabled/inactive with no character cap. Before/after
model routing, native-answer budgets and delivery-policy configuration compare
equal. At 12:01:37, QQ was connected, online, heartbeat-confirmed and not stale;
all reply queues were idle. Trace-store errors were zero.

The startup error summary contained two model/API failures but no direct
generation or send failure. Read-only usage accounting since this restart
identified exactly two existing background-fact extraction primary HTTP failures,
each followed by a successful fallback call. The same primary/fallback pattern
also existed before deployment. No direct-answer or editor call had yet occurred
in this observation interval. This is not evidence of live reply-quality
improvement; the unrelated background route was not changed in this phase.

## Observation and next-stage gate

Review naturally arriving answers for preservation of the main body's intent,
conditions, attribution and follow-up continuity; distinguish missing retrieval
or weak main-model answers from output handoff defects. Use the existing usage
ledger and traces to observe editor-call absence and latency/cost composition.
No extra provider replay is needed for this checkpoint.

The next distinct variable is model-planned complete message batches, with
whole-batch local validation and per-message send outcomes. It requires its own
record and tests. Historical role representation, identity grammar, chronological
recaps and arrivals remain deferred so their effects stay distinguishable.
