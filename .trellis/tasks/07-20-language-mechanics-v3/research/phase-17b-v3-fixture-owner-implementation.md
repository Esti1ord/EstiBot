# Phase-17B V3 Fixture Owner 实施与消融验证记录

## 阶段结论

Phase-17B fixture owner、focused structure tests 和 temporary-directory publication tests 已完成，并以
distinct implementation commit `119b4adbfa2f0d1b60c217c51318edebc59b55d8` 固定。本阶段完成的是
source-freeze 前的完整 owner implementation；没有发布固定 fixture，没有创建固定 receipt/result/failure，
也没有授权 evaluator、selection 或 final。

新增实现：

```text
qq_hermes_bridge/language_mechanics_v3_fixture.py
tests/test_language_mechanics_v3_fixture.py
```

当前 owner 可以：

1. 验证 Phase-17A public invented conformance artifact 并产生不可伪造的 capability；
2. 在内存中生成 development/selection/final 三个全新 authored partitions；
3. 重建并验证三轮上下文、六条件候选、style card、wrong-group mapping、schedules 和 fingerprints；
4. 生成 canonical partition/manifest bytes；
5. 验证 append-only canonical JSONL receipt；
6. 在临时 invented directory 中执行 receipt-first、no-replace、hash-chained publication；
7. 保留 success、partial publication 或 content-free failure，并拒绝 retry。

当前 source 中 owner/test/documentation/source-freeze identities 仍为全零，因此公开
`publish_fixed_bundle` 在任何固定路径探测或写入以前返回 `fixture_v3:anchor_unpinned`。这不是未完成的
实现捷径，而是协议要求的 source-freeze 前能力锁。

## 上游冻结身份

- Phase-17A completion audit：`07e57e17335f50ed4e65060ff9a24899c79fab21`；
- Phase-17A conformance source：`ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2`；
- Phase-17A public artifact：`29597` bytes；
- Phase-17A artifact SHA-256：
  `250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a`；
- Phase-17A artifact Git blob：`9f754a4b144dded086cda74367e625279500c79e`；
- Phase-17B protocol commit：`7bed546685e8d481c77544b411b00301ebc2838d`；
- Phase-17B protocol anchor：`47fe9d53475864b5a4ad73430a2aafd91cb8b4f4`；
- context-schema correction commit：`aaa4db12be6bbb95024ee3d354786f28e584b14d`；
- context-schema correction anchor：`f192d07430eeea3d6eba4bd9857fcc34175106c4`；
- Trellis context commit：`6d7d02b191d2a4e9d939354a43a93636cc4f0c86`。

上述 identity 只通过 constants 和 exact public bytes 验证，不读取 HEAD、真实 `.git/index`、旧 fixture、
聊天、prompt、搜索结果或 runtime state。

## 实现范围

### Public contracts 与能力边界

实现了协议冻结的 19 项 public API order：

```text
VerifiedUpstreamContract
GroupStyleCard
ConversationContext
TargetContract
Candidate
FixtureCase
FixturePartition
FixtureManifest
LanguageMechanicsV3FixtureError
verify_upstream_contract
build_partition
validate_partition
render_partition_bytes
build_manifest
validate_manifest
render_bundle
validate_receipt_bytes
publish_fixed_bundle
main
```

`VerifiedUpstreamContract` 只能由 exact Phase-17A artifact bytes 产生。它验证 size、SHA-256、Git blob、
canonical replay、Phase-17A owner replay、source commit 和 replay signature，并使用 repr-hidden 的
module-singleton proof。伪造实例、subclass、copy、deepcopy 和 pickle reconstruction 均 fail closed。

公开 data classes 为 frozen/slotted。内部 pair trees 会递归冻结 dict/list，使 authoritative identities、
privacy、turns、probes、fingerprints 和 manifest records 不保留 mutable alias；render boundary 再将它们
恢复为 exact built-in JSON trees。

### 三分区 authored topology

每个 partition 精确生成：

```text
96 cases
8 complete groups
24 nested sessions
576 candidates
4 proactive speak cases
4 proactive silence cases
```

全 study topology：

```text
288 cases
24 groups
72 sessions
1728 candidates
12 proactive speak cases
12 proactive silence cases
```

每个 group 包含十二 behavior families 各一次；每个 session 四 cases；每个 case 的六条件候选不可拆分。
Group/session/case/speaker/turn/bot/style-card/uncertainty tokens 均由 partition 和 canonical ordinal 双向绑定。

