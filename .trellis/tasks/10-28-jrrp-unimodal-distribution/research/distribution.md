# JRRP single-peak discrete distribution — 2026-10-28

## Goal and baseline

The user requested one peak exactly at 75, rare extreme scores, approximately
0.1% probability for 100 and approximately 1% combined for 1–5. They clarified
that these tail numbers are approximate, not exact constraints.

Baseline: `be5a57b765a4488c33ebc4d00a4f318a89b5bcae`. The old three-component
Gaussian mixture had secondary local peaks. Its rejection/rounding sampler is
replaced only in the JRRP score helper. Sign wording and category ranges stay
unchanged.

## Distribution and implementation

For each integer s in 0..100, use weight
`exp(-0.5 * ((s - 75) / sigma)**2)`, where sigma is 33 for s <= 75 and 10
otherwise. Normalize the 101 weights, then sample directly with Python's seeded
`Random.choices`. The seed remains `{day}:{user}:score`.

This is a discrete distribution, not a rounded continuous Gaussian. The weights
strictly increase up to 75 and strictly decrease thereafter; both sides meet at
the same peak without a mixture or endpoint pileup. The unequal widths allow
rare tails at unequal distances from 75 without fitting exact tail constraints.

Theoretical results from the sampler's probability table:

| Quantity | Probability |
| --- | --- |
| Score 75 (unique mode) | 1.8924256923% |
| Score 100 | 0.0831473820% |
| Scores 1–5 combined | 0.8786035010% |
| Score 0 | 0.1430179422% |
| Scores 95–100 combined | 0.9567810524% |

Mean score is 57.7151. A mode at 75 does not mean the average is 75. Finite
collections of draws can fluctuate and need not display a perfectly single-peak
histogram; the underlying probability table is strictly unimodal.

## Boundaries and rollback

`JRRP_DRAW_VERSION` remains `sign-v2`: existing daily records are neither cleared
nor recomputed, and no extra draw is allowed. New draws use the revised table.
No private records, model calls, credentials or outgoing chat messages are used
for evaluation or plotting. No dependencies are added to the project; plotting
uses the previously installed temporary matplotlib environment.

Rollback consists of restoring only the JRRP sampling change from the baseline
and restarting the bot when idle. Keep the daily state and draw version intact.
Do not reset the repository, which contains unrelated changes.

## Validation and artifacts

Command:

```sh
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-jrrp-unimodal-tests-20261028 tests/test_jrrp_module.py tests/test_handlers_module.py tests/test_persona_and_commands.py
```

Result: 61 passed, 0 failed/errors/skipped. Tests cover strict monotonicity,
normalization, approximate rare tails, every score's sampling interval and the
uniform endpoints, 100,000 invented seeds versus theoretical masses, and the
existing command/daily-lock behavior. `git diff --check` passed.

The plot uses `JRRP_SCORE_PROBABILITIES` directly and was visually reviewed:
`/tmp/qq-hermes-jrrp-unimodal-2026-10-28/jrrp-distribution.png`.
Its directory also contains the plotting script, SVG, probability CSV and JSON
summary. The earlier plot is preserved separately.

Deployment: restarted `qq-bot.service` after confirming zero queued/active/inflight
work and inactive memory organization. Post-restart health returned HTTP 200 and
the OneBot connection was restored. No live draw was issued.

No further distribution variable is planned without user feedback on this curve.
