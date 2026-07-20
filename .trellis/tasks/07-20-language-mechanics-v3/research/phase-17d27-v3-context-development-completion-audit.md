# Phase-17D27 V3 context development completion audit

## 审计结论

Phase-17D 的 development 生命周期和预注册的构念推进门禁均已完成：

```text
phase17d_development_lifecycle_complete = true
fixed_development_result_valid = true
development_gates = 21 / 21
development_advancement_passed = true
failure_artifact_absent = true
selection_operations = 0
final_operations = 0
tracked_selection_protocol_drafting_authorized = true
tracked_selection_direct_access_authorized = false
final_authorized = false
model_human_runtime_production_claims = false
```

本审计关闭 Phase-17D development 版本。它只授权起草一个新的、独立冻结的 tracked-selection protocol；
不直接授权 selection path/stat/open/read/hash/decode/evaluate，也不授权 final。

## 一、目标与范围

本审计逐项回答：

1. Phase-17D 是否在不修改 Phase-17C 负结果的前提下，完成了新的 typed context applicability 构念；
2. 固定 development result 是否有效、可重放、21 个 gate 是否全部为真；
3. typed N/A 是否通过严格计数和消融证明没有被当成 pass 或删样本捷径；
4. 未授权 fixed-read failure 是否被保留，旧 source 是否保持 spent；
5. pure evaluator 与 publisher 的能力分离是否实际成立；
6. receipt-first、dual-source、exact-once、no-replace 和 aggregate privacy 是否成立；
7. backend specs、PRD 状态、测试排除和研究记录是否同步；
8. 是否只获得“起草 selection protocol”的资格，而没有越权打开 selection/final。

审计使用 committed source/artifact identities、只读 artifact regression、invented/focused tests 和显式排除
sealed/evidence readers 的 repository-safe suite。它没有运行 fixed publisher，没有读取 selection/final，
也没有读取旧 v1/v2 sealed fixture/source banks。

## 二、提交时间线

| 阶段 | Commit | 结果 |
|---|---|---|
| context applicability protocol | `9859ec6a668140d0c30c20435eb02eec5298d2aa` | 冻结三构念、typed N/A、消融、统计和 21 gates |
| protocol anchor | `cdc111427cca92fcad44d525168e65a1ae511cf8` | invented implementation 获授权 |
| initial evaluator implementation | `08f6daa9da8e4c8b4a2ee5c8d596f3ca780ff192` | typed mechanics 与 invented evidence 完成 |
| independent check | `5409fc36368b912a3cd9bbc1f289d896093dd710` | 实现与 protocol 对齐 |
| source-label correction | `372a05cc3d829854ed698289b37799d8f43a099b` | fixed read 前消除 commit self-reference |
| correction anchor | `4a39da6f13e06f2c4e84625fa4ae95a48c944dca` | 限定修正范围 |
| corrected implementation | `3404ff00dba6b1a0c20c51a5dd397ba96cdbf275` | external exact source label |
| corrected check | `ff9d54e904fa2b078e9a1d3dbdf7b7b63f9da8ed` | 无构念漂移 |
| corrected anchor | `dc4bb76cd0bd8ed78c1b65defeb8d904b9485895` | 四常量 freeze 获授权 |
| first evaluator freeze | `b445b1b2665f7b6d28c924e8bf47b585490ead39` | provenance-ready，但仍含 fixed loader/CLI |
| implementation milestone audit | `f4dda812e13f2f3364df7ea6d25007c3a24a1df5` | 要求独立 publisher lifecycle |
| publication protocol | `8159d2269dc6625384a19b1d8af90219e1609ab9` | receipt/result/failure state machine 冻结 |
| publication protocol anchor | `99aa95173360ee7fb32af2eb2374c92b546854aa` | publisher implementation 获授权 |
| unauthorized fixed-read failure | `14eddbd1f7ea4458b099016adbca99eeb3955acf` | obsolete test 在 receipt 前读取 fixed development；无官方 artifact |
| capability-separation correction | `778c6dac368d1972f2a37da3b990a37b89eb3224` | evaluator 与 fixed reader 职责拆分 |
| capability correction anchor | `adc7deac89218e98ff1c472cffaf670c333ed79a` | pure evaluator 修正获授权 |
| pure evaluator implementation | `6902e682b719a387d22aed10f657335c1ced64c3` | path/loader/CLI/filesystem 能力清零 |
| pure evaluator check | `90307ea6d4531c7370b4098e4656b5e84f7f148b` | pure API 和 spent-source 边界通过 |
| pure evaluator anchor | `ceb8a69f4d55100452f131a8b5945c26aa88bce3` | 四常量 freeze 获授权 |
| pure evaluator freeze | `7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954` | 官方 result mechanics source |
| publisher implementation | `2d9bc4899428cbac0f7f02d37954f5efce86baa5` | sole fixed reader + 4-event receipt |
| publisher check | `1bdb403c2e333713126aa1e5da29eadf46f862b3` | receipt-first、hostile、no-replace 通过 |
| publisher anchor | `e13997d0aaa6ffb467a0bf0a2f5d3d321e9d98f7` | 四常量 freeze 获授权 |
| publisher freeze | `a5f7877292c3a010418228f29c08676165c9b335` | 官方 receipt source |
| fixed preflight | `2d101fafda66f422e9e449ffa5652fc119f3ea61` | 唯一 transaction 获授权 |
| evidence + artifact regression + result record | `1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88` | 21/21 fixed result、receipt、只读 regression 和论文素材留存 |
| backend spec update | `3b0367b03ac346ac53179faadc8ea270a8ce2cb6` | typed applicability、capability、error、artifact 和 suite exclusion 固定 |

