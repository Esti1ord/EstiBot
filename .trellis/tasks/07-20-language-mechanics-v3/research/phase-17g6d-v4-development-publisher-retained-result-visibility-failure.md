# Phase-17G6D V4 development publisher retained-result visibility failure

## Failure decision, goal, and scope

Phase-17G6 final protocol review found that the private transaction could classify an existing result target as
`committed_without_receipt` merely because intended result bytes existed in memory. A result write、fsync、readback、
inode or validation failure could therefore expose intended bytes in a receipt-incomplete outcome when failure-artifact
preservation also stopped。

This standalone record preserves the incorrect visibility rule、its correction and focused regression evidence。Scope
is limited to the uncommitted G6 publisher source and invented-only test。No fixed artifact、evaluator source/test、
Trellis context or repository publication target was read or modified。

## Baseline, hypothesis, and variables

```text
Phase-17G5E anchor commit = 598f62122caa4239c1caf304fe2643f68af8fab5
Phase-17G5E anchor Git blob = 27c32c6f758bf3f55e2b8797079e49df5a0fbc53
pre-finding focused result = 20 passed in 0.29s
publisher fixed authorization = false
```

Hypothesis：receipt-incomplete result visibility must depend on completed create/write/fsync/readback/private-validation
state, not target existence or intended in-memory bytes。The constructor must also bind retained result bytes to the
result identities already present in the durable `evaluation_completed` and `result_intent` prefix。

Variables covered partial result write plus stopped failure preservation、completed result validation plus stopped
terminal/failure preservation, and same-prefix valid versus different valid canonical result bytes。Observed fields were
status、prefix length、artifact visibility and constructor acceptance。

## Failure mechanism and correction

The incorrect branch used result target existence plus non-None intended bytes to choose
`committed_without_receipt`。The correction adds private `result_available` state。It becomes true only after exact target
write/fsync/readback/inode checks and observed-byte result validation have completed：

```text
target absent -> absent
target exists but result_available is false -> partial
result_available is true -> committed_without_receipt
```

Incomplete result bytes are returned only in the final state。The immutable outcome constructor now recomputes retained
result identity and requires exact equality with both nonterminal receipt identity occurrences。Failure bytes remain
mutually exclusive and retain prefix-bound private validation。

## Tests, results, and observability

Three invented-only regressions prove identity binding、non-visibility after partial write, and visibility only after
completed target validation。The sole execution target remained：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
23 passed in 0.33s
```

No broad pytest、fixed publisher、fixture publisher、artifact regression or fixed reader was invoked。Tests used only
invented canonical bytes and temporary directories。No raw chat、private identifier、prompt、URL、secret or search
evidence was recorded。Public API、CLI、pending placeholders and false authorization are unchanged。

## Rollback, limitations, and next gate

Rollback before commit removes `result_available`、constructor identity binding and the three tests, returning to the
pre-G6D uncommitted state；this is not recommended because it restores synthetic visibility。No G6D commit exists yet；
the exact governing rollback point remains G5E above。

This proves invented temporary behavior only。Fixed execution and publisher source freeze remain unauthorized。The next
gate remains a separate post-commit independent G6 implementation check。
