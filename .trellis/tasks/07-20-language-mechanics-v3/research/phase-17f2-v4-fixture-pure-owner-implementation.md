# Phase-17F2 V4 fixture pure-owner implementation

## Phase decision

本阶段实现并验证 V4 pure authored fixture owner：

```text
qq_hermes_bridge/language_mechanics_v4_fixture.py
tests/test_language_mechanics_v4_fixture.py
```

Owner 只构造 caller-owned objects/canonical bytes，不包含 filesystem、repository、CLI、publisher、fixed
artifact、model、runtime、search、QQ、network、thread、process、subprocess 或 predecessor-fixture capability。

本阶段不创建 `tests/fixtures/language_mechanics_v4_*` 固定文件，不实现 publisher，也不授权 development
mechanics、selection 或 final。

## 一、目标、假设和范围

### 1.1 目标

- 从零构造 construction-independent V4 development/selection/final objects；
- 实现 120/10/40/720 每分区拓扑；
- 实现六条件及 wrong-group/member-mimicry 双负对照；
- 实现 protocol correction 的 SHA-256 schedule assignment；
- 实现新 token/source-bank/context/profile/semantic identities；
- 生成 deterministic canonical bundle 和 manifest；
- 在 exact positive allowlist 中验证全部 pure contracts。

### 1.2 假设

如果 owner 不具备 predecessor/fixed capability，且全部 source banks、tokens、contexts、profiles 和 semantics
由 V4 namespace/seed/closed-form rules 创建，则可以在不接触退休 V3 future identities 的前提下形成新的
authored benchmark 候选。

### 1.3 范围外

- fixed fixture publication；
- artifact receipt/result/failure；
- mechanics evaluator 和 24 gates；
- source-freeze/Git-index repository projection；
- tracked selection/final；
- model/human/runtime/production evaluation。

## 二、权威 identities

```text
protocol commit = 4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d
protocol blob = e215d893ec2bcbbceb872c997cbcf2e3a01dd569
protocol anchor = 116eeacbf337356ea85bd632a12c90ebc1a87566
protocol anchor blob = f2c5976b3bae70e8ca64f05a0eb8b08b2065f4ea
correction commit = 3fc5b119688a5091c132d3576eeca3546f7cdccb
correction blob = ae79e775ce09ae25987db0be3a36c867b362e3ad
correction anchor = cf21ea2248e913395216329048fea317a0d0125d
correction anchor blob = fb6b101935b4117a80bc92307e22df54a87ddd63
V3 lifecycle audit = 14bdd04293745cd8a17751a1055a51cbb12d73cb
```

基础设施：

```text
canonical source/blob = 075976b... / 2daf593...
Git-index source/blob = ff2c9e3... / 8a0ac40...
conformance SHA-256/blob = 250e107... / 9f754a4...
```

## 三、实现结构

### 3.1 Immutable public types

Public dataclasses 全部 `frozen=True, slots=True`：

```text
VerifiedUpstreamContract
GroupStyleCard
ConversationContext
TargetContract
Candidate
FixtureCase
FixturePartition
```

Public API 顺序与 protocol 完全一致。Capability 必须是 exact dataclass，拒绝 forged/subclass/mapping。

### 3.2 Canonical boundary

Dataclass 内部使用 tuple 保持 immutable。Private `_json_tree()` 只在 canonical boundary 将 tuple 递归转换为
exact list；dict/list/scalar 按 exact type 处理，其他类型 fail closed。

所有 style card、context、target、candidate、partition 和 manifest 使用 sole canonical owner 的
domain-separated signatures。

### 3.3 Closed-form schedules

```text
AUTHORING_SEED = 2026072801
RANK_DOMAIN = language-mechanics-v4|authoring-v1
ordinal = group*12 + family
```

Length、concise operation、context topology 和 uncertainty 使用 SHA-256 rank permutation。Style difficulty
按 hard→medium→easy capacity-aware assignment；style axes 使用 exact cyclic rule。

没有 runtime RNG、Python hash、clock、environment、locale 或 result-aware assignment。

### 3.4 Topology

每 partition：

```text
120 cases
10 complete groups
40 nested sessions
12 families per group
4 sessions per group
3 cases per session
6 candidates per case
720 candidates
4 silence + 6 proactive speak
```

全 V4 in-memory bundle：

```text
360 cases / 30 groups / 120 sessions / 2160 candidates
```

### 3.5 Authored language banks

每 partition 包含六个 exact 120-item unique banks：

```text
topics
answers
supports
echoes
style_markers
contexts
```

Banks 由 disjoint partition themes、12 family contracts、120-marker product space 和 exact ordinal indexing
构造。Owner 不读取 predecessor source bank。

Candidate realization：

- V4_00：非简洁、无 style；
- V4_10：按 length band 简洁化；
- V4_01：非简洁 + correct group style；
- V4_11：简洁 + correct group style；
- V4_X：V4_11 semantic contract + same-band wrong-group markers；
- V4_M：V4_11 + exact one case-specific echo。

