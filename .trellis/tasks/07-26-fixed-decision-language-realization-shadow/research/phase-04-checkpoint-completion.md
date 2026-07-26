# Phase-04 较大存档点完成记录

## 相对 Phase-03 的行为变化

Phase-03 只输出 role→action reconciliation aggregate，不触发模型。Phase-04 在 exact reconciled action 下游新增一个独立、默认关闭、永不发送的 paired language-realization Shadow：它让同一个固定决策分别经过 control 与 treatment 语言实现，再用确定性门禁比较机械合同。

上游 participation、social role、action、addressee、事实条件，以及搜索、模型路由、fallback 和生产发送都没有改变。Phase-04 不向生产链返回候选，因此用户可见行为仍与 Phase-03 基线相同。

## 本存档点包含的证据

- 一个已接入 runtime Shadow 路径的独立语言变量；
- 17-case 冻结 challenge，13 eligible、4 ineligible，两个 fixture hash 固定；
- exact Phase-03 structured callback 与本地匿名 speaker 映射；
- same-primary-config、pair 内 zero fallback、原子顺序交替和有界后台任务；
- deterministic naturalness/hard gates、固定 admin/Prometheus aggregate；
- no send/context/search/learning/persistence 与 Phase-01～03 异常隔离；
- 15 个 Phase-04 聚焦测试、60 个 Phase-01～04 相邻测试、编译和差异检查；
- 提交后 metrics/admin/runtime-independence 组合回归为 65 passed、1 个既有基线失败；
- 干净 clone 综合与全仓失败分类；
- 12-pair 真实模型 no-send replay 和 4-pair 次要调试 replay。

## 取得的效果

工程效果是把“固定决定后怎么说”变成可独立开关、可回滚、可配对、可观察且不进入生产的实验层。真实模型 replay 中两臂均 12/12 生成成功、11/12 自动接受，10 pair 双过，两个单边通过方向各 1，send 与 protected mismatch 都为 0。

研究效果不是自然度提升：treatment 与 control 各有一次 mimicry hard failure，自动通过率相同。现有证据应记录为零效应/对称，而不是调参后重跑。

## 限制、回滚和后续门禁

- 自动 evaluator 不等于真人判断；
- 样本小、虚构且模型随机性未冻结；
- 没有真人偏好、真实群分布、跨模型或可见 online 证据；
- Phase-04 默认关闭，运行回滚是保持或恢复 `LANGUAGE_REALIZATION_SHADOW_ENABLED=false`；
- 预实现研究冻结是 `2171c80`，Phase-04-only 实现提交是 `3a8d71c`；
- 冻结之后已有独立 OCR 提交进入 main，安全回滚是反做 `3a8d71c`，不得整体重置到 `2171c80`；
- 下一阶段只能是单独授权的人类盲评准备，不得直接启用可见 treatment，也不得在同一阶段调整 prompt、搜索或上游决策。

## 提交位置

- 预实现冻结：`2171c80`；
- Phase-04-only 实现：`3a8d71c`；
- checkpoint 研究记录：本文件的后续独立记录提交。

到达本存档点后暂停引入新变量，等待用户审查。根 goal 保持 active。
