# Phase-17G7A V4 development publisher 敌对独立检查失败

## 阶段目标、假设与结论

本阶段在 Phase-17G6 实现提交后进行独立敌对检查。假设是：原有 23 项聚焦测试虽然全绿，但仍可能没有覆盖
“重签名后仍自洽”的证据伪造、目录与回执名称替换竞态，以及终态之后的资源释放异常。

首次新增敌对测试后的唯一执行目标为：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
7 failed, 24 passed in 0.55s
```

该负面运行确认 Phase-17G6 提交不能通过独立验收，提交
`a7090e23c9ade871d740823e0b641a41084c2b65` 自此被后续修正实现取代。固定发布仍未获授权。

## 基线、变量与实验条件

```text
Phase-17G6 implementation commit = a7090e23c9ade871d740823e0b641a41084c2b65
publisher source blob = 4cc923b48b03a2c810d007bf8aa61ec9c1451e1b
focused test blob = 804991f16333c0fa7c5bbaec97eee0aaf8a0a1d9
publisher lifecycle placeholders = four zeros
FIXED_DEVELOPMENT_AUTHORIZED = false
```

实验只使用虚构 canonical bytes、pytest 临时目录、私有 fault plan 和 monkeypatch。没有运行宽泛 pytest，
没有读取固定 manifest/development、已耗用 fixture publisher、历史 artifact regression 或未来分区。

变化变量包括：中间事件 operation count、完整 evaluator result replay、输入身份失败阶段、目录 inode、
回执 writer/readback inode、result terminal append、终态 close。观测值包括固定错误码、outcome status、
failure stage、累计计数、回执前缀长度和目标可见性。

## 已确认缺陷

1. `evaluation_completed` / `result_intent` 只检查计数单调性，重签名后可提前声称 result 操作。
2. publisher 只调用轻量 `_result_identity`，没有用真实输入调用 evaluator 的完整 result replay validator。
3. `input_identity` fault 发生时 stage 仍为 `input_read`。
4. 目录 `lstat` 与随后打开的 directory fd 没有按 device/inode 绑定。
5. receipt writer fd 与按名称重新打开的 readback fd 没有按 device/inode 绑定。
6. 没有 `result_committed` append 的独立 fault seam。
7. durable `result_committed` 之后的 close 异常会倒灌进入 failure preservation，并尝试在成功终态后追加失败。

源码复核还发现两个同拓扑问题：失败终态计数可与 failure artifact 一起重签名伪造；failure terminal append
重新按名称打开回执时未绑定原始 receipt inode。它们在修正阶段加入回归覆盖，不另行读取任何固定产物。

## 隐私、安全、可观测性与回滚边界

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
spent fixture publisher imports/opens/calls = 0 / 0 / 0
future partition operations = 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
real chat/private input reads = 0
```

失败输出只含测试名、固定代码和虚构临时状态；本文不记录聊天、私有标识、提示词、搜索证据、URL、密钥或运行时内容。
回滚点是上面的 G6 提交，但该点只用于审计，不再视为可接受实现。

## 下一阶段门槛

下一阶段只能在 G5C/G5D/G5E 已冻结 API、治理 map、false authorization 和 invented-only 边界内修正 publisher
source/test。每个缺陷必须有回归测试；修正后仅运行同一 focused pytest、named py_compile、两文件
AST/import/capability scan、whitespace 和 Trellis context validation。

```text
failure record first commit = fea0535c9a4c0e54cc9c1586ff449df4e5f3831b
failure record first Git blob = c0a9f0bbaf313e0032199249d5f8c1ace68941cb
publisher source freeze = unauthorized
fixed development execution = unauthorized
```
