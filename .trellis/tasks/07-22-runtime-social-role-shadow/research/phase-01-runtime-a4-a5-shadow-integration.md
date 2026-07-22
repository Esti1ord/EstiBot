# Phase 01: Runtime A4/A5 Participation Shadow Integration

## Goal, hypothesis, and scope

This phase connects the frozen-threshold A4 agent-state controller and the
revised-role-only A5 controller to the real non-direct group-message routing
boundary. The hypothesis is that an opt-in runtime Shadow can measure both A5
silence interventions and A5 additions without changing the production
proactive heuristic, generation, search, queue, or send behavior.

This is a mechanics and observability checkpoint. It does not establish human
preference, real-world calibration, or permission for A5 to control sending.

## Baseline and single changed variable

- Operational baseline: the existing production proactive score and route
  result remain the sole input to `handlers.proactive_action_for_non_direct_reply`.
- Control arm: A4 agent-state at risk threshold `16`.
- Treatment arm: A5 at the same threshold, with role treatment enabled,
  `implicit_public_floor=true`, and recent-rejection treatment disabled.
- Single changed variable: revised immediate social-role resolution.
- Language realization, prompt construction, style learning, search, model
  routing, queue policy, and sending policy are unchanged.

## Runtime implementation

A new focused adapter in `qq_hermes_bridge/participation_shadow.py` owns:

1. explicit enablement plus a mandatory non-empty group allowlist;
2. a bounded transient window of at most 16 turns and 300 characters per turn;
3. removal of the already-cached current turn before window construction;
4. per-window replacement of source speaker identities with `pN`/`bot` aliases;
5. deterministic monotonic synthetic observation times because the current
   recent-context store has no trusted per-turn timestamps;
6. one shared `ParticipationSnapshot`, followed by exactly one A4 decision and
   one revised-role-only A5 decision;
7. fixed-size process-local aggregation and a deterministic reset hook.

The runtime calls the adapter only after both explicit gates pass. It ignores
the adapter return value and passes the original production result object to the
existing handler. This preserves production routing even if an injected or
faulty observer returns another object. Exceptions from allowlist checks,
candidate conversion, decisions, aggregation, or metrics are caught and reduced
to a fixed error count.

## Configuration and rollback

- `PARTICIPATION_SHADOW_ENABLED=false` by default.
- `PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS` is empty by default.
- Both settings are required before any recent context is copied into the
  adapter.
- Disabling either gate stops Shadow evaluation and context inspection.
- `PARTICIPATION_SHADOW.reset()` clears all process-local evidence for tests or
  operational rollback.
- Reverting this phase removes the adapter call; no stored research dataset or
  schema migration exists.

## Privacy, safety, and observability

The adapter uses text only transiently to call the already-existing structured
feature owner. It stores and exports only counts, fixed enums, booleans, and
bounded latency values. It never writes a per-window journal or returns text,
speaker aliases, source identifiers, group identifiers, timestamps, prompts,
URLs, or exception details.

The authenticated admin state now includes an aggregate
`participation_shadow` section. Prometheus exports fixed no-group-label counters
for observations, errors, speak decisions, agreement cells, production
alignment, roles, reasons, interventions, structured-decision disagreement, and
a bounded latency histogram.

The adapter does not import or call model, search, OCR, OneBot, QQ, network, or
filesystem-persistence owners. A runtime test replaces model, search, and send
entry points with failure probes and confirms the Shadow routing boundary does
not call them.

## Deterministic replay evidence

The focused authored replay contains two invented structural windows:

- one safe implicit public-floor help opportunity where A4 is silent and the
  revised A5 treatment speaks;
- one quote-bound observer-pressure opportunity where A4 speaks and A5 is
  silent with the fixed observer reason.

Replay aggregate:

| Field | Result |
|---|---:|
| Observations | 2 |
| A5 additions | 1 |
| A5 silence interventions | 1 |
| Revised helper roles | 1 |
| Revised observer roles | 1 |
| A4-silence/A5-speak cell | 1 |
| A4-speak/A5-silence cell | 1 |

This demonstrates that the runtime adapter can expose both directional
disagreement classes. It is authored synthetic evidence, not an estimate of
natural prevalence or appropriateness.

## Tests and commands

Focused implementation and adjacent regression command:

```bash
./venv/bin/python -m pytest \
  tests/test_participation_shadow.py \
  tests/test_metrics_module.py \
  tests/test_participation_module.py \
  tests/test_group_isolation_review.py \
  tests/test_admin_routes.py -q
```

Result: `130 passed in 6.73s`.

Compilation and diff validation:

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
git diff --check
```

Result: both passed.

Repository-wide test command:

```bash
GROUP_IDS=101,202 ./venv/bin/python -m pytest tests -q
```

Result: `2766 passed, 1 skipped, 18 failed in 387.78s`.

All 18 failures are in the pre-existing language-mechanics/provenance lane or
the existing whole-package subprocess-independence assertion. They concern
already-unlocked constants, missing historical research material, stale locked
entry expectations, and an existing package import; none names or exercises the
new Shadow module. The focused participation, routing, admin, and metrics suites
remain green. These negative results are retained and are not rewritten as a
full-suite pass.

## Known limitations

1. The runtime recent-context store has no per-turn timestamps, so this phase
   preserves order with synthetic monotonic times and does not estimate true
   inter-message gaps.
2. Recent bot rejection remains explicitly false; introducing a rejection
   detector would be a separate variable.
3. Same-topic bot response remains false because no approved bounded runtime
   owner exists for that inference.
4. Aggregate disagreement does not identify which arm is socially correct.
5. No raw contexts are retained, so disagreement review requires a separately
   governed opt-in research store in a later phase.
6. No real opt-in runtime observations have been collected at this checkpoint.

## Checkpoint and next gate

The independently reviewed implementation, tests, configuration, architecture
documentation, backend contracts, and phase records were committed by the main
session at:

```text
a18ef623ebf68f2e91674d7e3760bfdc32ec7a63
```

This is the exact rollback point for the Phase-01 behavior change. The later
record-only commit that stores this hash does not change runtime behavior.

The next gate is not A5 production control. First collect sufficient explicitly
opted-in Shadow coverage, confirm stable latency and zero privacy leakage, and
obtain separately reviewed human or policy evidence for both disagreement
classes. Only a new standalone phase may then test an A5 sending gate.
