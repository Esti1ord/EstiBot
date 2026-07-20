# Phase-17B6 V3 Source Binding 修正实施记录

## 阶段结论

Phase-17B5 的 non-self-referential source-commit binding 已在 owner 和 focused test 中实现。所有 fixed v3
fixture/receipt/result/failure paths 继续 absent；本阶段没有 source freeze 或 publication attempt。

Prior identities：

```text
original fixture implementation commit
  119b4adbfa2f0d1b60c217c51318edebc59b55d8
original implementation documentation anchor
  29928ae4a37c63d4b6feb4569361814ec4676990
source-binding correction commit
  f0485ed9e3fd13abfe617e123c7d48cdf3522823
source-binding correction documentation anchor
  d9a6fcf8abec8f43027f3446087cdae06aaf530e
```

Corrected source/test 已形成 distinct commit
`5fc4f8b88fba0163c052c67b089b86a9467c8e63`，其 documentation anchor 由 Phase-17B8 backfill。Fixed
publication 仍未授权。

## Implemented changes

### Correction provenance constants

Owner 新增并固定：

```text
PHASE17B_SOURCE_BINDING_CORRECTION_COMMIT
PHASE17B_SOURCE_BINDING_CORRECTED_PROTOCOL_GIT_BLOB
PHASE17B_SOURCE_BINDING_CORRECTION_PRE_ANCHOR_GIT_BLOB
PHASE17B_SOURCE_BINDING_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT
```

这些 identities 都来自 owner source 之前已存在的 commits/blobs，不形成自引用。

### Removed self-reference

删除：

```text
PHASE17B_SOURCE_FREEZE_COMMIT
```

`_implementation_ready()` 从五个 pending anchors 改为四个 prior identities：implementation commit、owner
blob、test blob 和 implementation documentation anchor。

### Publication entry

`publish_fixed_bundle` 继续先做：

```text
type(source_commit) is str
lowercase 40-hex exact match
implementation anchors ready
```

删除 owner 内部：

```text
source_commit == hardcoded source-freeze self commit
```

Owner 不读取 HEAD、branch、index 或 process state。Actual source commit 由外部 clean-source procedure 证明后
传入，并由 receipt/result/failure exact round-trip。

### Publication result schema

`protocol_identities` 删除 nested：

```text
phase17b_source_freeze_commit
```

保留八个 prior protocol/implementation identities。Actual source commit 只保存在：

```text
result.source_commit
failure.source_commit
receipt_event.source_commit
```

这样 source identity 有单一语义位置，不会出现 nested constant 与顶层 label 不一致。

## External clean-source binding procedure

后续 constants-only provenance freeze commit 形成后，fixed CLI 以前必须由 checker 执行：

1. `git rev-parse <freeze>^{commit}` 获得 exact prior commit；
2. `git show <freeze>:qq_hermes_bridge/language_mechanics_v3_fixture.py` 与当前 owner bytes 比较；
3. `git show <freeze>:tests/test_language_mechanics_v3_fixture.py` 与 frozen corrected-test blob 比较；
4. 审计 corrected implementation anchor 到 freeze 的 owner diff 只有四个 prior identity replacements；
5. 验证所有 fixed targets absent；
6. 将 `<freeze>` 作为 CLI `--source-commit`；
7. publication receipt/result 后续保存该 exact value；
8. evidence commit/read-only regression 再证明 Git object、source bytes 和 artifact label 一致。

这些 Git commands 属于 checker，不属于 owner 的 zero process/index/HEAD counts。Owner 仍是 data-first、
offline-only。

## Source-label tests

新增：

```text
test_external_source_commit_label_roundtrip_and_exact_rejection
```

验证：

- 任意 exact built-in lowercase 40-hex label 在 result 与全部 11 个 receipt events 中 byte-identical；
- publication result `protocol_identities` 不含 nested source-freeze key；
- uppercase 40-hex 被拒绝；
- 39-char label 被拒绝；
- `str` subclass 被拒绝；
- non-string 被拒绝；
- 所有 invalid label 在 output directory probe/receipt creation 前失败，目录保持空。

原 independent receipt oracle 继续逐行重算 source equality、previous hash、event hash 和 signature。

## Fixture construct non-change

本修正不改变：

- L00/L10/L01/L11/LX/LM；
- authored text、style cards、wrong-group mapping、echo phrases；
- three-turn contexts、targets、candidates、fingerprints；
- partition topology、schedules、privacy、canonical domains；
- receipt event chronology、no-replace、partial failure 或 no-retry semantics。

Current source-freeze 前 dry-run identities：

| Role | Bytes | SHA-256 |
|---|---:|---|
| development | 724479 | `6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab` |
| selection | 733530 | `4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23` |
| final | 720985 | `9ff849ab63269694025c4f051fabb0bb3895f1350b57b1` |
| manifest | 11106 | `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` |

上表仍是 pre-freeze dry run，不是 fixed artifact evidence。

Temporary source label `2`×40 的 publication mechanics：

```text
result bytes = 4739
result SHA-256 = 217ceb09428aeb3e38ab266466f12b178c903340c1efa7d10b39059886e1e43e
receipt bytes = 11084
receipt events = 11
terminal event = result_committed
```

Result/receipt identities随 source label 改变是预期行为；partition/manifest bytes 不依赖 source label。

## Verification

Focused corrected owner：

```text
33 passed in 13.58s
```

Additional required checks before corrected implementation commit：

```text
Phase-17A + corrected Phase-17B focused = 51 passed, 4 deselected in 15.44s
repository-safe regression = 2322 passed, 8 deselected in 175.88s
py_compile = exit 0
documentation consistency = 6 passed in 0.03s
Trellis validation = implement 20 / check 20 valid
exact source diff = no whitespace finding
fixed-path absence = all seven targets absent
```

相对 Phase-17A baseline `2289 passed, 8 deselected`，新增 33 项全部为 Phase-17B focused tests；没有既有
live test 失败。

## Privacy and claims

本修正只处理 source label。没有读取真实聊天、QQ identifier、prompt、URL、搜索 evidence、runtime state、
real Git index 或旧/future fixture。

当前可以声称 source-label mechanics 通过 invented temporary round-trip；不能声称 fixed source commit 已绑定、
fixed publication 已完成或 language effect 成立。

## Authorization

```text
corrected_owner_tests_complete_in_worktree = true
corrected_implementation_committed = true
corrected_implementation_documentation_anchored = true
constants_only_provenance_freeze_authorized = false
fixed_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## Next order

1. documentation-only corrected implementation anchor；
2. constants-only provenance freeze，只回填四个 prior identities；
3. external exact source comparison；
4. 唯一 fixed publication attempt。

## Corrected implementation identities

```text
corrected implementation commit
  5fc4f8b88fba0163c052c67b089b86a9467c8e63
corrected owner Git blob
  7a3f590982aeafdfaf34ad53c3068b08358fc8cb
corrected focused-test Git blob
  e8a59c2843c989ac3869a164bea0c431c2e7d1ad
corrected implementation record pre-anchor blob
  8c096573c5da9336a4aa75b6d007be9f5fbd3a79
corrected check record Git blob
  a19973351f0e5b2781bb80c2eb5a6e69bf5da1d9
corrected documentation anchor
  this documentation-only commit; full identity pinned by provenance-freeze record
```

## Rollback

Corrected implementation commit 前，可以整体恢复 owner/test 并删除本文，但不能继续使用 self-referential
protocol。Commit 后若拒绝修正，应 revert corrected implementation 和 anchor；不得重新授权旧 self-commit gate。
