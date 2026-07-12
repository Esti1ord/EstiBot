# Search v2 Phase 6c — Canary tooling, live structural checks, and flag rollback

## Goal

Create content-safe repeatable Search Runtime v2 canary tooling, run the approved
offline and limited live structural canaries, and exercise startup flag rollback
without sending QQ messages, exposing search content, or changing the deployed
final v1/canary-off state.

## Requirements

- Add a dedicated script such as `scripts/search-v2-canary.py`. Default invocation
  is offline/no-network and must require explicit `--live` for provider requests.
  It loads local config/credentials at call time but never prints or persists
  queries, URLs, evidence, response bodies, endpoints, credential env names/
  values/hashes, provider identities, group IDs, plan IDs, prompts, or exceptions.
- Use one internally fixed sanitized public current-event/schedule query family
  matching the original MSI-style failure class, but never include it in output.
  The tool reports only fixed stage/status/error enums, ready booleans, bounded
  call/result/source counts, assessment status/reason/missing count, stop reason,
  cache/circuit outcomes, Tavily basic-equivalent attempts, duration buckets, and
  pass/fail.
- Support bounded modes: offline policy/evaluator/selector/rollback drills;
  direct Tavily connectivity; authenticated AnySearch connectivity; local SearXNG
  connectivity; forced SearXNG fallback with fake external failures; cache hit;
  fake authentication circuit open/half-open/recovery; repeated full v2 current-
  event replay; service restart/health/preflight/admin. Cap live runs and timeouts.
- Prove AnySearch live canary uses the operator-owned configured credential slot.
  If its value is absent, report fixed not-ready and do not try anonymous fallback.
  Never adopt or inspect onboarding credential material.
- Direct provider canaries use exact canonical v2 adapters and validate only
  structural nonempty typed results, exact safe health/error/cost, and no trust
  metadata. They must not print returned content.
- Forced fallback uses fake primary/assist fixed failures plus the real loopback
  SearXNG route, proving no normal external call and exact fallback call/stop/
  assessment structure. SearXNG endpoint must remain literal loopback/local.
- Cache live canary wraps one canonical route, performs one owner request then one
  identical hit, and proves exactly one network dispatch, trusted cache outcome,
  zero hit attempts/cost, and no content output.
- Authentication circuit drill is offline/fake only: open on fixed auth error,
  pre-cooldown zero call, one half-open success after fake key rotation state, and
  later revocation reopen. Retain/output no credential value/hash.
- Full live v2 replay runs a small bounded number (default 3, maximum 5). Each run
  executes the real v2 plan-level stack without model generation or QQ output.
  Require usable evidence and no `no_evidence|answer_slot_mismatch`; target at
  least 2/3 `qualified|sufficient`, zero unbounded calls, Tavily median <=1/p95<=2,
  and no provider thread leak. If this fails, diagnose/fix before accepting.
- Offline selector canary tests one fake allowlisted group and a nonallowlisted
  group without printing IDs, proving only the allowlisted one selects v2, no
  shadow request, and invalid mode stays v1.
- Flag rollback drill is startup/config-only with zero provider calls and no `.env`
  writes: isolated v2 selects available stack, isolated v1 selects legacy, invalid
  v2/unavailable falls back v1. Restart deployed service at the end and verify
  actual v1 selected/canary disabled.
- Add a safe report `docs/search-v2-canary-report.md` containing date, committed/
  tested revision, tool version, aggregate checks/results, service/preflight/admin
  state, rollback steps, and no content/identity/secrets. Regeneration must be
  deterministic except timestamp/duration/status.
- Never call OneBot send APIs, `/test` generation, model APIs, or QQ group routes.
  Never enable deployed group canary during this task; selector canary is isolated.
- CLI must use fixed exit codes and content-safe JSON. Exceptions normalize to
  fixed stages/errors. Tests monkeypatch socket/http/model/OneBot boundaries and
  prove default/offline modes cannot reach network or mutate environment/config.

## Acceptance Criteria

- [x] Canary CLI is default-offline, explicit-live, bounded, content-safe, and
  rejects unsafe modes/runs/timeouts/output paths without leaking inputs.
- [x] Offline evaluator/selector/auth-circuit/cache/rollback drills pass with zero
  network/model/QQ calls and no environment mutation.
