# 人式发言 P0：人工标注包

对应 `30772bd` 的实施计划 §3、设计文档 §6。状态：**32 例已由用户审阅认可（2026-10-24），人味评分待具体回复评审**。
数据文件：[group_speech_intent.json](group_speech_intent.json)。2026-10-24 起案例改为真实群聊记录的匿名化原文：群友昵称替换为甲/乙/丙/丁，机器人名替换为小岚（虚构名），第三方姓名、链接、平台标记（[回复] 等）与账号标识已去除，正文保持原样；用户已明确认可使用当前案例。标签经模型辅助起草、用户复核确认，不代表全体群友共识或独立事实核验。

## 标注方式

1. 先看该例的 `history`、`images`、`current`、`actual_at`，检查情境是否清楚、是否值得保留。场景族仅用于覆盖统计，不预定正确答案。
2. 由用户与群友填写 `expected` 中的理解、要点和参与标签。存在分歧时保留待填项，先讨论，不由模型裁决。
3. `has_point=true` 表示认为存在值得说的内容，在 `point_ok` 写一个或多个可接受的要点；在 `point_bad` 写明确不接受的内容（可空）。`has_point=false` 表示明确认为没有要点，`point_ok` 保持空数组。
4. `action` 独立标注 `speak` / `silence`，表达人工认为此情境该不该参与，不是随机门的一次抽签结果。`actual_at` 是匿名化时保留的标记：真实记录中该消息是否回复/点名了机器人，不凭正文是否包含 @ 推断。真实 @ 的必须回应合同仍适用；若标注与合同冲突，留下分歧供评审，不自动改写标签。
5. `human_flavor` 仅在看到具体候选回复后人工给 1–5 分（1 最不像自然群聊，5 最像）；P0 没有候选回复，保持 `null`。评分不替代理解与要点判断；后续评审须另外绑定具体回复与实验条件。

**待填与已判断必须分开**：`null` 是“尚未标注”，不是“未知对象”、不是“没有要点”、不是“建议沉默”。人工判断信息不足时，可在文字字段明确填写 `unknown`；判断不涉及指代时可填 `none`。不要用空字符串代替待填，不要把未填案例计入正确率。数组 `[]` 在对应标签尚未填写时只是占位，不能据此认定人工认可了沉默。

## Schema（version 1）

顶层只包含下列字段；case 与 expected 也只包含表中字段。该 schema 由
`tests/test_speech_intent_fixture.py` 作结构校验，无语义自动评分、无新增依赖。

| 顶层字段 | 类型与约束 |
| --- | --- |
| `version` | 整数 `1` |
| `provenance` | 非空字符串，说明实际来源与审核状态 |
| `annotation` | 非空字符串，说明当前标注状态和评审规则 |
| `cases` | case 数组；首批 32 例，12 类每类 2–3 例 |

| case 字段 | 类型与约束 |
| --- | --- |
| `id` | 唯一字符串，`场景族-序号` |
| `critical` | 布尔值；初始重点复核标记，可由人工调整，不是 gold |
| `history` | 按顺序排列的非空字符串数组，可空 |
| `images` | 对象，键为正整数的 ASCII 字符串编号，值为非空图片观察文本；无图用 `{}` |
| `current` | 非空字符串，包含匿名说话人 |
| `actual_at` | 布尔值，保留本例的点名标记；平台事件语义以来源记录为准 |
| `expected` | 下表描述的人工标签对象 |

| expected 字段 | 待填值 | 标注后类型与含义 |
| --- | --- | --- |
| `speaker` | `null` | 非空字符串，当前说话人 |
| `subject` | `null` | 非空字符串，讨论的对象或命题 |
| `reference` | `null` | 非空字符串，指代／比较对象，或明确的 `unknown` / `none` |
| `addressed_to` | `null` | 非空字符串，话语面向谁，或明确的 `unknown` |
| `action` | `null` | `speak` / `silence` |
| `has_point` | `null` | 布尔值，不接受 `0` / `1` 或字符串 |
| `point_ok` | `[]` | 非空字符串组成的数组；有要点时至少一项，无要点时为空 |
| `point_bad` | `[]` | 非空字符串组成的数组，可空 |
| `human_flavor` | `null` | 整数 1–5；仅评审具体候选回复后填写 |

