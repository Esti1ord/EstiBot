# Phase 03 Role-Action Reconciliation Shadow Implementation

## Goal, hypothesis, and scope

This phase adds the protocol's third structured runtime Shadow. It evaluates one
fixed role-to-action reconciliation policy on the exact Phase-02 treatment brief
without changing participation, the Phase-02 control, production routing,
prompt construction, model generation, search, OCR, queueing, or sending.

The mechanical hypothesis is that a small explicit role constraint can remove
helper, banter-peer, and companion action contradictions while preserving
already aligned actions, observer abstention, unclear-role negative evidence,
addressee, and all non-action `ReplyBrief` state.

Baseline checkpoint:

```text
417dd6e
```

Pre-implementation protocol and frozen challenge commit:

```text
fb16acaea2dca023f0b10d61edc9fa8c5c172dc3
```

The implementation remains uncommitted for independent checking. The main
session must add the eventual implementation and rollback commit after review.

## Frozen variable and experimental conditions

Control is the exact Phase-02 treatment brief. Treatment applies only this
precommitted policy:

| Immediate role | Treatment action |
|---|---|
| `helper` | `answer` |
| `banter_peer` | `banter` |
| `companion` | `comfort` |
| `observer` | no eligible treatment |
| `unclear` | preserve the exact Phase-02 brief |

Only `mode`, `stance`, and `detail` may change on a remap. The implementation
calls the Phase-02 `realize_action_brief()` owner for stance/detail and technical
answer behavior; it does not copy the realization table.

The following inputs remain fixed and are reused by object identity:

- Phase-01 candidate and shared participation snapshot;
- A4 and revised role-only A5 decisions;
- A5 speak decision, immediate role, and production-speak stratum;
- Phase-02 generic control brief, Phase-02 treatment brief, and
  technical-question flag;
- addressee, topic, social risk, fact mode, continuity, confidence, and reasons.

Phase-03 does not call `participation.build_snapshot()`,
`participation.decide()`, or `conversation_state.resolve_reply()`.

## Frozen challenge integrity

The committed challenge remained unchanged throughout implementation:

```text
tests/fixtures/role_action_reconciliation_challenge.json
SHA-256 809219ab2c1e3f0c3c546229c1b77e06952ef89925a4bb55062572c0549e504a
```

`git diff --exit-code -- tests/fixtures/role_action_reconciliation_challenge.json`
passed after implementation. No challenge case or expected result was edited.

## Implementation changes

### Phase-02 reuse boundary

`qq_hermes_bridge/social_action_shadow.py` now exposes one shared
`realize_action_brief()` helper. The existing `project_treatment_brief()`
delegates to it, so Phase-02 behavior continues to use the same mapping.

`SocialActionShadowObserver` gained one optional transient structured callback.
Only an eligible A5-speak observation invokes it, after the Phase-02 aggregate
has already been recorded. The callback receives:

```text
exact candidate
exact shared snapshot
exact participation observation
exact Phase-02 generic control brief
exact Phase-02 treatment brief
exact technical-question boolean
```

The callback is absent in runtime when Phase-03 is disabled or either upstream
stage is inactive. Callback exceptions increment fixed Phase-02 error state and
cannot remove the Phase-02 observation or alter the production proactive object.

The existing Phase-02 role/action diagnostic is now available through
`role_action_consistent()`. Its policy is unchanged. Phase-03 reuses it for
before/after metrics, which is important because `unclear` actions outside the
Phase-02 accepted set remain negative evidence even though reconciliation must
preserve them.

### Focused Phase-03 owner

`qq_hermes_bridge/role_action_shadow.py` owns:

- the frozen role mapping;
- a default-off gate dependent on both earlier Shadow stages;
- pure `reconcile_role_action()` mechanics;
- observer/no-treatment and unclear/exact-preservation behavior;
- protected-field and changed-field validation;
- aggregate-only process-local state and deterministic reset;
- bounded latency and fail-open observer/telemetry handling.

The module imports no filesystem, network, subprocess, model, search, queue,
prompt, OCR, or OneBot capability. It validates the transient candidate and
snapshot types but never reads their text or feature fields.

### Runtime, admin, and metrics

`qq_hermes_bridge/runtime.py` adds:

- `ROLE_ACTION_SHADOW_ENABLED`, default `false`;
- one `ROLE_ACTION_SHADOW` observer whose upstream gate requires participation
  enablement, a non-empty existing allowlist, and Phase-02 enablement;
- conditional Phase-02 callback registration only when Phase-03 is active;
- aggregate status under authenticated `/admin/state`.

`qq_hermes_bridge/metrics.py` adds dependency-free Prometheus counters and a
bounded histogram for:

- observations and errors;
- production-speak stratum;
- fixed social role;
- control and treatment mode;
- `unchanged`, `remapped`, and `no_eligible_action` outcomes;
- changed `mode`, `stance`, and `detail` fields;
- before/after diagnostic consistency;
- bounded decision latency.

