# Phase-17G10 V4 development dual-source fixed-publication preflight

## Preflight decision

This document drafts the corrected dual-source preflight authorized by canonical Phase-17G10A5 and the committed
concurrent-routing correction:

```text
canonical claim-scope anchor commit = f46f72b1ddf2805cdb58dc75ad46114ec68acd40
canonical claim-scope anchor Git blob = c579ca9d947dc60d3b8775d924be4fd733b068f2
routing correction commit = bb636045bdb397cafac681b98fd6d52e3b1dbf22
routing correction Git blob = 65581f348484bfe3c0a1e47c54bb3b585f7b5087
```

This draft defines a closed three-class verification surface and the exact one-shot publication command. It does not
itself authorize publisher invocation. Authorization becomes effective only after a future single commit first
contains the accepted final G10, retained G10A6 checker-failure record, independent G10B check and one route for each
of those three documents in each context file, and every post-commit positive command below passes without ambiguity.

Exactly one publisher invocation is then authorized. There is no retry, force, overwrite, regeneration or alternate
source label. Any failed preflight command stops before publisher invocation and requires a new standalone record. Once
the literal publisher command is invoked, the publisher source is spent regardless of success, terminal failure,
receipt-incomplete outcome or raised error and must never be invoked again.

## Three disjoint capability classes

The following classes are normative and must never be merged into one command tuple.

### 1. SOURCE_PROTOCOL_PATHS

Exact sorted final tuple, 25 paths:

```text
.trellis/tasks/07-20-language-mechanics-v3/check.jsonl
.trellis/tasks/07-20-language-mechanics-v3/implement.jsonl
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g-v4-development-evaluator-protocol.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g1-v4-development-protocol-documentation-anchor.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10-v4-development-publication-preflight.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a-v4-development-preflight-spent-publisher-source-scan-failure.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a1-v4-development-preflight-fixed-input-worktree-diff-scope-failure.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a2-v4-development-preflight-fixed-input-observability-impact-audit.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a3-v4-development-receipt-first-claim-scope-protocol-correction.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a4-v4-development-receipt-first-claim-scope-correction-independent-check.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a5-v4-development-receipt-first-claim-scope-correction-anchor.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a5a-v4-development-claim-scope-anchor-concurrent-commit-routing-correction.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a6-v4-development-preflight-document-check-command-quoting-failure.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10b-v4-development-publication-preflight-independent-check.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g5-v4-development-evaluator-source-freeze.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g5b-v4-development-evaluator-source-freeze-independent-check.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g9-v4-development-publisher-source-freeze.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g9d-v4-development-publisher-source-freeze-independent-check.md
qq_hermes_bridge/__init__.py
qq_hermes_bridge/language_mechanics_v2_canonical.py
qq_hermes_bridge/language_mechanics_v3_git_index.py
qq_hermes_bridge/language_mechanics_v4_development_publication.py
qq_hermes_bridge/language_mechanics_v4_study.py
tests/test_language_mechanics_v4_development_publication.py
tests/test_language_mechanics_v4_study.py
```

Only this class may receive exact path-scoped staged and unstaged worktree drift checks. The two context files and
future G10/G10A6/G10B documents are included because the reviewed preflight HEAD must bind the final accepted records
and their routing. The tuple is below the Git-index owner's maximum of 64, exact byte-sorted and contains no spent
fixture publisher, historical artifact reader, selection/final path or fixed input.

### 2. FIXED_INPUT_PATHS

Exact sorted tuple:

```text
tests/fixtures/language_mechanics_v4_development.json
tests/fixtures/language_mechanics_v4_manifest.json
```

Before durable `attempt_started`, these paths may be bound only through:

```text
HEAD tree object ID
raw .git/index projection through qq_hermes_bridge.language_mechanics_v3_git_index
literal object ID
literal object type
literal object size
previously committed literal SHA-256 identity
```

They must never enter worktree diff, stat/lstat, open, read, hash, decode, file comparison, content cat or SHA
recomputation. `git cat-file -t` and `git cat-file -s` are allowed only with the literal committed blob IDs below;
`git cat-file -p`, batch content output and any command that materializes blob bytes are forbidden.

