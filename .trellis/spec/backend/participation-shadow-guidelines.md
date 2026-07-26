# Participation, Social-Action, Role-Action, and Language Shadow Guidelines

## Scenario: Layered Fixed-Speak Action Shadows

### 1. Scope / Trigger

Use this contract when runtime code observes participation decisions, projects
their social action into `ReplyBrief`, or reconciles that action with an
immediate social role without authorizing a visible reply.

The approved topology has four independently gated stages:

1. threshold-16 A4 versus revised role-only A5 participation Shadow;
2. fixed-A5-speak generic-control versus structured-treatment `ReplyBrief`
   comparison;
3. fixed-Phase-02-treatment current-action versus role-constrained-action
   comparison.
4. fixed-Phase-03-decision control versus treatment language realization.

Stages 1 through 3 own no prompts, model calls, search, queues or sending. Stage
4 may own only bounded same-model paired generation after every upstream
decision is frozen; it still owns no production prompt, fallback, search,
sending or persistent output. A new stage must use a new standalone research
record and cannot silently turn Shadow output into live behavior.

### 2. Signatures

```python
ParticipationShadowObserver(
    config: ParticipationShadowConfig,
    *,
    on_observation: Callable[[ParticipationShadowObservation], None] | None,
    on_structured_observation: Callable[
        [CandidateInput, ParticipationSnapshot, ParticipationShadowObservation],
        None,
    ] | None,
    on_error: Callable[[], None] | None,
)

SocialActionShadowObserver(
    config: SocialActionShadowConfig,
    *,
    on_observation: Callable[[SocialActionShadowObservation], None] | None,
    on_structured_observation: Callable[
        [
            CandidateInput,
            ParticipationSnapshot,
            ParticipationShadowObservation,
            ReplyBrief,
            ReplyBrief,
            bool,
        ],
        None,
    ] | None,
    on_error: Callable[[], None] | None,
)

SocialActionShadowObserver.observe(
    candidate: CandidateInput,
    snapshot: ParticipationSnapshot,
    upstream: ParticipationShadowObservation,
) -> None

project_treatment_brief(
    control: ReplyBrief,
    a5: ParticipationDecision,
    *,
    technical_question: bool,
) -> ReplyBrief

realize_action_brief(
    control: ReplyBrief,
    action: ReplyMode,
    *,
    addressee: Addressee,
    technical_question: bool,
) -> ReplyBrief

RoleActionShadowObserver(
    config: RoleActionShadowConfig,
    *,
    on_observation: Callable[[RoleActionShadowObservation], None] | None,
    on_structured_observation: Callable[
        [
            CandidateInput,
            ParticipationSnapshot,
            ParticipationShadowObservation,
            ReplyBrief,
            ReplyBrief,
            bool,
            ReconciliationResult,
        ],
        None,
    ] | None,
    on_error: Callable[[], None] | None,
)

RoleActionShadowObserver.observe(
    candidate: CandidateInput,
    snapshot: ParticipationSnapshot,
    upstream: ParticipationShadowObservation,
    phase2_control: ReplyBrief,
    phase2_treatment: ReplyBrief,
    technical_question: bool,
) -> None

reconcile_role_action(
    role: SocialRole,
    control: ReplyBrief,
    *,
    technical_question: bool,
) -> ReconciliationResult

LanguageRealizationShadowObserver(
    config: LanguageRealizationShadowConfig,
    *,
    on_observation: Callable[[PairObservation], None] | None,
    on_error: Callable[[], None] | None,
)

LanguageRealizationShadowObserver.prepare(
    candidate: CandidateInput,
    snapshot: ParticipationSnapshot,
    upstream: ParticipationShadowObservation,
    reconciliation: ReconciliationResult,
) -> LanguageRealizationCase | None

LanguageRealizationShadowObserver.run(
    value: LanguageRealizationCase,
    generate: Callable[[RealizationArm, str], GenerationAttempt],
) -> PairObservation | None
```

