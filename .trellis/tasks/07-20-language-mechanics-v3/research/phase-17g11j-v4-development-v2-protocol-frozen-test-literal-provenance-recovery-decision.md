# Phase-17G11J V4 development V2 protocol frozen-test literal provenance recovery decision

## Decision

Phase-17G11I is a pre-fixed-access documentation failure, not a V2 verifier execution failure。It created no V2 protocol
candidate、owner、test、source freeze、preflight or fixed-output read。Under the rollback topology selected by G11F and
anchored by G11H, one standalone pre-access provenance correction remains possible without creating a new verifier
version or weakening the retained G11A/G11E terminal failures。

This decision conditionally selects one narrow path：after this G11J decision, a separate independent check and a
separate documentation anchor are committed, exactly one frozen-test-literal provenance extraction may read the two
exact pre-publication focused-test Git blobs named below。It may extract only self-contained serialized-contract literals
needed to close the five G11I provenance gaps。

```text
frozen-test-literal provenance route = conditionally selected
current test-content read authority = false
authority after G11J independent check + anchor = one extraction process only
implementation-source read authority = false
artifact/fixed-input read authority = false
worktree-test read authority = false
```

If the two exact test blobs do not contain complete, literal, non-derived provenance for every blocking group, the
extraction must fail closed and the V2 route must be abandoned。No publisher/evaluator source、artifact、fixed-input or
broader test fallback is authorized。

## Goal, hypothesis, and scope

Goal：

```text
determine whether missing inherited serialized literals can be recovered from already frozen, independently checked,
pre-publication test evidence without consulting implementation source, worktree tests or immutable output artifacts
```

Hypothesis：

```text
a frozen test literal may serve as supplemental protocol provenance only when its exact path/blob/lineage was committed
before publication, its tests were invented-only and fixed-output blind, and a one-shot extractor admits only complete
self-contained AST literals rather than runtime/source-derived expectations
```

This phase changes only one research decision document。It does not read source/test content、context、receipt/result/
failure、manifest/development、publisher/study/spent source、selection/final or any runtime artifact。It does not create
or edit the requested V2 protocol。

## Committed baseline and rollback status

```text
G11F versioned-recovery decision commit = 4d2f32cf0c02a37b923eee440d89f42a5433ccb4
G11F document Git blob = f98ddeb6c3e95e2705db060cbb6b8d5692569613
G11G independent-check commit = 868da2ebdb6a8b22bd29721c1d4a1d2325037fb9
G11G document Git blob = a0f99cbe433552a817d1639ef1a51a0f3c641ea1
G11H decision-anchor commit = 30803943446e379c1381cd5ceeb21941a63c04cc
G11H document Git blob = 2c3cdb6375dec38257c3a9217044faca9d0be29d

G11I literal-provenance failure commit = 9de782648181ccdfa4e49e5e3278deac75e6198d
G11I document Git blob = 45b62808ac6650e9c72f6ba245ba4638563c17f9
```

G11I followed G11H's fail-closed rule。It inspected committed research provenance only and found five missing inherited
literal groups。It performed zero fixed-output、fixed-input、source or test-content reads。No V2 runtime or one-shot fixed
authority was created or consumed。

The exact rollback point therefore remains committed G11H plus retained G11I failure。A standalone pre-access correction
is compatible with G11F because it repairs protocol provenance before owner implementation and fixed access。It is not a
G11D retry、not a V3 verifier and not automatic verifier-version erosion。

## Blocking groups inherited from G11I

Any future extraction must close all five groups exactly：

1. built-in type and value of every inherited `schema_version` field；
2. exact serialized type/key/value shapes of receipt `requested_mode`、`requested_flags` and
   `initial_target_absence`；
3. complete nested built-in key/type/order contracts for `condition_metrics`、`typed_support`、`contrasts`、
   `bootstrap`、`leave_one_group_out`、`negative_controls`、`silence` and `schedules`；
4. exact aggregate-fingerprint and audit section-hash preimage/list/framing/comparison contract；
5. exact serialized `schedules` root/nested shape and frozen literal placement。

Recovering four groups and guessing the fifth is failure。A field name、test pass label、imported constant reference or
runtime-derived value is not literal provenance。

## Exact frozen evaluator-test lineage

The only evaluator test candidate is：

```text
test path = tests/test_language_mechanics_v4_study.py
corrected test-only implementation commit = 56a477eb7e59dc1bf064ac30b6a90b3e76d83d39
frozen focused-test Git blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
evaluator source-freeze commit = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
evaluator source-freeze record commit/blob
  = 5d633736455b7f8703c3e3f0e2b2a8bbedfc6667 / f15d151af9d3888566440bdbf45b9ff1e53c17a6
evaluator source-freeze independent-check commit/blob
  = e62cd3821f4c2e279ff2a4d61c45ecfcba3280f9 / a7db783d86053ceeddf0a5731fb4dd1c57f05c13
```

G5/G5B bind the same `f4b3ac...` test blob across the corrected implementation、source freeze、freeze record and
post-freeze independent check。The independent check ran the exact focused suite and confirmed invented in-memory input、
zero fixed manifest/development/output access、no publisher/historical/future capability and unchanged test bytes。

