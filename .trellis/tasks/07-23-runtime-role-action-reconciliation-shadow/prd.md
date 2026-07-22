# Runtime Role-Action Reconciliation Shadow

## Context

Phase-01 froze the A4 versus revised role-only A5 participation comparison.
Phase-02 then froze A5 `speak` and projected its existing `reply_act` and
`addressee` into a structured `ReplyBrief`. The Phase-02 authored replay retained
one important negative case:

```text
social role = helper
A5 reply_act = proactive
```

The inconsistency exists because the role resolver recognizes a bounded public
help window while the older reply-act resolver falls back to generic proactive
when the message lacks its narrower question/joke/vent/opinion signals.

Baseline checkpoint:

```text
417dd6e
```

## Goal

Add a third, independently gated aggregate-only runtime Shadow that evaluates
whether a fixed immediate social role should constrain the already projected
Phase-02 action. It must compare the exact Phase-02 treatment brief against a
role-reconciled treatment without changing participation, production routing,
prompt construction, model generation, search, queues, or sending.

## Hypothesis

On fixed A5-speak windows, a small explicit role-to-action constraint will remove
mechanical role/action contradictions while preserving already aligned actions
and all non-action state. This phase tests deterministic structural consistency,
not human preference or generated-language naturalness.

## Single Changed Variable

- Candidate, snapshot, A4/A5 decisions, A5 `speak`, social role, addressee,
  technical-question flag, facts, continuity, prompt, model, search, queue, and
  production routing are fixed.
- Control: the exact Phase-02 treatment brief carrying the current A5
  `reply_act`.
- Treatment: reconcile only the action implied by the fixed social role.
- If the role changes the action, update only `mode`, `stance`, and `detail`
  through the already frozen Phase-02 realization helper.
- `observer` produces `no_eligible_action` in this Shadow; it does not rewrite
  the frozen A5 participation decision or suppress a production send.
- `unclear` preserves the exact Phase-02 brief without normalization.

## Frozen Reconciliation Policy

| Social role | Treatment action |
|---|---|
| `helper` | `answer` |
| `banter_peer` | `banter` |
| `companion` | `comfort` |
| `observer` | no eligible action |
| `unclear` | preserve current action |

The action mapping and challenge matrix are frozen before implementation in
`research/phase-03-preimplementation-freeze.md` and
`tests/fixtures/role_action_reconciliation_challenge.json`.

## Runtime Data Flow

```text
one participation Shadow candidate/snapshot/A5 observation
  -> one Phase-02 control and projected treatment
  -> transient structured callback with exact Phase-02 objects
  -> Phase-03 current-action control
  -> role-constrained action treatment
  -> aggregate-only comparison

existing production proactive object
  -> unchanged handler / queue / prompt / model / search / send path
```

## Requirements

1. Add a focused `role_action_shadow.py` owner. Do not put the policy table in
   `runtime.py`, `participation.py`, or an offline study module.
2. Extend Phase-02 with one transient structured callback that supplies the exact
   candidate, snapshot, upstream participation observation, control brief,
   Phase-02 treatment brief, and technical-question flag. Do not recompute any of
   them in Phase-03.
3. Phase-03 may run only when participation, Phase-02 social-action Shadow, and
   its own explicit gate are all active for the existing allowlisted group.
4. Use the frozen role mapping exactly. Do not tune it after challenge output.
5. Reuse one Phase-02 action-realization helper for stance/detail. Do not copy the
   frozen mapping into a second module.
6. Preserve `addressee`, `topic`, `social_risk`, `fact_mode`, `continuity`,
   `confidence`, and `reasons` exactly. An `unclear` treatment preserves the whole
   brief exactly.
7. Store/export only fixed aggregate fields: observations, errors, production
   stratum, role, control/treatment mode, outcome, changed-field counts,
   before/after consistency, and bounded latency.
8. Never persist or expose message text, topic text, speaker aliases, source IDs,
   group IDs, URLs, prompts, replies, exception text, or treatment briefs.
9. Callback, clock, projection, aggregate, admin, or metrics failure must fail
   open for Phase-01, Phase-02, and the unchanged production path.
10. Do not call participation snapshot/decision builders, conversation-state
    resolution, prompt rendering, model, search, OCR, OneBot/QQ, filesystem,
    network, subprocess, queue, or generation from Phase-03.
11. Expose the fixed aggregate through authenticated admin state and
    dependency-free Prometheus metrics without group labels.
12. Provide deterministic reset and fixture-driven challenge tests covering
    aligned, discordant, observer, unclear, technical-answer, privacy, and
    fail-open paths.

## Privacy and Authorization

- Default is disabled.
- Enabling Phase-03 does not broaden the participation allowlist.
- No private `.env`, service restart, real-group opt-in, or live data collection
  is authorized.
- No raw disagreement review store is created.

## Acceptance Criteria

- The committed challenge fixture passes without modifying its cases or expected
  outcomes after implementation begins.
- Disabled or upstream-inactive paths receive no Phase-02 structured object.
- Eligible paths reuse exact Phase-01/02 objects and call no participation or
  conversation-state resolver a second time.
- Helper, banter-peer, and companion mismatches become their role action;
  matching actions remain exact; observer yields no eligible treatment; unclear
  remains byte-for-byte/equality identical.
- Only `mode`, `stance`, and `detail` can change, and only when the role remaps
  the action. Addressee and every protected field remain equal.
- Admin and Prometheus sentinel tests exclude all content and identifiers.
- Runtime probes prove no prompt, model, search, queue, or send call and preserve
  the exact production proactive object.
- Focused and adjacent tests pass. Repository-wide failures are reported
  honestly and independently attributed.
- A standalone implementation record, independent-check record, rollback point,
  and checkpoint completion record are written for this phase.

## Explicit Non-Goals

- No A5 participation change or production send gate.
- No change to the Phase-02 role/action diagnostic definition.
- No prompt or visible reply change.
- No generated-language naturalness or human-preference claim.
- No search, style learning, member mimicry, long-term profile, or Hermes
  dependency change.
- No real-chat capture or online rollout.

## Decision (ADR-lite)

**Context:** Phase-02 exposed a mechanically inconsistent role/action pair, but
changing `_reply_act_for()` would mix participation feature derivation and action
policy while reopening a frozen baseline.

**Decision:** Add a downstream, default-off reconciliation Shadow that consumes
the exact Phase-02 treatment. The role policy is isolated, observable, reversible,
and cannot own production behavior.

**Consequences:** The experiment can identify structural consistency gains with
one variable. It cannot establish that users prefer the resulting wording; that
requires a later language-realization phase after this gate passes.

## Next Gate

Only after the precommitted challenge, runtime integration, privacy checks,
fail-open checks, and independent review pass may a new phase compare language
realization. That later phase must freeze participation and reconciled action and
must remain non-sending until separately reviewed.
