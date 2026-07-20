# Phase-17D14 V3 context filesystem-capability separation protocol correction

## Correction decision

The retained failure commit `14eddbd` proves that a provenance-ready evaluator with its own fixed loader can bypass a
later receipt-first publisher. The source `b445b1b2665f7b6d28c924e8bf47b585490ead39` is spent and may not produce
official Phase-17D evidence。

This correction freezes a new capability topology before any official receipt/result/failure target exists：

```text
pure evaluator: bytes/object -> aggregate result only
publisher: durable receipt -> fixed reads -> pure evaluator -> result/failure publication
```

## One、new source identity

The next evaluator source is a new versioned evidence owner even though its language constructs remain unchanged. It
retains：

- result/candidate schemas and signature domains；
- typed context/support metrics；
- legacy/non-fragment/fragment ablations；
- bootstrap、LOO and development gates；
- fixed input identity verification for caller-supplied bytes。

It removes all ordinary filesystem capability and therefore obtains a new source/blob identity before publisher freeze。

## Two、pure evaluator public API

Corrected public API order：

```text
LanguageMechanicsV3ContextStudyError
ContextCandidateScore
PartitionEvaluation
evaluate_partition_payload
evaluate_partition_bytes
render_result_bytes
validate_result_bytes
```

The following must be removed：

```text
FIXED_DEVELOPMENT_RESULT_PATH
load_development_bytes
evaluate_development_files
main
argparse / Path / os / stat / sys filesystem or CLI imports
```

The pure owner accepts no path、loader、callback、repository root、partition locator or CLI argument。It can verify that
supplied bytes equal fixed manifest/development identities, but it cannot obtain those bytes itself。

Static and dynamic tests must prove：

- no `open/stat/lstat/read/pathlib` filesystem operation is reachable；
- no `__main__` entry or CLI exists；
- old `b445...` source remains referenced only as retained failure provenance；
- selection/final basenames remain absent；
- invented/fixed-byte pure replay stays deterministic。

## Three、publisher becomes sole fixed reader

The publication owner keeps the paths frozen in Phase-17D11 and adds exact fixed-read helpers for only：

```text
tests/fixtures/language_mechanics_v3_manifest.json
tests/fixtures/language_mechanics_v3_development.json
```

Its successful order becomes：

```text
receipt attempt_started durable
  -> read manifest exactly once
  -> read development exactly once
  -> call pure evaluate_partition_bytes twice on the same in-memory bytes
  -> require byte-identical result
  -> evaluation_completed
  -> result_intent
  -> result create/readback/validation
  -> result_committed
```

Publisher cannot call `study.load_development_bytes` or `study.evaluate_development_files` because those APIs no longer
exist。

## Four、dual source binding

Receipt/failure top-level `source_commit` is the externally supplied publisher provenance-freeze commit。

Official context result top-level `source_commit` is the separately frozen pure evaluator source commit, embedded as a
prior identity in the publisher after evaluator freeze。The publisher calls：

```text
study.evaluate_partition_bytes(
  development_bytes,
  manifest_bytes,
  binding=development/context_applicability_probe,
  source_commit=<pure evaluator freeze commit>,
)
```

Receipt `attempt_started` and `evaluation_completed` bind both：

```text
publisher external source label
pure evaluator freeze commit/blob/test/anchor
```

No source embeds its own commit hash。Preflight independently compares repository commits to both labels。

## Five、result replay and execution counts

Because `evaluate_partition_bytes` already performs two internal core evaluations, the publisher calls it once on one
authorized in-memory payload and records：

```text
fixed manifest opens/reads/decodes = 1/1/1
fixed development opens/reads/decodes = 1/1/1
pure evaluator wrapper calls = 1
internal deterministic core evaluations = 2
selection/final operations = 0
```

The earlier Phase-17D11 wording “call pure evaluator twice” is corrected to one wrapper call with the evaluator's own
two-run deterministic replay, preventing duplicated fixed mechanics execution while preserving byte identity evidence。

## Six、test correction

Corrected tests must：

1. remove/deselect old pre-freeze loader/CLI assertions from active pure-evaluator suites without editing the frozen
   historical test blob；
2. add a new pure-capability test file or corrected test version proving no filesystem owner remains；
3. make temporary publisher tests inject manifest/development bytes or one result factory only through private seams；
4. prove `attempt_started` is durable before publisher fixed-read helpers are called；
5. spy `os.open/os.read` and require only receipt plus manifest/development/result/failure allowlisted operations；
6. prove a pre-existing receipt prevents both fixed input reads；
7. prove evaluator import/default use performs zero filesystem operations；
8. retain the unauthorized read failure record and b445 spent-source assertion。

## Seven、corrected commit sequence

```text
1. capability-separation correction commit
2. correction documentation anchor
3. pure evaluator correction + tests commit
4. pure evaluator independent check + anchor
5. pure evaluator constants-only provenance freeze
6. publisher implementation corrected to own fixed reads
7. publisher independent check + anchor
8. publisher constants-only provenance freeze
9. dual-source fixed preflight
10. one fixed publisher transaction
```

The current uncommitted publisher source/test are implementation work under Phase-17D11, but may not be committed until
they are corrected to the topology above。

## Eight、authorization boundary

Until this correction and anchor are committed：

```text
pure evaluator correction authorized = false
publisher implementation commit authorized = false
fixed receipt/input/result/failure authorized = false
selection authorized = false
final authorized = false
```

No captured stdout from the spent source may be converted into an artifact or used to select thresholds。
