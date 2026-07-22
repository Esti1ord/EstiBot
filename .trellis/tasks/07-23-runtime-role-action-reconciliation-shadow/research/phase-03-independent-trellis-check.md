# Phase 03 Independent Trellis Check: Role-Action Reconciliation Shadow

## Scope and decision

This check independently reviewed the implementation after the immutable
pre-implementation freeze at:

```text
fb16acaea2dca023f0b10d61edc9fa8c5c172dc3
```

The review used the task PRD, all eleven `check.jsonl` context entries, the
pre-implementation freeze, the committed challenge, the complete diff since the
freeze, and the actual runtime call graph. The implementation summary was treated
as a claim to verify, not as evidence.

**Final decision: PASS for the Phase-03 task scope after two in-scope fixes.**
The repository as a whole is still non-green because eighteen pre-existing
language-mechanics and package-wide subprocess-independence tests fail. None of
those failures imports, names, or executes the Phase-03 owner or its integration.

This phase remains an aggregate-only mechanics experiment. It does not change a
production send decision, prompt, generated language, search, queue, or OneBot
operation, and it does not establish human preference or naturalness.

## Immutable baseline and challenge

The prior reviewed checkpoint is:

```text
417dd6e
```

The challenge is:

```text
tests/fixtures/role_action_reconciliation_challenge.json
```

Independent integrity checks produced:

```text
SHA-256 809219ab2c1e3f0c3c546229c1b77e06952ef89925a4bb55062572c0549e504a
```

The working-tree bytes match the bytes committed at `fb16aca`; `git diff
--exit-code fb16aca -- tests/fixtures/role_action_reconciliation_challenge.json`
passed. No case, expected outcome, role mapping, or technical-answer expectation
was changed after implementation began.

The implementation remains uncommitted at the time of this check. The main
session must record the eventual implementation commit and rollback point after
review. Until then, `fb16aca` is the exact clean source baseline, while the
pre-implementation challenge remains retained evidence rather than rollback
debris.

## Verified runtime topology

The actual path is:

```text
production proactive heuristic
  -> exact production_result object
  -> Phase-01 allowlisted participation Shadow
  -> one CandidateInput
  -> one shared ParticipationSnapshot
  -> A4 once + revised-role-only A5 once
  -> Phase-02 structured callback
  -> one pure conversation_state control resolution
  -> one Phase-02 projected treatment
  -> exact transient Phase-02 structured callback
  -> Phase-03 role/action reconciliation
  -> fixed process-local aggregate + label-bounded metrics

exact production_result object
  -> unchanged handler / queue / prompt / model / search / send path
```

Phase-03 does not call `participation.build_snapshot()`,
`participation.decide()`, `conversation_state.resolve_reply()`, a role resolver,
or a second action-generation path. It validates the types of the transient
objects but does not inspect candidate message text or snapshot feature content.

The strengthened identity test proves:

- exactly one upstream snapshot construction;
- exactly two upstream participation decisions, A4 then A5;
- A4 and A5 receive the same snapshot object;
- the structured callback receives the exact candidate and snapshot objects;
- `upstream.a5` is the exact A5 decision object;
- exactly one Phase-02 conversation resolution occurs;
- the Phase-03 callback receives the exact control object returned by the
  Phase-02 control owner;
- the Phase-03 callback receives the exact treatment object returned by the
  Phase-02 projection owner.

The previously noted duplicate `build_snapshot` monkeypatch was not retained.
The final test installs one spy for that owner and separate spies for the two
Phase-02 brief owners.

## Requirement-by-requirement audit

### Focused ownership and one variable: pass

`qq_hermes_bridge/role_action_shadow.py` is the sole owner of the frozen role
constraint:

| role | reconciled action |
|---|---|
| helper | answer |
| banter_peer | banter |
| companion | comfort |
| observer | no eligible action |
| unclear | preserve the current Phase-02 brief |

Runtime owns only environment parsing, observer construction, callback wiring,
and authenticated admin exposure. No copy of the table exists in runtime,
participation, or an offline study.

Phase-03 reuses `social_action_shadow.realize_action_brief()` for stance, detail,
technical-answer behavior, and protected-field preservation. Phase-02
`project_treatment_brief()` delegates to that same helper, so there is one
realization owner rather than two drifting tables.

The changed experimental variable is only the fixed immediate-role constraint
on the exact Phase-02 treatment action. Participation, A5 speak, social role,
addressee, technical-question state, facts, continuity, and production behavior
are fixed.

### Gate chaining and fixed A5-speak eligibility: pass after fix

