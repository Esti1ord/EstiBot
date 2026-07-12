# Search v2 Phase 6a — SearchRuntime and bridge runtime integration

## Goal

Make one `SearchRuntime` facade own complete v1/v2 search selection and the v2
provider/cache/circuit/orchestrator/page-verification/evidence-rendering stack.
Wire explicit v2 and allowlisted canary execution without shadow traffic while
keeping the deployed default on v1 and preserving the root `bridge.py` namespace,
one-reply/silence behavior, natural Chinese output, telemetry, and rollback.

## Requirements

- Evolve `qq_hermes_bridge/search/runtime.py` into the sole production owner of
  search decision/planning/execution selection, subject memory, v2 providers,
  per-route cache/circuit stacks, orchestrator, page verification, evidence
  rendering, safe execution telemetry, and safe admin status. Runtime/config
  modules may construct/inject dependencies but must not duplicate decisions.
- Add a focused v2 stack/factory boundary if needed. Construct canonical Tavily
  primary, authenticated AnySearch assist, and loopback-only SearXNG fallback;
  wrap each as cache(single-flight(circuit(raw))); reject duplicate route
  identity; create the page verifier; expose only safe availability/status.
- Preserve call-time credential reads and never read, retain, compare, hash, log,
  or serialize key values. V2 availability depends on structurally valid ready
  route construction, not on issuing a live startup request.
- Extend orchestrator selection to support effective `v1|v2` and fixed statuses
  for selected v1, selected v2, selected allowlisted v2 canary, unavailable v2
  fallback to v1, and invalid-mode fallback. Default remains v1. Canary is only
  for explicit group IDs and never creates full external shadow traffic.
- Resolve operational date/timezone and sanitized same-user/group subject memory
  once, classify typed intent once, build one typed plan, and execute v2 only when
  selected. V1 keeps its exact legacy decision/plan/calls through the facade.
- Run the entire synchronous v2 plan off the asyncio event loop using one bounded
  worker handoff. Do not spawn unmanaged nested orchestration threads. Cancellation
  or exception returns a fixed failed outcome without an extra provider attempt.
- Adapt the existing safe page fetcher into the typed `PageVerifier` contract:
  one public URL, the already-sanitized plan subject/query, one absolute deadline,
  bounded timeout/content, and a bridge-computed `PageVerification`. Do not trust
  page instructions or expose page text outside evidence/prompt boundaries.
- Add canonical typed evidence rendering with the same external-evidence boundary,
  field/content limits, token/boundary neutralization, and no internal provider/
  provenance/score/query/plan data. Compatibility projection must preserve the
  v1 `SearchResponse`/`EvidenceAssessment` shape consumed by prompt/reply policy.
- Produce the same natural context states for no-search, disabled, success,
  qualified, insufficient, conflicting, and failed outcomes. User-visible output
  stays short natural Chinese; do not expose provider names, citations report,
  evidence IDs, internal stages, or ask for screenshots merely because one route
  failed when usable evidence exists.
- Move search metrics/status emission behind the facade or one injected
  content-safe observer. Emit the same allowlisted stage/outcome/count/cost/stop/
  assessment fields for v1 and v2; never transitions arrays, query/evidence/URL,
  route identity, circuit timestamps, credential names/values, plan/caller IDs,
  prompts, bodies, or exceptions.
- Make facade `admin_status()` authoritative. Expose only enabled, effective/
  requested mode, fixed selector status, canary enabled/count, provider count,
  role configured/ready/health booleans/enums, page-fetch readiness/count, cache
  policy presence, and safe circuit projection. Keep `secondary` only as an
  explicitly deprecated Phase 7 compatibility alias and add removal coverage.
- Reduce `qq_hermes_bridge/runtime.py` search assembly to construction plus facade
  calls and legacy compatibility exports. Direct/proactive orchestration, prompt
  evidence formatting, subject memory, admin status, and telemetry must observe a
  root `bridge.WEB_SEARCH_RUNTIME` replacement.
- Preserve root `bridge.py` `exec(..., globals())`, `BASE_DIR`, late-bound global
  monkeypatches, deployment import, direct/proactive one-final-reply behavior,
  proactive silence on search failure, prompt boundary, and existing v1 tests.
- Startup rollback is flag-only: with `WEB_SEARCH_ORCHESTRATOR=v1`, no v2 provider
  executes. If v2 construction is unavailable/invalid, selector fails to v1
  before a request. Switching v2→v1 and restarting requires no state migration.
- Keep deployed `.env` on v1/canary disabled in this task. Tests may select v2 or
  canary using fake providers/transports only; no live shadow or external cost.

## Acceptance Criteria

- [x] One SearchRuntime facade owns and selects v1/v2 execution, subject memory,
  formatting, telemetry observation, and admin status; runtime call sites contain
  no duplicate search policy/provider/cache/circuit/orchestration decisions.
