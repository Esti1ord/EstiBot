# Phase-17F2B V4 upstream digest-shape implementation failure

## Failure decision

在为 `VerifiedUpstreamContract` 增加 Git-index conformance artifact SHA-256/Git blob 后，第二次 focused
verification 失败：

```text
4 passed, 4 failed, 12 errors in 0.58s
```

该结果是新的 implementation failure，不覆盖 Phase-17F2A，也不计为 success。

## Root cause

`verify_upstream_contract()` 把 commit/Git blob 与 SHA-256 放入同一 tuple，并统一要求 lowercase 40-hex。
`INDEX_CONFORMANCE_SHA256` 合法长度为 64，因此 upstream guard 在任何 partition build 之前错误地返回：

```text
fixture_v4:upstream
```

正确合同是：

```text
commit and Git blob = 40 lowercase hex
SHA-256 = 64 lowercase hex
```

## Boundary

- 失败发生在 pure upstream capability minting；
- 未构造 style card、case、partition 或 artifact bytes；
- 未创建 fixed path、publisher、receipt、result 或 failure artifact；
- predecessor future reads、model/search/network/QQ/runtime/process calls 为零；
- py_compile、diff check 和 Trellis validation 仍通过，但不能抵消 focused pytest failure。

## Authorized correction

只允许把 identity guard 分为 exact 40-hex 与 exact 64-hex 集合，并新增 literal identity test。不得改变
source banks、schedule、topology、conditions、artifact hashes 或 protocol constants。

## Next gate

修复后重新运行相同 exact positive allowlist。若通过，再进行完整静态/identity/diff/Trellis 检查；若出现
不同根因，继续建立独立 failure record。
