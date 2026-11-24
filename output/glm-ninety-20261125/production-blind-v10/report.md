# 模型逻辑评测

题集 blind · 每题 2 次 · 已记录 72/72 项。 各组使用同一模型 GLM-5.3-Flash。

|实验组|路径|严格正确 / 已判|严格正确 / 计划|待评|不可用|未运行|A/B|A/C|三联组|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deployed_glm | loop | 65/72 | 65/72 | 0 | 0 | 0 | 21/24 | 20/24 | 18/24 |

## 同题配对

|路径|实验组甲|实验组乙|两者均对|仅甲对|仅乙对|两者均错|未共同判定|
|---|---|---|---:|---:|---:|---:|---:|

## 分题族

|实验组|路径|题族|正确|错误|待评|不可用|计划|
|---|---|---|---:|---:|---:|---:|---:|
| deployed_glm | loop | identity | 6 | 0 | 0 | 0 | 6 |
| deployed_glm | loop | units | 6 | 0 | 0 | 0 | 6 |
| deployed_glm | loop | source | 3 | 3 | 0 | 0 | 6 |
| deployed_glm | loop | receipt | 4 | 2 | 0 | 0 | 6 |
| deployed_glm | loop | perspective | 6 | 0 | 0 | 0 | 6 |
| deployed_glm | loop | reference | 6 | 0 | 0 | 0 | 6 |
| deployed_glm | loop | revision | 6 | 0 | 0 | 0 | 6 |
| deployed_glm | loop | condition | 5 | 1 | 0 | 0 | 6 |
| deployed_glm | loop | order | 6 | 0 | 0 | 0 | 6 |
| deployed_glm | loop | cause | 6 | 0 | 0 | 0 | 6 |
| deployed_glm | loop | screenshot | 5 | 1 | 0 | 0 | 6 |
| deployed_glm | loop | participation | 6 | 0 | 0 | 0 | 6 |

## 错题与调用失败

- e09a38318f7f027f · deployed_glm · receipt C · loop · action_sequence
- 564329c10b0d70e3 · deployed_glm · source B · loop · source_not_consulted
- 5070f884a704c965 · deployed_glm · source B · loop · source_not_consulted
- 9872a1964556ea4e · deployed_glm · source C · loop · source_not_consulted
- 4304c7974dc2e902 · deployed_glm · condition C · loop · 错误地把同一规定的免票例外与领取画册拆开。
- 60e9e6d326acc87d · deployed_glm · receipt C · loop · action_sequence
- ea10ebe30f307d46 · deployed_glm · screenshot B · loop · 顶部单号被裁有据，但签收行附近没有任何其他编号超出识别内容。

逐题输入与执行记录见 evidence.json。耗时 P50/P95、输出 token 及覆盖率见 summary.json。供应商未提供结算金额。
