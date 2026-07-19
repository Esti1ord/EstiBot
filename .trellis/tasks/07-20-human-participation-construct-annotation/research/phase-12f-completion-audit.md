# Phase-12 独立标注协议与离线工具完成审计

## 结论

Phase-12 task 的协议冻结、离线 schema/metrics、aggregate study、invented perturbation rehearsal、
只读回归和文档要求均已完成。该结论不包含任何真人标注或真实群证据。

关键提交：

- Phase-12A protocol freeze：`04368229c2bc9b8aa4cc718b890bc4eec3659f37`；
- Phase-12B tooling implementation：`1d0d023ddd52b9b5b4c35b8210f10ac0e3d3fe4e`；
- Phase-12C rehearsal protocol：`89a0f9364c80d094c82c55cfa1e9f49ceb6c5bcb`；
- Phase-12D rehearsal implementation：`413660c02c5f9a58a60567c755fe8c50ef31b4f5`；
- tracked rehearsal source：`f96967e75ee9f294b9472835f0f9919cb29ced5b`；
- Phase-12E evidence：`9198d0ccec80c09e08db8361fbe10dc368ad80b2`；
- evidence anchor：`0904ddf`。

## PRD 逐项证据

| 要求 | 证据 | 状态 |
|---|---|---|
| annotation ontology、construct boundary、blinding 在实现前冻结 | Phase-12A protocol/PRD commit | 完成 |
| external observable judgment 与 participant self-report 分离 | immutable contracts；self-report 仅 not_collected | 完成 |
| typed missing 不映射 midpoint | core metrics/tests；M3 12/72 missing、distribution 60 | 完成 |
| immutable schemas、validators、agreement metrics | Phase-12B modules/tests | 完成 |
| observed agreement、ordinal alpha、QWK、missingness/disagreement | known-math tests与canonical aggregate | 完成 |
| group/session bootstrap、unit+all-ratings atomic | 500 draws、固定 seeds、rehearsal result | 完成 |
| aggregate-only canonical/self-check/private output | re-sign adversarial tests、0600 artifacts | 完成 |
| default/execute CLI 未授权前 pre-probe 拒绝真人 study | `human_study_not_authorized` tests | 完成 |
| invented perturbation/ablation 同时验证 gates | M0～M4、8/8 cross gates | 完成 |
| no real data/secret/runtime/external call | task meta、tests、scoped diff、zero-call fields | 完成 |
| standalone records与project/spec docs | Phase-12A～12F、README/codegraph/paper/spec | 完成 |
| future human pilot保持 disabled | human evidence/study/pilot authorization均false | 完成 |

## Rehearsal 结果

Artifact：

- SHA-256：`1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`；
- signature：`456a3298a070396bf1a77662722f6f032b244c18df425f20c99ce3339d750e83`；
- mode/size：`0600 / 22363 bytes`；
- tracked execution count：1；
- human evidence：false。

| Condition | Observed agreement | Alpha | QWK mean | 主要 gate |
|---|---:|---:|---:|---|
| M0 clean | 1.000000 | 1.000000 | 1.000000 | pass |
| M1 adjacent | 0.333333 | 0.770900 | 0.736264 | pass |
| M2 extreme | 0.472222 | -0.314889 | -0.328520 | alpha fail |
| M3 missing | 1.000000 | 1.000000 | 1.000000 | missingness fail |
| M4 exclusion | 1.000000 | 1.000000 | 1.000000 | completion + min-rater fail |

M2 的 observed agreement 高于 M1 不表示更好：M2 保留 3→3，且前两位 rater 始终一致；
距离敏感的 alpha/QWK 才捕获极端反向分歧。

## 测试证据

- Phase-12B focused：19 passed；
- Phase-12C/D focused：27 passed；
- Phase-12E focused：32 passed；
- Phase-12E repository：1950 passed；
- result + documentation：11 passed；
- compile、JSON、Trellis、diff/scoped audits：通过。

## 仍未完成的总体目标

Phase-12 只能归档为“真人研究前置工具完成”。仍缺失：

1. 明确的伦理/隐私审查与责任人；
2. 群级及所有可见参与者 consent 模型；
3. withdrawal、deletion、complaint、incident-stop 实施；
4. 受控 stimulus store、访问日志、保留期和删除证明；
5. recruitment、qualification、compensation、annotator wellbeing；
6. 真实 opt-in ontology pilot 与失败停止规则；
7. group-isolated selection/untouched evaluation；
8. structural index 与真人 judgment 的外部构念效度；
9. 跨模型/时间/群复制、shadow 和 online study。

因此 Phase-12 task 可归档，但 thread goal 继续 active。下一阶段必须先做伦理/opt-in 治理与
受控数据生命周期的离线协议/演练；没有明确授权前，真人 study CLI 继续 fail closed。
