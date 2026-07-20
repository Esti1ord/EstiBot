# Phase-17B5 V3 Source Commit Binding 协议修正

## 修正结论

Phase-17B implementation commit 和 documentation anchor 已形成、所有 fixed v3 fixture/receipt/result/failure
paths 仍 absent 时，source-freeze 推演发现原协议包含不可实现的 Git identity 自引用：

```text
PHASE17B_SOURCE_FREEZE_COMMIT = <包含该常量的 commit 自身 hash>
```

同时公开 publication owner 要求：

```text
source_commit == PHASE17B_SOURCE_FREEZE_COMMIT
```

Git commit hash 取决于 tree，tree 取决于 source blob，source blob 又包含该 commit hash，因此没有一般可行的
有限求解过程。使用零值、猜测值、documentation commit 或实现 commit 代替都会把错误 identity 写入 durable
receipt/result。

本修正在任何 source freeze、fixed receipt 或 artifact 出现以前移除该自引用。Actual source-freeze commit
仍被 exact 记录和审计，但作为 owner 运行后才存在的外部 label，通过 CLI、receipt/result 和后续 Git
evidence 绑定，而不是硬编码在产生它的 source 中。

## 发现时的历史状态

Prior implementation commit：

```text
119b4adbfa2f0d1b60c217c51318edebc59b55d8
```

Prior implementation documentation anchor：

```text
29928ae
```

完整 identity 必须由本修正提交后的 documentation anchor 从 Git history 回填。

发现时：

```text
fixed_fixture_paths_absent = true
fixed_receipt_absent = true
fixed_result_absent = true
fixed_failure_absent = true
source_freeze_not_attempted = true
publication_not_attempted = true
```

因此可以在不改写任何实验结果或 spent attempt 的情况下修正协议。

## Exact protocol change

### Removed owner constant

删除：

```text
PHASE17B_SOURCE_FREEZE_COMMIT
```

### Readiness gate

`_implementation_ready()` 只要求以下四个 prior identities 非零且为 lowercase 40-hex：

```text
PHASE17B_OWNER_IMPLEMENTATION_COMMIT
PHASE17B_OWNER_IMPLEMENTATION_GIT_BLOB
PHASE17B_OWNER_TEST_GIT_BLOB
PHASE17B_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
```

它们均来自 owner source 之前已存在的 Git objects，不形成循环。

### Publication source argument

`publish_fixed_bundle(*, source_commit: object)` 继续只接受 exact built-in lowercase 40-hex。删除：

```text
source_commit == hardcoded self commit
```

Owner 不读取 HEAD、index、branch 或 process state，也不自行判断当前 checkout。External clean-source
procedure 必须在调用前：

1. 形成 constants-only source-freeze commit；
2. 用 `git show <source-freeze>:<authorized-path>` 与当前 owner/test 做 byte comparison；
3. 验证从 implementation anchor 到 source-freeze 的 owner diff 只包含四个 prior identity replacements；
4. 验证 focused test 与 frozen test blob byte-identical；
5. 验证 fixed targets absent；
6. 将 exact source-freeze commit 作为 CLI 参数。

这些 Git/process operations 属于外部 checker，不属于 owner 的 zero process/index/HEAD counts。Owner 接收 label
后将其写入 receipt 每个 event、publication result/failure 顶层，并在 retry 中由 spent receipt 固定。

### Result protocol identities

`protocol_identities` 删除：

```text
phase17b_source_freeze_commit
```

保留 exact keys：

```text
phase17a_completion_audit_commit
phase17b_protocol_commit
phase17b_protocol_pre_anchor_blob
phase17b_protocol_documentation_anchor_commit
phase17b_owner_implementation_commit
phase17b_owner_git_blob
phase17b_test_git_blob
phase17b_implementation_documentation_anchor_commit
```

Actual source-freeze identity 只出现于 result 顶层 `source_commit` 和 receipt event root `source_commit`，避免
重复、冲突或自引用。

## Why alternatives were rejected

### 猜测或迭代 commit hash

