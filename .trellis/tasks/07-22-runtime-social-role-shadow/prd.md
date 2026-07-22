# Runtime Social-Role Participation Shadow Integration

## Context

The calibrated group-chat participation protocol requires evidence beyond
synthetic offline fixtures. The repository already contains a deterministic A4
agent-state controller and a revised A5 social-role controller, but production
runtime does not import or execute either controller. The current production
proactive heuristic therefore remains the only sending policy.

The behavior baseline for this phase is commit `d2209f7`. Existing Git,
publisher, provenance, descriptor, and mount research is retained as historical
evidence but is outside this task.

## Goal

Connect A4 and the revised A5 social-role treatment to an explicitly enabled,
bounded runtime Shadow path. The Shadow path must compare decisions without
changing whether a message is queued, generated, searched, or sent.

## Hypothesis

On eligible non-direct group-chat windows, revised social-role resolution will
produce identifiable, content-safe decision disagreements relative to A4,
especially A4-speak/A5-silence interventions in observer-pressure windows and
A4-silence/A5-speak opportunities on safe implicit public-floor windows. This
phase does not claim that either disagreement is normatively correct without
later human or opt-in online evidence.

## Single Changed Variable

- Control: A4 agent-state decision at the frozen risk threshold `16`.
- Treatment: A5 with the same threshold and all A4 behavior retained, with only
  the revised social-role resolver enabled.
- Recent bot rejection remains disabled and false in this phase. It is a
  separate future variable and must not be inferred from generic negative text.
- Current production proactive scoring and all downstream behavior remain the
  operational control and are not replaced or clamped by either Shadow arm.

## Runtime Data Flow

```text
eligible non-direct group message
  -> existing bounded recent context
  -> ephemeral anonymized Participation CandidateInput
  -> one shared ParticipationSnapshot
  -> A4 control + revised-role-only A5 treatment
  -> aggregate content-free observer and Prometheus counters

existing proactive heuristic
  -> unchanged queue / generation / search / send path
```

## Requirements

1. Add a focused runtime-shadow adapter rather than placing conversion and
   aggregation logic directly in `runtime.py`.
2. Require explicit configuration and a non-empty allowlist before observing
   real group windows. Default state is disabled.
3. Build at most 16 ordered turns and at most 300 characters per turn from the
   existing in-memory context. Replace raw user/group identifiers with
   per-window opaque speaker aliases before constructing research types.
4. The adapter may use text transiently to derive the existing structured
   features, but it must not persist, log, return, or expose message text,
   prompts, URLs, user identifiers, group identifiers, speaker aliases, or
   unbounded errors.
5. Evaluate A4 and A5 from the same snapshot at risk threshold `16`. A5 must use
   `implicit_public_floor=true`, role enabled, and recent rejection disabled.
6. Record only fixed aggregate fields: observation/error counts, A4/A5 speak
   counts, the four agreement cells, production-heuristic alignment, social-role
   and fixed reason counts, A5 silence/addition interventions, reply-act and
   addressee disagreement, and bounded latency statistics.
7. Observer or metrics failures must fail open for the existing runtime path:
   production routing must receive the exact pre-Shadow proactive result.
8. Do not call a model, search provider, OCR, OneBot, filesystem persistence, or
   external network from the Shadow adapter.
9. Expose aggregate state through the authenticated admin state and
   dependency-free Prometheus metrics without group labels by default.
10. Provide a reset hook suitable for deterministic tests and operational
    rollback.

## Privacy and Safety Boundaries

- No raw chat capture or research dataset is created.
- No per-message Shadow journal record is emitted.
- No long-term user profile, relationship inference, or sentiment judge is
  introduced.
- The adapter is bounded in memory and does not persist across restart.
- Explicit allowlisted opt-in is mandatory even though exported evidence is
  aggregate-only.
- Disabling the feature or reverting the checkpoint restores the exact previous
  production behavior because Shadow never owns the send decision.

## Acceptance Criteria

- Disabled or non-allowlisted groups execute no participation decision.
- Enabled allowlisted windows execute A4 and A5 exactly once from one snapshot.
- Production proactive results are byte-for-byte/equality unchanged by Shadow
  success, invalid input, and injected observer failure.
- Tests cover anonymization, bounds, current-turn deduplication, fixed treatment
  configuration, all four agreement cells, privacy of admin/metrics output,
  fail-open behavior, and no outbound dependency calls.
- A deterministic replay reports the expected A4/A5 disagreements on authored
  synthetic windows and produces aggregate-only output.
- Focused tests, runtime privacy tests, metrics tests, compilation, and the
  repository test suite pass, subject only to already documented unrelated
  exclusions.
- A new standalone research record documents commands, fixture/replay data,
  results, limitations, rollback, and the exact checkpoint commit.

## Explicit Non-Goals

- A5 does not control production sending in this phase.
- No threshold, weight, feature phrase, role rule, or existing frozen fixture is
  tuned from Shadow observations.
- No recent-rejection detector is implemented.
- No prompt, ReplyBrief, language style, search behavior, or model routing is
  changed.
- Aggregate Shadow disagreement is not treated as proof of human preference or
  appropriate intervention.

## Next Gate

A later independent phase may consider an A5 sending gate only after opt-in
Shadow evidence has sufficient candidate coverage, stable latency, no privacy
leakage, and separately reviewed human or policy evidence for the observed
disagreement classes. Language realization remains a later independent
variable.
