# Group-chat Prompt Evolution: Implementation and Acceptance Audit

## Audit result

**Implementation status:** complete and verified for Phases 0–10.

**Operational acceptance status:** pending explicit authorization and real-group
evidence. The repository deliberately does not claim that synthetic fixtures are
live production traffic or blind human judgments.

This distinction follows the authoritative plan. All code, offline evaluation,
privacy, rollback, and release machinery is complete. The remaining acceptance
items require changing the running service and collecting real group/human
aggregate evidence, which was not authorized during implementation.

Audit date: 2026-07-14.

## Current authoritative verification

| Evidence | Result |
|---|---|
| Full suite on committed Phase 10 code | `1532 passed in 45.48s` |
| Chat naturalness baseline | 13 categories; `good=1.0 > base=0.6923 > bad=0.4615`; ordering passed |
| Naturalness guard replay | 24/24; normal acceptance `1.0`; failure detection `1.0`; neutral repair `0` |
| Feedback recovery replay | 4/4; score `1.0` |
| Strict search evaluator | 64/64; all 15 dimensions `1.0`; median/p95 cost `1/2` |
| Rollout offline validate/shadow/rollback/stage/simulate | passed; `network_calls=0` |
| Synthetic release evidence | correctly failed closed as `insufficient_evidence` |
| Python compilation, shell syntax, diff validation | passed |
| Static rollout network imports | none |
| Runtime SQL in `runtime.py` | none |
| Runtime/test random style selector | no `STYLE_HINTS` or `style_hint_for`; no SHA1/random selector in prompt runtime |
| Dynamic admin HTML sinks | no `innerHTML`, `insertAdjacentHTML`, or `document.write` |
| Tracked worktree before this audit document | clean; only three unrelated user-owned untracked research documents remained |

No final verification invoked a model, search provider, OneBot, QQ, or external
network. No `.env`, private group database, real chat, generated reply, prompt,
query, evidence, URL, or identifier was read for this audit.

## Core design-contract audit

| Contract | Implementation evidence | Status |
|---|---|---|
| Freedom envelope | Typed invariant/task/style/output separation; mechanical output cleanup remains deterministic outside social prose | Proven |
| Four adaptation lifetimes | Tracked base persona; per-group SQLite culture; bounded group-scoped user profiles; ephemeral in-memory session rhythm | Proven |
| Reply-act first | Pure deterministic conversation state and typed `ReplyBrief` shared by direct/proactive | Proven |
| Style profile, not copied slang | Aggregate allowlisted features, confidence/diversity/decay, approved-token controls, abstract cards only | Proven |
| Trust boundaries | Typed prompt envelope; untrusted chat/search/media neutralization; admin below invariants; passive output content-safe | Proven |
| Hermes independence | Runtime prompt, search, style, feedback, admin, rollout, and release behavior is owned by qq-hermes modules | Proven |

## Phase-by-phase audit

### Phase 0 — Behavioral baseline

- Implementation commit: `343cdbe`.
- Authoritative artifacts: `chat_naturalness_eval.py`, sanitized 13-category
  fixture, blind human rubric, deterministic aggregate-only CLI.
- Current evidence proves required behavior/metric coverage and honest
  `good > base > bad` ordering with `good=1.0`.
- Production prompt behavior was unchanged by this phase.

Status: **proven**.

### Phase 1 — Typed prompt envelope

- Implementation commit: `321e600`.
- Immutable provider-neutral envelope, precedence, system/user role transport,
  compatibility rendering, untrusted-boundary neutralization, truncation and
  metadata-only diagnostics are covered by the current full suite.
- Legacy compatibility remains available through the frozen rollout control path.

Status: **proven**.

### Phase 2 — Conversation state and ReplyBrief

- Implementation commit: `9111ba6`.
- Pure deterministic state/brief ownership, direct/proactive sharing, typed
  addressee/act/risk/fact/continuity decisions, proactive pre-model silence, and
  no classifier model call are covered by focused and full-suite tests.
- The old hash-selected style behavior was kept only as rollback during the
  migration and was removed in Phase 10 after rollback-drill coverage.

Status: **proven**.

### Phase 3 — Compact social compiler

