# Phase-17D13 V3 context unauthorized fixed-read execution failure

## Failure decision

During publisher compatibility testing, a retained pre-publication failure occurred：the provenance-frozen Phase-17D
evaluator still exposed a directly callable fixed-development CLI. An obsolete lifecycle test invoked that valid shape,
causing the fixed manifest and development inputs to be read before publisher preflight/receipt authorization。

```text
failure_kind = unauthorized_fixed_development_read
evaluator source commit = b445b1b2665f7b6d28c924e8bf47b585490ead39
source label supplied by test = 1111111111111111111111111111111111111111
manifest fixed read = 1
development fixed read = 1
in-memory evaluator replay = 2
aggregate stdout result produced = true
receipt created = false
result target created = false
failure target created = false
selection operations = 0
final operations = 0
```

The command was reached indirectly by：

```text
tests/test_language_mechanics_v3_context_study.py::
  test_static_owner_has_no_future_fixture_or_runtime_capability
```

That test was authored before the evaluator provenance freeze and expected a valid CLI shape to remain locked. After the
four-constant freeze, `_implementation_ready()` became true, so the same test performed real fixed reads and returned
exit code 0 rather than the expected 2。

## Evidence boundary

The test command produced a canonical aggregate result on captured stdout. This record intentionally does not copy that
large output or any content-bearing input。The aggregate output showed the new construct gates, but it is unauthorized
evidence and must not be used as the official Phase-17D fixed result。

Repository state immediately after the failure：

```text
tests/fixtures/language_mechanics_v3_context_development_receipt.jsonl absent
tests/fixtures/language_mechanics_v3_context_development_mechanics.json absent
tests/fixtures/language_mechanics_v3_context_development_failure.json absent
```

The publisher temporary hostile suite completed 21/21 before the later compatibility failure. The combined command then
ended with two expected-lifecycle assertion failures：

- `_implementation_ready() is False` contradicted the frozen source；
- valid development CLI expected exit 2 but observed exit 0 after fixed reads。

## Root cause

The Phase-17D evaluator combined two capabilities that should have been separated：

1. pure scoring of already validated in-memory bytes；
2. ordinary fixed manifest/development filesystem loading and CLI execution。

The later receipt-first publisher could not prevent another caller or stale test from invoking capability 2 directly。
External source-label binding checked syntax and round-trip identity but was not an authorization capability；an arbitrary
valid lowercase label was enough to enter the fixed loader after readiness。

## Lifecycle consequence

The evaluator provenance source `b445b1b...` is spent for official Phase-17D fixed evidence. It must not be rerun,
relabelled or used by the new publisher。No official result can be created from the captured stdout, because：

- no durable attempt receipt preceded the reads；
- the supplied source label did not bind the actual executing commit；
- the fixed publisher/preflight identities were not frozen；
- publication target absence and exact-once state were not durably recorded before execution。

The absence of a result target does not make the read retryable。

## Required correction

A new standalone correction must：

1. remove fixed path/loading/CLI capability from the evaluator owner；
2. retain only pure `evaluate_partition_payload/bytes` and result validation in the evaluator；
3. make the publication owner the sole fixed manifest/development filesystem reader；
4. create and fsync `attempt_started` before either fixed input open；
5. read each fixed input once inside the publisher, then pass bytes to the pure evaluator；
6. bind the new evaluator source/blob and publisher source/blob independently；
7. statically and dynamically prove direct evaluator fixed reads are impossible；
8. create a new evaluator/publisher provenance identity and new official result identity；
9. retain this failure and the old `b445b1b...` source permanently。

The currently uncommitted publisher implementation cannot be frozen until it is changed from
`study.evaluate_development_files(...)` to publisher-owned exact reads followed by `study.evaluate_partition_bytes(...)`。

## Claims boundary

Allowed：

- a pre-receipt fixed development read occurred and was retained；
- the failure exposed a capability-ownership defect；
- selection/final remained untouched and no fixed result target exists。

Forbidden：

- the captured stdout is the official Phase-17D result；
- Phase-17D development passed or failed substantively；
- the same evaluator source may be rerun after adding a receipt；
- publisher exact-once lifecycle is complete。

## Authorization

This failure record authorizes only a new capability-separation protocol correction. Fixed development access remains
forbidden until new evaluator and publisher sources are separately implemented、checked、anchored、frozen and
preflighted。
