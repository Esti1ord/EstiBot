# Phase 02 Fixed-Speak Social-Action Shadow Implementation

## Goal, hypothesis, and scope

This phase implements the protocol's second structured stage without changing
visible bot behavior.  Given the exact revised role-only A5 decision already
computed by the Phase-01 participation Shadow, it compares:

- control: the existing pure `conversation_state` generic proactive
  `ReplyBrief` built from the same bounded candidate with insertion enabled;
- treatment: the same brief with only `mode`, `addressee`, `stance`, and
  `detail` replaced by the frozen A5 social-action projection.

The hypothesis is mechanical: fixed-A5-speak windows should expose distinctions
between answer, banter, comfort, acknowledgement, and generic proactive action
that the current runtime collapses into `ReplyMode.PROACTIVE`, while every
non-social-action field remains equal.  This phase does not generate a second
reply and therefore makes no human-preference or natural-language improvement
claim.

Baseline implementation and documentation checkpoint:

```text
a18ef623ebf68f2e91674d7e3760bfdc32ec7a63
3ba0688c7e8286bc3903c693c771a1c0f204b1dc
```

The independently reviewed implementation, tests, configuration, documentation,
code-spec and phase records were committed by the main session at:

```text
98a979d135c26e54370a1a50a35e634835c0e62c
```

The clean baseline is `3ba0688c7e8286bc3903c693c771a1c0f204b1dc`.
The implementation commit is the exact runtime rollback point; the later
record-only commit that stores this hash does not change behavior.

## Baseline, variable, and conditions

The sole changed variable is the social-action projection after an upstream A5
`speak` decision.

- Upstream participation threshold remains `16`.
- A4 and revised role-only A5 still share one `ParticipationSnapshot`.
- Recent rejection remains disabled.
- Production `should_trigger` remains the only routing input.
- A5 silence is ineligible and creates no control or treatment brief.
- Prompt construction, model generation, search, OCR, queueing, and sending are
  unchanged and uncalled by the new owner.

The frozen mapping is:

| Mode | Stance | Detail |
|---|---|---|
| `answer` | `direct` | `short_explanation` for technical questions, otherwise `one_sentence` |
| `acknowledge` | `neutral` | `fragment` |
| `banter` | `playful` | `fragment` |
| `comfort` | `empathetic` | `one_sentence` |
| `clarify` | `tentative` | `one_sentence` |
| `disagree` | `direct` | `one_sentence` |
| `proactive` | `neutral` | `one_sentence` |

The role/action diagnostic is deliberately frozen rather than tuned from the
replay.  `helper` expects `answer`, `banter_peer` expects `banter`, `companion`
expects `comfort`, `observer` permits no eligible action, and `unclear` permits
`acknowledge` or `proactive`.  It is a mechanical consistency counter, not a
normative quality label.

## Implementation changes

### Focused owner

`qq_hermes_bridge/social_action_shadow.py` now owns:

- an explicit default-off gate that is active only when the upstream
  participation Shadow is also active;
- construction of one proactive `ConversationInput` from the existing
  transient `CandidateInput` and `ParticipationSnapshot`;
- the frozen control-to-treatment projection through `dataclasses.replace`;
- exact equality checks for all preserved fields;
- fixed-size process-local aggregates and deterministic reset;
- bounded latency and fail-open observer/telemetry handling.

The control carries forward the existing bounded candidate signals: current and
recent classified turns, quote targeting, explicit group addressing, callback
continuity, active-speaker count, and recent-bot count.  It fixes
`proactive_candidate=True` and `insertion_point=True`, then calls only the pure
`conversation_state.resolve_reply` owner.  No per-window conversation-state log
is emitted.

### Narrow upstream callback

`qq_hermes_bridge/participation_shadow.py` gained one optional transient
`on_structured_observation` callback.  It receives the exact candidate, shared
snapshot, and already constructed `ParticipationShadowObservation`.  The
social-action owner reads `upstream.a5`; it does not call
`participation.build_snapshot`, `participation.decide`, or a role resolver.

The callback is invoked only after the participation aggregate has already been
recorded.  Callback exceptions are isolated and counted, so they cannot erase a
valid participation observation or affect the returned production object.

### Runtime, admin, and metrics

`qq_hermes_bridge/runtime.py` adds:

