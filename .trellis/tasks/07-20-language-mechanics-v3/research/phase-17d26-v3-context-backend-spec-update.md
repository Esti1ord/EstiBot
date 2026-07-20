# Phase-17D26 V3 context backend spec update

## 阶段目标

在 Phase-17D fixed development evidence commit
`1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88` 之后、completion audit 和任何 tracked-selection protocol
之前，把当前已经冻结的构念、能力、错误、artifact 和禁止重试边界写入 backend specs。

本阶段只更新规范和研究记录，不修改 evaluator、publisher、fixture、receipt、result、gate、统计或任何
fixed artifact 字节。

## 基线与触发原因

既有 backend specs 已覆盖：

- Phase-17B fixture 构造、三分区、一次性发布和 sealed access；
- Phase-17C evaluator、13/14 retained false gate 和 development artifact；
- future selection suite 的基本 reader exclusion。

但它们尚未覆盖 Phase-17D 的新事实：

- `context_reference_fit`、`context_continuity_fit` 与 typed
  `support_retention_fit` 的构念拆分；
- fragment support 的严格 N/A 代数；
- legacy、typed、non-fragment 和 fragment-only 四个分析视图；
- evaluator 无文件系统能力、publisher 为唯一 fixed reader 的职责分离；
- 未授权 pre-receipt 读取失败和 spent source；
- 21/21 development result、四事件 receipt 和固定 artifact 身份；
- publisher/evaluator 均已 spent，后续测试只能只读；
- completion audit 只能授权起草 selection protocol，不能直接打开 selection。

如果不更新规范，后续 selection owner 或 repository-safe suite 可能重新引入 fixed loader、误把 N/A 当
通过、运行已经 spent 的 publisher test，或把 development pass 误写成 selection/human/runtime 成功。

## 规范改动

### Directory structure

新增并解释：

- `language_mechanics_v3_context_study.py`：纯 object/bytes evaluator；
- `language_mechanics_v3_context_publication.py`：唯一 receipt-first fixed reader/publisher；
- `tests/test_language_mechanics_v3_context_development_artifact.py`：只读 evidence reader。

同时固定 future selection suite 必须排除 fixture authoring/artifact、Phase-17C artifact、Phase-17D active
evaluator lifecycle、publisher lifecycle 和 Phase-17D artifact replay readers。

### Quality guidelines

新增 Phase-17D 专节，固定：

- 三层 context 构念和不变的 primary weight；
- typed N/A 的分子、分母、pass/fail 禁入规则；
- 四类消融和 complete-case 原子；
- LX/LM、事实、搜索、人格、隐私、对象和沉默的不可补偿边界；
- pure evaluator 与 sole publisher 的双 source identity；
- retained unauthorized read；
- evidence commit、receipt/result identity、21/21 gates 和 operation counts；
- spent publisher/evaluator 与 selection/final authorization 边界。

### Error handling

新增两个固定错误序列：

- `study_v3_context:*` 纯 evaluator 错误；
- `context_publication:*` publisher 错误。

明确区分 type、binding、length-band、metric、receipt、evaluation、result、failure 和 evidence
inconsistency，并规定 content-free failure 不能包含输入、候选、路径、异常或 evaluator aggregate。

### PRD 状态纠正

- 将遗漏 LX 的“五条件”更正为六条件 `L00/L10/L01/L11/LX/LM`；
- 根据 evidence commit `1ec9edb...` 勾选 development evaluator 与 deterministic replay 已通过且
  future partition access 为零；
- selection owner、tracked selection、conditional final、全量 repository-safe 和最终 completion audit
  仍保持未完成，避免把 development milestone 误写成 V3 Definition of Done。

## 隐私、安全与回滚

- 未读取或引用 selection/final 内容；
- 未运行 fixed publisher；
- 未写入真实聊天、QQ 标识、prompt、URL、搜索证据或私有路径；
- 未修改固定 artifact；
- 如规范审查失败，只回滚本阶段 spec/doc diff，不触碰 evidence commit `1ec9edb...`；
- 任意 artifact 不一致只保留为新发现，不删除、覆盖、重发或重试。

## 验证计划

本阶段要求：

1. specs 中所有 source、artifact、count 和 gate 身份与 committed evidence 一致；
2. `git diff --check` 通过；
3. Trellis implement/check JSONL 有效；
4. Phase-17D artifact-only regression 继续 5/5 通过；
5. focused/repository-safe 验证显式排除会调用 spent fixed entry 的历史测试；
6. 不运行 publisher CLI，不读取 selection/final。

## 当前授权边界

完成本阶段并提交后，只授权建立独立 Phase-17D completion audit。Completion audit 若逐项确认生命周期、
构念、artifact、隐私和 suite exclusion 均通过，才可授权起草一个全新 tracked-selection protocol；仍不
直接授权 selection 读取或执行。