The new calls do not supply a group label even when the global optional group
label setting is enabled. `.env.example` and `README.md` document the independent
gate and non-production boundary.

### Tests

`tests/test_role_action_shadow.py` adds 13 test functions with parameterized and
fixture-driven coverage for:

- all 17 frozen challenge cases;
- aligned, discordant, observer, unclear, and technical-answer mechanics;
- exact preservation of aligned and unclear brief objects;
- reuse of the Phase-02 realization helper;
- exact Phase-01/02 object flow with one snapshot, two participation decisions,
  and one conversation-state resolution total;
- default-off and upstream-inactive true no-op behavior;
- runtime callback absence while disabled;
- projection, callback, first/second clock, aggregate, and metrics fail-open;
- deterministic reset;
- admin/Prometheus content and identifier sentinels;
- unchanged production object and forbidden prompt/model/search/queue/send probes;
- static absence of participation/conversation recomputation and forbidden
  runtime capabilities.

## Challenge results

All 17 precommitted cases passed.

| Aggregate | Result |
|---|---:|
| challenge cases passed / failed | `17 / 0` |
| observations / errors | `17 / 0` |
| unchanged / remapped / no eligible action | `7 / 7 / 3` |
| before consistent / inconsistent | `5 / 12` |
| after consistent / inconsistent | `15 / 2` |
| changed mode / stance / detail | `7 / 7 / 5` |
| protected-field changes | `0` |
| helper / banter peer / companion / observer / unclear | `4 / 3 / 3 / 3 / 4` |
| production speak / silence strata | `9 / 8` |
| deterministic latency mean / max | `1.0 ms / 1.0 ms` |

The two remaining after-treatment inconsistencies are the frozen unclear cases
whose actions are `answer` and `disagree`. They remain byte-for-byte/equality
identical by policy. This is intentional retained negative evidence, not a gate
failure and not permission to normalize unclear roles post hoc.

Observer cases produce no treatment brief. Their after-state is counted as
consistent with the Phase-03 policy because abstention is the required observer
outcome; this does not modify A5 speak or suppress production routing.

## Privacy, safety, observability, and rollback

Only transient typed objects cross the two internal callback boundaries. The
Phase-03 aggregate never stores or exposes:

- candidate, snapshot, control brief, or treatment brief objects;
- message or topic text;
- speaker aliases, group/user/message IDs, or source identifiers;
- URLs, prompts, replies, search evidence, or exception text.

The aggregate contains fixed enums, booleans, counts, field names, and clamped
latency only. There is no persistence or raw disagreement buffer.

No private `.env` was changed, no service was restarted, no group was enrolled,
and no live data was collected.

Operational rollback is immediate:

```text
ROLE_ACTION_SHADOW_ENABLED=false
```

This leaves both earlier Shadow stages intact. Source rollback should revert only
the future Phase-03 implementation commit. The preimplementation freeze and
challenge remain retained evidence and must not be deleted.

## Commands and results

Phase-02 baseline before editing:

```bash
./venv/bin/python -m pytest \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py -q
```

```text
97 passed in 1.13s
```

Phase-03 focused tests:

```bash
./venv/bin/python -m pytest tests/test_role_action_shadow.py -q
```

```text
13 passed in 0.67s
```

Combined focused regression:

```bash
./venv/bin/python -m pytest \
  tests/test_role_action_shadow.py \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py -q
```

```text
110 passed in 1.24s
```

Relevant adjacent runtime regression after the final consistency correction:

```bash
./venv/bin/python -m pytest \
  tests/test_role_action_shadow.py \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py \
  tests/test_admin_routes.py \
  tests/test_proactive_speaking.py \
  tests/test_runtime_observability_privacy.py -q
```

```text
193 passed in 25.83s
```

Compilation, whitespace, fixture immutability, and Trellis validation are run in
the final validation step below. A repository-wide suite was not run by this
implementation agent; the independent-check phase should run or explicitly
classify it. The prior Phase-02 checkpoint retained 18 unrelated full-suite
failures in language-mechanics and package-wide subprocess independence.

## Known limitations and next gate

- The challenge is authored mechanics evidence, not a sample of real group-chat
  prevalence or user preference.
- No prompt is rendered and no treatment language is generated, so this phase
  cannot claim improved naturalness.
- Two unclear-role diagnostic inconsistencies intentionally remain.
- Observer/A5-speak is evaluated structurally without changing the upstream
  participation decision.
- Runtime metrics remain empty until a separately authorized opt-in deployment;
  no such deployment is authorized here.
- The environment gate is read at process startup, following the existing
  runtime configuration model.

The next phase may compare language realization only after independent review
and a reviewed checkpoint commit. It must freeze participation and reconciled
action, remain non-sending, and use separately governed human evidence before
any visible rollout or naturalness claim.
