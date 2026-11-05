# JRRP single smooth curve — 2026-11-05

## Final request and baseline

The user clarified that equal probability in 70–80 is not required; the entire
curve should be smooth. Numeric extreme-tail targets were already withdrawn.
Retain the earlier median-75 requirement, but remove the plateau entirely.
Deployed baseline: `d481762`. The intervening smooth-plateau candidate passed
tests but was superseded before commit/deployment; its separate report retains
that evidence without presenting it as a production result.

Only the JRRP probability table changes. Daily state, deterministic seeds,
grades, sign text, model routes and all conversation behavior remain unchanged.

## Implementation and reproducibility

Use one formula for all integer scores 0–100:
`weight(s) = exp(-0.5*((s-75.95733186001465)/15.0)**2)`; normalize once and use
the existing seeded sampler. There are no conditional score segments, amplitude
adjustments, flat-top intervals, rounding or endpoint clamping. The underlying
Gaussian is smooth at every point on the score interval.

The Gaussian location differs slightly from 75 to compensate for truncation at
100. Reproduce it by bisecting location on [75,100] for 64 iterations, evaluating
weights with sigma 15 at all 101 scores each time. If `sum(weights[:75])` exceeds
`sum(weights[76:])`, increase the lower bound to the midpoint; otherwise lower
the upper bound. The final midpoint is 75.95733186001465. Freeze this calibrated
constant, and retain the median test rather than adding a runtime optimizer.

The unique integer mode is **76**, while the probability median is **75**.
This satisfies the clarified midpoint requirement without claiming that mode,
mean and median must coincide on a truncated distribution.

## Exact results

| Quantity | Probability |
| --- | --- |
| Strictly below 75 | 48.6017705% |
| Exactly 75 | 2.7964590% |
| Strictly above 75 | 48.6017705% |
| Either side with half of 75 | 50% |
| Score 70 | 2.5897% |
| Score 76 (mode) | 2.8021% |
| Score 80 | 2.7022% |
| Exactly 100 | 0.7755640% |

Scores 70–80 gently rise then fall; they are neither equal nor sharply peaked.
Mean is 74.30455. `P(1)` remains small as a consequence of the chosen shape,
about 0.0000105922%, but is not an optimization target or a rejection rule.

## Validation and artifacts

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" \
  ./venv/bin/python -m pytest -q tests/test_jrrp_module.py \
  tests/test_handlers_module.py tests/test_persona_and_commands.py
```

**63 passed**, 4.78 seconds. Tests verify normalized positive probabilities,
one gentle summit, distinct weights across 70–80, monotone tails, maximum
adjacent/second differences, median half-mass, all exact sampler intervals,
100,000 invented seeds, endpoint reachability and daily-lock preservation.

The updated PNG/SVG/JSON are `logs/jrrp-distribution-current.*`. Each plotted
point is an actual sampler probability; no visual smoothing changes the apparent
distribution. Earlier candidate artifacts remain separately. No private history,
model calls, synthetic QQ messages or consumed daily draws enter validation.

## Rollout and rollback

Implementation commit: `c827d53`. Restarted the service at **2026-11-05
09:39:50 CST**, after queued/active/inflight work and pending RPCs reached zero.
Service active, automatic restarts zero, health `ok=true`, QQ online confirmed
with a fresh heartbeat, and connection event errors zero. The initial
post-restart journal contained no context timeout/busy/stall, traceback or ERROR
markers. No live draw was consumed for validation.

Rollback restores only the baseline probability-table change and restarts the
service when idle, without changing stored daily results or unrelated edits.