### 3.6 Context and typed-support preparation

每 case 三个 invented member turns，topology 为 direct/reply-chain-repair/multiparty-reference。Target 冻结
answer/support、reply act、addressee、search、persona、privacy、required/forbidden referents 和 length probes。

Concise fragment 不包含 support；one-sentence/short-explanation 精确包含一次。V4_00/V4_01 即使在
fragment-scheduled case 仍保留 support，为后续 typed applicability evaluator 提供对照。

### 3.7 Cross-partition isolation

Manifest 不只比较 digest 是否不同。Owner 为每个 partition 重算以下 exact item sets，并要求任意两分区
交集为空：

```text
candidate text
tokens
context fingerprints
profile fingerprints
semantic fingerprints
```

然后对排序去重后的集合生成 inventory digest。V4 aggregate hashes 也必须与已披露 V3 manifest/
development/selection/final hashes不相等。

## 四、测试覆盖

Exact positive allowlist：

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v4_fixture.py
```

Final result：

```text
20 passed in 5.77s
```

覆盖：

1. protocol/correction/lifecycle/canonical/index identities；
2. public API 与 15-code owner error order；
3. source 无 filesystem/CLI/runtime/predecessor capability；
4. SHA-256 rank deterministic full permutation；
5. exact schedule counts、capacity 和 axes；
6. 三分区 topology；
7. group/family/session/token linkage；
8. silence/search/confidence assignments；
9. three-turn context/referent/addressee linkage；
10. six-condition isolation、same-band wrong-group 和 exact-one mimicry；
11. length/typed-support observable contract；
12. six 120-item source banks；
13. raw inventory-set cross-partition disjointness；
14. manifest freshness witness/zero/false claims；
15. deterministic canonical render and bundle replay；
16. disclosed V3 artifact hash non-reuse；
17. synchronized topology/schedule/condition/privacy mutation rejection；
18. forged upstream/wrong partition rejection；
19. artifact tamper/missing-role rejection；
20. absence of mechanics/bootstrap/gate/advancement output。

## 五、保留的实现失败

### 5.1 Phase-17F2A canonical-container failure

首轮：

```text
4 passed, 4 failed, 11 errors in 0.63s
```

根因：slots dataclass tuples 未在 canonical boundary 转成 exact lists；hostile test 错用 `__dict__`。修复仅
增加 `_json_tree()` 和 `astuple()` test introspection，未改变 authored data。

### 5.2 Phase-17F2B digest-shape failure

第二个独立失败：

```text
4 passed, 4 failed, 12 errors in 0.58s
```

根因：40-hex commit/blob 与 64-hex SHA-256 共用长度 guard。修复拆分 exact 40/64 validation，并增加
literal identity assertion。

两个失败均发生在 pure in-memory admission/signing，fixed artifacts、publisher 和 predecessor reads 为零。

## 六、独立审查修正

20/20 首次通过后，静态审查发现“digest 不同”不足以证明 inventory set disjoint。实现因此在提交前升级为
逐项集合交集检查，并把 source banks 规范为每个 partition 六组各 120 unique items。相同白名单复测仍为：

```text
20 passed in 5.77s
```

这不是根据 mechanics result 调参；fixture owner 尚未计算任何 mechanics score。

## 七、Privacy、安全和 observability

- Inputs 全部 invented/sanitized；
- 无真实 chat、QQ ID、nickname、URL、prompt、secret 或 private path；
- visible aggregate 只含 topology、schedule、hash/digest、zero/false fields；
- source-bank literals 只存在于 authored fixture objects，不进入 aggregate manifest fields；
- predecessor read counts、external calls 和 evidence claims exact zero/false；
- source/test 不构造 fixed fixture path。

## 八、Rollback

提交前可删除 source/test/Phase-17F2 records。提交后 implementation commit 作为历史身份保留；如独立检查
发现语义问题，创建新 correction/implementation version，不 amend 或隐藏本次失败记录。

## 九、Known limitations

- 当前只证明 authored fixture construction mechanics；
- 未创建 fixed artifact，当前 in-memory bytes/hash 不是 publication identity；
- 人工作者可能受既有构念知识影响，不能声称抽象语义完全独立；
- 尚未运行 mechanics evaluator、24 gates、selection 或 final；
- pure owner 自身不能验证 repository HEAD/blob，后续 publisher 承担 source binding。

## 十、提交和下一门禁

Implementation commit 应包含：

```text
source
focused test
Phase-17F2 implementation record
Phase-17F2A failure record
Phase-17F2B failure record
Trellis context additions
```

提交后只授权创建 Phase-17F3 independent check record。Fixture implementation anchor、source freeze、
publisher 和 fixed artifact publication 继续未授权。

```text
implementation commit = pending
owner blob = pending
test blob = pending
```
