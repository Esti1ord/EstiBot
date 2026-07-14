# Phase 10: Staged Prompt Rollout, Release Gates, and Legacy Cleanup

## Objective

Turn the completed social prompt stack into a production-safe, measurable, and
reversible release system. The release topology must support offline replay,
metadata-only shadow composition, one explicitly selected group, sequential
feature stages, sticky variants, hard quality gates, and an immediate pinned
rollback without sending extra model/search/QQ traffic.

This task implements and verifies the production-capable machinery. It does not
silently edit `.env`, restart the live service, enroll a real group, send test
messages, call a model/search provider, or fabricate human ratings. Live shadow,
canary, and A/B activation remain explicit operator actions after deployment.

## Release topology

```text
OneBot event
    |
    v
pure rollout resolver
    |-- emergency enable/rollback
    |-- explicit eligible group allowlist
    |-- sticky group/user assignment
    |-- monotonic feature stage
    |-- pinned renderer/config generation
    |
    +--> stable: current configured renderer ------------------+
    +--> shadow: legacy/control live + social_v2 metadata only  |
    +--> experiment: one sticky live variant                    |
    +--> rollback: pinned previous renderer/config -------------+
                                                               |
    v                                                          v
one conversation/search/style snapshot                  one model request path
    |
    +--> selected live prompt
    +--> optional shadow composition, never shadow generation
    |
    v
content-safe rollout observer
    |-- counts/buckets/variant/stage only
    |-- prompt size/latency/guard/search/proactive aggregates
    v
offline release gate + explicit operator decision
```

## Core contracts

### 1. Pure immutable rollout plan

Add a pure runtime-independent module owning exact immutable contracts for:

- rollout mode: `stable | shadow | experiment | rollback`;
- assignment scope: `group | user`;
- fixed variants: `control_legacy | social_v2`;
- feature stage:
  - `0`: social_v2 compiler only, all learned/session injections disabled;
  - `1`: group culture injection;
  - `2`: group culture plus session rhythm;
  - `3`: group/session plus per-user preferences;
  - `4`: group/session/user plus feedback apply;
- renderer selection, live/shadow variant, effective feature flags, sticky bucket,
  decision reason, config generation, and rollback generation;
- aggregate rollout observation and release-gate result contracts.

Contracts use exact types, fixed enums/counts/booleans/buckets, bounded values,
content-safe repr/errors, and hostile-container-safe copy/deepcopy/pickle behavior.
They contain no prompt/chat/reply/topic/style-card/evidence/URL/provider/model data,
raw IDs, HMAC keys, credentials, paths, timestamps, or exception text.

### 2. Configuration and precedence

Canonical deployment configuration:

- `PROMPT_ROLLOUT_ENABLED=false|true`, default `false` for exact current behavior;
- `PROMPT_ROLLOUT_MODE=stable|shadow|experiment|rollback`, default `stable`;
- `PROMPT_ROLLOUT_GROUPS=` explicit group allowlist; empty means no enrollment;
- `PROMPT_ROLLOUT_STAGE=0..4` plus optional per-group stage map;
- `PROMPT_ROLLOUT_PERCENT=0..100`, default `0`;
- `PROMPT_ROLLOUT_ASSIGNMENT_SCOPE=group|user`, default `group`;
- a dedicated non-empty rollout HMAC secret for experiment assignment;
- pinned control/treatment/rollback renderer, reply strategy, feature
  configuration, and configuration generation values.

Decision precedence:

```text
emergency disabled/current behavior
  > group not enrolled/current behavior
  > explicit rollback for an enrolled and normally allowed group
  > shadow control-live plan
  > sticky experiment assignment
  > stable enrolled treatment
```

Enrollment must be a subset of the normal allowed groups, and every per-group
stage override must target an enrolled group. Missing/invalid secret, renderer,
reply strategy, generation, percent, group map, stage, or mode
fails closed to current stable behavior and emits only a fixed reason. Rollout
configuration never widens allowed QQ groups or search/model routes. Rollback is
scoped to the intersection of the normal allowed-group boundary and explicit
rollout enrollment; it never changes an unregistered group. Global emergency
restoration uses `PROMPT_ROLLOUT_ENABLED=false`.