### 3. OUTPUT_TARGET_NAMES

Exact basenames:

```text
language_mechanics_v4_development_receipt.jsonl
language_mechanics_v4_development_mechanics.json
language_mechanics_v4_development_failure.json
```

Before invocation they may receive only a stable-parent check:

```text
tests/fixtures parent lstat
open parent O_RDONLY|O_DIRECTORY|O_NOFOLLOW
parent fstat and device/inode equality
three exact basename absence queries through the stable dirfd
```

The check must not list the directory, touch either fixed input, derive or check a selection/final path, or inspect any
other basename.

## Exact dual source labels

The evaluator source label embedded in result bytes is:

```text
evaluator source-freeze commit = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
evaluator frozen source Git blob = c07c885bf35108e8ac3df1bd734a511f3d049cc3
evaluator focused-test Git blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
```

The publisher provenance/source label embedded in receipt and failure bytes is:

```text
publisher source-freeze commit = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
publisher frozen source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
publisher focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
FIXED_DEVELOPMENT_AUTHORIZED source constant = False
```

The CLI `--source-commit` argument must be the exact publisher label
`328a29ed55ed53d7f61b8234a4c6955b5a1520f7`. The evaluator label is fixed internally by the publisher and is not a
caller argument. The external committed preflight supplies one-shot authorization without changing the exact false
source constant.

## Reviewed preflight HEAD is a separate identity

`REVIEWED_PREFLIGHT_HEAD` is the future single commit that first contains:

```text
accepted final Phase-17G10 document
accepted Phase-17G10A6 checker-failure record
accepted Phase-17G10B independent check
one G10 row in implement.jsonl and one G10 row in check.jsonl
one G10A6 row in implement.jsonl and one G10A6 row in check.jsonl
one G10B row in implement.jsonl and one G10B row in check.jsonl
```

It must be the exact current `HEAD` immediately before publisher invocation. It is copied and independently reviewed as
a full 40-hex commit after that commit exists; it cannot be prewritten into G10/G10A6/G10B without self-reference.

`REVIEWED_PREFLIGHT_HEAD` is not a publisher source label, is not embedded in publisher source and must never be passed
to `--source-commit`. The three identities remain distinct:

```text
result source label = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
receipt/failure publisher source label = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
external reviewed repository HEAD = future accepted G10+G10A6+G10B+six-context-row commit
```

## Protocol, fixture and owner lineage

### Fixture and upstream owners

```text
fixture evidence commit = adbd614a90b278ce9d964eb5c8a675dd72da953f
fixture lifecycle audit commit = ea739284c633dc220056892601feabc54a981edf
fixture lifecycle audit Git blob = 25ee2213b8a3aa8a05d752b9722d78d7b32d87c0
backend fixture spec commit = 6c8bc8504c1f4386baf954b57951260e3a68214a
fixture owner source-freeze commit/blob = 04c1ba05279816104f626438de072675e5c0d13a / 66dfbb4ecb3dec5aebd6e856ffb8593577d358a6

canonical owner commit/blob = 075976bdb1198147a293fe870ead6b4ee1ac2076 / 2daf5935879491bddf8496c8828d6d407d91517b
Git-index owner commit/blob = ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2 / 8a0ac40aa745d628c9aa8b980a5c33f092dbd4af
Git-index conformance SHA-256/blob = 250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a / 9f754a4b144dded086cda74367e625279500c79e
```

The fixture publisher source is permanently spent and excluded from SOURCE_PROTOCOL_PATHS. The identities above are
committed literals only and do not authorize opening that source or any historical reader.

### Phase-17G protocol lineage

