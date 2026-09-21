# Dialogue memory consumption and transcript repair

## Scope and hypothesis

The user approved production repair of contextual memory consumption, then
explicitly emphasized WeiJing-style prompt composition rather than accumulating
behavior rules. No cognitive-management commands or memory migrations are included.
The hypothesis is that source-separated chronological role messages and a final
current-question anchor reduce attribution and self-reinforcement errors.

## Reference and baseline

Inspected Esti1ord/WeiJingBot at
`fdca9715f31f11cae19c2ccbabec1d8da948d7c5`: `qqbot/core/prompt.py`,
`qqbot/services/context_builder.py`, and prompt assets for credibility, identity,
tone and final reply. The relevant design is stable policy first, explicit
confirmed/inferred provenance, per-turn user/assistant roles, and current task last.
We did not copy its owner self-note permissions, out-of-window quote omission,
tool execution architecture or unbounded overall context policy.

The deployed control used fast prompts with a 6,500-character overall allowance;
one enrolled group was pinned to the legacy compiler by an old stage-zero rollout.
Other configured groups used social_v2. Merely changing the default compiler would
not have changed that pinned group.

## Repairs

1. Structured mention removal excludes only actual at segments; literal handle
   parsing never greedily removes adjacent Chinese questions.
2. Missing quotes are hydrated from the group cache or read-only `get_msg`, under
   one three-second deadline. RPC results must match group and message identity.
   No private or cross-group fallback; no persistent quote cache. Failed lookup
   stays explicitly unavailable. Resolved bot author identity supports reply-only
   routing before queue admission. Logs contain only a fixed status.
3. Quotes are evidence, not automatic addressees. Natural contradiction challenges
   select explanation/re-evaluation before joke/disagreement hints; the current
   requester remains the addressee.
4. Default total allowance is 16,000 characters. Legacy/social rollback paths have
   increased recent/quote allowances; clipped numbered context retains whole
   speaker/content units rather than anonymous suffixes.
5. Search planning keeps model autonomy but distinguishes public entities from
   same-name group members. No private recalled history is newly sent to search.
6. `transcript_v1` is a separate selectable direct renderer. It separates policy,
   fixed persona, optional profiles, unconfirmed auto-memory, recalled evidence,
   chronological real roles, current media/quote evidence, and finally the current
   message. It does not inject preselected answer/acknowledge instructions. Current
   copies and pending placeholders are excluded; member labels distinguish accounts.
   Budget pressure evicts optional background then oldest whole turns.
7. All three role-transport validation layers share a 128-message ceiling instead
   of eight; typed role validation now includes assistant. Structured roles survive
   primary/fallback transport, with content-safe diagnostics and a textual fallback.
8. Admin/compiler diagnostics explicitly identify transcript_v1. Existing renderer
   implementations remain available for rollback. Tests pin their baseline renderer
   independently of private deployment configuration.

## Validation and negative evidence

Before transcript work, 373 related tests passed. After adding transcript and
transport coverage, the expanded suite passed 439 tests with one existing
Starlette/httpx deprecation warning. A final post-deployment check is recorded below.

Model probes used invented data only, no live-history replay or QQ sends:

- Initial two legacy/social correction probes acknowledged contradiction but
  selected the newer unsupported bot claim. Adding an explicit credibility clause
  still failed in both compilers. These are retained negative results, not successes.
- The transcript probe of the same unsupported conflict asked for confirmation
  instead of choosing the newer claim. Quote-target and joking-identity probes
  stayed on the intended subject. One grounded-correction probe was still overly
  cautious; its requester label differed from the original source speaker, so it
  is not evidence of fully resolved identity reasoning.
- Transcript calls returned in roughly 0.76–1.40 seconds. These tiny invented
  prompts do not measure production latency at the new maximum budget or prove
  general conversational quality. No statistical comparison is claimed.

## Privacy and rollback

Private/proactive replies remain disabled, all-group memory remains enabled, and
no records are deleted. Ordinary tests disable private stores and use mocked sends.
Do not apply broad checkout/reset to this dirty worktree.

Compiler rollback: restore the prior `PROMPT_RENDERER` selection and old rollout
configuration; use 6,500 for `DIRECT_PROMPT_TOTAL_BUDGET_CHARS` if reverting capacity.
The old compilers remain selectable. A task-only source patch is retained separately
if its baseline can be reconstructed without unrelated edits.

Deployment must clear the service's NapCat-restarting ExecStartPost only through a
unique temporary runtime drop-in, remove that drop-in in finally, and verify the
container start timestamp is unchanged. Verify actual renderer, budget, all-group
memory, private rejection, proactive-off and authenticated OneBot online state.

## Deployment result

Production was reloaded without restarting NapCat. Live admin state reports
`transcript_v1`, a 16,000-character budget, both memory layers in all-group mode,
model recall enabled and proactive speech disabled. Authenticated OneBot status
reports connected and online; the container start timestamp is unchanged.
Post-reload reply/model/send error counters and memory learning/reconciliation/
projection error counters were zero at inspection. No QQ test messages were sent.

The final added admin/auth/routing suite passed 61 tests. The preceding expanded
suite passed 439 tests; these overlap and must not be summed as unique tests.
Compilation and `git diff --check` passed. The repository has substantial older
uncommitted changes: any repair-only commit is a delta on that retained workspace,
not a claim that checking out that commit alone reproduces the current deployment.

Repair-only implementation commit: `71bb135`. The isolated staging process left
all pre-existing worktree changes intact; private deployment configuration is not
committed. Revert only this repair delta with review, not the whole working tree.

## Limits and follow-up

This repairs input/context use, not all historical false memories. Administrative
note/correct/forget propagation remains explicitly postponed. Quote lookup can fail
for expired/recalled messages; evidence absence must not be replaced with invention.
The transcript window still uses the existing message-count retention; WeiJing's
chunked prefix-cache anchoring and stored tool trajectories are not implemented.
Natural conversation after deployment remains the quality check; health alone is
not proof that every attribution or joke will be understood correctly.
