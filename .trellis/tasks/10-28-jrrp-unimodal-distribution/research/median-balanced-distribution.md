# JRRP median-balanced discrete distribution — 2026-11-05

## Goal, baseline and variable

The user clarified that 75 should divide probability into equal halves, not
merely be the mode, and that extreme scores such as 1 and 100 should be very
rare. Baseline source commit: `bcbde42`. The prior 33/10 split Gaussian has
76.5367% on the lower side and 23.4633% on the upper side when each receives
half of the mass at 75. Preserve the previous report as historical evidence.

This phase changes only the JRRP probability table. It is a command distribution
adjustment, not a dialogue, provider, memory or participation experiment.

## Discrete interpretation and implementation

An integer score of 75 has positive probability. Therefore strict lower/upper
sides cannot each have 50% while retaining 75 as an outcome. Use the explicitly
stated convention `P(score<75) + P(75)/2 = P(score>75) + P(75)/2 = 0.5`.
75 is both the unique median and unique mode.

Keep the existing seeded `Random.choices` sampler. Compute raw split-Gaussian
weights with standard deviations 25 below 75 and 8 at/above 75, multiply only
the lower-side weights by `sum(raw[76:])/sum(raw[:75])`, and normalize once.
This retains a broad low-score side while balancing its total mass against the
shorter high-score side. The amplitude changes at the center; do not falsely
render it as a smooth continuous density. No endpoint clamping or rejection.

The broader-low-side option was recommended and used after the optional shape
question received no answer during the waiting period. This assumption remains
open to user correction; it is not a claim that the user selected that option.

## Exact probabilities

| Quantity | Probability |
| --- | --- |
| Strictly below 75 | 47.503053% |
| Exactly 75 | 4.993894% |
| Strictly above 75 | 47.503053% |
| Either side with half of 75 | 50% |
| Exactly 1 | 0.0193316% |
| Exactly 100 | 0.0378321% |
| Scores 1–5 combined | 0.123519% |
| Strictly below 40 | 7.407452% |

Mean score is 68.62045; equal probability on either side does not imply mean 75
because the lower range is wider. The latest rare-extremes requirement supersedes
the older approximate 1% combined target for scores 1–5. Finite samples need not
have precisely equal halves; no quota or cross-user draw coupling is introduced.

## Validation and boundaries

Under the project-local patched SQLite runtime:

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" \
  ./venv/bin/python -m pytest -q tests/test_jrrp_module.py \
  tests/test_handlers_module.py tests/test_persona_and_commands.py
```

Result: **62 passed**, 4.87 seconds. Includes exact half-mass and unique median,
positive normalized weights, unique mode, rare endpoints, all sampling intervals,
100,000 invented seeds, and preservation of existing daily results/locks. Scoped
whitespace checks passed. Plots are generated from the actual probability table,
using the already installed system Cairo library without project dependencies:
`logs/jrrp-distribution-current.png` and `.svg`, with a companion JSON table.
The preceding artifacts are retained as `jrrp-distribution-before-median.*`.

The `sign-v2` state version, seed, grading and sign text stay unchanged. No daily
results are deleted, rewritten or redrawn. Tests/plotting use no private records,
model requests or outgoing QQ messages. Unrelated worktree edits are preserved.

## Rollout and rollback

Implementation commit: `4e61084`. Restarted `qq-bot.service` at
**2026-11-05 09:27:52 CST**, after queue, active workers, inflight replies and
pending RPCs drained to zero. Service is active with no automatic restarts;
health returned `ok=true`, QQ online was confirmed by a fresh heartbeat, and
connection event errors remained zero. No context timeout/busy/stall, traceback
or ERROR markers appeared in the initial post-restart journal. No live JRRP draw
was issued for validation, so no user's daily opportunity was consumed.

Rollback restores only the probability-table change from the baseline and
restarts the service when idle; keep daily state and its version intact.
Further shape tuning requires user feedback rather than an unrelated variable.
