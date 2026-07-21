# Phase-17G3B V4 development evaluator AST checker allowlist failure

## 事件与结论

Phase-17G3 首次 named AST/import/capability scan 错误地把两个 exact executable files 的标准
`from __future__ import annotations` 标记为 non-allowlisted import。该结果证明 checker allowlist 不完整，不证明
evaluator 或 test 具有 filesystem、CLI、repository、publisher、historical reader或 future-partition能力。

本 verification-scope failure独立保留；后续通过不得覆盖它。

## Baseline 与 exact scope

```text
source = qq_hermes_bridge/language_mechanics_v4_study.py
test = tests/test_language_mechanics_v4_study.py
scanner = external one-shot AST walker
fixed development authorization = false
```

Scanner只读取以上两个 named source files。它验证 import roots、direct dangerous-name calls和外部持有的真实
sealed-role/domain/reader literals；没有读取任何 fixture artifact。

## Result

```text
scan result = failed
finding count = 2
finding class = from-import allowlist omission
finding module = __future__
executable capability finding = none
```

## 修正

把标准纯语法模块 `__future__` 加入 checker import allowlist，然后以同一两个 exact files重新运行。不得删除
其他 forbidden imports、dangerous direct calls或外部 sealed literal checks。若修正后出现新的 finding，必须
建立新的 standalone record。

## Privacy、安全与 rollback

```text
fixed manifest/development reads = 0 / 0
future partition path/stat/open/read/hash/decode/evaluate/import = 0
publisher/artifact regression imports/calls = 0 / 0
network/model/runtime/search/OCR/OneBot/QQ/process calls = 0
```

记录不含 fixture leaves、chat、identifier、URL、prompt、secret或 private path。

```text
failure record commit/blob = pending
```
