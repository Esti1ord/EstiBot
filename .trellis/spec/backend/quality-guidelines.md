# Quality Guidelines

> Backend quality and verification contracts.

## Overview

Core behavior must work from a normal checkout without private gitignored data.
Local runtime data may customize behavior but must not be the only source of a
command or routing contract.

## Offline group-chat naturalness baseline

- `qq_hermes_bridge/chat_naturalness_eval.py` and
  `tests/fixtures/chat_naturalness_baseline.json` are the deterministic Phase 0
  baseline for prompt and social-style evolution.
- The fixture contains invented, sanitized direct and proactive conversations;
  it never reads `.env`, logs, group files, private runtime paths, symlinks,
  network resources, model providers, OneBot, QQ, threads, or runtime state.
- Required behavior coverage includes factual/simple questions, continuation,
  teasing, venting, comfort, disagreement, ambiguous reference, technical
  explanation, usable and insufficient search evidence, proactive speech, and
  proactive silence.
- Required scores cover reply act, observed tone, answer-first behavior,
  unnecessary disclaimers, AI/report phrasing, length/format fit, addressee,
  repetition, slang/mimicry, persona, factual/search behavior, proactive
  precision, and silence precision. Metrics that do not apply to a case are not
  counted as automatic passes.
- Candidate reply-act, addressee, and tone fields represent independent blind
  human observations and are never accepted as model-supplied self-labels.
- The authoritative fixture must keep `good > base > bad`, with the `good` arm at
  `1.0`; top-level metric scores describe the tracked legacy/base arm so later
  prompt variants have an honest comparison point.
- CLI and test output is aggregate-only: it may expose counts, scores, candidate
  arm names, and metric names, but never case identifiers, messages, replies,
  prompts, runtime configuration values, or private paths.
- Use `docs/chat-naturalness-human-ab-rubric.md` for blind human comparison. Hard
  factual, addressee, privacy, search, persona, and interruption failures are not
  tradeable against style preference.

```bash
./venv/bin/python -m qq_hermes_bridge.chat_naturalness_eval tests/fixtures/chat_naturalness_baseline.json
```

## Offline group-style replay

- `tests/fixtures/group_style_learning_replay.json` contains invented, sanitized
  multi-speaker messages only. It proves qualified learned cards fit declared
  group attributes better than the neutral card without reproducing source text.
- Replay and repository tests run with private runtime style learning disabled
  globally; tests that exercise observe/inject replace the service with `tmp_path`
  repositories explicitly.
- The suite must not create or modify `groups/**/style_profile.sqlite3`, sidecars,
  or `groups/.style_learning_speaker_key`. Use the public
  `STYLE_LEARNING_MODE=disabled` switch in shared test configuration, never a
  production `PYTEST_CURRENT_TEST` branch.
- Full verification scans SQLite schema/dump/bytes for absence of fixture source
  text, identifiers, and unapproved manual content, and covers concurrent updates,
  migration rollback, corruption, symlink/hardlink/path safety, cache expiry,
  bounded shutdown, and content-safe admin/metrics output.

## Offline per-user style replay

- `tests/fixtures/user_style_learning_replay.json` contains invented repeated
  direct interactions only. It proves qualified repeated-user preferences improve
  declared direct-output style while a new user remains identical to the group/
  neutral path and proactive prompts remain user-profile-free.
- Shared test setup disables both `STYLE_LEARNING_MODE` and `USER_STYLE_MODE`
  before bridge imports. Every active observe/inject user-profile test replaces
  repositories/caches with `tmp_path` state.
- Required adversarial coverage includes reported/quoted third-party preferences,
  first-person nickname grammar, same-field current conflicts, direct eligibility,
  event/group mismatch, expired-history reset, pinned-control persistence/cap
  protection, exact v1→v2 schema migration, and absence of sensitive fields/raw
  IDs/passive values.

## Offline session-rhythm replay

- `tests/fixtures/session_rhythm_replay.json` contains invented aggregate-only
  situations for rapid banter, quiet technical talk, heated/serious context,
  expressive chat, long factual detail, topic reset, recent bot participation,
  and overnight expiry.
