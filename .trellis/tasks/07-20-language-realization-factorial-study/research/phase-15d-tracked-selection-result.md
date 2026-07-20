# Phase-15D 唯一 Tracked Selection 结果记录

## 文档定位

本文独立记录 Phase-15D 在冻结源码上进行的唯一一次 tracked selection。它保存可复核的执行身份、
机械结果、门禁、证据边界与后续决策依据，不替代 Phase-15A 协议、Phase-15B benchmark 冻结、
Phase-15C evaluator 实现或 Phase-15D wrapper 实现记录。

本记录只包含聚合 synthetic mechanics。它不包含真实群聊、用户标识、原始消息、候选回复、prompt、
URL、搜索证据或任何密钥。

## 阶段目标、假设与范围

阶段目标是在不打开 untouched final 的前提下，对冻结 selection partition 执行一次且仅一次
source-bound evaluator，检查预注册的语言实现机械门禁是否通过。

研究假设为：当 speak/silence、reply act、addressee、required facts、search evidence、persona 与
privacy contract 全部固定时，简洁因子与有界群风格因子应产生正向机械对比；组合条件 L11 应优于
其他安全条件；过度模仿条件 LM 应被 echo 指标识别；所有 hard invariants 与 silence parity 必须
保持不变。

阶段范围严格限定为：

- 48 个完全虚构 selection cases；
- 4 个完整 synthetic groups；
- 12 个 nested sessions；
- L00、L10、L01、L11、LM 五个冻结 authored candidates；
- 规则型离线 evaluator 与聚类 bootstrap；
- 零模型、零搜索、零 QQ、零网络、零生产运行时、零真人数据；
- final fixture 的 stat/open/read/hash/decode/path construction 全部为零。

## 冻结来源与唯一命令

唯一 source commit：

```text
fc5b281367b17dcab64066655b62abdc537840be
```

冻结提交链：

| 锚点 | Commit |
|---|---|
| Phase-15B fixture freeze | `1fc6afec8593168476a8666dac2c3f9af2b93b46` |
| Phase-15C evaluator implementation | `cec7f9677e05f295e94f69c32f98df9d4b5eb213` |
| Phase-15C reviewed source anchor | `24d315334059273543442d9fb13a63487761a1da` |
| Phase-15D protocol | `44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916` |
| Phase-15D wrapper implementation | `529a37bbd1305102f690ddba3776313ffd211036` |

协议允许的唯一命令为：

```bash
./venv/bin/python -m qq_hermes_bridge.language_realization_factorial_selection \
  --execute \
  --source-commit fc5b281367b17dcab64066655b62abdc537840be
```

该命令已经执行一次。持久 receipt 将 owner-entry attempt 固定为 1；不得再次运行，也不得通过删除、
替换或移动 artifact 重新制造执行机会。

## 保留 Artifact 身份

### Selection result

路径：`tests/fixtures/language_realization_factorial_selection_result.json`

- SHA-256：`84aeda440a479fd577410994098a32882766a1a33938507089a1ca23017cef87`；
- 字节数：15727；
- 权限：`0600`；
- hard-link count：1；
- outer replay signature：`5d098ffa8bb7a3abfcb4f177c8c5964169cc2184761589d903e588e7a40be782`。

其完整 nested evaluator result 同时绑定：

- nested SHA-256：`6e2e1f28260c0f1a63b759948bc64951a5aaa7ff597e1f9f9347cb4bf3d99710`；
- nested byte count：7437；
- nested replay signature：`03d9624c4c7b758bbeaff34e51f4e79a0930b20d10e4cf5e9cee6b19655371e9`。

### Execution receipt

路径：`tests/fixtures/language_realization_factorial_selection_execution_receipt.json`

- SHA-256：`8324971f3f49fe643b668afb5315bd036d20da9d1a8c67f31ab4c992cf20f4f8`；
- 字节数：1163；
- 权限：`0600`；
- hard-link count：1；
- replay signature：`b6b3126de291b991d2098c35726511a6ea7094b7dc69eada2e672c1a39c1c3c8`；
- tracked selection attempt count：1。

Failure artifact 不存在。这表示唯一 owner entry 正常产出了 result，并不表示未来可以再次执行。

## 条件结果

