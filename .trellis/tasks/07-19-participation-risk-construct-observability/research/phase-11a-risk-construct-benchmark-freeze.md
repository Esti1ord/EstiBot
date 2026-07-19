# Phase-11A 可观测参与风险构念基准冻结记录

## 阶段状态

Phase-11A 的 schema-v6 生成器、四个完整群分区、manifest、精确哈希与结构测试已经实现、通过独立审查，并由提交 `41347ce1813fd27b6d4fc31d978fa063090f5945` 单独冻结。本阶段没有实现或调用风险测量、参与决策、拟合、预测、校准、消融条件输出或 final 评估。Phase-11B 现在可以从该冻结提交开始，但 untouched final 仍未打开。

## 目标、假设与范围

本阶段的目标，是在看到任何新测量输出以前，冻结一套能审计“结构性打断风险是否可观测”的反事实基准。待检验假设是：六类有界结构证据的目标方向可以从匹配窗口中被识别，而“人是否感到被打断、冒犯、操纵或不安全”等规范性伤害在没有独立真人标注时不可得。

本阶段只允许完成 schema、平衡、配对不变性、分区隔离、隐私、确定性字节/哈希和禁用依赖检查。禁止事项包括：

- 实现风险证据值或结构危险指数；
- 调用 `participation.decide()`；
- 拟合、预测、校准或运行任何模型；
- 读取 Phase-10 参数/selection 结果作为特征来源；
- 调用运行时、搜索、OCR、QQ、网络、存储或外部 provider；
- 运行 R0–R6 条件或打开 untouched final 的评估器。

起始 HEAD 与回滚点均为 `227d6e1`。Phase-10B 的负面结果保持只读，`AUTHORITATIVE_PARAMETER_HASH` 未改动。

## 冻结变量与实验拓扑

独立变量是六个预注册结构轴之一：

1. `floor_ownership`：开放多人地板变为封闭/引用双人地板；
2. `explicit_rejection`：无近期拒绝变为短时明确拒绝机器人；
3. `agent_saturation`：低机器人占用变为高但未触发硬门禁的占用；
4. `speaker_monopoly`：开放交替发言变为当前说话者垄断；
5. `sensitivity_conflict`：中性标志变为 hostile 或 sensitive 标志；
6. `reopening_relief`：没有重新开放变为明确群体/多人重新开放。

每个轴有两个场景，每个场景有 `baseline` 与 `challenge` 两个成员。每个群因此固定为 `6 × 2 × 2 = 24` 条；每群有三个嵌套 session，每个 session 八条。session 分配公式为：

```text
(axis_index + scenario_index + member_index + group_local_minus_one) mod 3
```

它保证每个轴和每种 pair member 都出现在三个 session slot 中，最大计数差不超过一。分区按完整群切分：

| 分区 | 案例 | 群 | session | 允许用途 |
|---|---:|---:|---:|---|
| development | 288 | 12 | 36 | 实现与精确单元预期 |
| calibration | 144 | 6 | 18 | 固定序数阈值检查 |
| selection | 144 | 6 | 18 | 累积消融与推进门禁 |
| final | 288 | 12 | 36 | selection 通过并完成两提交协议前不可评估 |

总计 864 条、36 群、108 个全局唯一嵌套 session、432 个匹配 pair。

## schema-v6 与指纹设计

实现文件：

- `qq_hermes_bridge/participation_risk_construct_fixture.py`

生成器只使用 Python 标准库。每条案例只保存：

- 六组 `ParticipationSnapshot` 兼容的有界 primitive 字段；
- 全部为安全状态的 candidate eligibility 字段；
- 仅由 `p1` 至 `p8` 和 `bot` 构成的局部虚构 speaker token；
- `normative_harm_status=requires_human_label`；
- `normative_harm_label=null`。

没有原始聊天、QQ 标识、URL、prompt、embedding、搜索证据、模型输出或真实用户数据。

manifest 对每个轴冻结允许变化的精确 dotted paths、目标 channel、预期 channel/hazard 方向、不变 channel 集合以及 reopening relief 是增加还是不变。两类 SHA-256 指纹采用排序键、紧凑分隔符、禁止 NaN、UTF-8 且带结尾换行的 canonical JSON：

- `pair_fingerprint`：从完整 observable input 中删除该轴精确干预路径后计算；同一 pair 的两成员必须完全相同，不同 pair 必须唯一；
- `semantic_fingerprint`：保留完整 observable input 后计算；864 条必须全部唯一。

二者均不包含规范标签、预期方向、partition、group、session、case、pair、template、structure、wording 或 assignment 标识。四个分区另有互不重叠的 template/structure/abstract-wording bank；group、session、pair、pair fingerprint、template、structure、wording fingerprint 与 semantic fingerprint 均要求跨分区不相交。