The earlier failed lifecycle test blob is not eligible：

```text
retained old evaluator test blob = 266bfe45c20665dc245863c73ec644bb5059ac32
eligible for extraction = false
```

Only the final frozen `f4b3ac...` blob may be named by a future extractor。

## Exact frozen publisher-test lineage

The only publisher test candidate is：

```text
test path = tests/test_language_mechanics_v4_development_publication.py
test-only lifecycle-aware implementation commit = c722786a224f6557f52f015e05fc16d43ec6b5e1
post-implementation independent-check commit = c0b5cb4d1c01b216d237d0ff63d04c65994a1fd4
corrected implementation anchor commit = 0bef976eadf0599dd2c99e56a85255fb53f2a479
frozen focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
publisher source-freeze commit = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
publisher source-freeze record commit/blob
  = c67e6b16b680c8f1b40fdf1e8445ff8402f9fca4 / 1019b89f13f9ad800fdb7eb4ef72180c6151e1c2
publisher source-freeze independent-check commit/blob
  = 0174cf7e3d0b7a94a740155493222ec62c179121 / bfca9c310fad57b42c50ab78bf1800a6d43b657f
```

G9/G9D bind `cae6de...` as the unchanged lifecycle-aware test across implementation、freeze、record and independent
check。The test explicitly isolates pending/frozen lifecycle state, uses invented canonical bytes and temporary paths,
and proves real fixed Path/public publisher activity zero。

The superseded publisher test blob is not eligible：

```text
superseded publisher test blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
eligible for extraction = false
```

G7 remains relevant implementation/check history, but its `69bd3e...` test predates the lifecycle-aware G8C correction
and is not the final test frozen by G9/G9D。A future extractor must not read or merge it。

## Pre-publication timing and fixed-outcome overfit assessment

Both eligible test blobs were immutable before the unique fixed publication：

- evaluator test `f4b3ac...` was frozen and independently accepted during G5/G5B, before publisher implementation、
  publisher freeze、G10 preflight and publication；
- publisher test `cae6de...` was frozen and independently accepted by G9/G9D before reviewed preflight commit
  `e79296a1b9b97ebf7bd8ca831b6971f9fea7aa75` and before the unique publisher invocation；
- both freeze lineages report fixed output reads/creations as zero and use invented inputs or temporary invented paths；
- neither test blob could have been authored from the later receipt/result bytes or G11A/G11D audit outcomes。

Therefore the two exact frozen tests are not fixed-outcome-overfit evidence。This conclusion is specific to the named
blobs and lineages；it does not generalize to current worktree tests、later test commits or older superseded blobs。

## Commit-gated extraction authority

This G11J draft authorizes no test read。The mandatory sequence is：

```text
1. commit the standalone G11J decision
2. independently check G11J using research documents and Git metadata only
3. commit the independent-check record
4. create and commit a separate G11J documentation anchor
5. execute exactly one frozen-test-literal provenance extraction process
```

Before step 4 is committed：

```text
evaluator test blob content read = unauthorized
publisher test blob content read = unauthorized
literal extraction execution = unauthorized
```

The future anchor must bind this decision/check lineage and both exact test path/blob/freeze/check lineages。Draft、staged
or unanchored prose provides no content-read authority。

## Exact extraction allowlist and read counts

The one future process may read content from exactly two Git blobs：

```text
f4b3ac449c9a204544441c1f76004c8d2287bc9c = evaluator focused test, one blob-content read
cae6de0a9ff6c910e2443cf00f9dc178b53493a8 = publisher focused test, one blob-content read
total authorized test blob-content reads = 2
```

Before content acquisition it may verify, using Git metadata only, that each committed test path resolves to its exact
authorized blob in the cited implementation/freeze/check lineage。It must then read each exact blob at most once and keep
the bytes in memory for the remainder of the process。

It must perform zero：

```text
worktree test open/read
any implementation/source blob or worktree source read
publisher/study/spent-source/historical-reader content access
receipt/result/failure or manifest/development operation
selection/final/future operation
test import, bytecode compilation, execution or pytest
dynamic import, callback, repository-wide search or adjacent-blob discovery
network, model, runtime, OCR, OneBot/QQ, thread, process or subprocess activity beyond the exact Git-object reader
```

No source fallback is allowed, especially no permanently spent publisher source。The extractor may parse Python bytes as
syntax only；it must not import、compile or execute them。

## Literal admission rule

A recovered value is admissible only when the authorized test blob contains a complete self-contained literal tree for
the inherited field：

```text
allowed literal nodes = exact built-in None/bool/int/string plus fully literal tuple/list/dict/set composition
allowed provenance = explicit literal assignment or explicit assertion whose expected side is fully literal
```

The following do not count：

```text
attribute access to source/module constants
function calls or constructor output
imports, aliases, fixtures or monkeypatched runtime values
comprehensions, concatenation with nonliteral names or derived slices
comments/prose/test names without a literal contract
partial key sets, permissive subset assertions or pass/fail labels
```

