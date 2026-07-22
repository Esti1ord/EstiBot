# Phase-17G11A V4 development publication attempt-input binding audit failure

## Failure decision, goal, and scope

Phase-17G11 unique publication-result evidence audit stopped on its first and only artifact-validation run。The publisher
had already been invoked exactly once outside this phase and reported：

```text
CLI stdout = development_publication_passed
CLI exit = 0
publisher source label = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
```

Publisher source `328a29e...` was permanently spent before this audit。This phase did not import、call、execute or open the
current publisher or study source。It did not read manifest/development、selection/final artifacts、the spent fixture
publisher、a historical reader or artifact regression。

The audit goal was to validate the exact terminal receipt and actual mechanics-result bytes once, using only standard
library code、the canonical V2 owner and schema/domain literals from committed protocol/G5C/G10 evidence。The run stopped
at a checker assertion that required two differently scoped input-identity projections to be whole-dictionary equal。
Protocol-only review classifies that assertion as an overconstrained checker oracle, not an artifact finding。No G11
success record was created because the one-shot process stopped before later gates and cannot be rerun。

## Frozen baseline and disclosures

```text
reviewed preflight HEAD = e79296a1b9b97ebf7bd8ca831b6971f9fea7aa75
publication CLI source argument = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
publisher transaction-local claim = retained
session spent fixture-publisher source open/scan = at least 1
G10A1 fixed worktree content open/hash = unknown, not proven zero
session-global first-ever read-after-receipt claim = unavailable
```

The publisher receipt counters, where validated, describe only publisher-transaction-local operations。They do not
classify earlier shell、Git、preflight or G10A1 activity and do not convert G10A1 unknown into zero。

## One-shot read and validator topology

One read-only Python process performed the only authorized artifact access：

```text
receipt opens/reads = 1 / 1
mechanics result opens/reads = 1 / 1
failure basename lstat = 1, absent
manifest/development opens/reads = 0 / 0
current publisher/study imports/calls/source opens = 0
fixture publisher/historical reader/artifact regression = 0
selection/final/future access = 0
```

Each output was opened relative to one stable fixtures-directory fd with no-follow semantics。Each regular file was
checked for mode `0644`、single link、positive size and directory-entry/fd inode equality, then consumed by exactly one
`os.read` call。No second read、retry、repair、rewrite、rename、delete or replacement occurred。

The process imported only `qq_hermes_bridge.language_mechanics_v2_canonical` from project code。Publisher and study
modules were asserted absent from `sys.modules` before artifact validation。

## Checks completed before the stop point

The following checks passed before the binding failure：

- failure basename was absent；
- receipt and mechanics result were regular、single-link、mode-0644 files with stable inode/size during their single read；
- receipt had exactly four canonical LF-terminated events in order
  `attempt_started -> evaluation_completed -> result_intent -> result_committed`；
- every receipt event had the exact root/detail keys、publisher source label、sequence、previous-line SHA-256、event
  SHA-256 and canonical domain signature；
- mechanics result had the exact root key set、development schema/binding、evaluator source label and canonical domain
  signature；
- actual mechanics-result bytes identity was recomputed in memory and matched all three receipt result-identity
  occurrences；
- attempt count、execution count、requested modes/flags、initial target absence and publisher/evaluator labels were exact；
- cumulative operation counts through the terminal event matched manifest/development `1/1/1` each、wrapper `1`、core
  `2`、result create/write/fsync/readback/validation `1/1/1/1/1` and all failure operations `0`；
- receipt/result zero-count and false-claim maps matched the committed exact-zero/exact-false surfaces；
- the evaluation-completed summary reported gate count `24` and development advancement `true`；
- the result's manifest/development input-identity entries each had the exact structural key set and valid aggregate
  bytes/hash/blob/schema/signature shapes。

These passed checks do not authorize a terminal success conclusion because the next required binding failed。

## Exact failure and checker classification

