# Phase-04 独立检查记录

## 检查目标与边界

检查对象是相对预实现冻结 `2171c80` 的 Phase-04-only 差异。检查不评价回复正文，不读取或保存真实聊天，不调整 treatment，也不把并行 OCR、私有研究草稿或旧任务改动纳入结论。

## 规范与数据流检查

检查覆盖后端目录 ownership、质量、错误处理、日志、跨层复用和 Shadow 研究协议。数据流从 exact Phase-03 structured callback 进入 transient case，再进入有界后台 pair runner，最后只产生 aggregate。生产 proactive object、生产 prompt、搜索、fallback、QQ 发送、上下文和学习路径均保持原样。

关键审计结论：

- callback 传递 exact typed objects，没有重新运行 participation、role 或 action；
- 两臂 prompt 由共同 prefix/suffix 和一个 arm instruction slot 构成；
- pair 只解析一次 primary config，两臂使用同一副本，provider fallback budget 固定为 0；
- order 在 observer 内加锁交替，reset 后从 control-first 恢复；
- worker 被 bounded task set 管理，创建失败会关闭 coroutine，避免未追踪协程；
- 输出的 `repr`、aggregate、admin 和 metrics 均不含正文或标识符；
- Phase-04 callback、worker、evaluator、aggregate 和 metrics 异常均 fail open，不改变上游聚合或生产返回值；
- 显式搜索请求的无问号路径已加入回归，避免语言实验误吸收搜索变量。

## 自动化检查与结果

1. 聚焦测试：15 passed，覆盖 fixture hash、13/4 资格、pair diff、exact brief、speaker alias、hard failures、order、fail-open、no-send、same-config、capacity、metrics 隐私。
2. Phase-01～04 相邻测试：60 passed，证明新 callback 未破坏 participation、social-action 和 role-action 行为。
3. Python 编译检查通过。
4. 差异空白检查通过。
5. 干净 Phase-04 clone 综合门禁：108 passed、1 failed。唯一失败是 HEAD 既有 runtime-independence 规则命中非 Phase-04 模块中的 `subprocess` 导入。
6. 干净 Phase-04 clone 全仓：2837 passed、1 skipped、32 failed。失败分类均属于冻结基线或受锁定工件影响，没有 Phase-04 测试失败。
7. 实现提交后的 metrics/admin/runtime-independence 组合回归：65 passed、1 failed；唯一失败仍是同一个既有 `subprocess` independence 基线。

## Good、Base、Bad 检查

- Good：eligible local-context case 形成一对同配置生成，且 `send_attempts=0`、protected mismatch 为 0。
- Base：disabled、upstream inactive、ineligible、无模型配置和容量满均为零模型调用。
- Bad 防护：输出依赖排序、fallback、正文日志、真实 speaker key、生产 prompt 注入、上下文/学习写入均被实现边界或测试禁止。

## 结论与限制

Phase-04 实现满足 default-off、same-model、no-fallback、no-send、aggregate-only 和异常隔离门禁。独立检查只能证明工程与机械合同成立，不能证明 treatment 比 control 更自然，也不能消除随机采样噪声。

预实现研究冻结为 `2171c80`，Phase-04-only 实现提交为 `3a8d71c`。由于两者之间包含独立 OCR 提交，安全回滚是反做 `3a8d71c`，而不是重置 main 到预实现冻结。