The Phase-03 gate defaults to false. Its startup `upstream_active` requires:

- participation Shadow enabled;
- the existing participation allowlist non-empty;
- Phase-02 social-action Shadow enabled.

The Phase-03 callback is registered in Phase-02 only when the resulting typed
Phase-03 config is active. Phase-02 itself is invoked only by Phase-01 after the
current group passes the existing allowlist. No new group authorization surface
exists.

The initial Phase-03 owner relied exclusively on Phase-02 to enforce A5 speak.
A direct or accidentally miswired owner call could therefore record an A5-silence
observation or a non-A5 decision as valid. A direct probe demonstrated one
observation and zero errors for an A5-silence input. That violated the fixed
A5-speak experimental population even though the current correct runtime wiring
did not trigger it.

The independent check fixed the owner boundary to require:

```text
upstream.a5.arm == A5_SOCIAL_ROLE
upstream.a5.speak == true
```

Invalid arm and A5-silence inputs now create no observation and increment only
the fixed error state. No participation policy is recomputed or changed.

### Frozen reconciliation and object preservation: pass

Helper, banter-peer, and companion remaps use the precommitted table exactly.
When the current action already matches its role, the exact Phase-02 brief object
is returned without canonicalizing a noncanonical stance or detail. `unclear`
always preserves the exact Phase-02 object and exact diagnostic state. `observer`
returns no treatment object.

Only `mode`, `stance`, and `detail` can change on a remap. The owner dynamically
compares every `ReplyBrief` field and rejects any protected change. The protected
set includes:

```text
addressee, topic, social_risk, fact_mode, continuity, confidence, reasons
```

It also includes every other Phase-02 non-action field by deriving the set from
the existing Phase-02 contract, rather than maintaining a partial copy.

### Observer and unclear semantics: pass with negative evidence preserved

Observer is intentionally represented as `no_eligible_action`, with no treatment
brief. Its post-reconciliation consistency is true because abstention is the
frozen Phase-03 role policy. This does not rewrite A5 speak, suppress a production
send, or pass a silence instruction downstream.

Unclear does not normalize. The challenge includes unclear actions that the
Phase-02 diagnostic regards as inconsistent. Those briefs remain exact objects,
and their after-consistency remains false. The final challenge aggregate retains
two such after-treatment inconsistencies. This is required negative mechanics
evidence, not a failure to tune away.

The Phase-02 role/action diagnostic itself is unchanged. Phase-03 calls the
public typed diagnostic helper only for before/after aggregate comparison.

### Aggregate schema, privacy, and metrics: pass

The retained process-local state contains only fixed booleans, enums, counts,
field names, outcomes, consistency cells, and bounded latency. It does not retain
candidate, snapshot, control brief, treatment brief, message text, topic text,
speaker alias, group/user/message/source identifier, URL, prompt, reply, search
evidence, or exception text.

Prometheus values are normalized through fixed allowlists for role, mode,
outcome, stratum, and changed field. The Phase-03 metric calls never supply a
`group_id` label, including when the global optional group-label setting is
enabled for unrelated metrics. Sentinel tests cover both the aggregate summary
and rendered metrics.

Admin exposure remains under the existing authenticated `/admin/state` route.

### Fail-open behavior: pass after fix

The following failure boundaries were exercised:

- reconciliation/realization projection;
- Phase-02 structured callback;
- first and second monotonic-clock call;
- aggregate `record()`;
- aggregate `record_error()`;
- observation/metrics callback;
- admin aggregate snapshot;
- runtime production routing with forbidden downstream probes.

The initial `summary()` delegated directly to the mutable aggregate snapshot.
If that snapshot raised, the new Phase-03 admin section could fail the entire
admin-state construction. The independent check added a fixed-schema,
content-free empty snapshot fallback. A summary failure now attempts to record a
fixed error, swallows telemetry failure, and returns the full aggregate shape
with one error and zero unverifiable counters. Exception text is never returned.

All observer and callback failures remain synchronous and isolated. They may
reduce Shadow coverage but cannot modify Phase-01 or Phase-02 observations that
were already recorded, and they cannot replace the exact production proactive
object.

### No production or external capability effect: pass

Static inspection and runtime probes confirm that Phase-03 does not own or call:

- prompt rendering;
- model generation;
- search or page retrieval;
- OCR;
- queue insertion;
- OneBot/QQ sending;
- filesystem persistence;
- network access;
- subprocess execution.

The new owner imports only standard-library utilities and typed Phase-01/02 pure
owners. The import graph is acyclic in practice: Phase-03 imports Phase-02;
Phase-02 does not import Phase-03; runtime wires both after module import.
Compilation and the complete test collection both imported the graph safely.

