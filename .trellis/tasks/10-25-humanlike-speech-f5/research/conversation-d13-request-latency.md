# D13 / S7：请求级耗时关联与超时分类

日期：2026-11-02；基线/回滚点 `3fc3310`。已知长样本生成约81秒、初始排队约4毫秒，
后续催问才排队约46.6秒；全局模型调用不能严格归到该请求。没有证据支持重写队列或
继续扩大预算。用户指定断网窗口与正常延迟必须分开分析。

采用最小补齐：现有 model_call 加既有请求哈希，父模型/worker 仍以 purpose 区分；
工具完成记录固定名称、轮次、耗时和 returned，不写参数或资料。被取消/异常中断的
provider await 也记录耗时并继续传播取消；完成调用不重复计数。answer_agent 的
TimeoutError 正确归为 timeout，而非 transport_error。模型/worker/工具可能嵌套，
不能把它们的时长简单相加；排队/整轮生成仍看既有 direct_reply_result。

不改变超时、费用、并发、重试、合并、队列或发送行为，也不声称缩短了81秒样本。
本步关闭“缺少请求关联/误标超时”的实现项；真正的性能优化须由新关联数据支持。

验证：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-s7-tests-01 tests/test_answer_latency_observability.py tests/test_reply_lifecycle_observability.py tests/test_runtime_stats_module.py tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py tests/test_subagent_runtime.py tests/test_controller_protocol_recovery.py`。
90 passed，0 failed/error/skipped，pytest_exit_code=0，totals_match=true。两个并发虚构
请求各自关联3次模型调用/1次工具，取消只记一次且继续抛出，字段不含输入正文或参数。

不保存撤回内容，不新增数据流或被动原始身份；回滚独立提交即可。后续按故障时段、
provider/工具耗时、父子模型嵌套和队列分别分析，不能以统计完善冒充实际速度提升。