The validator then compared：

```text
attempt_started.details.expected_input_identities
signed mechanics result root input_identities
```

The exact dictionary equality assertion failed。The emitted bounded error was：

```text
G11_VALIDATION_FAILED:attempt_input_binding
```

No raw identity values、input bytes、fixture text、candidate text or mechanics payload were printed or recorded。

## Protocol-only classification: checker oracle overconstraint

Committed Phase-17G、G5C and G7 evidence distinguishes the two projections by key set and semantics：

```text
attempt_started.details.expected_input_identities role key set
  bytes
  sha256
  git_blob

signed result root input_identities role key set
  bytes
  sha256
  git_blob
  schema
  replay_signature_sha256
```

The attempt projection is the pre-read literal expected identity frozen by Phase-17G §1.2。Its semantics are expected
file size、SHA-256 and Git blob, fixed before filesystem observation。The result projection is the post-admission observed
identity frozen by Phase-17G §9.1。It additionally records the admitted canonical schema and replay signature obtained
from actual bytes。

The three shared field names must bind the same authorized input identity under their respective validators, but the
protocol does not require the two differently shaped role maps to be whole-dictionary equal。Phase-17G describes
`attempt_started` as binding literal expected identities and `evaluation_completed` as binding observed input identities。
G5C's explicit equality requirements apply to actual mechanics-result identity across
`evaluation_completed.result_identity`、`result_intent.result_identity` and `result_committed.result_identity`；they do
not add expected-input/result-input map equality。G7 requires full evaluator replay with real manifest/development bytes
before `evaluation_completed`, likewise without collapsing expected and observed projections into one key set。

Therefore：

```text
checker-oracle overconstraint = true
artifact finding = false
receipt/result invalidity established by this assertion = false
```

The original one-shot stop remains valid operationally：once the checker exited, the artifacts could not be reopened to
resume the unreached gates。This classification corrects the oracle interpretation without retroactively claiming that
the remaining checks ran or that G11 success evidence is complete。

## Checks not reached

The process stopped before independently completing：

- `evaluation_completed.input_identities` equality with the signed result root；
- exact protocol/fixture governance map validation；
- condition/soft/hard/support/contrast/ablation/length order checks；
- A0～A6 availability algebra and aggregate-section SHA-256 summary；
- the complete 24-key gate map and `24/24` terminal claim；
- inventory-digest shape、schedule literals、aggregate privacy traversal and final sanitized summary output；
- exact receipt/result identities for a G11 success record。

No claim is made that these unreached checks passed or failed。

## Privacy, safety, observability, and preservation

```text
artifact mutations = 0
artifact deletions/replacements/retries = 0
failure artifact creations = 0
G11 success document/context rows = 0
staged publication artifacts = 0
raw chat/private input reads = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

The audit output contained only one fixed failure code。This record contains aggregate labels、counts and committed Git
identities only；it contains no raw chat、private identifier、prompt、URL、secret、input identity value、artifact bytes、
candidate/fixture text、search evidence or model output。

## Rollback, stopping rule, and next gate

The receipt and mechanics result remain exactly as produced by the unique publisher invocation。They must not be
reopened、rewritten、deleted、replaced or used for a second publication attempt。Publisher source `328a29e...` remains
permanently spent。

The planned Phase-17G11 success record、two context rows、five-path staging set and Phase-17G12 gate remain blocked because
the one-shot process did not reach the remaining aggregate/gate/privacy checks。The next allowed work is a separate
documentation correction for the G11 audit oracle and a recovery decision based only on already retained bounded
validation evidence；it must not reread the output artifacts or replay the evaluator。

```text
Phase-17G11 one-shot audit execution = stopped at overconstrained attempt-input checker
checker-oracle overconstraint = true
artifact finding = false
publisher retry = forbidden
artifact reread = forbidden
Phase-17G12 = unauthorized
failure record commit/blob = pending
```