- `SOCIAL_ACTION_SHADOW_ENABLED`, default `false`;
- one `SOCIAL_ACTION_SHADOW` observer whose `upstream_active` gate is the
  existing participation enablement plus non-empty allowlist;
- callback wiring from `PARTICIPATION_SHADOW`;
- authenticated `/admin/state` aggregate status.

`qq_hermes_bridge/metrics.py` exports only dependency-free, label-bounded
Prometheus aggregates for observations, errors, eligibility, production
stratum, control/treatment modes, changed fields, exact matches,
role/action consistency, and bounded latency.  There are no group labels in the
new metric calls.

`.env.example` and `README.md` document the independent gate and the absence of
prompt, generation, search, queue, and send changes.

### Tests

`tests/test_social_action_shadow.py` adds 15 authored tests covering:

- disabled and missing-upstream true no-op behavior;
- all seven frozen mode mappings, including technical answer detail;
- exact candidate/snapshot/A5-object reuse and exactly two upstream decisions;
- answer, banter, comfort, generic proactive, and A5-silence replay cases;
- non-social-action field equality and zero protected-field changes;
- projection, telemetry, first-clock, and callback fail-open behavior;
- A5 silence avoiding control construction;
- aggregate-only admin/Prometheus privacy sentinels;
- unchanged production proactive identity with model/search/send functions
  forbidden.

## Privacy, safety, observability, and rollback

The new owner transiently reads the already bounded, aliased candidate only when
both gates are active.  It never stores or returns:

- candidate or snapshot objects;
- message or topic text;
- speaker aliases or source identities;
- group/user/message identifiers;
- URLs, prompts, replies, search evidence, or exception details.

The process-local aggregate contains fixed booleans, enum counts, field-name
counts, match counts, consistency counts, and clamped latency only.  A5-silence
windows store only the fixed `a5_silence` eligibility reason and latency.  No
filesystem, network, subprocess, model, search, OCR, OneBot, or QQ capability is
used by the owner.

Operational rollback is immediate: set `SOCIAL_ACTION_SHADOW_ENABLED=false`.
This leaves Phase-01 participation Shadow unchanged.  Source rollback should
revert the future implementation commit only; it must not touch unrelated dirty
paths or remove retained negative evidence.

No private `.env` was changed, no service was restarted, no group was enrolled,
and no real chat observation was collected during this implementation.

## Deterministic replay data

The authored five-window replay produced:

| Aggregate | Result |
|---|---:|
| observations / errors | `5 / 0` |
| A5 speak / A5 silence | `4 / 1` |
| eligible production speak / silence | `2 / 2` |
| control `proactive` | `4` |
| treatment `answer` / `banter` / `comfort` / `proactive` | `1 / 1 / 1 / 1` |
| exact full-brief matches | `1` |
| exact social-action matches | `1` |
| role/action consistent / inconsistent | `3 / 1` |
| changed `mode` / `stance` / `detail` / `addressee` | `3 / 1 / 1 / 0` |
| protected-field changes | `0` for all six fields |
| deterministic latency mean / max | `1.0 ms / 1.0 ms` |

The one role/action inconsistency is the authored generic-help case: the A5
role is `helper`, while the current A5 reply-act derivation emits `proactive` for
a help request without a question/joke/vent/opinion signal.  This is retained as
useful negative mechanics evidence.  It must not be hidden or used to tune the
frozen mapping in this phase.

## Commands and results

Focused core tests:

```bash
./venv/bin/python -m pytest tests/test_social_action_shadow.py -q
```

Result:

```text
15 passed in 0.63s
```

Existing participation/conversation/metrics regression:

```bash
./venv/bin/python -m pytest \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py -q
```

Result before adding the new file:

```text
76 passed in 1.08s
```

An earlier adjacent command named a nonexistent file:

```bash
./venv/bin/python -m pytest \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py \
  tests/test_admin_routes.py \
  tests/test_proactive_speaking.py \
  tests/test_bridge_runtime_split.py -q
```

Pytest exited before collection with:

```text
ERROR: file or directory not found: tests/test_bridge_runtime_split.py
no tests ran
```

This was a test-command path error, not an implementation result.  The corrected
adjacent command below uses the repository's actual runtime test files.

Adjacent runtime suite:

```bash
./venv/bin/python -m pytest \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py \
  tests/test_admin_routes.py \
  tests/test_proactive_speaking.py \
  tests/test_runtime_independence.py \
  tests/test_runtime_observability_privacy.py -q
```