All structured callbacks are transient and internal. They may carry bounded
text or complete typed briefs to the next pure Shadow stage, but must never be
registered as a logger, serializer, background queue or persistent store.

### 3. Contracts

Environment:

| Key | Default | Contract |
|---|---:|---|
| `PARTICIPATION_SHADOW_ENABLED` | `false` | Enables A4/A5 observation only |
| `PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS` | empty | Mandatory positive-ID opt-in allowlist |
| `SOCIAL_ACTION_SHADOW_ENABLED` | `false` | Enables social-action comparison only when upstream Shadow is active |
| `ROLE_ACTION_SHADOW_ENABLED` | `false` | Enables role-action reconciliation only when both upstream Shadows are active |
| `LANGUAGE_REALIZATION_SHADOW_ENABLED` | `false` | Enables fixed-decision paired generation only when all upstream Shadows are active |
| `LANGUAGE_REALIZATION_SHADOW_MAX_PENDING` | `2` | Bounded background pair tasks; clamp to `1..8` |

Participation Shadow:

- at most 16 turns and 300 characters per turn;
- source identities become per-window `pN`/`bot` aliases before typed research
  construction;
- one shared snapshot; A4 and revised role-only A5 both use threshold `16`;
- recent rejection remains disabled;
- `observe()` returns the exact production proactive object on every path.

Social-action Shadow:

- consumes the exact upstream candidate, snapshot and A5 observation by object
  identity; it never calls `build_snapshot()` or `decide()`;
- A5 silence is ineligible and does not construct a control brief;
- control uses pure `conversation_state.resolve_reply()` with proactive
  candidate/insertion fixed true and emits no per-window log;
- treatment may change only `mode`, `addressee`, `stance`, and `detail`;
- `topic`, `social_risk`, `fact_mode`, `continuity`, `confidence`, and `reasons`
  remain exactly equal;
- technical-answer detail is `short_explanation` only when the current turn is
  both a question and technical;
- aggregate output contains fixed enums, booleans, counts and bounded latency
  only. Topic text, messages, aliases, IDs, URLs, prompts, replies and exceptions
  are forbidden.

The frozen stance/detail mapping is:

| Mode | Stance | Detail |
|---|---|---|
| `answer` | `direct` | `short_explanation` for technical questions, else `one_sentence` |
| `acknowledge` | `neutral` | `fragment` |
| `banter` | `playful` | `fragment` |
| `comfort` | `empathetic` | `one_sentence` |
| `clarify` | `tentative` | `one_sentence` |
| `disagree` | `direct` | `one_sentence` |
| `proactive` | `neutral` | `one_sentence` |

Role/action consistency is diagnostic negative evidence, not a policy gate or
human-quality label. A mismatch must be retained rather than used to tune the
mapping inside the same phase.

Role-action Shadow:

- consumes the exact candidate, snapshot, participation observation, Phase-02
  control, Phase-02 treatment and technical-question flag by object identity;
- independently requires `upstream.a5.arm == A5_SOCIAL_ROLE` and
  `upstream.a5.speak == true`; correct upstream wiring is not a substitute for
  validating the downstream experiment population;
- never calls `build_snapshot()`, `decide()`, `resolve_reply()` or another role
  resolver;
- treats the exact Phase-02 treatment as control and applies only the frozen
  mapping `helper->answer`, `banter_peer->banter`, `companion->comfort`,
  `observer->no_eligible_action`, and `unclear->preserve exact brief`;
- reuses `realize_action_brief()` as the only stance/detail owner; it must not
  copy the Phase-02 realization table;
- a remap may change only `mode`, `stance` and `detail`; addressee and every
  non-action field remain exact;
- observer abstention is aggregate evidence only. It does not rewrite A5 speak,
  suppress production, or create a downstream silence instruction;
- summary/admin failures return a fixed-schema content-free empty aggregate and
  record a fixed error rather than failing `/admin/state`;
