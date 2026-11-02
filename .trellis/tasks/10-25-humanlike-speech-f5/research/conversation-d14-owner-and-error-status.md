# D14 / S8：执行状态和失败类别准确显示

日期：2026-11-02；基线/回滚点 `288b7d6`。修复旧理解 active=true 容易被当作当前请求
实际执行旧理解的问题。管理员状态现在区分配置、资格、优先路径、仅回退；明确 active
不代表每次请求实际执行。context 替代旧理解/要点，release/continuity 才启用其最终审查。

请求使用现有 runtime_stat 记录固定 answer_owner 和已有请求哈希，反映实际选中的
controller/legacy_understanding/native；视图超预算回退由真实请求决定，不用全局开关
推断。选择后仍可能来源失效或0轮取消，不把选中当作成功完成。

旧“理解校验失败”改为准确的格式异常，流程异常与来源不匹配分别描述；旧提示仍在
失败回声识别中，防止历史错误提示被当作正常答案重发。HTTP 调用统计只补合法数字状态码，
不记 provider 响应；402 可独立识别为接口拒绝，不武断断定欠费或把它计为理解错误。

验证：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-s8-tests-01 tests/test_answer_flow_status.py tests/test_generation_failure_notices.py tests/test_admin_routes.py tests/test_admin_state_responsiveness.py tests/test_conversation_controller_runtime.py tests/test_answer_latency_observability.py tests/test_controller_protocol_recovery.py tests/test_runtime_stats_module.py`。
160 passed，0 failed/error/skipped，pytest_exit_code=0，totals_match=true。
覆盖实际 controller、群外、真实视图预算回退、native、旧开关同时开启、候选审查状态、
失败提示发送/历史注记、旧提示回声和私有字段排除。全部使用替身 I/O。

本步不改选路、参与、费用、历史删除或数据权限；普通群模型流程不变，仅修正诊断口径。
独立提交可撤销；本步不宣称改善语义质量或完成长期运行验收。