- Implementation commit: `22b2496`.
- `social_v2` is the default compact compiler; stable identity is tracked in
  `base_persona.md`; casual/search/uncertain/high-risk branches are relevant-only;
  direct/proactive share compiler helpers and one trusted silence contract.
- Prompt size, duplicate-policy, branch exclusion, injection, fallback, and
  search/naturalness regressions remain covered by the 1532-test suite.

Status: **proven**.

### Phase 4 — Group culture profiles

- Implementation commit: `3b84315`.
- One private SQLite repository per group, aggregate-only feature extraction,
  HMAC speaker isolation, confidence/diversity/decay, approved tokens, v1 migration,
  observe/inject/disabled behavior, bounded tasks, and abstract cards are present.
- Raw samples are not part of the normal database/prompt/admin contract.

Status: **proven**.

### Phase 5 — Per-user interaction profiles

- Implementation commit: `986f44e`.
- Only the six declared bounded preferences are represented; direct eligibility,
  current-request precedence, nickname filtering, HMAC group isolation, expiry,
  caps, reset, observe/inject/disabled, and proactive exclusion are tested.
- New/infrequent users remain on the group/neutral path.

Status: **proven**.

### Phase 6 — Session rhythm

- Implementation commit: `7d76480`.
- Bounded in-memory group tracker, monotonic-clock/TTL/topic-switch behavior,
  serious clamps, rapid/quiet rhythm, shared direct/proactive resolution, no
  persistence, and exact disabled rollback are tested.

Status: **proven**.

### Phase 7 — Naturalness guard

- Implementation commit: `950555b`.
- Deterministic report/meta/list/disclaimer/repetition/style checks accept good
  first-pass text, limit direct provider attempts to two total, target one repair,
  suppress proactive failures, preserve search trace/caps, and expose safe counters.
- Current guard replay is 24/24 with zero neutral repair.

Status: **proven**.

### Phase 8 — Bounded feedback learning

- Implementation commit: `6a1eae7`.
- High-confidence tied feedback, weak ambiguous signals, pending TTL/caps,
  third-party isolation, echo prevention, repeated-repair threshold, SQLite v3,
  observe/apply/disabled, bounded real workers, safe metrics/admin, and recovery
  replay were independently reviewed.
- Current recovery replay remains 4/4 at 1.0.

Status: **proven**.

### Phase 9 — Administrator controls

- Implementation commit: `e27723a`.
- Auth-before-body parsing; exact summary/mode/feature/user/reset/export/restore/
  migration routes; SQLite v4; bounded audit; persona atomic replace/reset; safe
  DOM UI; precise cache invalidation; and zero-side-effect synthetic preview were
  independently reviewed.
- Every learned category can be disabled/reset/restored without manually editing
  private files, while raw stored conversations remain unavailable.

Status: **proven**.

### Phase 10 — Staged rollout and cleanup

- Implementation commit: `59de3f8`.
- Pure enrollment/stage/sticky policy; fail-closed configuration; stable,
  metadata-only shadow, one-live-variant experiment, and pinned rollback paths;
  stage `0→1→2→3→4`; aggregate observer; admin preview; release/AB gates;
  offline canary; and rollback drill are implemented.
- Shadow reuses read-only snapshots and does not add search/model/send calls or
  mutate session/style/feedback/cache state.
- Random `STYLE_HINTS`/SHA1 selector and its wrappers are removed; a frozen
  deterministic legacy renderer/reply strategy/generation remains for the release
  window.
- Synthetic release evidence correctly remains `insufficient_evidence`, even with
  an approval flag; real evidence requires an explicit operator boundary.

Status: **implementation proven; live rollout evidence pending**.

## Prompt shape, preserved decisions, and ownership

- The model-facing social prompt now follows the plan's compact shape: concise
  system identity/invariants, one ReplyBrief instruction, bounded untrusted turn
  data/evidence, a compact resolved style card, and a sendable output contract.
- Natural language is not equated with missing punctuation, forced slang, insults,
  or invented human life. Technical/help/comfort acts retain appropriate detail.