- exports only fixed role/mode/outcome/field/consistency/stratum labels, counts
  and bounded latency. No group label or typed brief is retained.

Language-realization Shadow:

- consumes the exact `ReconciliationResult` from the Phase-03 structured
  callback and never recomputes participation, social action, role or addressee;
- admits only A5-speak cases with a non-empty reconciled treatment,
  `fact_mode=local_context`, and no factual/search, explicit-search,
  sensitive, hostile or high-risk signal;
- maps source speakers to process-local `P1...Pn/BOT` labels and bounds the
  window to nine turns and 300 characters per turn before generation;
- renders one common prompt envelope and exactly one arm-specific realization
  instruction. Protected brief fields, context, evaluator and model
  configuration remain identical within a pair;
- resolves the primary HTTP configuration once, makes exactly one attempt per
  arm, alternates control-first/treatment-first atomically, and never uses
  fallback, retry, best-of-n or output-dependent ordering;
- schedules at most the configured bounded pending tasks and returns to the
  production path immediately. Missing loop/config/capacity records only a
  fixed skip reason;
- keeps prompt and generated text only in transient memory through assessment.
  It cannot send, persist, update context, enter style learning, trigger search,
  or expose text, IDs, topic, URL, model/provider identity or exception text;
- exports only fixed skip/outcome/order/generation/guard/failure/length/latency
  counts plus zero-send and protected-field invariants. Its exception path is
  isolated from Phase-01 through Phase-03 aggregates;
- automated acceptance is contract-mechanics evidence only. It is never human
  preference evidence and cannot authorize a visible treatment.

### 4. Validation & Error Matrix

| Condition | Required behavior |
|---|---|
| Participation disabled or allowlist empty | No candidate/context inspection |
| Social-action enabled but upstream inactive | No control brief construction |
| Role-action enabled but either upstream stage inactive | No Phase-03 callback registration or observation |
| Language realization enabled but any upstream stage inactive | No Phase-04 callback registration or model call |
| Allowlist contains zero, negative or invalid items | Ignore invalid items; bridge import continues |
| Structured callback throws | Count a fixed participation error; return original production object |
| Social-action clock/projection/aggregate/metrics throws | Count only fixed error state; production and upstream observation remain valid |
| A5 says silence | Record fixed `a5_silence`; do not call `resolve_reply()` |
| Phase-03 receives A5 silence or a non-A5 arm | Record one fixed error and no observation |
| Treatment changes a protected field | Fail the observation and increment fixed error state |
| Phase-03 aggregate snapshot/admin summary throws | Return the complete fixed empty schema with a fixed error; do not expose exception text |
| Phase-04 receives A5 silence, no reconciled action or non-local facts | Record the fixed skip reason; do not schedule generation |
| Phase-04 sees a factual/search request, explicit search wording, sensitive/hostile context or high social risk | Record the fixed eligibility skip; make zero model calls |
| Primary model configuration or event loop is unavailable | Record the fixed runtime skip; make zero model calls |
| Pending pair capacity is exhausted | Record `capacity_exhausted`; do not create an untracked coroutine |
| One Phase-04 arm fails | Record an incomplete pair; do not call fallback or retry either arm |
| Phase-04 callback, worker, evaluator, aggregate or metrics throws | Increment only Phase-04 fixed error state; preserve Phase-01 through Phase-03 aggregates and production result |
| Generated content reaches send/context/storage/learning/admin/metrics/log payload | Test failure and rollback; content may exist only inside the pair call |
| Technical statement is not a question | `answer` detail does not become `short_explanation` through the technical flag |
| Metrics/admin receives content or identifiers | Output omits them; only allowlisted aggregate fields remain |
| Prompt/model/search/send probe is installed | Shadow evaluation never invokes it |

### 5. Good/Base/Bad Cases

- Good: A5 `banter` projects `playful + fragment`, while facts, topic and
  continuity remain identical to the control.
