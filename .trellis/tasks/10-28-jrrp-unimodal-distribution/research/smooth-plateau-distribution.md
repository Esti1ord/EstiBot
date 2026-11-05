# JRRP smooth plateau distribution — 2026-11-05

## Goal and baseline

The user requested further smoothing of the entire curve and explicitly dropped
numerical rare-extreme requirements for 1 and 100. Retain the prior requests for
equal probabilities at 70–80 and a probability midpoint at 75. Baseline source:
`d481762`, deployed at 09:32:27 CST. Preserve its report and observations.

Change only the JRRP probability table. No dialogue, provider, memory or budget
variables are involved. Daily seeds, state version, grading and sign text remain
unchanged; existing draws must not be erased or recomputed.

## Construction and reproducibility

Use raw weight 1 across 70–80 inclusive, a Gaussian tail centered at 70 with
sigma 12 below 70, and a Gaussian tail centered at 80 with sigma
14.005324153043446 above 80. Both tails reach weight 1 with zero first derivative
at the plateau. The underlying piecewise curve is C1; its second derivatives at
the joins differ, so it is not claimed to be infinitely differentiable.

Instead of rescaling one side's amplitude, solve the high-side width for equal
discrete outer-tail sums. Reproduce the paired width with this standard-library
calculation (no production state or model requests):

```python
import math
target = sum(math.exp(-0.5 * (d / 12.0)**2) for d in range(1, 71))
low, high = 0.01, 100.0
for _ in range(64):
    mid = (low + high) / 2
    mass = sum(math.exp(-0.5 * (d / mid)**2) for d in range(1, 21))
    if mass < target:
        low = mid
    else:
        high = mid
print((low + high) / 2)
```

Freeze the computed width directly in the small probability-table definition;
do not add a runtime optimizer or dependency. The exact half-mass regression
guards the paired constants. Normalize once and retain seeded `Random.choices`.

## Results and limits

| Quantity | Probability |
| --- | --- |
| Each score 70–80 | 2.4950387% |
| Entire plateau 70–80 | 27.4454253% |
| Strictly below / strictly above 75 | 48.7524807% each |
| Either side with half of 75 | 50% |
| Exactly 1 | 0.0000001651% |
| Exactly 100 | 0.9000290% |

Mean is 74.62496. Numeric tail constraints are no longer enforced. The lower
extreme happens to remain very rare under this shape, while the high endpoint
becomes more common; neither is clamped. Median 75 does not require mean 75 or
equal probabilities at endpoints with very different distances from the center.

Maximum adjacent probability change is 0.00125825 (0.125825 percentage points).
Changes at the plateau edges are below 0.000087. Maximum second difference is
0.00017118. Compared with the previous exponential low tail, the plateau no
longer has a visible slope corner. Lines in the plot connect actual discrete
probabilities, rather than smoothing an unchanged sampler after the fact.

## Validation and artifacts

Under the project-local SQLite runtime, run:

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" \
  ./venv/bin/python -m pytest -q tests/test_jrrp_module.py \
  tests/test_handlers_module.py tests/test_persona_and_commands.py
```

Result: **63 passed**, 4.75 seconds. Tests check the plateau, monotone tails,
edge ratios below 1.01, adjacent and second-difference bounds, balanced halves,
positive endpoints, every sampling interval, 100,000 invented seeds and daily
state preservation. New plots/table: `logs/jrrp-distribution-current.{png,svg,json}`;
previous artifacts remain under `jrrp-distribution-before-smoothing.*`.
Plotting uses installed system Cairo and does not add a project dependency.

## Deployment and rollback

**Not deployed.** Before commit or restart, the user clarified that equal
probabilities were no longer required and the entire curve should be smooth.
This tested candidate is retained as superseded evidence, not a deployed result.
The final single-curve design has its own report. No live draw, private record
replay, model probe or synthetic QQ message was used for validation.