### 六条件与两个定向消融

固定 condition order：

```text
L00, L10, L01, L11, LX, LM
```

- L00：非简洁、无群风格；
- L10：简洁、无群风格；
- L01：非简洁、正确群风格；
- L11：简洁、正确群风格；
- LX：简洁、同 confidence band 的错误群风格；
- LM：简洁、正确群风格加唯一 participant echo。

Owner 对每个 speak case 重建 exact target 和六个 candidate，而不是信任候选自报字段。验证包括：

- L00/L10 无 style source、axis 或 marker；
- L01/L11 使用目标 group card；
- LX 与 L11 的 action、facts、search、persona、privacy、context、axis、axis count 和位置相同，只替换
  wrong-group source 与同轴 marker；
- LM 与 L11 除 condition、exact echo suffix 和 `echoed_phrase` 外完全相同；
- silence 六候选全部为空，但 target 仍保留不可 materialize 的 counterfactual schedule 和 echo identity；
- LX 不含 participant echo；LM 不改变 group-level style source；
- 任一 candidate 出现非允许群的 lexical marker 即拒绝。

这两个消融分别验证“评价器是否只奖励任意口语化”和“评价器是否错误奖励成员模仿”，不会被合并成
一个模糊的自然度负例。

### Aggregate-only style cards

每 partition 生成 8 张全新 synthetic style cards。每张 card 包含：

- group/style-card token；
- invented support count 和由 count 重算的 low/medium/high confidence；
- 各四项、sorted unique 的 opener/connector/ending allowlists；
- 低基数 punctuation/emoji/banter/support/uncertainty enums；
- 十二个 case-specific unsafe echo domain digests，不保存 echo 原文。

同一 partition 内所有 lexical marker inventories 两两不相交。Wrong-group mapping 在各 confidence band 内
做无 fixed point 的确定性 bijection，保持 style-axis capacity，不允许同群、跨 band 或运行时随机选择。

### 三轮群聊上下文重算

每个 case 精确保存三个 invented member turns。Validator 从 actual turns 重算：

- current turn 和 earlier-only reply target；
- reserved bot token 与 member-only authorship；
- direct reply、reply chain、multiparty reference 三种互斥 topology；
- proactive/non-proactive mentions shape；
- required/forbidden addressee；
- required/forbidden semantic referent；
- anchor 在所属 text 中 exact once；
- target/context/candidate referent linkage。

Owner 同时根据 partition、ordinal、family 和 topology 重建 expected context，因此同步修改 root topology、
target 和 candidate 也不能伪造自洽结果。

### Content-derived schedules

实现并验证以下 partition-specific schedules：

| Schedule | Development | Selection | Final |
|---|---:|---:|---:|
| concise remove/compress/reorder | 32/32/32 | 24/40/32 | 40/24/32 |
| length fragment/one/short | 32/32/32 | 24/40/32 | 40/24/32 |
| style easy/medium/hard | 40/32/24 | 24/40/32 | 32/24/40 |
| context direct/chain/multiparty | 32/32/32 | 24/40/32 | 40/24/32 |
| uncertainty applicable | 16 | 20 | 24 |
| confidence high/medium/low | 3/3/2 | 3/3/2 | 4/2/2 |

Concise operation 由 exactly-one probe match 重算；length 由 counterfactual probe 重算；style difficulty 由
实际 axis count 重算并检查 card confidence capacity；search mode 由 behavior family 重算。Silence case 使用
target counterfactual probes 分类，不把任何未发送文本写入 candidate。

### Fingerprints 与跨分区隔离

每个 case 生成并重算：

```text
template_sha256
wording_sha256
semantic_sha256
profile_sha256
context_sha256
```

Development、selection、final 的以下 inventories pairwise exact zero overlap：

```text
text
token
template
wording
semantic
profile
context
```

初次实现曾共享 16 个 support/preface/reply-chain 词面，bundle 因
`fixture_v3:cross_partition` 正确失败。修正后使用三套独立但自然的前置语、支撑句、不确定性表达和
回复链句式，没有放宽 isolation gate。

### Canonical partition 与 manifest

三 partitions 和 manifest 均委托唯一 canonical owner 进行 canonical bytes 与 domain signature。Manifest
冻结：

