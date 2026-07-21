# Phase-17G3A V4 development evaluator hostile-envelope test fixture failure

## 事件、目标与结论

Phase-17G3 独立检查在补充 exact public-envelope hostile coverage 后，第一次 focused run 得到
`1 failed, 20 passed`。唯一失败来自测试把非 canonical 的 `b"{}"` 当作 canonical mechanics bytes，导致
`DevelopmentEvaluation` 按更早的 canonical admission 边界返回 `study_v4:canonical`，而测试错误地期待
`study_v4:result_schema`。

这是 independent-check test fixture 的 precedence 错误，不是 evaluator 的 typed mechanics、A0～A6、bootstrap、
gate 或 fixed-input 结果失败。本负运行仍作为独立记录保留，不由后续通过覆盖。

## Baseline、变量与实验条件

```text
Phase-17G protocol commit = e3d73318a38a511ba2a842439af5ef163cdb563b
Phase-17G documentation anchor commit = 940691dcf53ace3338584c4012cde829bb3f4306
pure evaluator = uncommitted Phase-17G3 correction state
focused test = uncommitted invented-only Phase-17G3 check state
fixed development authorization = false
```

本 run 的新增变量是一个 forged `DevelopmentEvaluation` constructor case。该 case 原本用于证明 payload-only
envelope 不得同时携带 result bytes，但其 mechanics bytes 自身先违反 canonical bytes contract，因此测试没有
到达 intended result-schema boundary。

## Exact command 与结果

唯一 pytest allowlist：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
```

Result：

```text
1 failed, 20 passed in 78.22s
failed node = test_public_api_types_and_content_safe_errors
actual fixed error = study_v4:canonical
incorrect expected error = study_v4:result_schema
```

此前 named `py_compile` 对 evaluator source 与 exact focused test 均通过。本 run 没有扩展到其他 pytest target。

## 修正与不变量

最小修正是使用 canonical owner render 的空 exact dict bytes作为 mechanics envelope，再保留非空 result bytes。
这样 canonical boundary通过，hostile case才精确验证 payload-only envelope 在 result-schema boundary被拒绝。

不改变：

- public API、metric、24 gates、threshold、seed、draw count或 schedule；
- fixture、manifest/development expected identity；
- source-freeze placeholders或 fixed authorization；
- selection/final sealing与 future-zero capability。

## Privacy、安全、observability 与 rollback

```text
invented in-memory inputs = yes
fixed manifest/development reads = 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
fixture publisher/artifact regression imports or calls = 0
filesystem/network/model/runtime/search/OCR/OneBot/QQ/process calls = 0
```

输出只包含 fixed error code、test node和 aggregate pass/fail count；没有记录 fixture leaf、chat、identifier、URL、
prompt、secret或 private path。若修正后仍失败，必须建立新的 standalone failure record。

## 下一 gate

重新运行相同 exact focused allowlist；通过后继续 named AST/capability、diff、Trellis validation，并在
Phase-17G3 independent-check record中记录所有 material findings与修正。

```text
failure record commit/blob = pending
fixed development execution authorized = false
```
