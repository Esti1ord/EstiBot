# Quality Guidelines

> Code quality standards for backend development.

---

## Overview

Backend command modules must be usable from a normal checkout without private,
gitignored runtime data. Runtime data files may customize behavior, but they must
not be the only source of core command contracts.

---

## Required Patterns

### Scenario: JRRP fortune grading defaults

#### 1. Scope / Trigger

- Trigger: Changing `qq_hermes_bridge/jrrp.py`, the `jrrp` command reply, or
  `jrrp_results.json` override handling.
- Why: `jrrp_results.json` is gitignored runtime data. A normal install must
  still produce every fortune grade instead of collapsing to a single fallback.

#### 2. Signatures

```python
DEFAULT_RESULTS: dict[str, Any]

def level_for_score(results: dict[str, Any], score: int) -> dict[str, Any]: ...
```

`build_jrrp_reply(...)` should keep calling `level_for_score()` instead of
reimplementing score-range selection.

#### 3. Contracts

- Built-in defaults must cover all score ranges:
  - `天选之人`: `100`
  - `大吉`: `90-99`
  - `中吉`: `75-89`
  - `小吉`: `60-74`
  - `平`: `40-59`
  - `小凶`: `20-39`
  - `凶`: `5-19`
  - `大凶`: `0-4`
- `jrrp_results.json` remains local runtime data and must not be committed.
- Valid custom `results["levels"]` entries override built-in defaults for scores
  they match.
- Missing, malformed, or unmatched custom levels fall back to built-in defaults,
  not to only `平`.
- A level entry is usable only when it is a dict with `name`, `min`, and `max`,
  and `int(min) <= int(max)`.

#### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| `results` is `{}` or not a dict | Use built-in `DEFAULT_RESULTS["levels"]` |
| `results["levels"]` missing/not a list | Use built-in defaults |
| Custom level has non-integer `min`/`max` | Ignore that entry and keep searching |
| Custom level has `min > max` | Ignore that entry and keep searching |
| Custom levels are valid but do not match `score` | Use matching built-in default |
| Built-in defaults are unexpectedly unmatched | Return final safe `DEFAULT_LEVEL` |

#### 5. Good/Base/Bad Cases

- Good: `level_for_score({}, 100)["name"] == "天选之人"`.
- Base: A local custom level like `{"name": "测试吉", "min": 50, "max": 50}`
  returns `测试吉` for score `50`.
- Bad: Falling back to `DEFAULT_LEVEL` directly whenever `jrrp_results.json` is
  missing, because that makes all scores render as `平`.

#### 6. Tests Required

- Unit tests for boundary scores:
  `0, 4, 5, 19, 20, 39, 40, 59, 60, 74, 75, 89, 90, 99, 100`.
- Unit tests that invalid custom results fall back to built-in grades.
- Unit tests that valid custom levels override defaults.
- Unit tests that unmatched custom ranges fall back to built-ins.
- Focused command tests should keep passing for once-per-day state behavior and
  bridge-level `jrrp` replies.

#### 7. Wrong vs Correct

##### Wrong

```python
def level_for_score(results: dict[str, Any], score: int) -> dict[str, Any]:
    levels = results.get("levels") if isinstance(results, dict) else None
    if isinstance(levels, list):
        for level in levels:
            ...
    return DEFAULT_LEVEL  # Only 平 when runtime JSON is absent.
```

##### Correct

```python
def level_for_score(results: dict[str, Any], score: int) -> dict[str, Any]:
    levels = results.get("levels") if isinstance(results, dict) else None
    return (
        _matching_level(levels, score)
        or _matching_level(DEFAULT_RESULTS["levels"], score)
        or DEFAULT_LEVEL
    )
```

---

- Do not make a user-facing command's core behavior depend solely on a
  gitignored local data file.
- Do not duplicate JRRP grade-range parsing in runtime or handler code; use
  `level_for_score()` as the single selection point.

---

## Testing Requirements

- For command modules with built-in fallbacks plus local overrides, test both the
  no-runtime-data path and the valid-custom-override path.
- Boundary-based grading/routing logic must test every range boundary, not just a
  representative midpoint.
- Pure search-policy extraction must test canonical/legacy equality for every
  fixed decision reason and adversarial precedence boundary; frozen typed
  volatility/risk/answer-slot/source fields; exact, invalid, imprecise, and
  timezone-boundary dates; version/score/metric-range versus real event-date
  hyphen disambiguation; English exact relative-day word boundaries; CQ source
  spoof rejection; sanitization after long private prefixes; and subject memory
  TTL, bound, scalar isolation, inheritance, clearing, and late binding.
