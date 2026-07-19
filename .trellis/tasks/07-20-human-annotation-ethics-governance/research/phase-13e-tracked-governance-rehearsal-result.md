# Phase-13E 唯一 tracked 治理机械演练结果

## 阶段定位

本阶段固化 Phase-13C 预注册协议和 Phase-13D 已审查 wrapper 所允许的唯一一次 tracked
governance rehearsal。结果回答的唯一问题是：Phase-13B 的 content-free、fail-closed 治理
状态机，能否在 G0～G9 十个完全虚构的机械条件中按冻结规则给出预期结果，并把结果绑定到
精确 source commit、Phase-13 commit anchors、canonical nested aggregate 和 private artifact。

本阶段不是伦理审批、法律意见、知情同意过程、真人研究、真实删除验证或 human pilot。
它不读取 consent、聊天、stimulus、身份映射、日志、数据库、storage 或 export，也不访问
网络、runtime、模型、搜索或 QQ。`mechanical_governance_rehearsal_passed` 只能解释为
invented mechanics pass。

上游锚点：

- Phase-13A protocol：`51b09a835b875f787c1a7aef119bb60c5ef5f571`；
- Phase-13B implementation：`d1bc7dbf43838e5ed618919d2d7206f7328a5d56`；
- Phase-13B documentation anchor：`8b772266aa15b3eb486acec348a44b523c672028`；
- Phase-13C tracked protocol：`45d33386c3f6954df500cdceca445aa585ea1163`；
- Phase-13D wrapper implementation：`43fbd5c761285386d7ab3088a7a2a28dc693b0c5`；
- 唯一 tracked source HEAD：`13e59bd84b264fb0a95e6121199181a76a2ec2f4`。

本记录只读取并固定已经生成的 aggregate artifact。没有再次调用 tracked CLI 或 runner。

## 阶段目标、假设与范围

### 目标

1. 固定唯一 tracked command、source、exit、status 和 output；
2. 固定 outer artifact 的完整 canonical bytes、SHA-256、signature、mode 和 size；
3. 固定完整 nested Phase-13B aggregate、nested bytes/hash/signature 和 byte count；
4. 固定 G0～G9 场景顺序、12 项 gate 顺序以及全部 pass；
5. 固定所有真人授权、执行和物理删除字段为 false；
6. 固定 filesystem/external/runtime/network/model/search/QQ call count 为零；
7. 新增只读 regression，在封禁 tracked runner、HEAD probe、writer、Path 和 CLI 时完成
   `GovernanceTrackedRun` self-check；
8. 明确后续真实 pilot 仍受外部伦理、法律、consent、storage 和用户授权门禁约束。

### 预注册机械假设

- H13E-1：G0 在 group approval 与所有可见成人 consent active 时 eligible；
- H13E-2：G1 declined participant 阻断 capture；
- H13E-3：G2 withdrawal 产生 quarantine、deletion due 和 group suspension；
- H13E-4：G3 unexpected participant 触发 exact-set/unknown blocker；
- H13E-5：G4 sensitive prescreen failure 触发 blocked 与 incident stop；
- H13E-6：G5 高严重度 complaint 触发 study stop；
- H13E-7：G6 retention expiry 进入 deletion due；
- H13E-8：G7 只有独立角色提交 exact-count proof 才能进入 deleted verified；
- H13E-9：G8 同 actor 自批 consent→release 被 separation-of-duty 拒绝；
- H13E-10：G9 policy version mismatch 被阻断；
- H13E-11：完整 nested/outer replay、privacy 与 zero-call gate 全部通过；
- H13E-12：机械通过不改变 real consent、human study、pilot 或 physical deletion 状态。

### 不在范围

- 不重跑 rehearsal CLI、runner 或创建第二次 tracked attempt；
- 不修改 G0～G9、gate、role matrix、transition、retention 或 deletion 公式；
- 不采集或推断真实 consent；
- 不读取聊天、stimulus、participant identity、真实时间或私有 runtime data；
- 不执行文件系统删除、备份删除、KMS、storage ACL 或 external audit；
- 不把结果用于真人招募、annotation、shadow、runtime 或 production advancement。

## 唯一 tracked 执行

唯一命令为：