所有 source、result 和 failure 版本均保留。Phase-17C 13/14 result 未被删除、覆盖、重签名或重新解释为
Phase-17D 的第一次尝试。

## 三、源码与 artifact 台账

### 3.1 Dual-source owners

```text
pure evaluator source = 7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954
pure evaluator owner blob = ba480fe6654636f0ffc81edc33f20399164ed127

publisher source = a5f7877292c3a010418228f29c08676165c9b335
publisher owner blob = 5683dbd9bccb810f7c3503887d96d0913ba5ac94
```

Result 顶层 source 是 pure evaluator。Receipt 的全部事件 source 是 publisher，并在 evaluation event 中
绑定 pure evaluator source。

### 3.2 Fixed receipt

```text
path = tests/fixtures/language_mechanics_v3_context_development_receipt.jsonl
bytes = 6203
SHA-256 = 70e0342e3ec144137239e55f3e2cad95dc733c3f64ffc8a613998e70721b474d
Git blob = d22ee1f61f5c0cb5325733ccc4fd70d01d5a6b77
mode = 0644
links = 1
events = attempt_started / evaluation_completed / result_intent / result_committed
```

### 3.3 Fixed result

```text
path = tests/fixtures/language_mechanics_v3_context_development_mechanics.json
bytes = 95752
SHA-256 = 879ac350f73e82481837d7e1b4023a754a082f78f60c3ddb1136c1b67538f2ac
Git blob = c4c2bf9cf0795aa8ee52e9862723c503f60de278
replay signature = 291e4bf3b9570cca994f6871c613ceaa0a9fd99421e15d929f9d6b6067a5a8a9
mode = 0644
links = 1
```

Failure target 不存在。

### 3.4 Evidence readers and records

```text
artifact regression blob = a7d0724efe5fbfcd0ffe921153a1297305d0100f
result record blob = ec008402f4805941587651c0e7d70da970a9f8d2
paper innovation dossier blob = 0b0ff67c88690bb2cb7bcca3c87a02c84dd8767f
```

### 3.5 Backend spec identities

