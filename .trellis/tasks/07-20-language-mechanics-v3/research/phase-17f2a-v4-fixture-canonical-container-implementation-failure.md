# Phase-17F2A V4 fixture canonical-container implementation failure

## Failure decision

V4 pure fixture owner 的首次 exact positive-allowlist test run 失败：

```text
4 passed, 4 failed, 11 errors in 0.63s
```

该结果保留为 implementation-stage negative evidence，不计为 focused success。

## Command

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v4_fixture.py
```

该命令只包含 protocol 明确允许的单一 invented-only test file。它没有 fixed path、fixture artifact reader、
publisher、old future reader 或 broad root。

## Root causes

### 1. Canonical container mismatch

Frozen/slotted dataclasses 使用 tuple 表达 immutable fields。`dataclasses.asdict()` 保留 tuple container；sole
canonical owner 只接受 exact built-in `dict/list/str/int/float/bool/None` tree，因此首个 style-card signing 在
canonical admission 处失败为：

```text
fixture_v4:canonical
```

这不是 source-bank、topology、schedule、style capacity、freshness 或 partition-isolation 失败。它发生在第
一个 style card 序列化前，尚未产生 partition bytes。

### 2. Slots test introspection mismatch

Hostile upstream test 使用 `upstream.__dict__` 构造 forged dataclass；`VerifiedUpstreamContract` 是
`frozen=True, slots=True`，没有 `__dict__`。该测试应使用 `dataclasses.astuple()`，不应削弱 slots contract。

## Observed boundary

能够确认：

- schedule/rank 基础测试已有 4 项通过；
- source import/capability static test 通过；
- failure 在 pure in-memory object signing/setup 中发生；
- fixed V4 artifacts、publisher、receipt、result、failure artifact 均不存在；
- old v1/v2/v3 fixture/source bank/selection/final reads 为零；
- model/search/network/QQ/runtime/process calls 为零。

不能把未执行的 topology/isolation tests 写成通过。

## Authorized correction

允许进行两个 mechanical corrections：

1. 在 canonical boundary 增加 private exact `_json_tree()`，只把 tuple 递归转换为 list；exact dict/list 和
   scalar 保持原值，其他类型 fail closed；
2. hostile test 使用 `dataclasses.astuple()` 构造 forged slots dataclass。

禁止借本修复修改：

- authored text/source banks；
- schedule assignments/counts/seed；
- topology、conditions、schemas、domains；
- style confidence/axes；
- privacy/zero claims；
- fixed publication authorization。

## Next gate

完成上述修正后重新运行同一 exact positive allowlist。新结果无论通过或失败都写入 Phase-17F2
implementation record；若出现不同根因，再创建新的 standalone failure record。
