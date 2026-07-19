# Phase-14A 群聊参与研究的聚类功效仿真协议冻结

## 阶段定位

本阶段冻结真人 ontology pilot 之前可安全完成的统计规划：用完全虚构的参数，模拟完整群与嵌套
session 相关性如何影响未来参与控制器的检验功效。它不读取真实聊天、pilot、consent、日志、
`.env` 或运行时状态，也不产生最终样本量授权。

上游边界：

- Phase-11 只有 synthetic structural-construct mechanics；
- Phase-12 只有 invented annotation-tooling mechanics；
- Phase-13 只有 content-free governance mechanics；
- 真实研究仍缺少外部伦理/法律 authority、all-visible opt-in、受控存储和明确 pilot 授权。

因此，本阶段输出只能被称为“规划敏感性证据”。任何推荐都必须标记为 invented assumption 下的
候选群数，不能写成真实研究已经确定的样本量。

## 研究问题

1. 当完整群数量从 4 增加到 20 时，预注册联合推进门禁的通过概率如何变化？
2. 较小效应、更高聚类和较低 speak opportunity prevalence 会造成多大功效损失？
3. precision 改善能否被 recall non-inferiority 和 always-silent guard 正确约束？
4. null 条件下的错误推进率是否保持在冻结容差内？
5. 仿真能否只输出 aggregate，并在不访问任何真人或运行时输入时精确重放？

## 冻结任务定义

每个 simulated window 具有：

- invented `should_speak`；
- 若 `should_speak=false`，invented `high_risk`；
- paired baseline/challenger speak decision；
- group 和 nested session 归属。

每个 replicate 的全部窗口先聚合为 group confusion counts。Bootstrap 只能重采完整 group，某群
的所有 session 与窗口必须一起进入或离开一个 draw。

## 冻结主指标和门禁

Primary endpoint：

```text
precision_delta = challenger_precision - baseline_precision
```

单个 simulated dataset 的联合推进条件为：

```text
precision_delta_point >= 0.08
and precision_delta_bootstrap_lower > 0
and recall_delta_bootstrap_lower >= -0.05
and challenger_recall >= 0.70
and high_risk_false_speak_relative_reduction >= 0.25
and baseline/challenger precision denominators are defined
```

Precision 是唯一 primary superiority endpoint。Recall 是 non-inferiority/anti-silence constraint，
high-risk false speak 是 safety gate。不得把联合门禁解释为多个共同主要终点。

## 冻结规模与随机协议

- groups：`[4, 6, 8, 10, 12, 16, 20]`；
- sessions/group：`4`；
- windows/session：`24`；
- simulation replicates：`400`；
- complete-group bootstrap draws/replicate：`300`；
- interval：two-sided percentile `0.025 / 0.975`；
- target joint advancement power：`0.80`；
- master simulation seed：`2026072001`；
- bootstrap seed namespace：`2026072002`；
- percentile：排序后位置 `(n - 1) * q` 的线性插值；
- Monte Carlo SE：`sqrt(p * (1 - p) / replicates)`。

所有派生 seed 必须由 canonical condition order、group count、replicate index 和固定 namespace
通过 SHA-256 生成，不能依赖 Python hash、进程顺序、系统时间或并行调度。

## 冻结层次生成方法

### Cluster rates

对基础均值 `m` 和 planning ICC `rho`：

```text
concentration = (1 / rho) - 1
alpha = m * concentration
beta = (1 - m) * concentration
cluster_rate ~ Beta(alpha, beta)
```

`rho=0` 时 cluster rate 等于输入均值。Session rate 以 group rate 为均值、session ICC 为
`rho` 再采一次 Beta。所有 rate 在进入 Beta 前限制到 `[1e-6, 1-1e-6]`，但输入合同仍要求
原始均值位于 `[0,1]`。

Group/session clustering 分别作用于：

- speak prevalence；
- baseline recall；
- baseline false-positive rate；
- silence window 的 high-risk prevalence。

### Paired challenger

Challenger 不独立重采预测，而从 baseline decision 做最小 paired flip：

- target rate 高于 baseline rate：只在 baseline negative 中按所需比例翻为 positive；
- target rate 低于 baseline rate：只在 baseline positive 中按所需比例翻为 negative；
- 相等时保持 decision 字节一致。

Target session rate 为 baseline session rate 加上 scenario 中 challenger mean 与 baseline mean 的
绝对差，再 clamp 到 `[0,1]`。该合同保留配对并让各 scenario 的方向可审计；它不是自然模型误差
的经验生成模型。

## 冻结 P0～P6 条件

公共值：high-risk share among silence `.35`，除非表中另述。

| ID | speak prevalence | baseline recall/FPR | challenger recall/FPR | group/session ICC | 解释 |
|---|---:|---:|---:|---:|---|
| P0 | .35 | .78/.20 | .76/.12 | .08/.04 | reference meaningful effect |
| P1 | .35 | .78/.20 | .77/.16 | .08/.04 | smaller effect |
| P2 | .35 | .78/.20 | .76/.12 | .20/.10 | high clustering |
| P3 | .15 | .78/.20 | .76/.12 | .08/.04 | rare opportunities |
| P4 | .35 | .78/.20 | .68/.12 | .08/.04 | recall erosion |
| P5 | .35 | .78/.20 | .00/.00 | .08/.04 | always silent |
| P6 | .35 | .78/.20 | .78/.20 | .08/.04 | null |

P0～P6 是规划敏感性条件，不是因果消融、模型输出、pilot 估计或真实流量比例。

## 冻结 aggregate 输出

每个 condition × group count 只输出：

- `replicate_count`；
- mean baseline/challenger precision、recall、high-risk false-speak rate；
- mean precision/recall delta 和 high-risk relative reduction；
- each gate pass count/rate；
- joint advancement count/power；
- Monte Carlo SE；
- undefined metric count；
- 完整群/session/window规划数量。

每个 condition 输出首个 joint power `>=0.80` 的 group count；没有则 typed `not_reached`。不得输出
per-replicate、per-group、per-session、per-window 或随机数轨迹。

## 冻结机械门禁

1. condition 顺序精确为 P0～P6；
2. group grid、replicate/bootstrap counts、seeds 精确匹配；
3. bootstrap unit 精确为 complete group；
4. canonical replay 精确一致；
5. P5 所有 group count 的 joint advancement power 为 0；
6. P4 最大 joint power 低于 P0 对应 group-count power；
7. P6 所有 group count 的 false advancement power 不高于 `0.10`；
8. P1/P2/P3 独立报告，不可事后选择更有利条件替代 P0；
9. 只有 power `>=0.80` 才能输出数值 recommendation；
10. `real_pilot_parameters_available=false`；
11. `human_evidence_available=false` 且 filesystem/external/runtime/network/model/search/QQ 为零；
12. artifact aggregate-only、canonical self-check、普通文件、非 symlink、mode `0600`。

P0 未达到 0.80 是合法负结果。不得在看到唯一 tracked 结果后修改 group grid、replicate、门禁、
condition 或 seed 来制造 recommendation。

## 实现边界

Phase-14B 只能实现 standard-library pure contracts、仿真、bootstrap、aggregate、canonical replay、
invented tests 和默认不执行的 CLI。不得读取真实输入、环境变量、数据库、日志、Phase-11/12/13
tracked evaluator 或 runtime owner。

Phase-14A protocol freeze commit：
`91be4be6bc00ce021831cd45d5912a21806187b8`。

该提交之后才允许开始仿真实现。
