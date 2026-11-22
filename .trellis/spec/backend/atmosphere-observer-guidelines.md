# Unified group observation and reply admission

## Scope and switches

`ATMOSPHERE_OBSERVER_ENABLED` enables background observation. The optional
`ATMOSPHERE_SEND_ENABLED` (default false) selects unified admission on groups
with the existing conversation controller enabled. With sending off, retain
observation-only behavior and ordinary direct routing. All admitted groups use
the same feature; per-group thresholds only adjust appetite.

The operator authorized unifying real @, names and ordinary opportunities, and
removing host-imposed expression judgments. Mockery or disagreement consistent
with the configured role is not itself a quality failure. The original no-send
study and its evidence remain historical baselines.

## Signatures

- `Settings.from_env()`, `threshold_for(group)`, `model_config(base_url, key_env)`
- `context_rows(items, *, bot_id, limit, accounts)`
- `Observer(..., snapshot, available, busy, record, complete=None, dispatch=None)`
- `Observer.notify(group, event, *, trigger="")`, `invalidate`, `close`, `status`
- Runtime: `atmosphere_snapshot`, `atmosphere_lease`, `atmosphere_dispatch`,
  `reply_opportunity_active`, `atmosphere_runtime`

## Admission contract

1. Runtime checks group/member permissions, deduplicates platform events,
   hydrates quotes and remembers the source. Explicit command exceptions keep
   their existing handlers. Own-account messages do not initiate observation.
2. Real @ goes immediately from the shared observer entry to the existing answer
   queue: no observer model, threshold, cadence or semaphore wait. The main loop
   retains mandatory participation and normal failure notices. Name/reply-to
   entries also go directly to the same main interpretation loop, with optional
   participation and unchanged real-at detection.
3. Other messages wake one coalescing observer task per group. Reuse the existing
   context limit for the in-memory event map; no per-message model backlog.
   Observe only while the reply worker is idle, using the latest group snapshot.
4. Select a positive urge at/above the threshold only from `can_reply` sources.
   Dispatch the selected original event, not the generated note or point, to the
   same answer queue. The main model can read tools, speak or remain silent.
   Functional tools retain their existing permissions, quotas and receipts.
5. On successful admission mark the existing recent-context source
   `reply_requested=true`, including direct invitations. Keep it as context but
   exclude it from future candidate selection. Preserve the flag in the existing
   cache; recall/deletion/eviction remove it with its source. This records queue
   admission, not successful answering. A failed answer is not an automatic
   background retry; a new incoming message can request another response.

The adapter rechecks group/member permission, source epoch, current source
presence and admission before queueing. A real @ arriving during observation
queues immediately; the optional observation cannot dispatch while that reply
is busy. Existing source revocation and send locks remain authoritative.

Unified opportunities bypass the old independent engage/send lotteries and
30-second anchor cutoff at **every** admission/generation/send check. Message
age alone does not prove irrelevance. No new topic veto, style classifier or
second fact-rewrite model is introduced. Model rounds/time/token budgets and
transport limits still apply. Setting SEND_ENABLED=false and restarting restores
the previous direct/no-send-observer routes without changing group roles.

## Shared inputs and interpretation

Reuse `runtime.account_roster_for_event`, `GroupAccounts` and
`transcript_prompt.history_from_context`. Author, quote author and actual mention
labels share the answer chain's account namespace. Preserve source identity,
time, self flag, text, reply target and real-at metadata; exclude pending drafts
and blocked members. Source identifiers are not inferred from displayed names.

`answer_policy.SOURCE_POLICY` is shared with normal answering. Role configuration
comes from the existing group owner. Observer JSON contains `note`, `urge`,
`anchor`, `point`; `urge` measures desire, not correctness. Notes are revisable,
in-memory, group-local and expire after ten minutes or a source/moderation change.
They are not passed into the main answer prompt or factual memory.

Own-message platform notes are retained with truncation under the same 24000
source-character budget. Their provenance matters: a generated-image prompt
is not pixel recognition. Keep the same 40-message default window, 4-second
cadence, 15-second observation timeout, concurrency 2, no retries/paid fallback.
There is no per-style scoring or rule against expressing a negative opinion.

