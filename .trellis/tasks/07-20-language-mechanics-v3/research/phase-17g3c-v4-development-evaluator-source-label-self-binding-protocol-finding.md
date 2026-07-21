# Phase-17G3C V4 evaluator source-label self-binding protocol finding

## Finding、影响与决定

Phase-17G3 独立检查确认 Phase-17G protocol同时要求：

1. pure result顶层 `source_commit` 表示 evaluator constants-only source-freeze commit；
2. bytes wrapper把 externally supplied source label与一个内置 provenance-freeze constant精确比较；
3. source-freeze commit只做 constants-only replacement，且 source不硬编码自身 commit；
4. 当前冻结计划只有四个 prior-implementation identity placeholders，不含可预先固定的 self commit constant。

这四项不能在同一 Git commit中同时成立。一个 commit不能可靠地把自身尚未形成的 commit hash写入决定该 hash
的 source bytes；静默把 source label改成 implementation commit或 documentation anchor又会改变顶层字段语义。

当前实现因此只做 exact built-in string、lowercase 40-hex和 implementation-frozen admission；它没有伪称完成
无法自证的 exact self-label equality。该行为必须由 standalone protocol correction明确为：pure owner验证
label shape与 prior identities，separate publisher/preflight用 repository/index证据把 external label精确绑定到
evaluator source-freeze commit。完成 correction + documentation anchor之前，不得提交 Phase-17G2 implementation
或进入 source freeze。

## Baseline 与 scope

```text
Phase-17G protocol commit = e3d73318a38a511ba2a842439af5ef163cdb563b
Phase-17G documentation anchor commit = 940691dcf53ace3338584c4012cde829bb3f4306
evaluator implementation constants = four all-zero placeholders
FIXED_DEVELOPMENT_AUTHORIZED = false
publisher/preflight = not implemented
fixed input read/execution = unauthorized
```

本 finding只审查 committed protocol、current pure source/test和 identity topology；没有读取 fixed manifest、
development或任何 sealed future artifact。

## Rejected silent alternatives

- 不把 documentation-anchor commit冒充 source-freeze commit；
- 不新增一个需要硬编码自身 commit的 circular constant；
- 不从 mutable owner、HEAD、environment、filesystem或 process推导 expected source；
- 不删除 external source label，也不放松 lowercase exact built-in type contract；
- 不让 pure evaluator获得 Git/index/repository能力。

## Required protocol correction gate

Correction必须显式冻结：

- pure wrapper只验证 externally supplied source label的 exact built-in/lowercase-40 shape以及四个 prior identity
  constants已冻结；
- publisher内置 evaluator source-freeze commit/blob，并把该 exact label传给 wrapper；
- committed preflight用 HEAD/index/related-scope projection验证 publisher与 evaluator两个 source labels；
- result replay继续精确绑定 caller-supplied evaluator label；
- source mismatch在 publisher/preflight的 earlier source/index boundary拒绝，pure owner不访问 repository；
- hostile invented tests仍可用 invented lowercase source label，且 fixed execution必须等 correction、anchor、
  source freezes和 preflight全部提交后才授权。

## Privacy、安全、observability 与 rollback

```text
fixed manifest/development reads = 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
repository capability added to pure owner = false
fixed result/receipt/failure created = false
```

本 finding不含 fixture leaves、chat、identifier、URL、prompt、secret或 private path。Rollback点仍是
Phase-17G documentation anchor；uncommitted implementation可在 correction前继续审查，但不得形成 frozen claim。

```text
protocol correction required = true
implementation commit authorized before correction anchor = false
finding record commit/blob = pending
```