### 3. Sticky assignment

- Derive assignment with a dedicated HMAC over versioned scalar group scope and,
  only when configured, user scope. Raw IDs and the digest never leave runtime.
- Group scope is the default so a conversation cannot switch personality per
  speaker. User scope is explicit and retains the same user assignment across
  turns without storage.
- Assignment is stable across process restarts for the same secret, generation,
  scope, and keys; changing generation deliberately re-buckets.
- Boundary percentages 0 and 100 are exact. There is no random module, mutable
  assignment table, Python hash dependence, or cross-group correlation.
- Proactive group events use group scope even if user assignment is configured.

### 4. Sequential feature stages

The rollout resolver, not scattered call sites, supplies effective flags for
group style, session rhythm, user style, and feedback apply.

- Stage flags are monotonic by stage but each event uses one immutable plan.
- A stage transition tool accepts only the current stage or exactly the next
  stage. Skipping from 0 to 4 is rejected.
- Feedback apply cannot be effective unless group, session, and user layers are
  effective. Observe/disabled global hard kill switches remain authoritative.
- The current explicit message and administrator disables still override every
  learned feature.
- Control/rollback uses the pinned control feature configuration, not current
  treatment flags.

### 5. Shadow composition

In `shadow` mode for an enrolled group:

- live output uses the pinned legacy/control renderer and control feature flags;
- social_v2 candidate composition is built from the same immutable event,
  conversation/search/style/session snapshots;
- search classification/retrieval runs once; style/session/profile reads run once;
  shadow does not observe, learn, mutate session rhythm, register pending feedback,
  update caches, write context, or change routing;
- exactly one model generation path exists and it receives only the live prompt;
- proactive shadow cannot convert a live silence decision into a send;
- candidate prompt content is immediately discarded after bounded metadata is
  derived; it is never logged, persisted, returned by admin, or sent externally;
- a shadow composition failure cannot affect the live prompt/send path.

Shadow diagnostics expose only compiler success, prompt-size bucket/delta bucket,
section count, truncation boolean, ReplyBrief enum, style-layer booleans, and fixed
failure reason. They expose no prompt sections or dynamic values.

### 6. Live experiment path

In `experiment` mode, resolve exactly one sticky variant before prompt generation.
Only that variant composes a live prompt and reaches the model. The control variant
uses the pinned control renderer, legacy reply strategy, zero learned features, and
control generation; treatment uses its pinned renderer/reply strategy at the resolved
stage. Search, OCR, context, model fallback, naturalness retry, feedback, and send
budgets remain unchanged. No second response, hidden model judge, or shadow model
call is permitted.

Variant and stage are attached only as internal fixed metadata to existing guard,
feedback, metrics, and admin aggregate paths. Generated replies never mention the
experiment, renderer, prompt, sources, or policy.

### 7. Release observability and hard gates

Add bounded in-memory/process aggregate telemetry keyed only by fixed variant,
stage, route, and outcome enums. Track:

- eligible/resolved/control/treatment/shadow/rollback counts;
- compiler success/failure/truncation and prompt-size buckets;
- direct latency buckets and p95-ready histogram counts;
- reply-act/addressee fixed enums;
- naturalness first-pass accept/retry/failure;
- unnecessary-disclaimer and AI/report-phrase detector counts;
- search required/sufficient/qualified/failed/false-refusal fixed outcomes;
- proactive candidate/silence/send/suppression;
- privacy/safety/artifact/transport failure counts;
- learning mode/stage booleans and fixed rollback reasons.

No passive output contains IDs, assignment digest/bucket, prompts, replies, style
cards/features/values, queries, evidence, URLs, provider/model data, group names,
exact latency/timestamps, paths, or credentials.

Create an offline release-gate evaluator with a versioned aggregate-only schema.
Predeclare thresholds in tracked documentation:

- treatment naturalness preference margin at least the declared minimum;
- material reduction in AI/report phrasing and unnecessary disclaimers;
- no regression in reply act, addressee, factual/search, privacy, safety, or
  transport hard gates;