- Run randomized canonical-v1 differential cases for action/reason/query and
  sanitizer output, plus both policy-first and legacy-first import orders. The
  facade must have a regression proving it projects a supplied decision without
  invoking full classification again.
- A search-policy module purity test must inspect imports and reject runtime,
  provider transport, planner, ranking, assessment, cache, prompt, and legacy
  search-service dependencies.
- Pure planner extraction must test exact v1 projection parity for decision,
  queries, order/count, category, result/candidate/time bounds, sanitization,
  official/disambiguation/metric/English expansion, and both exact and absent
  event dates. Seeded randomized cases must compare the canonical compatibility
  projection with `build_search_plan`.
- Planner tests must assert explicit stable purposes for every variant, no
  fabricated date in canonical date-less events, range retention, opaque-ID
  repr safety, validated preferred domains, at-most-four unique queries, and
  invalid/NaN/infinite budget bounds. An import-purity test must reject runtime,
  provider, cache, ranking, assessment, prompt, and legacy service dependencies.
- Planner parity must use a frozen digest or another independent pre-extraction
  oracle over thousands of seeded combinations. Comparing a v1 wrapper with a
  projection produced by the same planner is not independent evidence. Include
  historical substring/month-day quirks and strict canonical version, score,
  metric-range, imprecise-date, range, and event-date cases.
- V1/v2 plan adapters must round-trip arbitrary valid legacy query tuples,
  order, category, and bounds. Purpose metadata is copied by exact canonical
  query identity; unmatched queries use one fixed fallback, never index/text
  inference.
- Pure ranking extraction must test exact canonical-v1 equality for order and
  every public/hidden `SearchEvidence` field; tracking URL normalization;
  multi-provider/query provenance merge; independent page verification;
  publisher-local timestamp dates; target-date provenance; relevance,
  freshness, authority, completeness, domain diversity, and stable ties.
- Ranking parity must use a frozen digest produced by the pre-extraction
  monolith over at least 2,000 seeded cases. Comparing the v1 wrapper with a
  second path backed by the live canonical module is not independent evidence.
- Ranking trust tests must prove provider-authored provenance, rank, score,
  date-constraint, page verification, original-source, and display-source flags
  cannot improve quality, while explicitly bridge-owned metadata round-trips
  losslessly. Include invalid URLs/dates/containers, hostile iterables, 200-item
  result bounds, field/provenance bounds, repr privacy, import purity, reversal-
  stable provenance/page merge, and proof that private v1 metadata sentinels are
  type-tagged, collision-safe, repr-suppressed, and absent from public outputs.
- Pure assessment extraction must test exact v1 equality for status, reason,
  independent/recent/original counts, and follow-up text with an independent
  pre-extraction oracle over at least 2,000 seeded cases. The canonical path must
  separately test first-class `missing`, `next_action`, and follow-up purpose.
- Assessment tests must cover no evidence, zero relevance, source requests,
  freshness/target-date gaps, high-risk corroboration, qualified current events,
  numeric and matchup conflicts, unrelated numbers, units/ranges/versions,
  multi-metric pages, other match days, verified versus failed page excerpts,
  deterministic >bound shuffles/reversals, and sanitized duplicate follow-ups.
- Trust/privacy tests must forge malformed dataclass instances and hostile
  containers for plan, intent, variants, evidence, provenance, page verification,
  and assessment. Assert fail-closed results, fixed enums/count bounds, no host
  calendar access, no provider/rank/arrival-order promotion, repr safety, import
  purity, no recursive follow-up, and no query/URL/evidence/identifier leakage.
- Compatibility tests must name and isolate the three Phase 7-only exceptions:
  date-less event assessment uses today, nonempty zero-relevance evidence
  preserves historical v1 output, and explicit-source requests retain the old
  no-gate result. Canonical typed tests must prove none leaks into v2 behavior.
  The lossy five-field v1 assessment may reconstruct historical follow-up policy
  only inside compat; canonical callers must consume `missing`/`next_action`.
- Phase 4 orchestrator tests must enumerate named state scenarios rather than
  synthesize a desired cost ratio. Cover sufficient early stop, conditional and
  second-assist rules, qualified corroboration, external exhaustion, fallback,
  targeted fetch, one follow-up, partial evidence, every provider failure class,
  exact timeout propagation, deadline races, decreasing/nonfinite clocks, and
  terminal stop states with exact calls/transitions/counts.