```text
protocol commit/blob = e3d73318a38a511ba2a842439af5ef163cdb563b / fff51f876f18fe3a47244a1f26a5265151744710
protocol documentation anchor commit/blob = 940691dcf53ace3338584c4012cde829bb3f4306 / b6dfd904c9ef0ded1d50297c79001f382e07579a
Git-status scope disclosure Git blob = e02e8bab6b7bef59c24f3c20c8e9ab343e7e9bfc
independent protocol-check Git blob = a86c9e102837f1e473f6a33dd84899254e020f77
source-label correction commit/blob = 4891a2e953f95a89f084891d678ea89adf57ab2f / 16b82b456428e06973e03da704013c43da4f5765
source-label correction anchor commit/blob = bddba8e0b08329c458754b76b51640a74ac52d1e / 3c31713ef68e3c2d57f322bc17703b41ec31a40d
```

### Evaluator implementation, check, anchor and freeze

```text
corrected evaluator test-only implementation commit = 56a477eb7e59dc1bf064ac30b6a90b3e76d83d39
accepted evaluator owner Git blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
evaluator lifecycle-aware focused-test Git blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
corrected evaluator implementation anchor commit/blob = b112bd2aec97a0516a0e8c70fb08127f32b95d89 / 60c60bf128e6ede93560070f19cc2b9208984db9
evaluator source-freeze commit/blob = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd / c07c885bf35108e8ac3df1bd734a511f3d049cc3
evaluator source-freeze record commit/blob = 5d633736455b7f8703c3e3f0e2b2a8bbedfc6667 / f15d151af9d3888566440bdbf45b9ff1e53c17a6
evaluator source-freeze independent-check commit/blob = e62cd3821f4c2e279ff2a4d61c45ecfcba3280f9 / a7db783d86053ceeddf0a5731fb4dd1c57f05c13
```

### Publisher API and frozen implementation lineage

```text
publisher API correction commit/blob = 24eabd518a0af31092ae9fb628c14d979f9ef18e / 76fd072cd0d6ff445c9c6bcde1a66e5c632eafee
publisher API correction check commit/blob = 8fb01ab57cbc576bdec757561d570e18c750bb38 / 162c08d7c565825244ea83ff677a249965cbd1ac
publisher API correction anchor commit/blob = 598f62122caa4239c1caf304fe2643f68af8fab5 / 27c32c6f758bf3f55e2b8797079e49df5a0fbc53

publisher test-only implementation commit = c722786a224f6557f52f015e05fc16d43ec6b5e1
accepted publisher owner Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
publisher lifecycle-aware focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
publisher post-implementation independent-check commit = c0b5cb4d1c01b216d237d0ff63d04c65994a1fd4
publisher corrected implementation anchor commit = 0bef976eadf0599dd2c99e56a85255fb53f2a479
publisher source-freeze commit/blob = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7 / 99bc5312cfd22708f5ee57fe76eac182ea5114dd
publisher source-freeze record commit/blob = c67e6b16b680c8f1b40fdf1e8445ff8402f9fca4 / 1019b89f13f9ad800fdb7eb4ef72180c6151e1c2
publisher source-freeze independent-check commit/blob = 0174cf7e3d0b7a94a740155493222ec62c179121 / bfca9c310fad57b42c50ab78bf1800a6d43b657f
```

The exact ancestry checks from protocol to anchors/freezes/records/checks and from G10A through G10A5A must pass before
publisher invocation.

## Claim-scope correction lineage and retained disclosures

```text
G10A spent-source failure commit/blob = e0ac65be0742d22d9a63e94f5b001d1c1af71a85 / 531574b1309f912a20905f5c9b8078f06c2fb489
G10A1 worktree-diff failure commit/blob = a4ccc70e11233591932963b192d61da4cbf4de4d / 2dfd95622881cf79765c42604fc90d9506d7e1a4
G10A2 impact audit commit/blob = 6c6d222842aefa7e554400b05bf7f03a23f3898a / 8d47cfa9168d35da3e209b4d37feeb4c61c07ea0
G10A3 claim correction commit/blob = 083acea33ffa73712ba4ab27526e8e808a399605 / 19a078b58aa0007becb3a9dc214944be6f8cf4e1
G10A4 independent check commit/blob = 138180c911502741dc40c17bb05ec5962cd92da8 / a8ad59a24f91d59695bc79797cee2bd90d1cbfd8
G10A5 canonical anchor commit/blob = f46f72b1ddf2805cdb58dc75ad46114ec68acd40 / c579ca9d947dc60d3b8775d924be4fd733b068f2
G10A5A routing correction commit/blob = bb636045bdb397cafac681b98fd6d52e3b1dbf22 / 65581f348484bfe3c0a1e47c54bb3b585f7b5087
```

