# Phase 9: Administrator Controls and Synthetic Preview

## Objective

Make every learned group-chat behavior understandable, reversible, and safely
operable by an authorized administrator without exposing stored conversations,
generated replies, identifiers, prompts, evidence, private paths, or credentials.

Phase 9 is an operations layer over the Phase 4–8 contracts. It must not create a
second style store, a second prompt compiler, a raw-content audit trail, or an
administrator-only path that can override hard invariants.

## Topology and ownership

```text
authorized local/token admin request
    |
    +--> strict request contract + group scope
    |        |
    |        +--> read summary/export/migration state
    |        +--> mutate mode/feature/user profile/persona
    |        +--> synthetic preview (no send/model/network/learning)
    |
    v
style-learning service / persona service
    |
    +--> one per-group SQLite repository transaction
    +--> private atomic persona file operation
    +--> bounded content-safe audit event
    +--> exact cache invalidation
    |
    v
content-safe admin response + aggregate metrics
```

Canonical ownership:

- pure immutable admin contracts, validation, export, preview result, and audit
  enums live in a focused admin/style-learning module;
- group/user/feedback controls continue to use the existing style-learning
  service and one per-group SQLite repository;
- stable persona editing uses the existing group persona path helpers and remains
  separate from learned-style operations;
- `runtime.py` only owns authorization, route wiring, opaque key derivation,
  bounded async handoff, cache invalidation, and response assembly;
- `admin_view.py` renders only returned safe contracts and never reads storage.

## Operational contracts

### 1. Safe per-group summary

The authenticated summary exposes only:

- schema version and migration state enum;
- global-effective and per-group group/user/feedback modes;
- aggregate feature counts by target/status/category;
- allowlisted abstract feature names and enum values needed to understand an
  applied behavior;
- confidence and freshness bands, never raw floating confidence or exact time;
- pinned/disabled/qualified booleans;
- aggregation-success boolean and a coarse age/freshness bucket;
- user-profile count and aggregate status counts, never a user key or nickname;
- content-safe audit counts and recent fixed action/result enums.

The summary never returns raw samples, messages, replies, prompts, style-learning
tokens, approved address/discourse tokens, nickname values, user/group IDs inside
payload data, HMAC keys, URLs, evidence, provider/model data, SQLite/file paths,
credentials, exact timestamps, exception text, SQL, or generated cards from real
stored conversations.

### 2. Reversible controls

Support the following group-scoped, allowlisted operations:

- set group-learning, user-learning, and feedback-learning mode;
- pin an existing abstract group feature/value;
- weaken an existing automatic group feature/value by a bounded step;
- disable an exact group feature/value;
- reinforce or disable an exact eligible user preference using a transient
  administrator-provided user identifier that is immediately converted to the
  existing group-scoped HMAC key and is never returned, logged, or stored raw;
- reset group automatic learning, one user profile, feedback aggregates, session
  rhythm, or all learned state through distinct explicit scopes;
- export non-content configuration;
- create and restore a bounded non-content configuration snapshot;
- inspect migration state and explicitly retry a safe migration/repair operation.

Precedence remains:

```text
hard invariant/current request
  > administrator disable
  > administrator pin/explicit configured preference
  > qualified learned group/user preference
  > neutral default
```

Pin cannot resurrect a disabled feature. Weaken cannot create a feature. Reset is
scope-exact and cannot silently delete stable persona or another group's state.
Mode changes and feature mutations are transactional, idempotent where applicable,
and invalidate only the affected group/user caches after durable success.

### 3. Non-content export and restore

The versioned export contains only allowlisted configuration:

- export schema version;
- group/user/feedback modes;
- abstract group feature names/values with pinned/disabled/weight-band state;
- eligible user preference names/values addressed by an export-local opaque slot,
  not by a runtime HMAC key or raw user identifier;
- resettable control flags and persona metadata booleans/size band;
- no observations, samples, counters that reveal activity, tokens, nicknames,
  timestamps, audit history, database metadata, or paths.