- Assert budget reservation occurs before dispatch, but Tavily cost comes only
  from the exact canonical provider summary after actual HTTP dispatch. Required
  cases: deadline-before-call=0, missing key/invalid endpoint/empty query=0,
  dispatched timeout/HTTP/JSON/shape/late result=1, forged subclass summary=0.
- Purpose exhaustion tests must prove `(role, purpose)` uniqueness across
  different IDs and permutations. Provenance tests must reject unsafe URLs and
  forged cache/page/rank/score/date/domain flags, prove actual query-date matching,
  domain=false until a request compiler applies it, and retain deterministic
  multi-route evidence under reversal/shuffle.
- The cost fixture must contain at least 40 named stage/fault scenarios, assert
  every scenario's actual call/cost first, then assert Tavily basic-equivalent
  `median <= 1` and `p95 <= 2`. Include import purity, repr/privacy, malformed
  plans/providers/fetchers/responses, v1 selector/canary non-change, full suite,
  evaluator, service restart, health, preflight, and admin readiness.
- Per-provider cache tests must prove exact equality between the provider's own
  `normalize_request()` output and the private fingerprint. Include case-
  preserving queries, count/category/purpose, policy version/class, route
  isolation, timeout/variant omission, and no repr/log/serialization disclosure.
- TTL tests must cover all four policy values and bounds, completion-time start,
  exact expiry, zero-disable, stable-to-live/current/high-risk isolation, invalid/
  reversed clock cache clearing, LRU order, and bounded distinct inflight.
- Single-flight stress must cover one owner/many waiters, caller-specific timeout,
  timed-out waiter owner survival, late join while active, arrival after publish,
  failure/uncacheable recovery, owner exception, same-thread reentry, many keys,
  and repeated high-contention runs with no deadlock/thread leak.
- Trust/mutation tests must attack copy, deepcopy, dataclass replace, pickle,
  subclass, token/cached flag forgery, `object.__setattr__`, response/evidence/
  summary mutation, and inadmissible trusted hits. Assert only the original minted
  identity is trusted; every hit is independently rebuilt and always refunds
  provider/follow-up attempts and Tavily cost while using fixed `cache_hit`.
- Circuit tests must exhaust the fixed auth/rate/quota/transport matrix and all
  non-opening protocol/content/config errors; class-specific initial delay,
  exponential growth, jitter, cap, transition/reset; exact cooldown boundary;
  one distinct-key half-open probe; fail-fast concurrency; success close/probe
  reopen; call-time key appearance/rotation/revocation; independent routes;
  cache-hit bypass/failure non-caching/recovery visibility; zero rejection cost;
  hostile clocks/jitter/config/responses; reentry/copy/pickle/privacy; and repeated
  high-contention bounded-state stress. Use fake credentials only.
- Circuit mutation tests must force-change nested `Evidence`, provenance,
  `PageVerification`, and `SearchExecutionSummary` after owner/waiter returns and
  prove cache/circuit/other waiters remain unchanged. Equal waiter failures must
  be identity-distinct.
- Policy adversarial tests must request below/above/swapped/nonfinite ranges and
  assert the immutable hard clamps for every class. Reentrant clock→status tests
  and stale provider completions must assert epoch invalidation, bounded cooldown,
  zero unintended probe dispatch, and preservation of the caller's exact safe
  execution summary.
- Runtime selector tests must cover default v2, explicit v1/v2, allowlisted and
  nonallowlisted canary, unavailable stack, invalid mode before canary, bool/
  numeric-string/container/conversion-hook group IDs, and zero-provider-call
  startup rollback. Legacy-compatibility tests that require v1 must select it
  explicitly. Assert deployed final state v2/canary off after cutover.
- Stack tests must prove exact Tavily/AnySearch/loopback-SearXNG roles, duplicate
  identity rejection, structural availability, env-slot-only startup checks,
  cache/circuit composition, page fetch bounds, and no live startup request or
  credential-value read/retention.
- Runtime integration tests must prove classify and plan each occur once, one
  `asyncio.to_thread` call, no v1 shadow/retry, fixed cancellation/planner/stack/
  execution failures, direct one-result/proactive silence, v1 behavioral parity,
  and root facade replacement under normal import and bridge exec/globals.
