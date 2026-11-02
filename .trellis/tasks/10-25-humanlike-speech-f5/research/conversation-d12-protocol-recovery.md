# D12 / S6：减少可避免的协议失败并保留细分原因

日期：2026-11-02；基线/回滚点 `893bf62`。D5 已复现两类机制，但没有原 trace 可以
证明它们对应每次历史错误；本步不把九次历史失败全部归为一个原因。

最小修复：计划接受后隐藏 choose_delivery；模型读取新资料使旧计划失效后，再恢复
提交入口。对非法来源、重复计划、缺少计划、字段/发送对象和读取阶段提供具体提示。
旧校验不放宽，失效来源不能被修复成有效，一次共享修复和总预算不增加。

新增固定 controller_protocol 统计，复用请求关联哈希，保存原因枚举、轮次及是否还
有修复机会。错误提取不转换原始异常；统计白名单丢弃原始参数、正文、身份和未知值。
这样撤回清除详细 trace 后仍可统计结构失败种类，不恢复或保留已撤回聊天。

验证：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-s6-tests-01 tests/test_controller_protocol_recovery.py tests/test_conversation_controller.py tests/test_conversation_plan_repair.py tests/test_conversation_social_plan.py tests/test_conversation_expression.py tests/test_conversation_candidate_runtime.py tests/test_calculator.py tests/test_subagent_runtime.py tests/test_subagent_budget.py`。
188 passed，0 failed/error/skipped，pytest_exit_code=0，totals_match=true。
虚构回归证明：错误裸消息号得到明确反馈后可修复；重复计划被拒绝但可返回正文；连续
错误两次即终止；读取后恢复入口；真实 runtime 产生两条关联正确的内容安全诊断。

没有网络/model/QQ I/O。通过代表协议合同，不代表线上失败率已降低；部署后的自然流量
可用新细分类统计验证。回滚撤销本步提交，保留此前诊断和负面历史证据。
