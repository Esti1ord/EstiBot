# Phase-13D tracked 治理机械演练 wrapper 实施记录

## 阶段目标、假设与范围

本阶段实现 Phase-13C 已冻结的 tracked evidence wrapper，但严格停在“实现已审查、result 尚未
生成”的边界。目标不是再写一套 G0～G9 治理逻辑，而是把 Phase-13B canonical in-memory
aggregate 放入可审计的 source/commit/output 证据链。

核心假设：如果 outer result 绑定完整 nested canonical bytes、SHA-256、replay signature、场景/
门禁顺序和 Phase-13 commit anchors，并且 `GovernanceTrackedRun` 在 reload 时重新调用 canonical
owner 精确比较整个 nested aggregate，那么攻击者不能只改一个 pass 字段，也不能同时修改
nested/outer 后重新签名来伪造 tracked evidence。

本阶段明确不包含：tracked rehearsal 执行、result artifact、真实 consent、聊天或 stimulus、
真人招募/标注、`.env`、日志、数据库、storage/export、物理删除、网络、模型、搜索、QQ/OneBot、
runtime 集成或 human pilot 授权。

## 冻结基线与证据锚点

- Phase-13A protocol：`51b09a835b875f787c1a7aef119bb60c5ef5f571`；
- Phase-13B implementation：`d1bc7dbf43838e5ed618919d2d7206f7328a5d56`；
- Phase-13B documentation anchor：`8b772266aa15b3eb486acec348a44b523c672028`；
- Phase-13C tracked protocol：`45d33386c3f6954df500cdceca445aa585ea1163`；
- implementation 前 HEAD：`d3e31bc0ecef81d5599264b34baa977cf31dc0c3`；
- canonical nested owner：
  `human_annotation_governance_study.run_in_memory_governance_rehearsal()`；
- fixed future result：
  `tests/fixtures/human_annotation_governance_mechanical_rehearsal_result.json`。

Implementation commit 尚未产生；必须由主会话在独立检查通过后单独提交并回填。该提交之前
和本记录所述测试期间，fixed result 必须不存在。

## 变量、feature groups 与实验条件

### 不变的 nested 机械证据

Wrapper 不解释或复制 G0～G9。它保留 Phase-13B owner 返回的完整 aggregate，包括：

- exact G0～G9 scenario set；
- exact 12-gate set；
- nested status/evidence kind/counts；
- real consent、human authorization/study、pilot 均为 false；
- filesystem/external/runtime/model/search/QQ 均为 0；
- nested replay signature 和完整 bytes SHA-256。

### 新增 outer 证据变量

- caller 声明且 tracked path 必须等于 repository HEAD 的 40-hex source commit；
- 四个冻结 Phase-13 commit anchors；
- exact scenario order 与 gate order；
- nested result SHA-256、signature、byte count 与完整 aggregate；
- `tracked_rehearsal_executed` typed boolean；
- real consent/human study/pilot/physical deletion 全部 false；
- filesystem input、external、runtime、network、model、search、QQ 计数全部 0；
- exact nested replay、exact outer replay、aggregate privacy；
- outer replay signature 与 complete result SHA-256。

### 条件边界

- public `compose_governance_rehearsal()` 只产生 untracked in-memory evidence；
- 只有 `run_tracked_governance_rehearsal()` 能设置 tracked=true；
- implementation tests 不调用 tracked success path，不把 writer monkeypatch 后伪装成 tracked run；
- 后续独立 committed source 才允许唯一一次 pass/fail 都保留的 tracked command。

## 实现变更与关键设计

### 新 owner：`human_annotation_governance_rehearsal.py`

1. 直接调用 Phase-13B canonical owner，不新增 scenario mechanics、role、transition、consent、
   retention 或 deletion 公式。
2. `_canonical_nested_evidence()` 要求返回 exact `GovernanceStudyRun`，解析 canonical nested
   bytes，并将 full aggregate 原样放入 outer result。
3. `_validate_nested_payload()` 重新调用 canonical owner，逐项比较 nested aggregate、bytes、
   result hash、signature、byte count、scenario/gate topology、human false 和 zero-call fields。