- Compare the session resolver with the real neutral Phase-5 resolver, not an empty
  string or missing-marker strawman. Situational cards must improve declared tone/
  length dimensions while factual detail, current explicit preference, proactive
  suppression, group/user/new-user replays, and naturalness/search gates remain
  unchanged.
- Tests set `SESSION_RHYTHM_ENABLED=false` globally before bridge imports. Active
  tracker tests install isolated in-memory trackers/clocks explicitly and assert
  no SQLite/context/group-file writes.

## Offline naturalness-guard replay

- `tests/fixtures/naturalness_guard_replay.json` covers normal chat/technical/
  searched/uncertain/list/code/URL/refusal cases and fixed failure families. Normal
  acceptance and failure detection must both be `1.0`; normal-sample repair rate
  must be `0`.
- The evaluator validates fixed expected action/reason and rejects schema/action/
  output mutations. Do not weight traffic to hide false positives or compute a
  strawman repair rate.
- Repair-rate telemetry is first-pass retries divided by all first-pass assessments
  (`accepted + retry`), independent of retry success. Failed repairs must increase,
  not decrease, the compiler-regression signal.

## Offline feedback-learning replay

- `qq_hermes_bridge/feedback_learning_eval.py` and
  `tests/fixtures/feedback_learning_replay.json` are the deterministic Phase-8
  recovery gate. The fixture is synthetic and contains no real chat, IDs, URLs,
  prompts, replies, nicknames, or private paths.
- The replay proves four outcomes: an injected bad automatic preference can be
  unqualified, a good qualified preference is reinforced, ambiguous engagement
  alone cannot game qualification, and explicit rejection disables only the exact
  unpinned automatic preference.
- Output is aggregate-only and bounded. Schema/execution failures use fixed codes;
  never print fixture content, event/speaker keys, feature values, SQL, database
  paths, prompts, replies, or exception text.
- Runtime/repository tests cover tied direct/reply/delete/admin/guard events,
  prompt byte identity, observe no-mutation, apply exact-feature mutation, task
  caps/timeouts/shutdown, isolation, echo adoption, idempotence, v2-to-v3 migration,
  corruption/path safety, reset, and passive privacy.

```bash
./venv/bin/python -m qq_hermes_bridge.feedback_learning_eval tests/fixtures/feedback_learning_replay.json
```

## JRRP fortune grading defaults

- Built-in defaults cover: `天选之人=100`, `大吉=90..99`, `中吉=75..89`,
  `小吉=60..74`, `平=40..59`, `小凶=20..39`, `凶=5..19`, `大凶=0..4`.
- Valid local `results["levels"]` entries override matching built-ins.
- Missing, malformed, reversed, or unmatched local ranges fall back to the
  matching built-in grade rather than collapsing to `平`.
- Tests cover every range boundary plus valid override and malformed fallback.

## Canonical search testing requirements

### Policy, planner, ranking, and assessment

- Policy tests cover every fixed decision reason and precedence boundary,
  frozen volatility/risk/answer-slot/source fields, exact/invalid/imprecise dates,
  timezone boundaries, version/score/metric-range disambiguation, CQ/source spoof
  rejection, long private prefixes, and bounded raw-turn scanning.
- Subject-memory tests cover TTL, capacity eviction, scalar group/user isolation,
  non-search clearing, sanitized inheritance, configured-timezone relative dates,
  and calendar callback failure without host-local fallback.
- Planner tests cover explicit stable purposes, at most four independently
  sanitized unique variants, exact/range/no-date semantics, validated domains,
  opaque-ID privacy, and invalid/NaN/infinite budget bounds.
- Ranking tests cover tracking URL normalization, deterministic dedupe,
  multi-path provenance merge, independent page verification, publisher-local
  dates, relevance/freshness/authority/completeness/diversity, reversal stability,
  and proof that provider role/name/score/rank/order cannot promote quality.
- Assessment tests cover no/irrelevant evidence, source and freshness gates,
  high-risk corroboration, qualified current events, numeric/matchup conflicts,
  unrelated numbers, units/ranges/versions, multi-metric pages, other match days,
  verified versus failed pages, bounded permutations, and one typed follow-up.
