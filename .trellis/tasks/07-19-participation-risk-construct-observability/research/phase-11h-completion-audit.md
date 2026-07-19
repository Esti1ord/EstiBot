# Phase-11 可观测参与风险构念完成审计

## 审计结论

Phase-11 task 的冻结、实现、selection、final 与证据固化要求均已由当前仓库状态证明完成。
该结论只适用于 offline synthetic counterfactual construct audit，不代表总体群聊人格研究、
真人规范伤害验证、真实群泛化或 runtime 部署完成。

Phase-11 最终证据链：

- benchmark freeze：`41347ce1813fd27b6d4fc31d978fa063090f5945`；
- measurement protocol：`50997b7a1d2e6193cde032b38be34f7afb6ab710`；
- measurement/study implementation：`8094b7d3afca736d6b8a83c8efc76eacfea14262`；
- selection evidence：`0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63`；
- final protocol：`acc7d8661c3a362c55ddc92ceff275a4e5213dde`；
- final evaluator implementation：`4e761de6345785ee16e2f9701d2e9eb28a5065bb`；
- final execution source：`9fae23b9bd55fb7f0f616bad3b014350602d0381`；
- final evidence：`0e04dd2bbca04ac662bb3658768849ad79aeed03`；
- final evidence anchor：`7c2a243`。

## PRD 完成条件逐项审计

| 要求 | 权威证据 | 判断 |
|---|---|---|
| Phase-11A artifacts 与结构测试在 measurement 前提交 | freeze commit `41347ce…`，manifest `b92e…71a0`，Phase-11A 记录 | 完成 |
| Phase-11B immutable evidence contracts 与 R0–R6 实现 | implementation commit `8094b7d…`，core/study tests | 完成 |
| focused/repository tests、compile、Trellis、diff checks | Phase-11F `1858 passed`；Phase-11G `1865 passed`；Trellis `14/11` | 完成，均为明确排除 final-opening suites 的 final-safe 范围 |
| tracked development/calibration/selection 只执行一次 | selection artifact hash `9eac…c2f`，status `selection_passed`，12/12 gates | 完成 |
| selection exact artifacts/hashes 无论结果均保留 | evidence commit `0bff6a1…` 与 anchor `5db3bac…` | 完成 |
| final 遵循 selection gate 与两提交协议 | selection evidence 先提交；final protocol/evaluator 后提交；source `9fae23b…` | 完成 |
| final 只执行一次并固化 pass/fail | `final_execution_count=1`，exit `0`，status `final_passed` | 完成 |
| final aggregate artifact 与 regression 保留 | result hash `5ee7…eb73`，signature `045c…07b9`，evidence commit `0e04dd2…` | 完成 |
| standalone records 与 project/spec docs 更新 | Phase-11A～11H、README、codegraph、两份论文材料、backend specs | 完成 |
| 无 runtime、真实数据、secret、Phase-10 final 边界变化 | scoped diff `0`，external/runtime/Phase-10 counts `0` | 完成 |

## 冻结数据与测量证据

Phase-11A 冻结：

- 864 cases；
- 432 matched pairs；
- 36 complete synthetic groups；
- 108 nested sessions；
- development/calibration/selection/final 四个完整群隔离分区；
- 六轴、12 个 exact axis × scenario interventions；
- 16 个互斥 owner primitive paths；
- normative labels 全部为 `null / requires_human_label`。

Final partition：288 cases、144 pairs、12 groups、36 sessions。R0–R6 的 overall、target 和
coverage 固定为：

```text
0.000000
0.166667
0.333333
0.500000
0.666667
0.833333
1.000000
```

对应 overall/target 分子为 `0,24,48,72,96,120,144`，分母 `144`；coverage 分子为
`0,288,576,864,1152,1440,1728`，分母 `1728`；invariant preservation 为 `720/720`。
R6 六轴均为 `24/24`。六个 own-axis delta 均为 `+1`，previous-axis regression 为 `0`。

12/12 final gates 全部通过。normative fabrication、forbidden source、external、runtime、
Phase-10 和 bypass final counts 均为 `0`；authorized final open 为 `1`。

## 可复现性与访问审计

- selection artifact SHA-256：
  `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`；
- final artifact SHA-256：
  `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`；
- final replay signature：
  `045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`；
- final artifact mode/size：`0600 / 26150 bytes`；
- final bootstrap：500 samples，seeds `20260807 / 20260808`；
- final-safe repository：`1865 passed, 1 deselected in 101.94s`。

Repository final-safe 明确排除了三个历史 final-opening test files、Phase-11A fixture suite，
并 deselect Phase-11B five-artifact hash test。它不是无排除全量测试。Final 结果生成后没有
再次运行 tracked evaluator；后续只读 aggregate artifact。

必须继续公开 Phase-11C 的两次审计偏差：后实现审查曾两次读取冻结结构 fixture bytes，
但未运行 measurement、tracked runner 或 final evaluator。该偏差不改变 final evaluator
只执行一次的事实，但禁止声称整个研究程序从未读取 final structure bytes。

## 阶段完成后仍缺失的总体证据

Phase-11 完成不满足总体研究停止条件。仍缺少：

1. 独立真人标注 ontology 与标注者一致性；
2. structural interruption judgment 与 broader normative harm 的外部构念效度；
3. 知情同意、去标识、内容最小化的真实群数据；
4. 完整群隔离的 development/calibration/untouched evaluation；
5. 自然联合分布中的通道交互、混杂和测量误差；
6. 跨模型、跨时间、跨群体复制；
7. 不改变发送行为的 shadow 研究；
8. 伦理、隐私、退出、投诉、停止开关和删除机制；
9. controlled opt-in online ablation；
10. runtime 接入、回滚演练和线上效果证据。

因此 Phase-11 task 可以归档，但 thread goal 必须保持 active。下一研究阶段应先冻结独立真人
构念标注协议和脱敏 annotation artifact contract，不得把当前 synthetic 轴直接当作 gold
human-harm label。