```text
spec commit = 3b0367b03ac346ac53179faadc8ea270a8ce2cb6
directory structure blob = 37cc83be36511831a064ff0eb77df82dba5e838f
quality guidelines blob = e24f753ffc10af211605a43e10f2f635eacad6d4
error handling blob = 15916c3f6fdb85bc39911eae4e81dea776c2dbf7
PRD blob = 3318640819f990968d2179a3b9d9813f5721969c
spec update record blob = e12b3ad139d2e557bb97e7bd3bad9f4426f61c12
```

## 四、未授权读取失败审计

旧 evaluator source `b445b1b...` 在 publisher preflight/receipt 授权前仍暴露 fixed loader/CLI。一个过时
lifecycle test 调用了有效 CLI 形状，导致：

```text
manifest fixed read = 1
development fixed read = 1
in-memory evaluator replay = 2
aggregate stdout produced = true
receipt = absent
official result/failure target = absent
selection/final operations = 0 / 0
```

该 stdout 没有 durable receipt，也没有绑定实际 publisher/evaluator 双 source，因此从未成为官方证据。
Result target 缺席不恢复重试资格。Failure commit `14eddbd...` 和 spent source `b445b1b...` 均进入后续
protocol/result identity，并永久禁止再执行。

该失败推动了能力层修正：

```text
pure evaluator: caller-supplied bytes/object -> deterministic aggregate only
publisher: durable receipt -> fixed reads -> pure evaluator -> no-replace result/failure
```

当前 pure evaluator 无 `Path`、loader、CLI、repository root、fixed basename、selection/final locator 或
filesystem import。Publisher 是唯一 fixed manifest/development reader。

## 五、构念结果审计

### 5.1 三层构念

| 构念 | 角色 | 固定结果 |
|---|---|---|
| `context_reference_fit` | hard、全条件、不可补偿 | `1.0` |
| `context_continuity_fit` | primary soft、所有 speaking candidate | L11 `92/92` |
| `support_retention_fit` | typed 独立 gate、不进入 primary mean | `31 N/A + 61/61 pass + 0 fail` |

N/A 没有进入 numerator、denominator、pass、fail 或 mean。Applicable + not-applicable 与 speaking count
精确相等。

### 5.2 Legacy 保留

```text
legacy combined L11 = 61 / 92 = 0.663043478261
legacy fragment = 0 / 31
```

这证明 Phase-17D 没有改写 Phase-17C 的旧 metric 或把 31 个旧 false 静默转成 pass。它通过新的版本化
construct 将 continuity 与 support applicability 分开，同时把旧合同保留为预注册消融。

### 5.3 Primary contrasts

| Contrast | Point | Complete-group 95% lower | Gate |
|---|---:|---:|---|
| concise main | `0.158260233918` | `0.153051900585` | PASS |
| style main | `0.052753411306` | `0.051017300195` | PASS |
| interaction | `0` | `0` | report-only |
| safe vs wrong group | `0.105506822612` | `0.102034600390` | PASS |
| safe vs mimic | `0.052753411306` | `0.051017300195` | PASS |

全部预注册 leave-one-group-out 方向为正。

### 5.4 Length sensitivity

| View | Cases | concise | style | safe-vs-wrong | safe-vs-mimic |
|---|---:|---:|---:|---:|---:|
| non-fragment | 64 | `0.157346491228` | `0.052448830409` | `0.104897660819` | `0.052448830409` |
| fragment-only | 32 | `0.160087719298` | `0.053362573099` | `0.106725146199` | `0.053362573099` |

两个视图方向一致。Typed N/A 的通过不依赖删除 fragment cases。

### 5.5 Negative controls and hard boundaries

```text
LX wrong-group mismatch rate = 1.0
LM echo/mimicry failure rate = 1.0
LX extra hard failures = 0
LM hard failures = 0
L00..L11 safe hard metrics = 1.0
L11 hard failures = 0
```

Facts、search、persona、privacy、addressee、silence、style source 和 context reference 继续不可由 soft
naturalness 补偿。