- No LLM is used to classify every message or judge naturalness/feedback.
- Automatically collected raw messages are not injected as few-shot examples.
- Learned style cannot alter search evidence admission or factual confidence.
- Engagement alone cannot qualify a feature.
- Profiles remain group-isolated; proactive silence remains authoritative.
- Ownership matches the plan: prompt IR/compiler, conversation state,
  `style_learning`, repository migrations, guard/output checks, thin runtime
  composition, safe admin DTOs, and offline evaluators have focused modules.

Status: **proven**.

## Final-acceptance audit

| Original final acceptance item | Current evidence | Verdict |
|---|---|---|
| Naturalness wins blind A/B by predeclared margin | Tool, schema, balance/independence validation, thresholds, and explicit operator approval boundary exist. No real approved human artifact was supplied. | Pending live/human evidence |
| AI/report phrasing and unnecessary disclaimers fall materially | Offline good arm is 1.0 and guard/release counters exist. No meaningful real treatment/control sample has been collected. | Pending live sample |
| Reply act, addressee, factuality, privacy, search, safety do not regress | Offline full suite, baseline/guard/feedback/search evaluators all pass; release gate treats these as hard failures. | Proven offline; pending production sample |
| Mimicry and proactive interruption remain below thresholds | Replay and runtime counters/gates exist; no real meaningful rollout sample exists. | Pending live sample |
| Prompt size and p95 direct latency remain within budget | Prompt-size tests and latency histogram/release thresholds exist; no real deployed treatment p95 artifact exists. | Pending live sample |
| Learning can be disabled, reset, migrated, and rolled back per group | Phase 4–10 modes, reset/migrations, snapshots, admin controls, stage kills, and rollback drill pass. | Proven |

## Required operational evidence still missing

The following actions would change the live service or real-group behavior and
therefore require explicit operator authorization:

1. Deploy/restart the committed code without enrolling a group and verify service
   health and exact disabled behavior.
2. Enroll one explicitly named allowed group in `shadow` with stage 0, keeping
   legacy control live, and collect only aggregate content-safe diagnostics.
3. Review shadow/search/privacy/proactive hard gates over a meaningful sample.
4. Move the group through stages 0, 1, 2, 3, and 4 in separate approved release
   transitions; never skip a stage.
5. If authorized, run a sticky control/treatment experiment and import a real
   approved aggregate telemetry artifact.
6. Collect balanced blind human judgments using the tracked rubric/tool and pass
   the predeclared margin with all hard gates intact.
7. Verify real prompt-size and direct-latency p95 budgets, mimicry, and proactive
   interruption thresholds before declaring production acceptance.

Until those steps are authorized and evidenced, the correct release-gate status is
`insufficient_evidence`, not success.

## Deployment preflight (read-only, 2026-07-14)

- The tracked checkout is at commit `d1819f4`; tracked and staged diffs are clean.
- The active `qq-hermes-bridge.service` is healthy, but its process started on
  2026-07-13 before the Phase 8–10 commits and therefore has not loaded the new
  rollout/admin implementation.
- The service is managed by the user systemd unit
  `qq-hermes-bridge.service`, with `WorkingDirectory=/home/roxy/qq-hermes` and
  `ExecStart=/home/roxy/qq-hermes/start-bridge.sh`.
- The current process health endpoint returns success. Its admin state lacks the
  new rollout section, which independently confirms that deployment/restart has
  not occurred.
- Repository-only synthetic deployment configuration passed offline validate,
  shadow-readiness, rollback-drill, next-stage, and sticky-distribution commands
  with zero network calls. No live configuration file was read or changed.

The first authorized operational step is therefore a service restart with rollout
left disabled and no enrolled group, followed by health/admin/disabled-identity
checks. Enrollment and shadow activation are separate later approvals.

## Rollback readiness

- `PROMPT_ROLLOUT_ENABLED=false` preserves the exact current configured behavior.
- Enrolled rollback pins legacy renderer, legacy reply strategy, zero learned
  features, and the declared generation; unenrolled groups are unaffected.
- Group/user/feedback/session layers retain independent hard kill switches.
- Phase 9 snapshot restore and persona reset remain independent.
- Offline rollback drill passed with `network_calls=0`.

Status: **proven and ready for an authorized deployment drill**.