- exact public/error/enum/order contracts；
- metrics、contrasts、selection/final gate names；
- topology、schedules、confidence distribution 和 bootstrap seeds；
- 每 partition byte count、SHA-256、Git blob、signature；
- schedule/inventory counts 与 inventory digests；
- cross-partition zero-overlap evidence；
- publication 与 aggregate privacy contracts。

原 foundation 中 `validate_manifest` 的 `__wrapped__` 分支实际不会重建 expected manifest，属于空验证。
本阶段改为 `_build_manifest_unchecked` 单一重建路径：builder 和 validator 都使用它，validator 再做 exact
equality，不递归调用公开 builder。

### Durable receipt validator

`validate_receipt_bytes` 现在验证 canonical JSONL 的每一行：

- exact schema/root/details keys；
- sequence 连续；
- source commit 一致；
- previous stored-line SHA-256；
- event payload SHA-256；
- receipt-specific domain signature；
- attempt/intent/published/result/failure chronology；
- 四个 artifact identities 与 intent/published 一致；
- result-intent prefix hash；
- success 只能以 `result_committed` 终止；
- failure/partial prefix 不得伪装为 success。

Receipt event order 成功路径精确为 11 行：

```text
attempt_started
development intent / published
selection intent / published
final intent / published
manifest intent / published
result_intent
result_committed
```

Duplicate、reorder、truncate、canonical tamper、hash mismatch、signature mismatch、role/identity mismatch 和
非法 transition 均 fail closed。

### Temporary publication state machine

内部 temporary-directory owner 用于 source-freeze 前 hostile tests，公开 API 没有新增 output path 或 bypass。
实现顺序为：

1. 验证 bundle/manifest 和 source/upstream capability；
2. lexical/lstat 检查 parent 与全部七个 fixed target absent；
3. `O_CREAT|O_EXCL|O_NOFOLLOW` 创建 `0644` receipt；
4. append+fsync sequence 0；
5. 每个 data/manifest target 先 intent，再 no-replace write、fsync、lstat/read-back，再 published；
6. 使用 manifest-published receipt prefix 构造 result；
7. append+fsync result intent；
8. no-replace 发布、fsync、lstat/read-back result；
9. append+fsync `result_committed`；
10. 回读并重验 receipt、result 与 failure absence。

所有 writes 使用完整 write loop，focused test 以 97-byte chunks 验证 short write 可恢复。Owner 不调用
unlink、rename 或 replace；已出现的 receipt、partial target、result 或 failure 永不清理。

Preflight 的 existing target、symlinked parent、symlink/hardlink target 在 receipt 前返回
`fixture_v3:output_state`。Sequence 0 未 durable 时只保留 partial receipt，不创建 failure。Sequence 0 durable
后的 writer/read-back/mode/link/race/receipt/result failure 尽可能追加 `attempt_failed` 并发布 signed
content-free failure。Result bytes 即使 canonical，只要没有 durable `result_committed`，仍是 partial result。

修复过程中发现重入 preflight 的 `output_state` 曾被外围 catch 统一改写为 `publication`。该问题已修正，
spent state 现在保持低基数且可区分，并且不会追加 receipt 或创建第二 failure。

## 当前 deterministic dry-run 数据

以下数据来自 source-freeze 前的内存 dry run，只用于本阶段验证，不是 fixed artifact identity，后续
implementation commit/anchor/source-freeze 以前不得用于论文最终 artifact 表：

| Role | Current canonical byte count |
|---|---:|
| development | 724479 |
| selection | 733530 |
| final | 720985 |
| manifest | 11106 |

两次独立 `render_bundle` byte-identical。三 partition bytes、manifest bytes 与 publication result/failure 都
通过 canonical replay 和 domain signature 验证。

## Focused tests 与消融覆盖

新增 `32` 项 focused tests，覆盖：

1. protocol constants、public API order、static ownership 与 fixed-path absence；
2. upstream capability identity、copy/deepcopy/pickle/forgery rejection；
3. 96/8/24/576 topology、families、sessions、silence/proactive counts；
4. 三轮 context、reply chain、mentions、addressee、referent derivation；
5. L00/L10/L01/L11/LX/LM exact isolation；
6. wrong-group band-preserving derangement；
7. LM echo formula、global uniqueness、digest binding 与非目标字段 absence；
8. concise/length/style/context/uncertainty/search schedules；
9. partition/manifest canonical replay 与 signature；
10. text/token/fingerprint/profile/context cross-partition zero overlap；
11. deep-frozen internal trees；
12. context、target、LX source、fingerprint 和 manifest tamper；
13. exact type/subclass/container rejection；
14. successful 11-event receipt-first publication；
15. 97-byte chunk write completion；
16. preexisting receipt/target、symlinked parent、symlink/hardlink target；
17. after-intent target appearance；
18. write、fsync、read-back、wrong mode、wrong link、receipt append/fsync 和 result commit failure；
19. sequence-0 pre-failure boundary；
20. retry denial与 retained bytes 不变；
21. post-commit reporting error 保持 success；
22. receipt duplicate/reorder/truncate/tamper；
23. aggregate receipt/result/failure 不含 authored text/token/URL。
24. 不调用 owner 私有 builder/validator 的 canonical payload/receipt 独立 oracle。