- Pure-module tests reject runtime, provider transport, prompt, and deleted
  search-module imports. Hostile containers/dataclasses fail closed with fixed
  enums/counts and no content leakage.

### Providers, orchestrator, cache, and circuit

- Tavily tests cover exact official destination, call-time credential rotation,
  fixed request shape, sanitize-before-bound order, zero pre-dispatch cost, one
  dispatched basic-equivalent attempt, response bounds, health, and safe errors.
- AnySearch tests cover authenticated operator routing, onboarding discard,
  anonymous/auth circuits, key appearance/rotation/revocation, endpoint safety,
  JSON-RPC/Markdown/structured parsing bounds, URL/date/dedupe safety, and fixed
  fault/health states.
- SearXNG tests cover literal IPv4/IPv6 loopback only, no redirect/proxy
  inheritance, request/normalization bounds, optional call-time key, and fixed
  error/health/circuit classes.
- Orchestrator tests cover sufficient early stop, conditional/second assist,
  external exhaustion, fallback, selective fetch, one follow-up, partial evidence,
  every provider failure class, exact timeout/deadline races, hostile clocks,
  purpose uniqueness, unsafe evidence rejection, order invariance, and terminal
  transitions with exact calls/costs.
- Budget is reserved before dispatch. Tavily cost comes only from an exact
  canonical provider summary after actual HTTP dispatch; forged subclasses and
  other roles cannot mint cost.
- Per-route cache tests cover exact normalized-key identity, four TTL policies,
  completion-time expiry, route/policy isolation, LRU/inflight bounds, one owner/
  many waiters, caller timeout, owner survival, failure recovery, recursion,
  mutation/copy/replace/pickle/subclass attacks, and trusted-hit zero accounting.
- Circuit tests exhaust auth/rate/quota/transport classes and non-opening protocol
  failures, bounded exponential backoff/jitter, exact cooldown, one route-wide
  half-open probe, epoch races, call-time key changes, cache composition, zero
  rejection cost, hostile clocks/reentry/copy/pickle, and contention bounds.

### Runtime and visible output

- Stack tests prove exact Tavily/AnySearch/loopback-SearXNG roles, duplicate
  identity rejection, currently non-empty required credentials, cache/circuit
  composition, page-fetch bounds, and zero live startup requests.
- Runtime tests prove one classify/plan and one `asyncio.to_thread` execution,
  fixed cancellation/planner/stack/execution failures, no alternate-engine retry
  or shadow, direct/proactive behavior, safe observer/admin, and root
  `bridge.py` exec/globals/`BASE_DIR`/`WEB_SEARCH_RUNTIME` replacement behavior.
- Direct integration tests must cover successful evidence injection, natural
  cleanup, at most one real bridge-selected trace, total cap, qualified-evidence
  anti-refusal, fixed failure, and no-search bypass.
- Proactive integration tests must cover successful evidence injection, artifact
  stripping, no links, total cap, artifact-only silence, evidence boundary/control
  injection, provider/auth failure silence, insufficient/conflicting silence, and
  no-search bypass.
- Rendering/page tests cover SSRF/fixed failures, pinned/revalidated addresses,
  deadlines, malformed results, boundary/token injection, exact one start/end
  marker under tight caps, and public-field-only rendering.
- Passive output tests attack nested identifier aliases, hostile keys/containers,
  URLs, endpoints, credentials, queries/evidence, prompts/replies, response text,
  PID/thread/plan/artifact data, and verify only allowlisted fixed/count/boolean
  fields survive.

## Strict offline evaluator

- `qq_hermes_bridge/search_eval.py` schema v2 is required.
- The authoritative fixture has at least 64 unique meaningful categories and no
  filler/duplicate behaviors.
- Required dimensions are `intent`, `plan`, `privacy`, `freshness`,
  `source_quality`, `conflict`, `assessment`, `orchestrator_calls`,
  `orchestrator_stop`, `cost`, `selector`, `boundary_render`, `natural_output`,
  `trace_policy`, and `false_refusal`; each has at least two distinct cases.
