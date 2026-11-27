# JRRP approximate tail probabilities — 2026-10-22

## Goal and scope

The user requests roughly 5% probability for scores 0–10, 5% for 95–100,
and 0.1% for exactly 100. Approximate proportions suffice. Change only Gaussian
mixture parameters; retain the main mode near 75, daily deterministic behavior,
grading, wording and delivery. This is a bounded command-distribution adjustment,
not a group participation or language experiment.

## Baseline and implementation

Components use `(weight, mean, standard deviation)`:

- Before: `(0.70, 75, 8)`, `(0.20, 65, 18)`, `(0.10, 45, 22)`.
- After: `(0.45, 75, 8)`, `(0.45, 25, 32)`, `(0.10, 94, 2.5)`.

Retain component selection, rejection of samples outside `[0,100]`, integer
rounding, the 64-attempt bound and fallback 75. No endpoint clamping. The daily
state version stays `sign-v2`; existing records return the already-drawn response
without resampling or rewriting. No state migration or deletion.

For mixture CDF F, accepted mass is `F(100)-F(0)`. Divide masses on `[0,10.5]`,
`[94.5,100]` and `[99.5,100]` by accepted mass for the respective rounded tails.
New probabilities are 5.4150%, 5.1976%, and 0.0945324%; previous probabilities
were approximately 0.4052%, 1.0181%, and 0.0535%. The global density mode remains
75. Rejection exhaustion has probability approximately `8.1e-64`.

## Validation

CDF-based assertions account for truncation and rounding. Fixed-seed sampling
over 100,000 synthetic seeds checks approximate tails, rare exact-100 outcomes,
the main mode and endpoint behavior. A regression test preserves an existing
daily draw and prohibits a repeat. No live chat messages or model API calls.

Command:

```bash
./venv/bin/python -m pytest -q tests/test_jrrp_module.py tests/test_handlers_module.py tests/test_persona_and_commands.py -k 'jrrp or sign or score or command_action'
```

Result: **43 passed, 17 deselected**, 1.95 seconds. Scoped `git diff --check`
passed. Small real samples need not match the long-run percentages.

## Rollback and boundaries

Entry snapshot: `backups/jrrp-tails-20261022-170550/`, including original source,
tests, quality specification, manifest and probability calculations. Restore only
this adjustment's hunks or the previous component tuple, preserving unrelated
work. The worktree was already dirty; no commit was made. No changes to chat
archives, prompts, model routing, account login, online permissions or billing.
Further tuning requires observed need or another user request.

## Deployment verification

Restarted only `qq-bot.service` at **17:10:26 Asia/Shanghai** on October 22,
after confirming zero queued/active/inflight work, zero pending RPC and no active
memory organization. At **17:11:34**, health was ok, QQ connected and confirmed
online with a fresh heartbeat, zero pending RPC and zero event errors. NapCat
and the model proxy were not restarted. The focused suite was also rerun:
**43 passed, 17 deselected**, 2.03 seconds.