```bash
./venv/bin/python -m qq_hermes_bridge.human_annotation_governance_rehearsal \
  --execute \
  --source-commit 13e59bd84b264fb0a95e6121199181a76a2ec2f4 \
  --output tests/fixtures/human_annotation_governance_mechanical_rehearsal_result.json
```

执行身份与结果：

- exit：`0`；
- status：`mechanical_governance_rehearsal_passed`；
- `tracked_rehearsal_executed=true`；
- source：`13e59bd84b264fb0a95e6121199181a76a2ec2f4`；
- output：
  `tests/fixtures/human_annotation_governance_mechanical_rehearsal_result.json`；
- mode：`0600`；
- size：`3085` bytes；
- complete outer SHA-256：
  `9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`；
- outer replay signature：
  `572bc7ea754a6dfe9b90f7dc25e479bc2e80cba8fabd5af6b4843d4d55d108ab`；
- nested SHA-256：
  `9c992b817a72124dd3532f2f70026e24a1a2899a0fc6a9d080656163ca27d66f`；
- nested replay signature：
  `c583f584be06aa2a1092d94b87f52931304796c7e81d971376cc870897845c97`；
- nested size：`1248` bytes；
- G0～G9：`10/10` true；
- gates：`12/12` true。

该命令已经执行一次。后续回归只读取 aggregate，禁止通过修改条件或门禁后重跑来替换结果。

## G0～G9 机械条件与结果解释

| 条件 | 冻结机械条件 | tracked 结果 | 能证明的机械性质 | 不能证明的现实主张 |
|---|---|---|---|---|
| G0 | group 与所有可见成人 consent active | true | all-visible eligibility 正常路径存在 | 已取得真实 consent |
| G1 | 一位 visible participant declined | true | declined 会阻断 capture | 真实用户 decline rate |
| G2 | capture 后 participant withdrawal | true | quarantine、deletion due、suspension 连锁生效 | 真实数据已物理删除 |
| G3 | observed set 多出 unexpected participant | true | exact visible set 与 unknown blocker 生效 | 真实 capture 能完全识别人 |
| G4 | sensitive prescreen flagged | true | blocked 与 incident stop fail closed | prescreen 对真实敏感内容有效 |
| G5 | high-severity complaint active | true | complaint threshold 能停止 study | 真实投诉处理已配备人员 |
| G6 | raw retention expired | true | retention expiry 会安排 deletion | backup/cache 已删除 |
| G7 | independent exact-count proof | true | role-independent count contract 才能 verified | proof 是外部物理删除证明 |
| G8 | 同 actor 尝试 consent 后 release | true | critical action separation 拒绝自批 | 真实组织已完成职责分离 |
| G9 | consent policy version mismatch | true | purpose/version binding fail closed | consent 文本已获伦理批准 |

十项 true 表示每个预注册 scenario 的 expected boolean mechanics 成立。它们不代表 prevalence、
effect size、human comprehension、legal sufficiency、incident response quality 或跨部署泛化。

## 十二项门禁

Outer artifact 按以下冻结顺序记录 12 项门禁，全部为 true：

1. `exact_g0_g9_scenario_set`；
2. `all_mechanical_scenarios_passed`；
3. `all_visible_consent_enforced`；
4. `invalid_lifecycle_transitions_rejected`；
5. `withdrawal_quarantine_and_deletion_enforced`；
6. `independent_deletion_verification_enforced`；
7. `complaint_and_incident_stop_enforced`；
8. `role_separation_enforced`；
9. `aggregate_privacy_verified`；
10. `exact_replay_verified`；
11. `human_study_authorization_equals_false`；
12. `external_runtime_model_search_qq_calls_equal_zero`。

Nested canonical JSON 中 gate mapping 按 canonical key order 序列化；协议顺序由 outer
`gate_order` 单独固定。只读回归同时固定完整 nested mapping 和 outer order，避免把映射字典
的序列化顺序误当作实验协议顺序。

## 授权、删除与零调用边界

Outer artifact 固定：

- `real_consent_collected=false`；
- `human_study_authorized=false`；
- `human_study_executed=false`；
- `pilot_advancement_authorized=false`；
- `physical_deletion_executed=false`；
- `filesystem_input_count=0`；
- `external_call_count=0`；
- `runtime_import_count=0`；
- `runtime_call_count=0`；
- `network_call_count=0`；
- `model_call_count=0`；
- `search_call_count=0`；
- `qq_call_count=0`；
- `exact_nested_replay_verified=true`；
- `exact_outer_replay_verified=true`；
- `aggregate_privacy_verified=true`。

