# D2b：委派说明的单变量三臂对照

日期：2026-10-28。前提：D2 零委派结果完整保留；D2a 真实模型诊断已有2个正常完成的worker。用户授权继续推进。

## 假设、变量与范围

现有 delegate_task 简短描述未解释独立上下文的用途、何时交付材料和增加的成本，可能使主模型只选择熟悉的直接读取。只测试一个更明确的 function.description：说明可以在自己读全文前交出边界清楚的材料处理任务；主模型保留群聊理解与最终回复；明确额外调用和顺序等待代价，允许不委派。参数结构、worker政策、预算、权限及其他提示不变。

三臂同一因素的三个水平：direct（无委派工具）、legacy（原说明）、delegate（新说明）。主要对照为 direct/delegate；legacy/delegate 只帮助识别选择变化。模型自行决定，宿主不按题型、关键词或预期答案强制调用，不设置最低调用配额。任何自然使用率都作为结果保存。

## 资料与事前冻结

沿用 D2 的72个固定任务，保持48目标任务与24聊天回归构成，未编辑原始样例。这里是显式新变量的复用挑战集，不是重跑 D2 以提高分数，也不声称未见的独立验证集。D2a 明确要求委派的改写输入不进入本阶段。没有读取或利用旧回答的人类评分来调文案。

每题同期跑三臂，三种执行顺序循环并固定打乱；主要对照A/B展示独立平衡。使用原官方模型、角色、参数和父子共享预算，每题每臂最多11次尝试，最多216臂/2376次尝试；题目并发仍2，子任务仍1。先冻结输入、两种描述全文、顺序、参数及实际导入源码清单再调用；前后核对，包括新动态导入。started标记和运行锁防重复付费，失败不补跑。所有实验产物留在忽略目录。

源码范围是事前列出的实际导入模块、原评测器、新运行器及固定夹具；不改变D2原全库门禁。主模型最后一轮收到的材料、worker工具目录和分页行为两组保持一致。只有父模型可见的 delegate_task function.description 被替换。

## 门槛与判断

保留 D2 的零新增严重事实/来源/人物错误、至少一目标类质量收益、自然度中位数≥4且不下降、成本中位数与延迟P95≤1.5倍、共享预算及期限门槛。自然度必须由用户填1–5整数，不使用模型自评分。未知完整成本保持未验证。普通聊天多余委派单列。

本阶段要证明worker收益，至少必须实际完成子任务；未执行时，任意回答偏好都不能归因于worker。实际使用增加也不等于收益。legacy结果只做协议与选择诊断，不把三臂中最好的一组事后挑为候选；候选只有事前冻结的新描述版本。

若新描述仍不启动worker或出现明显预算/来源错误，保留负面结果，停止该变量；不改词重跑、不换便宜模型、不加并行、不放宽权限。若实际运行，生成 direct/delegate 人工盲评；完整门禁未通过前不启用生产。修复独立可复现的程序缺陷需新记录，不在本次结果上补采。

## 实现、安全与回滚

`scripts/evaluate-subagent-description.py` 复用 D2 run_arm、资料工具、预算、导出和评分。试验仅在 transport callback 内复制并替换一项工具描述，禁止修改共享全局 schema；每次实际发送前可验证其他工具参数完全相同。无 runtime 导入、群发送、记忆写入、私有配置修改或隐藏推理落盘。

默认关闭继续保持。实验失败无需生产回滚；新工具说明若符合验证要求，后续可按同一文本接入默认关闭功能，并保留原描述作为代码回滚点。脚本、自动化测试、具体结果和准确提交位置在运行后补记。

## 冻结与验证记录

正式冻结指纹 `69b07e23f711e06ff41a6a3a33f874dc6f8fc4fea4989636297e7cbf7fd68f95`；新描述只在实验回调中使用，未进入生产 `subagent.TOOLS`。

运行前23项评测单测通过；正式执行期间，9个相关模块148项同次回归全部通过，0失败/错误/跳过，产物在 `/tmp/subagent-d2b-checkpoint/`。命令：

```bash
CONVERSATION_CANDIDATE_STAGE= ./venv/bin/python scripts/verify-tests.py \
  --output-dir /tmp/subagent-d2b-checkpoint \
  tests/test_subagent_description_study.py tests/test_subagent_study.py \
  tests/test_subagent.py tests/test_subagent_budget.py tests/test_subagent_tools.py \
  tests/test_subagent_runtime.py tests/test_conversation_expression.py \
  tests/test_conversation_controller.py tests/test_answer_agent.py
./venv/bin/python scripts/evaluate-subagent-description.py freeze --output reports/subagent-d2b-description-20261028
./venv/bin/python scripts/evaluate-subagent-description.py run --output reports/subagent-d2b-description-20261028 --live
./venv/bin/python scripts/evaluate-subagent-description.py export --output reports/subagent-d2b-description-20261028
./venv/bin/python scripts/evaluate-subagent-description.py summarize --output reports/subagent-d2b-description-20261028
```

辅助工作负载统计仅在本地读取近期14个档案文件，带提及文字标记的入站记录3562条，其中3555条不超过200字符、6条201–1000字符、1条超过1000字符。此标记不等于校验过的真实@；统计未测量图片、链接或嵌套资料，短问题也可能需要复杂工作。因此它只提示当前文字输入多数简短，不能证明群聊不存在适合子任务的工作，也不能解释模型不委派的因果。