Commit SHA-1 是 source tree 的散列输出，不应依赖找到包含自身 hash 的 fixed point；协议不能建立在未证明
存在且计算不可行的 fixed point 上。

### 使用 implementation/documentation commit 冒充 source freeze

这两个 commits 的 owner constants 仍为 zero，不是实际允许 publication 的 source bytes，会产生虚假
provenance。

### Owner 读取 HEAD

会引入 Git process/repository capability，违反 bytes/data-first owner、zero process 和显式外部 source binding
边界，也会受 branch/worktree/index 状态影响。

### 完全不记录 source commit

会削弱后续 artifact 与 source 的可追溯性。修正保留 exact source commit，只改变绑定位置。

## Security and trust boundary

修正后的 source binding 是 protocol-scoped external attestation，不是对恶意管理员不可绕过的硬件信任根。
如果操作者故意传入错误 40-hex，owner 本身无法发现；但后续 evidence commit、publication record、Git blob
comparison 和 read-only regression 必须 fail closed。

论文必须表述为：

> source commit is externally bound and durably recorded by the receipt/result chain

不得表述为：

> the owner cryptographically discovers its own executing commit

## Required implementation and tests

修正 anchor 后必须：

1. 删除 owner source self-commit constant；
2. readiness gate 从五项改为四项；
3. result protocol identities 删除 nested source-freeze key；
4. publication entry 删除 self-equality check；
5. 更新 zero-anchor/static tests；
6. 增加 arbitrary valid lowercase source label round-trip test；
7. 增加 invalid/subclass/uppercase source rejection；
8. 保持 receipt/result 每处 source label exact equality；
9. 重新运行 focused、independent oracle、repository-safe、compile、docs、Trellis 和 fixed-absence checks；
10. 形成新的 corrected implementation commit 和 documentation anchor，旧 implementation commit 继续保留。

## Commit order and authorization

1. commit 本 protocol correction 和 protocol exact diff；
2. documentation-only anchor 回填 correction commit、corrected protocol blob 和 correction-record pre-anchor
   blob；
3. 实现 owner/test correction；
4. 独立 payload/receipt/source-label check；
5. distinct corrected implementation commit；
6. corrected implementation documentation anchor；
7. constants-only provenance freeze 只回填四个 prior identities；
8. external source comparison 后执行唯一 fixed publication。

当前：

```text
corrected_owner_implementation_authorized = false
constants_only_source_freeze_authorized = false
fixed_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## Claims boundary

该修正不改变六条件、authored text、context、style cards、schedules、fingerprints、canonical partition bytes
construct、receipt event chronology、privacy 或 evaluator gates。它只修复 source provenance 的循环依赖。

由于 corrected owner 尚未提交，当前不能声称 source binding 已实现；只能声称不可实现的旧 gate 在任何
fixed attempt 前被识别并冻结修正方案。

## Rollback

修正提交前可恢复 protocol diff 并删除本文。修正提交后若拒绝，应 revert correction 和 anchor；不得回到
self-referential source freeze 并以伪造常量继续 publication。Fixed receipt 一旦出现，本修正版本即 spent，
后续变更必须新建 version。

## Correction commit anchors

Source-binding correction commit：

```text
f0485ed9e3fd13abfe617e123c7d48cdf3522823
```

Corrected Phase-17B protocol Git blob：

```text
ce884401d17820e8d804af1664687e514577436f
```

Correction-record pre-anchor Git blob：

```text
358b9bdd25537c659f493f2be67887875388a222
```

Prior implementation documentation anchor：

```text
29928ae4a37c63d4b6feb4569361814ec4676990
```

包含本 backfill 的后续 documentation-only commit 是 source-binding correction documentation anchor；它不能
在自身内容中稳定命名。该 anchor 提交后：

```text
corrected_owner_implementation_authorized = true
constants_only_source_freeze_authorized = false
fixed_publication_authorized = false
```

Corrected owner/test commit 与其 documentation anchor 完成后，才重新授权 constants-only provenance freeze。
