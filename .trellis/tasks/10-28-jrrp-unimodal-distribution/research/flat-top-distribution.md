# JRRP balanced flat-top distribution — 2026-11-05

## Goal, baseline and scope

The user found the median-balanced single peak unnatural and requested equal
probabilities across scores 70–80 rather than a special spike at 75. Baseline:
`36fa9e1`, with implementation `4e61084`. Preserve the previous median-balanced
report and plot as evidence; this is a new probability-table adjustment.

Retain median 75, equal probability on both sides when half of `P(75)` is counted
on each, rare extremes, deterministic seeded draws and the daily lock. Only the
JRRP distribution changes; no model, dialogue, memory or budget variables.

## Implementation and tradeoff

Use weight 1 for every integer 70–80 inclusive, `exp((s-70)/8)` below 70, and
`exp(-0.5*((s-80)/6.4)**2)` above 80. Scale the lower outer tail by
`sum(raw[81:])/sum(raw[:70])` before normalization. The scale is about 1.00016046,
so balancing does not introduce a boundary spike. The symmetric plateau and
equal outer-tail masses preserve the median convention exactly.

This removes the previous amplitude jump rather than relocating it to 70 or 80.
The prior broad-low-side assumption is superseded by the flat-top request: scores
below 40 now have about 0.6743% probability, compared with 7.4075% previously.
Every integer score remains possible. Do not interpret a tiny probability as a
quota requiring that score to occur within any finite group history.

## Exact probability table results

| Quantity | Probability |
| --- | --- |
| Each individual score 70–80 | 3.8430709% |
| Entire plateau 70–80 | 42.2737797% |
| Strictly below 75 | 48.0784646% |
| Strictly above 75 | 48.0784646% |
| Either side with half of 75 | 50% |
| Exactly 1 | 0.00069017% |
| Exactly 100 | 0.02911387% |

Mean is 74.10852. The old `P(75)=4.993894%` drops to 3.843071%, equal to the
other ten plateau scores. No new exceptional center score is introduced.

## Tests and artifacts

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" \
  ./venv/bin/python -m pytest -q tests/test_jrrp_module.py \
  tests/test_handlers_module.py tests/test_persona_and_commands.py
```

Result: **62 passed**, 4.76 seconds. Assertions cover exactly equal plateau
probabilities, no higher external peak, strictly monotone tails, adjacent plateau
boundary ratios below 1.2, positive normalized mass, exact median balance, rare
extremes, every sampler interval and preservation of daily records. The fixed
100,000-seed comparison still agrees with the theoretical table; it no longer
requires every extremely rare score to appear in that finite sample. Exact
interval tests independently prove reachability for all 101 scores.

Updated plots directly use the sampler probability table:
`logs/jrrp-distribution-current.png`, `.svg`, and `.json`. Previous artifacts
remain as `jrrp-distribution-before-plateau.*`. Plotting uses installed system
Cairo; no project dependency, private history or live draw is needed.

## Deployment, safety and rollback

Keep `sign-v2`, score seed, grades and sign text unchanged. Existing results are
not recalculated and users do not receive another daily draw. No private records,
model requests or synthetic QQ messages are used for validation.

Implementation commit: `d481762`. Restarted the service at 2026-11-05 09:32:27
CST after queues, active workers, inflight replies and pending RPCs reached zero.
Health was `ok=true`, QQ was connected/online with a fresh heartbeat, automatic
restart and event-error counts were zero, and the initial journal had no context
timeout/busy/stall, traceback or ERROR markers. No live draw was issued.
The user's subsequent smoothness request supersedes this shape in a separate
report, preserving these results as the tested/deployed baseline.

Rollback restores only the baseline probability-table change and
restarts the service when idle, preserving daily state and unrelated edits.
