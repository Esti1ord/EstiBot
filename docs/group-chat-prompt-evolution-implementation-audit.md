# Group-chat Prompt Evolution: Implementation and Acceptance Audit

## Audit result

**Implementation status:** complete and verified for Phases 0–10.

**Operational acceptance status:** Stage 0 deployment is active and healthy;
Stage 1–4, live treatment, blind human preference, and release acceptance remain
pending meaningful aggregate evidence and separate authorization.

This distinction follows the authoritative plan. All code, offline evaluation,
privacy, rollback, and release machinery is complete. The authorized production
change keeps pinned legacy control live and composes social_v2 metadata-only at
Stage 0. It is not evidence that treatment is better.

Audit date: 2026-07-15.

## Current authoritative verification

| Evidence | Result |
|---|---|
| Full suite with Stage 0 test isolation | `1539 passed in 43.57s` |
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
| Stage 0 service state | active and healthy; rollout enabled/valid, shadow, stage 0, one enrolled allowed group, rollback ready |
| Final review-time natural aggregate | 23 shadow successes, 0 shadow failures; 22 direct accepts, 1 retry, 0 direct failures |
| Final review-time hard outcomes | 0 false-refusal/privacy/safety/artifact/transport failures |
| Final review-time prompt delta | 22 `much_smaller`, 1 `smaller` |
| Live release gate | `insufficient_evidence` |

Repository verification invoked no model, search provider, OneBot, QQ, or
external network. The Stage 0 operational check read only service health and the
authenticated content-safe aggregate admin schema. No private configuration,
database, chat, generated reply, prompt, query, evidence, URL, identifier, HMAC,
assignment or candidate content is recorded here. No synthetic traffic was sent.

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
  search/naturalness regressions remain covered by the current full suite.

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

Status: **implementation and Stage 0 deployment smoke proven; advancement pending**.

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
| AI/report phrasing and unnecessary disclaimers fall materially | Offline good arm is 1.0 and guard/release counters exist. Stage 0 has no live treatment and only 23 shadow observations. | Pending meaningful sample |
| Reply act, addressee, factuality, privacy, search, safety do not regress | Offline full suite, baseline/guard/feedback/search evaluators all pass; release gate treats these as hard failures. | Proven offline; pending production sample |
| Mimicry and proactive interruption remain below thresholds | Replay and runtime counters/gates exist; the Stage 0 smoke sample has no meaningful proactive coverage. | Pending meaningful sample |
| Prompt size and p95 direct latency remain within budget | All 23 candidate deltas were smaller than control, but no treatment p95 or meaningful latency artifact exists. | Pending meaningful sample |
| Learning can be disabled, reset, migrated, and rolled back per group | Phase 4–10 modes, reset/migrations, snapshots, admin controls, stage kills, and rollback drill pass. | Proven |

## Required operational evidence still missing

Stage 0 deployment and initial aggregate smoke observation are complete. The
following later actions require separate review and explicit authorization:

1. Continue Stage 0 until shadow/search/privacy/proactive hard gates have a
   meaningful aggregate sample, not merely the current smoke observations.
2. Review prompt-size and direct-latency histograms before considering Stage 1.
3. Advance through stages 1, 2, 3, and 4 in separate approved transitions; never
   skip a stage and never infer approval from a successful Stage 0 smoke.
4. If authorized later, run one sticky control/treatment experiment and import a
   real approved aggregate telemetry artifact.
5. Collect balanced blind human judgments using the tracked rubric/tool and pass
   the predeclared margin with all hard gates intact.
6. Verify mimicry, proactive interruption, factual/search, privacy, safety and
   transport thresholds before declaring production acceptance.

Until those steps are authorized and evidenced, the correct release-gate status is
`insufficient_evidence`, not success.

## Stage 0 deployment record (aggregate-only, 2026-07-15)

- The user systemd service is active and healthy on the completed Phase 10 code.
- Rollout admin state reports enabled and valid, `shadow`, Stage 0, enrollment
  count 1, rollback ready, and zero effective group/session/user/feedback layers.
- The live renderer is pinned legacy control. social_v2 is compiled locally for
  metadata only; there is still one search, model and send path.
- A side-effect-free synthetic current-plan preview selects the live legacy
  control and does not update observer or learning state.
- The final review snapshot contains 23 naturally occurring direct shadow successes
  and no shadow failure. Live control recorded 22 accepts, one retry, and no
  direct failure or hard false-refusal/privacy/safety/artifact/transport outcome.
- Candidate prompt delta was 22 `much_smaller` and one `smaller`.
- Release status remains `insufficient_evidence`; no Stage 1–4 flag is active.

No group identifier, private configuration, candidate content, dynamic message,
assignment or secret is part of this record.

## Rollback readiness

- `PROMPT_ROLLOUT_ENABLED=false` preserves the exact current configured behavior.
- Enrolled rollback pins legacy renderer, legacy reply strategy, zero learned
  features, and the declared generation; unenrolled groups are unaffected.
- Group/user/feedback/session layers retain independent hard kill switches.
- Phase 9 snapshot restore and persona reset remain independent.
- Offline rollback drill passed with `network_calls=0`.

Status: **proven and active for Stage 0; later-stage rollback drills remain
mandatory before each separately authorized promotion**.
