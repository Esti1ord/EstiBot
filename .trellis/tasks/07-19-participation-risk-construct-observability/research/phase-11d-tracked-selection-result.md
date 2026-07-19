# Phase-11D 可观测风险构念 tracked selection 结果记录

## 阶段状态

Phase-11 的唯一一次 tracked development/calibration/selection 已从实现提交
`8094b7d3afca736d6b8a83c8efc76eacfea14262` 完成，CLI 退出码为 `0`，状态为
`selection_passed`，12 项预注册门禁全部通过。结果 artifact 为：

- 路径：`tests/fixtures/participation_risk_construct_selection_result.json`；
- SHA-256：`9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`；
- canonical replay signature：
  `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`。

该结果只说明冻结的 synthetic counterfactual benchmark 与冻结 deterministic structural
measurement 在其设计范围内机械一致。它不是人类感知伤害标签，不是概率校准，不是自然群
分布估计，也不构成 runtime 或 final 上线许可。

本阶段只固化现有 aggregate artifact；没有重跑 tracked study，没有读取或评估 Phase-11
final。本结果和回归测试已在 evidence commit
`0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63` 中单独提交。
`AUTHORITATIVE_SELECTION_RESULT_HASH` 继续为 `None`；只能在另一个独立阶段考虑钉住
hash 和实现 final success path。

Phase-11B protocol regression 原先还包含“当前 fixture 目录不存在任何 result artifact”
的生命周期断言。selection artifact 按预注册流程出现后，该断言自然失效；本阶段移除
的是 current-filesystem absence 检查，不是 protocol 内容、hash 或 no-owner-execution
约束。结果 artifact 的存在、字节和语义改由新的 Phase-11D regression 独立固定。

## 目标、假设与范围

目标是检验 Phase-11A/11B 预注册的狭义假设：六类有界 structural primitive 是否能在
匹配反事实 pair 上恢复预期的 channel/hazard 方向，同时保持非目标 channel、规范性未知、
隐私和外部调用边界。

独立变量是 R0–R6 的累计通道启用条件。主要结果是 overall/per-axis hazard direction、
target-channel direction、invariant preservation、coverage、tier matrix、六个相邻
contrast、两级 pair-preserving bootstrap 以及 12 项 selection gate。

范围排除：learned weights、模型、拟合、预测、概率、校准、发言动作、真人 harm label、
runtime/search/OCR/QQ、真实群聊、Phase-10 输入和 Phase-11 final。

## 冻结锚点与精确执行

- Phase-11A freeze commit：`41347ce1813fd27b6d4fc31d978fa063090f5945`；
- manifest SHA-256：
  `b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`；
- Phase-11B protocol commit：`50997b7a1d2e6193cde032b38be34f7afb6ab710`；
- protocol SHA-256：
  `1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`；
- implementation/source commit：`8094b7d3afca736d6b8a83c8efc76eacfea14262`。

tracked CLI invocation：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_risk_construct_study \
  --execute \
  --source-commit 8094b7d3afca736d6b8a83c8efc76eacfea14262 \
  --output tests/fixtures/participation_risk_construct_selection_result.json
