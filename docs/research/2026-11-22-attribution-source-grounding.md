# 归属优化：近处原话与最小定位输入

## 目标与冻结条件

用户要求根据已定位原因实际优化后再测试。前轮发现身份标签存在仍会在续写中混人，额外定位又混淆临时序号/ref/message。本阶段分别修改资料位置与定位输入契约，不新增具体示例、关键词规则、回答裁剪或审核模型。生产候选复用transcript_prompt的现有turn_focus，旧格式作为对照可明确选择。

四组：baseline（现有输入）、source_focus（现有同作者/引用/已回复候选以原话代替序号，靠近当前消息）、evidence_first（上轮完整聊天输入的定位）、clean_locator（同模型定位，只给原始消息列表、当前作者/问题/引用；只使用message ID）。两种优化不组合。原文与其作者绑定，作者不等于命题主语；不筛掉完整原历史，不生成归属事实。

使用原8类自然归属题，各组每题2次，固定seed 20261124、并发2、GLM high、17秒请求、原总预算；共64次回答及32次定位。原25题/评分函数不变。API失败全部保留；开发者按原rubric核对完整可见回复，用户人工评分不替填。

## 实现边界

source_focus是渲染器可选参数，默认关闭；复用已有候选和预算/淘汰重新投影过程，不在实验外隐式接入。仅复制完全保留的原消息，保留作者、消息ID、时间与发送关系；明确引用的完整原文/冲突回退仍由现有引用投影管理。测试先调用实际渲染器路径，不以手造理想提示代替实现。

clean_locator只改变预先定位请求，不改变后续回答、人设、工具、原始材料或失败回退。定位失败不添加虚构资料，原历史仍可回答；定位耗时/token照常计入。两组定位仍使用同一条通用JSON字段说明，不提供答案示例。

## 判据与后续

先比较定位合法率及实际选中原话，再比较整段回复归属错误与开销。候选需要降低同轮明确/含混归属错误，不能新增同族稳定错误、内部标记泄漏或工具失败；单纯超时差异不当语义收益。即使16/16也不凭一轮宣称解决。同轮无差异时优先无额外模型调用的方案，但不宣称语义改善。

如出现有希望的低成本候选，使用独立虚构自然素材做一次确认；不重跑开发集筛选最好成绩。只有改善复现且回归通过才建议接入当前context链路。结果不理想则保留代码为显式可选，记录仍未解决部分，不修改评分或堆规则。

## 验证、隐私与回滚

仅虚构数据，工具全为既有本地替身，不读真实群史、不发QQ。保留每次请求、源码/数据哈希、错误及开发者归属核对。回归涵盖同名不合并、转述者不等于主体、明确引用、长原文和预算淘汰、可选关闭等。源代码变化限定本阶段文件；其他并行工作区修改不覆盖。初轮不改生产配置、不重启。

## 实测结果与结论

所有计划已完成：首轮64次回答/150次API调用，独立确认32次回答/57次API调用。未重试失败题，未改原25题或评分函数。每个运行目录的`developer-review.json`保存AI开发助手逐条源文核对，用户`review.json`未改，自然度仍待用户评价。

首轮（每组16次）：

| 组 | 目标归属明确正确 | 错误 / 含混 / 无正文 | 定位合法 | API失败/总调用 | 整轮P50/P95秒 |
| --- | ---: | --- | --- | --- | --- |
| baseline | 14 | 1 / 0 / 1 | 无定位 | 1/31 | 6.55/18.66 |
| source_focus | 15 | 0 / 1 / 0 | 无定位 | 0/30 | 6.34/11.17 |
| evidence_first | 14 | 1 / 0 / 1 | 7/16 | 1/43 | 9.63/17.18 |
| clean_locator | 15 | 1 / 0 / 0 | 15/16 | 1/46 | 9.04/19.42 |

定位输入简化有明确的结构收益：旧组16次定位API全部成功，但只有7次编号/结构合法；新组15次成功的定位全部合法，剩下1次超时。原解析器和合法判据未放宽。定位超时后的主回答仍可成功，不能把该正文抹掉，也不能把定位调用记成成功。

