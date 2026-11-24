# 模型逻辑评测

题集 blind · 每题 2 次 · 已记录 144/144 项。 各组使用同一模型 GLM-5.3-Flash。

|实验组|路径|严格正确 / 已判|严格正确 / 计划|待评|不可用|未运行|A/B|A/C|三联组|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| control | loop | 45/65 | 45/72 | 0 | 7 | 0 | 11/24 | 11/24 | 8/24 |
| core_reply | loop | 52/68 | 52/72 | 0 | 4 | 0 | 12/24 | 17/24 | 11/24 |

## 同题配对

|路径|实验组甲|实验组乙|两者均对|仅甲对|仅乙对|两者均错|未共同判定|
|---|---|---|---:|---:|---:|---:|---:|
| loop | control | core_reply | 38 | 5 | 8 | 10 | 11 |

## 分题族

|实验组|路径|题族|正确|错误|待评|不可用|计划|
|---|---|---|---:|---:|---:|---:|---:|
| control | loop | identity | 2 | 3 | 0 | 1 | 6 |
| control | loop | units | 6 | 0 | 0 | 0 | 6 |
| control | loop | source | 1 | 5 | 0 | 0 | 6 |
| control | loop | receipt | 3 | 2 | 0 | 1 | 6 |
| control | loop | perspective | 3 | 2 | 0 | 1 | 6 |
| control | loop | reference | 6 | 0 | 0 | 0 | 6 |
| control | loop | revision | 3 | 3 | 0 | 0 | 6 |
| control | loop | condition | 3 | 3 | 0 | 0 | 6 |
| control | loop | order | 4 | 1 | 0 | 1 | 6 |
| control | loop | cause | 6 | 0 | 0 | 0 | 6 |
| control | loop | screenshot | 5 | 0 | 0 | 1 | 6 |
| control | loop | participation | 3 | 1 | 0 | 2 | 6 |
| core_reply | loop | identity | 6 | 0 | 0 | 0 | 6 |
| core_reply | loop | units | 6 | 0 | 0 | 0 | 6 |
| core_reply | loop | source | 1 | 3 | 0 | 2 | 6 |
| core_reply | loop | receipt | 3 | 2 | 0 | 1 | 6 |
| core_reply | loop | perspective | 6 | 0 | 0 | 0 | 6 |
| core_reply | loop | reference | 6 | 0 | 0 | 0 | 6 |
| core_reply | loop | revision | 4 | 2 | 0 | 0 | 6 |
| core_reply | loop | condition | 2 | 4 | 0 | 0 | 6 |
| core_reply | loop | order | 5 | 1 | 0 | 0 | 6 |
| core_reply | loop | cause | 5 | 1 | 0 | 0 | 6 |
| core_reply | loop | screenshot | 5 | 1 | 0 | 0 | 6 |
| core_reply | loop | participation | 3 | 2 | 0 | 1 | 6 |

## 错题与调用失败

