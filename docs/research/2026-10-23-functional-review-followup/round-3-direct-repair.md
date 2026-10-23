# 第三轮：主备切换后的有界自然度修复

日期：2026-10-23。基线：`4bac2a9`。依据：根审查报告第十一节，以及用户
“继续查看文档追加部分，然后继续修复”的新指令。本轮直接改善直接回复的可靠性，
只调整自然度修复可用的调用预算，不引入其他研究变量或新的数据流。

## 问题、对照与改动

旧政策把首稿与修复共用两次 provider 调用。主模型失败、备用成功但首稿不自然时，
guard 会进入唯一一次修复，底层预算却拒绝所有实际请求。旧测试证明安全首稿能
保留，但不能证明修复可用。历史记录保留，不追溯修改成“旧测试未通过”。

本轮选择最小局部调整：在既有唯一一次修复调用前，给 scoped ContextVar 重新
分配两次预算。首稿最多两次、修复最多两次，整次最多四次；不增加循环、不按
purpose 绕过 admission，不引入新 route owner。继续主→备用，沿用 distinct-route
判断及 direct/strong profile。`finally` 恢复原 ContextVar token，跨请求和群隔离。

首稿合格立即返回；修复后优先发送合格修复，之后按既有规则恢复安全候选。
不可用或不安全的两稿仍返回明确失败，不发送 meta/control 文本。guard 关闭行为
保持 Phase-6 原样；主动发言不增加请求。M5 仅补充低层 helper 与 prompt helper
优先级区别的注释。规范同步到新的两次首稿加两次单修复合同。

## 成本、安全与回滚

本次有意将 guarded direct 最坏调用数从二提高到四，代价是失败/修复场景费用与
最坏总等待上限可增加。逐次请求的 timeout、token、文本上限和原切换开关不变；
不声称存在新的整轮总期限，也不声称真实回复质量/延迟已经有流量统计。
没有新增外部端点或历史发送范围。群隔离、有效删除、凭据保护、SSRF、私聊及
主动开关保持原有边界。测试仅使用虚构输入和 mock provider，不发送 QQ 探针。

撤回本轮 runtime 中修复入口的三行即可恢复旧两次调用政策；用本轮实现提交的
`git revert` 可连同测试与规范一致撤回，不需要数据迁移，不 reset 用户工作区。
部署回滚后应重新编译、重启既有服务并检查健康、QQ 在线和关闭开关。

## 验证

入口均为 `./venv/bin/python scripts/verify-tests.py --output-dir <新目录> [测试路径]`。
每次输出 manifest、JUnit、pytest.log、result.json，保留 pytest 原始非零退出码。

- `/tmp/qq-hermes-round3-red`：先更新原预算测试的预期，产品未改时 **1 failed**；
  实际只调用首稿主/备用，修复未调用，复现 M3。
- `/tmp/qq-hermes-round3-targeted`：**260 passed，0 failed，0 error**。覆盖 transport、
  direct lifecycle、guard/replay、prompt envelope、model client、generation service、
  group files/isolation、memory/history、admin responsiveness、answer wrapup，以及
  上轮标点/短页面修复。
- 新增 12 项参数化/异常/并发用例，更新原预算用例。矩阵验证实际模型客户端调用数
  1/2/3/4、接受 fallback 不修复、失败后安全首稿恢复、空答/不安全输出可见失败、
  角色保持、guard-off 原行为、异常恢复外层预算及并发群隔离。
- 开发中两次中间运行发现测试夹具缺少必填字段以及对原失败模板/guard-off plain
  prompt 的错误假设，已修正测试 setup/assertion；未据此调整生产行为。

- `/tmp/qq-hermes-round3-full`：**5148 passed、18 failed、1 skipped、0 error**，
  共 5167 项，pytest 624.27 秒，真实退出码 1。18 项失败身份与冻结清单完全一致，
  无新增失败。新增 12 项均已纳入这次完整运行。未跳过、xfail 或改写旧研究材料。
- 编译及 `git diff --check` 通过。受测 Python 文件当前哈希与定向、全量 manifest
  一致。原始命令、失败身份、环境及指纹见 [round-3-evidence.json](round-3-evidence.json)。

## 提交、部署与后续边界

实现提交为 `87deced`（回滚可 `git revert 87deced`），包含局部产品改动、测试、
规范及本阶段记录。沿用此前提交、重启、上线授权，已重启现有 `qq-bot.service`。
重启前健康/admin 正常，队列/worker/inflight 均为零。没有修改服务 unit 或配置；
该 unit 没有需要屏蔽的 ExecStartPost hook，未重启 NapCat。

PID 从 4172812 变为 693012。启动 9 秒时 bridge 健康、QQ connected=true，
online=false；到 80 秒恢复 online=true，225 秒复查仍在线。后两次 health/admin
均为 HTTP 200，最大耗时 117ms，队列为空，私聊/主动发言关闭。systemd
active/running、退出状态 0、自动重启 0；本次 invocation 的 traceback 及
ERROR/CRITICAL 前缀日志计数为零。部署源码与定向、完整受测哈希相同。
聚合证据见 [round-3-deployment.json](round-3-deployment.json)。

这是无真实 QQ/provider/search 探针的部署健康验收，不代表自然流量的修复成功率、
响应延迟或费用已测量。无新增测试失败、部署健康及关闭开关门槛已满足；本轮在此
存档，不继续增加其他变量。后续若需改变修复路由或整轮超时，应另行评估真实
失败/延迟/成本证据，而非在本轮混入新的策略。
