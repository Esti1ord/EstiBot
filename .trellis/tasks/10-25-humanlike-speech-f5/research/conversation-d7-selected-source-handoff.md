# D7 / S1：所选来源交接修复

日期：2026-11-02。问题顺序见 [D6](conversation-d6-staged-issue-plan.md)，诊断见 [D5](conversation-d5-attribution-and-protocol-diagnosis.md)。
基线及精确回滚点：`9e07c38`。本步只改进已接受计划向表达环节的依据交接，直接服务
用户首要的证据归属问题；不以本步替代主体推断、即时纠正或事实计算的独立研究。

## 假设和唯一变量

原 C2 能解析发送目录里的当前/历史消息预览，却不能直接展开已选中的 `sN/oN`。
本步假设：将已在会话中的选中资料连同宿主元数据带入交接，可以减少重新定位材料时的
信息遗漏。尚未运行实际模型语义对照，不能宣称主体归属准确率提升。

固定模型、初始提示词文本、选材、计划字段/校验、工具入口、参与方式和发送方式。
唯一可见变化是计划接受后，所选视图/观察引用能解析出实际保留的资料；长资料受既有
总上下文预算约束。没有辅助模型、新检索、永久状态或自动改写计划。

## 实现路径与合同

1. `conversation_view.project` 将原先已构造的不可变 SourceRecord 元组放入私有
   `view_sources`。RenderedPromptEnvelope → StructuredPromptText → 自然度附加/复制
   → runtime → Controller 保留同一份宿主元数据；不解析可见提示词恢复权威字段。
2. 校验 alias 已注册且唯一、记录属于同一 snapshot。控制器匹配群和当前消息；实际
   请求还核对来源 epoch，旧提示词在来源撤回后不能绑定新 epoch 再使用。
3. 工具观察只记住 answer loop 最后实际保留的内容。若既有预算裁剪重复调用注册，覆盖
   成裁剪后的版本；失败或未登记的观察不提升成来源。不恢复已被截掉的长结果尾部。
4. C2 对选中 `sN/oN` 输出 source、verified=false、handoff_completeness；来源自身的
   kind/basis、author_ref、author_is_self、时间未知值、完整性和 origin_refs 原样保留。
   作者仍不自动等于命题主体，memory/旧机器人解释仍不构成独立事实证明。
5. 表达交接按 provider 消息中的实际 JSON 转义长度计量，扩展结果上限 12,000 字符，
   同时受本请求剩余空间约束并留出 2,000 字符控制余量。部分内容标记 excerpt，只有
   元数据时标记 omitted；连元数据都放不下则沿用原 C2 交接。这个回退保持旧行为，
   不保证原本已经超预算的请求突然成功。原会话资料始终保留，不为交接重复内容而驱逐。
6. B/C1 的计划结果原样返回；D1 在同一额度内保留其既有语言后缀。真实 @、可选沉默、
   阶段切换、原工具/轮次/token/deadline 和发送前撤回保护均保持既有合同。

受影响源码：conversation_view、prompt_envelope、generation_service、
conversation_controller、conversation_expression、answer_agent、runtime。
runtime 只提交本步元数据和 epoch 接线；工作区原有 watchdog 改动保留但不纳入本步。

## 验证证据

所有新增场景使用虚构资料与替身模型/工具；无搜索、provider 或 QQ 发送。

- 精确选材与宿主作者保留；同名账户、转述、旧机器人说法、摘要性质和未知时间分开。
- 资料中的伪 ref/作者/发送 JSON 不能变成新的宿主身份或引用。
- 群/消息不匹配、混合快照、未注册/重复引用和伪记录拒绝。
- 工具实际裁剪版本进入交接；失败观察不冒充返回资料，未保留尾部不会重新出现。
- 长转义文本和紧预算保持有效 JSON/显式截断；空间不足沿用旧交接，原请求能完成。
- 实际 runtime 在有/无自然度附加时都把所选记录交给第二轮；旧 epoch 在模型 I/O 前取消。
- 相同脚本计划/正文仍两轮完成，不额外读取；已有未启用/群外字节一致、发送前撤回、
  真实 @、连续读取、最终增量和 subagent 回归均通过。

首次定向运行：143 通过、1 失败。旧控制器测试没有固定候选阶段，继承本机 context
配置后，原 B 计划缺少 C 字段而失败；修正测试 configure 显式固定 B，候选测试自行选择
所测阶段。未改产品解析器放行无效字段。

第二次扩展运行：351 通过、1 失败。新增撤回测试错误地按 Answer 对象读取 runtime
返回的 `(dict, search_result)`；运行日志已是 0 轮 controller_source_changed。
修正断言并保留原失败日志。未为了通过测试降低来源撤回要求。

最终命令：

```bash
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-s1-handoff-tests-03 tests/test_conversation_source_handoff.py tests/test_conversation_expression.py tests/test_conversation_controller_runtime.py tests/test_conversation_view.py tests/test_conversation_view_runtime.py tests/test_conversation_candidate_runtime.py tests/test_conversation_controller.py tests/test_prompt_envelope_module.py tests/test_generation_service_module.py tests/test_transcript_prompt.py tests/test_rollout_transcript_renderer.py tests/test_transcript_focus_wiring.py tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py tests/test_address_semantics.py tests/test_expression_rule_retirement.py tests/test_conversation_release.py tests/test_conversation_delta.py tests/test_subagent.py tests/test_subagent_runtime.py tests/test_subagent_tools.py tests/test_subagent_budget.py
```

结果：**352 passed，0 failed/error/skipped，pytest_exit_code=0，totals_match=true**。
同次 manifest、原始 pytest.log、JUnit 和 result.json 保留于上述目录；前两次证据分别在
`/tmp/esti-s1-handoff-tests-01`、`/tmp/esti-s1-handoff-tests-02`，不覆盖。
改动模块 py_compile 和 git diff --check 通过。这是定向回归，未声称全仓测试通过。

## 隐私、发布、限制与下一步

来源元组只在当前 prompt/controller 生命周期内存在，repr、被动状态和统计不输出它。
没有新持久化、跨群传输、私有聊天或主动发言；原有详细 trace 删除策略不变。
本报告只含虚构测试类型和聚合结果，不包含真实原话、身份、提示词或来源 URL。

本次未修改线上配置、重启服务或发起付费模型试验。新增资料复制可能增加输入 token，
但受上限约束；没有以实测数据证明延迟/自然度/归属质量改善。
已接受的错误计划仍可能产生错误正文，current/message: 仍使用旧预览，未登记的新增
arrival 引用仍回指原会话；这些不是 S1 已解决的问题。

回滚仅撤销本步独立实现提交，回到 `9e07c38` 的相关文件；不可整体 reset 工作区，
也不应切换参与阶段来模拟回滚。后续 S2 独立设计主体/材料关系与语义对照，再逐步做
S3 纠正更新；S4–S8 保留待解决，不在本步混入。