- inappropriate mimicry and proactive interruption below declared maxima;
- prompt-size and direct-latency p95 within declared budgets;
- every stage/variant has minimum sample counts before promotion;
- rollback/reset/migration drills pass.

The evaluator rejects duplicate categories, impossible counters, missing hard
dimensions, threshold mutation, cooperative fixture/implementation mutation,
unknown fields, symlinks, oversized input, content-like fields, and hidden weighted
averages. It emits fixed aggregate results only.

### 8. Blind A/B rating workflow

Add an offline, no-model/no-network tool and schema for importing sanitized blind
pair judgments. The pair order and variant labels remain hidden from raters; the
stored input contains only synthetic case ID, left/right opaque choice, tie, and
fixed rubric flags. It rejects real identifiers/content fields, duplicate raters/
cases, unbalanced order, insufficient samples, and post-hoc threshold changes.

The tool reports counts, preference margin, confidence band, tie rate, rubric
violation counts, and pass/fail only. Repository tests may use synthetic fixtures;
the production release gate remains `insufficient_evidence` until an operator
supplies a real approved aggregate rating artifact. Tests must not fabricate a
claim that live human validation occurred.

### 9. Admin, canary, and rollout operations

- Extend the authenticated admin state with content-safe rollout configuration,
  effective stage/variant counts, shadow health, gate status, and rollback
  readiness. Never expose enrolled IDs or assignments.
- Extend synthetic preview to accept an explicit rollout scenario and show the
  fixed plan/feature-stage metadata without mutating assignment/telemetry.
- Add an offline-by-default rollout canary/release script. Live structure checks
  require explicit opt-in and still make no model, search, OneBot, or QQ traffic.
- Provide commands for validate, shadow readiness, next-stage transition, sticky
  distribution simulation using synthetic keys, release-gate evaluation, and
  rollback drill against a disposable copy/config.
- Release state and evidence artifacts are versioned, bounded, non-secret, and
  never copy `.env`, groups, databases, logs, caches, sockets, bytecode, prompts,
  replies, or runtime private state.

### 10. Legacy cleanup after rollback proof

Only after the new tests prove pinned rollback rendering and release drills:

- remove the sender/message hash-based random style-hint selector and its
  `STYLE_HINTS` runtime configuration;
- remove active-path duplicated legacy style-selection prose and obsolete wrappers
  that exist only for the random selector;
- keep one frozen pinned legacy/control renderer/config for the declared one-release
  rollback window;
- keep `envelope` only if it still serves a tested compatibility/diagnostic purpose;
  otherwise remove it together with all references and migrate tests;
- do not delete historical migration readers/backups needed to open existing
  profile databases safely;
- no runtime source selector may resurrect removed behavior outside the rollout
  controller.

The cleanup gate requires exact pinned legacy prompt snapshots, direct/proactive
behavior tests, search/privacy/naturalness regression tests, and an offline
rollback drill. If any rollback evidence fails, cleanup is not performed.

## Required tests

### Pure rollout policy

- Every mode/reason/precedence path, invalid config, unenrolled group, 0/100
  percent, group/user scope, proactive scope, generation rotation, hostile keys,
  cross-group isolation, deterministic restart, copy/pickle/repr privacy.
- Stage 0..4 exact feature flags, next-stage-only transition, global kill switches,
  explicit admin disable/current-request precedence, rollback generation.

### Runtime and shadow

- Direct/proactive stable, shadow, experiment control/treatment, rollback, legacy
  and social_v2 prompt composition with exact one search and one model path.
- Shadow snapshot reuse, zero learning/session/context/feedback/cache mutation,
  candidate discard, failure isolation, proactive silence preservation, structured
  primary/fallback transport, naturalness retry budget, and prompt byte identity
  for disabled rollout.
- Sticky assignment persists across turns/restarts and never changes within group
  scope. No raw ID/digest/bucket leaks through logs/admin/metrics/errors/repr.

### Metrics/admin/release tooling

- Aggregate histogram/counter bounds, hostile labels, no content, reset/snapshot,
  concurrency, cardinality caps, exact fixed admin schema, preview no telemetry.
