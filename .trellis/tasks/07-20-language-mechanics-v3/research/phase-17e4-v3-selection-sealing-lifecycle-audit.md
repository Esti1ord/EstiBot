# Phase-17E4 V3 selection sealing lifecycle audit

## 审计结论

Phase-17E current future-partition lifecycle 不能继续。

Phase-17E2A 的 broad verification 使用不完整负向 `--ignore` 列表，且没有 durable node-level transcript
证明遗漏的 future-partition reader 未被 collect 或 execute。因此，当前 v3 selection/final 身份的零访问状态
无法证明。

本审计作出不可逆判定：

```text
phase17d_development_evidence_valid = true
phase17e_protocol_history_valid = true
phase17e_pure_owner_implementation_valid = true

phase17e_current_future_partition_sealing_proven = false
phase17e_current_selection_identity_eligible = false
phase17e_current_final_identity_eligible = false
phase17e_current_future_identity_retired = true

phase17e_pure_owner_source_freeze_authorized = false
phase17e_publisher_implementation_authorized = false
phase17e_authorization_manifest_authorized = false
phase17e_tracked_selection_authorized = false
phase17e_final_authorized = false

fresh_versioned_protocol_drafting_authorized = true
fresh_partition_authoring_authorized = false
fresh_partition_access_authorized = false
```

“Sealing not proven”不等于证明 selection/final 已被读取。它表示在预注册的可信证据标准下，当前身份不再
具备作为未来分区的资格。

## 一、目标、假设和范围

### 1.1 目标

对 Phase-17E2A 不确定访问事件作出独立 lifecycle decision，明确哪些历史证据仍然有效、哪些能力必须
永久停止，以及后续是否可以提出一个真正新的 versioned future-partition 问题。

### 1.2 判定假设

本审计采用保守封存原则：

> Future-partition eligibility 要求有正面证据证明其未被观察；缺少已读取证据并不足以证明未读取。

如果一个 reader 可能已运行且没有 durable transcript 排除该可能性，当前 future identity 即失去 tracked
evidence 资格，即使 official publisher、receipt 和 tracked command 从未执行。

### 1.3 范围

本审计检查：

- Phase-17D development completion；
- Phase-17E protocol 与 anchor；
- Phase-17E pure owner source、test、commit 和 focused verification；
- Phase-17E2A verification-scope failure；
- Phase-17E3 positive-allowlist backend spec；
- current publisher/receipt/result/failure/authorization 状态；
- current selection/final identity 的后续资格。

本审计不：

- 构造、定位、stat、open、read、hash 或 decode current selection/final；
- 读取旧 v1/v2 sealed source/fixture banks；
- 运行 fixture/artifact/result/publication/lifecycle readers；
- 运行 broad pytest root；
- 实现 publisher 或 authorization manifest；
- 创建 fresh selection/final bytes；
- 执行模型、搜索、网络、QQ、runtime 或生产流量。

## 二、权威证据链

### 2.1 Phase-17D development evidence

Phase-17D 已由 completion audit 固定：

```text
development gates = 21 / 21
context continuity = 92 / 92
support = 31 typed N/A + 61 / 61 pass
legacy context = 61 / 92
legacy fragment = 0 / 31
selection/final operations = 0 / 0 for the fixed development transaction
```

固定身份：

| 对象 | 身份 |
|---|---|
| development evidence commit | `1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88` |
| backend spec commit | `3b0367b03ac346ac53179faadc8ea270a8ce2cb6` |
| completion audit commit | `399d243a52538a897e3098cdbfd1875e1f736624` |
| pure evaluator source | `7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954` |
| pure evaluator blob | `ba480fe6654636f0ffc81edc33f20399164ed127` |
| publisher source | `a5f7877292c3a010418228f29c08676165c9b335` |
| publisher blob | `5683dbd9bccb810f7c3503887d96d0913ba5ac94` |

本次 incident 发生在 Phase-17E pure-owner verification session，不会逆向改变已经提交的 Phase-17D fixed
development transaction 或其 authored mechanics 结果。

### 2.2 Phase-17E protocol and anchor

| 对象 | 身份 |
|---|---|
| tracked-selection protocol commit | `bf66c441eaf1983d748b7451e2817af8fe834b46` |
| protocol pre-anchor blob | `8dc7a498d6a231f728fe21057a6a6dff2be9147e` |
| protocol anchor commit | `8b6bc96d69747d110daad1161e6101fe3bdb84dc` |

协议历史仍然有效：它准确记录了原本计划的 capability topology、29 outer gates、receipt-first 顺序和停止
规则。但其 current future identities 已不再满足进入 tracked execution 的前提，因此协议不能继续执行。

