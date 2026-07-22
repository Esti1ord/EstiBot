# Phase-17G10B V4 development publication preflight independent check

## Independent-check decision

Corrected Phase-17G10 passes independent review after one minimal precommit clarification. The clarification changes
only the composition of the future reviewed-preflight commit in prose: that commit must first contain accepted G10,
retained G10A6, accepted G10B and one route for each of those three documents in each context file. The existing
25-path source/protocol tuple already contained all three documents, so no path, command, identity, schema, counter,
gate or runtime behavior changed.

```text
substantive G10 checker failure = false
G10B1 failure record required = false
precommit clarification required = true
clarification applied to G10 = true
publisher invocation authorized by this check = false
```

Final precommit acceptance is supported by the exact five-path staged candidate and prospective-tree checks recorded
at the end of this document. G10B does not invoke or import the publisher, access fixed worktree content, create
output, or inspect selection/final roles.

## Goal, hypothesis and scope

Goal:

```text
independently verify that corrected G10 defines a complete fail-closed preflight for one V4 development publication
while preserving the G10A/G10A1 negative evidence and the transaction-local G10A3 correction
```

Hypothesis:

```text
G10 is acceptable if its three path classes are disjoint, all identities and lineage are exact, fixed inputs remain
metadata-only, output checks are basename-limited, reviewed HEAD is distinct from both source labels, and the sole
publisher command cannot be reached before a committed accepted preflight and all post-commit checks
```

Scope includes only exact G10, G10A6, G10A through G10A5A, Phase-17G protocol/freeze records, the known canonical and
Git-index owners, current V4 evaluator/publisher sources and their focused tests, the two Trellis context files and
allowed Git/index metadata. It excludes spent or historical executable sources, fixed worktree bytes, publisher
execution/import, broad source discovery, pytest, selection/final and result interpretation.

## Baseline and retained failures

```text
pre-review HEAD = bb636045bdb397cafac681b98fd6d52e3b1dbf22
canonical G10A5 anchor = f46f72b1ddf2805cdb58dc75ad46114ec68acd40
G10A5A routing correction = bb636045bdb397cafac681b98fd6d52e3b1dbf22
G10 and G10A6 state at review start = untracked standalone documents
G10B state at review start = absent
```

Mandatory negative evidence remains:

```text
session spent fixture-publisher source open/scan = at least 1
spent-source search output admitted as G10 evidence = false
G10A1 fixed paths supplied to worktree diff = 2
G10A1 fixed content displayed/decoded = 0 / 0
G10A1 fixed worktree content open/hash = unknown, not proven zero
G10A1 combined worktree-diff evidence admitted = false
session-global / first-ever receipt claim = unavailable
```

The clean corrected interval does not reset the spent-source count or convert G10A1 unknown to zero.

## Precommit reviewed-HEAD clarification

### Finding

The G10 `SOURCE_PROTOCOL_PATHS` tuple already contained exactly one path for each of G10, G10A6 and G10B. However,
several reviewed-HEAD paragraphs still described the future commit as only G10 plus G10B and “both” context routes.
That wording undercounted the actual accepted record and route set.

### Applied clarification

G10 now consistently defines `REVIEWED_PREFLIGHT_HEAD` as the first future commit containing:

```text
accepted final G10
accepted retained G10A6 checker-failure record
accepted independent G10B
one G10 row in implement.jsonl and one in check.jsonl
one G10A6 row in implement.jsonl and one in check.jsonl
one G10B row in implement.jsonl and one in check.jsonl
```

All related references now say G10/G10A6/G10B plus six context rows, or equivalently one route per document in each
context file. This is a precommit self-consistency correction, not a new failure phase: no accepted preflight existed,
no command topology changed and no authorization had been granted.

`REVIEWED_PREFLIGHT_HEAD` remains unknowable until that commit exists. Neither G10 nor G10A6 nor G10B prewrites its
future commit or blob. After commit, the full 40-hex HEAD must be copied and independently reviewed before invocation.

## Three disjoint capability classes

Independent document parsing produced:

| Class | Exact count | Authorized operation surface | Result |
| --- | ---: | --- | --- |
| `SOURCE_PROTOCOL_PATHS` | 25 | HEAD/index projection and exact scoped staged/unstaged drift | pass |
| `FIXED_INPUT_PATHS` | 2 | HEAD tree, raw index, literal object ID/type/size only | pass |
| `OUTPUT_TARGET_NAMES` | 3 | stable parent dirfd and exact basename absence only | pass |

The 25 source/protocol paths are sorted and unique. Their composition is:

