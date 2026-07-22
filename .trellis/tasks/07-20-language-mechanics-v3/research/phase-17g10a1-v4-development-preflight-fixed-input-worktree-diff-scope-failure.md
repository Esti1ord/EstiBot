# Phase-17G10A1 V4 development preflight fixed-input worktree-diff scope failure

## Event and conclusion

During Phase-17G10 drafting under the committed G10A strict allowlist, an explicit-path Git metadata check incorrectly
used the same path tuple for repository source/protocol drift and fixed-input identity projection. The command was:

```text
git diff --quiet HEAD -- <18 explicit related paths>
```

The 18 paths included these two fixed inputs:

```text
tests/fixtures/language_mechanics_v4_development.json
tests/fixtures/language_mechanics_v4_manifest.json
```

The command returned success and printed no content. However, a worktree diff is allowed to inspect worktree stat state
and may open/hash a file when its cache state requires refresh. The session did not trace Git's internal file access,
so it cannot prove that fixed input content remained unopened/unhashed. This violates the preflight rule that fixed
inputs are bound only through HEAD tree and index object identities before durable receipt.

This is a verification-scope and observability failure. It is not a fixed-input identity mismatch, source
implementation defect or publisher transaction. The diff result is withdrawn and must not be used as G10 evidence.
The successful G10 preflight draft is stopped before creation.

## Baseline and exact command scope

```text
committed G10A strict-allowlist record = e0ac65be0742d22d9a63e94f5b001d1c1af71a85
drafting HEAD at event = e0ac65be0742d22d9a63e94f5b001d1c1af71a85
publisher source-freeze commit = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
publisher frozen source blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
evaluator source-freeze commit = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
evaluator frozen source blob = c07c885bf35108e8ac3df1bd734a511f3d049cc3
```

The combined explicit tuple contained context, allowed core research documents, canonical/index/evaluator/publisher
sources, evaluator/publisher focused tests and the two fixed inputs. No directory scan, shell glob or spent source path
was used, but explicit naming alone was insufficient: the operation class was wrong for fixed inputs.

Two commands used the tuple:

```text
unstaged worktree diff = git diff --quiet HEAD -- <18 paths>
staged/index diff = git diff --cached --quiet HEAD -- <18 paths>
```

The staged/index form compares repository metadata and did not require fixed worktree content. The unstaged form is the
failure because it admits worktree inspection.

## Observability classification

```text
fixed input paths supplied to worktree diff = 2
command stdout/stderr containing fixed content = 0
fixed input content decoded or displayed = 0
fixed input worktree open/hash operations = unknown, not proven zero
fixed input identity mismatch observed = false
publisher imports/calls/executions = 0 / 0 / 0
receipt/result/failure writes = 0 / 0 / 0
selection/final path checks or reads = 0
```

The correct conservative statement is `unknown, not proven zero`; this record does not invent a positive read count or
normalize uncertainty to zero. No raw fixed bytes appeared in command output or records.

## Allowed metadata checks that remain separate

The following completed operations were object/index metadata only and are not the failure:

```text
git ls-tree HEAD over explicit related paths
git ls-files --stage over explicit related paths
git cat-file -t/-s using literal known fixed-input blob identities
Git commit/blob/ancestry projections for exact allowed research paths
```

Those operations bound fixed inputs by object ID and object size without printing object content. Their output may be
repeated only under the corrected exact allowlist. The withdrawn worktree-diff result must not be combined with them as
a passing preflight claim.

The separately authorized safe-parent/output-absence check opened only `tests/fixtures` as a directory and queried the
three exact output target names through a stable directory descriptor. It did not open either fixed input and remains a
distinct metadata/absence check.

## Corrected path-class separation

Future G10 commands must define disjoint path classes before execution:

```text
SOURCE_PROTOCOL_PATHS
  = current source, focused tests, canonical/index owner, protocol/freeze/check records, G10/G10B and context

FIXED_INPUT_PATHS
  = tests/fixtures/language_mechanics_v4_manifest.json
  + tests/fixtures/language_mechanics_v4_development.json

OUTPUT_TARGET_NAMES
  = receipt + mechanics result + failure basenames only
```

Permitted operations by class:

```text
SOURCE_PROTOCOL_PATHS
  -> HEAD tree/index projection
  -> scoped staged and unstaged no-drift checks

FIXED_INPUT_PATHS
  -> HEAD tree object IDs
  -> raw Git-index owner projection
  -> literal object type/size metadata
  -> no worktree diff/stat/open/read/hash before durable receipt

OUTPUT_TARGET_NAMES
  -> stable-parent-dirfd absence checks only
```

No command may reuse a combined path tuple across these operation classes.

## Evidence withdrawal and contamination boundary

```text
combined worktree-diff result admitted into G10 evidence = false
combined worktree-diff result admitted into G10B independent check = false
fixed-input no-worktree-access claim for this drafting interval = withdrawn
source/protocol drift claim from the combined command = withdrawn and must be rerun with corrected scope
```

No Phase-17G10 success document has been created, so no successful preflight record requires rewriting. The current
drafting attempt stops at this standalone failure.

## Privacy, spent-source and fixed-execution boundaries

```text
spent fixture publisher opens during corrected G10A interval = 0
spent publisher/historical reader imports or calls = 0 / 0
current development publisher imports or calls = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
raw chat/private identifier/prompt/URL/secret output = 0
```

G10A's earlier retained session spent-source scan remains `at least 1`; this event did not add another spent-source
access. It instead affects the fixed-input worktree observability claim.

## Containment and next gate

1. do not run another worktree diff containing fixed input paths;
2. do not open, read, hash or stat fixed input worktree content before durable receipt;
3. retain fixed identities only as committed literal size/SHA/blob evidence plus HEAD tree/index object IDs;
4. rerun source/protocol staged and unstaged drift checks using only `SOURCE_PROTOCOL_PATHS`;
5. retain the G10A spent-source disclosure and this G10A1 fixed-input-scope disclosure in all later preflight records;
6. do not call the publisher until a corrected G10 draft and independent G10B review are committed.

After this failure record is committed, G10 drafting may resume under the corrected split allowlist. That continuation
does not authorize fixed content reads or publisher execution.

```text
source implementation finding = false
fixed-input identity mismatch = false
fixed-input worktree open/hash zero claim = unavailable for failed interval
verification path-class correction required = true
corrected G10 drafting after this record commit = authorized
fixed development execution = unauthorized
```

## Named documentation checks

This phase permits only whitespace/fence/status checks over this exact new document. Do not access either fixed input,
spent publisher, historical reader, selection/final path or current publisher execution surface. Do not modify
source/test/context/spec and do not create the G10 success draft in this phase.

```text
untracked document whitespace diagnostics = empty, pass
Markdown fence parity = 24 fences, even, pass
status inspection = pass
fixed inputs reopened during failure-record phase = false
source/test/context/spec changes = 0 / 0 / 0 / 0
publisher/import/pytest/fixed reader = not run
```