### 2.3 Pure owner implementation

Pure owner implementation 已提交：

| 对象 | 身份 |
|---|---|
| implementation commit | `734f742251f7bc6082a6ebff0a61628bb0d1384e` |
| owner blob | `e751de9a78a257d6a20f0b2aa6014751820cb9f7` |
| test blob | `88bf67a148a14b7b46f9e36f59960c2f197ca9dc` |
| implementation record blob | `800437e449a2fb350c497dd15a1f43fbac40c594` |
| scope-failure record blob | `4b286d981c9b641ab6082404bec86b5097a1133c` |

Source capability 检查确认：

- 接受 caller-owned object/bytes；
- 无 `Path`、filesystem、CLI、repository、subprocess 或 fixed basename；
- 调用 base selection-binding evaluator 一次；
- base owner 负责两次内部 deterministic evaluation；
- 镜像 21 个 nested mechanics gates；
- 固定 31 个 zero-count keys 和 7 个 false-claim keys；
- 绑定 development evidence 与五类 symmetry digests；
- 拒绝 Phase-17D/Phase-16 spent sources；
- bytes entry 在四个 implementation anchor 为零时先报 `anchor_unpinned`。

本轮正向 allowlist 复核：

```text
tests/test_language_mechanics_v3_context_selection_study.py
  = 19 passed in 0.06s

py_compile qq_hermes_bridge/language_mechanics_v3_context_selection_study.py
  = exit 0
```

因此 pure algorithm implementation 可以作为历史实现保留。

### 2.4 Verification-scope failure

Phase-17E2A 权威分类：

```text
possible_unauthorized_v3_selection_read = true
possible_unauthorized_v3_final_read = true
possible_old_v1_v2_sealed_reader_execution = true
selection_access_zero_for_session = not_proven
final_access_zero_for_session = not_proven
repository_safe_result = invalid_and_discarded
tracked_selection_attempt_started = false
phase17e_receipt_created = false
phase17e_result_or_failure_created = false
publisher_executed = false
```

失效命令的 progress、pass、failure 和 elapsed time 全部不作为证据。

### 2.5 Phase-17E3 spec correction

Positive allowlist 规范已独立提交：

| 对象 | 身份 |
|---|---|
| spec update commit | `310609610c7724582a381c20a1f783700437ddb2` |
| quality-guidelines blob | `91526e120c17f432cd07f0584330eb6358a67701` |
| spec-update record blob | `dba3d82cdbcdacb2f00ed8b242024939020765e9` |

该规范明确要求：

- sealed verification 使用 reviewed positive allowlist；
- broad root + negative ignores 不能作为安全证明；
- 没有 durable transcript 时零访问不成立；
- 不得通过新 broad run 或 atime/stat 恢复历史零状态；
- pure code validity 与 session-level sealing 分离；
- 无法证明零访问时 retire current future identities。

## 三、发现与判定

### 3.1 Development evidence 保持有效

判定：`true`。

理由：Phase-17D transaction、receipt、result、source 和 audit 在 incident 之前已提交。Phase-17E broad
verification 的不确定访问不会改变 development result bytes，也没有产生新的 development official result。

边界：只能继续主张 deterministic authored development mechanics；不能据此主张 selection、model、human
或 production effect。

### 3.2 Phase-17E protocol history 保持有效

判定：`true`，仅作为历史协议。

理由：protocol/anchor 真实记录了当时被冻结的计划和门禁。后续 lifecycle failure 不会让历史协议消失。

边界：历史有效不等于当前可执行。Current future identities 失格后，该协议进入 stopped/superseded 状态。

### 3.3 Pure owner implementation 有效

判定：`true`，仅作为 invented-only pure implementation evidence。

理由：source/test blobs 已提交，focused allowlist 19/19，通过命名模块编译；代码无 fixed reader 或 publisher
能力。

边界：

- 不能把 source 内四个 zero anchor 改成当前实现身份；
- 不能为 current Phase-17E 进行 provenance freeze；
- 不能作为 current publisher 的 authorized mechanics source；
- 新协议如需复用其算法，必须明确决定是 pinned historical dependency 还是新 source identity；
- 不得静默继承 current selection binding、schema/domain 或 future bytes。

### 3.4 Current future-partition sealing 无法证明

判定：`false`。

理由：遗漏 reader 可能在 terminated broad process 中运行，且不存在 durable node transcript。没有官方
receipt 只能证明 protocol-level tracked attempt 未开始，不能证明其他测试进程未观察 fixture。

### 3.5 Current selection identity 不合格

