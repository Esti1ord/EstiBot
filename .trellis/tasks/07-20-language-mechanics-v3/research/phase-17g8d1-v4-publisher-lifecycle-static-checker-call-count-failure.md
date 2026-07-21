# Phase-17G8D1 V4 publisher lifecycle static checker call-count failure

## Event and conclusion

Phase-17G8D 首次 post-commit static scan 在 exact focused pytest 通过后报错：

```text
34 passed in 0.36s
unexpected private transaction call count:
[142, 397, 405, 570, 593, 632, 648, 791, 337, 441, 463, 497, 770, 785]
```

根因是独立 checker 把 focused test 中 `_publish_in_directory` 的合法 AST call 数硬编码为 12，实际 committed
test 有 14 个。列出的 call sites 均已存在于 accepted invented transaction coverage，并不表示真实 fixed publisher、
fixed Path 或新 capability 被调用。

这是 checker oracle failure，不是 G8C implementation/test、publisher source、lifecycle setup、API、event、count、
filesystem、privacy 或 future-zero failure。Source/test 不需要修改。

## Baseline and exact scope

```text
test-only implementation commit = c722786a224f6557f52f015e05fc16d43ec6b5e1
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
G8C implementation-record Git blob = 9688ef185a6a64a7c10153c54f82b4bafac3062a
publisher source identities = four zero expressions
FIXED_DEVELOPMENT_AUTHORIZED = false
```

首轮命令只运行 exact focused pytest、named py_compile、AST parsing 和 imported-module hostile lifecycle check。
没有运行 broad pytest、real fixed publisher、fixture publisher、artifact regression 或 fixed/future reader。

## Failure mechanism and corrected checker design

错误 checker 仅比较：

```text
len(private _publish_in_directory calls) == 12
```

该断言没有表达真正的安全属性。Focused test 通过 helper、result/error branches 和 filesystem-race cases 共保留
14 个 private call sites；数量本身不能证明它们是否使用临时目录。

修正 checker 改为验证：

- real public `publish_fixed_development` 的两个直接 call sites 只属于 Python-binding rejection 与显式
  pending/mixed/malformed source-gate test；
- private `_publish_in_directory` call 的首参数只来自 `directory` helper parameter、`tmp_path` fixture 或其
  `intended`/`link`/`target` 派生路径；
- focused test 不含 repository fixed fixture path、fixture publisher 或 artifact-regression capability token；
- frozen CLI 中 lifecycle helper、fake public call monkeypatch 都位于 `main` 之前。

不再用错误的 12-call 常量判断安全性。

## Privacy, safety, observability and rollback

```text
real fixed publisher calls = 0
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
source/test changes caused by checker failure = 0 / 0
```

Dynamic hostile check 只在 pending/mixed/malformed state 调用 source gate；frozen CLI 的 public call 已先替换为
fake，并额外把 Path、evaluator 和 private transaction 设为 assertion failure。没有 fixed access。

Rollback 不涉及 source/test；只废弃错误 checker 的 call-count assertion并保留本 failure record。

## Next gate

下一步使用结构化 call ownership/argument-origin checker 重跑 exact AST/import/capability scan。若修正 checker 与
focused/hostile checks 全部通过，继续创建 G8D 独立检查文档；若发现真实 implementation/test blind spot，则另写
新的 standalone failure record，并且只能在 focused test 授权范围修复。

```text
implementation finding = false
checker correction required = true
publisher source change authorized = false
fixed development execution = unauthorized
failure record commit/blob = pending
```
