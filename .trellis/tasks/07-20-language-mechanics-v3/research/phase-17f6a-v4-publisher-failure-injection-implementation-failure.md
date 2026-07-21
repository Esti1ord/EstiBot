# Phase-17F6A V4 publisher failure-injection implementation failure

## Failure decision

The first exact positive-allowlist run of the separate V4 fixture publisher tests retained one implementation-stage
failure:

```text
1 failed, 14 passed in 3.32s
```

This was a defect in the invented failure-injection harness. It was not a fixed publication attempt, did not use the
repository publication root, and did not create any tracked V4 fixture artifact.

## Goal, hypothesis, and scope

The test intended to prove that if publication of the content-free failure artifact itself fails after a durable
`attempt_started` receipt, the publisher stops with the final fixed code
`fixture_v4_publication:failure`, retains the receipt prefix, and does not create result or failure evidence.

The test supplied `_FaultPlan("failure")`. The implementation recognized that plan only inside the failure recorder,
but did not first trigger an earlier post-receipt error. The transaction therefore completed normally and pytest
correctly reported `DID NOT RAISE`.

## Baseline, variable, and condition

- Baseline: invented temporary-root successful publisher transaction.
- Variable: private implementation-test fault plan.
- Intended condition: render failure followed by failure-artifact writer failure.
- Observed condition: no primary failure was raised, so failure recording was never entered.
- Fixed repository condition: never invoked; `FIXED_PUBLICATION_AUTHORIZED` remained exact `False`.

## Authorized correction

The private invented-only fault plan now maps `stage="failure"` to an initial post-receipt render-stage failure. The
failure recorder then applies its existing synthetic failure-writer fault and returns only
`fixture_v4_publication:failure`.

The correction changed no public CLI shape, target path, receipt event, artifact bytes, source binding, owner identity,
authorization boolean, or production failure behavior. It only made the test-only composite fault reachable.

## Privacy, safety, observability, and rollback

- The run used pytest temporary directories and invented canonical payloads only.
- No v1/v2/v3 future partition, real chat, QQ identifier, prompt, URL, secret, or private runtime input was read.
- No model, runtime, search, QQ, network, thread, or fixed publication command ran.
- The only retained diagnostic is the aggregate pytest count and the content-free harness diagnosis above.
- Before commit, rollback is deletion of the private fault-plan correction and this record. After commit, retain this
  failure and supersede it only with a new implementation version; do not rewrite the negative history.

## Verification after correction

Exact command:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v4_fixture_publication.py
```

Corrected result:

```text
15 passed in 3.29s
```

## Known limitations and next gate

This correction proves only that the invented composite failure path is reachable and content-free. It does not prove
the fixed repository source preflight, authorize the fixed CLI, or create publication evidence.

```text
implementation failure retained = true
fixed publication attempted = false
fixed artifacts created = false
failure record commit = pending
failure record blob = pending
```
