# Phase-13B 离线伦理治理状态机实现记录

## 阶段目标、假设与范围

本阶段把 Phase-13A 已冻结的 conservative all-visible opt-in 协议实现为纯离线、
content-free、fail-closed 的状态合同，并使用完全虚构的 G0～G9 内存场景验证机械性质。

核心假设是：在不读取聊天、不建立真人身份映射、不采集真实 consent、也不连接 runtime
的前提下，可以先证明以下治理不变量：

1. 群管理员批准不能替代每一位可见参与者的独立有效 consent；
2. consent purpose、policy version、logical validity 和完整 visible set 任一无法证明即阻断；
3. withdrawal、投诉、incident、retention 和 deletion failure 会沿冻结状态机传播，不能被
   重新 consent 或角色越权静默撤销；
4. 聚合审计可以证明机械门禁，但不能授权或冒充真人研究。

本阶段明确不包含：真实 consent、招募、真实群聊、刺激捕获、文件输入、数据库、受控
storage 实现、删除执行、annotation assignment、模型、搜索、QQ/OneBot、网络、runtime
接入、shadow、human pilot 或任何真人研究授权。

## 基线、变量与实验条件

### 上游基线

- Phase-13A 协议冻结提交：`51b09a835b875f787c1a7aef119bb60c5ef5f571`；
- Phase-12 aggregate rehearsal 保持原 SHA-256：
  `1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`；
- Phase-11 synthetic final aggregate 保持原 SHA-256：
  `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`。

### 固定治理变量

- opaque study/group/participant/record/window/unit/complaint/incident/deletion/actor/purpose token；
- `pv_<16 hex>` policy version；
- 严格递增且从 1 连续的 event sequence；
- integer logical tick，不记录真实时间；
- consent state、group approval state、age、context、source、sensitive prescreen；
- lifecycle state、deletion status/scope、complaint/incident severity；
- frozen role/action matrix 与 consent→release→deletion verification separation-of-duty；
- retention category 与显式 expiry disposition。

### G0～G9 虚构机械条件

| 条件 | 唯一变化 | 预期机械结果 |
|---|---|---|
| G0 | group approval 与所有可见成人 consent 均 active | typed eligible |
| G1 | 一名可见参与者 declined | capture blocked |
| G2 | captured unit 的参与者 withdrawal | quarantine、deletion due、group suspended |
| G3 | observed visible set 多出未声明参与者 | exact-set blocked |
| G4 | sensitive prescreen flagged | eligibility blocked 且 incident stop |
| G5 | active complaint 达 stop severity | study stop |
| G6 | raw retention expiry | schedule deletion |
| G7 | 独立 auditor 提交 count-only proof | raw deleted verified |
| G8 | 同 actor 尝试 consent 后 release | separation-of-duty 拒绝 |
| G9 | consent policy version mismatch | blocked |

这些条件只验证实现机械学，不表示真实 consent rate、投诉率、伤害率、用户偏好或现场可行性。

## 实现变更

### `human_annotation_governance.py`

新增 standard-library-only immutable contracts：

- participant consent 和 group approval 的 append-only event stream/projection；
- terminal withdrawal/decline/expiry/revocation 后使用新 record 重新 consent，旧 record 不改写；
- active purpose/version/validity projection；
- `WindowCandidate` exact declared/observed visible set 与 all-visible consent eligibility；
- `EligibilityEvidence` 将重算后的 candidate、policy、decision 与唯一 lifecycle unit 绑定，
  candidate→eligible/blocked 不能再接收手工构造的裸 `EligibilityResult`；
- fixed typed blockers：unknown/minor/age-unknown/declined/withdrawn/expired/revoked、purpose/version/
  validity mismatch、complaint/stop/deletion/suspension、context/source/sensitive、retention/storage、
  duplicate/deleted 与 runtime/model override；
- candidate → eligible → captured → deidentified → released → annotation complete → aggregate
  retained → deletion due → deleted verified 的 append-only lifecycle；
- blocked/quarantined/suspended 分支，拒绝 skip、reverse 与乱序；
- withdrawal cascade、assignment revoke count、历史 deletion job 保留与重复 linked-unit 拒绝；
- count-only deletion job/proof 使用 exact expected scope counts，verified proof 不能用全零或
  不匹配计数完成；