Restore accepts only an exact typed export produced by the canonical exporter,
rejects unknown/duplicate fields, hostile containers, symlinks, oversized input,
cross-group material, unsupported versions, and values outside the allowlists.
Restore is transactional and preserves a private bounded pre-restore snapshot.

### 4. Stable persona separation

Stable persona operations are separate routes/contracts from learned style:

- report only configured/default state and a bounded size band;
- replace group persona from explicit administrator text after size, control-token,
  secret/identifier/URL, boundary-injection, and unsafe-path validation;
- reset only the group persona override to the tracked base/default behavior;
- write atomically with private permissions and reject symlink/hardlink/unsafe
  parent/path conditions;
- never learn from persona text or copy it into SQLite, audit details, metrics,
  exports, errors, or preview diagnostics.

Persona text remains below current facts/task and hard invariants. Editing persona
cannot change search factuality, privacy, output limits, or transport behavior.

### 5. Synthetic preview

Add an offline preview for explicit administrator-provided synthetic text. It:

- requires normal admin authorization and an explicit group scope;
- accepts bounded synthetic current text plus optional typed synthetic quote/
  mention/search/session flags and an optional transient user identifier;
- reuses canonical conversation-state, style resolver, precedence, and prompt
  compiler contracts instead of reimplementing them;
- returns fixed `ReplyBrief` fields (with topic content hidden), the resolved
  abstract style card, selected feature categories, compiler/profile metadata,
  and truncation/precedence booleans;
- never returns a full prompt, persona text, stored history, stored tokens,
  evidence, user profile details, or generated model reply;
- never invokes a model, search provider, page fetch, OneBot, QQ send, OCR, or
  external network;
- never observes/learns the synthetic text, mutates session rhythm, creates a
  pending feedback record, updates feedback, writes context, or changes caches;
- never logs or persists the synthetic input or derived topic.

Disabled/legacy modes must preview the exact corresponding rollback composition.
Preview must be deterministic for the same explicit inputs and repository state.

### 6. Content-safe audit and observability

Every successful or rejected mutation writes one bounded group-local audit event
containing only:

- monotonically increasing sequence;
- fixed action, target category, result, and authorization-source enums;
- fixed booleans and bounded count deltas;
- a coarse day/age bucket if time is needed.

No operator identity, target user key, feature value, persona/export content,
request body, path, timestamp, exception, or previous/new value is stored. Audit
storage is bounded and pruned transactionally. Read-only summary/preview requests
produce counters only and do not create durable per-request content.

Metrics/logs expose fixed action/result/migration/mode enums, counts, duration
buckets, and booleans only. Ordinary logs never contain request/response bodies or
administrator-provided values.

### 7. Authorization, concurrency, and failure behavior

- Reuse the existing local-or-token administrator authorization boundary; every
  mutation, export/restore, persona operation, preview, and detailed style summary
  must enforce it.
- JSON contracts use exact types, bounded sizes, allowlisted enums, and reject
  unknown fields where the framework permits.
- Runtime/admin concurrent updates serialize per group through the canonical
  service/repository boundary. No runtime SQL is added.
- Mutation/preview work is bounded by task caps and timeouts. Failure returns a
  fixed content-safe error code and never delays group replies or prompt creation.
- A timeout does not release capacity while a real worker is still running.
- Failed storage/persona/export operations leave the prior state readable and do
  not invalidate caches or record a successful audit result.
- Admin UI renders values with DOM text APIs only; no dynamic HTML injection.

## Required tests and gates

### Pure contracts and authorization

- Exact request/response/export/audit contracts, enum matrices, hostile values,
  unknown fields, oversize, copy/deepcopy/pickle/repr/error privacy.
- Local and token authorization for every new read and mutation route; remote
  unauthenticated denial; group isolation; unsupported group/type rejection.

### Repository and service

- Exact transactional SQLite v3-to-v4 migration if durable admin controls/audit
  require a schema change, including meta/PRAGMA consistency, unknown tables,
  idempotence, corruption/path safety, rollback, and concurrent runtime/admin use.