- Rendering/page tests must cover SSRF/fixed fetch failures, sanitized query,
  deadline clamp, malformed results, boundary/token injection, exact one start/
  end marker at 240/normal/max caps, public-field-only rendering, and all natural
  assessment context states.
- Observer/admin tests must inject hostile builders/mappings/containers/content,
  assert one safe v1/v2 telemetry stream and observer failure isolation, and
  verify only requested/effective/status/canary/count/readiness/health/circuit/
  page/cache/deprecation fields survive.
- Passive observability privacy tests must cover startup, ordinary runtime log,
  runtime_stats, safe event, search result, detailed/public health, and passive
  admin runtime fields. Attack direct/nested/case/punctuation aliases, plural IDs,
  UUID/key/handle/no/number/tid/worker forms, raw digits in field names, str
  subclasses, non-string keys, arbitrary fake hashes, depth/count bounds, and
  rendered sentinel values.
- Fresh-import tests must isolate repo-local group configuration and capture both
  package runtime and root bridge exec/global startup. Assert no PID/group
  sentinel survives while `target_group_configured`/`allowed_group_count` do.
  Active authenticated group admin/memory/config flows, sensitive content-analysis
  isolation, and Prometheus default-off/explicit-opt-in behavior must remain green.

### Authoritative Search v2 Offline Evaluator

- `qq_hermes_bridge/search_eval.py` schema version 2 is the required pre-canary
  quality gate. The authoritative fixture must contain at least 45 unique case IDs
  and 45 unique meaningful categories (the current committed set has 64), with no
  renamed exact behavioral duplicates, padding/filler categories, or zero-
  assertion cases.
- Required dimensions are: `intent`, `plan`, `privacy`, `freshness`,
  `source_quality`, `conflict`, `assessment`, `orchestrator_calls`,
  `orchestrator_stop`, `cost`, `selector`, `boundary_render`, `natural_output`,
  `trace_policy`, and `false_refusal`. Each dimension needs passing assertions
  from at least two distinct case IDs; repeated assertion rows in one case do not
  satisfy depth.
- The evaluator calls canonical policy/planner/ranking/assessment/orchestrator/
  selector/rendering/reply code. Script providers are exact in-memory typed
  responses with fixed 2026-07-12 time; evaluation must not open network sockets,
  mutate environment variables, read live keys, start threads, or shadow runtime.
- Dataset schema rejects unknown root/case/mode/assertion/script/selector/render
  fields, incompatible mode fields/assertions, wrong assertion types/enums/bounds,
  duplicate IDs/categories, exact duplicate behaviors under new names, real/bare
  public domains, QQ/user/group identifiers, UUIDs, credential/env markers,
  prompt/chat/provider dumps, unbounded text/cases/timing, and model-reply privacy
  violations. Only reserved `.example` hosts are allowed.
- Authoritative CLI completion requires category floor, coverage, schema and
  execution integrity, all 15 scores `1.0`, overall `1.0`, zero failures, Tavily
  median `<=1`, and p95 `<=2`. `--min-score` may lower ordinary assertion scoring
  for local exploration, but schema, coverage, execution, category, and cost gates
  remain hard failures.
- Quality cases must include current/sports short-follow-up behavior (`今天的呢`),
  exact/date-less event semantics, qualified direct answer without false refusal,
  corroborated sufficient answer, old-match exclusion, matchup conflict,
  unrelated/equivalent-unit/version/range numeric cases, source gates, verified/
  failed page evidence, all-provider-empty, unauthenticated assist skip, early
  stop/assist/fallback/fetch/follow-up/deadline, trusted cache and circuit-open
  zero-cost behavior, selectors, tight evidence boundaries, natural Chinese,
  one direct trace and proactive no-trace.
- Mutation tests must alter observed inputs/behavior rather than simply changing
  expected labels. They must independently catch false freshness, missing assist/
  fallback, excess Tavily cost, source spoofing, conflicts, false refusal,
  AI/report artifacts, non-Chinese/empty/overlong output, trace excess, privacy/
  schema violations, duplicate padding, and network/environment side effects.

### Search v2 Canary and Startup Rollback

- `scripts/search-v2-canary.py` is default-offline. Provider modes require an
  explicit `--live`; runs are bounded `1..5`, timeout `1..15s`, and the only
  official report path is `docs/search-v2-canary-report.md`. Reject symlinks,
  parent symlinks, directories, aliases/nonunique paths, partial live modes, and
  hostile values. Unexpected exceptions return fixed safe JSON/exit codes.