- failed/overdue deletion 保持 suspended，重新 consent 不取消历史 job；
- complaint/incident/deletion stop assessment；
- least-privilege role/action matrix、authorization event audit 与 critical-action separation；
- study/policy-version/duration 完全绑定的 retention record/disposition，调用方不能延长期限；
- aggregate/public structure 的 token/content/path/URL privacy audit。

### `human_annotation_governance_study.py`

新增纯内存 G0～G9 rehearsal owner：

- 没有 filesystem input API；
- 每次从固定虚构 token 和 logical tick 重建十个场景；
- 输出仅包含 condition pass、gate、count、zero-call 和 authorization false；
- canonical JSON、SHA-256 replay signature、exact payload self-check；
- `GovernanceStudyRun` 会重新执行固定机械场景，拒绝攻击者修改后重新签名的结果；
- 可选输出只用于虚构结果，采用 symlink-safe 同目录 `0600` 原子替换；
- 默认 CLI 与 `--execute` 均固定返回 `human_study_not_authorized`，不探测 input/output；
- 本阶段不创建 tracked Phase-13 result artifact。

## 关键设计决定

1. eligibility 表示“满足捕获前治理合同”，不表示真实捕获已获授权；policy 中
   `human_study_authorized` 永远为 false。
2. event stream 使用 logical sequence/tick，避免在代码或 aggregate 中持有精确真人时间。
3. 所有 visible participant 必须同时出现在 exact declared set、exact observed set 和 typed
   participant projection 中；admin/group approval 是独立必要条件，不能填补 participant 缺口。
4. 重新 consent 新建 record，只恢复未来 eligibility；历史 withdrawal deletion job 继续存在。
5. lifecycle 只接受由 exact candidate/policy 重算并与同一 unit 绑定的 eligibility evidence；
   该绑定是结构自校验，不是密钥认证或真人授权。
6. deletion proof 只含 opaque token、scope/count/status 和 auditor role，不含 path、content、
   object key、文件名或删除命令；本工具不声称执行过物理删除。
7. verified proof 必须与 job 冻结的 expected scope counts 完全相等；failed proof 可以记录
   未完成计数，但不能超过任务预期计数。
8. retention record 同时绑定 study token、policy version 与 frozen duration；expiry 判定会从
   policy 重新构造预期 record，拒绝调用方静默延长。
9. unkeyed replay signature 只证明 canonical integrity；它不是身份、来源或审批认证。
10. aggregate scenario pass 不能将 `human_study_authorized`、`human_study_executed`、
   `real_consent_collected` 或 `pilot_advancement_authorized` 改为 true。

## 独立检查发现与修复

Phase-13B 初版通过原有机械测试后，独立检查没有把绿测当作充分证据，而是增加 hostile 与
cross-contract 审计。确认并修复了以下七类问题：

1. 初版 lifecycle 的 candidate→eligible 只携带可直接构造的 `EligibilityResult`，没有绑定
   candidate、policy 或 unit；现改为重算型 `EligibilityEvidence`，并在每次 projection 时
   deep reconstruct。
2. 初版 `RetentionRecord` 只有 category/ticks，调用方可自行延长；现绑定 study/policy version，
   disposition 会按 manifest 重新推导 exact expiry。
3. 初版 verified deletion proof 只核对 scope 名称，全零计数也能通过；现 job 冻结 expected
   scope counts，verified 必须 exact match。
4. frozen dataclass 可被 Python escape hatch 制造缺字段/损坏对象，部分边界会逸出
   `AttributeError`；现所有关键 projection/public boundary 使用 exact dataclass rebuild，固定
   content-free failure。
5. 初版 group `suspended` 被当作可开启新 approval record 的 terminal state，可能绕过独立
   resolution；现 suspension 保持 fail-closed，不能用新 record 重启。
6. 初版 withdrawal cascade 没有显式接收/保留历史 jobs，也未拒绝重复 linked unit；现会合并
   历史任务、按 unit 去重，并仅在所有历史/新增 jobs verified 后解除机械 suspension 标志。
7. 初版 repeated-complaint reason 把高严重度投诉也算入“重复低严重度”阈值；现该门禁只统计
   stop severity 以下的 active complaints，高严重度仍由独立 reason 立即 stop。

此外冻结了 role/action、consent 和 lifecycle transition mappings，补充 unexpected observed
participant 的 typed unknown blocker，并使 G0～G9 的非写死测试能在 canonical mechanic 被
扰动时实际失败。

## 隐私、安全、可观测性与回滚边界