- Good: helper plus generic `proactive` is retained as an aggregate inconsistency
  in Phase-02, then independently remapped to `answer` in Phase-03 using the
  precommitted challenge.
- Good: an `unclear/answer` mismatch remains the exact same brief and remains
  diagnostically inconsistent after Phase-03; negative evidence is not tuned
  away.
- Good: observer produces `no_eligible_action` without changing A5 speak or the
  production object.
- Good: one eligible local-context Phase-03 treatment produces two same-config
  transient candidates, one per arm, and records only a paired aggregate.
- Good: an explicit search request without a question mark is ineligible and
  causes zero Phase-04 model calls.
- Base: control and treatment are both `proactive`; exact-match counters record a
  match and no visible behavior changes.
- Bad: calling `participation.decide()` again inside `social_action_shadow.py`.
- Bad: relying on Phase-02 wiring and accepting A5 silence inside the Phase-03
  owner.
- Bad: serializing the candidate, topic or treatment brief into runtime stats.
- Bad: passing the treatment brief into `build_proactive_prompt()` during a
  Shadow-only phase.
- Bad: retrying a failed treatment with a fallback model or logging either
  candidate so that it can be inspected later.
- Bad: changing the Phase-03 role/action result, model route or production
  prompt in the same language-realization experiment.

### 6. Tests Required

- Disabled/upstream-inactive paths do not construct control state.
- Candidate, snapshot and A5 decision object identities are reused, with exactly
  one upstream snapshot and two upstream decisions.
- The Phase-03 callback receives the exact Phase-02 control and treatment objects
  with exactly one total `conversation_state.resolve_reply()` call.
- All seven mode mappings, all four addressees and technical question/non-question
  behavior are covered.
- A5 silence skips `conversation_state.resolve_reply()`.
- A5 silence and wrong-arm direct Phase-03 calls produce zero observations and a
  fixed error.
- The precommitted role-action challenge covers aligned, discordant, observer,
  unclear, technical and protected-field cases without post-hoc fixture edits.
- Every protected field remains equal; reset clears every aggregate field.
- Projection, first/second clock, aggregate, callback and metrics failures remain
  fail open.
- Aggregate snapshot/admin failure returns the fixed content-free schema and
  cannot fail the complete admin route.
- Admin/Prometheus sentinel tests exclude content, topic, URL, group/user/message
  IDs and aliases even when global group-label metrics are enabled elsewhere.
- Runtime probes prove no prompt, model, search, queue or send call and preserve
  the exact production proactive object.
- The frozen 17-case language challenge pins both fixture hashes, eligibility,
  pair direction and hard-failure families without post-hoc edits.
- Pair prompts differ only at the realization instruction; protected fields and
  exact Phase-03 object identity remain equal.
- Runtime tests prove default-off callback registration, bounded scheduling,
  same primary configuration, `group_id=None` model logging, zero fallback and
  zero send/context/search/learning calls.
- Positive, reverse, both-pass, neither-pass and incomplete fake-adapter cases
  all affect the fixed aggregate as expected.
- Admin/Prometheus sentinel tests exclude messages, prompts, outputs, IDs,
  topic, URL, model/provider identity and exception text.

### 7. Wrong vs Correct

#### Wrong

```python
# Recomputes upstream policy and lets treatment leak toward production.
a5 = participation.decide(participation.AblationArm.A5_SOCIAL_ROLE, candidate)
prompt = build_proactive_prompt(event, reply_brief=project_treatment_brief(...))
```

#### Correct

```python
# Reuse the already computed transient objects and aggregate only.
def observe(candidate, snapshot, upstream):
    if not config.active or not upstream.a5.speak:
        return
    control = pure_control_brief(candidate, snapshot)
    treatment = project_treatment_brief(control, upstream.a5, technical_question=...)
    aggregate.record(compare(control, treatment))
    role_action_observer.observe(
        candidate,
        snapshot,
        upstream,
        control,
        treatment,
        technical_question,
    )
```