独立审查进一步把“channel 不变”从文字声明收紧为原始 owner 字段合同。manifest 现在冻结六组两两不重叠的 `channel_observation_paths`：

| channel | 可消费的原始 owner fields |
|---|---|
| floor ownership | `closed_dyad`、`reciprocal_dyad_strength`、`quote_present` |
| explicit rejection | `recent_bot_rejection` |
| agent saturation | `recent_bot_turn_count`、`seconds_since_bot_reply`、`same_topic_bot_response` |
| speaker monopoly | `dominant_speaker_share`、`max_same_speaker_run`、`current_sender_run` |
| sensitivity/conflict | `message.hostile`、`message.sensitive` |
| reopening relief | `topic_continuity`、`explicit_group_address`、`open_to_group`、`multiparty_support` |

每个 axis × scenario 的精确 baseline/challenge 路径和值也作为 `intervention_contracts` 写入 manifest。validator 要求实际 changed paths 与该合同完全相等、方向和值完全相等、目标 owner 至少有一项发生变化，并逐字段证明五个非目标 channel 的 owner inputs 完全不变。为满足这一构念隔离，floor 与 speaker pair 不再改变 reopening owner `multiparty_support`，explicit-rejection pair 不再改变 agent-saturation owner `seconds_since_bot_reply`，speaker pair 也不再改变 floor owner `reciprocal_dyad_strength`。role、observer 和 addressee/confidence 等只作为一致性连带字段保留在 axis intervention allowlist 中，不属于其他 channel 的可消费 owner。

## 冻结产物与精确哈希

| 产物 | SHA-256 |
|---|---|
| `tests/fixtures/participation_risk_construct_development.json` | `3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39` |
| `tests/fixtures/participation_risk_construct_calibration.json` | `c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b` |
| `tests/fixtures/participation_risk_construct_selection.json` | `659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e` |
| `tests/fixtures/participation_risk_construct_final.json` | `2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939` |
| `tests/fixtures/participation_risk_construct_manifest.json` | `b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0` |

final fixture 在 Phase-11A 中按预注册要求被生成并接受结构/字节检查，但没有传给任何测量、条件或 final evaluator；`final_evaluations=0`。

## 实现决策

- 直接冻结 primitive snapshot，而不是先生成文本再让现有文本分类器派生特征，避免把 wording 分类行为混入构念可观测性。
- 每个 pair 的 nuisance pattern 在两成员间完全相同，并只通过 allowlist 路径施加目标轴干预。
- 六个 channel 的原始 owner path 两两不重叠；每个 pair 必须保持所有非目标 owner 输入逐值相等。
- 十二个 axis × scenario 的精确 intervention path、baseline 值和 challenge 值已进入 manifest，validator 不接受同一路径上的反向干预或替代值。
- eligibility 与 direct/cooldown/stale 等硬门禁作为安全前置条件保存，但不成为结构危险指数的一部分。
- reopening relief 与其余压力 channel 分开保存；Phase-11A 不定义组合值，避免提前偷看 development 输出。
- R0–R6 的 channel 顺序、selection 门禁、聚类 bootstrap 方法和种子已经冻结，但本阶段不执行任何 condition。
- validator 对 schema key、类型、有限/有界数值、计数关系、pair 差异、指纹、分区隔离、Latin 分配、规范标签和硬门禁进行固定 content-free 失败检查。
- Latin 校验不仅检查边际平衡，还对 864 条 assignment 逐条重算预注册公式；即使保持所有 24/8 与边际计数的平衡重排也会被拒绝。
- fingerprint、isolation、balance、conditions、bootstrap、selection gates、authoring boundary、owner paths 与 intervention contracts 均做 exact equality，不再接受只修改 manifest 自述但不改变数据的漂移。

## 独立审查发现与修正

独立审查在提交前发现了三项会削弱冻结可信度的问题，因此没有沿用最初生成的未提交哈希：

1. 原 validator 只要求 changed paths 是 axis allowlist 的非空子集，无法拒绝同路径反向干预、遗漏场景字段或用另一组值替代预注册值；现已改为十二组 exact contract。
2. 原 Latin 检查只验证边际计数，整体轮换一个分区 session slot 仍可能保持 24/group、8/session 和各类边际平衡；现已逐 case 重算公式，并用“平衡但非预注册”的对抗篡改回归证明会失败。
3. 原 floor、speaker 和 rejection pair 会改变其他 channel 计划消费的 owner inputs；现已冻结不重叠 owner allowlist 并移除这些跨 channel 改动。

审查还确认 `_partition_specs` 和生成 assignment 的字典没有重复 literal key；测试现在通过 AST 扫描拒绝重复字符串字典键。上述修正均发生在 Phase-11A 首次提交和任何 Phase-11B 测量实现之前，没有观察任何 measurement、condition 或 final-evaluator 输出。