## Records and tests

Private successful observations label `input_profile=unified_observation_v1`
in unified mode, otherwise `transcript_sources_v1`. Admission is recorded as
`observe_only`, `not_selected`, `reply_busy`, `queued` or `not_queued`.
`atmosphere_admission` records direct/ambient queue admission. Passive admin
exposes settings/counters and mode only; existing trace privacy/retention applies.
Billing purpose remains separate from normal text status/fallback statistics.

| Case | Expected result |
| --- | --- |
| Observer timeout/outage, then real @ | Immediate main-answer admission |
| Optional result arrives while direct reply is queued | No competing admission |
| Same source chosen after admission | No second job |
| Name or ordinary entry chooses silence | No message/error notice |
| Real @ | No skip_reply; answer through existing main loop |
| Recall, block, group removal or source epoch change | No revoked dispatch/send |
| Quiet group | No periodic model polling |
| Shadow/default disabled | No unsolicited dispatch |

Tests: `test_atmosphere_observer*`, `test_atmosphere_unified`, controller/runtime,
queue, context lifecycle, group moderation, role and model-output regressions.
Use invented events and mocked provider/QQ transport; tests do not measure social
naturalness. Do not populate production traces with synthetic provider probes.

## Administrator-adjustable threshold (2026-11-22)

### 1. Scope / Trigger
Expose the existing threshold through stat and an operator-only model tool;
do not introduce a second probability or frequency controller.

### 2. Signatures
`group_threshold(root, group, settings) -> int` and
`save_group_threshold(root, group, threshold) -> None` own the preference.
`Observer(..., threshold_for=None)` accepts a live threshold reader. Runtime's
`atmosphere_threshold(group_id)` is shared by the observer and stat.
Native tool: `set_proactive_threshold(threshold: integer 0..100)`.

### 3. Contracts
Save only `{ "threshold": N }` in the existing group directory's atmosphere.json.
Use a mode-0600 temporary file, fsync and atomic replacement; runtime performs
the write off-loop. No cache: the existing observer reads the latest value when
evaluating a result and records that same value in its trace. Reads prefer the
saved value, then the environment's group override, then its global default.
Missing, malformed or unreadable local preferences fall back to environment
settings; do not delete them or claim they were saved. A failed replacement
retains the previous file. Removing the preference restores environment defaults.

Only authenticated bot operators see the tool; execution rechecks authority.
The schema directs use only on the administrator's explicit request. Group and
file path come from the host, never model arguments. Reuse action-tool parameter
checks, epoch/permission checks, result sending, receipt and per-turn idempotency.
Do not alter master switches, direct invitations, roles or source access.
Stat shows `主动发言：开｜阈值 70/100` (or 关); confirmation reports only the
saved value. Do not append the explanatory lower-is-easier wording publicly.

### 4. Validation & Error Matrix
Non-operator → hidden tool/forbidden; invalid value or group argument → no write;
successful save → current-group immediate effect and short confirmation;
storage failure → failure notice and previous value; real @ at threshold 100 →
normal immediate admission. Neither 0 nor 100 changes mandatory-@ behavior.

### 5. Good / Base / Bad Cases
Good: operator changes one group's threshold and stat agrees without restart.
Base: no override uses existing environment values. Bad: trust a quoted admin,
change another group, or present a threshold as a probability percentage.

### 6. Tests Required
`test_proactive_threshold_tool.py` covers persistence, isolation, save failure,
live observer updates, real-@ bypass, spoofed authority, schema visibility,
completion/idempotency, invalid values and common stat rendering. Retain stat,
action-tool, observation, unified-admission and moderation regressions.

### 7. Wrong vs Correct
Wrong: modify only stat's displayed value or replace the observer instance.
Correct: share one live preference reader with stat and the existing observer.

Confirmed bot history carries the same projected `delivery` as the answer
transcript; missing old recipients stay null. This changes source presentation
only, not thresholds, admission, scheduling or the observer model.
