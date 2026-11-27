# 事实记忆与每日整理

聊天原文和事实记忆是两层独立数据。

| 数据 | 保存位置 | 用途 |
|---|---|---|
| 原始聊天记录 | `CHAT_ARCHIVE_ROOT` 下各群的 JSONL/TXT | `search_history` 定位原话，`query_history` 展开上下文 |
| 结构化事实、推论 | `groups/<group>/background_facts.sqlite3` | 时间化记忆、`query_facts` 查询和回答时的本地背景检索 |

每日整理只读取原文，保存整理后的命题及来源引用。推进处理进度不会删除、
替换或压缩原始档案。删除一条事实不会删除对应聊天记录；事实衰减也不会使
原文过期。显式删除原始记录或既有历史禁用操作继续遵守各自的数据所有者。

每条命题规定人物/实体、谓词、宾语、肯定或否定、有效时间、地点、性质和
证据。`asserted` 是来源陈述，`derived` 是带明确前提和规则的推论，
`hypothesis` 是带额外假设的推测。未知时间和地点保留未知，不能解释为
“现在仍成立”。整理时间与事实成立时间分开保存。

置信评分说明依据强弱，不是校准过的真理概率。衰减改变检索优先级，
不改写历史事实。按日期查询使用有效时间，未知时间不匹配指定日期。
新证据更正某命题时，会同步撤销依赖它的结论。反复读取同一来源不算新证据。

默认每天北京时间 **02:30** 运行，重启后补处理错过的进度。各群独立处理，
按时间顺序增量扫描，未完成的积压继续保留进度。没有新资料不调用模型。
历史聊天归档与记忆整理分别可用；每日任务不会影响原文工具的覆盖范围。

每日任务默认跟随 `BACKGROUND_FACT_LEARNING_ENABLED`。可在 `.env` 设置：

```ini
MEMORY_ORGANIZATION_ENABLED=true
MEMORY_ORGANIZATION_HOUR=2
MEMORY_ORGANIZATION_MINUTE=30
MEMORY_ORGANIZATION_MAX_CALLS_PER_GROUP_DAY=16
MEMORY_ORGANIZATION_MAX_RUN_SECONDS=900
MEMORY_ORGANIZATION_TIMEOUT_SECONDS=90
```

所有群使用相同能力，不设话题名单。调用额度只约束后台费用，不是聊天回复
长度限制，也不会丢弃尚未处理的档案。每批最多读取 64 条并控制模型输入体积；
过长原话带截断标记，完整内容仍在档案内。失败不推进该批进度，冷却后重试，
同一天的调用计数跨重启保留。停机后不接收迟到的整理结果。

费用在后台“每日事实与推论”中独立统计，对应 purpose 为
`memory_organization`。缓存命中、未命中输入、输出与费用沿用实际接口账本。
运行状态在 `/admin/state` 的 `memory_organization` 字段中查看，失败计数区分
读取、接口调用和校验入库。整理请求启用 JSON 输出模式，再严格校验字段与来源；
无效结果不会入库，也不会推进该批进度。

`query_facts` 可组合关键词、QQ 号/账号标签、谓词和日期。返回的前提 ID 可继续
用于 `query_facts` 的关键词查询，`evidence.message_id` 可交给 `query_history`
查看原始记录。管理端沿用现有事实删除、禁用、导出和备份接口。

旧事实数据库升级为 v2 时保留原有观察记录，增加结构化表。旧摘要没有原话的，
不会生成伪造引文。生产升级前使用 SQLite 一致性备份；关闭每日任务只需将
`MEMORY_ORGANIZATION_ENABLED=false` 并重启桥接服务，保留原文和已有记忆。