Nested aggregate 也固定 real consent/human study/pilot 为 false，filesystem/external/runtime/
model/search/QQ 为零。Nested owner 没有 network 字段；network zero 由 tracked outer envelope
明确记录。

`physical_deletion_executed=false` 尤其重要。G2/G6/G7 通过只证明 deletion job、due state、
scope count 和 independent verification 合同可按虚构输入运作；它不证明真实文件、对象、
缓存、备份或第三方副本已删除。

## 只读结果回归

新增：

`tests/test_human_annotation_governance_rehearsal_result.py`

该 regression：

- 只读取 retained aggregate artifact；
- 固定 canonical bytes、outer hash/signature/source/schema/status/mode/size；
- 固定四个 Phase-13 commit anchors；
- 固定 scenario/gate order；
- 固定完整 nested aggregate、nested bytes/hash/signature/size；
- 固定 G0～G9 10/10、12/12 gates、replay/privacy；
- 固定 real consent/human study/pilot/physical deletion false；
- 固定 filesystem/external/runtime/network/model/search/QQ zero fields；
- 显式检查 artifact 为普通文件、非 symlink、mode `0600`；
- 在已加载 aggregate 后，把 tracked runner、repository HEAD probe、两层 writer、CLI owner
  和全部 `Path` 读取/探测方法替换为失败探针，再重建 `GovernanceTrackedRun` self-check；
- 不调用 tracked CLI，不执行固定 output writer，不读取任何 research input。

原 Phase-13B/D 测试中的“tracked result 必须不存在”生命周期断言已更新为 artifact byte
immutability：普通 in-memory composition 可以继续用于机械单元测试，但不能修改 retained result。

## 测试与验证

所有验证只读取 aggregate result 或运行既有 invented unit tests；没有再次执行唯一 tracked
command。

单独 result regression：

```bash
./venv/bin/python -m pytest \
  tests/test_human_annotation_governance_rehearsal_result.py -q
```

结果：`6 passed`。

首次编写该 regression 时，outer `gate_order` 与 nested canonical mapping 的字典迭代顺序被
错误写成同一断言，得到 `5 passed, 1 failed`。审查后将合同收紧为：outer 单独固定协议顺序，
nested 固定完整 mapping 和 canonical sorted-key bytes。修订后 `6/6` 通过；artifact、owner、
gate、scenario、hash 和唯一 tracked 执行均未改变。

Phase-13 focused 使用四个 governance test 文件，结果：`68 passed in 1.14s`。

Phase-11/12/13 cross-phase read-only suite 结果：`107 passed in 6.24s`。

Repository：

```bash
GROUP_IDS=101,202 ./venv/bin/python -m pytest tests -q
```

结果：`2018 passed in 103.40s`。

Compile、shell、Trellis、JSON、Markdown structure 和 `git diff --check` 全部通过；Trellis
context 为 implement `13` unique entries、check `11` unique entries。Artifact 最终仍为
regular file、mode `0600`、size `3085`，SHA-256 未变。

### 独立检查补充

Phase-13E 独立检查没有调用 tracked CLI 或 tracked success runner，只读取 retained aggregate
并运行既有 invented/negative tests。检查发现一处测试边界偏差：Phase-13D 的旧生命周期测试在
确认 artifact 不变时仍调用了 untracked in-memory canonical owner。虽然该调用不会写 artifact，
也不构成第二次 tracked execution，但 Phase-13E 的生命周期回归应当只证明 retained bytes 不变。
因此该测试被收紧为两次只读读取和固定 SHA-256 比较，不再调用 compose 或 canonical owner；
测试总数不变。

检查还收紧了论文材料中的实验术语。G0～G9 针对十个治理失败族，但并非共享基线上的严格
单变量配对；例如 G3/G4/G6 同时构造必要状态和后续处置。相关文字由“单因素消融”改为“定向
机械场景演练”，避免从 binary mechanics 过度推断可归因效应。