```text
Trellis context files = 2
protocol/freeze/correction/preflight research documents = 16
known canonical/index/current V4 source and focused-test paths = 7
total = 25
```

They contain G10, G10A6 and G10B exactly once each. They contain no fixed input, spent fixture publisher, historical
artifact reader, selection/final path or directory-search root. Twenty-five is below the Git-index owner's exact
`MAX_RELATED_PATHS = 64` boundary.

The two fixed paths are sorted, unique and disjoint from the source/protocol set. The three output names are literal
basenames, not paths discovered from a directory. No command may reuse a combined tuple across classes.

## Dual labels and separate reviewed repository identity

Evaluator/result label:

```text
evaluator source-freeze commit = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
evaluator frozen source Git blob = c07c885bf35108e8ac3df1bd734a511f3d049cc3
evaluator focused-test Git blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
```

Publisher receipt/failure provenance label:

```text
publisher source-freeze commit = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
publisher frozen source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
publisher focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
```

The source inspection confirms that the publisher passes `EVALUATOR_SOURCE_FREEZE_COMMIT` into evaluation and result
validation, while receipt/failure events use the caller's validated source value. The sole CLI command therefore
correctly supplies the publisher label and not the evaluator label:

```text
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v4_development_publication --execute --source-commit 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
```

The future `REVIEWED_PREFLIGHT_HEAD` is a third, external repository identity. It is neither embedded source label nor
a CLI argument. A HEAD mismatch or use of reviewed HEAD as `--source-commit` must stop before invocation.

## Documentation identities and ancestry

Exact committed-document checks passed for 13 protocol/freeze/correction records, including the protocol, protocol
anchor, evaluator freeze/check, publisher freeze/check and G10A through G10A5A. Their literal blobs match G10.

Exact ancestry checks passed for 16 required edges:

```text
protocol -> protocol anchor
evaluator implementation -> implementation anchor -> source freeze -> freeze record -> independent check
publisher implementation -> independent check -> implementation anchor -> source freeze -> freeze record -> independent check
G10A -> G10A1 -> G10A2 -> G10A3 -> G10A4 -> G10A5 -> G10A5A
```

Current HEAD tree and raw-index stage-zero identities for the seven known source/test paths agree. Important accepted
blobs are exact:

```text
canonical owner = 2daf5935879491bddf8496c8828d6d407d91517b
Git-index owner = 8a0ac40aa745d628c9aa8b980a5c33f092dbd4af
publisher source/test = 99bc5312cfd22708f5ee57fe76eac182ea5114dd / cae6de0a9ff6c910e2443cf00f9dc178b53493a8
evaluator source/test = c07c885bf35108e8ac3df1bd734a511f3d049cc3 / f4b3ac449c9a204544441c1f76004c8d2287bc9c
```

Scoped staged and unstaged drift for those seven current source/test paths is zero. No source/test modification is part
of the preflight candidate.

## Fixed-input metadata-only verification

The independent check used only the authorized surfaces:

```text
HEAD tree projection = 2 / 2
raw Git-index owner projection = 2 / 2
index stage = 0 / 0
index version = 2
index extension count = 1
index TREE payload size = 9560
development object = mode 100644 / blob 369a36dd0f36bc66d674355e3e043aff4ad10bb4 / type blob / size 701773
manifest object = mode 100644 / blob 1be727c00487806727c1ff198ea3e2ab4a7a033b / type blob / size 10993
```

No fixed worktree diff, stat/lstat, open, read, hash, decode, content comparison, `cat-file -p` or SHA recomputation was
performed. The committed SHA-256 values remain literals. These checks do not classify the earlier G10A1 unknown.

## Stable output-absence verification

The exact `tests/fixtures` parent was lstat'ed, opened with directory/no-follow flags and fstat'ed. Device/inode equality
passed. Through that stable descriptor, only the three exact known output basenames were queried:

```text
receipt absent = true
mechanics result absent = true
failure absent = true
stable parent equality = pass
```

The check did not list the directory, mention either fixed basename, derive a future path or inspect selection/final.

## Receipt-first and operation-count subject

The publisher source confirms the lifecycle order:

```text
prove three targets absent
create receipt with O_EXCL|O_NOFOLLOW mode 0644
append and durably persist attempt_started, then parent fsync
only then read manifest once and development once
decode each once
call evaluator wrapper once
perform two in-memory core evaluations
```

The only authorized current-lineage first claim remains:

```text
first authorized publisher-controlled worktree content open/read/hash
occurs only after durable attempt_started
```

Receipt counters cover publisher-transaction operations only. Shell, Git, authoring and G10A1 activity remain outside
them. G11 and G14 must retain G10A1 unknown and the retired session-global/first-ever claim.

