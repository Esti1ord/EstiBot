# D16：上线复核发现的状态落盘阻塞修复

日期：2026-11-02；基线 `a3bf1d3`。用户要求综合检查后上线到既有测试群。
本步只修复上线复核中发现的可用性缺口；八步语义改动和既存 watchdog 设置不变。
实现提交：`40fdff0`；最终全仓库复验和部署结果见 [D17](conversation-d17-reviewed-test-group-rollout.md)。

## 证据、假设与范围

复核前共享服务已经自动重启并载入新版状态接口，不能将此次受控重启描述为代码首次
被加载。16 时至复核时的日志显示两次 120 秒 watchdog 超时并退出，随后由 systemd
拉起。两次主事件循环堆栈都位于 availability checkpoint → observe → _write → _open，
包含目录/SQLite 同步 I/O；其他线程也在持久化路径。没有证据断定具体磁盘或锁的根因。

假设：将此被动状态写入移出主循环，能解除该记录路径对接收消息/健康检查的直接阻塞。
这不是磁盘性能修复，也不宣称所有同步 I/O 或自动重启问题已消失。

## 最小实现

- 复用 AvailabilityStore 和原数据库，由一个 daemon writer 按 FIFO 落盘；回调和
  五秒 checkpoint 只提交状态布尔值及观测时间，启动记录也进入相同队列。
- 队列最多 64 条。积压溢出时保留最新状态并将丢失跨度记为 unknown/monitoring_gap，
  不把未知时间报告成在线；原始观测时间避免延迟落盘把时间归属移到未来。
- 停机先移除回调/取消 checkpoint，再在线程中最多等待 5 秒。终止记录不超越待写
  记录；若磁盘仍卡住，不让该 daemon 阻止进程退出，沿用下次启动的未知跨度恢复。
- 不改数据库结构、模型、预算、群范围或发言规则。记录仍无聊天、凭据和原始身份。

## 验证

基线全仓库命令：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-plan-rollout-full-20261102`。
6223 passed、25 failed、1 skipped、0 error，pytest_exit_code=1，totals_match=true；
完整原始结果保留。18 项严格匹配历史冻结研究失败清单，不跳过、改门禁或改哈希。

另 7 项断言经源码/提交核对：4 项未包含 S8 新增 eligible/fallback_only；1 项未包含
早已加入的 usage_reported；1 项仍期待用户已要求移除的缺信息提示；1 项无条件要求
6000 字符预算保留最新历史，忽略固定规则/当前引用可能已占满预算。对应测试同步到
现有合同，并增加 6500 档证明有空间时必须保留最新答案与检索记录；没有为此改产品规则。
这些失败在本轮中明确修复，不冒称都属于历史冻结清单。

状态落盘验证：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-rollout-availability-tests-01 tests/test_availability.py tests/test_availability_recorder.py tests/test_loop_watchdog.py tests/test_admin_state_responsiveness.py tests/test_onebot_reverse_ws.py`。
**40 passed，0 failed/error/skipped**。含真实 lifespan 中人为阻塞 store，期间主循环仍可
运行；时间/FIFO、溢出未知跨度、关闭期限及 callback 解除均检查。全部使用临时存储/替身 I/O。

合同验证：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-rollout-contract-tests-01 tests/test_reply_trace.py tests/test_search_answer_provenance.py tests/test_social_prompt_compiler.py tests/test_speech_intent_runtime.py tests/test_answer_flow_status.py tests/test_expression_rule_retirement.py tests/test_transcript*.py tests/test_dialogue_memory_context_repair.py tests/test_prompt_envelope_module.py`。
**182 passed，0 failed/error/skipped**。两次结果均 pytest_exit_code=0、totals_match=true；
改动文件编译与 diff whitespace 检查通过。后续最终全仓库结果及实际部署另记 D17。

## 回滚和边界

本步在独立提交中保存；回滚该提交恢复原状态写入路径，可能重新暴露已观测的主循环
阻塞。不要同时撤销工作区原有 watchdog，也不要覆盖未提交的运行文档和配置。
上线前后检查单群 controller 入组、群外不入组、主动/私聊关闭、预算不变、健康和
连接恢复；没有必要通过发送诊断 QQ 消息验证。真实语义负面结果仍按 D15 保留。
