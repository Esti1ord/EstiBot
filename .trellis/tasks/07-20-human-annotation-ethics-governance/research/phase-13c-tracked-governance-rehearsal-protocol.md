# Phase-13C tracked G0–G9 治理机械演练协议

## 阶段定位

本阶段只把已审查的 Phase-13B invented G0–G9 mechanics 置于 source-commit 绑定、固定输出、
一次执行和只读结果回归的证据链中。没有 filesystem input，不读取 consent/chat/stimulus，
不执行 human study。

上游：

- Phase-13A protocol：`51b09a835b875f787c1a7aef119bb60c5ef5f571`；
- Phase-13B implementation：`d1bc7dbf43838e5ed618919d2d7206f7328a5d56`；
- Phase-13B anchor：`8b772266aa15b3eb486acec348a44b523c672028`。

本协议先于 tracked wrapper 实现和执行提交。

## 固定场景

| 场景 | 机械条件 | 必须证明 |
|---|---|---|
| G0 | group+所有可见参与者 active consent | eligible |
| G1 | 一个可见参与者 declined | blocked，consent-declined reason |
| G2 | capture 后 withdrawal | withdrawn + quarantine + deletion due + group suspended |
| G3 | observed set 出现 unexpected participant | exact-set/unknown blocker + captured unit quarantine |
| G4 | sensitive prescreen fail | blocked + active incident stop |
| G5 | high severity complaint | active complaint stop |
| G6 | raw retention expiry | schedule deletion + lifecycle deletion due |
| G7 | independent auditor verified exact-count proof | job verified + deleted-verified state |
| G8 | consent actor 尝试 release | separation-of-duty 拒绝 |
| G9 | participant consent policy version mismatch | blocked |

场景顺序固定为 G0～G9，不能增加、删除或重新解释。每个场景 result 是 boolean mechanics，
不是 prevalence、effect size 或人类证据。

## 固定 nested evidence

Tracked owner 必须调用已提交 Phase-13B `run_in_memory_governance_rehearsal()`，取得 canonical
nested aggregate，并验证：

- schema/version/status/evidence kind；
- 10 scenarios 全部 true；
- 12 个 gate 全部 true；
- `real_consent_collected=false`；
- `human_study_authorized=false`；
- `human_study_executed=false`；
- `pilot_advancement_authorized=false`；
- filesystem/external/runtime/model/search/QQ counts 全部 0；
- nested canonical signature/hash 和 deep self-check。

禁止在 tracked wrapper 中复制一套不同的 G0–G9 实现或只相信 nested boolean 字段。

## 外层 result contract

输出包含：

- schema/version/status；
- source commit；
- Phase-13A/13B commit anchors；
- nested result bytes hash 与 replay signature；
- exact scenario/gate order；
- nested aggregate；
- tracked rehearsal executed=true；
- real consent/human authorization/study/pilot=false；
- zero filesystem input/external/runtime/model/search/QQ counts；
- aggregate privacy、exact replay；
- outer replay signature。

外层 `GovernanceTrackedRun` 必须重新调用 canonical owner 生成 expected nested evidence，并精确
比较完整 nested aggregate，拒绝同步重签的 scenario/gate/count 篡改。

## CLI 与输出

新增独立 owner，不改变 Phase-13B human-study-disabled CLI。

- import inert；
- 默认 CLI disabled；
- tracked 需要 `--execute --source-commit --output`；
- source commit == repository HEAD 在任何 output `Path/stat/open/exists/hash/decode` 前验证；
- 无 input 参数和 input reader；
- 固定 output：
  `tests/fixtures/human_annotation_governance_mechanical_rehearsal_result.json`；
- repository-root anchored relative path；
- 0600 symlink-safe atomic output；
- pass/fail/input error exit `0/1/2`；
- 输出已存在时只允许安全普通文件原子替换；
- 人类 study CLI 继续 `human_study_not_authorized`。

## 执行顺序

1. 本协议提交并回填 commit；
2. tracked owner/tests/implementation record 独立提交；
3. 独立 check，result artifact 必须不存在；
4. related scope clean 后从 HEAD 执行一次 tracked rehearsal；
5. artifact、只读 regression、独立 result record 单独提交；
6. 回填 evidence commit；
7. 禁止根据 tracked result 修改 G0–G9、gates、roles、transitions 或 policies 后重跑。

## 测试

- exact constants/path/commits；
- source mismatch/default CLI/output path pre-probe；
- in-memory outer compose；
- nested bytes/hash/signature/deep equality；
- scenario/gate order与全部 true；
- human/real/filesystem/call fields；
- outer canonical/re-sign forgery rejection；
- 0600/symlink/short-write；
- import不执行；
- Phase-11/12/13A/B tracked owners不变；
- implementation阶段result artifact absent。

## 解释边界

通过只表示离线治理 mechanics 对十个预注册场景按预期 fail closed，不提供法律意见、伦理
批准、真实 consent、删除执行证明或 human study 授权。

Phase-13C protocol freeze commit：
`45d33386c3f6954df500cdceca445aa585ea1163`。
