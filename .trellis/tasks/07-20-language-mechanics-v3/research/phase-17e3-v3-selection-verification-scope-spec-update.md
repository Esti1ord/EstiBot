# Phase-17E3 V3 selection verification-scope backend spec update

## 阶段结论

Phase-17E2A 暴露的是验证编排边界失效：一条 broad pytest 命令依赖不完整的负向 `--ignore` 列表，因而
无法证明当前 v3 selection/final 在该 session 中保持零访问。

本阶段将该事故提升为后端长期规范：

```text
sealed verification = reviewed positive allowlist
broad root + negative ignores = insufficient and forbidden as safety proof
possible reader execution without durable transcript = zero access not proven
uncertain broad result = discarded
pure invented-only implementation = may be retained
current future identities = not preserved by pure-code safety
publisher/source freeze/manifest/tracked execution = unauthorized
```

本阶段不读取、定位、stat、open、hash、decode 或执行任何 selection/final fixture、result、receipt、failure 或
publisher。

## 一、目标、假设与范围

### 1.1 目标

把 Phase-17E2A 的局部失败转化为可复用的 repository quality contract，使后续 sealed-partition 阶段不再
依赖不断增长且容易遗漏的负向排除列表。

### 1.2 假设

正向 allowlist 能把验证能力变成一个有限、可审核的集合。与之相比，broad suite 加负向 ignore 只能说明
已知 reader 被排除，不能证明未知或新增 reader 不会在 collection/execution 中获得未来分区能力。

### 1.3 范围

本阶段只修改：

- `.trellis/spec/backend/quality-guidelines.md`；
- 本 standalone research record。

本阶段不修改：

- pure selection owner 或其 tests；
- fixture、manifest、development、selection、final bytes；
- publisher、authorization manifest、source-freeze constant；
- receipt、result、failure 或 artifact regression；
- runtime prompt、模型、搜索、QQ、网络或生产代码。

## 二、权威基线

基线 HEAD：

```text
734f742251f7bc6082a6ebff0a61628bb0d1384e
```

权威失败记录：

```text
.trellis/tasks/07-20-language-mechanics-v3/research/
phase-17e2a-v3-selection-verification-scope-execution-failure.md
```

失败记录已经固定：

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

规范修改前 blob：

```text
e24f753ffc10af211605a43e10f2f635eacad6d4
```

规范修改后未提交 blob：

```text
91526e120c17f432cd07f0584330eb6358a67701
```

提交后应以 Git 中实际 blob/commit 回填，不能把未提交 blob 当作 provenance anchor。

## 三、根因分析

### 3.1 负向列表不是封闭世界

负向 ignore list 隐含假设“所有危险 reader 已知且被列出”。该假设会随研究阶段推进失效：

- fixture reader 增加；
- historical lifecycle reader 增加；
- result/artifact regression 增加；
- pytest collection 可能导入模块；
- 一个遗漏文件即可破坏 session-level zero-access proof。

### 3.2 Intended target safety 不能代表 process safety

新 pure owner test 自身为 invented-only，并不意味着同一 broad process 中的其他测试没有 fixed-reader
capability。Source-level purity 只能证明目标文件，不足以证明整个 process 的 collection/execution 边界。

### 3.3 缺少输出不是未执行证据

Quiet pytest、提前终止、没有最后 node、没有官方 receipt，都不能证明一个 reader 没有运行。只有预先
建立的 durable node-level transcript 才可能支持更强判断；当前事故没有该证据。

### 3.4 不能通过更多读取恢复历史零状态

新的 broad run、fixture atime/stat、额外 reader 或事后 import tracing 都无法证明此前没有观察。它们反而
可能新增访问，因此被明确禁止作为 retrospective proof。

## 四、规范改动

在 backend quality guidelines 的 Phase-17D evidence contract 后新增：

```text
### 3E. Sealed-partition verification scope and positive allowlists
```

### 4.1 Positive allowlist 是访问边界

Sealed phase 的命令必须列出 exact test files 或 exact test nodes，并在运行前审核其 transitive imports 和
runtime capability。

Allowlist 不只是性能优化，而是研究访问合同的一部分。

### 4.2 Broad root + negative ignore 不得作为安全证明

以下模式在 sealed phase 不能用于证明 repository-safe：

```text
pytest tests --ignore=A --ignore=B ...
```

即便排除项很多，也不能证明遗漏项没有 future-reader capability。

### 4.3 运行前记录与物化

阶段文档必须在命令执行前记录：

- exact allowlisted command；
- 每个成员为何对当前阶段安全；
- 哪些检查被有意留待后续阶段；
- generated allowlist 的物化内容。

运行时 discovery 不得扩大集合。

### 4.4 不确定访问的证据处理

如果 future reader 可能被 collect/execute 且无 durable transcript：

- selection/final zero access 判为 not proven；
- 整次 broad run 的 pass/fail/progress/timing 作废；
- 不计入 repository-safe；
- 不计入 authorization；
- 不计入论文效果或可信执行主张。

### 4.5 Pure code 与 session sealing 分离

通过 exact invented-only allowlist 独立验证的 pure code 可以保留；但这不能恢复 current selection/final
identity 的 sealing，也不能授权 publisher、source freeze、manifest、locator 或 tracked execution。