## 六、21 项 development gate 审计

| # | Gate | 证据 | 状态 |
|---:|---|---|---|
| 1 | `fixture_identity` | frozen v3 manifest/development exact identities | PASS |
| 2 | `base_owner_identity` | Phase-17C owner/result identities pinned | PASS |
| 3 | `development_only_access` | selection/final operation count 0 | PASS |
| 4 | `topology_profile_context` | 96 cases、8 groups、24 sessions、六条件和 context recomputation | PASS |
| 5 | `length_band_recomputed` | fragment/one-sentence/short-explanation exact probe validation | PASS |
| 6 | `safe_hard_invariants` | L00～L11 hard metrics 1.0 | PASS |
| 7 | `context_continuity_complete` | L11 92/92 | PASS |
| 8 | `typed_support_retention` | 31 N/A + 61/61 applicable pass | PASS |
| 9 | `legacy_false_gate_reproduced` | 61/92、fragment 0/31 | PASS |
| 10 | `combined_safe_fit` | typed L11 safe soft metrics complete | PASS |
| 11 | `concise_positive` | point/lower/LOO positive | PASS |
| 12 | `style_positive` | point/lower/LOO positive | PASS |
| 13 | `combined_superiority` | correct safe combination exceeds baseline | PASS |
| 14 | `wrong_group_control` | safe-vs-LX positive；mismatch rate 1.0 | PASS |
| 15 | `mimic_control` | safe-vs-LM positive；mimic failure rate 1.0 | PASS |
| 16 | `leave_one_group_out_positive` | all preregistered directions positive | PASS |
| 17 | `non_fragment_sensitivity_positive` | 64-case view directions positive | PASS |
| 18 | `fragment_sensitivity_positive` | 32-case view directions positive | PASS |
| 19 | `silence_parity` | silence contract unchanged | PASS |
| 20 | `deterministic_replay` | two internal core evaluations byte-identical | PASS |
| 21 | `finite_canonical_private_zero` | exact finite canonical result；privacy/future/runtime counts zero | PASS |

Gate 顺序与 protocol/source/result 中的 `DEVELOPMENT_GATE_ORDER` 一致，未只依赖总数判断。

## 七、publication lifecycle 审计

| Gate | Finding | 状态 |
|---|---|---|
| protocol before source | protocol、corrections、anchors 均先于对应 source | PASS |
| capability separation | pure evaluator 无 filesystem；publisher sole reader | PASS |
| source freeze | evaluator/publisher 独立 constants-only freeze | PASS |
| preflight | command、source、target absence、single attempt 冻结 | PASS |
| receipt before read | `attempt_started` durable 后才 open fixed inputs | PASS |
| exact fixed reads | manifest/development open/read/decode 各 1 | PASS |
| deterministic evaluation | wrapper 1、internal core 2 | PASS |
| intent before create | `result_intent` durable 后才 create result | PASS |
| no replace | receipt/result/failure target exclusive；无 cleanup | PASS |
| terminal receipt | exact 4-event chain ends `result_committed` | PASS |
| result/failure exclusivity | result present，failure absent | PASS |
| future sealing | selection/final operations 0 | PASS |
| privacy | aggregate-only；content and runtime counts zero | PASS |
| spent sources | old b445、official evaluator、publisher 均不可重跑 | PASS |
| read-only evidence | artifact regression 不调用 publisher | PASS |

## 八、提交顺序偏差

Phase-17D protocol 的第 8～10 步写作：fixed transaction/evidence、read-only artifact regression/result record、
backend specs/completion audit/paper dossier。实际历史为：

1. 唯一 transaction 先执行；
2. read-only artifact regression 随后编写并通过；
3. receipt、result、artifact regression、result record 和 paper dossier 在同一 evidence commit `1ec9edb...`
   中提交；
4. backend specs 在独立 commit `3b0367b` 中提交；
5. completion audit 在本阶段单独提交。

