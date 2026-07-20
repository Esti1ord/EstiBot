# Phase-17D24 V3 context fixed publication preflight

## Preflight decision

One and only one official fixed publisher transaction is authorized after this preflight commit：

```text
publisher source label = a5f7877292c3a010418228f29c08676165c9b335
publisher owner blob = 5683dbd9bccb810f7c3503887d96d0913ba5ac94
pure evaluator source = 7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954
pure evaluator owner blob = ba480fe6654636f0ffc81edc33f20399164ed127
official transaction count authorized = 1
retry authorized = false
```

## Historical failure retention

The unauthorized pre-receipt read failure commit `14eddbd` and spent source
`b445b1b2665f7b6d28c924e8bf47b585490ead39` remain immutable。The official result must use pure evaluator source
`7b9cd4e...`; no captured stdout or bytes from the spent source may be reused。

## Source checks

Publisher freeze relative to implementation `2d9bc48...` is exactly four additions / four deletions for prior identity
constants。Pure evaluator freeze relative to pure implementation `6902e68...` is likewise exactly four prior-identity
replacements。

The publisher embeds the exact pure evaluator freeze commit/blob/test and the unauthorized-read failure identity. The
pure evaluator has no filesystem、path or CLI owner。

## Fixed target absence

Immediately before this preflight commit：

```text
tests/fixtures/language_mechanics_v3_context_development_receipt.jsonl absent
tests/fixtures/language_mechanics_v3_context_development_mechanics.json absent
tests/fixtures/language_mechanics_v3_context_development_failure.json absent
```

If any target exists when the fixed command starts, the command must fail before fixed manifest/development reads and
must not mutate the existing target。

## Fixed input identities

Publisher `attempt_started` must bind the already frozen manifest/development identities：

```text
manifest bytes = 11106
manifest SHA-256 = 7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4
manifest Git blob = 3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8

development bytes = 724479
development SHA-256 = 6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab
development Git blob = 892718012dcc2ca3079842e74aeb0004f66c5769
```

Receipt sequence 0 must be created、fsynced and read back before either fixed input open。

## Verification before authorization

```text
publisher + pure evaluator provenance-aware = 24 passed, 3 lifecycle deselected
publisher py_compile = passed
pure evaluator py_compile = passed
Trellis = 65 / 65 valid
git diff --check = passed
official target absence = true
```

The deselections are frozen pre-freeze tests that would invoke a live fixed entry. They are not part of the official
transaction suite。

## Exact authorized command

```text
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v3_context_publication \
  --execute \
  --source-commit a5f7877292c3a010418228f29c08676165c9b335
```

No other source label、CLI option、working directory、output target、fault、retry or helper command is authorized。

## Expected retained outcome

The transaction must retain one of：

```text
success: four-event terminal result_committed receipt + result, failure absent
failure: terminal/incomplete receipt + signed failure, result absent/partial/committed_without_receipt
```

Any valid mechanics false gate remains a result, not an execution failure。After the command, both publisher and pure
evaluator source versions are spent regardless of outcome。

Selection/final remain unauthorized until committed result evidence and completion audit prove every development gate
true。
