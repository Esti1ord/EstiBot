# Phase-13A 伦理、opt-in 与受控数据生命周期协议

## 定位

本阶段冻结未来真人 annotation pilot 的治理前提。它只处理 content-free consent、eligibility、
withdrawal、complaint、incident-stop、retention 和 deletion 状态，不读取或保存聊天内容。

上游：Phase-12 completion audit 位于
`.trellis/tasks/archive/2026-07/07-20-human-participation-construct-annotation/research/phase-12f-completion-audit.md`。

Phase-12 证明了 annotation math 对 invented disagreement/missing/exclusion 的敏感性，但没有
提供任何参与者授权。Phase-13 不得把工具准备就绪解释为伦理批准。

## 冻结原则

1. admin approval 不代替所有可见参与者 consent；
2. 普通使用、沉默、群成员身份和历史同意都不能推断本研究 consent；
3. consent purpose/version/time 必须匹配；
4. eligibility 无法证明即 blocked；
5. withdrawal 立即阻断未来使用并触发 quarantine/deletion；
6. unexpected participant 和 sensitive prescreen failure 均 fail closed；
7. event stream append-only，重新 consent 不改写历史；
8. role separation，任何单一 actor 不能完成 consent→release→deletion verification 全链；
9. aggregate artifact 不含 identity、content、path 或 per-unit trace；
10. 当前 `human_study_authorized=false` 是硬边界。

## 初始 all-visible policy

Candidate window 在 capture 前必须列出完整 visible participant token set。Group active approval
和集合中每个 participant active consent 同时成立才可进入 `eligible_for_capture`。

Age unknown、declined、withdrawn、expired、revoked、unknown token、policy mismatch、active complaint、
study suspension、sensitive prescreen non-clear 任一存在均阻断。

## Withdrawal cascade

Withdrawal event 的机械后果：

- participant active consent false；
- future windows blocked；
- linked captured/deidentified/released/annotated units quarantined；
- deletion jobs生成；
- pending annotation assignments撤销；
- affected group保持suspended直到jobs verified或独立resolution。

此工具不执行存储删除，只验证删除计划、proof和角色分离。

## Incident and complaint

高严重度 complaint、identity leak、access violation、unexpected participant、sensitive content、
overdue/failed deletion和policy mismatch均能触发stop。机械实现必须输出固定reason codes，不回显
complaint text、actor identity或storage path。

## Phase-13B 边界

下一阶段实现 immutable event/state contracts、eligibility、role matrix、withdrawal/deletion和
aggregate audits。只使用 invented in-memory scenarios，不创建 real consent/participant artifact；
CLI 即使 `--execute` 也在输入探测前拒绝。

Phase-13A protocol freeze commit：
`51b09a835b875f787c1a7aef119bb60c5ef5f571`。