边界修复后的最终独立结果为：result regression `6 passed in 0.08s`，Phase-13 focused
`68 passed in 1.03s`，Phase-11/12/13 cross-phase `107 passed in 5.39s`，repository
`2018 passed in 102.91s`，documentation consistency `6 passed in 0.03s`。Compile、shell、
Trellis、JSONL/JSON 和 `git diff --check` 再次通过。Phase-11/12/13 aggregate SHA-256、Phase-13
owner bytes、artifact `0600/3085` 属性均未变化。

## 隐私、安全、可观测性与回滚

- Artifact 只包含 aggregate booleans、counts、commit/hash anchors 和 fixed status；
- 不含 consent text、QQ identifier、participant/group/window/unit/actor token、消息、prompt、
  reply、URL、storage path、identity map、真实 timestamp 或逐事件 trace；
- SHA-256/replay signature 是无密钥完整性检查，不是 actor authentication；
- source/Phase commit chain 提供 repository provenance，不提供伦理 authority；
- runtime 不导入 Phase-13 owners；
- 本阶段不改治理代码、scenario、gate、role、retention 或 deletion 规则；
- 安全 rollback anchor 是唯一 source HEAD
  `13e59bd84b264fb0a95e6121199181a76a2ec2f4`；
- Phase-13E 未提交增量可删除 result regression/record/docs/task/spec 同步，并移除 artifact，
  但不得通过重跑制造不同证据；
- evidence commit 尚未产生，产生后必须单独回填本记录和 task metadata。

## 当前可主张与不可主张

### 可以主张

- 冻结的 Phase-13B governance mechanics 在唯一 source-bound G0～G9 tracked rehearsal 中
  通过 10/10 scenarios 和 12/12 gates；
- nested/outer canonical aggregate、commit anchors、source、hash、signature、privacy、zero-call
  和 authorization-false 字段可以只读重放；
- all-visible consent、withdrawal cascade、unexpected participant、incident/complaint stop、
  retention/deletion due、independent proof、role separation 和 policy mismatch 在 invented
  mechanics 中按预注册方向工作；
- result regression 不会成为第二次 tracked execution。

### 不可主张

- 已获得伦理委员会、法律、data-controller 或参与者批准；
- 已收集真实 consent 或验证 consent comprehension；
- 已执行 human annotation study 或 human pilot；
- 已证明真实删除、backup deletion 或 external auditor 行为；
- G0～G9 覆盖真实组织、文化、司法辖区或敏感内容的充分性；
- 该结果授权 runtime、shadow、真人数据 capture 或 production deployment。

## 已知限制

1. G0～G9 由同一代码库和同一 canonical owner 生成与验证，存在同源设计偏差；
2. 十个 binary mechanics 不估计真实事件发生率、严重度或处理时延；
3. 没有 consent-language comprehension、accessibility、guardian/minor 或 jurisdiction-specific
   evidence；
4. 没有真实 controlled storage、KMS、access log、backup deletion 或 independent audit trail；
5. count-only deletion proof 只验证 schema 和 role boundary；
6. aggregate replay 不认证外部责任人身份；
7. 没有 annotator wellbeing、recruitment、compensation 或 incident staffing；
8. 没有真人标签、未见真实群、跨模型、shadow 或 online validity evidence。

## 下一阶段外部门禁

Phase-13E 完成后，Phase-13 离线治理 mechanics 可以作为工程准备证据归档，但任何真人阶段仍
必须在新的 standalone research document 和明确用户授权下取得：

1. 已识别 responsible investigator/data controller；
2. jurisdiction-specific ethics/legal review；
3. 批准并可理解的 consent/withdrawal materials；
4. 所有可见参与者的真实 opt-in 获取与可审计外部存储；
5. controlled stimulus store、least privilege、KMS、retention 和 backup deletion procedure；
6. complaint/incident staffing、participant contact 与 annotator wellbeing；
7. 小规模 ontology comprehension/agreement pilot 的停止规则；
8. complete-group isolation、untouched evaluation、cross-model 和 aggregate-only shadow 计划；
9. 真实 pilot 的单独授权和新的 result record。

在这些外部条件出现前，`human_study_authorized=false`、`human_study_executed=false` 和
`pilot_advancement_authorized=false` 必须保持不变。Phase-13E 不能结束总体研究 goal。

Phase-13E evidence commit：
`c731ff727f21740298e8a1560c0f18a707757cf6`。