- All dimensions and overall score must equal `1.0`, failures must be empty,
  Tavily basic-equivalent median `<=1`, p95 `<=2`.
- Qualified/usable evidence plus a visible refusal phrase is a hard failure.
- Evaluation is offline: no sockets, threads, live credentials, environment
  mutation, model, OneBot, QQ, or runtime shadow execution.

```bash
./venv/bin/python -m qq_hermes_bridge.search_eval tests/fixtures/search_quality_eval.json --min-score 1.0
```

## Canary, deployment, and rollback

- `scripts/search-v2-canary.py` defaults offline. Live provider checks require
  explicit opt-in, bounded runs/timeouts, aggregate content-safe output, and no
  model/OneBot/QQ traffic.
- Live structural coverage includes canonical primary, authenticated assist,
  literal-loopback fallback, forced fallback, trusted cache, replay bounds,
  thread-leak checks, service restart/health/preflight/admin, and safe report scan.
- Final deployment preflight requires `3/3` canonical roles, `2/2` non-empty
  required credentials, and zero duplicate definitions.
- There is no source/startup engine rollback after legacy deletion. Rollback uses
  the pinned complete tracked previous artifact plus its allowlisted non-secret
  config contract through `scripts/search-release.py drill`.
- Never copy `.env`, logs, groups, caches, bytecode, sockets, or other runtime
  data into a release artifact. The immutable artifact is never the service work
  directory; drills use disposable copies and restore current healthy v2 in
  `finally`, with no residual drop-in/runtime copy.
- Committed-artifact evidence requires a clean committed worktree, full suite,
  evaluator, compile/shell/diff/static audits, bounded live structural canary,
  restart/health/preflight/admin, and previous-artifact rollback.

## Required commands

```bash
git diff --check
bash -n start-bridge.sh scripts/*.sh
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
./venv/bin/python -m pytest tests -q
./venv/bin/python -m qq_hermes_bridge.search_eval tests/fixtures/search_quality_eval.json --min-score 1.0
./venv/bin/python -m qq_hermes_bridge.feedback_learning_eval tests/fixtures/feedback_learning_replay.json
```

## Prompt rollout release evidence

- `prompt_rollout_release.py` accepts versioned aggregate counters only and uses
  the tracked `prompt-rollout-v1` thresholds. Unknown fields, duplicate variant/
  stage categories, impossible counters, symlinks, oversized files, and threshold
  mutation fail closed.
- `prompt_rollout_blind_ab.py` accepts opaque synthetic case/rater keys, fixed
  left/right/tie choices, hidden balanced order, and fixed rubric flags only.
- Repository fixtures are synthetic and must always report
  `insufficient_evidence`; only an explicitly approved aggregate live artifact can
  pass. The evidence label alone is not approval: release and blind-rating CLIs
  require an explicit operator approval flag. Tests must never describe synthetic
  results as human or production proof.
- The cleanup gate requires pinned rollback resolution, direct/proactive legacy
  compatibility tests, search evaluator `1.0`, naturalness target/ordering gates,
  selector static scans, compile/shell/diff/task validation, and the full suite.
- `prompt_rollout_canary.py` and `scripts/prompt-rollout.py` are offline by
  default. Validate, shadow-readiness, stage transition, synthetic distribution,
  release-gate, and rollback-drill commands make zero model/search/OneBot/QQ calls.
- Stage 0 live evidence may record only fixed aggregate state and naturally
  occurring counters. Healthy shadow observations are a smoke check, not a
  meaningful sample, release pass, human judgment, or authorization for Stage 1.

## Code review checklist

- [ ] Does core behavior work without private runtime data?
- [ ] Are canonical owners tested instead of forwarding/deleted APIs?
- [ ] Are security/fault/deadline/cache/circuit matrices still covered?
- [ ] Are qualified evidence and natural direct/proactive semantics preserved?
- [ ] Are all passive outputs content- and identifier-safe?
- [ ] Do full/evaluator/compile/static/service/rollback gates pass at the correct
      committed-artifact boundary?