Result:

```text
176 passed, 1 failed in 17.99s
```

The sole adjacent failure is the pre-existing package-wide subprocess assertion
in `tests/test_runtime_independence.py`; existing search canary/release and
language-mechanics publication modules import `subprocess`.  The new owner does
not import it.

One repository-wide run was performed, as required:

```bash
./venv/bin/python -m pytest tests -q
```

Result:

```text
2782 passed, 1 skipped, 18 failed in 391.29s
```

The 18 failures are retained independently of this phase:

- 17 existing language-mechanics lifecycle, locked-anchor, stale-test, or
  missing historical research-record assertions;
- 1 existing package-wide `subprocess` independence assertion.

No failure names `social_action_shadow`, participation Shadow, conversation
state, metrics privacy, admin integration, or proactive routing.  The exact
failure list is:

```text
tests/test_language_mechanics_v2_selection.py::test_locked_constants_exact_gates_and_artifacts_absent
tests/test_language_mechanics_v2_selection.py::test_locked_preflight_fails_before_head_output_or_research
tests/test_language_mechanics_v2_selection.py::test_exact_execute_is_locked_before_head_or_artifact_probe
tests/test_language_mechanics_v2_selection_failure_result.py::test_recorded_real_index_diagnosis_arithmetic_only
tests/test_language_mechanics_v3_context_publication.py::test_protocol_constants_public_api_and_fixed_entry_locked
tests/test_language_mechanics_v3_context_pure_study.py::test_capability_correction_and_spent_source_are_pinned
tests/test_language_mechanics_v3_context_study.py::test_protocol_constants_and_fixed_loader_are_locked
tests/test_language_mechanics_v3_context_study.py::test_external_source_label_is_exact_and_round_tripped
tests/test_language_mechanics_v3_context_study.py::test_static_owner_has_no_future_fixture_or_runtime_capability
tests/test_language_mechanics_v3_fixture.py::test_protocol_constants_public_api_static_ownership_and_fixed_absence
tests/test_language_mechanics_v3_fixture.py::test_cli_shape_is_exact_content_free_and_inert_while_unpinned
tests/test_language_mechanics_v3_git_index.py::test_protocol_constants_locked_identity_and_exact_orders
tests/test_language_mechanics_v3_git_index.py::test_locked_conformance_checks_source_then_anchor
tests/test_language_mechanics_v3_git_index.py::test_cli_import_default_help_invalid_and_locked_are_inert
tests/test_language_mechanics_v3_git_index.py::test_independent_contract_branch_evidence_is_complete
tests/test_language_mechanics_v3_study.py::test_protocol_constants_public_api_and_locked_filesystem_entry
tests/test_language_mechanics_v3_study.py::test_cli_invalid_and_locked_valid_shape_do_not_reach_fixed_files
tests/test_runtime_independence.py::test_runtime_has_no_hermes_process_or_session_access
```

Additional checks:

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
git diff --check
python3 ./.trellis/scripts/task.py validate 07-23-runtime-social-action-shadow
```

All passed.  `python -m ruff` was attempted but the environment has no installed
`ruff` module; this is a tool-availability limitation, not a passing lint claim.

After the final exact-object-identity assertion was tightened, the combined
focused suite was rerun:

```bash
./venv/bin/python -m pytest \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py -q
```

Final focused result:

```text
91 passed in 1.15s
```

## Known limitations and next gate

- This phase measures structured mechanics only.  It does not render the
  treatment prompt or generate treatment language.
- The replay is authored and tiny; it estimates neither real-window prevalence
  nor human preference.
- The current A5 reply-act derivation can conflict with the revised role, as the
  retained helper/proactive case shows.
- No real opt-in Shadow metrics have been collected.
- Fact mode is fixed to local context at this routing-stage comparison; search
  requirement remains a later separately controlled variable.
- The configuration is evaluated at process startup; enabling or disabling it
  operationally requires the same controlled restart procedure as other env
  gates, although disabling in configuration remains the rollback mechanism.

The next phase may test language realization only after an independent Trellis
check accepts this implementation and a reviewed commit is created.  That phase
must freeze participation and social action, compare language as the sole new
variable, avoid sending treatment output, and obtain separately governed human
evidence before any visible rollout.  This implementation alone does not
authorize A5 routing or treatment generation.
