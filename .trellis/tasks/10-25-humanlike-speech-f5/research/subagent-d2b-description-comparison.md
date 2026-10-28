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

## 正式结果与最终选择

实现与事前协议提交：`146ee0d`；回滚基线：`0ec7878`。全部216臂完成，run exit 0，运行前后冻结源码一致，未重试或补采。共737次实际模型调用。

| 指标 | direct | legacy | delegate（新说明） |
| --- | ---: | ---: | ---: |
| 请求数 | 72 | 72 | 72 |
| 输出正文 | 67 | 67 | 70 |
| 沉默 | 1 | 1 | 1 |
| 失败 | 4 | 4 | 1 |
| 实际委派/完成worker | 0/0 | 0/0 | 0/0 |
| 模型调用 | 253 | 234 | 250 |
| P50 秒 | 5.385 | 5.1105 | 5.2215 |
| P95 秒 | 9.544 | 10.068 | 9.292 |
| 可计算部分峰值估算 USD | 0.100644576 | 0.094915470 | 0.138612840 |
| 完整费用未知的请求 | 1 | 2 | 0 |
| 超出请求期限 | 0 | 0 | 0 |

direct 的4个失败包括1个 output_guard、2个 controller_protocol、1个 transport_error；legacy 为2个协议失败和2个传输失败；candidate 为1个协议失败。失败状态不是人工质量评价。candidate/direct P95比值约0.974，账本无越界；但对照存在未知调用用量，完整成本门槛未验证，不能用可计算部分直接除算完整成本比值。

本轮不同于 D2，运行源码门禁完整通过，结果仍为**新旧说明均零自主委派**。因此此前零委派不能归咎于那次无关文件改变；本次更详尽工具说明也没有使固定挑战中的模型选择发生预期变化。不同回答/成功率可能受提示变化和模型随机性影响，不能归因于未执行的worker，也不能宣称自然度提高。

**选择：`selected=none`。新描述不进入生产代码。** 本阶段停止该文案变量，不继续调词、重复付费、强制分流、扩大权限、加入并行或切换廉价模型。D2a 只证明已有协议可真实运行，不能替代收益与稳定性门禁。

## 交付、状态与后续边界

- 原D2材料保持原样。新主要对照的72对材料在 `reports/subagent-d2b-description-20261028/review.html` 和 `review.json`；人工字段全部为null。
- `summary.json` 明确区分新实验导入清单通过和原评分器更宽采集器不匹配；`source-audit.json` 保留正式结束时检查。`freeze.json` 含角色和盲序，不应先打开再声称完全盲评。
- 不要求用户通过填写整批分数来弥补零worker执行。可选人工审阅用于判断案例真实性、当前回答和沉默是否合适，不能使本轮成为子任务收益证明。
- 本轮诊断、单变量对照、自动验证、记录和选择决定已完成；D1代码保留，`SUBAGENT_ENABLED=false`，没有重启服务或更改私有配置。
- D3上线、D4并行和D5其他模型/图片/后台尚未实施，因为验收前置条件没有满足；不是把整个D1–D5路线宣布完成，也不是等待一份额外许可就可以越过失败门槛。
- 后续只有出现确实需要独立处理材料的代表性任务，或有新证据支持另一个明确变量，才重新设计有界验证。当前不以普通聊天增加工具调用数作为目标，停止这条未显示收益的扩展分支。

最终同次回归：9模块148项通过，621个记录的Python源文件复核无变化，Python编译和git diff空白检查通过。线上协议和发言行为没有新增变量。