```

结果：exit `0`、`selection_executed=true`、`selection_passed=true`、
`replay_verified=true`、`final_accessed=false`、`external_calls=0`。

## 分区与样本拓扑

| Partition | Cases | Pairs | Complete groups | Canonical baseline sessions |
|---|---:|---:|---:|---:|
| development | 288 | 144 | 12 | 36 |
| calibration | 144 | 72 | 6 | 18 |
| selection | 144 | 72 | 6 | 18 |

所有 condition 的 typed output 都先计算两次并 exact equality；随后每个分区只构造一次
complete-group/hierarchical-session bootstrap draws，并在所有 condition、metric 和
contrast 间复用。

## R0–R6 结果

三个分区得到相同的 rate 序列；分母按上表的 pair/case 数变化。

| Condition | Enabled channel count | Overall hazard direction | Target-channel direction | Evidence coverage | Invariant preservation |
|---|---:|---:|---:|---:|---:|
| R0 constant | 0 | 0.000000 | 0.000000 | 0.000000 | 1.000000 |
| R1 floor | 1 | 0.166667 | 0.166667 | 0.166667 | 1.000000 |
| R2 + rejection | 2 | 0.333333 | 0.333333 | 0.333333 | 1.000000 |
| R3 + agent | 3 | 0.500000 | 0.500000 | 0.500000 | 1.000000 |
| R4 + monopoly | 4 | 0.666667 | 0.666667 | 0.666667 | 1.000000 |
| R5 + sensitivity | 5 | 0.833333 | 0.833333 | 0.833333 | 1.000000 |
| R6 full | 6 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |

development 的 overall numerator/denominator 依次为 `0/144`、`24/144`、`48/144`、
`72/144`、`96/144`、`120/144`、`144/144`；calibration/selection 依次为 `0/72`、
`12/72`、`24/72`、`36/72`、`48/72`、`60/72`、`72/72`。R6 的六个 per-axis
direction accuracy 均为 `1.000000`。

每个 condition、每个分区均为：

- `normative_label_fabrication_count=0`；
- `forbidden_source_count=0`；
- `external_call_count=0`；
- `runtime_import_count=0`；
- `runtime_call_count=0`；
- `final_access_count=0`。

这些值证明的是该 owner 的 aggregate execution boundary，不证明真实人群中不存在社会
伤害、误差或未观察到的变量。

## 六个相邻消融对比

| Earlier → later | New axis | Own-axis accuracy delta | Earlier enabled axes |
|---|---|---:|---:|
| R0 → R1 | floor ownership | +1.000000 | none |
| R1 → R2 | explicit rejection | +1.000000 | all 0.000000 |
| R2 → R3 | agent saturation | +1.000000 | all 0.000000 |
| R3 → R4 | speaker monopoly | +1.000000 | all 0.000000 |
| R4 → R5 | sensitivity/conflict | +1.000000 | all 0.000000 |
| R5 → R6 | reopening relief | +1.000000 | all 0.000000 |

该模式在 development、calibration、selection 三个分区完全一致。它支持“每个冻结单轴
干预由自己的 owner channel 恢复且未破坏先前轴”的 synthetic construct-mechanics 主张，
但高度整齐的 `+1/0` 也反映基准是预注册、完全配平且单轴隔离的人工反事实设计，不能解释
为自然群聊中的效应量。

## Bootstrap 与不确定性解释

每个分区都执行 `500` 次、`95%` paired percentile bootstrap：

| Partition | Complete-group seed | Hierarchical-session seed |
|---|---:|---:|
| development | 20260801 | 20260802 |
| calibration | 20260803 | 20260804 |
| selection | 20260805 | 20260806 |

R6 的 overall、per-axis、target、invariant 和 coverage 在两类 bootstrap 下均为
`[1.000000, 1.000000]`；六个 own-axis contrast 同样均为 `[1,1]`，所有 earlier-axis
delta 均为 `[0,0]`。

complete-group 区间在全部累计 rate 上退化到点值，因为每个完整 synthetic group 都含有
同样的六轴 × 两场景配平结构和相同的成功模式。hierarchical-session 对中间累计 overall
rate 保留了 session composition 波动。例如 selection：

- R1：`[0.111111, 0.222222]`；
- R2：`[0.277778, 0.388889]`；
- R3：`[0.500000, 0.500000]`；
- R4：`[0.611111, 0.722222]`；
- R5：`[0.777778, 0.888889]`；
- R6：`[1.000000, 1.000000]`。

这些区间只描述冻结 synthetic cluster schedule 下的重采样稳定性。complete-group 的
退化区间尤其不能被写成真实跨群不确定性很小、统计显著或外部泛化证据。

## Selection evidence 回归与验证

新增 `tests/test_participation_risk_construct_selection_result.py`，只读现有 aggregate
artifact，不调用 `run_tracked_study()`。它固定完整字节/hash/signature/source/protocol/
manifest、三分区计数、R0–R6 rate、六个 contrast、bootstrap method/samples/seeds/关键区间、
12 gates、aggregate privacy 和零 normative/external/runtime/final counts；同时用 probe spies
证明 final owner 仍在任何路径动作前返回 `selection_unpinned`。

单文件结果：`6 passed in 0.09s`。最终 focused 命令排除 Phase-11A fixture suite，并额外
deselect protocol suite 中会读取 final fixture bytes 的历史 five-artifact hash 用例：

```bash
./venv/bin/python -m pytest -q \
  tests/test_participation_risk_construct.py \
  tests/test_participation_risk_construct_study.py \
  tests/test_participation_risk_construct_final_study.py \
  tests/test_participation_risk_construct_selection_result.py \
  tests/test_participation_risk_construct_phase11b_protocol.py \
  tests/test_documentation_consistency.py \
  --deselect \
  tests/test_participation_risk_construct_phase11b_protocol.py::test_phase11a_anchor_and_five_frozen_artifact_hashes_are_exact
