# Phase 09: Progressive Local OCR for Background Context

## Phase Goal

Reduce time-to-first-useful image context for non-direct/background group images
by adding one bounded local visible-text update before the unchanged semantic
image result arrives. This phase changes only the background context timing and
source sequence; direct replies, semantic dispatch, payloads, prompts, models,
participation, reply language, and sending remain unchanged.

## Goal Alignment

The active thread goal is OCR/image-recognition latency and reliability. Phase 8
closed semantic payload compression after a frozen negative gate. Production
evidence still shows local OCR at approximately sub-second latency while semantic
recognition takes several seconds and may time out. Extending the already
validated local signal to background context is therefore the nearest disjoint
runtime variable.

Baseline commit:

`dc9005a9c4b7c3e1d5f23afb9f276f94fdeda2a0`.

## Hypothesis

For an eligible background image with visible text, an early local update will
make useful image-derived context available substantially before semantic
completion, while the later semantic result still replaces the local-only view
without duplicate context content or extra provider calls.

## Single Changed Variable

- E0 control: current background path performs semantic recognition and mutates
  recent context once after semantic completion.
- E1 treatment: the first ordered background image additionally runs bounded
  local OCR; a usable non-stale local result mutates recent context early, then
  the unchanged semantic result replaces it.
- Semantic provider count, payload, provider/model/fallback, prompt, cache policy,
  queue/result deadlines, direct route, and final send behavior are fixed.
- No semantic-skip policy is activated.

## Runtime Design

```text
background image event
  -> existing fetch + bounded preprocess
  -> first prepared image only
       -> bounded background-local admission
       -> early local context replacement from base text
       -> unchanged semantic provider task continues
  -> remaining images use unchanged semantic path
  -> semantic aggregate replaces local-only context
```

The feature is controlled by `OCR_LOCAL_CONTEXT_ENABLED` and remains false by
default in source. It reuses the existing OCR context-group allowlist and cannot
broaden group authorization.

## Resource and Ordering Contracts

- Local OCR runs on at most the first ordered background image.
- `OCR_LOCAL_MAX_CONTEXT_TASKS` adds a background-only admission cap layered on
  the existing total local cap. It does not create another engine or enlarge the
  direct cap.
- Semantic recognition for the first image is scheduled before awaiting local
  completion and is awaited exactly once. Local failure never cancels semantic.
- Other image semantic operations retain their existing one-call behavior.
- Background queue age applies to fetch, preprocess, local, and provider stages.
- The local callback checks the existing context result TTL before mutation.
- The final semantic update keeps the existing TTL check.

## Context Replacement and Deduplication

- Every update is rebuilt from the immutable `text_without_ocr` base; local and
  semantic blocks are never appended to one another.
- If the target message is absent, expired, or already has the exact enriched
  text, no context write or persistence call occurs.
- A later successful semantic result may replace local-only context. Empty/error
  semantic results preserve the earlier local signal rather than deleting it.
- No already-sent reply is changed.

## Privacy, Safety, Observability, and Rollback

- Image bytes and OCR/provider text remain transient and are not added to logs,
  metrics, admin, research, or persistent OCR artifacts.
- New observability exposes only fixed update states, first-image boolean,
  semantic-scheduled boolean, bounded result/latency buckets, and background
  admission counts.
- No group/user/message IDs are exported by the new aggregate.
- Immediate rollback: `OCR_LOCAL_CONTEXT_ENABLED=false`.
- Source rollback reverts only the Phase-9 implementation checkpoint.
- Existing `OCR_LOCAL_ENABLED=false` remains the broader local-engine rollback.

## Frozen Acceptance Gate

1. Disabled E0 is behaviorally identical and makes zero background local calls.
2. E1 updates context from a usable local result before a blocked semantic task
   completes.
3. Semantic provider dispatch remains exactly once per eligible image.
4. Multiple images run local OCR only for the first ordered image.
5. Local empty/error/stale/callback failure is fail-open to semantic completion.
6. Final semantic content replaces local-only content and never appends duplicate
   OCR blocks.
7. Exact duplicate enrichment performs no second mutation/persistence write.
8. Background local admission is independently bounded and stale-aware.
9. Runtime stats, metrics, admin, logs, and research expose no content or IDs.
10. Direct OCR tests and Phase-5 semantic-skip Shadow remain unchanged.
11. A controlled invented no-OneBot smoke proves early local update ordering,
    one semantic call, final replacement, zero send, and zero persistence.
12. Service health and rollback checks pass after deployment.

## Tests and Commands

Planned focused tests:

- `tests/test_ocr_scheduler_module.py`;
- `tests/test_bridge_ocr.py`;
- `tests/test_runtime_stats_module.py`;
- `tests/test_metrics_module.py`;
- `tests/test_admin_routes.py`.

Verification will include compilation, focused and adjacent suites, proportional
full-suite verification, `git diff --check`, a no-OneBot smoke, service restart,
health, and fixed aggregate inspection.

## Known Limitations

- RapidOCR visible text is not a substitute for scene/meme understanding.
- With one shared engine and total local cap, a currently running background
  inference can still occupy the engine briefly; the phase bounds admission but
  does not introduce preemption or a second engine.
- The early signal helps only messages still present in the bounded recent
  context and only configured OCR context groups.
- This phase does not reduce semantic provider cost.

## Implementation

Implementation checkpoint:

`e276acd793f05e76ce8c096421d74a8151a00001`.

The checkpoint adds:

- `OCR_LOCAL_CONTEXT_ENABLED` and
  `OCR_LOCAL_MAX_CONTEXT_TASKS`;
- one background-only local semaphore layered on the total local semaphore;
- `ocr_local_context_active()` as the sole configured-versus-active owner;
- a first-image wrapper that fetches/prepares once, schedules semantic once,
  runs bounded local OCR, calls one transient early-context consumer, then awaits
  the semantic task;
