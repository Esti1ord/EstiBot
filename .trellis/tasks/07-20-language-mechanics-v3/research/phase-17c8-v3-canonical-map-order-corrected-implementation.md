# Phase-17C8 canonical map-order corrected evaluator implementation

## Result

已按 Phase-17C7 correction实现 versioned evaluator修正。核心行为：

```text
manifest.partitions = exact role key set
manifest.contract.partition_order = sole semantic partition order
fixed filesystem entry = re-locked behind corrected implementation anchors
old source bb6c47c = spent and retained
```

当前：

```text
focused = 13 passed in 24.29s
canonical/index/evaluator = 42 passed, 4 deselected in 24.60s
repository-safe = 2302 passed, 8 deselected in 188.08s
fixed result = absent
additional fixed development reads after retained failure = 0
selection/final operations = 0
```

## Baseline and correction identities

```text
retained failure commit = 5936d532e1a29fa4e643f68e52fcf6ed631ae2ec
map-order correction commit = 191d254d9c8fe27e1f39cb36b78d18ca77937ff5
corrected protocol blob = 7f9055ed886f67226d6e4fc7c7b2a9e24b2e73da
correction anchor = 2a5a8d98f28ba0502c39c43a6777852bae02ef55
```

旧 source `bb6c47c...` 在 fixed read后确定性失败，未重跑。新实现是新 source identity，不冒充 old recovery。

## Implementation delta

相对 spent freeze source：

```text
study source = 27 additions / 5 deletions
focused test = 22 additions / 1 deletion
```

Source semantic change只有：

1. 新增 correction/failure provenance constants；
2. 新增四个 corrected implementation zero anchors；
3. `_implementation_ready()` 改为检查 corrected anchors，重新锁住 fixed loader；
4. manifest contract要求 explicit `partition_order` list；
5. partition map由 iteration-order equality改为 exact key-set equality。

没有修改 candidate metrics、hard invariants、contrasts、bootstrap、percentile、LOO、gates、privacy、paths、
fixture bytes或seeds。

## Canonical map-order test

新 test先将 invented manifest canonical serialize/parse，确认 parsed map keys是：

```text
development, final, selection
```

随后 validator使用 explicit list：

```text
development, selection, final
```

并通过。Wrong explicit order和missing role均返回 `study_v3:manifest_identity`。Map insertion order不再影响
semantic result。

## Access and rollback

Corrected four anchors当前为zero，所以 source/test implementation阶段：

```text
_implementation_ready = false
fixed loader = anchor_unpinned before lstat/open
fixed result = absent
```

第一次失败时的manifest/development读取不被抹去；本阶段没有新增fixed content read。Result path仍可由新
source在后续独立preflight后使用，因为从未创建过target。

## Verification

```text
focused evaluator = 13 passed in 24.29s
canonical/index/evaluator = 42 passed, 4 deselected in 24.60s
repository-safe = 2302 passed, 8 deselected in 188.08s
py_compile = exit 0
git diff --check = no finding
fixed result absent = true
```

Repository-safe继续忽略四个sealed-family readers；8个deselection仍只属于Phase-16 spent/archived和
Phase-17A obsolete lifecycle。Corrected evaluator的locked tests全部正常运行，无Phase-17C deselection。

## Claims

本阶段只证明 canonical map-order consumer bug在invented tests中修正。Fixed development mechanics仍无
result；不能报告任何contrast或gate方向，更不能外推模型、真人或生产。

## Next gate

```text
corrected_implementation_commit_authorized = pending check
corrected_source_freeze_authorized = false
fixed_development_read_authorized = false
selection_authorized = false
final_authorized = false
```

下一步：独立检查 → corrected implementation commit → documentation anchor → four-constant corrected source
freeze → new preflight referencing retained failure。

## Corrected implementation identities

```text
corrected implementation commit = f0c89f3fa633f9cf8fceaab845d53860f1697254
corrected owner Git blob = 714dd168e1872b31f7f552d04477a794d68b5535
corrected focused-test Git blob = 40bf833ca28d5b053cf8b34f437285f229cd4b26
corrected implementation record pre-anchor blob = 906b48f476862e461f69d1d3fda67ba76d9a1727
corrected check pre-anchor blob = b2d249cb75f10ef39f2750d88884aa9d071d4e2d
```

包含本 backfill 的后续 documentation-only commit 是 corrected implementation anchor。它不修改 source/test
bytes，只授权 corrected four-constant provenance freeze；fixed development read仍为false。