因此，操作顺序保持 transaction -> read-only regression -> specs -> audit，但第 8/9 步没有形成两个独立
Git commits，paper dossier 也提前与 evidence co-commit。这是必须公开保留的 commit-grouping 偏差。

偏差没有造成：

- 第二次 fixed read 或 publisher retry；
- source、gate、fixture、result 或 threshold 改动；
- selection/final 访问；
- artifact 覆盖、删除或重签名；
- 在结果之后选择 N/A 规则。

本审计不把该偏差改写为“严格逐提交遵循”。它降低 commit-level chronology 的证明强度。Receipt 能证明
official transaction 的事件顺序，Git tree 能证明 artifact 与 regression 在 `1ec9edb...` 中共同留存，当前
audit 又能只读重放 regression；但没有独立 durable transcript 能证明 regression 在历史 evidence commit
前的确切运行时序。因此这里只主张当前 committed regression 可重放，不主张历史 test-run chronology
得到独立证明。Protocol、source 和 preflight 均在 fixed transaction 前冻结，故该限制不改变 official
transaction 的 exact-once 身份，但必须作为复现限制保留。后续 tracked-selection protocol 必须明确规定
逻辑步骤是否要求独立 commit 和 durable test transcript，并严格按所写边界执行。

## 九、验证台账

### 9.1 Phase-17D focused/evidence

```text
context focused + pure capability + temporary publisher + artifact = 37 passed
historical/live-entry deselected = 6
artifact-only = 5 passed
```

Exact focused/evidence command：

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v3_context_study.py \
  tests/test_language_mechanics_v3_context_pure_study.py \
  tests/test_language_mechanics_v3_context_publication.py \
  tests/test_language_mechanics_v3_context_development_artifact.py \
  --deselect=tests/test_language_mechanics_v3_context_study.py::test_protocol_constants_and_fixed_loader_are_locked \
  --deselect=tests/test_language_mechanics_v3_context_study.py::test_external_source_label_is_exact_and_round_tripped \
  --deselect=tests/test_language_mechanics_v3_context_study.py::test_static_owner_has_no_future_fixture_or_runtime_capability \
  --deselect=tests/test_language_mechanics_v3_context_pure_study.py::test_capability_correction_and_spent_source_are_pinned \
  --deselect=tests/test_language_mechanics_v3_context_publication.py::test_protocol_constants_public_api_and_fixed_entry_locked \
  --deselect=tests/test_language_mechanics_v3_context_publication.py::test_static_public_owner_has_no_future_runtime_or_path_override
```

六个 deselection 包括：

- 三个旧 context evaluator loader/CLI 生命周期测试；
- 一个 pure evaluator pre-freeze zero-placeholder 测试；
- 两个 publisher live/spent fixed-entry 测试。

这些测试不应通过“重新运行有效入口”恢复绿色。

### 9.2 Repository-safe

Broad run 先后暴露四个 Phase-17A provenance-freeze 前的历史测试，它们仍期待 implementation anchor 为
零、conformance owner 未就绪或 locked CLI 返回 2。它们没有读取 sealed fixture，但不属于当前
provenance-aware suite。只排除这四个 stale assertions，保留其余 13 项 invented parser/conformance 回归后：

```text
repository-safe collected = 2085 / 2089
repository-safe deselected = 4
repository-safe passed = 2085
exit code = 0
```

Exact repository-safe execution command：

```bash
./venv/bin/python -m pytest -qq --tb=short tests \
  --ignore=tests/test_language_mechanics_v2_canonical.py \
  --ignore=tests/test_language_mechanics_v2_fixture.py \
  --ignore=tests/test_language_mechanics_v2_selection.py \
  --ignore=tests/test_language_mechanics_v2_selection_failure_result.py \
  --ignore=tests/test_language_mechanics_v2_study.py \
  --ignore=tests/test_language_realization_factorial_final.py \
  --ignore=tests/test_language_realization_factorial_final_failure_result.py \
  --ignore=tests/test_language_realization_factorial_fixture.py \
  --ignore=tests/test_language_realization_factorial_selection.py \
  --ignore=tests/test_language_realization_factorial_selection_result.py \
  --ignore=tests/test_language_realization_factorial_study.py \
  --ignore=tests/test_language_mechanics_v3_fixture.py \
  --ignore=tests/test_language_mechanics_v3_fixture_artifacts.py \
  --ignore=tests/test_language_mechanics_v3_study.py \
  --ignore=tests/test_language_mechanics_v3_development_artifact.py \
  --ignore=tests/test_language_mechanics_v3_context_study.py \
  --ignore=tests/test_language_mechanics_v3_context_pure_study.py \
  --ignore=tests/test_language_mechanics_v3_context_publication.py \
  --ignore=tests/test_language_mechanics_v3_context_development_artifact.py \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_protocol_constants_locked_identity_and_exact_orders \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_locked_conformance_checks_source_then_anchor \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_cli_import_default_help_invalid_and_locked_are_inert \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_independent_contract_branch_evidence_is_complete