## One invocation and no retry

G10 defines exactly one literal publisher command. All earlier steps are fail-closed and no force, overwrite,
regeneration, alternate source, environment-derived label or second command is allowed.

Once the literal command is invoked, publisher source `328a29ed...` is spent regardless of success, retained failure,
receipt-incomplete outcome or exception. A false mechanics gate is a completed result, not retry authority. Any
pre-invocation check failure requires a new standalone preflight record; any post-invocation outcome must be preserved
without a second call.

## G10A6 checker-failure retention

G10A6 correctly classifies the initial document-check failure as outer JavaScript parsing caused by a Markdown fence
inside a template literal:

```text
outer parse failed = true
nested tool calls created = 0
nested shell/Git/document checks executed = 0
fixed/spent/source/publisher operations caused by wrapper = 0
corrected no-conflict doc-only check = pass
```

The event is retained in `SOURCE_PROTOCOL_PATHS`, this independent check and the future context routes. It is not
misreported as a G10 content or protocol failure and does not need a G10B1 record.

## Trellis routing and prospective candidate

The accepted preflight commit must add each document exactly once to each context file:

```text
G10 implement/check = 1 / 1
G10A6 implement/check = 1 / 1
G10B implement/check = 1 / 1
expected Trellis validation after additions = 148 / 148 and 148 / 148
```

The final candidate must stage exactly five paths:

```text
Phase-17G10 document
Phase-17G10A6 document
Phase-17G10B document
implement.jsonl
check.jsonl
```

No source, test, spec, user-dirty path or unrelated research document may be staged. A prospective `git write-tree`
must then prove all 25 source/protocol plus 2 fixed paths are present and that the index projection exactly matches the
prospective tree for all 27 paths.

## Privacy, safety, observability and rollback

```text
fixed worktree content operations in G10B phase = 0
fixed HEAD/raw-index/type/size metadata projections = authorized and completed
spent publisher/historical reader accesses in G10B phase = 0 / 0
publisher imports/calls = 0 / 0
receipt/result/failure writes = 0 / 0 / 0
selection/final operations = 0 / 0
source/test/spec changes = 0 / 0 / 0
```

The record contains no fixed bytes, fixture leaves, chat, private identifiers, prompts, URLs, secrets, search evidence
or model output. Existing unrelated user-dirty paths remain unstaged and untouched.

Rollback before commit means unstage only the exact five candidate paths and remove the uncommitted G10/G10A6/G10B
records/context additions. The last committed rollback point is
`bb636045bdb397cafac681b98fd6d52e3b1dbf22`. G10B intentionally does not prewrite its own future commit or blob.

## Checks and final gate

Completed review evidence:

```text
three-class count/sort/disjointness = 25 + 2 + 3, pass
G10/G10A6/G10B source/protocol membership = 1 + 1 + 1, pass
document identities = 13 / 13, pass
required ancestry edges = 16 / 16, pass
known source/test HEAD-index equality = 7 / 7, pass
known source/test staged/unstaged drift = 0 / 0, pass
fixed HEAD tree/raw-index projection = 2 / 2 and 2 / 2, pass
fixed object type/size = 2 / 2, pass
stable parent and output absence = pass and 3 / 3 absent
dual source labels and literal CLI argument = pass
transaction-local disclosure = pass
one invocation/no retry topology = pass
G10A6 zero-nested-execution disclosure = pass
material checker failure = false
```

Precommit candidate evidence after routing and exact staging:

```text
G10/G10A6/G10B implement uniqueness = 1 / 1 / 1, pass
G10/G10A6/G10B check uniqueness = 1 / 1 / 1, pass
Trellis validation = 148 / 148 and 148 / 148, pass
G10/G10A6/G10B whitespace diagnostics = empty / empty / empty, pass
G10/G10A6/G10B Markdown fence parity = 72 / 18 / 44, all even, pass
cached path set = exact five, pass
source/protocol unstaged drift after exact staging = 0 / 25, pass
prospective tree projection = 25 source/protocol + 2 fixed, pass
prospective raw-index projection and tree/index equality = 27 / 27, pass
source/test/spec candidate changes = 0 / 0 / 0, pass
unrelated user-dirty paths = retained unstaged, pass
```

The prospective tree ID is intentionally not prewritten because G10B contributes bytes to that tree. It must be
reported externally after the final staged bytes are fixed. All precommit lines pass; publisher invocation and fixed
worktree content access remain unauthorized until the accepted five-path commit exists and every G10 post-commit
positive check passes.