Local test names may be followed only when their complete value is a literal tree in the same admitted blob。No name may
resolve outside that blob。If both blobs claim the same inherited field, their sanitized values and built-in types must
be exact equal；conflict stops the route。

## Coverage gate for the five provenance gaps

The extraction succeeds only if the sanitized output independently closes all G11I gaps。For each group it must report：

```text
literal group identifier
authoritative test role and exact blob
built-in scalar/container type
exact field/key/order/value contract
literal AST provenance category
coverage = complete
```

It must not output source code、test snippets、function/class names unrelated to the allowed group、invented fixture data、
candidate text、artifact identities、chat/private data、prompts、URLs、secrets or model/search output。

Allowed sanitized output groups are exactly：

```text
schema_version contracts
receipt requested_mode/requested_flags/initial_target_absence serialized contracts
nested aggregate object schema contracts
aggregate fingerprint and section-hash contracts
schedules serialized contracts
```

Any `missing`、`partial`、`derived`、`source-referenced`、`runtime-dependent` or `conflicting` group is terminal extraction
failure。The process may not be patched and rerun against the blobs。

## Successful supplement topology

If and only if all five groups are complete：

1. create one standalone provenance-supplement document containing only the sanitized literal contracts、both frozen
   test identities and extraction counts；
2. commit the supplement；
3. create and commit a separate independent supplement check that reconstructs coverage from the sanitized supplement
   and pre-existing document/Git identities without rereading test content；
4. create and commit a separate supplement anchor；
5. draft a new G11I V2 full-literal protocol document from G11I's already proven groups plus the anchored supplement；
6. independently check and separately anchor that new protocol before any owner implementation。

The new protocol must be a new standalone document。It must not edit or relabel the retained G11I failure as success。
Protocol drafting still authorizes no source/test/artifact access。

## Failure and abandonment topology

If extraction does not close all five gaps：

```text
create one standalone sanitized extraction-failure record
test blob reread/retry = forbidden
implementation source fallback = forbidden
artifact/fixed-input fallback = forbidden
partial supplement/protocol = forbidden
V2 route = abandoned
automatic V3 verifier route = unauthorized
```

Abandonment preserves G11I as the decisive provenance failure and returns to G11H/G11F's fail-closed boundary。It does
not alter publication artifacts or old audit failures。

## Alternatives considered

### Older committed research documents

Not selected。G11I already performed the documentation-only provenance audit and identified five exact gaps。Repeating
the same document search without a newly identified exact record cannot add provenance。An older document may be used
only if a later documentation-only independent check identifies its exact commit/blob and proves it contains the full
missing literal contract；this G11J decision does not assume such a document exists。

### Implementation-source extraction

Rejected。It would widen authority from test evidence to executable oracle ownership, reopen permanently spent publisher
source risk and weaken G11F's requirement that protocol literals precede implementation judgment。No evaluator or
publisher implementation source may be read even if its blob is frozen。

### Artifact-derived protocol literals

Rejected。Reading receipt/result to learn their own expected schema would be outcome-derived oracle construction and
would repeat the topology that caused the old audit lineage failures。

### Immediate abandonment

Retained as mandatory fallback, not selected initially。The exact frozen tests are pre-publication、independently checked
and fixed-output blind, so one narrow extraction has a defensible provenance basis。If literal completeness is not
demonstrated in that single process, abandonment becomes automatic。

## Privacy, safety, observability, and non-changes

Current G11J phase：

```text
source/test/context content reads = 0 / 0 / 0
receipt/result/failure reads = 0 / 0 / 0
manifest/development operations = 0 / 0
publisher/study/spent-source access = 0
selection/final operations = 0 / 0
code import/execution = 0 / 0
artifact/data/source/test/context/spec changes = 0 / 0 / 0 / 0 / 0 / 0
```

The decision contains only committed research identities、test path/blob lineage and future capability rules。It
contains no test content、source content、raw artifact or fixed-input value、fixture/candidate text、chat、private
identifier、prompt、URL、secret、search evidence or model output。

Scientific and runtime non-changes：

```text
publication artifacts = unchanged
publisher/evaluator behavior = unchanged
schemas/domains/binding = unchanged
treatments/candidates/thresholds/seeds/statistics = unchanged
A0-A6 and 24 gates = unchanged
old G11A/G11E terminal truth = unchanged
selection/final sealing = unchanged
G12 = unauthorized
```

## Rollback, stopping rule, and next gate

Before G11J is committed, rollback is deletion or rejection of this document while retaining G11I commit
`9de782648181ccdfa4e49e5e3278deac75e6198d` unchanged。After a committed G11J independent check rejects the decision,
the selected route is abandoned without any test-content read。

This document does not prewrite its own future commit/blob or the future supplement identity。

```text
G11J frozen-test provenance decision = conditionally selected
current frozen-test content read = unauthorized
next authorized phase after G11J commit = documentation/Git-only independent check
test extraction before independent check + anchor = forbidden
implementation source/artifact/fixed-input access = forbidden
G11I V2 protocol redraft = blocked pending anchored complete supplement
G12 = unauthorized
```
