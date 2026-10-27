# Context 阶段：首轮上线及回退记录（2026-10-27）

## 目标、授权与证据边界

直接目标是验证同源信息视图、统一决策及表达上下文在真实点名/名字接话中的可用性、
对象归属和自然表达。用户最新明确要求“没问题，继续。完成后开始测试群上线”。
据此启动开发性质的单群试运行，不将此前离线验收门槛视为已经通过。
新 A/B 表单的 24 例人工评分仍全部留空；真实对照的 19 对正文、4 次共同沉默和
1 次真实@规划失败原样保留，没有重跑，也没有代填标签。

本阶段是用户新授权下提前开始的受限试用，区别于详细设计 F 中“离线确认完成后的
正式验收窗口”。120 例新鲜确认与人工语义门仍未满足；不允许借此扩大群范围、
宣布 C2 胜出或宣布整套计划验收完成。

## 基线与上线条件

代码基线 `d17b43f`，实现包括 `1dbd032`；既有工作区 watchdog 等未提交改动保留。
本轮没有修改运行代码、提示词、主模型、工具、角色、概率、预算或原始评价。
基线 A1/B/候选均关闭，原生回答、动作目录、transcript 渲染和名字入口已启用。
仅新增以下四个私有配置值：

- `CONVERSATION_VIEW_ENABLED=true`
- `CONVERSATION_VIEW_TEST_GROUP_ID=<既有测试群>`
- `CONVERSATION_CONTROLLER_ENABLED=true`
- `CONVERSATION_CANDIDATE_STAGE=context`

选择 context 是因为 C1/C2 已完成一次真实来源对照且有完整机械回归。
相对于原生产路径，这次启用的是累计 A1/B/C1/C2 组合；**不是只改变 C2 的线上消融**，
不能把所有效果归因于 C2。D1、D2、D3、E2 候选未启用，压缩策略维持原样。
没有引入辅助模型，未恢复旧 F5、普通自发机会或私聊。名字沿用原有准入入口，
新控制器判断对象/参与价值；名字不是发言义务，真实@仍是义务。
因此本窗口不能用于验收“普通自发50/模型沉默30”的完整主动参与配额。

## 检查、上线与实际结果

上线前定向回归：**92 passed，11.59 秒**。

```sh
./venv/bin/python -m pytest tests/test_conversation_candidate_runtime.py tests/test_conversation_controller_runtime.py tests/test_conversation_view_runtime.py tests/test_conversation_expression.py tests/test_conversation_plan_repair.py -q
```

补充私有本地 smoke 复用既有测试隔离与虚构消息，替换全部模型和发送 I/O：
两次非法来源规划后，真实@产生一次平台失败提示；名字候选零发送。
失败提示 `failure_notice_sent=true` 与实质回复 `replied=false` 分开，不能计成有效正文。
首次 smoke 误把失败提示当成 `replied=true` 而断言失败；核对既有返回合同后只修正
smoke 断言，源码未变；首次输出和复核输出均保留，两个场景最终通过。
这不是对旧真实失败的重跑，也未放松来源校验。

此前完整验证仍为 **5985 passed / 18 frozen failures / 1 skipped / 0 errors /
0 unexpected**，实际退出码1；本轮仅配置/记录改变，未重复完整套件或宣称全绿。

变更前确认队列、worker、direct/proactive inflight 和平台 pending calls 全部为0。
仅添加四个配置，解析后的其他配置逐项相同；私有回滚记录保留原四项均不存在的状态。
执行 `systemctl --user restart qq-bot.service` 后，实际启动时间为
**2026-10-27 13:59:29 Asia/Shanghai**，以此作为本窗口起点。
首次验后服务 active/running、NRestarts=0，QQ 连接已确认在线、心跳未过期。
管理接口确认测试群 view/controller eligible=true、stage=context，范围计数1；
抽查一个既有普通群，view/controller eligible 均为false。
主文字路径 configured/ready=true；备用模型原本 disabled，仍保持关闭，不能声称主备均可用。

只读健康检查及本地模拟没有发送试探群消息，也没有额外调用外部模型。
初次部署核验不等于自然流量已产生合格回复；后续按实际 trace 区分
规划失败、失败提示、模型沉默、发送取消、传输失败与实质回复。

## 隐私、回滚与观察

私有部署快照、补充 smoke、配置变更记录和操作脚本位于
`reports/conversation-context-trial-20261027/`（Git 忽略、目录0700、文件0600）。
共享记录不包含群号、聊天、原始提示、模型输出、凭据或来源 URL。
保留群隔离、撤回/删除、已有成本和时间预算、凭据保护与 SSRF 校验。

回滚仅移除本轮添加的四项，不覆盖其他配置；随后重启服务：

```sh
./venv/bin/python reports/conversation-context-trial-20261027/rollout.py rollback
systemctl --user restart qq-bot.service
```

若私有配置块已被他人修改，脚本会停下，避免覆盖后续设置。回滚后应检查控制器/
视图 disabled、服务在线和普通群状态。配置关闭即可恢复先前路径，无数据迁移；
不要重置或清理包含他人工作的 Git 工作区。

下一检查点：自然真实@、名字直呼、间接提名的结果及延迟；新增人工自然度使用1–5整数。
任何串群/撤回失效/重复发送或真实@被可选规则吞掉，都应暂停该路径并保存证据。
正式验收仍需补齐人工语义评价；旧要求的72小时/100条完整参与样本仅在适用的后续
参与窗口计算，不把本次受限接话试用的运行时间和流量自动当成完整门槛已通过。
增加其他候选变量或扩大范围前先复核本次结果。

## 首轮停止：开关生效但实际投影回退

截至14:02:24，窗口内最近trace有1条sent；进一步核对发现该条没有controller_plan，
也没有C2表达交接，而使用原理解表单。旧提示106条消息、34461字符，包装开销使其
回退旧投影，故不能当作新回路成功。随后在队列及平台pending均为0时运行上述rollback
并重启，首轮窗口关闭。四项配置已移除，其余保持不变。

下一项唯一修复是[包装预算余量](conversation-loop-view-headroom.md)，保留原选中资料、
全局预算和群范围。通过验证后独立重新起算，不将首次普通旧路径回复混算为C2样本。
