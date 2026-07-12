# Search v2 Phase 5a — Per-provider cache and request coalescing

## Goal

Add bounded intent-aware caching and deadline-aware single-flight request
coalescing below the v2 orchestrator, independently per provider route. Reuse
successful Tavily/AnySearch/SearXNG results without freezing the combined plan or
hiding another route's current health, and prevent stable cache entries from
serving live/current/high-risk requests beyond their stricter freshness policy.

## Requirements

- Add focused canonical cache/coalescing ownership, preferably
  `qq_hermes_bridge/search/cache.py`, wrapping one typed provider route at a time.
  It must not import runtime globals, prompts, legacy search service, Hermes/
  tools/skills/processes, user/group/session state, or provider implementation
  modules.
- Cache keys are private/repr-suppressed and include provider route identity plus
  the normalized actual provider request shape: sanitized query, category,
  bounded result count, query purpose, and any topic/date/domain/native request
  filters that are truly dispatched. Exclude timeout, plan ID, caller ID, and
  non-request metadata. Never log/export the key or identity.
- Include an intent/risk cache-policy discriminator (or equivalent per-hit expiry
  validation) so an entry created under stable policy cannot outlive the TTL of a
  later current/live/high-risk request with the same provider request.
- Initial bounded success TTL policy follows the approved ranges: stable ordinary
  30–60 minutes, current/news/version 3–5 minutes, live event/schedule 30–90
  seconds, high-risk exact metric 5–15 minutes. Resolve one deterministic value
  per class, inject the monotonic clock, and make policy version explicit.
- TTL starts only after the provider call completes. Store only exact valid
  successful `SearchResponse` values containing admitted typed evidence. Never
  cache provider failures, exceptions, timeouts, malformed/empty responses,
  authentication/rate/quota/transport state, generated answers, or raw bodies.
- Do not add negative caching or stale-while-error in this task. Stable negative
  suppression requires later measurement; stale evidence remains forbidden for
  current/live/disputed/high-risk requests.
- Coalesce identical in-flight requests per provider key. Exactly one owner calls
  the provider; waiters use only their own remaining timeout/deadline, never
  extend the owner's deadline, never start a replacement while the owner is still
  active, and timing out one waiter does not cancel/evict the owner.
- A successful waiter result may be marked as a bridge-owned coalesced/cache hit
  without adding provider call or Tavily dispatch-equivalent cost. The owner
  preserves the provider's exact execution summary. Cache hits expose zero
  provider attempts/cost and fixed `cache_hit` stage outcome at orchestration.
- Cache provenance must be bridge-owned and unforgeable at the provider boundary.
  Canonical raw providers always produce noncached results; only the cache layer
  may mark a trusted cache/coalesced hit. The orchestrator attaches
  `EvidenceProvenance.cached=True` only for that trusted marker, never from an
  arbitrary provider-supplied `SearchResponse.cached` boolean/subclass.
- Use a bounded deterministic eviction policy and maximum entries per provider.
  Invalid/nonfinite/decreasing clocks, hostile keys/responses/providers, lock/
  waiter races, and owner exceptions fail closed without deadlock, unbounded
  memory, thread leaks, or content leakage.
- Keep caches independent across provider identity, request filters, policy class,
  and wrapper instance. A Tavily hit must not suppress an AnySearch call selected
  by assessment, and a cached failure must never mask provider recovery.
- Preserve v1 `SearchService` caching unchanged until Phase 7 and keep production
  v1 selected/canary disabled. This task integrates only with the opt-in v2 core.

## Acceptance Criteria

- [x] Canonical cache module has pure infrastructure imports plus typed contracts/
  provider protocol only; it has no orchestrator policy, runtime, config-global,
  prompt, legacy, provider-implementation, or external-process dependency.
- [x] Exact key tests cover provider identity, normalized request shape, actual
  filters, policy discriminator, result count/category/purpose, and omission of
  timeout/plan/caller data without exposing key contents in repr/logs.
