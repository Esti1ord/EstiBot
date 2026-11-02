# D11 / S5：有界本地计算

日期：2026-11-02；基线/回滚点 `54f16eb`。复用当前父模型工具循环，只有已构造单群
controller 的请求增加 calculate。模型自主调用，不添加按关键词触发或必调比例。

实现 Decimal 四则运算/括号/一元符号；不使用 eval、不执行名称/函数/属性/幂运算。
512 字符、128 AST 节点、32 层、34 位精度和有限数值范围限制 CPU/输出；除零/不支持/
越界返回固定错误。结果以文本数值和 rounded 标记返回，继承普通观察的未核实性质。
单位、时间边界、税前税后/总净量仍由模型明确，算式算对不等于前提正确。

不新增外部 API、存储、模型或 worker 能力；不变更既有工具/轮次/时间/token 总预算。
普通群、controller 关闭及视图回退均不暴露该工具。原发送、撤回、群隔离边界保持。

验证命令：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-s5-tests-01 tests/test_calculator.py tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py tests/test_conversation_controller_runtime.py tests/test_conversation_candidate_runtime.py tests/test_conversation_source_handoff.py tests/test_subagent_runtime.py tests/test_subagent_tools.py`。
结果：145 passed，0 failed/error/skipped，pytest_exit_code=0，totals_match=true。
覆盖精确小数、跨午夜算式、单位换算、扣减口径、舍入、危险/过大表达式及实际 runtime
模型选工具→本地结果→计划→正文。输入均虚构；没有 QQ/provider 调用。

这是确定性运算能力的实现验收，不宣称模型一定会选择正确公式或消除所有数字错误。
回滚撤销本步提交；不整体 reset，也不扩大群范围。其他事实错误继续按 S4 的条件合同处理。
