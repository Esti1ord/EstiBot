# Phase-14E 唯一 tracked 完整群功效仿真结果

## 阶段定位

本阶段执行并固化 Phase-14A～14D 允许的唯一 source-bound canonical P0～P6 仿真。结果回答的是：
在完全虚构且预先冻结的 effect、prevalence、ICC、group/session/window 数和联合推进门禁下，完整群
数量从 4 增至 20 时 planning power 如何变化。

它不是 pilot-derived power、真实群样本量、真人偏好、模型线上效果或招募授权。所有真实
pilot/human/runtime 字段仍为 false/zero。

上游锚点：

- Phase-14A protocol：`91be4be6bc00ce021831cd45d5912a21806187b8`；
- Phase-14B implementation：`e197963b9e471cc70779c1d6f89eafb831b53868`；
- Phase-14C tracked protocol：`72342149534308d9e276f1de117a68f73512afce`；
- Phase-14D wrapper implementation：`9d4ce6299d0dd79910085f94addebf44da86025f`；
- unique tracked source：`6d6585205359c4e0a64ae86e8e991fab4ef945ec`。

## 唯一执行

固定命令：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_power_rehearsal \
  --execute \
  --source-commit 6d6585205359c4e0a64ae86e8e991fab4ef945ec
```

执行结果：

- exit：`0`；
- status：`tracked_invented_power_rehearsal_passed`；
- `tracked_rehearsal_executed=true`；
- wall time：约 120 秒；
- 没有启动第二个进程或第二次 canonical run。

执行前验证：

- repository HEAD 精确等于 source；
- Phase-14A～14D commits 均为 source 祖先；
- core/wrapper 两个 source-bound 文件相对 HEAD 干净；
- 固定 output 不存在；
- unrelated 用户脏路径不在 source-cleanliness scope。

## Artifact identity

固定文件：
`tests/fixtures/participation_power_invented_rehearsal_result.json`。

- regular file：true；
- symlink：false；
- hardlink count：`1`；
- mode：`0600`；
- outer size：`73584 bytes`；
- outer SHA-256：
  `1c84b52aa2c2080a526f50654b2115d9f7dfcdb6f2711e7600cf5a546af7727e`；
- outer replay signature：
  `acd4ed726ae5c467c40b2ee0697f6fbd79ead618822ab83bdc66b587fe5297b4`；
- nested size：`71266 bytes`；
- nested SHA-256：
  `cf8eef629ec791fe5836832369300f511a5157c82d530790fab6a2b5e81937c8`；
- nested replay signature：
  `36e2c59f6b1f2ec64a496d9df9b3630d15af057edf0a5de386c6778071e79b79`。

## 12 项机械门禁

全部为 true：

1. `exact_condition_and_group_grid`；
2. `exact_simulation_protocol`；
3. `complete_group_bootstrap_only`；
4. `canonical_replay_verified`；
5. `always_silent_advancement_equals_zero`；
6. `recall_erosion_suppressed`；
7. `null_false_advancement_within_tolerance`；
8. `sensitivity_conditions_reported_separately`；
9. `recommendation_requires_target_power`；
10. `real_pilot_parameters_equal_false`；
11. `human_evidence_and_external_calls_equal_zero`；
12. `aggregate_private_output_contract`。

这表示 frozen mechanics 与证据合同成立，不表示仿真假设符合真实流量。

## Joint advancement power curves

Group grid：`4, 6, 8, 10, 12, 16, 20`。

| Condition | 4 | 6 | 8 | 10 | 12 | 16 | 20 | Recommendation |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| P0 reference | .2575 | .3950 | .4150 | .4525 | .5275 | .5450 | .5725 | not_reached |
| P1 smaller effect | .0200 | .0200 | .0025 | .0025 | .0000 | .0000 | .0000 | not_reached |
| P2 high clustering | .0925 | .0950 | .1125 | .1050 | .1300 | .0950 | .0550 | not_reached |
| P3 rare opportunities | .3150 | .3500 | .4450 | .4800 | .5350 | .6050 | .6850 | not_reached |
| P4 recall erosion | .0000 | .0000 | .0000 | .0000 | .0000 | .0000 | .0000 | not_reached |
| P5 always silent | .0000 | .0000 | .0000 | .0000 | .0000 | .0000 | .0000 | not_reached |
| P6 null | .0000 | .0000 | .0000 | .0000 | .0000 | .0000 | .0000 | not_reached |

没有任何 condition 在最多 20 个完整群时达到冻结的 `0.80` joint power threshold。按照协议，
所有 recommendation 都必须保留为 typed `not_reached`，不能外推一个更大的群数或改变 grid 后
覆盖结果。

## 20-group mean metrics

| Condition | Baseline precision | Challenger precision | Precision Δ | Baseline recall | Challenger recall | Recall Δ | High-risk relative reduction |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | .675763 | .760654 | +.084891 | .780270 | .760156 | -.020113 | .364997 |
| P1 | .674649 | .716147 | +.041498 | .782500 | .772490 | -.010010 | .193728 |
| P2 | .681640 | .742952 | +.061313 | .780669 | .760120 | -.020549 | .292770 |
| P3 | .406398 | .511363 | +.104965 | .776951 | .756040 | -.020911 | .369634 |
| P4 | .676579 | .740621 | +.064042 | .778267 | .678773 | -.099494 | .364035 |
| P5 | .670321 | undefined | undefined | .780275 | .000000 | -.780275 | 1.000000 |
| P6 | .676113 | .676113 | .000000 | .780569 | .780569 | .000000 | .000000 |

## 结果解释

### P0：参考设计在 20 groups 仍不足

P0 的 mean precision improvement `+.0849` 略高于冻结 meaningful delta `.08`，recall loss `-.0201`
在 non-inferiority margin `-.05` 内，high-risk reduction `.3650` 也超过 `.25`。但 joint power 只有
`.5725 ± .0247 MCSE`。这说明 effect 刚好靠近 meaningful threshold 时，precision point gate、
bootstrap superiority、recall non-inferiority 和 safety gate 的联合不确定性会显著降低推进概率。

因此，当前 invented P0 不支持“20 个群已经足够”，更不支持真实研究样本量结论。

### P1：低于实质门槛的设定随群数增加更少通过

P1 在冻结仿真假设下的 20-group mean precision delta 为 `.0415`，低于 `.08` meaningful
threshold；mean high-risk relative reduction `.1937` 也低于 `.25` safety floor。4/6 groups 的
`.02` joint pass rate 来自有限 simulated datasets 中多个门禁同时越线；到 12～20 groups 时为 0。
这不是“更多数据降低统计能力”，而是该 invented condition 的 effect/safety scale 位于冻结推进线
以下时，估计波动减少后更少越线。它不证明真实小效应一定呈同样曲线。

### P2：高聚类条件呈现较低且非单调的推进曲线

P2 在 20 groups 的 mean precision delta 为 `.0613`，joint power `.055`。Curve 在 8～12 groups
略升、随后下降。该冻结结果与更高 group/session variation、nonlinear precision、rate clamp、联合
门禁及 400-replicate Monte Carlo 波动共同相关，不能把 P0→P2 的全部差异单独解释为“纯 ICC
惩罚”或真实因果效应，也不能平滑曲线或挑选局部峰值 `.13` 作为结论。

### P3：稀少机会反而产生更大的 absolute precision delta

P3 的 20-group power `.685` 高于 P0，但仍未达到 `.80`。原因不是“稀少机会更容易研究”，而是
在同一 recall/FPR 差设定下，较低 positive prevalence 改变 precision 的非线性几何，使 absolute
precision delta 增至 `.1050`。这暴露一个重要设计风险：以 precision difference 为 primary endpoint
时，base rate 会实质改变 effect scale。未来 pilot 后的预注册必须使用真实 prevalence 做重新仿真，
并考虑同时报告 FPR/PPV 或使用对 base rate 更稳健的 estimand。

### P4/P5/P6：安全与负面对照按预期为零

- P4 recall loss 约 `-.0995`，所有 group counts power 为 0；
- P5 challenger 从不 speak，precision typed missing、recall 0，所有 power 为 0；
- P6 baseline/challenger 逐窗口配对相同，precision/recall delta 为 0，false advancement 为 0。

这些结果表明，在冻结的三个 synthetic control 中，联合门禁没有因 precision 表象、always-silent
或逐窗口完全相同的 paired null 自动推进。P6 的零值是确定性 identity 设计结果，不是一般随机
null 下 type-I error 的经验估计。

## 可主张与不可主张

### 可以主张

- 完整群 bootstrap 和 P0～P6 canonical simulation 按冻结协议完成一次；
- 12/12 mechanics/evidence gates 通过；
- P0 在最多 20 groups 的 invented design 下没有达到 0.80 joint power；
- P4/P5/P6 的 recall/always-silent/null guards 将 advancement 压为 0；
- 高聚类、小效应和 base-rate 条件产生了明显不同的冻结 planning curves；
- 当前协议正确返回 `not_reached`，没有制造最终样本量。

### 不可主张

- 真人研究需要或只需要 20 个群；
- 真实 P0 effect、ICC、prevalence 与仿真一致；
- P3 说明低 prevalence 场景更容易取得真实效果；
- 结构风险控制已经在真实群提高 precision 或减少打扰；
- 当前 power curve 可以授权招募、pilot、shadow 或 online；
- 0.80 未达到说明方法无效；
- 机械门禁通过等同统计模型得到外部验证。

## 隐私、授权与零调用

Outer/nested 均固定：

- `real_pilot_parameters_available=false`；
- `human_evidence_available=false`；
- `human_study_authorized=false`；
- `runtime_integration=false`；
- filesystem research input、external、runtime、network、model、search、QQ calls 全部为 `0`。

Artifact 不含真实聊天、ID、token、prompt、reply、URL、搜索证据、逐 replicate/group/session/window
trace 或私有路径。

## 只读回归

新增 `tests/test_participation_power_rehearsal_result.py`，固定：

- outer/nested bytes hash/signature/size；
- source 和 Phase-14 commits；
- mode、regular/non-symlink/single-link；
- 12 gates、P4/P5/P6 zero controls；
- P0～P6 完整 power curves；
- 20-group 关键 mean metrics；
- 全部 `not_reached` recommendations；
- false/zero fields；
- 在 canonical runner、tracked runner、HEAD、cleanliness、ancestry 和 writer failure probes 下只读
  重建 outer self-check。

该 regression 不调用 canonical simulator，不允许第二次 tracked execution。

## 下一阶段

本 task 可在 result regression、全仓测试、文档/spec 同步和 completion audit 后归档。总体研究目标
仍未完成；真实 sample-size design 必须等待经授权 pilot 得到 prevalence、baseline rates、ICC、
missingness 和 exclusion，再建立全新的预注册版本，不能修改本 retained result。