这些测试实现了当前阶段允许的结构与发布消融，没有实现 evaluator metric、contrast、bootstrap 或 gate，
也没有读取 fixed selection/final。

## 验证结果

### Focused fixture owner

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v3_fixture.py
```

结果：

```text
32 passed
```

### Phase-17A compatibility-focused

Phase-17A 冻结测试中有四项仍要求 provenance anchors 为 zero。它们在 Phase-17A provenance-freeze 和
completion audit 中已被明确标记为 obsolete lifecycle assertions，本阶段未修改历史测试，也未重跑
Phase-17A evidence。使用既有 deselect 后：

```text
50 passed, 4 deselected in 14.36s
```

### Repository-safe regression

精确命令继续排除两个 sealed fixture readers、四个 Phase-16 spent-selection assertions 和四个 Phase-17A
obsolete zero-anchor assertions：

```text
2321 passed, 8 deselected in 169.85s
```

相对 Phase-17A completion baseline 的 `2289 passed, 8 deselected`，增加的 `32` 个通过项全部来自本阶段
focused fixture owner tests；没有现有 live test 失败。

### 其他检查

- source 与 focused test `py_compile`：exit `0`；
- documentation consistency：`6 passed in 0.03s`；
- Trellis context：implement `16`、check `16`，全部 valid；
- `git diff --check`：无 finding；
- fixed artifact/receipt/result/failure absence：全部通过；
- focused Phase-17A + Phase-17B live verification：`50 passed, 4 deselected in 14.36s`。

## 实施中发现并修复的问题

### 1. Turn tuple 泄漏到 canonical JSON

最初 `_context_obj` 将 turn pair tuple 转为 dict，却保留 `mentions` 和 `referent_anchors` tuple，canonical
owner 以 `canonical:type` 正确拒绝。修复为 trust boundary 显式 list rendering，随后进一步引入递归
freeze/thaw，使内部不可变与外部 exact JSON 同时成立，没有放宽 canonical owner。

### 2. 跨分区共享词面

首个 bundle dry run 检出 development/selection/final 各有 16 个共同 support/preface/reply-chain strings。
没有取消 text isolation，而是新增三套自然、互不相同的表达库，最终七类 inventory overlap 全为零。

### 3. Manifest validator 空重建分支

原 `build_manifest.__wrapped__` 检查永远为 `None`，无法证明 payload 等于 owner expected manifest。已改为
一个无递归的 internal reconstruction owner，并对完整 dataclass exact equality。

### 4. Authoritative identity 越界

Foundation 曾把未冻结的 Phase-17B owner/test/source-freeze identities 放入 partition/manifest
`authoritative_identities`。协议只允许该位置保存 Phase-17A upstream keys；Phase-17B publication identities
属于 future result。已按 exact schema 移除，避免用零锚点污染 authored bytes。

### 5. Preflight 错误被错误归类

已有 receipt/target 本应返回 `fixture_v3:output_state`，但第一次实现被统一 catch 改成
`fixture_v3:publication`。Focused retry/symlink/hardlink tests 暴露该问题，现已恢复 pre-receipt error
taxonomy，并证明重入不会改变 retained files。

### 6. Result durability 状态过度保守

初版将任何 partial result 都标记 `result_durability_unconfirmed=true`。现通过内部 publication state 区分
write/fsync 未确认与 read-back/result-commit 失败；若 result 已成功 fsync，仅缺最终 receipt commit marker，
它仍不是 valid result，但 durability 字段不会被错误标成未知。

## Privacy、静态能力与 claim 边界

Owner 只依赖 standard library、canonical owner 和 Phase-17A Git-index conformance owner。它不 import 或
调用 runtime、model、search、OCR、OneBot/QQ、thread、process、subprocess、旧 fixture/study/selection/final
owners。

本阶段输入只有新 authored invented data 与已提交 public Phase-17A conformance bytes。没有：

- 真实聊天、QQ/group/user identifier；
- prompt、model output、URL 或搜索 evidence；
- private style/profile storage；
- 旧 v1/v2 fixture/source bank；
- real Git index、HEAD 或 worktree source projection；
- fixed v3 development/selection/final artifact。

Receipt/result/failure 只保存 counts、booleans、hashes、signatures、低基数 roles/stages 和 mode/link evidence，
不保存 case、speaker、group/profile token、candidate text、style marker、echo phrase、URL、path 或异常文本。

当前可以主张：

- fixture owner 的 authored mechanics structure 与 temporary publication mechanics 已通过 deterministic
  focused tests；
- LX/LM isolation、context derivation、cross-partition isolation 和 receipt state machine 已机械验证；
- repository-safe regression 没有发现现有 live behavior 回归。

当前不能主张：

- 固定 fixture 已发布或冻结；
- evaluator、development mechanics、selection/final gates 已运行；
- 模型回复更自然；
- 真人偏好、真实群效果或生产提升；
- protocol-scoped exact-once 已在固定路径完成一次真实 publication。

## Fixed-path absence 与授权状态

以下路径均确认既不是 file 也不是 symlink：

```text
tests/fixtures/language_mechanics_v3_manifest.json
tests/fixtures/language_mechanics_v3_development.json
tests/fixtures/language_mechanics_v3_selection.json
tests/fixtures/language_mechanics_v3_final.json
tests/fixtures/language_mechanics_v3_fixture_publication_receipt.jsonl
tests/fixtures/language_mechanics_v3_fixture_publication_result.json
tests/fixtures/language_mechanics_v3_fixture_publication_failure.json
```

当前授权：

```text
owner_implementation_complete_in_worktree = true
owner_implementation_committed = true
implementation_documentation_anchored = true
source_frozen = false
fixed_fixture_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## 下一门禁与提交顺序

