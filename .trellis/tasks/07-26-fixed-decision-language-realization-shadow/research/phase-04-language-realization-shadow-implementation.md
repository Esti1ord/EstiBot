# Phase-04 实现记录：固定决策语言实现 Shadow

## 阶段目标、假设与范围

本阶段直接填补 Phase-03 之后的语言实现缺口：在参与、社会角色、社会动作、回复对象和事实条件全部固定后，只比较最终表达合同。假设是 treatment 会减少助手式、报告式、冗长或语气错位的机械失败，同时不增加硬失败。

本阶段不改变参与阈值、角色、动作、addressee、搜索、模型路由、生产 prompt、fallback、队列和发送。自动评价只代表合同遵守，不代表真人偏好。

## 基线、变量与实验条件

- Phase-01 checkpoint：`3ba0688`；
- Phase-02 checkpoint：`417dd6e`；
- Phase-03 implementation：`2cea549`；
- Phase-03 checkpoint record：`d8f2b84`；
- Phase-04 预实现冻结：`2171c80`。

唯一变量是 control 与 treatment 的语言实现指令。Pair 内复用 exact Phase-03 `ReconciliationResult`、完整 `ReplyBrief`、匿名化上下文、同一 primary HTTP 配置、同一输出上限、同一 evaluator 和相同事实边界。调用顺序按原子序号交替，pair 内禁止 fallback、重试和 best-of-n。

首轮只接收 A5 speak、reconciled treatment 非空、`local_context`、非事实/搜索、非敏感冲突和非高风险的窗口。显式“搜一下/查一下/查查”即使没有问号也被排除。

## 实现内容与设计决定

1. 新增 `language_realization_shadow.py`，集中拥有资格判断、本地 speaker 映射、paired prompt 结构、arm 顺序、确定性评估和固定聚合 schema。
2. Phase-03 observer 新增 transient structured callback，传递 exact candidate、snapshot、A5 observation、Phase-02 briefs、technical flag 与 reconciliation result，不重算上游状态。
3. Runtime 新增 default-off gate、同一 primary config adapter 与有界后台 pair worker。默认 pending 为 2，配置硬限制为 8。
4. 每个 arm 只调用一次 primary HTTP 路径，并把运行统计的 group scope 清空；任何 arm 失败形成 incomplete pair，不调用 fallback。
5. 两个生成正文只在内存中存在到评估结束。评估覆盖 naturalness guard、助手式 framing、内部标签、URL、新数字、搜索叙述、persona 越界、模仿和敌意语气。
6. Admin 与 Prometheus 只公开固定低基数聚合；Phase-04 异常只进入自身错误计数，不污染 Phase-01～03。
7. README、环境示例和 codegraph 记录 default-off、no-send、same-model/no-fallback 与数据流边界。

## 隐私、安全、可观测与回滚

- 输入 speaker 只映射为本地 `P1...Pn/BOT`；最多 9 个 turn、每条最多 300 字。
- 不保存 prompt、模型正文、真实 ID、topic、URL、异常文本或模型/provider 标识。
- 不发送、不写上下文、不进入风格学习、不触发搜索、不建立 review store。
- 普通运行统计只保留固定 purpose、arm、成功布尔、长度和时延。
- 运行回滚只需关闭 `LANGUAGE_REALIZATION_SHADOW_ENABLED`；默认值就是关闭。
- 预实现研究冻结为 `2171c80`；Phase-04-only 实现提交为 `3a8d71c`。
- 因冻结之后已有独立 OCR 提交进入 main，安全源码回滚是反做 `3a8d71c`，不得把 main 整体重置到 `2171c80`。

## 冻结数据与自动化验证

冻结 challenge 共 17 个完全虚构 case：主 fixture 16 个，quoted supplement 1 个；其中 13 个 eligible、4 个 ineligible。

- 主 fixture SHA-256：`b129d4a7b6ad8e590c52af52aa79a5681976c7ba03590448122c07f47505d288`；
- supplement SHA-256：`6594a1dd8703c3272b9fb06bced170cd6ec979dbaacd173e7adf1a1ddcc669fb`。

本轮工作树验证：

- Phase-04 focused：15 passed；
- Phase-01～04 adjacent：60 passed；
- `py_compile`：passed；
- `git diff --check`：passed。

此前在仅含 HEAD 与 Phase-04 hunks 的干净 clone 中，综合门禁为 108 passed、1 failed；唯一失败是冻结基线已有的 runtime independence `subprocess` 检查，来源于既有模块，不是 Phase-04 引入。干净 clone 全仓为 2837 passed、1 skipped、32 failed；失败均归属于既有私有/锁定研究工件、文件 mode、旧 language-mechanics 或同一 independence 基线，Phase-04 聚焦测试没有失败。

## 已知限制与下一门禁

当前 transport 不能固定 seed/temperature，配对差异仍包含采样噪声；自动 guard 不能替代真人判断；首轮样本小且为虚构 replay，不能支持跨群、跨模型或真实分布泛化。

只有独立的人类盲评阶段获明确授权、使用 invented 或 opt-in 数据、每对至少两名 reviewer，并通过事实、addressee、隐私、搜索和打断 hard gate 后，才可讨论可见 treatment。本阶段不授权生产发送。