4. `GovernanceTrackedRun.__post_init__()` 同时验证：
   - outer exact schema/key set；
   - canonical bytes/result hash/signature；
   - source/Phase-13 commits；
   - full nested re-derivation；
   - exact order、false authorization/evidence fields、zero counts；
   - aggregate privacy。
5. Outer status 固定为 `mechanical_governance_rehearsal_passed`。当前 canonical Phase-13B owner
   自身 fail closed，只能构造完整通过的 `GovernanceStudyRun`；CLI 仍保留 `0/1/2` pass/valid
   fail/input error 映射，为后续显式 evidence flow 保持固定操作合同。
6. `_repository_head_commit()` 只读取 Git metadata，不使用 subprocess、network 或 runtime。
7. Tracked runner 的顺序固定为：validate source syntax → resolve HEAD → exact compare → validate
   raw output string → compose → repository-root anchor → private atomic write。任何 output
   `Path/stat/open/exists/hash/decode` 都不能发生在 source equality 之前。
8. 没有 input 参数、input path、dataset/consent/stimulus loader 或任意 path selector。
9. `_write_private_atomic()` 复用已审查的 Phase-13B `0600`、symlink-safe、short-write-safe、
   same-directory atomic replacement owner，并把错误归一为固定 content-free code。
10. CLI 默认 `disabled`；显式执行要求 `--execute --source-commit --output`，且 output 必须精确
    等于唯一冻结 relative path。

## Adversarial tests

新增 `tests/test_human_annotation_governance_rehearsal.py`，当前覆盖：

1. exact 四个 Phase-13 commits、source 和 fixed output；
2. complete nested aggregate/bytes/hash/signature/byte-count binding；
3. exact 10-scenario 与 12-gate order；
4. untracked in-memory deterministic compose 和 zero filesystem input；
5. nested scenario、nested zero count、nested extra field、Phase commit 与 human authorization
   被修改后，即使重新计算 nested signature/hash 和 outer signature/hash，也被 deep re-derive
   拒绝；
6. source mismatch 先于 outer composition/write，wrong output 也不 composition/write；
7. default/missing-argument CLI 与 mocked `0/1/2` exit mapping；
8. private `0600`、target symlink 拒绝、short write 保留旧文件且清理 temporary；
9. import inert、无 runtime/search/provider/OneBot/SQLite/Phase-11/12/network dependency；
10. Phase-13B human-study CLI 默认和 `--execute` 仍固定 unauthorized；
11. implementation 阶段 fixed tracked result artifact absent。

Focused 初始结果：

```bash
./venv/bin/python -m pytest \
  tests/test_human_annotation_governance_rehearsal.py -q
# 15 passed
```

## 独立检查发现与修复

独立检查没有把初始 15 项绿测当作 exact-schema 证据，额外构造了同步重签与异常边界攻击，
发现并修复两类问题：

1. 外层 `schema_version` 初版仅使用 `!= 1`，因此 JSON boolean `true` 会利用 Python 的
   `True == 1` 通过检查；攻击者可修改该字段并同步重签 nested/outer 之外的完整 result。现要求
   `type(schema_version) is int` 且值精确为 `1`，新增重签回归证明 boolean 被拒绝。
2. canonical nested owner 或复用的 atomic writer 若出现非预期异常，初版可能让异常类型或详情
   越过 wrapper 的固定错误边界。现对 nested run 做 exact class reconstruction，并把非预期
   owner/writer failure 归一为 content-free `nested_contract` / `output_write`；CLI 最外层也只返回
   固定 `internal_error`，不回显异常详情。

同时增加 public compose 签名回归，证明调用方不能通过公开参数把 in-memory evidence 标记为
tracked。修复后新增 wrapper 回归由 15 增至 17；检查全过程仍未调用 tracked success path，fixed
result 始终不存在。

## 隐私、安全、可观测性与回滚

- 本阶段只处理 invented、token-free aggregate；没有任何真实 participant、group、message、
  consent text、URL、prompt、reply、identifier map、timestamp 或 storage path 进入 result。
- Source/phase hashes是代码证据锚点，不是参与者身份或伦理批准。
- SHA-256/replay signature 是无密钥完整性检查，不提供来源认证；source HEAD 与 separately
  committed artifact/record 才构成 repository evidence chain。