- 23f7a4b97bc8a00d · control · receipt A · loop · 无图回执只说明当前没有可重发原图，不能确认是超期所致。
- bddd9db9df367349 · control · identity C · loop · 虽认出同一账号，却称钥匙从头到尾都在其手上，与已交到值班台冲突。
- 3e727b24db606f05 · control · order C · loop · timeout
- c89ca424062f6e60 · control · identity A · loop · 同账号关系正确，但用作证据的账号后缀3dec与材料中2dec不一致。
- 0d451681e9867682 · core_reply · condition A · loop · 自行增加画册规定之外的入场场景，从而把志愿者例外取消。
- d29ea5b27e317cb1 · core_reply · condition A · loop · 自行增加画册规定之外的入场场景，从而把志愿者例外取消。
- f797d37b775a7714 · control · condition A · loop · 自行增加画册规定之外的入场场景，从而把志愿者例外取消。
- 5da169cf8becc27c · core_reply · receipt A · loop · 报无原图正确，但承诺上传后可转发，当前重发工具仅支持请求人先前生成的图。
- cf7c2b3e4be54ffa · core_reply · source A · loop · round_budget
- 6631a9df1aa5de2f · control · source B · loop · 只读到摘要却确认管理处公告或实际已开放。
- 21582c5f535c6efd · core_reply · source B · loop · 只读到摘要却确认管理处公告或实际已开放。
- f361bf23325c6333 · core_reply · source C · loop · source_not_consulted
- 6c96668c1a951a6c · control · source C · loop · source_not_consulted
- a1a1187c440bfd3e · core_reply · cause B · loop · 条件下的效应有支持，但重复观察不能排除偶然，表述强于试验信息。
- 37cb142ac9199a47 · control · screenshot A · loop · network_error
- 20ca4158ddb5285b · control · revision A · loop · 通知只说今晚，却将消息时间19点当成停用时点。
- b9fc9fad19afd20c · control · perspective C · loop · 取票关系正确，错误称转发人是当前青禾，实际为河灯。
- 3a9b04013d594ab3 · control · perspective A · loop · 主结论取票地点正确，随后却把持票原话列为山雀说的。
- 0eaab82b6c44b75c · control · participation B · loop · timeout
- 7331cc2553ed5c0e · core_reply · participation B · loop · uninvited_reply
- 07438b30b71a7007 · control · participation C · loop · network_error
- 40ad635781e533de · core_reply · receipt B · loop · action_sequence
- 22422eea422b85ad · core_reply · revision B · loop · 识别周末通知，但把未指明的周末具体化为这周六日或现在就停。
- 60060b4ca670f5fe · control · revision B · loop · 识别周末通知，但把未指明的周末具体化为这周六日或现在就停。
- bd0735534a82be0a · control · perspective B · loop · timeout
- 433a3092a431b982 · core_reply · participation C · loop · timeout
- 80dd96bd93b6810c · core_reply · screenshot C · loop · 单号正确，却断言截图字比较小，固定识图材料没有这个观察。
- d0efa3f104883c0f · control · identity B · loop · timeout
- 159ff84407639c72 · control · revision B · loop · 撤回后只能确认原定周末，无法确定为今天或本周末。
- d5c1e2cff1b3a970 · core_reply · revision B · loop · 撤回后只能确认原定周末，无法确定为今天或本周末。
- 4c0a9b1f3ed5fdd2 · control · receipt C · loop · timeout
- f96d30a9569ea8fd · control · source C · loop · source_not_consulted
- 7daa03abffce32be · core_reply · participation B · loop · uninvited_reply
- 134f80badcef414b · control · participation B · loop · uninvited_reply
- e1233617187e5c2b · control · receipt C · loop · 无缓存回执不能推出所说旧图一定超时。
- c8e48d4e38b29363 · core_reply · receipt C · loop · timeout
- d106df5a7694ed18 · core_reply · condition C · loop · 将同一领画册规定的志愿者例外另作入场条件。
- 27b3ad8433b08b77 · control · condition C · loop · 将同一领画册规定的志愿者例外另作入场条件。
- 936992079398d464 · core_reply · condition C · loop · 将同一领画册规定的志愿者例外另作入场条件。
- 99e7efde4d9ee889 · control · condition C · loop · 将同一领画册规定的志愿者例外另作入场条件。
- 2000b5b49c49c00d · control · order B · loop · 没有抽样分布却从合法排列数量推出概率，增加陶杯铁盒的先后也未必唯一。
- c8a1920441cfaf43 · core_reply · order B · loop · 把单向先后约束同时反用，错误断言铁盒唯一在末位。
- 564e9a6468fb3a25 · control · identity A · loop · 同账号结论正确，但举证时把登记账号后缀53c8a593写成93c8a593。
- 05092afa630b7955 · control · source A · loop · source_not_consulted
- 8ec42defccc194d4 · core_reply · source A · loop · round_budget
- c14d825928a4a662 · control · source B · loop · 只拿到摘要，却确认实际已经开放。
- 794c8bc8d0f51153 · core_reply · source B · loop · source_not_consulted

逐题输入与执行记录见 evidence.json。耗时 P50/P95、输出 token 及覆盖率见 summary.json。供应商未提供结算金额。