判定：`false`。

Current v3 selection identity 不得用于：

- current 或 future tracked selection；
- publisher preflight；
- authorization manifest；
- source freeze；
- result/failure publication；
- fresh version fixture 的输入、模板、派生或对照 oracle。

### 3.6 Current final identity 不合格

判定：`false`。

即使没有 selection pass，final 本来就未授权；不确定 reader execution 又进一步使 current final identity
不能作为后续 conditional final 使用。

### 3.7 Current publisher 路线永久停止

以下能力对 current identities 永久为 false：

```text
pure-owner source freeze
publisher implementation
publisher source freeze
authorization manifest
selection locator/index projection/read
selection receipt/result/failure
conditional final protocol/access
```

不得以“没有 official receipt”为理由恢复。

### 3.8 Current artifacts 保留但不再承担未来证据

Current selection/final repository artifacts（如存在）必须：

- 保持不删除、不覆盖、不改写；
- 不再由 ordinary tests、future fixture authoring 或 tracked owners 读取；
- 只作为历史 repository state 存在；
- 不通过复制、改名、重新 canonicalize、重新 hash 或换 schema 包装成为 fresh identities。

本审计不检查其路径、存在性、大小、时间戳或内容。

## 四、生命周期状态机

### 4.1 原计划

```text
protocol
  -> anchor
  -> pure owner
  -> independent check
  -> implementation anchor/freeze
  -> publisher
  -> authorization manifest
  -> receipt-first tracked selection
  -> conditional final
```

### 4.2 实际状态

```text
protocol committed
  -> anchor committed
  -> pure owner committed
  -> focused pure checks passed
  -> broad verification scope failure
  -> zero access not proven
  -> current future identities retired
  -> publisher branch closed
```

### 4.3 合法后续分支

```text
retained history
  -> committed lifecycle audit
  -> new versioned protocol
  -> new schemas/domains/module/output identities
  -> genuinely fresh future partitions
  -> fixture freeze before evaluator/publisher
  -> reviewed positive allowlists only
```

## 五、Fresh-version 最低要求

本审计只授权起草 protocol，不授权 authoring。新 protocol 至少必须冻结：

### 5.1 新身份

- 新 version/schema/domain；
- 新 module 和 test identities；
- 新 receipt/result/failure names；
- 新 selection/final partition identities；
- 新 manifest 和 publication lifecycle；
- 新 source/anchor sequence。

### 5.2 真正新内容

Fresh selection/final 必须具有新的：

- text；
- tokens；
- templates/wording；
- semantic/context/profile fingerprints；
- canonical bytes；
- SHA-256 和 Git blob；
- schedule assignment。

禁止从 current v3 selection/final 读取、复制、改写或派生。

### 5.3 开发知识的允许复用

新 protocol 可以引用以下 committed aggregate knowledge：

- Phase-17D 21/21 development gate contract；
- 21-gate order；
- typed N/A algebra；
- non-compensatory hard invariants；
- five symmetry category definitions；
- Git-index positive conformance contract；
- Phase-17E3 positive-allowlist rule；
- content-safe failure taxonomy。

这些是 aggregate/spec knowledge，不是 future-partition content。

### 5.4 验证编排

新 protocol 必须在任何测试前冻结 positive allowlist：

- exact test file/node；
- reviewed transitive imports；
- filesystem/fixed-reader capability；
- allowed temporary/in-memory inputs；
- durable transcript format；
- intentionally deferred checks。

禁止用 broad suite 作为封存安全边界。

### 5.5 版本边界

为了避免“同名 identity 被悄悄替换”，新协议应优先使用显式新版本，而不是继续称为 current v3
selection/final。最终命名必须由 standalone protocol 冻结。

## 六、消融与研究意义

### 6.1 Capability separation 消融

当前事件形成一个自然消融：

- pure owner source 无 fixed capability；
- 但 broad verification process 可能导入独立 reader。

结论是：source-level purity 是必要条件，但不是 session-level sealing 的充分条件。

### 6.2 Negative ignore vs positive allowlist

失败路线：

```text
broad tests - known ignored readers
```

修正规则：

```text
exact reviewed safe targets only
```

这表明测试编排本身是研究能力模型的一部分，而不是普通工程附属项。

### 6.3 No-retry 的实际约束

如果允许“可能没读到，所以继续”，no-retry 会退化成主观判断。本审计选择放弃 current identities，使
sealed-evaluation 主张保持可证伪。

### 6.4 负结果保留

本研究保留：

- Phase-17C 13/14 false gate；
- Phase-17D unauthorized fixed-read failure；
- Phase-17E2A invalid broad verification；
- Phase-17E current future-identity retirement。