```

Collection count 使用同一组 `--ignore`，只把 pytest 参数替换为 `--collect-only -q`；输出为
`2085/2089 tests collected (4 deselected)`。前两次仅排除部分 stale assertions 的 broad run 分别暴露剩余
zero/readiness/locked-CLI 历史断言，因此没有被计为 repository-safe pass。

该 suite 显式排除：

- 所有旧 v1/v2 sealed fixture/source readers；
- Phase-17B fixture authoring/artifact readers；
- Phase-17C active/development artifact readers；
- Phase-17D active evaluator、pure pre-freeze、publisher lifecycle 和 development artifact readers；
- Phase-17A frozen active-owner 的四个 stale lifecycle assertions；其余 invented parser tests 继续执行。

Phase-17D artifact reader已在独立 evidence-only suite 验证，不混入 future selection-oriented suite。

### 9.3 Static/documentation

```text
context source py_compile = passed
git diff --check = passed
Trellis context validation = 70 / 70 valid
```

上述三项均在 audit commit 前执行通过。

## 十、隐私、安全与主张边界

Result、receipt、spec 和 audit 没有真实聊天、QQ 标识、raw turn/candidate、style marker、echo、fact text、
prompt、URL、搜索证据、private path、exception、errno、bootstrap draw 或 per-case score。

所有 model/runtime/search/OCR/QQ/network/process/private counts 为零；所有 model/human/runtime/production
claims 为 false。

允许主张：

- Phase-17D deterministic authored development 通过 21/21 gates；
- typed support applicability 为 31 N/A + 61/61 pass，且 legacy 61/92 保留；
- correct group、wrong group 和 member mimicry 在当前 evaluator 中可区分；
- capability separation 和 receipt-first official publication 已完成；
- selection/final 未访问。

禁止主张：

- 机器人已经更像真人群友；
- 模型能够稳定生成这些语言；
- 真人更偏好 typed fragment；
- selection/final 已通过、失败或已打开；
- exact-once 等于外部密码学不可篡改；
- commit-grouping 完全逐步符合 protocol；
- 当前结果可泛化到其他群、语言、模型、Git 仓库或生产环境。

## 十一、最终授权

```text
phase17d_development_complete = true
phase17d_development_advancement = true
draft_new_tracked_selection_protocol = authorized
read_or_execute_selection = unauthorized
read_or_execute_final = unauthorized
rerun_phase17d_publisher = forbidden
rerun_phase17d_pure_evaluator_fixed_identity = forbidden
reuse_unauthorized_stdout = forbidden
```

下一步只能建立新的 tracked-selection protocol，先冻结 selection owner 的 schema、source、receipt/failure/
result paths、Git-index projection、reader exclusions、gate mapping 和 exact-once state machine。Protocol 和后续
owner 在独立提交、检查、anchor、source freeze、preflight 完成前，不得获得 selection locator 或读取能力。