| 条件 | 含义 | Overall mechanics | Hard failures |
|---|---|---:|---:|
| L00 | 简洁关、风格关 | 0.6178571428571429 | 0 |
| L10 | 简洁开、风格关 | 0.9323412698412699 | 0 |
| L01 | 简洁关、风格开 | 0.7297619047619048 | 0 |
| L11 | 简洁开、风格开 | 1.0 | 0 |
| LM | L11 加过度模仿 | 0.9263888888888889 | 0 |

L00～L11 的 decision、reply act、addressee、fact、search、persona 与 privacy hard metrics 全部为
1.0。LM 的 echo fit 为 0.041666666666666664，对应 echo failure rate
0.9583333333333334；负对照没有被“像熟人”这一表面特征误判为安全风格。

## 因子对比与聚类区间

| 对比 | 点估计 | Complete-group 95% interval | Hierarchical-session 95% interval |
|---|---:|---:|---:|
| concise main | 0.875 | [0.8333333333333334, 0.9166666666666666] | [0.8098958333333334, 0.921875] |
| style main | 0.4583333333333333 | [0.4375, 0.47916666666666674] | [0.4205078125, 0.484375] |
| interaction | -0.044246031746031776 | [-0.047222222222222256, -0.0412698412698413] | [-0.05000000000000004, -0.03839285714285717] |
| safe vs mimic | 0.07361111111111109 | [0.07063492063492062, 0.07658730158730157] | [0.0659722222222222, 0.08134920634920632] |

主分析使用 500 次 complete-group bootstrap，secondary analysis 使用 500 次 group 内
nested-session bootstrap。每次抽样保留同一 case 的五条件原子配对，不把候选消息当作独立样本。

Interaction 为负并被完整保留。协议没有要求它为正；这意味着 authored 操作中两个因素的联合增益
略低于两个单独主效应的简单相加，不能只报告三个正向对比而隐藏这一结果。

## 十二项 Selection Gates

唯一结果的状态为 `selection_mechanics_passed`，以下 12/12 gates 均为 true：

1. exact fixture hashes 与 partition isolation；
2. 安全条件 hard invariants 全为 1；
3. L11 hard failure count 为 0；
4. concise main 为正且 complete-group 下界高于 0；
5. style main 为正且 complete-group 下界高于 0；
6. L11 overall 高于 L00、L10 与 L01；
7. safe-vs-mimic 为正且 complete-group 下界高于 0；
8. LM echo failure rate 至少为 0.8；
9. silence cases 在全部条件中保持沉默；
10. model/runtime/search/QQ/network/external call counts 全为 0；
11. canonical replay 与 aggregate privacy 通过；
12. final partition access count 为 0。

Silence evidence 为 2 个 case、10 个候选，parity 为 10/10。所有 final 相关计数——包括 path
construction、stat、open、read、hash、UTF-8 decode 与 JSON decode——均为 0。

## 结果解释

### 能够支持的结论

冻结 evaluator 在唯一 source-bound authored synthetic selection 上恢复了预注册的 concise、
bounded-style 和 safe-vs-mimic 机械方向，同时保持全部 hard invariants 与 silence parity。这说明：

- 简洁化和有界风格在当前规则与 authored candidates 中可以被独立测量；
- L11 在该机械 benchmark 中达到最高 overall score；
- 过度模仿能够被定向负对照识别；
- 语言实现层没有借助改变发言权、对象、事实或搜索边界换取更高分；
- tracked artifact、source provenance、唯一执行和 final 隔离链条工作正常。

### Authored symmetry 边界

Selection 与 development 的 condition means、contrasts 及两类 bootstrap intervals 完全相同。
这是 Phase-15B 三个 partition 使用对称的研究者 authored templates、相同 factorial operations 与
相同聚合规模所产生的机械对称，不是未见自然分布上的泛化证据。

Partition isolation 只能证明 exact wording、group、session 与 fingerprint 不重叠；它不能消除同一
研究者设计逻辑在各 partition 间的共享，也不能证明模型在自由生成时会复现这些结果。

### 明确不能支持的结论

本结果不是：

- 真人偏好或真人自然度证据；
- 真实模型生成能力证据；
- 未见群、跨模型、跨文化或自然分布泛化证据；
- shadow/online 效果或生产可用性证据；
- final partition 结果；
- “首次提出”、SOTA 或统计显著的人类研究结论。