The production runtime probe installed failing functions at prompt, model,
search, queue, and send boundaries. None was called. The handler received the
same `production_result` object by identity, and the only conversation-state
resolution was the already approved Phase-02 control.

### Deterministic challenge and reset: pass

All seventeen immutable challenge cases pass. The frozen aggregate is:

| field | result |
|---|---:|
| cases passed / failed | 17 / 0 |
| observations / errors | 17 / 0 |
| unchanged / remapped / no eligible action | 7 / 7 / 3 |
| before consistent / inconsistent | 5 / 12 |
| after consistent / inconsistent | 15 / 2 |
| changed mode / stance / detail | 7 / 7 / 5 |
| protected-field changes | 0 |
| production speak / silence strata | 9 / 8 |

Reset coverage verifies every role, mode, outcome, field, consistency, error,
observation, latency count, mean, maximum, and cumulative bucket returns to its
deterministic zero state.

## Independent fixes made during review

1. Added a typed A5-arm and A5-speak eligibility check at the Phase-03 owner
   boundary. This prevents invalid direct/miswired calls from contaminating the
   frozen experimental population.
2. Added a fixed content-free admin summary fallback when aggregate snapshot
   construction fails.
3. Strengthened the exact-object test to pin the actual Phase-02 control and
   treatment objects, while keeping one `build_snapshot` monkeypatch.
4. Added regressions for A5 silence, wrong A5 arm, and admin summary failure.
5. Restored the task metadata file's terminating newline.

No threshold, role resolver, reply-act resolver, challenge expectation,
Phase-02 mapping, production heuristic, prompt, or language behavior was changed.

## Commands and results

Focused Phase-01/02/03 and pure-owner regression after the fixes:

```bash
./venv/bin/python -m pytest \
  tests/test_role_action_shadow.py \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py -q
```

Result:

```text
113 passed in 1.40s
```

Final adjacent runtime/admin/privacy regression:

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

Result:

```text
196 passed in 25.97s
```

Repository-wide suite:

```bash
./venv/bin/python -m pytest tests -q
```

Result:

```text
2804 passed, 1 skipped, 18 failed in 385.89s
```

The exact failures are:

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

Seventeen failures assert old locked/zero-anchor/API or missing historical-record
states in the unrelated language-mechanics chain. The eighteenth scans the whole
package and finds `subprocess` imports in existing research/canary modules. The
Phase-03 owner has no subprocess import. The failure set is identical in kind to
the retained Phase-02 full-suite state; the increased pass count comes from the
new Phase-03 coverage.

Additional validation:

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
git diff --check
git diff --exit-code fb16aca -- tests/fixtures/role_action_reconciliation_challenge.json
sha256sum tests/fixtures/role_action_reconciliation_challenge.json
python3 ./.trellis/scripts/task.py validate 07-23-runtime-role-action-reconciliation-shadow
```

All checks passed. Trellis validation reported fourteen implement-context and
eleven check-context entries.

## Dirty-path exclusion

The check did not edit, stage, or commit the pre-existing user-owned paths:

```text
.trellis/tasks/07-13-implement-group-chat-prompt-evolution/task.json
.trellis/tasks/07-19-humanlike-group-chat-prompt-adaptation/
.agents/
.codex/
report.txt
tests/fixtures/language_mechanics_v4_development_mechanics.json
tests/fixtures/language_mechanics_v4_development_receipt.jsonl
```

No file was staged or committed by this check.

## Limitations, rollback, and next gate

- The challenge is authored mechanics evidence, not a natural sample of real
  group-chat windows.
- No real opt-in Shadow observations or real latency distribution exist.
- The two retained unclear inconsistencies are deliberate and must not be
  normalized post hoc.
- Observer abstention is a Shadow diagnostic only; it does not change A5 speak or
  production sending.
- No prompt is rendered and no treatment language is generated, so naturalness
  and human-preference claims remain unauthorized.
- The repository's eighteen unrelated failures remain real negative state and
  must not be hidden by a task-level pass decision.

Immediate operational rollback is:

```text
ROLE_ACTION_SHADOW_ENABLED=false
```

This leaves Phase-01 and Phase-02 available independently. Source rollback must
revert only the eventual Phase-03 implementation commit and must retain the
`fb16aca` protocol/challenge freeze.

Only after a reviewed implementation commit and checkpoint may a new standalone
phase freeze participation and reconciled action and compare language realization
as the single variable. That later phase must remain non-sending and cannot make
visible-rollout or naturalness claims without separately governed human evidence.
