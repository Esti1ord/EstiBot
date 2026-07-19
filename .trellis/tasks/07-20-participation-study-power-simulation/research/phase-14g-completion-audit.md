# Phase-14 完整群功效仿真与规划证据完成审计

## 结论

Phase-14 task 的协议冻结、离线仿真、完整群 bootstrap、P0～P6 敏感性条件、source-bound wrapper、
唯一 tracked execution、只读 result regression、项目文档、运行时独立性修复和全仓验证均已完成。

该完成范围仅为 invented sample-size planning mechanics。它没有提供 pilot 参数、最终样本量、真人
证据、伦理授权或 runtime 部署。

提交链：

- Phase-14A protocol：`91be4be6bc00ce021831cd45d5912a21806187b8`；
- Phase-14B implementation：`e197963b9e471cc70779c1d6f89eafb831b53868`；
- Phase-14C tracked protocol：`72342149534308d9e276f1de117a68f73512afce`；
- Phase-14D wrapper implementation：`9d4ce6299d0dd79910085f94addebf44da86025f`；
- tracked source：`6d6585205359c4e0a64ae86e8e991fab4ef945ec`；
- retained evidence：`2dcbe28a63a1618e346f44559ab7835eaef1d252`。

## PRD 完成审计

| 要求 | 证据 | 状态 |
|---|---|---|
| protocol 在实现前冻结 | Phase-14A commit 先于所有代码 | 完成 |
| 完整群而非消息级功效仿真 | group aggregate + whole-group bootstrap tests | 完成 |
| P0～P6 和 group grid 精确冻结 | contracts、gates、artifact、regression | 完成 |
| paired baseline/challenger | paired-flip math、P6 identity tests | 完成 |
| precision/recall/safety/anti-silence 联合门禁 | core evaluator 与 P4/P5/P6 zero results | 完成 |
| typed missing | P5 precision/precision-delta undefined、counts pinned | 完成 |
| deterministic SHA-256 seeds/canonical replay | core tests、nested/outer signatures | 完成 |
| aggregate-only/private output | privacy walker、0600/single-link artifact | 完成 |
| source-bound one-shot wrapper | HEAD/anchors/blob-cleanliness/fixed output | 完成 |
| no override in tracked path | core CLI locked、wrapper no parameters | 完成 |
| one retained full execution | source `6d658520…`、artifact/hash/result record | 完成 |
| negative result preserved | all recommendations `not_reached` retained | 完成 |
| no real pilot/human/runtime | outer/nested false/zero fields | 完成 |
| runtime independence | subprocess removed、pure Git objects、2067 tests | 完成 |
| standalone phase records | Phase-14A～14G | 完成 |

## Retained evidence

- outer SHA-256：
  `1c84b52aa2c2080a526f50654b2115d9f7dfcdb6f2711e7600cf5a546af7727e`；
- outer signature：
  `acd4ed726ae5c467c40b2ee0697f6fbd79ead618822ab83bdc66b587fe5297b4`；
- nested SHA-256：
  `cf8eef629ec791fe5836832369300f511a5157c82d530790fab6a2b5e81937c8`；
- nested signature：
  `36e2c59f6b1f2ec64a496d9df9b3630d15af057edf0a5de386c6778071e79b79`；
- mode/size/link：`0600 / 73584 / 1`；
- gates：`12/12`；
- P0 power at 20 groups：`.5725`；
- P3 power at 20 groups：`.6850`；
- P4/P5/P6 power：all `0`；
- P0～P6 recommendations：all `not_reached`；
- real pilot/human study/runtime：false；
- external/network/model/search/QQ：zero。

## 关键研究结论

1. 在冻结 P0 invented assumptions 下，即使 20 个完整群也只有 `.5725` joint advancement power，
   不支持宣称 20 群足够；
2. 低于 meaningful/safety scale 的 P1 随群数增加更稳定地被拒绝；
3. P2 的低且非单调曲线不能简化为纯 ICC penalty；
4. P3 的较高 power 来自 lower prevalence 改变 precision effect scale，不是稀少机会更容易研究；
5. P4/P5/P6 证明 recall erosion、always-silent 和 identity-null 不会自动推进；
6. Primary precision endpoint 对 base rate 敏感，真实 pilot 后必须重新定义/确认 estimand 并重做
   预注册功效仿真。

## 测试与审计

- core focused：24 passed；
- wrapper focused：18 passed；
- result regression：7 passed；
- combined Phase-14：49 passed；
- runtime-independence targeted repair suite：52 passed；
- initial repository after artifact：2066 passed、1 failed；
- repaired repository：2067 passed in 106.63s；
- compile、JSON、Trellis、diff：通过；
- artifact SHA 在修复和回归后未改变；
- canonical/tracked runner 没有第二次执行。

## 总体研究仍未完成

Phase-14 task 可以归档，但 thread goal 必须保持 active。仍缺失：

1. responsible investigator/data controller 与 jurisdiction-specific ethics/legal authority；
2. 批准的 consent/withdrawal/complaint/wellbeing 材料；
3. 真实 all-visible opt-in 和 controlled storage/deletion capability；
4. 经用户明确授权的真实 ontology pilot；
5. pilot-derived prevalence、baseline rates、group/session ICC、missingness 和 exclusion；
6. 基于 pilot 参数的新版本功效仿真和正式 sample-size preregistration；
7. 真实 complete-group train/calibration/untouched evaluation；
8. calibrated participation controller、跨模型/跨群/跨时间复制；
9. shadow 和受控 online study；
10. 真人接受度、信任、打扰或福祉证据。

没有外部 authority 和真实 pilot 参数前，不能通过扩大 invented grid 或修改 retained P0～P6 来制造
下一阶段结论。