- Pin/weaken/disable precedence, bounded steps, exact target mutation, no feature
  creation by weaken, disable-over-pin, positive feedback cannot override admin
  disable, reset scopes, user reset, feedback reset, session reset, mode durability,
  cache invalidation only after success, and cross-group isolation.
- Bounded audit retention, fixed fields only, rejected/success result semantics,
  and no raw identifiers/values/content in physical schema or rows.
- Export determinism, round-trip restore, pre-restore recovery, version/duplicate/
  mutation/symlink/oversize/cross-group rejection, and zero content leakage.

### Persona and preview

- Persona replace/reset/default precedence, atomic private write, path/symlink/
  hardlink/short-write/corruption safety, injection/secret/identifier/URL rejection,
  and no learned-style mutation.
- Synthetic preview covers answer, banter, comfort, clarify, disagreement,
  continuation, searched/uncertain, proactive silence, explicit current override,
  group/user/session/admin precedence, disabled rollback, and deterministic output.
- Preview proves zero model/search/network/QQ/OneBot/OCR call, zero context/session/
  learning/feedback/pending write, no raw input/topic/history/prompt/reply leakage,
  and no cross-group profile access.

### UI, privacy, and regression

- Admin page operations use safe DOM text rendering and expose no stored content.
- Passive privacy scans cover nested aliases, hostile keys/containers, export,
  preview, audit, errors, logs, metrics, admin state, and physical SQLite schema.
- Existing naturalness, group/user/session/guard/feedback replays remain green.
- Strict search evaluator remains 1.0 in all dimensions with cost budget intact.
- Full suite, Python compile, shell syntax, `git diff --check`, task validation,
  static import/dependency checks, and static privacy scans pass.

## Acceptance gate

Phase 9 is complete only when an authorized administrator can explain the active
behavior by safe category, preview it from synthetic input, change or disable it,
reset/restore it per group, and verify the operation without reading or editing
private files manually. Every action must be reversible and must preserve Phase 8
privacy, naturalness, search, factuality, safety, and non-blocking reply behavior.

## Rollback

- Global and per-group style/user/feedback modes can return to observe/disabled.
- Every learned feature/user/session scope can be reset independently.
- Non-content configuration can be restored from the bounded pre-mutation export.
- Group persona can be reset to tracked defaults independently of learned state.
- Disabling Phase 9 mutation/preview routes leaves Phase 8 runtime prompt behavior
  byte-identical and existing profile databases readable.

## Non-goals

- No raw conversation browser, generated-reply viewer, prompt viewer, evidence
  viewer, or user dossier.
- No LLM judge, sentiment classifier, online preview generation, or live QQ test.
- No Phase 10 rollout assignment, shadow comparison, experiment analysis, legacy
  cleanup, or production enablement.

## Verification status (2026-07-14)

- [x] Immutable admin/export/audit/preview contracts, authorization-before-body
  parsing, duplicate-key/body bounds, fixed safe errors, and passive privacy
  verified.
- [x] SQLite v3-to-v4 exact migration, durable modes, pin/weaken/disable/reset,
  bounded audit, exact snapshot export/restore, cross-group rejection, cache
  invalidation, timeout completion, concurrency, and path/corruption safety
  verified.
- [x] Persona replace/reset rollback and file safety, synthetic preview zero
  model/search/network/QQ/OneBot/OCR/learning/session side effects, compiler
  rollback, safe admin DOM rendering, and cold read without database creation
  verified.
- [x] Phase 9 focused tests passed (`258 passed`); full suite passed
  (`1457 passed`); historical group/user/session replay passed (`57 passed`);
  feedback replay passed 4/4 at 1.0; naturalness guard passed 24/24; strict
  search evaluation passed 64/64 with all 15 dimensions at 1.0 and median/p95
  cost 1/2.
- [x] Python compilation, shell syntax, `git diff --check`, Trellis validation,
  and static DOM/import/log/privacy audits passed.