- [x] TTL tests cover stable/current/live/high-risk boundaries, completion-time
  start, exact expiry, decreasing/nonfinite clocks, and proof a stable entry
  cannot outlive the later live/current/high-risk TTL.
- [x] Only successful nonempty exact responses are cached; every failure/error/
  empty/malformed/subclass/exception case is retried on the next call.
- [x] Concurrency tests prove one owner, many waiters, caller-specific timeouts,
  owner survival after waiter timeout, late owner completion, no replacement
  call, cleanup after all waiters, and no deadlock/thread leak.
- [x] Cache/coalesced hits yield zero provider attempts and zero Tavily dispatch
  cost while preserving evidence; owner calls retain exact provider accounting.
- [x] Only cache-layer trusted metadata produces cached provenance; forged raw
  provider flags/subclasses cannot promote cache state, ranking, or assessment.
- [x] Independent provider/policy/filter keys do not cross-hit; route recovery is
  observable because failures are never cached.
- [x] Bounded eviction, hostile objects, privacy/import-purity/repr, reversal/
  determinism, and high-volume stress tests pass.
- [x] Focused tests, full regression, evaluator, compile, diff, service restart,
  health, preflight, and admin pass with production v1/canary state unchanged.

## Definition of Done

- Implementation and independent concurrency/security review are complete.
- Executable specs document key/TTL/single-flight/trusted-cache contracts and the
  ownership boundary for the later circuit layer.
- One cache/coalescing-only commit is recorded and this child is archived before
  Phase 5b circuits/recovery begins.

## Technical Approach

Wrap each canonical route independently with a synchronous deadline-aware
provider decorator. Compute a private immutable request fingerprint and policy
class at the call boundary, check valid cache state, then elect one in-flight
owner under a lock. Waiters observe their own timeout. Store a sanitized exact
response only after owner completion and derive expiry from the completion
timestamp. Use a bridge-private typed marker/helper so orchestration can trust
cache provenance without trusting arbitrary transport responses.

## Decision (ADR-lite)

**Context**: The v1 combined-response cache uses one TTL and can hide route
recovery or serve a stable entry too long for a later live question.

**Decision**: Cache one normalized provider request per route, with intent-aware
TTL and single-flight at that same boundary. Do not cache failures or whole plans.

**Consequences**: Tavily reuse no longer freezes AnySearch/SearXNG decisions;
live/current freshness is bounded; Phase 5b can place circuits outside network
dispatch while still checking cache before opening a new call.

## Out of Scope

- Circuit breakers, backoff/jitter, half-open probes, auth rotation/revocation,
  quota/rate recovery, negative cache, or stale-while-error.
- Production v2 selection, runtime ownership, canary, evaluator expansion, reply
  changes, or v1 cache removal.

## Technical Notes

- Authoritative plan: section 8, Phase 5 deliverables, sequence step 9.
- Likely owners: `search/cache.py`, request/cache contracts, orchestrator trusted
  cache integration, focused concurrency tests, README, and backend specs.
- Phase-entry floors: 971 tests and 15 evaluator categories.
- Production remains v1 selected, canary disabled, all provider routes ready.

## Verification Evidence

- Final focused cache/orchestrator suite: `111 passed`.
- Provider/v1 adapter compatibility suite: `293 passed`.
- Cache concurrency stress: `20` repeated rounds plus final `10` rounds passed.
- Full regression suite: `1017 passed`.
- Search evaluator: `15/15` categories, all dimensions `1.0`.
- Independent review fixed nine classes of race/trust/key/bounds/mutation issues:
  completed-flight recovery masking, same-thread deadlock, copied/pickled trusted
  markers, normalizer timeout omission, case-fold key drift, clock-reversal cache
  revival, unbounded inflight keys, mutable-object poisoning, and incorrect hit
  attempts/outcomes.
- Compile, tracked/untracked diff checks, Trellis validation, import/repr/privacy,
  and generated-cache cleanup passed.
- Final service is active and `/health` passed; preflight reports `3/3` roles
  ready, `2/2` credentials ready, zero duplicate definitions, v1 selected, and
  canary disabled; admin reports all three routes ready.
