# D17：综合复核与授权测试群上线

日期：2026-11-02。用户明确要求综合检查，无上线阻塞后直接部署到既有测试群。
八步改动见 D15，运行阻塞修复见 D16；部署包含实现提交 `a102942` 和复核修复 `40fdff0`。
这是有限范围试运行，不宣告自然语境归属/事实/语气的最终质量门禁已经通过。

## 复核结论

来源 metadata → envelope → structured prompt → controller → 表达交接的传递、
来源/群/请求/epoch 校验、截断保留、确定性计算边界、工具阶段、修复额度、被动日志
字段和真实 @ 约束均已复核。入组判定仍绑定唯一的信息视图测试群；没有额外辅助模型，
没有强制工具/子任务调用、增预算、改候选阶段或开启主动发言。

上线前发现并修复状态记录同步 I/O 占用事件循环的问题，保留实际观测时间和顺序。
40 项状态/连接回归与 182 项合同回归通过。此前实现的 826 项联合回归仍保留，计数
与本次全仓库验证重叠，不相加。

## 最终全仓库验证

命令：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-plan-rollout-final-full-20261102`。
在提交 `40fdff0` 与既存工作区运行，**6235 passed、18 failed、1 skipped、0 error**，
pytest_exit_code=1，totals_match=true，耗时 688.089 秒。

18 项失败全部严格匹配原历史冻结研究清单，18 项均实际执行；unexpected_failed 和
errors 均为空。未跳过这些测试、改门禁、改冻结哈希或把退出码重写为成功。
另一个原有 collection skip 是 `tests.test_language_mechanics_v4_fixture_artifacts`。
初次全库发现的 7 项非冻结失败已按现有产品合同修正，见 D16；最终完整运行中均通过。
因此结论是“无新增产品回归”，不能写成“全仓库全绿”。

原日志、JUnit、结果与源码/依赖清单在上述目录。上线前后验证全部 **631** 个受测
Python 源文件哈希与本次 manifest 一致。保留工作区原有未提交的 watchdog 集成及其他
改动，未声称这是完全干净的 Git artifact，也未把他人修改提交到本次修复中。

另外，shell 语法、Python 编译和 diff whitespace 检查通过。既有 search_eval 的
64 类评分 1.0、feedback_learning_eval 的 4 例全部通过；participation_study 和
participation_role_study 的失败列表均为空，后者 held-out gate=true。全部是既有
虚构离线夹具，不是本次语义效果或实际参与质量证明，也没有因此启用主动发言。

## 部署操作与初次验证

重启前：配置文件无重复定义，与运行进程所有对应值一致；回复队列、活跃 worker、
直接/主动在途回复计数均为零。回滚检查通过，受测源码未变化。

执行 `systemctl --user restart qq-bot.service`，新进程于 **2026-11-02 17:43:42 CST**
进入 active/running。该实例服务多个群，本次沿用原共享服务部署方式；新回路仍只在
已授权测试群生效。没有改 `.env`、群配置、模型路由、预算或数据库结构。

初次重启后检查：

- `/health` 正常；反向 WebSocket 已连接、QQ 在线，心跳未过期。
- 测试群 controller eligible=true、stage=context；视图 scope_group_count=1。
  群外 controller/subagent eligible=false。
- answer_flow 的优先流程为 controller，旧理解为 inactive/fallback_only。
- 两套普通主动发言入口及私聊均关闭；父模型与 worker 预算与重启前一致。
- availability recording=true、errors=0、当前状态 online；自动重启计数为零。
- 私有配置摘要与重启前相同，受测源码清单匹配。未发送诊断 QQ 消息或新增模型试答。

安全快照和操作脚本保存在本地 `/tmp/esti-plan-rollout-20261102/`。研究记录不复制
私有配置、原始聊天、身份、prompt、provider 响应或原始堆栈。

**最终短时复查**：17:46:21 CST，距重启请求 159 秒。服务与连接仍正常，自动重启
计数保持零；availability 仍 recording=true、errors=0、online。543 条重启后文本日志
中启动完成一次，ERROR/CRITICAL/Traceback、watchdog 超时和自动重启记录均为零。
631 个受测源码哈希及配置摘要仍一致。此检查只证明启动及短时运行正常，未收集足够
自然回复以评价本次语义质量，也不能外推长期无阻塞。

## 回滚与剩余限制

本次核验生成 `implementation-with-availability-u0.patch`，覆盖 `9e07c38..40fdff0`
的运行代码变更；`git apply --reverse --unidiff-zero --check` 在当前工作区通过。
使用零上下文是为了保留与生命周期相邻的既存 watchdog 修改；普通带上下文补丁
在此处冲突，不能强行覆盖。真正回滚前必须重新 check，确认没有后续编辑；随后反向
应用并重启同一服务。单步实现也有独立提交，不能用全工作区 reset 丢弃无关修改。

S2 的小样本无明确增益、D15 的无依据扩写/偏硬语气结果继续保留；部署健康不是语义
验收。状态记录修复也不证明底层磁盘阻塞根因已消失。后续观察自然请求中的归属纠正、
事实口径、协议失败与耗时，按版本和断网窗口分组；不自动扩群或恢复主动发言。