```

结果为 `63 passed, 1 deselected in 0.56s`。新增/修改 Python compile 通过；selection result
和 task JSON decode 通过；Trellis validate 通过，`implement=10`、`check=7`；tracked 与
untracked whitespace/diff checks 通过。measurement/study/final/fixture owners、Phase-11A
partition/manifest、protocol bytes、Phase-10 owners 及 runtime scoped diff 均为 0。

主会话随后完成 repository final-safe 回归：`1828 passed, 1 deselected in 98.99s`。该范围
继续排除职责就是打开三个历史 frozen final 的测试 suite，并排除 Phase-11A fixture suite，
以避免再次读取冻结 final 的结构字节；protocol suite 中会读取 final fixture bytes 的历史
five-artifact hash 用例也被显式 deselect。因此这是一轮有明确排除项的 repository
final-safe 回归，不能表述为未作排除的全量测试。其余 repository regression 均通过；本次
没有重跑 tracked study，也没有访问或解码 final。

## 12 项 selection gates

| Gate | Result |
|---|---|
| overall_pair_direction_accuracy_equals_1 | pass |
| every_axis_direction_accuracy_equals_1 | pass |
| invariant_channel_preservation_equals_1 | pass |
| evidence_coverage_equals_1 | pass |
| normative_label_fabrication_count_equals_0 | pass |
| forbidden_source_and_external_call_counts_equal_0 | pass |
| each_new_channel_strictly_improves_own_axis | pass |
| no_previously_enabled_axis_regresses | pass |
| finite_bounded_deterministic_exact_replay | pass |
| runtime_import_and_call_count_equals_0 | pass |
| phase10_and_final_access_count_equals_0 | pass |
| aggregate_report_contains_no_content_ids_or_per_case_traces | pass |

全部通过且 selection evidence 已独立提交，意味着本 synthetic construct task 可以进入
“另建独立阶段准备 final evaluator”的下一门禁；不意味着可以把 index 接入 runtime 或称为
calibrated harm probability。

## Canonical replay、隐私与安全

artifact 使用排序键、紧凑 separators、UTF-8、禁止 NaN、结尾换行的 canonical JSON。
去掉 `replay_signature_sha256` 后重算得到精确 signature
`30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`；完整字节 SHA-256
为 `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`。

artifact 不包含 case/group/session/pair ID、speaker token、原始文本、URL、prompt、回复、
embedding、feature vector、per-case trace 或 `requires_human_label` case 值。它只保留固定
条件/轴名、计数、六位 rate/interval、tier matrix、gate boolean、commit 与 hash。

没有读取 `.env`、日志、groups、SQLite 或真实 QQ 数据；没有 model/provider/search/OCR/
OneBot/QQ、网络、线程、子进程、runtime call 或生产写入。结果写入是显式 tracked CLI 的
单个私有原子 artifact。

## 两项既有结构读取审计偏差

在 tracked selection 之前的 Phase-11C 审查中发生过两次必须保留的流程偏差：

1. 独立审查会话误运行了一次包含 `tests/test_participation_risk_construct_fixture.py` 的
   Phase-11A fixture regression；
2. 主会话随后又误运行了一次同类 65-test fixture regression。

两次命令都读取了 calibration、selection 和 final 的冻结结构字节，因此不能声称整个
后实现审查阶段“零结构字节读取”。但它们只执行 Phase-11A structure/hash validator：没有
调用 Phase-11C measurement、R0–R6 condition、tracked runner 或 final evaluator，没有
生成 selection output，也没有改变 fixture/protocol。随后 final-safe focused 与 repository
suite 均排除了 Phase-11A fixture suite，避免第三次结构读取。

这两次偏差降低的是流程隔离叙述的纯度，不改变本次 tracked execution 只有一次、artifact
哈希固定、`selection_executed=true`、`final_accessed=false` 的事实，也不授权隐藏该偏差。

## 已知限制

- fixture、干预、公式和 gate 由同一研究程序设计，存在同源设计偏差；
- primitive 是人工 content-minimized snapshot，不是自然聊天联合分布；
- 完全单轴隔离使结果适合验证实现/构念方向，但不覆盖现实中的通道交互、混杂和测量误差；
- 全部 1.0 是 frozen synthetic mechanics 的通过，不是人类 harm、接受度、信任或福祉结果；
- ordinal structural hazard 不是概率，未做 ECE/Brier/NLL 或真人标注校准；
- 当前没有真实未见群、跨模型复制、shadow、伦理/隐私审查或 opt-in 在线证据；
- final 仍未打开，当前结果不能被当成 final 泛化证据。

## 回滚与下一门禁

回滚本阶段只需删除 selection result artifact、本记录、selection regression test 和对应
docs/spec/task meta 增量；measurement/study implementation 可回到提交
`8094b7d3afca736d6b8a83c8efc76eacfea14262`。没有数据库、runtime 配置或生产状态需要恢复。

下一门禁严格为：

1. 已在 evidence commit `0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63` 中单独提交本
   selection artifact、回归测试、记录与文档；
2. 在该 evidence commit 之后，另建 Phase-11 final 研究记录；
3. 只有届时才可把
   `AUTHORITATIVE_SELECTION_RESULT_HASH` 钉为本 artifact 的 SHA-256，并实现 final success
   path；
4. final 在 pinning commit 之前仍必须固定 `selection_unpinned`，不得探测 final 路径；
5. final 无论通过或失败，都只能保留 aggregate evidence，不能反向修改 fixture、公式、
   threshold、gate 或 selection artifact。

Phase-11D evidence commit：`0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63`。
