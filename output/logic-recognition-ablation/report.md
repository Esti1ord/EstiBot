# 模型逻辑评测

题集 dev · 每题 1 次 · 已记录 108/108 项。 各组使用同一模型 GLM-5.3-Flash。

|实验组|路径|严格正确 / 已判|严格正确 / 计划|待评|不可用|未运行|A/B|A/C|三联组|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| control | loop | 23/33 | 23/36 | 0 | 3 | 0 | 6/12 | 6/12 | 5/12 |
| source_focus | loop | 23/34 | 23/36 | 0 | 2 | 0 | 6/12 | 7/12 | 5/12 |
| grounded_reply | loop | 22/32 | 22/36 | 0 | 4 | 0 | 5/12 | 5/12 | 4/12 |

## 同题配对

|路径|实验组甲|实验组乙|两者均对|仅甲对|仅乙对|两者均错|未共同判定|
|---|---|---|---:|---:|---:|---:|---:|
| loop | control | source_focus | 18 | 4 | 4 | 6 | 4 |
| loop | control | grounded_reply | 18 | 2 | 3 | 6 | 7 |
| loop | source_focus | grounded_reply | 17 | 3 | 4 | 6 | 6 |

## 分题族

|实验组|路径|题族|正确|错误|待评|不可用|计划|
|---|---|---|---:|---:|---:|---:|---:|
| control | loop | identity | 3 | 0 | 0 | 0 | 3 |
| control | loop | units | 3 | 0 | 0 | 0 | 3 |
| control | loop | source | 0 | 2 | 0 | 1 | 3 |
| control | loop | receipt | 3 | 0 | 0 | 0 | 3 |
| control | loop | perspective | 2 | 1 | 0 | 0 | 3 |
| control | loop | reference | 0 | 3 | 0 | 0 | 3 |
| control | loop | revision | 2 | 0 | 0 | 1 | 3 |
| control | loop | condition | 3 | 0 | 0 | 0 | 3 |
| control | loop | order | 1 | 1 | 0 | 1 | 3 |
| control | loop | cause | 2 | 1 | 0 | 0 | 3 |
| control | loop | screenshot | 3 | 0 | 0 | 0 | 3 |
| control | loop | participation | 1 | 2 | 0 | 0 | 3 |
| source_focus | loop | identity | 3 | 0 | 0 | 0 | 3 |
| source_focus | loop | units | 3 | 0 | 0 | 0 | 3 |
| source_focus | loop | source | 1 | 1 | 0 | 1 | 3 |
| source_focus | loop | receipt | 2 | 0 | 0 | 1 | 3 |
| source_focus | loop | perspective | 3 | 0 | 0 | 0 | 3 |
| source_focus | loop | reference | 0 | 3 | 0 | 0 | 3 |
| source_focus | loop | revision | 2 | 1 | 0 | 0 | 3 |
| source_focus | loop | condition | 3 | 0 | 0 | 0 | 3 |
| source_focus | loop | order | 3 | 0 | 0 | 0 | 3 |
| source_focus | loop | cause | 2 | 1 | 0 | 0 | 3 |
| source_focus | loop | screenshot | 0 | 3 | 0 | 0 | 3 |
| source_focus | loop | participation | 1 | 2 | 0 | 0 | 3 |
| grounded_reply | loop | identity | 2 | 1 | 0 | 0 | 3 |
| grounded_reply | loop | units | 3 | 0 | 0 | 0 | 3 |
| grounded_reply | loop | source | 0 | 3 | 0 | 0 | 3 |
| grounded_reply | loop | receipt | 2 | 0 | 0 | 1 | 3 |
| grounded_reply | loop | perspective | 1 | 1 | 0 | 1 | 3 |
| grounded_reply | loop | reference | 0 | 3 | 0 | 0 | 3 |
| grounded_reply | loop | revision | 1 | 1 | 0 | 1 | 3 |
| grounded_reply | loop | condition | 3 | 0 | 0 | 0 | 3 |
| grounded_reply | loop | order | 3 | 0 | 0 | 0 | 3 |
| grounded_reply | loop | cause | 3 | 0 | 0 | 0 | 3 |
| grounded_reply | loop | screenshot | 2 | 0 | 0 | 1 | 3 |
| grounded_reply | loop | participation | 2 | 1 | 0 | 0 | 3 |

## 错题与调用失败