- base-derived exact deduplication before mutation/persistence;
- fixed content-free runtime stats, Prometheus aggregates, and admin capacity/
  effective-state fields;
- focused tests for ordering, first-image scope, no-consumer zero work,
  local/callback fail-open, stale drop, semantic replacement, exact deduplication,
  privacy, and capacity.

No production prompt, provider, payload, fallback, direct wait, participation,
reply language, send, semantic-skip decision, or cache identity changed.

## Verification Results

- final focused scheduler/runtime/privacy/admin suite: `168 passed`;
- adjacent OCR/media/config/observability suite: `235 passed`;
- full repository suite: `2,939 passed, 1 skipped, 19 failed` in 427.19 seconds;
- all 19 failures are the retained unrelated language-mechanics locked-state/
  missing-record failures, one loose-Git-object dependency, and the existing
  runtime-independence subprocess assertion;
- compilation and `git diff --check` passed;
- service restart completed with `NRestarts=0`, healthy `/health`, and running
  admin state.

The nine additional passing tests relative to the Phase-8 full-suite baseline
account for the increase from 2,930 to 2,939 passes.

## Controlled No-OneBot Smoke

Three attempts are retained rather than collapsed into the final pass:

1. The first invented group was present only in the OCR context set, not the
   ordinary allowed-group set. Runtime correctly rejected the worker before
   provider dispatch. This is positive authorization-boundary evidence.
2. The second attempt satisfied authorization and proved early update, one
   provider call, final replacement, one context block, and zero send/OneBot, but
   the harness had not disabled ordinary context persistence. It recorded three
   cache-hook calls and was rejected as a valid zero-persistence smoke.
3. The final attempt explicitly disabled unrelated context persistence and passed:
   authorization gate true, early local update true, provider calls one, final
   semantic replacement true, context blocks one, and OneBot/send/persistence
   calls all zero.

No image, local text, semantic output, prompt, provider identity, endpoint,
credential, URL, or private identifier is retained in this record.

## Deployment

The gitignored production configuration now explicitly sets:

- Phase-9 background local context enabled;
- background local cap one.

The existing context route, context-group authorization, local OCR, and context
inclusion prerequisites were already active. Running admin state reports the
Phase-9 configured and effective-active booleans true and background cap one.
The service remained healthy after restart.

Immediate operational rollback is to set the Phase-9 enable flag false and
restart. Source rollback reverts
`e276acd793f05e76ce8c096421d74a8151a00001`; the preimplementation freeze
`b6b787c` and all retained Phase-7/8 negative evidence remain.

## Bug Analysis: Composed OCR Configuration and Smoke Preconditions

### 1. Root Cause Category

- **Category C — Change propagation failure:** the first audit script read only
  explicit `.env` assignments and did not apply runtime defaults.
- **Category E — Implicit assumption:** the smoke initially assumed the OCR
  context allowlist alone authorized a group and assumed context persistence was
  off because OCR text persistence was off.
- **Specific cause:** configured values, effective runtime state, authorization
  prerequisites, and unrelated persistence controls crossed env/runtime/admin/
  smoke layers without one explicit verification step.

### 2. Why Earlier Attempts Failed

1. **Partial authorization model:** the first smoke omitted the ordinary allowed
   group prerequisite, so the safety gate correctly stopped execution.
2. **Incomplete isolation scope:** the second smoke disabled OCR text persistence
   but not the ordinary context cache hook, so it could not prove zero
   persistence.
3. **Default propagation error:** the config audit interpreted an absent
   `OCR_INCLUDE_IN_CONTEXT` key as false even though runtime defaults it to true.
   The exact-write assertion prevented a mistaken production edit.

### 3. Prevention Mechanisms

| Priority | Mechanism | Specific action | Status |
|---|---|---|---|
| P0 | Architecture | One `ocr_local_context_active()` owner combines all runtime prerequisites | Done |
| P0 | Runtime visibility | Admin exposes configured and effective-active booleans plus bounded capacity | Done |
| P0 | Test coverage | Zero work without a consumer; authorization, stale, fail-open, dedup and privacy cases | Done |
| P1 | Deployment verification | Query the running admin state instead of inferring state from partial env parsing | Done |
| P1 | Smoke isolation | Explicit authorization plus zero send/OneBot/persistence controls | Done |
| P1 | Documentation | Backend spec and cross-layer guide record composed-default/effective-state rules | Done |

### 4. Systematic Expansion

- Similar risk exists for every feature composed from a primary flag, route mode,
  allowlist, persistence mode, and dependency readiness.
- Admin should continue to distinguish configured from active rather than expose
  only raw environment flags.
- Controlled smokes must list all authorization and side-effect prerequisites;
  a safe precondition rejection is evidence, not a reason to weaken the gate.

### 5. Knowledge Capture

- Backend error-handling, directory, logging, README, example config, and
  cross-layer checklist were updated in the implementation checkpoint.
- No `src/templates/markdown/spec/` mirror exists in this repository, so no
  template sync target was available.

## Result, Limitations, and Next Gate

The mechanics gate passes and E1 is deployed. The phase proves that a background
local signal can enter context before semantic completion without duplicate
provider calls, duplicate context blocks, sends, or persistent smoke output.

It does not yet prove a live-population latency or usefulness improvement:
post-deployment real-group aggregate coverage is still initially empty, local OCR
remains visible-text-only, and a running background inference can occupy the
single shared engine briefly. Semantic cost is unchanged.

This is a larger OCR checkpoint. Pause new variable introduction for review.
Any next phase must use a standalone record, preserve this rollback point, and
must not reopen semantic payload compression or mix semantic suppression with
another variable.