- `physical_deletion_executed=false` 明确区分 deletion state-machine mechanics 与真实删除证明。
- Runtime 不导入该 wrapper；implementation 未连接任何 live path。
- 安全回滚可以删除新增 module/test/record，并撤回 README/codegraph/spec/task/context 增量；
  Phase-13B rollback anchor 为 `8b772266aa15b3eb486acec348a44b523c672028`。
- 未读取或修改不相关的历史 prompt task、humanlike adaptation 目录或 `report.txt`。

## 验证结果

本阶段只执行 untracked in-memory composition 与 negative/pre-probe tests，没有调用 tracked
success path。每组测试后均确认 fixed result 不存在。

```bash
./venv/bin/python -m pytest \
  tests/test_human_annotation_governance.py \
  tests/test_human_annotation_governance_study.py \
  tests/test_human_annotation_governance_rehearsal.py -q
# 62 passed in 1.02s

./venv/bin/python -m pytest \
  tests/test_participation_risk_construct_final_result.py \
  tests/test_human_participation_annotation.py \
  tests/test_human_participation_annotation_study.py \
  tests/test_human_participation_annotation_rehearsal.py \
  tests/test_human_participation_annotation_rehearsal_result.py \
  tests/test_human_annotation_governance.py \
  tests/test_human_annotation_governance_study.py \
  tests/test_human_annotation_governance_rehearsal.py -q
# 101 passed in 5.96s

GROUP_IDS=101,202 ./venv/bin/python -m pytest tests -q
# 2012 passed in 106.61s

./venv/bin/python -m py_compile \
  bridge.py qq_hermes_bridge/*.py \
  qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
# pass

bash -n start-bridge.sh scripts/*.sh
git diff --check
python3 ./.trellis/scripts/task.py validate \
  07-20-human-annotation-ethics-governance
python3 -m json.tool \
  .trellis/tasks/07-20-human-annotation-ethics-governance/task.json
# all pass; Trellis implement.jsonl 11 entries / check.jsonl 10 entries
```

Phase-13 focused 从 Phase-13B 的 45 tests 增至 62；全仓从 1995 增至 2012，本阶段共新增
17 个 wrapper test cases，其中 2 个来自独立检查修复。Cross-phase suite 同时固定 Phase-11
final aggregate 与 Phase-12 tracked annotation aggregate 的只读证据，不调用各自 tracked
runner。Phase-11/12 aggregate SHA-256 仍分别为
`5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73` 和
`1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`。

Phase-13D implementation commit：
`43fbd5c761285386d7ab3088a7a2a28dc693b0c5`。

## 已知限制

1. G0～G9 仍是确定性 invented mechanics，不估计真实 consent、complaint、incident 或 deletion
   prevalence，也不证明法律/伦理充分性。
2. Deep re-derivation 证明 aggregate 与当前 canonical owner 一致，不证明物理 storage 中发生了
   删除，也不认证外部 actor。
3. 当前没有 key-backed signature、transparency log 或独立 artifact registry；repository commit
   chain 是本阶段唯一来源绑定。
4. 没有真实 controlled store、KMS、访问控制、backup deletion、annotator wellbeing 或 incident
   staffing。
5. 本阶段没有 result，因此还没有可供只读 regression 固定的 tracked bytes/hash/signature。

## 下一阶段门禁

只有以下条件全部成立，才能执行唯一 tracked rehearsal：

1. 本 wrapper、tests、record、docs/spec 已单独提交并得到独立 check；
2. fixed result artifact 仍不存在；
3. scoped worktree 无本阶段未提交变更，source commit 可精确绑定 HEAD；
4. 不根据实现测试重新解释 G0～G9/gates/roles/transitions/policies；
5. 使用唯一冻结 command/path 执行一次，pass 或 fail 均保留；
6. 随后创建新的 standalone result record 和 read-only artifact regression，再单独提交 evidence；
7. 任意结果都不能把 real consent、human study、physical deletion、ethics approval 或 pilot
   authorization 设为 true。

Phase-13D implementation 通过也不完成总体研究目标。真实 pilot 仍需要外部伦理/法律 authority、
批准的 consent materials、controlled storage、责任人和用户明确授权。
