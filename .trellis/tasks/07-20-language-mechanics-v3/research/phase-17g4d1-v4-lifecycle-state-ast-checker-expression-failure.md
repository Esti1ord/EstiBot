# Phase-17G4D1 V4 lifecycle-state AST checker expression failure

## Event and conclusion

Phase-17G4D post-commit lifecycle AST checker首次运行错误报告 `pending state mismatch`。Test使用 Python source
expression `"0" * 40`构造 identities，而 checker仅调用 `ast.literal_eval`；该标准 helper不求值 string
multiplication，因此 checker把 assignment静默跳过并误判 pending state缺失。

这是 external verification checker的表达式支持错误，不是 committed focused test、identity helper、lifecycle
state或 evaluator behavior failure。本负运行独立保留，corrected pass不得覆盖。

## Baseline and exact scope

```text
test-only implementation commit = 56a477eb7e59dc1bf064ac30b6a90b3e76d83d39
source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
test blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
focused pytest before checker = 22 passed in 80.30s
```

Checker只 AST-parse exact focused test，不 import/execute test或 evaluator，不读取 fixed/future artifacts。

## Failed assertion

```text
checker evaluator = ast.literal_eval only
source expression = tuple containing "0" * 40
reported finding = pending state mismatch
implementation traceback/failure = none
```

Direct source review确认 pending、mixed、malformed、frozen四个 assignments都存在；failure发生在 checker提取层。

## Correction and rerun gate

Corrected checker只增加一个 bounded static evaluator，允许：

- exact string/int constants；
- string multiplied by exact non-bool nonnegative int；
- tuple containers递归包含上述值。

它不执行 arbitrary AST、name lookup、call、attribute、conversion hook或 test module。Corrected run仍必须验证五值
setup、四状态 exact values、isolated monkeypatch contexts、dual APIs、fixture/fixture/canonical frozen boundaries与
canonical signed invented-result helper。

Corrected rerun result：

```text
corrected named lifecycle-state AST assertions = pass
explicit states = 4
explicit setup values = 5
isolated monkeypatch contexts = 8
frozen boundaries = fixture_identity / fixture_identity / canonical
implementation finding = false
```

## Privacy and capability boundaries

```text
source/test modifications = 0
fixed reads = 0
publisher/future operations = 0
import/pytest rerun caused by this failure = 0
```

记录不含 fixture leaves、chat、QQ identifier、URL、prompt、secret、search evidence或 private path。

```text
failure record commit/blob = pending
implementation finding = false
```
