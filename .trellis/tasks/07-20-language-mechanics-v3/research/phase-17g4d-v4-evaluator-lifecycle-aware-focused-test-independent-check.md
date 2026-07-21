# Phase-17G4D V4 evaluator lifecycle-aware focused-test independent check

## Check goal、baseline and exact scope

本 post-commit check独立验证 Phase-17G4C test-only correction是否在 evaluator source byte-identical的前提下，显式
控制 pending/mixed/malformed/frozen lifecycle state，并准确证明 evaluator与validator各自 frozen next boundary。

Baseline：

```text
test-only implementation commit = 56a477eb7e59dc1bf064ac30b6a90b3e76d83d39
evaluator source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
corrected focused-test blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
Phase-17G4C implementation record blob = fc312733507f41787bcf9c6a670101aca8da6ff3

Phase-17G4B correction anchor commit = 93df08b15402b5e724e789deecda6ac6e274fdb6
Phase-17G4B correction anchor blob = 34f7a3b8cae1bcf3e9b8dc4e05bf3774c531b308
fixed development authorization = false
```

Executable scope只含 committed evaluator source与 exact focused test。只运行 single focused pytest、named
`py_compile`、external AST/capability、commit/diff/source-state、whitespace和 Trellis checks。没有 broad pytest、
publisher、fixture/artifact reader或 fixed/future access，也没有修改 source/test/committed records。

## Commit、diff and source-identity audit

Git object checks确认 supplied identities exact。Implementation commit只修改：

```text
tests/test_language_mechanics_v4_study.py
phase-17g4c-v4-evaluator-lifecycle-aware-focused-test-implementation.md
```

Source path在 parent、implementation commit与 current worktree都保持 blob
`ffc35f07039ed4552775a4526c3ea62d8f4b9ce0`。Current test blob为 exact `f4b3ac...`，source/test worktree diff为空。
因此这是 test-only lineage，不是隐含 source correction或第二次 freeze attempt。

## Explicit five-value lifecycle setup

`_set_invented_evaluator_identity_state`每次显式设置：

```text
EVALUATOR_IMPLEMENTATION_COMMIT
EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB
EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB
EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
FIXED_DEVELOPMENT_AUTHORIZED = False
```

四个 states exact：

```text
pending = zero / zero / zero / zero
mixed = nonzero / zero / zero / zero
malformed = nonzero / nonzero / nonzero / uppercase malformed
frozen = four distinct nonzero lowercase-40 exact strings
```

每个 subcase使用 fresh `monkeypatch.context()`；corrected AST check确认共有8个 isolated contexts。State restoration
不依赖 pytest order、module import-time values、前一 subcase或未来 source freeze base constants。

## Precedence and API-specific frozen boundaries

Focused test对 evaluator与validator共同证明：

```text
source str subclass -> study_v4:type
wrong binding + malformed source -> study_v4:binding
valid binding + malformed exact string -> study_v4:source_identity
valid binding/source + pending/mixed/malformed -> study_v4:anchor_unpinned
```

Frozen behavior分别验证：

- evaluator + invented noncanonical manifest/development -> `study_v4:fixture_identity`；
- validator + canonical、signed、root-shape/binding/source/governance-valid invented result，再配 invented unadmitted
  manifest/development -> recomputed `study_v4:fixture_identity`；
- validator + noncanonical invented result -> earlier `study_v4:canonical`。

`_invented_preflight_valid_result`只构造 caller-owned canonical bytes并使用 exact 16-key governance map和 result
domain signature。其余 aggregate leaves在 fixture-identity stop之前不被解释；它不是 mechanics result、official
provenance或 fixed evidence。

## Focused execution and static capability results

```text
focused pytest = 22 passed in 80.30s
named py_compile = pass, source + focused test
named AST/import/capability scan = pass, 2 / 2 files
corrected lifecycle-state AST assertions = pass
explicit states/setup values/isolated contexts = 4 / 5 / 8
frozen boundary pattern = fixture_identity / fixture_identity / canonical
named commit/diff/source-state assertions = pass
```

External capability scan confirms no new filesystem、Git/index/repository、environment、CLI、network、process、
publisher、historical reader或 real future-role capability。Test helper only uses invented in-memory constants and
canonical owner functions。

## Retained verification-scope failure

First lifecycle AST checker错误使用 `ast.literal_eval`读取 `"0" * 40`，误报 `pending state mismatch`。该 checker
failure由 standalone Phase-17G4D1保留。Corrected bounded AST evaluator只支持 constants、bounded string×int和
tuples，随后通过全部 lifecycle assertions；`implementation finding=false`。

## Privacy、fixed-zero and rollback boundaries

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
publisher/artifact regression imports or calls = 0 / 0
source behavior changes = 0
```

Test/output/records不含 fixture leaves、chat、QQ identifier、URL、prompt、secret、search evidence或 private path。
Rollback只能恢复 prior test blob并保留 research evidence；不得修改 source或把 earlier failed freeze重新解释为
source defect。

## Named checks and final results

```text
implementation commit/source/test/G4C record identities = pass
changed path set = exact test + G4C record
source unchanged in commit/worktree = pass
focused pytest = 22 passed in 80.30s
py_compile/AST/capability/lifecycle checks = pass
named committed/G4D/G4D1 whitespace checks = pass
Trellis implement/check validation = pass, 111 / 111 and 111 / 111
fixed readers/publisher = not run
```

## Authorization decision and next gate

```text
test-only correction implementation = accepted
source unchanged = true
lifecycle states and boundaries = passed
blocker = none
```

下一步只允许 separate corrected implementation documentation anchor，建议 Phase-17G4E。Anchor必须绑定
implementation commit `56a477...`、same source blob、new test blob、G4C record与本 independent-check identity，且
不得在自身 bytes中预写自身 commit。Anchor之前不得修改 source；anchor之后也只授权新 constants-only source
freeze与独立 freeze record/check，不授权 publisher或 fixed reads。

```text
next authorized phase = corrected implementation anchor only
source freeze before corrected anchor = unauthorized
development publisher = unauthorized
fixed development execution = unauthorized
independent-check commit/blob = pending
```
