# D15：八步计划工程完成与联合验证

日期：2026-11-02；计划基线 `9e07c38`，最终实现 `a102942`。
目标是按 D6 完成来源归属、纠正更新、事实计算及可靠性缺口的最小实现。
本记录汇总已有独立步骤并记录一次集成试答，不新增行为变量，不替代 D7–D14。
工程实施完成不等于所有语义错误已解决，也不等于上线验收通过。

后续状态：用户授权综合复核后已完成测试群上线，见 [D17](conversation-d17-reviewed-test-group-rollout.md)。
下文“未部署”描述的是 D15 当时存档状态，原验证数据与限制不改写。

## 实现与回滚

| 步骤 | 最终行为/诊断变化 | 实现提交 | 变更前基线 |
| --- | --- | --- | --- |
| S1 | 将选中的来源元数据和实际保留文本交给表达阶段 | `17490f7` | `9e07c38` |
| S2 | 在现有计划中区分说话者、转述来源和命题主体 | `420b605` | `17490f7` |
| S3 | 纠正时重看原资料，不以旧机器人说法自证 | `23498bc` | `420b605` |
| S4 | 结论保持假设、比较方向、时间和单位口径 | `54f16eb` | `23498bc` |
| S5 | 入组控制器可自主调用有界十进制计算器 | `893bf62` | `54f16eb` |
| S6 | 按当前阶段暴露工具，提供具体错误反馈和一次有界修复 | `3fc3310` | `893bf62` |
| S7 | 模型/工具耗时关联到请求，超时不再误归传输错误 | `288b7d6` | `3fc3310` |
| S8 | 区分管理端优先路径与实际请求流程，修正失败提示/HTTP分类 | `a102942` | `288b7d6` |

每步有独立记录与提交。回退单步时检查后续依赖；整套回退按 S8→S1 逆序撤销相关提交，
不使用 reset/checkout 覆盖工作区。当前工作区另有既存 watchdog、运行文档等未提交修改，
未纳入本计划提交。上述基线是审计定位，不是授权丢弃其他修改。

沿用已有 controller 范围和阶段；未增加实体表、第二个裁决模型、强制 subagent 比例，
也未增加全局预算。S2–S4 是给现有模型的最小指导，不是语义校验器。

## 联合自动化验证

执行：

```bash
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-plan-final-tests \
 tests/test_conversation*.py tests/test_answer_agent*.py tests/test_calculator.py \
 tests/test_controller*.py tests/test_subagent*.py tests/test_turn_understanding.py \
 tests/test_generation_failure_notices.py tests/test_reply_actions.py \
 tests/test_reply_lifecycle_observability.py tests/test_runtime_stats_module.py \
 tests/test_answer_flow_status.py tests/test_answer_latency_observability.py \
 tests/test_admin*.py tests/test_prompt_envelope_module.py \
 tests/test_generation_service_module.py tests/test_transcript*.py \
 tests/test_rollout_transcript_renderer.py tests/test_address_semantics.py \
 tests/test_expression_rule_retirement.py
```

结果：**826 passed，0 failure/error/skipped，pytest_exit_code=0，totals_match=true**，
耗时 36.199 秒。原始 pytest.log、manifest.json、junit.xml、result.json 保存在命令所列
输出目录。这是覆盖本次涉及链路的联合回归，不称作全仓库测试；与各步骤计数不相加。
测试使用替身模型/发送 I/O，运行于当前工作区，并非干净提交快照。
另对 `9e07c38..a102942` 改动的 20 个 Python 文件执行 py_compile，全部通过；
`git diff --check` 通过。

## 一次候选版本虚构试答

目的仅为检查当前各改动共存时能否完成真实模型流程，不是单变量消融，也不是自然度
人工评价。复用既有 social probe 的 prepare_case 构造信息视图，以当前 C2 控制器和
answer_agent 调用已配置的官方 DeepSeek `deepseek-flash`。参考答案只用于夹具预检，
没有将固定答案交给待测控制器；模型自行生成 point 和选择引用。

冻结六例：截图同侧连续气泡的正确纠正、乘法错误纠正、无依据所在地猜测的纠正、
明确假设下先扣固定额再扣百分比、跨午夜时长、夹有邻近无关发言的转述角色。
图片案例使用虚构文字观察，不运行视觉模型，因此不能推断实际 OCR/图片识别效果。
夹具摘要：`dd28cbd7ce925691cbf2d0c15b811ae83f71277728f80aacbf65ee1f8350b232`。

条件：单次运行，无基线对照；并发 2，每例最多 6 轮/75 秒/8192 输出预算，每次模型请求
最多 20 秒/1024 输出 token。仅暴露本地 calculate 和控制器工具，无检索或重采样；
模型自己决定是否核算。未读取真实群聊，未导入 runtime，未调用发送接口。

命令：`./venv/bin/python /tmp/esti-plan-completion-smoke-20261102/probe.py`。
同目录保留 cases.json、conditions.json、probe.py、responses.jsonl、summary.json。
这些是本地临时验证材料，未作为产品运行依赖；报告不复制输入提示词或输出原文。

| 指标 | 观测 |
| --- | --- |
| 返回正文 | 6/6 |
| 模型请求 | 15，均成功，0 截断 |
| 输出 token | 1458 |
| 计算器调用 | 2 次，自主选择，均正确且无需舍入 |
| 单例墙钟时间 | 2.076–3.703 秒，仅此小型合成输入条件 |

逐项检查发现：正确纠正恢复了气泡与所在地的主要归属，错误乘法纠正未被盲从，
净额和跨午夜时长正确，引文角色没有绑定到群成员。**仍有负面结果**：所在地纠正
把图片转发者扩写为拍摄者，原资料不支持；乘法反驳措辞偏硬，转述解释重复，截图纠正
较啰嗦。因此只能说六例完成流程，不能说六例语义/自然度全部通过。

所在地案例用了三轮而无计算器调用；此临时探针只保存每次请求结果和最终计划，没有
完整控制工具轨迹，不能追认其额外轮次原因或宣称本次没有触发协议修复。
协议修复的确定性验证以 S6 回归为依据。没有为消除上述负面观测追加规则或重抽答案。
S2 早先六组对照没有测得归属增益的结论同样保留。

## 运行边界、限制与下一检查点

- 未重启服务、部署或变更线上配置；未向 QQ 发言，未恢复主动/私聊，未扩大群范围。
- 来源 epoch、群隔离、有效删除、凭据保护和原有费用/时限边界继续保留；日志新增的
  只是固定原因、合法状态码、耗时和既有请求哈希，不记录内容/工具参数/provider响应体。
- 11 月 1 日零点至 11 月 2 日上午的断网窗口单列，恢复时间未知。历史联网时的结构
  失败与 HTTP402 仍是独立问题，不能用断网解释，也不能从新合成用例断定历史确切根因。
- S7 完成耗时归因基础，不宣称实际提速；S8 完成显示/错误分类，不宣称模型更懂群聊。
- S1–S5 的真实归属、事实和自然度尚未验收。无依据扩写仍存在，需在后续真实语境
  观察中区分主体误归属、条件丢失与额外推断，不能以机械测试数量代替用户评价。

本计划八项实现到此齐备，不新增第九类功能。后续上线验证仍须沿用已有测试群、
可回滚方式和原有权限；分别观察语义错误、协议失败、接口拒绝、源失效与耗时，
避免把不同版本或断网窗口混成一个改进率。当前不宣告长期群聊行为目标完成。