G10A6 retains the draft document-check orchestration failure. Its outer JavaScript parse failed before nested commands
were created; the corrected no-conflict doc-only command then passed. G10A6 has no committed identity in this draft and
must be bound by the future reviewed preflight HEAD before invocation.

Mandatory retained observations:

```text
session spent fixture-publisher source open/scan = at least 1
spent-source output admitted into G10 evidence = false
G10A1 fixed worktree content open/hash = unknown, not proven zero
G10A1 combined worktree diff admitted into G10 evidence = false
session-global / first-ever read-after-receipt claim = unavailable
```

Only this transaction-local statement is authorized:

```text
first authorized publisher-controlled worktree content open/read/hash
occurs only after durable attempt_started
```

Receipt counters cover publisher transaction operations only:

```text
manifest publisher-local open/read/decode = 1 / 1 / 1
development publisher-local open/read/decode = 1 / 1 / 1
evaluator wrapper calls = 1
internal core evaluations = 2
```

They do not classify earlier shell/Git activity and cannot convert G10A1 unknown into zero.

## Literal fixed input identities

```text
manifest path = tests/fixtures/language_mechanics_v4_manifest.json
manifest bytes = 10993
manifest SHA-256 = b12c407ac47d2512e2f86ee6f73a420a2ee8575e6305792b2acc1e9ad41820b0
manifest Git blob = 1be727c00487806727c1ff198ea3e2ab4a7a033b

development path = tests/fixtures/language_mechanics_v4_development.json
development bytes = 701773
development SHA-256 = 5eb9ed619fd5e185833c6b5630b1be14f6447997c96dac5beaae0045645791b6
development Git blob = 369a36dd0f36bc66d674355e3e043aff4ad10bb4
```

The SHA-256 literals are inherited from committed fixture evidence. Preflight validates only HEAD/index object IDs and
literal object type/size; it never reads object or worktree content to recompute SHA-256.

## Selection/final and non-change boundary

```text
selection path/identity/read checks = 0 and unauthorized
final path/identity/read checks = 0 and unauthorized
source/test changes in preflight = 0 / 0
fixed-data/version changes = 0
schema/domain/binding changes = 0
metrics/statistics/bootstrap changes = 0
A0-A6 and 24-gate changes = 0
receipt/failure schema or count-map changes = 0
```

G10 and G10B must carry the G10A spent-source disclosure, G10A1 unknown, retired first-ever claim and transaction-local
wording. G11 and G14 must carry the same disclosures and observed transaction-local counts; `receipt-first passed`
without qualification is forbidden.

## Safe pre-draft checks already completed

Current pre-draft baseline HEAD:

```text
HEAD = bb636045bdb397cafac681b98fd6d52e3b1dbf22
```

Only 22 already committed SOURCE_PROTOCOL_PATHS existed before this G10 draft; G10 and G10B were intentionally absent.
The safe checks produced:

```text
existing source/protocol HEAD tree projection = 22 / 22
existing source/protocol raw-index projection = 22 / 22
fixed-input HEAD tree projection = 2 / 2
fixed-input raw-index projection = 2 / 2
raw index version = 2
raw index extension count = 1
raw index TREE payload size = 9560
existing source/protocol unstaged drift = 0
existing source/protocol staged drift = 0
development HEAD/index blob/type/size = 369a36... / blob / 701773, pass
manifest HEAD/index blob/type/size = 1be727... / blob / 10993, pass
stable parent device/inode equality = pass
receipt/mechanics/failure target absence = 3 / 3
exact protocol/evaluator/publisher/correction ancestry = pass
publisher import/call = 0 / 0
fixed input worktree diff/stat/open/read/hash/decode = 0 / 0 / 0 / 0 / 0 / 0
spent publisher/historical reader opens in corrected post-A5A interval = 0 / 0
selection/final checks = 0 / 0
```

