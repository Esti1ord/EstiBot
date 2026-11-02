# D10 / S4：事实和条件维持同一口径

日期：2026-11-02；基线/回滚点 `23498bc`。只追加一句现有计划指导，要求正文的事实
结论保持证据/point 的条件、比较方向、时间、单位及总量/净量口径；不把假设变成事实，
按需核查影响结论的时效/来源冲突，不因解释或接梗附加没有依据的人物关系或原因。

这是 S2 开发对照中“指代正确仍额外推断”的最小针对性修复。不打开 release/continuity，
不新增统一事实审核模型或免责声明，不改变搜索选择权、费用边界、参与或发送协议。
假设是明确前提可减少口径漂移；机械测试不证明事实正确，尤其不能代替医学或时效事实核验。

回归命令：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-s4-tests tests/test_conversation_attribution.py tests/test_conversation_controller.py tests/test_conversation_expression.py tests/test_expression_rule_retirement.py tests/test_address_semantics.py`。
结果：77 passed，0 failed/error/skipped，pytest_exit_code=0，totals_match=true。
新计算能力单独留给 S5；本步不加工具。保持请求内信息、群隔离、有效
删除和主动关闭，独立提交可回滚。