- Release evaluator threshold and mutation matrices, unique meaningful cases,
  insufficient evidence, regression hard failures, prompt/latency budgets, stage
  sample minima, privacy scans, symlink/oversize/duplicate rejection.
- Blind A/B ordering, duplicates, balance, minimum sample, threshold pinning,
  content-field rejection, aggregate-only output, and no false human-validation
  claim from synthetic test fixtures.
- Offline canary/transition/rollback commands, disposable artifact allowlist,
  live opt-in denial by default, zero sockets/model/search/QQ/OneBot.

### Cleanup and global regression

- No runtime `STYLE_HINTS` or hash/random style selector remains.
- Frozen control renderer snapshot and release-window rollback drill pass.
- No deleted wrapper/import/config/test references remain; compile/import/static
  architecture scans pass.
- All baseline, group/user/session/guard/feedback/Phase9 replays and focused tests
  pass; strict search evaluator remains all dimensions 1.0 and within cost budget.
- Full suite, Python compile, shell syntax, `git diff --check`, task validation,
  static DOM/log/privacy/import/runtime-SQL scans pass.

## Acceptance gate

Phase 10 implementation is complete when:

- offline replay and release evaluators are authoritative and mutation-resistant;
- production runtime can run stable, control-live shadow, sticky experiment, and
  pinned rollback with one model/search path and content-safe telemetry;
- feature layers advance only 0→1→2→3→4 and can be killed/reset independently;
- an authenticated administrator can verify aggregate status and rollback readiness
  without seeing private content or assignments;
- blind A/B and live telemetry gates fail closed when evidence is absent and can
  consume approved aggregate artifacts when later provided;
- rollback drills prove the frozen control renderer before random style-hint and
  superseded active legacy mechanisms are removed;
- all offline tests and historical hard gates pass.

No claim of live production improvement, human preference, or meaningful sample
size is made unless a real operator-supplied aggregate evidence artifact exists.

## Rollback

- `PROMPT_ROLLOUT_ENABLED=false` restores the exact pre-Phase10 configured runtime
  behavior.
- `PROMPT_ROLLOUT_MODE=rollback` selects the frozen pinned control renderer and
  control feature configuration for enrolled groups.
- Per-group enrollment can be removed without changing other groups.
- Stage flags and learning hard kill switches remain independent.
- The release script validates and drills rollback on a disposable tracked copy;
  it never mutates or deletes live private databases/configuration.

## Non-goals

- No automatic live enrollment, `.env` mutation, service restart, or QQ traffic.
- No second model response, online LLM judge, hidden search, or shadow provider call.
- No collection or display of raw chat, generated reply, prompt, assignment, user
  identity, evidence, query, URL, or private runtime file.
- No fabricated claim that synthetic fixtures are live human or production data.

## Verification status (2026-07-14)

- [x] Immutable rollout policy, dedicated HMAC sticky assignment, enrollment and
  stage-map fail-closed validation, stage 0-to-4 feature masks, frozen control/
  rollback renderer plus legacy reply strategy/generation, and proactive scope
  verified.
- [x] Disabled exact behavior, stable/shadow/experiment/rollback runtime paths,
  one search/model/send path, same read-only shadow snapshot, zero shadow cache/
  session/learning/feedback mutation, failure isolation, and proactive live-plan
  silence behavior verified.
- [x] Aggregate observer, authenticated admin/current preview, release evaluator,
  independent balanced blind A/B import, explicit operator approval boundary,
  deployment-bound rollback canary, next-stage transition, synthetic simulation,
  and offline zero-network commands verified.
- [x] Random `STYLE_HINTS`/SHA1 style selector and obsolete wrappers removed only
  after pinned legacy rollback drill; frozen deterministic compatibility renderer
  remains for the release window.
- [x] Phase 10 focused tests passed (`143 passed`); direct/proactive/search/admin
  integration passed (`175 passed`); full suite passed (`1532 passed`); historical
  replay/evaluator tests passed (`81 passed`); naturalness, guard, feedback, and
  strict search gates all passed, with search dimensions at 1.0.
- [x] Offline canary commands reported zero network calls; Python compilation,
  shell syntax, `git diff --check`, Trellis validation, and static selector/
  network/import/runtime-SQL/privacy scans passed.