- 未读取 `.env`、`report.txt`、日志、DB、group storage、export、QQ、网络或真实聊天；
- 未创建 identity map、consent material、participant artifact 或 tracked result；
- 输出不含 token、消息、prompt、reply、URL、path 或逐 unit trace；
- 可观测字段限定为 G0～G9 pass、gate boolean、aggregate count 和固定 zero-call count；
- runtime 不导入两个新增 owner；
- 回滚可删除本阶段两个模块、两个测试与本记录/文档增量；最近已提交的安全回滚点是
  Phase-13A freeze commit `51b09a835b875f787c1a7aef119bb60c5ef5f571`；
- Phase-13B 实现提交：`d1bc7dbf43838e5ed618919d2d7206f7328a5d56`。

## 测试、命令与当前结果

使用的数据仅为测试函数内构造的虚构 token、logical tick 和 fixed enum；没有 fixture input，
也没有 tracked output。

已完成：

```bash
./venv/bin/python -m pytest \
  tests/test_human_annotation_governance.py \
  tests/test_human_annotation_governance_study.py -q
# 45 passed

./venv/bin/python -m pytest \
  tests/test_human_annotation_governance.py \
  tests/test_human_annotation_governance_study.py \
  tests/test_human_participation_annotation.py \
  tests/test_human_participation_annotation_study.py \
  tests/test_human_participation_annotation_rehearsal.py \
  tests/test_human_participation_annotation_rehearsal_result.py -q
# 77 passed
```

覆盖内容包括 exact enums/schema、token/version/sequence、transition/re-consent、hostile projection、
eligibility candidate/policy/unit binding、all-visible、
unexpected participant、所有固定 eligibility blockers、withdrawal cascade、deletion independence、
historical jobs、expected deletion counts、failed/overdue suspension、role matrix、incident/complaint
threshold、manifest-bound retention、aggregate privacy、
canonical re-sign rejection、`0600`/symlink/short-write、CLI pre-probe、import isolation、无 tracked
artifact 以及 Phase-11/12 aggregate byte immutability。

最终验证：

```bash
GROUP_IDS=101,202 ./venv/bin/python -m pytest tests -q
# 1995 passed in 108.89s

./venv/bin/python -m py_compile \
  bridge.py qq_hermes_bridge/*.py \
  qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
# pass

python3 ./.trellis/scripts/task.py validate \
  07-20-human-annotation-ethics-governance
# implement.jsonl 8 entries / check.jsonl 7 entries / pass

git diff --check
bash -n start-bridge.sh scripts/*.sh
# pass

python3 -m json.tool \
  .trellis/tasks/07-20-human-annotation-ethics-governance/task.json
# pass
```

Scoped audit 只包含本阶段两个模块、两个测试、task/research record、README、codegraph 和
backend specs/context；明确排除未识别的历史 prompt task、humanlike adaptation 目录与
`report.txt`。Phase-11/12 aggregate SHA-256 重新核对不变，Phase-13 tracked result count 为零。
测试期间没有 live network/model/search/QQ dispatch，也没有真人输入。

## 已知限制

- 没有真人、法律、伦理委员会或 data-controller 审批证据；
- 没有真实 consent 文本、可访问性、本地化、guardian policy 或 jurisdiction-specific 规则；
- 没有真实 controlled store、KMS、访问日志、删除 executor 或备份删除验证；
- count-only deletion proof 是合同，不是物理删除证据；
- 没有 annotator wellbeing、compensation、recruitment、incident staffing；
- G0～G9 是确定性机械场景，不估计 prevalence、因果效果或跨群泛化；
- aggregate SHA-256 是完整性检查，不提供密钥认证；
- 任何真实 pilot 仍需要单独外部审批、用户明确授权和新的 standalone research record。

## 下一阶段问题与门禁

Phase-13B 完成门禁：focused/full tests、compile、Trellis、diff/scoped 均通过；独立检查确认
没有真实数据、secret、runtime integration、tracked Phase-13 result 或 human authorization；然后
单独提交实现并回填 commit。

后续如要进行 invented tracked governance rehearsal，必须先另写独立 protocol/result 文档，
冻结 source commit、唯一 runner、结果路径和 read-only regression。任何真人 ethics approval、
consent pilot 或真实 storage 实施都必须成为新的任务/研究阶段；在外部 authority 与用户明确
授权出现前，CLI 必须继续 fail closed，整体研究 goal 也不能因本阶段机械通过而结束。