待填格式：

```json
{
  "speaker": null,
  "subject": null,
  "reference": null,
  "addressed_to": null,
  "action": null,
  "has_point": null,
  "point_ok": [],
  "point_bad": [],
  "human_flavor": null
}
```

人工填好部分案例后，可以运行 `./venv/bin/python -m pytest tests/test_speech_intent_fixture.py -q`
检查结构；**测试通过不代表人工评审通过**。测试允许未填项，本版用户已确认案例与标签。

## 案例清单

| ID | 场景描述 | 真实 @ |
| --- | --- | --- |
| `direct-question-1` | 点名机器人的感情玩笑 | 是 |
| `direct-question-2` | 点名机器人聊人物 | 是 |
| `direct-question-3` | 玩笑式点名指令 | 是 |
| `unanswered-question-1` | 无人接话的缩写提问 | 否 |
| `unanswered-question-2` | 无人接话的缩写提问（带上下文） | 否 |
| `unanswered-question-3` | 无人接话的饮食提问 | 否 |
| `incorrect-information-1` | 缩写含义的错误说法 | 否 |
| `incorrect-information-2` | 关于褪黑素的断言 | 否 |
| `incorrect-information-3` | 助眠补剂效果的比较 | 否 |
| `banter-1` | 购物吐槽与接梗 | 否 |
| `banter-2` | 面试自嘲与接梗 | 否 |
| `banter-3` | 玩笑与泼冷水 | 否 |
| `emotion-1` | 求职压力的自我吐槽 | 否 |
| `emotion-2` | 家人压力与安慰 | 否 |
| `emotion-3` | 备考焦虑与鼓励 | 否 |
| `interleaved-topics-1` | 缩写、皮肤与背包话题交错 | 否 |
| `interleaved-topics-2` | 交错话题中的点名提问 | 是 |
| `interleaved-topics-3` | 优惠与购物话题交错 | 否 |
| `ellipsis-1` | 有上下文的省略指代 | 否 |
| `ellipsis-2` | 缺少上下文的省略指代 | 否 |
| `ellipsis-3` | 省略指代的规格追问 | 是 |
| `silence-1` | 两人互道休息 | 否 |
| `silence-2` | 睡意与考试对话 | 否 |
| `bot-mentioned-1` | 闲聊提到机器人 | 否 |
| `bot-mentioned-2` | 夸机器人但未邀请 | 否 |
| `old-bot-quote-1` | 复述机器人的旧回应 | 是 |
| `old-bot-quote-2` | 针对旧回应追问 | 是 |
| `image-related-1` | 图片后群友评价 | 否 |
| `image-related-2` | 图片后讨论饮品 | 否 |
| `disagreement-1` | 电脑包选择分歧 | 否 |
| `disagreement-2` | 选手评价分歧 | 否 |
| `disagreement-3` | 对机器人回答继续追问 | 是 |


## 本次确认与修正（2026-10-24）

用户明确要求按 `point_ok` 是否非空修正 `has_point`，本次共修正四例：
`incorrect-information-3`、`interleaved-topics-3`、`ellipsis-2`、`bot-mentioned-1`。
修正后 19 例有要点、13 例无要点；发言选择仍为 14 例 speak、18 例 silence，
其中 5 例为有要点但选择沉默。`point_bad` 不参与 has_point 判定。

本次只统一布尔标签和 JSON 格式，保留用户认可的要点文字。此前指出的比较方向、
缺少上下文依据、正反例冲突等语义注意项仍保留，结构校验通过不等于事实正确率或
自然度评估通过。新增案例仍应由人填写与复核。
