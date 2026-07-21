# Phase-17G2A V4 development evaluator card-group scope implementation failure

## 事件、目标与结论

Phase-17G2 pure evaluator 在强化 10-group topology 守卫后的第二次 invented-only focused run 中失败。失败来自
`_core` 对 `card_groups` 的函数作用域引用错误，不是 fixture mechanics、typed applicability、bootstrap、gate
threshold 或固定输入结果。

本次运行必须作为独立 implementation failure 保留；它不覆盖此前首轮 `5 passed`，也不被后续修正后的通过
结果抹去。

## Baseline、变量与实验条件

Baseline：

```text
Phase-17G protocol commit = e3d73318a38a511ba2a842439af5ef163cdb563b
Phase-17G documentation anchor commit = 940691dcf53ace3338584c4012cde829bb3f4306
pure evaluator source = uncommitted Phase-17G2 implementation
focused test source = uncommitted Phase-17G2 invented-only tests
fixed development authorization = false
```

本次唯一 material variable 是在 `_validate_inputs` 已有局部 `card_groups` 投影之外，新增 `_core` 的
`group_tokens == card_groups` topology assertion，却没有在 `_core` 自身作用域重新构造该局部值。

## Exact command 与结果

运行的唯一 pytest allowlist：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
```

该命令前同一 shell invocation 只对两个 named files执行 `py_compile`。pytest 结果：

```text
2 failed, 3 passed in 0.81s
failed nodes:
- test_payload_api_is_mechanics_only_and_preserves_ablation_algebra
- test_bytes_admission_exact_replay_and_resigned_mutation_rejection
fixed public error = not reached; internal Python NameError
failure location = _core topology guard before bootstrap construction
```

两个 node 都由同一 `NameError: card_groups is not defined` 失败，不能把它们计成两个独立机制失败。测试没有
扩展到 fixture、publisher、artifact regression、repository root或任何 broad pytest target。

## Capability、privacy、observability 与安全边界

```text
invented in-memory payload use = yes
fixed manifest reads = 0
fixed development reads = 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
fixture publisher imports/calls = 0 / 0
historical artifact reader imports/calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
real chat/private input reads = 0
```

失败 traceback 只包含 source/test symbol和 invented aggregate fixture repr；未记录真实聊天、QQ identifier、URL、
prompt、secret、private path、固定 fixture leaf或 future artifact identity。没有生成 receipt、result、failure fixed
artifact，也没有改变 fixed authorization。

## 修正与 rollback

最小修正是在 `_core` 取得 verified cards后，以当前函数内的 card order构造：

```text
card_groups = [card.group_token in verified card order]
```

随后 topology assertion仍比较 case-discovered group order和 verified card order，不放宽 10×12 group、4×3
session或 family atom守恒。若后续 focused run仍失败，应创建新的 standalone failure record；不得删除本记录或
把 assertion移除来换取通过。

## 下一 gate 与提交身份

下一 gate 是重新运行相同 exact focused allowlist，并确认 corrected scope能进入完整 A0-A6、3000-draw shared
schedules、24-gate result replay。此 failure record与最终 Phase-17G2 implementation record应在同一实施提交中
保留，但由不同文档表达正负证据。

```text
failure record commit = pending
failure record Git blob = pending
```