- [x] Live Tavily and authenticated AnySearch structural canaries pass with
  nonempty typed results and correct safe health/cost; no content is emitted.
- [x] Live SearXNG direct and forced-fallback canaries pass and prove literal-
  loopback routing plus exact fallback-only external call behavior.
- [x] Repeated real v2 current-event replay meets usable/qualified-or-sufficient
  reliability and Tavily median/p95/call bounds without model/QQ output.
- [x] Cache hit and auth circuit recovery drills prove exact zero-cost local
  behavior and no retained/printed credential data.
- [x] Isolated allowlist selector and startup v2→v1/unavailable rollback drills
  pass with zero provider calls and no `.env` write.
- [x] Safe report contains all required aggregate evidence and none of query/URL/
  evidence/provider body/endpoint/credential/group/plan/prompt/exception data.
- [x] Final deployed service is restarted active, `/health` OK, preflight 3/3
  roles and 2/2 credentials ready with zero duplicates, admin v1 selected/canary
  disabled/all roles ready.
- [x] Focused/full tests, 64-category evaluator, compile, diff, and Trellis pass.

## Definition of Done

- Tooling, limited live canaries, independent safety/reliability review, and safe
  report are complete.
- Specs document canary modes/output/privacy/cost/reliability and rollback drill.
- One canary/rollback commit is recorded and child archived before default cutover.

## Technical Approach

Build one CLI around canonical config/stack/provider/orchestrator contracts with a
content-safe result accumulator. Separate offline and live functions so default
execution cannot import/call live transports accidentally. Use fake providers for
failure/circuit/selector/rollback and exact canonical providers for four bounded
live checks. Persist only a hand-reviewed aggregate markdown report via an
explicit report option.

## Decision (ADR-lite)

**Context**: Offline tests prove deterministic behavior but cannot prove current
credentials, provider protocols, local SearXNG, and service construction work
together. Full live shadow would double cost and risk leaking content.

**Decision**: Run small explicit content-safe structural canaries with no model or
QQ output, plus fake failure drills and flag-only rollback.

**Consequences**: We obtain transport/runtime confidence and actual current-event
reliability evidence at low bounded cost; production group traffic remains v1
until the separate cutover decision.

## Out of Scope

- Sending QQ messages, live model generation, public answer correctness claims,
  making v2 default, deleting v1, or artifact rollback to an older binary.

## Technical Notes

- Authoritative plan: sections 10–13 canary/rollback, Phase 6 exit criteria.
- Likely owners: new canary script/module, safe report, tests, README/specs.
- Phase-entry floor: 1145 tests; evaluator 64 categories/15 dimensions all 1.0.
- Live request budget: small fixed number, no full shadow.

## Verification Evidence

- Final focused canary/safety/report suite: `33 passed`.
- Full regression suite: `1178 passed`.
- Evaluator schema v2: `64 cases/categories`, all `15` dimensions `1.0`, overall
  `1.0`, zero failures, Tavily median `1`, p95 `2`.
- Independent review fixed shallow rollback, tautological forced fallback, cache
  cost/network conflation, replay bounds/reliability semantics, auth drill counts,
  incomplete final preflight, report revision/path/field/write safety, exception
  normalization, and AnySearch missing-key anonymous reachability.
- Unified bounded live run: `20/20` checks; `8` actual network requests and `5`
  Tavily basic-equivalent attempts. Direct primary/assist/loopback fallback each
  made one structurally nonempty request.
- Forced fallback observed exactly `2` fake primary + `1` fake assist + `1` real
  loopback fallback call, zero external Tavily cost, sufficient assessment.
- Live cache observed `2` logical calls, `1` canonical network dispatch, one
  trusted hit, and all-zero hit summary/cost.
- Replay `3/3` usable and sufficient, median/p95 `1/1`, zero unbounded runs, zero
  provider-thread leaks. No model, OneBot, QQ, generation, or shadow call occurred.
- Offline rollback built real available/unavailable stacks, selected v2 then v1/
  unavailable fallback, made zero provider calls, and did not mutate environment.
- Official report privacy/leakage scan, compile, diff, Trellis, service restart,
  exact public health, preflight `3/3` roles + `2/2` credentials + zero duplicates,
  admin v1/canary-off/all roles ready, and generated-cache cleanup passed.