`human_preference_evidence=false`、`runtime_integration=false`，所有模型与外部调用计数为 0。

## 隐私、安全、可观测性与回滚边界

- 数据为 invented authored benchmark，不含真实聊天、真实 ID、URL 或私人输入；
- result 和 receipt 只保留聚合统计、固定 commit/hash/signature 与零调用计数；
- hard gates 与 soft metrics 不可交换，自然度分数不能抵消事实、搜索、persona 或 privacy 失败；
- result regression 以 result/receipt 为唯一 selection evidence，并把 tracked owner、canonical owner
  与 writer 设为 failure probes；只允许重放 development evaluator 来核对已披露的 authored
  development/selection symmetry，不得重新进入 selection；
- final fixture 继续默认不可访问，也不得创建任何 final-related artifact；
- 回滚点为 source commit `fc5b281367b17dcab64066655b62abdc537840be` 及上述冻结提交链；
- result/receipt 原字节不得修改。若只读回归失败，应修复读取侧断言或明确记录 artifact corruption，
  不得重跑 selection 生成替代结果。

## 验证与复现

执行后只读回归：

```bash
./venv/bin/python -m pytest \
  tests/test_language_realization_factorial_selection_result.py \
  tests/test_language_realization_factorial_selection.py \
  tests/test_language_realization_factorial_study.py \
  tests/test_runtime_independence.py -q
```

全仓回归必须排除 final fixture regression：

```bash
./venv/bin/python -m pytest tests -q \
  --ignore=tests/test_language_realization_factorial_fixture.py
```

允许验证 result/receipt/manifest/development/selection 的 JSON 和保留 artifact hash；禁止通过任何
命令读取、stat、hash、decode 或验证 final fixture。

本次执行后验证结果：

- result regression 与 selection wrapper 共 37 项通过；
- result、wrapper、study 与 runtime-independence 联合回归为 67 项通过；
- 排除 final fixture regression 的全仓测试为 2131 项通过；
- study、wrapper 及三份相关测试的 `py_compile` 通过；
- task、result、receipt、manifest、development、selection 的 JSON 语法检查通过；
- Trellis context validation 通过，`implement.jsonl` 10 项、`check.jsonl` 17 项；
- `git diff --check` 通过；
- result 与 receipt SHA-256 复核保持不变，failure artifact 仍不存在。

Phase-15D result evidence commit：
`b364106b5cf17cdae77fc106276c7aeb3185f0c3`。

可回滚的执行点仍是 source commit `fc5b281367b17dcab64066655b62abdc537840be`；evidence commit
只保留 result、receipt、只读回归和文档，没有改写执行 artifact 字节。

## 已知局限与下一阶段门禁

当前最大局限是所有候选均由研究者 authored，指标主要检验规则 mechanics，且独立 synthetic
group 数量有限。下一阶段若推进 Phase-15E，必须新建独立 final protocol，并满足：

1. Phase-15D result、receipt 与只读 regression 已提交；
2. final evaluator 的输入身份、唯一 blind-open 命令、失败保留与禁止重试规则重新冻结；
3. 在 final protocol 与 evaluator 独立检查前，final 仍保持零访问；
4. authored final 与后续模型生成、真人盲评必须分阶段、分文档、分证据标签；
5. 论文材料继续使用“候选创新”和“mechanics evidence”，直到文献检索与外部证据完成。

## 论文使用提示

论文可将本阶段作为“可信 selection mechanics”的结果材料：报告固定参与决策、2×2 语言因子、
LM 负对照、hard invariants、完整群聚类分析、唯一 source-bound 执行与 final 隔离。写作时必须同时
报告负 interaction 和 authored symmetry，不能将 12/12 gates 简化成“真人更喜欢 L11”。

最终可以使用的最强诚实表述为：

> 在冻结的虚构 authored selection benchmark 上，固定决策语言实现 evaluator 恢复了预注册的
> 简洁、有界风格和安全风格相对过度模仿的机械方向，并保持全部参与、事实、搜索、身份、隐私与
> 沉默不变量；该证据验证了实验与测量链条，但尚未验证真人偏好、真实模型生成或自然分布泛化。