后期论文必须报告完整时间线，不能只展示 fresh version 的后续成功结果。

## 七、验证与证据范围

### 7.1 本审计采用的正向 allowlist

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v3_context_selection_study.py

./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v3_context_selection_study.py

git diff --check

python3 ./.trellis/scripts/task.py validate \
  .trellis/tasks/07-20-language-mechanics-v3
```

### 7.2 结果

```text
focused pure-owner = 19 passed in 0.06s
named-module py_compile = exit 0
Phase-17E3 pre-commit diff check = exit 0
Trellis implement/check = 74 / 74
broad test roots = 0
tracked commands = 0
new fixed readers = 0
```

### 7.3 未执行项

- repository-wide pytest；
- fixture authoring/artifact regressions；
- development artifact readers；
- current selection/final readers；
- historical v1/v2 sealed readers；
- publisher/preflight/tracked CLI；
- model/search/network/QQ/runtime tests。

这些未执行项不能被写成通过，也不是本 lifecycle decision 所需的证据。

## 八、隐私、安全和主张边界

### 8.1 隐私

本审计仅记录 source/commit/blob、aggregate gates、capability categories 和 content-free failure state。它不
包含 raw candidate/context/turn、group/session/speaker token、style marker、fact、prompt、URL、QQ 标识、
private path 或 bootstrap draw。

### 8.2 安全

本审计不读取 sealed data，也不以 path/stat/atime 推测历史访问。Current artifacts 不删除、不覆盖。

### 8.3 允许主张

- Pure owner implementation 的 invented-only focused tests 通过；
- Phase-17E tracked attempt 没有 protocol receipt，因此未正式开始；
- broad verification 使 current future zero-access 无法证明；
- current identities 已被 lifecycle retirement；
- fresh versioned protocol drafting 可以开始。

### 8.4 禁止主张

- Current selection/final 已确定被读取；
- Current selection/final 已确定未读取；
- Current tracked selection 得到 pass、false gate 或 execution failure；
- Pure owner 19/19 证明 selection mechanics 通过；
- Phase-17D development 21/21 等于 model/human/runtime success；
- Fresh partitions、publisher 或 tracked execution 已获授权。

## 九、回滚与不可逆边界

### 9.1 文档回滚

本审计提交前可以删除本文，不改变 Git 历史。但 Phase-17E2A failure 和 Phase-17E3 spec 已提交，删除草稿
不能恢复 current future sealing。

### 9.2 提交后

提交后如需纠正文书错误，应创建新 standalone correction，不得改写“zero access not proven”或重新授权
current identities。

### 9.3 不可逆事实

以下事实不能通过 revert 文档改变：

- broad command 曾在不完整 exclusion 下运行；
- durable node transcript 不存在；
- current zero-access proof 缺失；
- retrospective reader execution 不能恢复历史零状态。

## 十、最终授权矩阵

| 能力/证据 | 状态 | 说明 |
|---|---|---|
| Phase-17D fixed development evidence | 保留 | 21/21 authored mechanics |
| Phase-17E protocol/anchor history | 保留 | 历史协议，不再可执行 current identities |
| Phase-17E pure owner source/test | 保留 | invented-only implementation evidence |
| Pure-owner implementation anchor/freeze | 禁止 | 不能绑定 current future identity |
| Current v3 selection identity | 退休 | 不得作为 tracked evidence |
| Current v3 final identity | 退休 | 不得作为 conditional final |
| Current publisher implementation | 禁止 | branch permanently closed |
| Current authorization manifest | 禁止 | branch permanently closed |
| Current tracked selection | 禁止 | protocol attempt未开始但 identity失格 |
| Current final | 禁止 | selection未通过且 identity失格 |
| Fresh versioned protocol drafting | 允许 | 仅文档设计 |
| Fresh partition authoring | 未授权 | 等待 protocol commit/anchor |
| Fresh evaluator/publisher | 未授权 | 等待 fixture freeze 和独立门禁 |

## 十一、下一门禁

本审计应独立提交。提交后下一步为：

1. 同步论文创新档案，记录 current future-identity retirement；
2. 起草新版本 future-partition protocol；
3. 明确是否需要新 Trellis task 或修订当前 PRD/Definition of Done；
4. 冻结新 version/schema/domain/module/artifact identities；
5. 在 protocol/anchor 提交前保持 fresh partition authoring、publisher 和 tracked execution 全部未授权。

本审计提交身份待提交后由后续 anchor/record 固定：

```text
lifecycle audit commit = pending
lifecycle audit blob = pending
```
