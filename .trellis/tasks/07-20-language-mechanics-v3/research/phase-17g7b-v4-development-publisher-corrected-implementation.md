# Phase-17G7B V4 development publisher 修正实现

## 阶段目标、假设与范围

本阶段修正 G7A 暴露的 publisher 证据守恒与文件系统事务缺陷。核心假设是：只有把语义回放、逐操作记账、
inode capability 绑定和终态边界同时收紧，回执才能同时满足“可重放”和“不可由重签名伪造”。

范围严格限制为：

```text
qq_hermes_bridge/language_mechanics_v4_development_publication.py
tests/test_language_mechanics_v4_development_publication.py
本独立研究记录与 G7A 负面记录
```

没有修改 evaluator source/test、公开 API、14/7 governance maps、四个 publisher placeholders、authorization、
event schema/key set、固定路径或统计/门槛语义。

## 实现改动与设计决定

### 精确证据守恒

- 新增 evaluation/success 精确计数基线；`evaluation_completed` 与 `result_intent` 必须等于已完成的输入、
  wrapper 和两次 core 操作，任何 result/failure 预报均被拒绝。
- failure terminal 现在按 prefix 长度、failure stage、result target state 和操作进度验证 exact topology；
  failure 自身五项只有在 terminal committed 证据中才能全为 1。
- 输入 open、read、manifest decode、development decode 在各自真实成功后分别递增；open 失败不再预记 read。
- result/failure create、write、fsync、readback、validation 在各步骤完成后分别递增；短写/EINTR 仍只在同一
  fd/同一事务内完成，不产生第二次事务。

### 完整 evaluator replay

publisher 在生成 result 后，用真实 manifest/development bytes、固定 binding 和冻结 evaluator source 调用
`study.validate_result_bytes`。轻量 identity validator 继续用于公开 artifact identity 与写后 canonical
检查，但不再代替完整 mechanics replay。被 evaluator validator 拒绝的结果不能进入 evaluation_completed。

### 文件系统 capability 与终态

- directory `lstat` 与 opened directory fd 现在要求 device/inode 完全一致。
- receipt create fd 要求 regular、single-link、0644；每次 append 后 writer fd 与 readback fd 要求相同
  device/inode。
- failure append 重新打开 receipt 名称时必须匹配最初 receipt inode，名称替换只能返回保留的 incomplete
  evidence，不能把 terminal event 写入替代文件。
- 新增私有 `result_receipt_append` fault seam，覆盖已完整验证 result target 但 terminal receipt 尚未确认的状态。
- durable terminal success/failure 形成后，close 错误按资源清理处理，不得逆转终态或触发第二种 terminal。

### 阶段与可见性

`input_identity` 在 decode/fault 前显式设置。已验证 result 只有在 create/write/fsync/readback/inode/
validation 全部完成后才可作为 `committed_without_receipt` 暴露；partial target 仍不可见。

## 测试、命令与结果

新增敌对覆盖包括：

- evaluation_completed/result_intent 协同重签名后的未来计数；
- failure artifact 与 failure receipt 协同重签名后的虚假 result 操作；
- full evaluator result replay 拒绝；
- input identity stage、input open/read 精确计数；
- parent directory open redirect；
- receipt writer/readback replacement 与 failure reopen replacement；
- result terminal append 独立故障；
- terminal 后 close error。

唯一 focused 目标：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
34 passed in 0.44s
```

修正前 Trellis 基线与 named checks：

```text
Trellis implement/check context validation = 121 / 121 and 121 / 121
named py_compile = pass, publisher source + focused test
named AST/import/capability scan = pass, 2 / 2 files
git diff --check = pass
publisher corrected working blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
focused-test corrected working blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
```

没有运行 broad pytest、fixed publisher、fixture publisher、artifact regression 或 fixed/future readers。

## 隐私、安全、可观测性与已知限制

```text
fixed manifest/development reads = 0 / 0
repository fixed output creations = 0
future partition operations = 0
spent fixture publisher imports/opens/calls = 0 / 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
real chat/private input reads = 0
```

测试全部使用虚构 bytes 与临时目录。公开错误、outcome repr 和 CLI 契约不增加路径、errno、内容或异常细节。

已知限制：本阶段只证明私有 invented transaction 与公开 validators；不证明 Git/index preflight，不设置
publisher source freeze，不授权固定执行。完整 evaluator validator 在测试中由精确参数的虚构 stub 代替，
正式固定执行仍必须经过后续 committed dual-source preflight。

## 回滚与下一门槛

回滚可返回 G6 implementation commit
`a7090e23c9ade871d740823e0b641a41084c2b65`，但必须保留 G7A 负面证据；该回滚点不再通过独立验收。

下一门槛是先提交本修正 source/test/records，再针对该确切 commit 重新运行同一 focused 与 named checks，
最后单独形成 `phase-17g7-v4-development-publisher-independent-check.md`。在该文档提交前，
post-commit acceptance 仍为 false。

```text
corrected implementation commit = fea0535c9a4c0e54cc9c1586ff449df4e5f3831b
corrected publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
corrected focused-test Git blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
corrected implementation record first Git blob = 4cd0ac5370f59a0bbb00ebde1aa3a1803a120cde
publisher source freeze = unauthorized
fixed development execution = unauthorized
```
