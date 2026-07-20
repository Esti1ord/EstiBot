# Phase-17B3 V3 Fixture Owner 独立路径检查记录

## 检查结论

Phase-17B fixture owner 已满足 distinct implementation commit 前的结构、消融、隐私、静态能力和临时
publication 检查门禁。

本记录中的“独立”指检查逻辑与 owner 私有 construction/validation 路径分离：新增 oracle 只消费
canonical partition、manifest 和 receipt bytes，独立重算 topology、context derivation、candidate isolation、
hash/blob 和 receipt chain。它不代表外部团队复现，也不代表真人或生产效果验证。

检查结果：

```text
fixture_owner_implementation_commit_authorized = true
implementation_documentation_anchor_authorized = false
source_freeze_authorized = false
fixed_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

只有 distinct implementation commit 和后续 documentation anchor 完成后，才可进入 constants-only source
freeze。

## 检查对象

协议与修正：

```text
.trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17b-v3-group-style-fixture-authoring-protocol.md
  phase-17b1-v3-fixture-context-schema-protocol-correction.md
```

实现、测试与实施记录：

```text
qq_hermes_bridge/language_mechanics_v3_fixture.py
tests/test_language_mechanics_v3_fixture.py
.trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17b-v3-fixture-owner-implementation.md
```

上游 public evidence：

```text
tests/fixtures/language_mechanics_v3_git_index_conformance.json
```

检查未读取 v1/v2 fixture/source banks、fixed v3 future partitions、真实 Git index、聊天、prompt、搜索结果
或 runtime state。

## 独立检查方法

### 1. Canonical payload oracle

新增 focused test：

```text
test_independent_payload_oracle_recomputes_topology_context_and_ablations
```

该 test 不调用以下 owner 私有 helpers：

```text
_context
_target_and_candidates
_validate_context
_validate_case
_validate_partition_structure
_inventory
_cross_partition_isolation
_build_manifest_unchecked
```

它直接对 `render_bundle` 产生的 canonical bytes 使用唯一 canonical owner 解码，并独立检查：

- partition root exact keys 与 domain signature；
- 8 groups、每群 3 sessions、每 session 4 cases、总计 96 cases；
- condition order 精确为 L00/L10/L01/L11/LX/LM；
- 每群十二 family 顺序；
- current turn、member-only authorship、reserved bot token；
- direct/reply-chain/multiparty reply-to 与 anchor cardinality；
- required/forbidden referent 的集合运算；
- target/candidate addressee、fact、search、persona、privacy 和 referent parity；
- silence 六候选 exact empty；
- L00/L10 style absence；
- L01/L11/LM correct-group binding；
- LX wrong-group binding 和 confidence-band parity；
- LM exact echo suffix 与 normalized L11 equality；
- LX normalized L11 equality；
- 4 silence cases；
- manifest byte count、SHA-256、独立 Git blob framing 与 replay signature；
- text/token/template/wording/semantic/profile/context 七类跨分区 exact zero overlap。

Git blob 由 test 内独立实现标准 `blob <size>\0<data>` framing，没有调用 owner `_git_blob`。

### 2. Receipt line oracle

新增 test helper：

```text
_independent_receipt_oracle
```

它不调用 `validate_receipt_bytes`，而是逐行：

1. canonical decode/replay；
2. 检查 exact root keys；
3. 重算连续 sequence；
4. 重算 previous exact line SHA-256；
5. 删除 event hash/signature 字段后重算 event payload SHA-256；
6. 用 receipt-specific domain 和 `event_signature` field 重算 domain signature；
7. 与 owner validator 的完整 event tuple 做 exact equality。

成功临时发布结果为 11 行，以 `result_committed` 终止。Independent oracle 与 owner validator 输出完全
相同。

### 3. Hostile publication matrix

临时 invented directories 覆盖：

| Hostile family | Expected retained behavior | Result |
|---|---|---|
| preexisting receipt/target | receipt 前 `output_state`，不创建 failure | PASS |
| symlinked parent | receipt 前拒绝，真实目标目录保持空 | PASS |
| symlink/hardlink target | receipt 前拒绝，不跟随目标 | PASS |
| target appears after intent | `O_EXCL` 拒绝，receipt/failure/partial target 保留 | PASS |
| short writes | write loop 完整发布 | PASS |
| write failure | partial target + `attempt_failed` + signed failure | PASS |
| fsync failure | 无 valid result，durability 状态保留 | PASS |
| read-back mismatch | 不记录 target published | PASS |
| wrong mode/link count | fail closed，保留 partial evidence | PASS |
| receipt append/fsync failure | 不伪造成功；可验证前缀或 partial receipt 保留 | PASS |
| result read-back/commit failure | canonical result 仍是 uncommitted partial | PASS |
| sequence-0 fsync failure | 只保留 partial receipt，不创建 failure | PASS |
| reporting error after commit | `result_committed` 后仍为 success | PASS |
| retry | 返回 `output_state`，全部 retained bytes 不变 | PASS |
| duplicate/reorder/truncate/tamper | receipt 或 chain failure | PASS |

Source static scan确认没有 `os.unlink`、`os.rename` 或 `os.replace`，因此失败路径没有清理、覆盖或
rename-away 逻辑。

## 协议逐项审计

| Gate | Authoritative evidence | Decision |
|---|---|---|
| 上游 Phase-17A identity exact | exact size/hash/blob/signature/owner replay capability tests | PASS |
| Public API 与 error order | constants/static tests | PASS |
| Frozen/slotted/exact types | constructor、subclass、copy/pickle、deep-freeze tests | PASS |
| 96/8/24/576 topology | owner validation + independent payload oracle | PASS |
| 288/24/72/1728 total topology | manifest contract + three-partition checks | PASS |
| 12 family completeness | per-group independent sequence check | PASS |
| Six-condition order | public bytes independent check | PASS |
| LX group mismatch isolation | normalized candidate oracle + derangement checks | PASS |
| LM echo isolation | normalized candidate oracle + unique/digest/absence checks | PASS |
| Style-card confidence budget | card/axis/schedule checks | PASS |
| Wrong-group same-band bijection | owner and independent payload checks | PASS |
| Actual three-turn context | reply/mention/anchor/addressee/referent checks | PASS |
| Root-label tamper resistance | expected-context reconstruction hostile tests | PASS |
| Content-derived schedules | exact probe/axis/search checks | PASS |
| Cross-partition isolation | seven independent inventory intersections | PASS |
| Canonical partition/manifest | expected-byte and domain-signature replay | PASS |
| Manifest deep reconstruction | hostile manifest exact-equality test | PASS |
| Aggregate privacy | zero/false schema and serialized-content scans | PASS |
| Static offline ownership | AST/import/forbidden-owner scan | PASS |
| Durable receipt chain | owner validator + independent line oracle | PASS |
| Receipt-first/no-replace | event order、target absence、O_EXCL hostile tests | PASS |
| Partial failure retention | signed failure and unchanged retry bytes | PASS |
| Fixed paths absent | lexical file/symlink absence command | PASS |
| Evaluator capability absent | no metric/contrast/bootstrap/evaluator owner import or call | PASS |

## Verification ledger

### Focused Phase-17B

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v3_fixture.py
```