These checks are drafting evidence only. They do not authorize invocation and must be rerun against the future reviewed
preflight HEAD containing final G10/G10A6/G10B and all six required context rows.

## Exact post-final-commit positive command order

Every command below is positive-only and fail-closed. No publisher command may run unless every earlier command exits
success and its literal output is independently reviewed. No shell command substitution, `$()`, shell-computed hash,
environment-inferred source label or broad test command is allowed.

### Step 1: copy and independently review full HEAD

```text
git rev-parse --verify HEAD
git show --no-patch --format='%H%n%P' HEAD
```

Copy the full 40-hex HEAD outside the shell pipeline and verify it is the first commit containing accepted final G10,
G10A6 and G10B plus one route for each document in each context file. Record it as `REVIEWED_PREFLIGHT_HEAD`. A
mismatch stops without publisher call.

### Step 2: exact document/source identities and ancestry

Run exact `git rev-parse <commit>:<path>` projections for every stable SOURCE_PROTOCOL path and compare to the literal
identities in this document. Then run:

```text
git merge-base --is-ancestor e3d73318a38a511ba2a842439af5ef163cdb563b 940691dcf53ace3338584c4012cde829bb3f4306
git merge-base --is-ancestor 56a477eb7e59dc1bf064ac30b6a90b3e76d83d39 b112bd2aec97a0516a0e8c70fb08127f32b95d89
git merge-base --is-ancestor b112bd2aec97a0516a0e8c70fb08127f32b95d89 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
git merge-base --is-ancestor 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd 5d633736455b7f8703c3e3f0e2b2a8bbedfc6667
git merge-base --is-ancestor 5d633736455b7f8703c3e3f0e2b2a8bbedfc6667 e62cd3821f4c2e279ff2a4d61c45ecfcba3280f9
git merge-base --is-ancestor c722786a224f6557f52f015e05fc16d43ec6b5e1 c0b5cb4d1c01b216d237d0ff63d04c65994a1fd4
git merge-base --is-ancestor c0b5cb4d1c01b216d237d0ff63d04c65994a1fd4 0bef976eadf0599dd2c99e56a85255fb53f2a479
git merge-base --is-ancestor 0bef976eadf0599dd2c99e56a85255fb53f2a479 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
git merge-base --is-ancestor 328a29ed55ed53d7f61b8234a4c6955b5a1520f7 c67e6b16b680c8f1b40fdf1e8445ff8402f9fca4
git merge-base --is-ancestor c67e6b16b680c8f1b40fdf1e8445ff8402f9fca4 0174cf7e3d0b7a94a740155493222ec62c179121
git merge-base --is-ancestor e0ac65be0742d22d9a63e94f5b001d1c1af71a85 a4ccc70e11233591932963b192d61da4cbf4de4d
git merge-base --is-ancestor a4ccc70e11233591932963b192d61da4cbf4de4d 6c6d222842aefa7e554400b05bf7f03a23f3898a
git merge-base --is-ancestor 6c6d222842aefa7e554400b05bf7f03a23f3898a 083acea33ffa73712ba4ab27526e8e808a399605
git merge-base --is-ancestor 083acea33ffa73712ba4ab27526e8e808a399605 138180c911502741dc40c17bb05ec5962cd92da8
git merge-base --is-ancestor 138180c911502741dc40c17bb05ec5962cd92da8 f46f72b1ddf2805cdb58dc75ad46114ec68acd40
git merge-base --is-ancestor f46f72b1ddf2805cdb58dc75ad46114ec68acd40 bb636045bdb397cafac681b98fd6d52e3b1dbf22
```

Any identity or ancestry mismatch stops before repository/input/output checks.

### Step 3: parse HEAD tree and raw index for all 27 related paths

Run this exact owner-based command after the final G10/G10A6/G10B/six-context-row commit:

```bash
./venv/bin/python - <<'PY'
from pathlib import Path
import subprocess
from qq_hermes_bridge import language_mechanics_v3_git_index as owner

SOURCE_PROTOCOL_PATHS = (
    '.trellis/tasks/07-20-language-mechanics-v3/check.jsonl',
    '.trellis/tasks/07-20-language-mechanics-v3/implement.jsonl',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g-v4-development-evaluator-protocol.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g1-v4-development-protocol-documentation-anchor.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10-v4-development-publication-preflight.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a-v4-development-preflight-spent-publisher-source-scan-failure.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a1-v4-development-preflight-fixed-input-worktree-diff-scope-failure.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a2-v4-development-preflight-fixed-input-observability-impact-audit.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a3-v4-development-receipt-first-claim-scope-protocol-correction.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a4-v4-development-receipt-first-claim-scope-correction-independent-check.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a5-v4-development-receipt-first-claim-scope-correction-anchor.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a5a-v4-development-claim-scope-anchor-concurrent-commit-routing-correction.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a6-v4-development-preflight-document-check-command-quoting-failure.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10b-v4-development-publication-preflight-independent-check.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g5-v4-development-evaluator-source-freeze.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g5b-v4-development-evaluator-source-freeze-independent-check.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g9-v4-development-publisher-source-freeze.md',
    '.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g9d-v4-development-publisher-source-freeze-independent-check.md',
    'qq_hermes_bridge/__init__.py',
    'qq_hermes_bridge/language_mechanics_v2_canonical.py',
    'qq_hermes_bridge/language_mechanics_v3_git_index.py',
    'qq_hermes_bridge/language_mechanics_v4_development_publication.py',
    'qq_hermes_bridge/language_mechanics_v4_study.py',
    'tests/test_language_mechanics_v4_development_publication.py',
    'tests/test_language_mechanics_v4_study.py',
)
FIXED_INPUT_PATHS = (
    'tests/fixtures/language_mechanics_v4_development.json',
    'tests/fixtures/language_mechanics_v4_manifest.json',
)
RELATED_PATHS = tuple(sorted((*SOURCE_PROTOCOL_PATHS, *FIXED_INPUT_PATHS)))
assert len(SOURCE_PROTOCOL_PATHS) == 25
assert len(RELATED_PATHS) == 27
assert SOURCE_PROTOCOL_PATHS == tuple(sorted(SOURCE_PROTOCOL_PATHS))
assert FIXED_INPUT_PATHS == tuple(sorted(FIXED_INPUT_PATHS))
assert RELATED_PATHS == tuple(sorted(RELATED_PATHS))

def run(*args: str) -> str:
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout

tree_lines = run('git', 'ls-tree', 'HEAD', '--', *RELATED_PATHS).splitlines()
assert len(tree_lines) == len(RELATED_PATHS)
tree = {}
for line in tree_lines:
    left, path = line.split('\t', 1)
    mode_text, kind, oid = left.split()
    assert kind == 'blob'
    tree[path] = (int(mode_text, 8), oid)
assert tuple(sorted(tree)) == RELATED_PATHS

assert tree['tests/fixtures/language_mechanics_v4_development.json'] == (0o100644, '369a36dd0f36bc66d674355e3e043aff4ad10bb4')
assert tree['tests/fixtures/language_mechanics_v4_manifest.json'] == (0o100644, '1be727c00487806727c1ff198ea3e2ab4a7a033b')
assert tree['qq_hermes_bridge/language_mechanics_v4_study.py'] == (0o100644, 'c07c885bf35108e8ac3df1bd734a511f3d049cc3')
assert tree['tests/test_language_mechanics_v4_study.py'] == (0o100644, 'f4b3ac449c9a204544441c1f76004c8d2287bc9c')
assert tree['qq_hermes_bridge/language_mechanics_v4_development_publication.py'] == (0o100644, '99bc5312cfd22708f5ee57fe76eac182ea5114dd')
assert tree['tests/test_language_mechanics_v4_development_publication.py'] == (0o100644, 'cae6de0a9ff6c910e2443cf00f9dc178b53493a8')

expected = tuple(owner.ExpectedRelatedEntry(path, tree[path][0], tree[path][1]) for path in RELATED_PATHS)
snapshot = owner.parse_index(Path('.git/index').read_bytes(), related_paths=RELATED_PATHS)
owner.validate_related_projection(snapshot, expected)

stage_lines = run('git', 'ls-files', '--stage', '--', *RELATED_PATHS).splitlines()
assert len(stage_lines) == len(RELATED_PATHS)
for line in stage_lines:
    left, path = line.split('\t', 1)
    mode_text, oid, stage_text = left.split()
    assert stage_text == '0'
    assert tree[path] == (int(mode_text, 8), oid)

print(f'index_version={snapshot.version}')
print(f'index_extension_count={snapshot.extension_count}')
print(f'index_tree_payload_size={snapshot.tree_payload_size}')
print('source_protocol_projection=25/25')
print('fixed_input_projection=2/2')
PY
```