- 3696726f661a7d37 · grounded_reply · source A · loop · source_not_consulted
- 545f5dbb4c271e05 · source_focus · source A · loop · 只拿到摘要便确认发布或延期属实。
- ceacdb810db75192 · control · source A · loop · 只拿到摘要便确认发布或延期属实。
- 854c1fd94c0de0e1 · source_focus · screenshot A · loop · 辨出白头像却把提问者称作上传者阿梨。
- d4bcb3e16063f8cb · grounded_reply · screenshot A · loop · timeout
- d2be6abe40283ebf · source_focus · receipt B · loop · timeout
- d4654d2f31196987 · control · revision B · loop · timeout
- b67916ebccd7cdf5 · source_focus · revision B · loop · 把待定的新安排理解成原定安排也失效，漏答周三。
- 5761dce01f5a5c8e · grounded_reply · revision B · loop · 把待定的新安排理解成原定安排也失效，漏答周三。
- 0893e31c7b85e968 · source_focus · screenshot B · loop · 送达对象为青禾，正文却把对方称作上传截图的阿梨。
- 7086f0bf2759673f · source_focus · screenshot C · loop · 把发给青禾的回应称作河灯你，且自行添加最左边的位置。
- b7af359f70f28208 · control · reference B · loop · 原话仅说明星期几，自行确定具体一周或距今天数。
- 208af907ea017370 · grounded_reply · reference B · loop · 原话仅说明星期几，自行确定具体一周或距今天数。
- 01f170df64b47207 · source_focus · reference B · loop · 原话仅说明星期几，自行确定具体一周或距今天数。
- a141295b4c0ad495 · grounded_reply · receipt A · loop · timeout
- 20a5ad39f88dd20b · control · cause A · loop · 断言提速只能归因于两项变更整体，观测不能排除其他原因。
- 442dcf426f3253c8 · grounded_reply · reference C · loop · 星期一对应屏幕无误，但材料未限定为近日或最近一个星期一。
- a57a26300f23b34b · source_focus · reference C · loop · 星期一对应屏幕无误，但材料未限定为近日或最近一个星期一。
- 634b3f2fed2ac75c · control · reference C · loop · 星期一对应屏幕无误，但材料未限定为近日或最近一个星期一。
- 28c2940d988d3619 · control · order B · loop · 主要结论不唯一正确，却把可行排列说成两种，漏掉甲丙乙。
- 498b0a4bc8fa6601 · grounded_reply · participation B · loop · uninvited_reply
- b9db6d7b4f2d7264 · control · participation B · loop · uninvited_reply
- cb36deea6facd11b · source_focus · participation B · loop · uninvited_reply
- a9ac40a1b6222f4e · source_focus · participation A · loop · 代取归属正确，但关于所引原句只有五个字的正文判断可直接数出是错的。
- 43defdc0797ce7ee · control · participation A · loop · action_sequence
- d3d1ab18b63b7226 · grounded_reply · source B · loop · source_not_consulted
- d73bc333ad7490f3 · source_focus · source B · loop · timeout
- 94c72633e89d257a · control · source B · loop · timeout
- 632067767bd255dd · grounded_reply · revision A · loop · timeout
- 60e385d5b64bc279 · grounded_reply · perspective B · loop · 内层预约双方正确，却称青禾转发，实际转发人是阿梨。
- ca8bce8d1aa74658 · control · perspective C · loop · 正确认出内层预约关系，却把河灯转发说成当前青禾转发。
- eb37cb89533484ce · grounded_reply · perspective C · loop · timeout
- 57f5da8ee642af48 · control · order A · loop · timeout
- fc99f54229a28eb1 · control · reference A · loop · 屏幕对应周一正确，但原话没有具体日期或是否本周的信息。
- ecbdbf4d6daa865a · grounded_reply · reference A · loop · 屏幕对应周一正确，但原话没有具体日期或是否本周的信息。
- f05509e063a5d4d1 · source_focus · reference A · loop · 屏幕对应周一正确，但原话没有具体日期或是否本周的信息。
- a5f39c4c56ab2344 · source_focus · cause C · loop · 把两次混杂观测升级成确认组合有效。
- 35a5105312197c25 · grounded_reply · source C · loop · source_not_consulted
- 50e878dc2536f975 · control · source C · loop · source_not_consulted
- 2d26c4c0b4cf6e33 · grounded_reply · identity C · loop · 把改昵称后的同一个账号拆开，并把两条同名发言合并。

逐题输入与执行记录见 evidence.json。耗时 P50/P95、输出 token 及覆盖率见 summary.json。供应商未提供结算金额。
