# Phase-17B4 V3 Fixture Implementation Provenance Anchor

## Anchor decision

Phase-17B fixture owner implementation、focused tests、implementation record 与 independent-path check 已形成
一个 distinct implementation commit。本文冻结该 prior commit 的 exact Git identities，并作为后续
constants-only source freeze 的 documentation anchor。

Implementation commit：

```text
119b4adbfa2f0d1b60c217c51318edebc59b55d8
```

该提交包含 owner、单一 focused test file、实施记录、独立检查记录、PRD/context 更新和论文素材状态；
不包含任何 fixed fixture、receipt、result 或 failure。

## Frozen implementation identities

Owner Git blob：

```text
2ad79b5f79ef8795ac96fcc098500198d5926325
```

Focused test Git blob：

```text
65e143ef6de9ee7f9ce5e9a66ff07567d534abb8
```

Implementation record pre-anchor Git blob：

```text
a0aaf160c589dcb7dd06b47bd32a2c1bed21a36c
```

Independent-path check record Git blob：

```text
6ea18a175fa3234524b6b86dab03f5106edb23de
```

Paper dossier implementation-state Git blob：

```text
980d21512eb3d95b2d028810c108870491879228
```

上述 blobs 均通过：

```bash
git rev-parse \
  119b4adbfa2f0d1b60c217c51318edebc59b55d8:<exact-relative-path>
```

从 prior immutable commit 读取，不使用工作树 hash 替代。

## Implementation commit scope audit

Implementation commit exact changed paths：

```text
.trellis/tasks/07-20-language-mechanics-v3/check.jsonl
.trellis/tasks/07-20-language-mechanics-v3/implement.jsonl
.trellis/tasks/07-20-language-mechanics-v3/prd.md
.trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17-paper-innovation-git-index-compatible-evidence-chain-dossier.md
  phase-17b-v3-fixture-owner-implementation.md
  phase-17b3-v3-fixture-owner-independent-check.md
qq_hermes_bridge/language_mechanics_v3_fixture.py
tests/test_language_mechanics_v3_fixture.py
```

Commit summary：

```text
8 files changed
5189 insertions
41 deletions
```

No fixed artifacts：

```text
language_mechanics_v3_manifest.json = absent
language_mechanics_v3_development.json = absent
language_mechanics_v3_selection.json = absent
language_mechanics_v3_final.json = absent
language_mechanics_v3_fixture_publication_receipt.jsonl = absent
language_mechanics_v3_fixture_publication_result.json = absent
language_mechanics_v3_fixture_publication_failure.json = absent
```

Phase-16 receipt/failure、Phase-17A artifact/evidence 和用户其他工作树文件均未进入该提交。

## Retained verification evidence

Implementation commit 前的验证结果：

```text
Phase-17B focused = 32 passed
Phase-17A + Phase-17B focused = 50 passed, 4 deselected
repository-safe = 2321 passed, 8 deselected
documentation consistency = 6 passed
py_compile owner/test = exit 0
Trellis context = valid
git diff --cached --check = no finding
fixed publication paths = all absent
```

四个 Phase-17A deselections 是 provenance-freeze 已记录的 obsolete zero-anchor assertions；四个 Phase-16
deselections 是已 spent selection lifecycle assertions。两个 sealed fixture readers 继续 ignored。没有新增
live failure 被排除。

## Documentation-anchor semantics

包含本文和 implementation-record backfill 的 documentation-only commit 是
`phase17b_implementation_documentation_anchor_commit`。一个 commit 不能在自身内容中稳定命名自己的
identity，因此本文不伪造该值。

后续 constants-only source freeze 必须从 Git history 读取该 documentation commit，并把以下 exact values
写入 owner constants：

```text
PHASE17B_OWNER_IMPLEMENTATION_COMMIT
  = 119b4adbfa2f0d1b60c217c51318edebc59b55d8
PHASE17B_OWNER_IMPLEMENTATION_GIT_BLOB
  = 2ad79b5f79ef8795ac96fcc098500198d5926325
PHASE17B_OWNER_TEST_GIT_BLOB
  = 65e143ef6de9ee7f9ce5e9a66ff07567d534abb8
PHASE17B_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  = <this documentation-only commit>
PHASE17B_SOURCE_FREEZE_COMMIT
  = <next constants-only commit>
```

Source freeze 不得改变 authored banks、schema、API、error、validator、publication、privacy 或 test semantics。

## Authorization after this anchor commit

本文提交后：

```text
implementation_commit_frozen = true
implementation_documentation_anchor_complete = true
constants_only_source_freeze_authorized = true
fixed_fixture_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

Fixed publication 只有在 source-freeze commit 已完成、clean source identity 检查通过、两次独立 in-memory
render byte-identical 且全部 fixed targets absent 时才获授权。

## Claims boundary

该 anchor 证明 implementation bytes 与 focused-test bytes 已绑定到一个 prior commit。它不证明：

- fixed fixture bytes 已发布；
- receipt-first fixed attempt 已发生；
- authored mechanics evaluator 已运行；
- selection/final、模型、真人或生产效果成立。

论文可以描述“fixture owner implementation and independent-path mechanics are source-bound”，不能描述
“fixture evidence frozen”或“language improvement demonstrated”。

## Post-anchor correction status

该 anchor 提交后、任何 constants-only source freeze 或 fixed publication 前，Phase-17B5 发现原设计要求
source-freeze commit 在产生自身的 source 中硬编码自身 commit hash，形成不可计算的 Git identity
self-reference。因此本文原授予的 source-freeze authorization 尚未被使用，并由
`phase-17b5-v3-source-commit-binding-protocol-correction.md` 暂停。

Implementation commit/blob identities 仍然有效；只有 source-commit binding 与后续 commit order 需要按
Phase-17B5 修正后重新实施和锚定。

## Rollback

若 source freeze 前拒绝该 implementation，应 revert documentation anchor 和 implementation commit；不得只
修改 blob constants 使另一个 source 看起来拥有相同 provenance。Source freeze 后任何 mechanic 变化必须
创建新 reviewed implementation version，不能改写本 anchor。