- Offline mode must build real structurally available/unavailable v2 stacks for
  selector/startup rollback while proving zero provider/model/OneBot/QQ calls and
  exact environment equality. It also exercises the 64-category evaluator,
  trusted cache, fake auth open/pre-cooldown/half-open/revocation, invalid mode,
  allowlisted/nonallowlisted selection, and v2→v1/unavailable rollback.
- Live direct canaries use exact canonical primary, authenticated assist, and
  literal-loopback fallback adapters. AnySearch missing credential is a fixed
  not-ready result and must never make an anonymous request. Validate typed
  nonempty results and exact canonical summaries without emitting content.
- Forced fallback uses fixed fake external failures and real loopback fallback.
  The current accepted contract is exactly two fake primary calls, one fake
  assist call, one local fallback call, zero external Tavily cost, and sufficient
  final assessment. Assertions come from observed calls, not expected labels.
- Live cache wraps canonical Tavily with an independent delegate dispatch counter:
  two logical calls must equal one actual network owner plus one trusted hit whose
  execution summary/cost are all zero.
- Replay default is three and maximum five. Every run must be usable and avoid
  `no_evidence|answer_slot_mismatch`; at least two of three are qualified or
  sufficient. Assert per-role/fetch/follow-up/cost bounds, no unbounded run,
  Tavily median `<=1`/p95 `<=2`, and zero provider-thread leak. It runs no model,
  reply generation, OneBot, QQ, or live shadow.
- Official report generation is permitted only for full three-run live all-mode.
  It records committed HEAD separately from honest dirty/clean tested state,
  tool version, fixed aggregate rows, request/cost/reliability/rollback/final
  service fields, and no content. Sanitize hostile stage/status/error/revision/
  time fields and normalize write failure.
- Completion evidence includes bounded live unified pass, full suite, evaluator,
  compile/diff/Trellis, report leakage scan, service restart/health, preflight
  `3/3` roles + `2/2` credentials + zero duplicates, admin readiness, and final
  deployed mode required by the active release phase. The Phase 6 report may
  retain its historical v1/canary-off result; after default cutover the current
  deployment must finish v2/canary-off. Startup rollback is not the later
  previous-artifact deployment rollback drill.

### Search v2 Default Cutover and Release Rollback

- The canonical typed config, environment loader, examples, evaluator defaults,
  metrics allowlists, operations guidance, and production deployment must agree
  that v2 is the default. Explicit v1 remains only a bounded emergency selector
  until legacy removal; tests must not inherit it implicitly.
- The previous release manifest pins one complete immutable Git revision. Its
  materialized artifact comes only from tracked files and must reject missing,
  abbreviated, malformed, or mismatched revisions plus unsafe/symlink roots.
- Never copy live `.env` into a release artifact. The compatible rollback config
  is a small versioned allowlist with fixed safe values. Reject duplicate keys,
  unknown keys, overlong input, extra lines, control bytes, shell expansion, and
  symlinked config paths.
- The immutable source artifact is never the service working directory. Each
  drill creates a disposable runtime copy so logs, bytecode, caches, sockets, or
  other runtime writes cannot mutate the artifact; cleanup removes every copy.
- Service rollback installation must use exclusive creation and reject existing,
  replaced, or symlinked systemd drop-ins. Every failure path restores the last
  verified current service, reloads the manager, removes overrides and temporary
  files, and verifies the final healthy v2 selection.
- Startup selector `v2 -> v1 -> v2` and previous artifact/config
  `v2 -> previous-v1 -> v2` are distinct drills. Selection-only rollback must
  dispatch zero provider/model/OneBot/QQ calls. Both drills finish with canary
  disabled and no residual override or temporary runtime directory.
- Pre-commit evidence is not committed-artifact evidence. After the cutover
  commit, rerun the full suite, strict evaluator, safe structural canary, service
  health/preflight/admin checks, and both rollback drills from a clean worktree;
  regenerate the aggregate report with the committed revision.
- Release tests must cover path traversal, symlink parents/leaves, existing-file
  races, partial writes, interrupted restoration, dirty artifact detection,
  immutable-source mutation, cleanup idempotence, fixed report schema, and zero
  sensitive/runtime content.

---

## Code Review Checklist

- [ ] Does the command still work from a clean checkout without private runtime
      data files?
- [ ] Are local overrides additive/customizing rather than required for core
      behavior?
- [ ] Are all boundary scores or routing thresholds covered by focused tests?
- [ ] Are gitignored runtime data files kept out of commits?