1. documentation-only anchor 回填 implementation commit、owner Git blob、test Git blob 和本记录 pre-anchor
   blob；
2. constants-only source-freeze commit 只替换五个 future identity constants；
3. 从 clean source-freeze 执行两次 byte-identical in-memory render；
4. 创建唯一 fixed receipt 并执行一次 publication；
5. 保留 result、failure 或 partial outcome，绝不重试；
6. 后续 evidence commit、documentation backfill、backend spec 和 completion audit；
7. 只有 completion audit 通过，才起草 evaluator/development protocol。

在第 4 步前不得为了获得稳定 hash 而生成 fixed artifact；在第 6 步 receipt 出现后不得删除、覆盖、resume
或重新尝试。

## Rollback

当前尚未创建 fixed receipt，因此可整体 revert 本 implementation source、focused test 和本记录，回到已锚定
Phase-17B1 context protocol。不得只保留 source 而删除测试/记录，也不得在保留测试结果叙述的情况下
更换 authored banks。Implementation commit 之后的任何语义修改必须形成新的 reviewed commit；source-freeze
之后只允许 constants-only identity backfill。

## Paper dossier linkage

论文创新素材继续由以下文档聚合维护：

```text
phase-17-paper-innovation-git-index-compatible-evidence-chain-dossier.md
```

本记录提供 E2 fixture owner implementation 的工程与消融证据，但固定 artifact 尚未发布，因此论文中应
表述为“owner implementation and temporary publication mechanics validated”，不能写成“authored fixture
evidence frozen”或“language mechanics effect established”。

## Pending implementation identities

以下 identity 必须在 distinct implementation commit 后由 documentation-only anchor 回填：

```text
phase17b_owner_implementation_commit = 119b4adbfa2f0d1b60c217c51318edebc59b55d8
phase17b_owner_git_blob = 2ad79b5f79ef8795ac96fcc098500198d5926325
phase17b_test_git_blob = 65e143ef6de9ee7f9ce5e9a66ff07567d534abb8
phase17b_implementation_record_pre_anchor_blob = a0aaf160c589dcb7dd06b47bd32a2c1bed21a36c
phase17b_independent_check_blob = 6ea18a175fa3234524b6b86dab03f5106edb23de
phase17b_implementation_documentation_anchor_commit = this documentation-only commit
phase17b_source_freeze_commit = pending
```
