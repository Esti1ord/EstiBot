# 言论归属最小实现与验证

日期：2026-11-22。设计基线：`cb57442`。
本阶段直接改善“历史原话是谁说的、机器人当时回复谁”的可读性与连续性，不引入语义审核层。

## 假设与范围

已确认问题是同群成员经历误归属。既有账号映射和原始资料可正确，但重复转义、分离的回复对象和全群最近机器人发言的优先定位增加理解负担。
沿用现有账号、来源、缓存、控制器及表达交接，减少这部分负担。未将作者自动当作事实主体。

## 实现

1. `transcript_prompt.source_event` 使用带字段名的单层 JSON 原话记录，保留消息ID、时间、账号、显示名、self 与原文。
   `conversation_view.SourceRecord.prompt_text` 只在记录前加精简来源头，不再把原话 JSON 转义装入另一层 content。
   完整 `prompt_data` 和来源生命周期仍在内存及现有表达交接中保留。正文内伪造的编号、名字或元数据仍在 JSON 数据边界内。
2. `reply_actions` 从已解析 Delivery 保存实际交流对象、引用消息、实际@与输出模式。
   `runtime` 的普通/连续文本、语音及语音译文成功记录和缓存恢复接入同一字段；`history_from_context` 按本群账号映射呈现。
   字段与旧机器人正文放在同条记录中。旧记录缺字段时显示未知，不解析注释猜人，也不批量重写历史。
3. `turn_focus` 定位明确引用、当前作者最近两条原话、最近明确回复该作者的机器人消息。
   预算保护使用同一关系；其他成员和机器人的发言仍保留在完整时间线。明确引用被裁剪后仍回退到原有摘录。
4. 新到达消息和后台观测复用同一投影。观测阈值、发言触发、实际@义务、人设、语言选择、模型路由和功能权限未调整。

没有增加数据库、常驻任务、身份编号体系、模型调用、审核工具或强制填写的归属表。
只调整格式读法说明，没有添加限制人设表达的提示词。

## 条件与实际模型对照

脚本：`scripts/probe-speaker-attribution.py`。离线运行只编译材料；`--live` 才调用配置主模型。
基线使用 Git `cb57442` 的呈现模块，但三组均使用同一当前控制器和同一主模型。
三个条件分别为原版、只压平格式、格式加发送对象及前情定位。未改变角色、事实、模型路由或预算。

六组全新虚构案例覆盖换人接话、本人续聊、转述第三人、转发内第一人称、截图内第一人称和话题中断。
每组每条件只跑一次，未为提高成绩重跑。阶段顺序固定，因此耗时不能排除服务端波动。
模型：GLM-5.3-Flash。生成计划及正文，打乱结果顺序后人工阅读；不是模型自评。

| 条件 | 归属正确的计划 | 产出正文 | 来源混淆的正文 | 输入字符合计 | provider调用 | 平均整轮秒数 |
|---|---:|---:|---:|---:|---:|---:|
| 原版 | 6/6 | 6/6 | 0/6 | 43700 | 12 | 4.88 |
| 仅格式 | 6/6 | 4/6 | 0/4 | 35261 | 15 | 4.23 |
| 完整改版 | 6/6 | 5/6 | 0/5 | 36229 | 13 | 3.76 |

完整改版输入合计减少17.1%，逐例约14.9%–19.0%；这是字符而非token或成本统计。
三组均能保留需要关联的经历，未出现将他人的经历移给当前作者。
**这批短案例未在原版复现串人，因此不能证明线上误判率下降。**

保留负面结果：仅格式组有两例最终空回答，完整组有一例；另有正文带工具名称和无依据补充时间/行程细节。
脚本未开放真实发送/检索工具，仅执行现有计划与正文链，因而不是完整生产工具环境的成功率测试。
观察到的空回答仍经过原有循环恢复，不是新加了调用或重试。此次不调整模型或修补这些独立问题。
完整输出仅留本机忽略目录 `logs/speaker-attribution-probe-20261122.json`，未把真实群聊送去回放。

## 自动验证

新增 `tests/test_speaker_attribution_history.py` 覆盖同名、当前人前情、独立引用/@、缓存重载、群隔离、旧数据未知对象、裁剪和伪造来源边界。
已有发送与语音测试增加实际落盘关系断言；观测测试验证与回答链使用相同投影。
密集历史测试改为验证保留原话和控制链，不再要求输入必须超过48000字符。

运行环境：

```bash
export LD_PRELOAD=/home/roxy/qq-hermes/deploy/sqlite/.runtime/libsqlite3.so.0
venv/bin/python -m pytest -q --tb=short tests/test_conversation_*.py tests/test_all_group_conversation.py tests/test_reply_actions.py tests/test_speaker_attribution_history.py tests/test_chat_event_input.py tests/test_chat_continuity.py tests/test_transcript_prompt.py tests/test_transcript_focus_wiring.py tests/test_quote_input_projection.py tests/test_cache_prefix_optimization.py tests/test_input_optimization.py tests/test_speak_tool.py tests/test_text_sending.py tests/test_context.py tests/test_context_summarization.py tests/test_functional_review_context_lifecycle.py
venv/bin/python scripts/probe-speaker-attribution.py --live --output logs/speaker-attribution-probe-20261122.json
```

首次扩大回归640项中628通过、12失败。其中一项是预期包装必须很长的旧断言，已改为检查来源完整。
其余11项用修改前的两个呈现模块在独立测试进程复验，均原样失败：6项旧必填规划字段断言、3项旧评估脚本调用已移除的端点助手、2项已撤销的/context命令断言。
这些既有失配未通过修改生产行为或冻结研究材料来迁就。
排除对应名称后（连带一项原本通过的同名测试），相关集为 **628通过、12 deselected**。未宣称全仓测试全绿。
最终另跑观测/统一触发/密集历史集：73通过。补充明确引用与群发送关系后再次运行相关局部回归：57通过。语法编译与 `git diff --check` 通过。

## 隐私、上线与回滚

群隔离、账号映射、撤回epoch、来源失效检查、权限、预算和凭据保护保留。
无真实群测试消息，无私有聊天重放，无额外运行时模型调用。旧对象未知是数据缺失，不静默回填。
新增缓存字段可被旧版本忽略；回滚本阶段明确列出的代码文件并重启机器人即可，不能覆盖工作区其他改动。

生产验收仍需真实流量：观察新旧交互交错时的对象与引用是否合理，不以来源格式正确替代语义正确。
只有形成“选对来源仍持续改错主体”的稳定新证据，才考虑另一个独立语义改动。

## 部署记录

实现提交：`e0ec12b`；此前的设计/呈现回滚基线为 `cb57442`。
已在聊天、绘图、语音队列均空闲时重启 `qq-bot.service`，沿用现有全群范围。
新进程检查：服务 active，NapCat connected/online/online_confirmed 均为真，心跳未过期，event_errors=0；启动日志无 traceback 和 ERROR 行。
重启后检查时聊天队列与绘图/语音均空闲。未发送验证消息，也未把上线后尚未积累的真实归属表现写成已验收。
工作区其他改动原样保留，本次提交未包含它们。