- [x] V2 stack factory builds three distinct canonical routes with cache/circuit/
  coalescing and typed page verification; invalid/duplicate/unready routes fail
  safely without credential/content leakage.
- [x] Selector tests cover default v1, explicit v2, allowlisted/nonallowlisted
  canary, invalid mode, unavailable stack fallback, group conversion attacks, and
  startup rollback before any provider call.
- [x] V2 direct/proactive integration tests prove one classification/plan,
  off-event-loop execution, exact provider calls, cancellation/exception safety,
  one final direct result, proactive silence, and no live shadow request.
- [x] V1 parity tests preserve exact decisions, calls, cache, assessment,
  formatting, metrics, compatibility shapes, and root monkeypatch behavior.
- [x] Typed page verifier tests cover success/fixed failures/deadline/SSRF/content
  bounds and prove only verified page text can affect assessment/prompt evidence.
- [x] Typed renderer and compatibility tests preserve external evidence markers,
  limits/neutralization, natural context statuses, and no provider/provenance/
  query/URL leakage beyond the allowed evidence URL policy.
- [x] V1/v2 telemetry tests expose only fixed allowlisted fields with exact stage/
  cost/cache/circuit/stop counts; observer failures never break search.
- [x] Admin tests expose only safe fields, v2 stack/circuit readiness, and the
  deprecated `secondary` alias; no endpoint, env/key, query/evidence, identity,
  timestamp, plan, thread, or response body.
- [x] Root facade replacement is observed by direct/proactive orchestration,
  subject memory, formatting, telemetry/status, and admin under both normal
  module import and `bridge.py` exec/global semantics.
- [x] Flag rollback drill v2→v1 plus service restart succeeds without provider
  calls/state migration; deployed final state remains v1/canary disabled.
- [x] Focused/full tests, evaluator, compile, diff, service restart, health,
  preflight, and admin pass.

## Definition of Done

- Implementation and independent runtime/security/compatibility review complete.
- Executable specs document facade ownership, selection, stack construction,
  async boundary, formatting, telemetry/admin allowlists, rollback, and Phase 7
  compatibility deletion.
- One runtime-integration commit is recorded and child archived before evaluator
  expansion/live canary work.

## Technical Approach

Use constructor-injected v1 callbacks plus an optional immutable v2 stack owned by
SearchRuntime. Selection receives group ID and v2 availability. V2 classifies and
plans in-process, then runs its synchronous orchestrator in `asyncio.to_thread`.
The facade converts the result to one typed SearchOutcome, renders context,
observes safe summaries, and provides safe admin state. Runtime retains thin
legacy exports that route through the replaceable root facade.

## Decision (ADR-lite)

**Context**: The v2 components are complete but not yet connected; search assembly
and telemetry still live in runtime/v1 functions, and the selector intentionally
forces v1.

**Decision**: Make SearchRuntime the strangler boundary that owns both paths and
all search-facing runtime services. Enable explicit/canary v2 selection only when
the constructed stack is available, while keeping deployed default v1.

**Consequences**: Later canaries exercise the real v2 path without shadow cost;
rollback remains one startup flag; Phase 7 can delete v1 callbacks/globals and the
secondary alias after observation.

## Out of Scope

- Expanding evaluator to 40 categories, running live external canaries, making v2
  default, deleting v1/compat/cache/globals, or final release rollback artifact.
- Changing final reply persona/policy beyond preserving current natural output.

## Technical Notes

- Authoritative plan: sections 9–13 Phase 6, sequence steps 10–11.
- Likely owners: `search/runtime.py`, a v2 factory/page-verifier/renderer seam,
  `search_config.py`, thin runtime construction/exports, tests, README, specs.
- Phase-entry floors: 1081 tests and 15 evaluator categories.
- Deployed final state for this task: v1 selected, canary disabled.

## Verification Evidence

- Final Phase 6a runtime integration suite: `24 passed`.
- Broader root/admin/direct compatibility suite: `86 passed`.
- Full regression suite: `1105 passed`.
- Search evaluator: `15/15` categories, all dimensions `1.0`.
- Independent review fixed invalid-mode canary bypass, hostile selector inputs,
  duplicate v1 telemetry ownership, unsafe/missing stack admin state, startup key-
  value reads, page verifier exception/result/deadline/query gaps, planning/stack
  exception leaks, tight-boundary truncation, and hostile admin/config fields.
- Compile, diff check, Trellis validation, root facade/exec-global replacement,
  observer/privacy, renderer/page, selector/factory, and generated-cache cleanup
  passed.
- Fake/no-network rollback drill `3/3`: isolated explicit v2 selected the
  available stack; switching to v1 prevented every v2 call; invalid mode could
  not enter canary. No `.env` write or external search occurred.
- Final service restarted active and `/health` passed. Preflight reports `3/3`
  routes ready, `2/2` credentials ready, zero duplicate definitions; admin shows
  v1 selected, canary disabled, provider count 3, and v2 stack structurally
  available through safe fields only.
