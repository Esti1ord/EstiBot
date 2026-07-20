# Phase-17B9 V3 Fixture Provenance Freeze

## Phase decision

本阶段把 corrected fixture owner implementation 的四个 prior Git identities 写入 owner，形成 external
source-label publication 以前的 provenance-aware source freeze。

本阶段 source semantic diff 精确限制为四个 zero-anchor replacements；不改变 fixture、candidate、context、
style card、schedule、canonical、receipt、filesystem、privacy、CLI shape 或 error taxonomy。

Fixed fixture/receipt/result/failure paths 继续 absent；本阶段不调用 fixed publication entry。

## Prior identities

Corrected implementation commit：

```text
5fc4f8b88fba0163c052c67b089b86a9467c8e63
```

Corrected owner implementation blob：

```text
7a3f590982aeafdfaf34ad53c3068b08358fc8cb
```

Corrected focused-test blob：

```text
e8a59c2843c989ac3869a164bea0c431c2e7d1ad
```

Corrected implementation documentation anchor：

```text
c9b44728cb38146a5e3be1a6ea9a4ea58f5f534b
```

Source-binding protocol correction：

```text
correction commit = f0485ed9e3fd13abfe617e123c7d48cdf3522823
correction anchor = d9a6fcf8abec8f43027f3446087cdae06aaf530e
```

## Exact source diff

```text
PHASE17B_OWNER_IMPLEMENTATION_COMMIT
  "0" * 40
  -> "5fc4f8b88fba0163c052c67b089b86a9467c8e63"

PHASE17B_OWNER_IMPLEMENTATION_GIT_BLOB
  "0" * 40
  -> "7a3f590982aeafdfaf34ad53c3068b08358fc8cb"

PHASE17B_OWNER_TEST_GIT_BLOB
  "0" * 40
  -> "e8a59c2843c989ac3869a164bea0c431c2e7d1ad"

PHASE17B_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  "0" * 40
  -> "c9b44728cb38146a5e3be1a6ea9a4ea58f5f534b"
```

不存在 `PHASE17B_SOURCE_FREEZE_COMMIT` 或其他 self-reference constant。Actual source-freeze commit 只能在本
commit 形成后由 Git history 得到，并将在 publication 时作为 external exact CLI label。

## Test transition

Corrected implementation test blob 中有两个 pre-freeze lifecycle tests 会在四 anchors 非零后失效：

```text
test_protocol_constants_public_api_static_ownership_and_fixed_absence
test_cli_shape_is_exact_content_free_and_inert_while_unpinned
```

它们分别要求 constants 为 zero/public entry 返回 `anchor_unpinned`。Freeze 后运行它们不仅语义过时，第二项
还会触发真实 fixed publication entry，因此必须 exact deselect，不能修改 frozen test blob，也不能运行后再
清理 artifact。

其余 31 项 focused tests继续覆盖所有 fixture、independent payload、temporary publication、receipt、hostile、
privacy 和 source-label mechanics。

Provenance-aware checks必须另外证明：

- `_implementation_ready() is True`；
- source diff 只有上述四个 replacements；
- focused test byte-identical to blob `e8a59c...`；
- fixed paths absent；
- default `main([])` inert；
- invalid CLI/source labels 在任何 output probe 前拒绝；
- 不调用 valid fixed publication CLI。

## External source binding after commit

本 provenance-freeze commit 完成后，后续 checker：

1. 读取其 exact full commit identity；
2. 从该 commit 读取 owner/test blobs；
3. 与当前 authorized files byte compare；
4. 验证从 corrected implementation commit 到 freeze 的 owner semantic diff 只有四常量；
5. 验证 fixed targets absent；
6. 以该 freeze commit 作为唯一 fixed CLI `source_commit`。

Owner 不读取 HEAD/index/process。Receipt/result 将实际 freeze commit 作为 top-level/root label 持久化。

## Privacy and claims

本阶段不读取真实聊天、QQ identifier、prompt、URL、search、model、runtime、real Git index、旧 fixture 或
future v3 partitions。Git history identity queries 属于 checker，不属于 owner aggregate counts。

本阶段可以声称 corrected implementation provenance 已写入 source；不能声称 source-freeze commit 已由本文
预知、fixed publication 已发生或 language effect 已验证。

## Required checks

```text
31 live focused tests, 2 exact lifecycle deselections, 13.56s
Phase-17A/canonical/artifact compatibility = 49 passed, 6 deselected in 13.85s
repository-safe regression = 2320 passed, 10 deselected in 176.22s
py_compile owner/test = exit 0
documentation consistency = 6 passed in 0.03s
Trellis validation = implement 21 / check 21 valid
exact historical source diff = four replacements only
frozen test byte comparison = byte-identical
fixed-path absence = all seven targets absent
```

相对 pre-freeze corrected suite 的 33 tests，两个 deselections 精确对应 zero-anchor/anchor-locked lifecycle；
其余 31 项 mechanics、independent oracle、temporary publication、privacy 和 source-label tests 全部通过。

## Authorization

```text
provenance_source_modified = true
provenance_freeze_committed = true
external_source_binding_authorized = true
fixed_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## Rollback

Commit 前 rollback 是删除本文并恢复四个 zero expressions。Commit 后必须整体 revert provenance-freeze
commit；不得只恢复一部分 constants，也不得保留 publication authorization。Receipt 出现后不允许 rollback
为“未尝试”。

## Freeze commit identity

Provenance-freeze commit：

```text
8276976b8b07524b0c143e87486a65398c9c1bd2
```

Freeze owner Git blob：

```text
5bcec5839ed71813f6e8287672d53404bf9dc975
```

Focused test remains exact corrected blob：

```text
e8a59c2843c989ac3869a164bea0c431c2e7d1ad
```

Actual fixed publication 必须把 freeze commit 作为 external `source_commit`，不得使用后续 documentation 或
evidence commit 替代。