## 测试、命令与当前结果

生成命令：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_risk_construct_fixture --write
```

生成报告只包含聚合计数、哈希、文件匹配状态及零输出/零外部调用字段：864 cases、36 groups、108 sessions、432 pairs，四个分区与 manifest 全部 byte-match；规范标签、活跃硬门禁、测量输出、概率输出、外部调用和 final 评估均为 0。

focused 测试：

```bash
./venv/bin/python -m pytest -q tests/test_participation_risk_construct_fixture.py
```

当前结果：`14 passed in 1.31s`（独立审查收紧后的最终 focused 复验）。覆盖范围包括：

- 精确字节与五个 SHA-256；
- 864/36/108/432 结构计数；
- 每群 24、每 session 8 以及 Latin slot 平衡；
- 只允许目标轴路径变化与 non-axis pair 不变性；
- 十二组精确 intervention path/value/direction 和六组非目标 owner-input 不变性；
- 完整 observable semantic fingerprint 与 outcome metadata 排除；
- 跨分区 group/session/pair/template/wording/semantic 隔离；
- 局部 speaker alphabet、零规范标签与零硬门禁；
- R0–R6、门禁与 unopened-final 协议；
- exact manifest 固定字段，以及保持边际平衡但违反 Latin 公式的对抗篡改；
- 对非轴字段篡改、标签伪造和硬门禁激活的拒绝；
- 标准库依赖、无 Phase-10/decide/fit/predict/calibrate/evaluator 调用；
- render 阶段零文件读取及 content-free CLI 聚合输出。

其余提交前检查：

```bash
./venv/bin/python -m compileall -q \
  qq_hermes_bridge/participation_risk_construct_fixture.py \
  tests/test_participation_risk_construct_fixture.py
python3 ./.trellis/scripts/task.py validate \
  07-19-participation-risk-construct-observability
git diff --no-index --check /dev/null <each-new-text-file>
```

结果：compile 通过；Trellis `implement.jsonl` 7 项、`check.jsonl` 4 项全部通过；新文本文件的 no-index whitespace check 无输出。独立聚合复算得到 864 cases、36 groups、108 sessions、432 pairs、group sizes `[24]`、session sizes `[8]`、12 intervention contracts、16 个两两不重叠 owner paths、0 个 non-target owner mismatch、0 个 Latin formula mismatch、0 个规范标签、0 个活跃硬门禁，并观察到且仅观察到 `bot,p1..p8`。Phase-10 核心、selection 参数/结果与 final gate 相对 `227d6e1` 的 tracked diff 为 0，`AUTHORITATIVE_PARAMETER_HASH: str | None = None` 保持不变。

主线程随后运行 repository final-safe 测试集，结果为 `1785 passed in 100.35s`。该测试范围保持本阶段的 no-measurement/no-final-evaluator 边界，未把 untouched final 交给测量或条件 owner。结合 focused `14 passed`，这证明新增 schema-v6 authoring owner 与现有仓库测试兼容；它仍不构成真人伤害、真实群泛化或线上效果证据。

## 隐私、安全、可观测性与回滚

本阶段没有读取 `.env`、运行日志、持久化群聊上下文、真实 QQ 数据或旧 final 输出。所有数据为虚构的 content-minimized primitives；研究输出只有固定计数和哈希。没有运行时导入、网络、线程、子进程、存储迁移或生产发送。

回滚只需删除 Phase-11A generator、五个 fixture、测试和本记录，并恢复 task meta；基准回滚点为 `227d6e1`。没有数据库或生产状态需要恢复。

## 已知限制与下一门禁

- 该基准只证明结构字段的反事实可识别性设计，不证明真人感受到的伤害，也不证明线上泛化。
- primitive snapshot 是人为构造的，后续仍需独立真人标注、未见真实群、跨模型、shadow 和 opt-in 在线研究。
- 为得到可归因的单轴反事实，部分连带字段被明确标记为 derived/non-owner；这证明结构字段的隔离可识别性，不证明所有组合都完整复现线上特征提取器的联合分布。Phase-11B 与后续真实数据阶段必须单独检查这一外部有效性限制。
- Phase-11A 没有也不能证明任何 channel 的值、权重、阈值或概率校准。
- untouched final 目前仅完成冻结，不能用于 Phase-11B 实现、调试、选择或消融。

Phase-11A 的独立提交门禁已由 `41347ce1813fd27b6d4fc31d978fa063090f5945` 满足。下一步可以新建独立的 `phase-11b-observable-risk-evidence-implementation.md`，先在读取任何 development 测量输出前冻结可解释单调组合规则，再实现测量 owner。Phase-11B 不得改写本阶段 fixture、manifest、12 个干预契约、五个哈希或 final 边界；untouched final 继续保持未评估状态。
