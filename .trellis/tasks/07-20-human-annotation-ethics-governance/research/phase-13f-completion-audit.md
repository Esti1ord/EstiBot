# Phase-13 伦理治理离线 mechanics 完成审计

## 结论

Phase-13 task 的治理协议、content-free state machine、G0–G9 scenario rehearsal、tracked wrapper、
只读 result regression、文档和测试要求均已完成。该完成范围仅为离线工程 mechanics；没有
伦理批准、真实 consent、物理 deletion 或 human study 授权。

提交链：

- Phase-13A protocol：`51b09a835b875f787c1a7aef119bb60c5ef5f571`；
- Phase-13B implementation：`d1bc7dbf43838e5ed618919d2d7206f7328a5d56`；
- Phase-13C tracked protocol：`45d33386c3f6954df500cdceca445aa585ea1163`；
- Phase-13D wrapper implementation：`43fbd5c761285386d7ab3088a7a2a28dc693b0c5`；
- tracked source：`13e59bd84b264fb0a95e6121199181a76a2ec2f4`；
- Phase-13E evidence：`c731ff727f21740298e8a1560c0f18a707757cf6`；
- evidence anchor：`4dcdbc4`。

## PRD 完成审计

| 要求 | 证据 | 状态 |
|---|---|---|
| conservative all-visible opt-in protocol 在实现前冻结 | Phase-13A protocol commit | 完成 |
| participant/group append-only events 与 projection | governance core + hostile projection tests | 完成 |
| purpose/version/validity/re-consent history | core/tests，re-consent不取消历史 jobs | 完成 |
| exact all-visible eligibility 与 fixed blockers | G0/G1/G3/G9、eligibility evidence binding | 完成 |
| lifecycle、quarantine、suspension、invalid transitions | core/tests/G2/G3/G6 | 完成 |
| withdrawal cascade 与 deletion jobs/proofs | G2/G7、exact scope-count proof | 完成 |
| complaint/incident stop | G4/G5、severity/repeated-low规则 | 完成 |
| role separation | G8 与 authorization matrix | 完成 |
| retention policy binding | G6、policy/version/duration tests | 完成 |
| aggregate canonical/self-check/private output | adversarial re-sign、0600 artifact | 完成 |
| default human-study CLI unauthorized | pre-probe tests | 完成 |
| invented tracked rehearsal | 10/10 scenarios、12/12 gates | 完成 |
| no real consent/chat/storage/runtime | false/zero fields与scoped audits | 完成 |

## Tracked evidence

- artifact SHA-256：`9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`；
- outer signature：`572bc7ea754a6dfe9b90f7dc25e479bc2e80cba8fabd5af6b4843d4d55d108ab`；
- nested SHA-256：`9c992b817a72124dd3532f2f70026e24a1a2899a0fc6a9d080656163ca27d66f`；
- nested signature：`c583f584be06aa2a1092d94b87f52931304796c7e81d971376cc870897845c97`；
- mode/size：`0600 / 3085 bytes`；
- tracked execution count：1；
- scenarios：10/10；
- gates：12/12；
- real consent/human study/pilot/physical deletion：false；
- filesystem input/external/network/runtime/model/search/QQ calls：0。

G0～G9 是定向治理场景演练，不是共享基线上的单变量因果消融。G3/G4/G6 同时包含必要状态
和处置验证，因此不能报告可归因效应量。

## 测试证据

- Phase-13B focused：45 passed；
- Phase-13D focused：62 passed；
- Phase-13E focused：68 passed；
- cross-phase：107 passed；
- repository：2018 passed；
- result+documentation：12 passed；
- compile、shell、JSON/JSONL、Trellis、diff/scoped：通过。

## 外部完成条件

总体研究仍不能停止。下列事项无法由 repository mechanics 自行完成：

1. 明确 responsible investigator/data controller；
2. jurisdiction-specific ethics/legal review；
3. 批准的 consent/withdrawal/complaint materials 与可访问性/本地化；
4. 所有可见参与者的真实 opt-in；
5. controlled store、KMS、least privilege、access log、backup deletion；
6. 真实 deletion executor 和独立 proof/audit；
7. recruitment、compensation、annotator wellbeing 和 incident staffing；
8. 用户明确授权的小规模 ontology pilot；
9. 真实 complete-group split、untouched evaluation、cross-model、shadow 和 online study。

因此 Phase-13 task 可归档，但 thread goal 保持 active。下一次继续必须从外部 authority/用户
授权现状审计开始；在其出现前，所有 human-study success path 继续 fail closed。