Result：

```text
32 passed in 13.39s
```

### Repository-safe

精确保留两个 sealed reader ignores、四个 Phase-16 spent assertions deselects 和四个 Phase-17A obsolete
zero-anchor deselects。

Result：

```text
2321 passed, 8 deselected in 169.85s
```

相对 Phase-17A completion baseline `2289 passed, 8 deselected`，新增 32 项全部为 Phase-17B focused
tests；既有 live tests 无失败。

### Additional checks

```text
py_compile owner/test = exit 0
documentation consistency = 6 passed
Trellis context = implement 16 / check 16 valid
git diff --check = no finding
fixed v3 publication paths = all absent
```

## 检查中保留的限制

1. 本检查验证的是 authored fixture mechanics，不是 evaluator score 或 language effect；
2. independent oracle 与 owner test 仍属于同一代码仓库，不是外部团队 replication；
3. temporary publication 使用 invented directory，不等于固定路径 publication 已执行；
4. source identities 尚未提交/锚定，当前 dry-run byte counts 不是 frozen artifact identities；
5. 没有模型、真人、真实群、运行时、搜索或生产 evidence；
6. fixed selection/final 仍不存在，不能读取或推断其 future evidence outcome。

## Findings disposition

本检查没有发现阻断 distinct implementation commit 的未解决结构或 publication bug。

此前发现的 canonical tuple leakage、16 项跨分区词面重合、manifest 空重建、authoritative identity 越界、
preflight error misclassification 和 result durability overstatement 均已有 focused regression。

## 下一授权

本记录完成后允许：

1. stage 仅 Phase-17B source、focused test、implementation record、check record 及同任务文档；
2. 形成 distinct implementation commit；
3. 计算该 commit 下 owner/test/records Git blobs；
4. 以 documentation-only commit 回填 implementation identities；
5. 再进行 constants-only source freeze。

本记录不允许：

- 创建任何固定 fixture/receipt/result/failure；
- 修改 protocol、schema、conditions、banks、schedules 或 publication state machine 后直接 source-freeze；
- 实现 evaluator 或读取 future selection/final；
- 把 temporary mechanics pass 写成 language effect pass。
