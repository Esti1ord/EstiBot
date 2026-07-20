# Phase-17E1 V3 typed-context selection protocol anchor

## Anchor decision

Phase-17E tracked-selection protocol 已以独立 commit 冻结：

```text
protocol commit = bf66c441eaf1983d748b7451e2817af8fe834b46
protocol Git blob = 8dc7a498d6a231f728fe21057a6a6dff2be9147e
protocol path = .trellis/tasks/07-20-language-mechanics-v3/research/phase-17e-v3-context-tracked-selection-protocol.md
```

该 commit 先于任何 Phase-17E source、test、authorization manifest、receipt、result、failure、selection locator
或 selection read。Protocol 正文没有声明自身 commit；本文只绑定已经存在的 commit/blob，避免 Git identity
self-reference。

## Frozen scope

Anchor 固定以下不可在实现中静默修改的合同：

- pure selection owner 与 receipt-first publisher 的能力分离；
- nested mechanics source 与 outer/receipt/failure publisher source 的双身份；
- selection/manifest committed aggregate identities和development prior evidence；
- 29 个 outer selection gates及nested 21-gate镜像；
- strict typed N/A、legacy 61/92、non-fragment和fragment-only分析；
- authorization manifest + independent anchor 的非自指source binding；
- receipt-first Git-index v2/v3 + optional opaque TREE projection；
- selection single logical read、one pure wrapper call、two internal core evaluations；
- mechanics false gate、execution failure、no-retry和final-zero边界；
- exact commit sequence、standalone research records和paper claim limits。

## Current absence and access state

在本 anchor 阶段：

```text
pure selection owner source = absent
selection publisher source = absent
selection authorization manifest = absent
selection receipt/result/failure = absent
selection locator/index lookup/path/stat/open/read/hash/decode/evaluate = 0
final locator/path/stat/open/read/hash/decode/evaluate = 0
```

未读取 selection/final fixture，未运行任何 publisher，也未调用旧 Phase-16 selection owner或 Phase-17D spent
publisher。

## Authorization boundary

本 anchor commit 后只授权 protocol 步骤3：

```text
authorized next = pure selection owner + invented in-memory tests + standalone implementation record
publisher implementation = unauthorized
authorization manifest = unauthorized
tracked selection execution = unauthorized
final = unauthorized
```

Pure owner 实现必须：

- 无 Path/filesystem/CLI/fixed basename/final capability；
- pin protocol commit/blob、base pure evaluator、development evidence和completion audit；
- 用新的 external source label产生selection-binding nested mechanics；
- 深验nested 21 gates、source/binding/canonical/signature/expected bytes；
- 只产生symmetry diagnostics，不构造outer envelope或publisher operation claims；
- 测试只使用 invented payload，不读取 manifest/selection fixed bytes。

## Rollback

在 pure owner implementation commit 前，rollback 只回滚本 anchor doc/commit，不修改 protocol commit。Protocol
若被发现有新歧义，必须建立新的 protocol correction + anchor，不在 source 中自行解释。