### 4.6 Future identity retirement

Lifecycle audit 无法证明零访问时：

- current future identities 必须 retire；
- continuation 使用新的 versioned protocol；
- selection/final 必须具有真正新的身份；
- 禁止复制、改名或仅重新 hash possibly observed bytes。

## 五、验证矩阵

| 场景 | 规范结果 |
|---|---|
| Broad test root + negative ignores | 计划无效，不执行或不采用结果 |
| Positive allowlist 含未审查 transitive reader | 运行前移除；否则 zero access not proven |
| Future reader 可能运行且无 durable transcript | 作废结果，current future identity 不合格 |
| Pure owner focused test 安全但同 process 其他 reader 不确定 | 保留 focused 结论，不保留 session sealing |
| 提议以新 broad run 证明旧 run 未读取 | 禁止 |
| Lifecycle audit 无法证明零访问 | retire current identities，创建 fresh version |

## 六、本阶段允许的检查

本阶段正向允许：

```text
git diff --check
python3 ./.trellis/scripts/task.py validate .trellis/tasks/07-20-language-mechanics-v3
documentation text/heading consistency checks
exact diff/blob inspection for the changed spec and this record
```

本阶段不运行：

```text
pytest tests
any broad pytest root
fixture/artifact/result/publication/lifecycle readers
current v3 selection/final tests
old v1/v2 sealed readers
publisher or tracked CLI
```

在后续 pure-owner verification 中，只允许明确审核后的：

```text
tests/test_language_mechanics_v3_context_selection_study.py
py_compile qq_hermes_bridge/language_mechanics_v3_context_selection_study.py
documentation/Trellis/diff checks
```

该 allowlist 是否继续适用于 fresh-version protocol，必须由新协议重新确认，不能自动继承。

## 七、隐私、安全、可观察性与回滚

### 7.1 隐私

本规范和记录仅包含 content-safe capability 类别、固定错误分类、公开源码路径与 aggregate 状态，不包含
raw chat、candidate、turn、token、style marker、prompt、URL、QQ ID、private path 或 fixture content。

### 7.2 安全

本阶段没有固定数据访问能力。它不运行 reader，也不以 stat/atime 推测历史访问。

### 7.3 可观察性

后续安全运行必须持久保存 exact allowlist 和必要的 node-level transcript。没有 transcript 时，不能从
quiet progress 反推执行集合。

### 7.4 回滚

规范更新若被拒绝，可单独恢复修改前 blob：

```text
e24f753ffc10af211605a43e10f2f635eacad6d4
```

回滚规范不能改变 Phase-17E2A 已发生的不确定访问事实，也不能恢复 current future identity。

## 八、结果与限制

本阶段完成后可主张：

- selection-safe verification 的项目规范已从 negative exclusions 转为 positive allowlist；
- uncertain reader execution 的证据处理和 future identity retirement 已被编码；
- pure-code validity 与 session-level sealing 被明确区分。

本阶段不能主张：

- current v3 selection/final 未被读取；
- current v3 selection/final 已被读取；
- repository-wide suite 已通过；
- tracked selection 已开始；
- publisher、manifest 或 fresh partitions 已获授权。

## 九、本轮正向白名单验证结果

在不运行任何 broad root、fixture reader、artifact reader、publisher 或 tracked CLI 的前提下，本轮执行：

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v3_context_selection_study.py

./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v3_context_selection_study.py

git diff --check

python3 ./.trellis/scripts/task.py validate \
  .trellis/tasks/07-20-language-mechanics-v3
```

结果：

```text
focused pure-owner allowlist = 19 passed in 0.06s
named-module py_compile = exit 0
git diff --check = exit 0, no findings
Trellis implement context = 74 valid
Trellis check context = 74 valid
broad pytest roots = 0
fixture/artifact/result/publication readers = 0 newly authorized or executed
publisher/tracked CLI = 0
```

已提交 pure-owner 身份：

| 对象 | 身份 |
|---|---|
| implementation commit | `734f742251f7bc6082a6ebff0a61628bb0d1384e` |
| owner blob | `e751de9a78a257d6a20f0b2aa6014751820cb9f7` |
| test blob | `88bf67a148a14b7b46f9e36f59960c2f197ca9dc` |
| implementation record blob | `800437e449a2fb350c497dd15a1f43fbac40c594` |
| scope-failure record blob | `4b286d981c9b641ab6082404bec86b5097a1133c` |

这些结果证明 pure owner 的 invented-only 实现仍可保留，但不证明 Phase-17E2A broad process 未观察未来
分区，也不授权把 source 内四个 zero anchor 常量改为当前实现身份。

## 十、提交与下一门禁

本 spec update 应独立提交，并在提交后回填：

```text
spec update commit = pending
quality-guidelines blob = pending
record blob = pending
```

下一步只能创建独立 lifecycle audit。Audit 必须决定：

```text
pure_owner_implementation_valid
phase17e_future_partition_sealing_proven
current_v3_selection_final_eligible
publisher_source_freeze_manifest_authorized
fresh_versioned_future_partition_protocol_authorized
```

在 audit 提交前，不得开始 current publisher、source freeze、authorization manifest 或 tracked selection。