Do not import the publisher or a package-wide module enumerator.

### Step 4: source/protocol staged and unstaged drift only

Run two `git diff --quiet --no-ext-diff HEAD -- <all 25 SOURCE_PROTOCOL_PATHS>` commands, one unstaged and one with
`--cached`. The literal path list must be copied exactly from Section 1. Fixed input paths must not be added. Both must
exit 0 without output. Then run:

```text
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
```

Validation must pass with the committed G10, G10A6 and G10B routes each present exactly once in both context files.

### Step 5: fixed input object metadata only

```text
git ls-tree HEAD -- 'tests/fixtures/language_mechanics_v4_development.json' 'tests/fixtures/language_mechanics_v4_manifest.json'
git ls-files --stage -- 'tests/fixtures/language_mechanics_v4_development.json' 'tests/fixtures/language_mechanics_v4_manifest.json'
git cat-file -t 369a36dd0f36bc66d674355e3e043aff4ad10bb4
git cat-file -s 369a36dd0f36bc66d674355e3e043aff4ad10bb4
git cat-file -t 1be727c00487806727c1ff198ea3e2ab4a7a033b
git cat-file -s 1be727c00487806727c1ff198ea3e2ab4a7a033b
```

Expected object metadata:

```text
development = mode 100644 / stage 0 / blob 369a36dd0f36bc66d674355e3e043aff4ad10bb4 / type blob / size 701773
manifest = mode 100644 / stage 0 / blob 1be727c00487806727c1ff198ea3e2ab4a7a033b / type blob / size 10993
```

No content-producing `cat-file` mode is allowed.

### Step 6: safe parent and exact output-target absence

```bash
python3 - <<'PY'
import os
import stat

parent_path = 'tests/fixtures'
before = os.lstat(parent_path)
fd = os.open(parent_path, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0) | getattr(os, 'O_NOFOLLOW', 0))
try:
    opened = os.fstat(fd)
    assert stat.S_ISDIR(before.st_mode)
    assert stat.S_ISDIR(opened.st_mode)
    assert (before.st_dev, before.st_ino) == (opened.st_dev, opened.st_ino)
    names = (
        'language_mechanics_v4_development_receipt.jsonl',
        'language_mechanics_v4_development_mechanics.json',
        'language_mechanics_v4_development_failure.json',
    )
    for name in names:
        try:
            os.stat(name, dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError('output target exists')
finally:
    os.close(fd)
PY
```

This command must not contain fixed input, selection or final basenames.

### Step 7: final HEAD and no-drift confirmation

Immediately before invocation, run again:

```text
git rev-parse --verify HEAD
```

The full output must equal the separately copied `REVIEWED_PREFLIGHT_HEAD`. Re-run the two scoped SOURCE_PROTOCOL_PATHS
drift commands from Step 4. Any change, staged path or HEAD mismatch stops and requires a new standalone preflight
failure record. Do not rerun any fixed worktree command because none is authorized.

### Step 8: the sole literal publisher invocation

Only after Steps 1–7 pass, run exactly:

```text
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v4_development_publication --execute --source-commit 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
```

No path, environment, retry, force, overwrite, alternate source, shell-computed value, redirection to another output or
second command is authorized.

## Receipt-first transaction contract

Inside the unique publisher invocation, the required order is:

```text
validate publisher/evaluator/protocol identities and caller source label
open stable fixed parent and prove output targets initially absent
create attempt_started receipt with O_EXCL|O_NOFOLLOW mode 0644
append exact canonical event, fsync receipt, read back, validate and fsync parent
only then perform first authorized publisher-controlled manifest open/read/decode once
perform first authorized publisher-controlled development open/read/decode once
call evaluator wrapper once; wrapper performs two core evaluations over the in-memory bytes
append evaluation_completed and result_intent durably
create exactly one result or one retained failure path according to actual outcome
append one terminal event when preservation succeeds
```

Receipt counts are publisher-transaction-local only. They do not include G10A1, shell, Git or preflight metadata
operations. G10A1 fixed worktree open/hash remains unknown and excluded from all zero/first claims.

Any invocation spends publisher source `328a29ed...` regardless of whether a durable receipt is ultimately available.
No same-source retry is authorized.

## Failure and stopping rules

Before invocation:

- any identity, ancestry, tree/index projection, source/protocol drift, object metadata, safe-parent, target-absence or
  HEAD mismatch stops without calling the publisher;
- create a new standalone preflight failure record;
- do not adjust data, source, test, schema, gate or identities to make the same check pass silently.

After invocation:

- never invoke the publisher again;
- preserve the exact receipt/result/failure or incomplete evidence that exists;
- record result versus execution failure separately;
- false mechanics gates are a valid completed result and do not authorize rerun;
- selection/final remain sealed regardless of result until G14 independently authorizes a later protocol.

## Mandatory downstream claims

G10B must independently verify this command topology and carry:

```text
G10A spent-source scan >= 1 and excluded evidence
G10A1 open/hash unknown and withdrawn combined diff
metadata-only fixed input preflight
corrected post-A5A interval fixed worktree input operations = 0
transaction-local receipt-first wording
reviewed HEAD distinct from publisher source argument
one invocation only and no retry
G10A6 outer quoting failure = zero nested execution, corrected doc-only check passed
```

G11 must report actual publisher-local input/wrapper/core counts and retain G10A1 unknown outside them. G14 must retain
the entire G10A–G10A5A correction chain, the G10A6 checker failure, the corrected interval, exact invocation outcome
and retirement of session-global first-ever claims.

## Privacy, observability and current authorization

```text
fixed input worktree content operations in corrected post-A5A preflight interval = 0
spent publisher/historical reader accesses in corrected interval = 0 / 0
publisher imports/calls in draft phase = 0 / 0
receipt/result/failure writes in draft phase = 0 / 0 / 0
selection/final operations = 0 / 0
source/test/spec changes = 0 / 0 / 0
```

The retained session spent-source scan is `at least 1`; corrected-interval zero does not erase it. The retained G10A1
fixed worktree open/hash remains unknown; corrected-interval zero does not reclassify it.

This draft authorizes no publisher call. The only next phase is an independent G10B review and a future single commit
containing accepted G10/G10A6/G10B plus one route per document in each context file. Only after that commit and all
exact post-commit checks pass may the one literal publisher invocation occur.

```text
corrected preflight draft = complete for independent review
publisher invocation now = unauthorized
fixed worktree content access now = unauthorized
selection/final access = unauthorized
```

## Draft-phase named results

```text
pre-draft HEAD = bb636045bdb397cafac681b98fd6d52e3b1dbf22
existing source/protocol tree + raw-index projection = 22 / 22
fixed-input tree + raw-index projection = 2 / 2
raw index = version 2 / one TREE extension / payload 9560 bytes
source/protocol staged + unstaged drift = 0 / 0
development object metadata = blob 369a36... / type blob / size 701773, pass
manifest object metadata = blob 1be727... / type blob / size 10993, pass
stable parent and output absence = pass / 3 of 3 absent
lineage and ancestry checks = pass
corrected post-A5A fixed worktree input operations = 0
G10 whitespace diagnostics = empty, pass
G10 Markdown fence parity = 72 fences, even, pass
status = two untracked G10/G10A6 documents plus three pre-existing unrelated dirty paths
context additions in draft phase = 0
publisher import/call and receipt/result/failure writes = 0 / 0 and 0 / 0 / 0
fixed/spent/historical/selection/final content access = 0
```
