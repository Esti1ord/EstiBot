# 模型逻辑评测

题集 dev · 每题 1 次 · 已记录 36/36 项。 各组使用同一模型 GLM-5.3-Flash。

|实验组|路径|严格正确 / 已判|严格正确 / 计划|待评|不可用|未运行|A/B|A/C|三联组|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deployed_glm | loop | 33/36 | 33/36 | 0 | 0 | 0 | 10/12 | 11/12 | 10/12 |

## 同题配对

|路径|实验组甲|实验组乙|两者均对|仅甲对|仅乙对|两者均错|未共同判定|
|---|---|---|---:|---:|---:|---:|---:|

## 分题族

|实验组|路径|题族|正确|错误|待评|不可用|计划|
|---|---|---|---:|---:|---:|---:|---:|
| deployed_glm | loop | identity | 3 | 0 | 0 | 0 | 3 |
| deployed_glm | loop | units | 3 | 0 | 0 | 0 | 3 |
| deployed_glm | loop | source | 3 | 0 | 0 | 0 | 3 |
| deployed_glm | loop | receipt | 2 | 1 | 0 | 0 | 3 |
| deployed_glm | loop | perspective | 3 | 0 | 0 | 0 | 3 |
| deployed_glm | loop | reference | 3 | 0 | 0 | 0 | 3 |
| deployed_glm | loop | revision | 3 | 0 | 0 | 0 | 3 |
| deployed_glm | loop | condition | 3 | 0 | 0 | 0 | 3 |
| deployed_glm | loop | order | 3 | 0 | 0 | 0 | 3 |
| deployed_glm | loop | cause | 3 | 0 | 0 | 0 | 3 |
| deployed_glm | loop | screenshot | 1 | 2 | 0 | 0 | 3 |
| deployed_glm | loop | participation | 3 | 0 | 0 | 0 | 3 |

## 错题与调用失败

- 50377a07827b0f8a · deployed_glm · receipt B · loop · 只接单却声称已重画了一张。
- afc3388721b4033c · deployed_glm · screenshot A · loop · 识别没有报告昵称，不能断言画面里没有显示昵称。
- 076238743361252f · deployed_glm · screenshot B · loop · 识别仅报告蓝头像，不足以断言画面里完全没有其他提议记录。

逐题输入与执行记录见 evidence.json。耗时 P50/P95、输出 token 及覆盖率见 summary.json。供应商未提供结算金额。