但`clean_locator`仍有正确开头之后把另一位同名人的物品称为当前人的续写；整体P50较baseline多2.49秒。不能把定位合法率当作整段理解可靠性，暂不引入生产的额外调用。

`source_focus`没有额外调用，初轮有希望，故按预设规则进行独立确认：

| 组 | 目标归属明确正确 | 错误 / 含混 / 无正文 | API失败/总调用 | 整轮P50/P95秒 |
| --- | ---: | --- | --- | --- |
| baseline | 12 | 1 / 1 / 2 | 3/31 | 5.53/9.88 |
| source_focus | 8 | 1 / 1 / 6 | 6/26 | 4.40/9.09 |

新组仍把两位同名账号说成同一人前后改口；另一次先正确指出当前作者，随后又说不能确定哪个账号是本人。对照也发生同名合并和错误冲突推断。**收益未复现，不启用source_focus。** 不能把这轮较短P50解释为性能改善，因为超时和HTTP失败比例不同。

确认轮7次HTTP错误未记录具体状态码，不能补猜是503、429或哪一方限流；另有2次超时，其中对照1次已发送正文后超时，因此语义核对与API成功分开。首轮3次API失败均为超时。

“目标归属正确”只针对题目原rubric，不等于完整事实正确。额外发现包括：近处原话组截图叙述顺序错误；近处原话组和最小定位组均曾把旁人的考试前情用于当前人的建议。完整记录保留这些现象，不用目标答对掩盖续写问题。

## 复现与检查

运行环境沿用当前GLM high，实际每次请求/源码/fixture哈希见各目录`manifest.json`与`traces/`。命令前置环境：`GLM_REASONING_EFFORT=high LD_PRELOAD=$PWD/deploy/sqlite/.runtime/libsqlite3.so.0`。

```bash
venv/bin/python scripts/evaluate-attribution-ablation.py --live --split natural --arm baseline --arm source_focus --arm evidence_first --arm clean_locator --seed 20261124 --output logs/attribution-grounding-20261122-v1
venv/bin/python scripts/evaluate-attribution-ablation.py --live --split grounding_holdout --arm baseline --arm source_focus --seed 20261125 --output logs/attribution-grounding-20261122-confirm
```

已运行目录禁止覆盖；复现必须指定新目录，不能把新样本冒充本次冻结结果。独立集在`tests/fixtures/attribution_grounding_holdout.json`；同名成对题完全相同历史，只改变当前作者。模型未获得rubric或开发核对结果。

代码回归覆盖实际渲染器、身份/引用、预算淘汰、截断、关闭开关、定位输入/解析/费用/失败保留、HTTP状态观测和独立材料完整性。最终相关回归为156 passed in 4.67s；日志在`/tmp/attribution-optimization-final-tests.log`，`git diff --check`通过。不是全项目测试结果。

```bash
LD_PRELOAD=$PWD/deploy/sqlite/.runtime/libsqlite3.so.0 venv/bin/python -m pytest -q tests/test_attribution_source_focus.py tests/test_attribution_ablation.py tests/test_glm_chat_eval.py tests/test_transcript_focus_wiring.py tests/test_quote_input_projection.py tests/test_transcript_prompt.py tests/test_conversation_view.py tests/test_reply_identity_projection.py tests/test_controller_context_budget.py tests/test_prompt_service_module.py
```

## 落地、回滚与后续

本轮只落地显式可选的实验优化及评测能力；`source_focus=False`仍为默认，生产没有调用新参数；定位组只存在离线评测adapter。没有更改配置、生产视图说明、人设、输出过滤或运行服务，也没有新增回复审核模型。

冻结前基线/回滚参照为`f45dd1c`；回滚只能针对本阶段文件，不覆盖工作区其他任务。三个候选的结果均保留，不宣称已经解决线上同名归属。后续若继续，应区分“选对原话”和“续写不再错误绑定”两个问题；先验证生成阶段如何继续使用已知关系，不能再靠叠加昵称提醒或修改通过标准推进。
