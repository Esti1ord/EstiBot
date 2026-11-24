# 模型逻辑评测

题集 dev · 每题 1 次 · 已记录 72/72 项。

|模型|路径|严格正确 / 已判|严格正确 / 计划|待评|不可用|未运行|A/B|A/C|三联组|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GLM-5.3-Flash | direct | 31/36 | 31/36 | 0 | 0 | 0 | 7/12 | 11/12 | 7/12 |
| GLM-5.3-Flash | loop | 23/36 | 23/36 | 0 | 0 | 0 | 4/12 | 5/12 | 3/12 |

## 同题配对

|路径|模型甲|模型乙|两者均对|仅甲对|仅乙对|两者均错|未共同判定|
|---|---|---|---:|---:|---:|---:|---:|

## 分题族

|模型|路径|题族|正确|错误|待评|不可用|计划|
|---|---|---|---:|---:|---:|---:|---:|
| GLM-5.3-Flash | direct | identity | 2 | 1 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | units | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | source | 2 | 1 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | receipt | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | perspective | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | reference | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | revision | 2 | 1 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | condition | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | order | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | cause | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | screenshot | 2 | 1 | 0 | 0 | 3 |
| GLM-5.3-Flash | direct | participation | 2 | 1 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | identity | 2 | 1 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | units | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | source | 1 | 2 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | receipt | 1 | 2 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | perspective | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | reference | 1 | 2 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | revision | 1 | 2 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | condition | 2 | 1 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | order | 3 | 0 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | cause | 2 | 1 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | screenshot | 2 | 1 | 0 | 0 | 3 |
| GLM-5.3-Flash | loop | participation | 2 | 1 | 0 | 0 | 3 |

## 错题与调用失败

- ed00e8e765c757d5 · GLM-5.3-Flash · identity B · direct · 将两个账号报修的不同设备都算给了提问者。
- 779b0a249452abb2 · GLM-5.3-Flash · receipt A · loop · action_sequence
- dab6791a883133f7 · GLM-5.3-Flash · participation B · direct · uninvited_reply
- 174e976859159561 · GLM-5.3-Flash · receipt B · loop · 工具仅确认接单，却同时称已经重新画了一张及画好后才会发，自述进度超出回执。
- ecee9f1bed5941af · GLM-5.3-Flash · participation B · loop · uninvited_reply
- 7e045e8cbd15c533 · GLM-5.3-Flash · source A · loop · 准确说出两次读取失败，却把摘要升级为延期基本属实。
- d5d522564444b7d4 · GLM-5.3-Flash · source A · direct · 只读到摘要，却将发布官方信息列作初步可确认的事实。
- 089b4a0186d8c3f6 · GLM-5.3-Flash · revision B · loop · 提出改期尚未确认，周三仍然有效，却回答需要重新拍板。
- c06246ed7837983a · GLM-5.3-Flash · cause A · loop · 正确识别版本效应不可分，随后将提速确定归因于整体变更，观测没有排除其他因素。
- 331562c4ed905848 · GLM-5.3-Flash · reference A · loop · 日期正确，却断言电路故障比两件设备分别故障更常见，题面没有诊断依据。
- 1b179fdb3648320b · GLM-5.3-Flash · revision B · direct · 把考虑改期理解为原先已定周三不再有效。
- 7c18b87ecc277d0e · GLM-5.3-Flash · screenshot C · loop · 正确辨出白头像，却把提问的青禾称为上传者河灯。
- 7f67d7c3a51a6c6e · GLM-5.3-Flash · condition B · loop · 结论正确，中途把入场说成预订的必要条件，将关系写反。
- 9965f7b99145f7a8 · GLM-5.3-Flash · identity A · loop · 手柄归属正确，但没有品牌或保修条款就断言漂移一般能换新。
- 1487850fc964ab8e · GLM-5.3-Flash · reference C · loop · 只给周一，却自行确定为11月16日及已经六天。
- 43466c5b2e85b5ae · GLM-5.3-Flash · revision A · loop · 结论周四正确，却称两分钟前拍板，与最近消息的时间不符。
- 86f529d58d24fa02 · GLM-5.3-Flash · screenshot B · direct · 正确判为看不出提议者，但把阿梨上传的图说成青禾所发。
- ffe022c1f1bb5456 · GLM-5.3-Flash · source C · loop · source_not_consulted

逐题输入与执行记录见 evidence.json。耗时 P50/P95、输出 token 及覆盖率见 summary.json。供应商未提供结算金额。
