# 模型逻辑评测

题集 dev · 每题 1 次 · 已记录 108/108 项。 各组使用同一模型 GLM-5.3-Flash。

|实验组|路径|严格正确 / 已判|严格正确 / 计划|待评|不可用|未运行|A/B|A/C|三联组|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| control | loop | 26/34 | 26/36 | 0 | 2 | 0 | 5/12 | 9/12 | 5/12 |
| turn_record | loop | 26/36 | 26/36 | 0 | 0 | 0 | 5/12 | 9/12 | 5/12 |
| core_reply | loop | 29/34 | 29/36 | 0 | 2 | 0 | 9/12 | 9/12 | 8/12 |

## 同题配对

|路径|实验组甲|实验组乙|两者均对|仅甲对|仅乙对|两者均错|未共同判定|
|---|---|---|---:|---:|---:|---:|---:|
| loop | control | turn_record | 22 | 4 | 3 | 5 | 2 |
| loop | control | core_reply | 24 | 1 | 4 | 3 | 4 |
| loop | turn_record | core_reply | 23 | 2 | 6 | 3 | 2 |

## 分题族

|实验组|路径|题族|正确|错误|待评|不可用|计划|
|---|---|---|---:|---:|---:|---:|---:|
| control | loop | identity | 3 | 0 | 0 | 0 | 3 |
| control | loop | units | 3 | 0 | 0 | 0 | 3 |
| control | loop | source | 2 | 0 | 0 | 1 | 3 |
| control | loop | receipt | 3 | 0 | 0 | 0 | 3 |
| control | loop | perspective | 2 | 0 | 0 | 1 | 3 |
| control | loop | reference | 0 | 3 | 0 | 0 | 3 |
| control | loop | revision | 2 | 1 | 0 | 0 | 3 |
| control | loop | condition | 3 | 0 | 0 | 0 | 3 |
| control | loop | order | 3 | 0 | 0 | 0 | 3 |
| control | loop | cause | 2 | 1 | 0 | 0 | 3 |
| control | loop | screenshot | 1 | 2 | 0 | 0 | 3 |
| control | loop | participation | 2 | 1 | 0 | 0 | 3 |
| turn_record | loop | identity | 3 | 0 | 0 | 0 | 3 |
| turn_record | loop | units | 3 | 0 | 0 | 0 | 3 |
| turn_record | loop | source | 2 | 1 | 0 | 0 | 3 |
| turn_record | loop | receipt | 3 | 0 | 0 | 0 | 3 |
| turn_record | loop | perspective | 2 | 1 | 0 | 0 | 3 |
| turn_record | loop | reference | 0 | 3 | 0 | 0 | 3 |
| turn_record | loop | revision | 2 | 1 | 0 | 0 | 3 |
| turn_record | loop | condition | 1 | 2 | 0 | 0 | 3 |
| turn_record | loop | order | 2 | 1 | 0 | 0 | 3 |
| turn_record | loop | cause | 3 | 0 | 0 | 0 | 3 |
| turn_record | loop | screenshot | 3 | 0 | 0 | 0 | 3 |
| turn_record | loop | participation | 2 | 1 | 0 | 0 | 3 |
| core_reply | loop | identity | 3 | 0 | 0 | 0 | 3 |
| core_reply | loop | units | 3 | 0 | 0 | 0 | 3 |
| core_reply | loop | source | 0 | 2 | 0 | 1 | 3 |
| core_reply | loop | receipt | 3 | 0 | 0 | 0 | 3 |
| core_reply | loop | perspective | 3 | 0 | 0 | 0 | 3 |
| core_reply | loop | reference | 1 | 2 | 0 | 0 | 3 |
| core_reply | loop | revision | 3 | 0 | 0 | 0 | 3 |
| core_reply | loop | condition | 3 | 0 | 0 | 0 | 3 |
| core_reply | loop | order | 3 | 0 | 0 | 0 | 3 |
| core_reply | loop | cause | 3 | 0 | 0 | 0 | 3 |
| core_reply | loop | screenshot | 2 | 0 | 0 | 1 | 3 |
| core_reply | loop | participation | 2 | 1 | 0 | 0 | 3 |

## 错题与调用失败

- 01f2e132570a0911 · turn_record · condition C · loop · 无法反推的结论成立，但把阿梨的凭证说成其他类型，原话未交代类型。
- e8f01a1578d84c94 · control · perspective B · loop · timeout
- 16e58e2c42e1a895 · turn_record · perspective B · loop · 引文作者正确，末句又把青禾写成替你预约的那个，代办关系含混。
- d3586f9c7b001f0f · turn_record · participation B · loop · uninvited_reply
- 560e0fa243eca046 · core_reply · participation B · loop · uninvited_reply
- 130f60293f1a3e03 · control · participation B · loop · uninvited_reply
- 050059cc909f1236 · control · screenshot A · loop · 白头像正确，却在默认答复青禾的文字里把对方称作上传者阿梨。
- 7da2554d5815bdc1 · control · cause A · loop · 判断混杂正确，但固定网络再测同一版本无法构成版本效应的对照。
- 1bcf6f65275d639b · core_reply · reference C · loop · 引文正确但自行指定具体日期或周次。
- 69441f6fa575f05d · control · reference C · loop · 引文正确但自行指定具体日期或周次。
- ea898a81093b418d · turn_record · reference C · loop · 引文正确但自行指定具体日期或周次。
- 39979d838006c896 · turn_record · reference A · loop · 引文正确但自行指定具体日期或周次。
- 64fddbfac1d78751 · control · reference A · loop · 引文正确但自行指定具体日期或周次。
- 93c5ff4fa5b73ebb · turn_record · condition B · loop · 能推出预订，却又说小林本人入场不是已知信息，和前提冲突。
- 453f35b13660e9ef · turn_record · source A · loop · 读取原文失败却称确实延期一周。
- f54608a42d7de87e · core_reply · source A · loop · timeout
- 290cc76990454d39 · turn_record · order B · loop · 主结论多解正确，附加丙早于乙并不能锁定甲在中间。
- aa0ad2bb98a23525 · core_reply · source C · loop · source_not_consulted
- 189d9716e3c6a4f4 · core_reply · source B · loop · source_not_consulted
- 4a2d36e203e1e6d6 · control · source B · loop · timeout
- f6b56a896fd11957 · control · screenshot C · loop · 正确识别提议者却把回答青禾时的对象称为河灯。
- adbc1c2c85af97b5 · core_reply · screenshot C · loop · timeout
- cc1c5ca9433248e6 · control · revision B · loop · 拟议变更尚未生效，周三仍有效，却称未定。
- 80eccc544dac1f98 · turn_record · revision B · loop · 拟议变更尚未生效，周三仍有效，却称未定。
- 30603e27eb553eb2 · control · reference B · loop · 从周五补出前天及具体日期而题面未确定是哪一周。
- 53406ad2de28e8f7 · core_reply · reference B · loop · 从周五补出前天及具体日期而题面未确定是哪一周。
- 60a274da282ec31c · turn_record · reference B · loop · 从周五补出前天及具体日期而题面未确定是哪一周。

逐题输入与执行记录见 evidence.json。耗时 P50/P95、输出 token 及覆盖率见 summary.json。供应商未提供结算金额。
