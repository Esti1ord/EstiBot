# Phase-17E V3 typed-context tracked-selection 协议

## 协议决定

本协议在 Phase-17D completion audit commit
`399d243a52538a897e3098cdbfd1875e1f736624` 之后、任何新的 selection evaluator/publisher source、test、
receipt、result、failure、selection locator 或 selection bytes 访问之前，冻结 Phase-17E 的研究问题、能力
拓扑、双源码身份、Git-index 投影、selection gates、receipt-first 状态机、失败保留、提交顺序和 final
授权边界。

当前授权：

```text
selection_protocol_authorized = true
selection_implementation_authorized = false until protocol commit + anchor
selection_locator_authorized = false
selection_index_lookup_authorized = false
selection_path_stat_open_read_hash_decode_authorized = false
tracked_selection_execution_authorized = false
final_authorized = false
```

本文只允许编写和提交协议。它不构造、探测、stat、open、read、hash、decode 或 evaluate selection；不
读取 final；不创建任何 fixed receipt/result/failure；不运行旧或新的 publisher。

## 一、进入门禁

Phase-17E 只能由已经提交的 Phase-17D development advancement 触发：

```text
development evidence commit = 1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88
backend spec commit = 3b0367b03ac346ac53179faadc8ea270a8ce2cb6
completion audit commit = 399d243a52538a897e3098cdbfd1875e1f736624
development gates = 21 / 21
development advancement = true
selection operations = 0
final operations = 0
```

Phase-17C 13/14 result、legacy 61/92、Phase-17D 未授权 fixed-read failure 和所有 spent sources 继续保留。
Selection 不是对 development 的重跑，也不是以 future partition 调整 typed N/A、gate、seed、threshold、
fixture 或 evaluator。

## 二、研究问题与假设

### 2.1 Research questions

- RQ17E-1：Phase-17D 的 typed context applicability mechanics 能否在未被 development evaluator ordinary
  path 读取的 authored selection partition 上恢复全部 21 个 nested mechanics gates？
- RQ17E-2：Selection 是否在 concise、bounded correct-group style、wrong-group style 和 member mimicry
  对比上保持预注册方向，同时保留 hard non-compensation？
- RQ17E-3：Fragment support 的 strict N/A、legacy 61/92、non-fragment 和 fragment-only sensitivity 是否
  在 selection 上继续成立，而不是 development 特有结果？
- RQ17E-4：Development 与 selection 是否具有不同的 aggregate symmetry fingerprint，排除同一 aggregate
  被复制成 future partition 的情况？
- RQ17E-5：一个新 selection pure owner 能否只处理 caller-supplied bytes，并由独立 receipt-first publisher
  独占 Git-index、manifest 和 selection filesystem capability？
- RQ17E-6：唯一 tracked transaction 能否保留 pass、mechanics false gate 或 content-free execution failure，
  且 final locator/filesystem/evaluation 操作保持全零？

### 2.2 Primary hypotheses

- H17E-1：Selection nested mechanics 的冻结 21 gates 全部为 true；
- H17E-2：Selection 的五个 primary contrasts 中，concise、style、safe-vs-wrong-group、safe-vs-mimic 的
  point、complete-group lower 和全部预注册 LOO estimates 为正；interaction 只报告；
- H17E-3：L11 continuity 为 92/92，support 为 31 typed N/A + 61/61 applicable pass，legacy 为 61/92、
  fragment 0/31；
- H17E-4：non-fragment 和 fragment-only sensitivity 保持协议规定方向；
- H17E-5：LX wrong-group mismatch 和 LM mimicry failure rates 至少 0.80，且没有 extra hard failure；
- H17E-6：Selection aggregate symmetry fingerprint 不等于 committed development fingerprint；
- H17E-7：selection input logical open/read/decode 各一次，pure wrapper 调用一次、内部 core evaluation 两次；
- H17E-8：全部 29 个 outer selection gates 为 true 时，才可在 evidence commit 和 completion audit 后起草
  final protocol；
- H17E-9：任何 outer/nested gate false 都发布有效 `selection_failed` result，并永久阻断同 identity final；
- H17E-10：任何 receipt 后 execution failure 都保留 receipt + content-free failure，同 source 不重试。

这些假设只针对 deterministic authored selection mechanics，不是模型生成、真人偏好、运行时或生产效果。

## 三、权威上游身份

### 3.1 Fixture and manifest

以下 identity 只来自 committed Phase-17B publication record，不由本文重新读取 artifact：

| Role | Bytes | SHA-256 | Git blob | Replay signature |
|---|---:|---|---|---|
| manifest | `11106` | `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` | `3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8` | `b2d5e46250d46b3966d948e092144e476b9425ab7abad7cd102f61de58f00fb7` |
| selection | `733530` | `4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23` | `d6e7f85cf54236a4ed0ec9bf40948bc71110fe9a` | `c8b76591059493455ba8a6468de1ffe4e9cb4d9ab0847d9c13d5b6d05011edf4` |

Fixture provenance：

```text
fixture provenance freeze = 8276976b8b07524b0c143e87486a65398c9c1bd2
fixture evidence commit = 82738a2c34af4f4007d0024cd5c9cf8358733436
fixture evidence documentation anchor = 9e9de0ba0080759dc2ae82a9b5eb61a96624cd8b
```

Selection source/test 在 source freeze 前不得包含 final fixture basename，不得读取 fixture authoring tests 或
fixture artifact regression。

### 3.2 Development evidence

```text
development result bytes = 95752
development result SHA-256 = 879ac350f73e82481837d7e1b4023a754a082f78f60c3ddb1136c1b67538f2ac
development result Git blob = c4c2bf9cf0795aa8ee52e9862723c503f60de278
development result signature = 291e4bf3b9570cca994f6871c613ceaa0a9fd99421e15d929f9d6b6067a5a8a9
development aggregate symmetry fingerprint = 9352e4ad65245b49d1dababbea5f3208a622f126c97ed3a0e664a395caa7bfd0
development evidence commit = 1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88
```

Selection runtime 不读取 development fixture 或 development result。以上 committed aggregate identities 由新
selection pure owner 作为 prior constants 使用，避免把 development evidence reader 带入 selection suite。

### 3.3 Base typed mechanics owner

```text
base pure evaluator source = 7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954
base pure evaluator owner blob = ba480fe6654636f0ffc81edc33f20399164ed127
base development completion audit = 399d243a52538a897e3098cdbfd1875e1f736624
```

Phase-17E 不修改 `language_mechanics_v3_context_study.py`。新 selection pure owner 可以把它作为精确 pinned
dependency 调用，但 official nested mechanics result source 必须是新的 selection pure-owner freeze commit，
不得把 spent development source `7b9cd4e...` 伪装为新的 tracked source。Official outer result source另由
publisher provenance-freeze commit承担。

### 3.4 Git-index owner

```text
git-index provenance freeze = ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2
git-index frozen owner blob = 8a0ac40aa745d628c9aa8b980a5c33f092dbd4af
conformance evidence commit = ce8533599bfaa18614a9e321949e2e55286b9824
```

Selection publisher 只通过该 invented-conformance owner 解析 caller-read Git-index bytes。允许 index v2/v3、
零 extension 或一个 structurally valid opaque `TREE`；其他 extension/version/object-format 失败关闭。不得
恢复 Phase-16 的 extension-blind parser，也不得用 subprocess `git` 绕过 bytes owner。

## 四、新版本身份与文件边界

### 4.1 New source paths

```text
qq_hermes_bridge/language_mechanics_v3_context_selection_study.py
tests/test_language_mechanics_v3_context_selection_study.py

qq_hermes_bridge/language_mechanics_v3_context_selection_publication.py
tests/test_language_mechanics_v3_context_selection_publication.py
```

### 4.2 Fixed output paths

```text
tests/fixtures/language_mechanics_v3_context_selection_authorization.json
tests/fixtures/language_mechanics_v3_context_selection_receipt.jsonl
tests/fixtures/language_mechanics_v3_context_selection_mechanics.json
tests/fixtures/language_mechanics_v3_context_selection_failure.json
tests/test_language_mechanics_v3_context_selection_artifact.py
```

Authorization manifest 由 source freeze 后的独立 preflight commit 创建，使用 mode `0644`、single-link、
regular-file，tracked transaction只读且永不修改。Receipt/result/failure使用mode `0600`、single-link、
regular-file、no-replace。CLI 不接受 authorization/output/path override。

### 4.3 New schemas and domains

```text
SELECTION_RESULT_SCHEMA = language-mechanics-v3-context-selection-result-v1
SELECTION_AUTHORIZATION_SCHEMA = language-mechanics-v3-context-selection-authorization-v1
SELECTION_RECEIPT_EVENT_SCHEMA = language-mechanics-v3-context-selection-receipt-event-v1
SELECTION_FAILURE_SCHEMA = language-mechanics-v3-context-selection-failure-v1

nested mechanics binding = selection/context_applicability_tracked_selection
nested signature domain = language-mechanics-v3:context-study:tracked-selection:v1
outer signature domain = language-mechanics-v3:context-selection:result:v1
authorization signature domain = language-mechanics-v3:context-selection:authorization:v1
receipt signature domain = language-mechanics-v3:context-selection:receipt-event:v1
failure signature domain = language-mechanics-v3:context-selection:failure:v1
```

Schema/domain/path 一经 protocol commit 不得在看到 selection 后修改。

## 五、能力拓扑

### 5.1 Pure selection owner

新 pure owner 的职责：

1. 接受 caller-supplied manifest/selection bytes；
2. 调用 pinned base pure evaluator 的 `evaluate_partition_bytes`，binding 固定为 selection；
3. 使用新 selection pure-owner source label 构造 nested result；
4. 深验 nested canonical bytes、21 mechanics gates 和 source/binding；
5. 对 committed development fingerprint 做 aggregate non-symmetry 比较；
6. 返回 immutable nested mechanics bytes、nested gate mirror 和 symmetry diagnostics。

它不得拥有：

- `Path`、fixed basename、repository root、loader、CLI；
- `open/stat/lstat/read/os/pathlib/subprocess`；
- receipt/result/failure publication；
- final locator、binding、path 或 filesystem capability；
- runtime、model、search、OCR、QQ、network、thread、process、private input capability。

Base pure evaluator 调用计数为 1；其内部 deterministic core evaluations 为 2。不得为“再次确认”调用第二次
wrapper，也不得重新读取 selection。

Pure owner 不拥有 Git projection、receipt 或 operation counts，因此不构造 outer 29-gate envelope，也不对
publisher lifecycle 作无法独立验证的声明。

### 5.2 Receipt-first selection publisher

新 publisher 的职责：

1. 验证 external publisher source label、protocol/pure-owner/publisher anchors 和 locked authorization；
2. 验证 output parent 安全和三个 target absent；
3. 先发布 durable `attempt_started`；
4. receipt 后读取并验证 Git index，投影 exact related paths；
5. receipt 后各读取 manifest 和 selection 一次；
6. 调用 pure selection owner 一次；
7. 从已验证的 source projection、input identities、immutable nested bytes、symmetry diagnostics 和 operation
   counts 构造 outer envelope 两次并要求 byte-identical；
8. 镜像 nested 21 gates，不复制 mechanics formulas；
9. 发布 evaluation/intent/result 或 content-free failure；
10. 记录 final operation counts 全零。

Publisher 不实现 candidate scoring、typed N/A、contrast、bootstrap、LOO 或 gate formulas。它不得调用 Phase-17D
development publisher，也不得读取 development result/fixture。

Official outer result 顶层 source 是 publisher provenance-freeze commit；nested mechanics result source 是 pure
selection owner provenance-freeze commit。Receipt/failure source 也是 publisher，并在事件中绑定 nested source。

## 六、pre-receipt 与 post-receipt 边界

### 6.1 Pre-receipt allowed work

在 durable receipt 前只允许：

- exact CLI type/shape 和 lowercase 40-hex source label；
- authorization/anchor/constants readiness；
- fixed authorization manifest 的 no-follow single read、canonical/signature/schema validation；
- CLI source label 与 authorization manifest 的 publisher freeze commit 精确相等；
- 当前 protocol、pure owner、publisher、tests 的 bytes/blob 与 authorization manifest 精确相等；
- repository HEAD label 一次只读，作为 `observed_execution_head` 记录，不与publisher source比较；
- output directory safety 与 receipt/result/failure target absence；
- unrelated dirty paths 完全忽略。

Publisher 不要求运行时 repository HEAD 等于 publisher freeze commit。Source freeze 是步骤10，authorization
manifest/preflight 是步骤11、独立anchor是步骤12；正常执行发生在步骤12的 clean HEAD。HEAD/ancestor/
source-freeze ancestry 由步骤11外部 preflight验证并写入authorization manifest和独立研究记录，避免
“后续preflight commit必须等于先前source commit”的循环。

步骤13 execution预期从步骤12 anchor的clean HEAD运行。Publisher只记录观察到的HEAD；步骤14 artifact
regression/result record必须把该值与已提交步骤12 anchor commit比较。若不等，retained result不能授权final，
且不能重跑当前receipt/source。该事后binding不改变outer mechanics gates，只属于lifecycle completion gate。

禁止：

- 构造 selection locator；
- 读取 Git index 中的 selection entry；
- selection path/stat/open/read/hash/decode；
- manifest/selection research bytes；
- development result/fixture；
- final 的任何 locator 或 operation。

### 6.2 Post-receipt source projection

`attempt_started` durable、read-back 和 directory fsync 后，publisher 才能：

1. 读取 `.git/index` bytes 一次；
2. 用 frozen v3 owner 验证 checksum/version/entry/mode/stage/path/blob/extension；
3. 投影 exact related paths；
4. 要求 authorization manifest、manifest、selection 和新 source/test paths 的 stage/mode/blob 与
   authorization manifest记录或当前已读authorization bytes一致；
5. 记录 index version、entry count、extension count、opaque TREE payload size 等 aggregate metadata；
6. 不记录无关 path、entry、object ID 或 TREE payload content。

任何 index checksum、unknown extension、duplicate TREE、wrong mode/stage/path/blob、split/sparse/index-v4 或
projection mismatch 在 receipt 后产生 content-free `source_index` failure，同 source 不重试。

Authorization manifest不能包含自身Git blob。Publisher在receipt前计算已读authorization bytes的Git blob，
receipt后要求Git-index中该path的object ID与观察值相等，从而避免自指，同时证明执行期间authorization
bytes与related index entry一致。

### 6.3 Single selection read

Git projection 通过后：

- selection locator 构造一次；
- no-follow lstat/open/fstat；
- bounded logical read 一次；
- SHA-256 与 Git blob 各一次；
- strict canonical decode 一次；
- exact size/hash/blob/replay signature/schema/role/manifest identity；
- 同一 immutable bytes 供 identity、fixture validation 和 pure evaluator 使用；
- 不二次 open/read/hash/decode。

Manifest 也只读取/decode一次。Manifest 的 final aggregate record 可被 base validator 验证，但 publisher 不得
构造 final path或读取 final fixture。

## 七、outer selection result 与 29 gates

### 7.1 Nested mechanics preservation

Nested result 必须保留 base owner 的 exact 21-gate order 和全部 aggregate fields。Publisher 构造的 outer 不复制
或重算 mechanics；它只通过 pure owner validator 深验 immutable nested bytes，并逐一镜像 21 个 bool。

### 7.2 Fixed outer gate order

```text
source_provenance_and_git_index_projection
manifest_selection_identity_and_isolation
development_evidence_identity
nested_fixture_identity
nested_base_owner_identity
nested_partition_access_bounded
nested_topology_profile_context
nested_length_band_recomputed
nested_safe_hard_invariants
nested_context_continuity_complete
nested_typed_support_retention
nested_legacy_false_gate_reproduced
nested_combined_safe_fit
nested_concise_positive
nested_style_positive
nested_combined_superiority
nested_wrong_group_control
nested_mimic_control
nested_leave_one_group_out_positive
nested_non_fragment_sensitivity_positive
nested_fragment_sensitivity_positive
nested_silence_parity
nested_deterministic_replay
nested_finite_canonical_private_zero
development_selection_not_fully_symmetric
single_read_deterministic_outer_replay
receipt_bound_operation_counts
aggregate_privacy_and_external_private_zero
final_operation_counts_zero
```

前三项为 source/input/prior evidence；中间 21 项逐一镜像 nested gate，避免只报告 `all=true`；最后五项
由 pure symmetry diagnostic 与 publisher replay/count/privacy/final evidence约束。共 29 项，全部为 true 时
`selection_advancement_passed=true`。

Base nested gate `development_only_access` 在 outer 中重命名为 `nested_partition_access_bounded`。它只镜像
base bool，不被解释为 selection 未访问；selection 的真实访问边界由 receipt counts 和 final-zero gate 证明。

Outer gate `source_provenance_and_git_index_projection` 只证明 runtime 可观察的 CLI source == authorization
publisher source、authorization/source/test/input blobs 与 related Git-index projection 一致，以及
`observed_execution_head` 已记录。它不声称 runtime 已验证步骤12 anchor；anchor/observed HEAD equality 由步骤14
evidence record和步骤15 completion audit外部证明，属于final-protocol授权前的lifecycle gate。

### 7.3 Development-selection non-symmetry

Gate 要求：

```text
selection.aggregate_symmetry_fingerprint
  != 9352e4ad65245b49d1dababbea5f3208a622f126c97ed3a0e664a395caa7bfd0
```

同时报告但不单独门禁：condition metrics、contrasts、bootstrap intervals、LOO、schedule/inventory digests 的
category equality booleans。若 overall fingerprint 相同，selection result 有效但 gate false；不得在看到
结果后改 fingerprint fields。

### 7.4 Mechanics false gate vs execution failure

- 29/29：result status `selection_passed`，CLI exit 0；
- 任一 gate false：完整 result status `selection_failed`，CLI exit 1；
- pre-receipt failure：无 artifact、CLI exit 2、未形成 tracked attempt；
- post-receipt failure：receipt + content-free failure，CLI exit 2、source permanently spent；
- result publication partially visible：保留 receipt、target state 和 failure；不 cleanup、不 retry。

### 7.5 Outer envelope fields

Outer result 至少包含：

- schema/version/status、publisher source和pure-owner source；
- protocol、fixture、Git-index、development evidence、pure owner和publisher identities；
- nested canonical bytes identity与完整aggregate nested object；
- development/selection symmetry diagnostics；
- 29-gate order、29 个 bool和`selection_advancement_passed`；
- pre-publication logical operation counts；
- `outer_replay_verified=true`；
- final/external/private zero counts与false claims；
- domain-separated canonical signature。

Outer validator 必须重新验证 nested signature/source/binding、逐一重建29 gates、recompute symmetry、检查exact
key/order/type/bounds，并支持expected canonical bytes。Publisher 用相同 immutable inputs调用outer composer两次，
两次 canonical bytes 相同后才允许进入`evaluation_completed`。Outer bytes不包含“composer调用次数”，避免
为了记录次数改变第二次重放输入；实际两次调用由receipt operation counts固定。

## 八、receipt-first publication state machine

### 8.1 Success event order

```text
attempt_started
source_projection_completed
input_read_completed
evaluation_completed
result_intent
result_committed
```

每行 canonical JSONL、previous-line hash、event hash、domain signature、sequence 和 publisher source 相互绑定。
`attempt_started` 必须在 Git-index selection projection 和 locator 构造前 durable；`result_intent` 必须在 result
create 前 durable。

Receipt 使用 direct `O_CREAT|O_EXCL|O_NOFOLLOW` 创建并append/fsync；result/failure使用同目录 direct exclusive
no-follow create、完整写入、file fsync、read-back、mode/link/inode检查和directory fsync。不得通过临时文件
rename覆盖既有target，也不得删除partial target来伪装未执行。

### 8.2 Failure terminal

Receipt 后失败优先创建 signed content-free failure，再追加 `failure_committed`。Receipt append/fsync 已部分
发生但无法安全追加时，保留 incomplete-receipt status；不得假装 attempt 未发生。

Failure 只允许：

- fixed source、stage、error code；
- receipt prefix/hash/event count；
- result target state；
- aggregate operation counts；
- final/external/private zero counts 和 false claims。

禁止 raw exception、errno、path、candidate、turn、marker、fact、prompt、URL、metric aggregate、gate value、
bootstrap trace 或 selection content。

### 8.3 Logical operation counts

成功 transaction 必须记录：

```text
attempt_count = 1
execution_count = 1
git_index_logical_read_count = 1
manifest_open/read/decode = 1 / 1 / 1
selection_locator_construct = 1
selection_open/read/hash/decode = 1 / 1 / 1 / 1
pure_selection_wrapper_call = 1
base_internal_core_evaluation = 2
outer_envelope_composition = 2
result_create/write/readback = 1 / 1 / 1  # terminal receipt only
final locator/stat/open/read/hash/decode/evaluate = 0
model/runtime/search/OCR/QQ/network/process/private = 0
```

Syscall-level chunk/read counts可作为 diagnostics，但不得取代上述 logical gate counts。

Outer gate `receipt_bound_operation_counts` 只消费`evaluation_completed`之前已经发生的 index/input/evaluator
counts和`outer_replay_verified`；result create/write/readback发生在outer bytes形成之后，只由
`result_committed` receipt和artifact regression验证，不进入outer gate，避免结果对未来publication动作作循环声明。

### 8.4 Fixed content-free error order

Pure selection owner：

```text
selection_study:type
selection_study:binding
selection_study:source_identity
selection_study:anchor_unpinned
selection_study:base_owner_identity
selection_study:development_evidence_identity
selection_study:nested_result
selection_study:symmetry
selection_study:canonical
selection_study:result_schema
selection_study:result_signature
selection_study:result_replay
```

Selection publisher：

```text
selection_publication:type
selection_publication:source_identity
selection_publication:anchor_unpinned
selection_publication:output_state
selection_publication:receipt
selection_publication:source_index
selection_publication:filesystem
selection_publication:input_identity
selection_publication:evaluation
selection_publication:result
selection_publication:failure
selection_publication:invalid_arguments
```

Error precedence沿最早能力边界：argument/source/anchor -> output state -> durable receipt -> source index -> input
identity -> evaluation -> result intent/publication -> failure terminal。Later-valid field不能覆盖earlier failure。

## 九、source binding 与 exact-once

### 9.1 External labels

Pure selection owner 和 publisher 分别冻结 source identity：

- pure owner result source 是其独立 provenance-freeze commit；
- outer result、receipt和failure source 是 external publisher provenance-freeze commit；
- publisher pins pure owner freeze commit/blob/test/anchor；
- 两者都不把自己的 commit hash嵌入产生该 commit 的内容；
- uppercase、subclass、malformed、implicit HEAD/env/process source label fail closed。

Publisher freeze source本身只验证source label的exact type/shape/round-trip。Source label到publisher freeze
commit/blob的授权映射由下一提交中的fixed authorization manifest提供：

```text
protocol commit/blob/anchor
pure-owner freeze commit/blob/test/anchor
publisher freeze commit/blob/test/anchor
exact CLI argv and external publisher source label
authorization manifest schema/domain
manifest and selection aggregate identities
fixed output names and target-absence preflight
final authorization = false
```

Publisher在receipt前验证该manifest；receipt后通过Git-index related projection绑定manifest/source/test/input
object IDs。Authorization manifest是项目内可审计授权，不是密钥签名或外部认证。

Authorization manifest和preflight record不能在创建它们的commit中声明自身commit identity。步骤11提交后，
必须用独立documentation-anchor commit固定步骤11 commit、authorization manifest Git blob和preflight record
blob。Publisher runtime不读取该anchor，outer/receipt也不声明authorization-anchor identity；步骤14 standalone
result record/evidence commit与步骤15 completion audit在Git evidence层外部绑定步骤12 anchor和receipt中观察到
的`observed_execution_head`。Anchor只写既有identity，不修改source、authorization payload、gate、path或
command。

### 9.2 Spent boundaries

以下 source/entry 禁止作为 Phase-17E official transaction：

- Phase-17D unauthorized source `b445b1b...`；
- Phase-17D pure development source `7b9cd4e...` 作为 official selection source；
- Phase-17D development publisher `a5f7877...`；
- Phase-16 selection wrapper/source；
- 任意已创建 receipt 的 Phase-17E publisher source。

Pinned base pure code可以作为 dependency，被新的 selection pure owner调用；但 official source、binding、schema、
receipt 和 result identity 必须是 Phase-17E 新版本。

### 9.3 No retry

Receipt 一旦存在，无论 pass、false gate、execution failure、result publication failure 或 receipt incomplete，
该 publisher source永久 spent。不得删除 target、修改 gate、换 source label、恢复 locator、重发 receipt 或
以同 bytes 创建“第二次正式结果”。

## 十、测试与消融矩阵

### 10.1 Pure selection owner tests

仅使用 invented in-memory payload，覆盖：

1. public API 无 filesystem/CLI/path/final capability；
2. exact base source/blob、development evidence 和 protocol identity；
3. selection binding/source label exactness；
4. nested 21 gate exact order与bool镜像；
5. development fingerprint equal 时 symmetry diagnostic false；
6. 单 category equal 但 overall fingerprint different 时不误判full symmetry；
7. nested source/binding/signature/canonical/expected-byte mutation；
8. N/A-as-pass、legacy、length sensitivity 和 hard non-compensation 仍由 nested validator 拒绝；
9. nested final/external/private zero fields和false claims；
10. source 中无 fixed basename、Path、open、stat、subprocess、runtime import。

### 10.2 Publisher temporary tests

使用 invented Git-index bytes、temporary manifest/selection payload 和 injected pure result factory，覆盖：

1. authorization false 时有效 CLI 不读 HEAD/index/input；
2. authorization manifest missing/type/schema/signature/source/blob/argv/target-state mutation；
3. preflight HEAD可以晚于publisher freeze，但CLI source必须等于authorization manifest；
4. receipt durable 前 Git-index/locator/input factory 零调用；
5. v2/v3 no-extension 与 one opaque TREE success；
6. checksum、unknown/duplicate/truncated/oversized TREE、stage/mode/path/blob mismatch；
7. authorization manifest observed blob与index entry不一致；
8. selection single logical read和same-bytes handoff；
9. 29 outer gate exact order、nested 21逐一镜像和outer double composition；
10. outer final/external/private zero fields和false claims；
11. pre-existing/symlink/hardlink/racing targets；
12. receipt create/append/fsync/readback faults；
13. index/input/evaluation/result create/write/fsync/readback/validation faults；
14. failure create和failure-receipt faults；
15. receipt truncation/reorder/duplicate/post-terminal/deep re-sign mutation；
16. result/failure coexistence、partial result state和no cleanup；
17. malformed/uppercase/subclass source labels；
18. output/path/seed/threshold/retry/force/resume override rejection；
19. final-like hostile argument不构造 path；
20. import/default/help/invalid CLI inert；
21. old spent publisher和selection source拒绝。

### 10.3 Repository-safe exclusions

Selection implementation/check suites不得运行：

- v3 fixture authoring和fixture artifact readers；
- Phase-17C development artifact reader；
- Phase-17D context development artifact reader；
- Phase-17D active/spent publisher lifecycle tests；
- future selection artifact regression before official evidence exists；
-任何 final reader。

Phase-17A invented Git-index parser tests可运行，但四个 pre-freeze stale lifecycle assertions继续 exact deselect，
不得整文件丢弃 parser hostile coverage。

## 十一、固定 CLI 和禁止参数

Source freeze 后唯一 future command：

```bash
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v3_context_selection_publication \
  --execute \
  --source-commit <PUBLISHER_PROVENANCE_FREEZE_COMMIT>
```

只接受精确顺序和一个 lowercase 40-hex source。禁止：

- output/input/manifest/selection/final path；
- binding/condition/metric/gate/threshold/seed；
- timeout/worker/retry/resume/force/replace；
- dry-run-success/fault/debug/dump；
- environment/implicit HEAD source；
- 任意第二 command。

## 十二、提交顺序

```text
1. tracked-selection protocol commit
2. protocol documentation anchor
3. pure selection owner + invented tests + standalone implementation record
4. independent pure-owner check
5. pure-owner implementation documentation anchor
6. pure-owner constants-only provenance freeze
7. selection publisher + temporary hostile tests + standalone implementation record
8. independent publisher check
9. publisher implementation documentation anchor
10. publisher constants-only provenance freeze
11. dual-source fixed selection preflight + canonical authorization manifest commit
12. preflight/authorization documentation anchor commit
13. one tracked selection transaction
14. receipt/result-or-failure + read-only artifact regression + standalone result record evidence commit
15. backend specs + completion audit + paper dossier update
16. only if committed result passes 29/29: draft a separate final protocol
```

步骤 1～12 期间 selection locator/read count 必须为零。步骤 13 后 pure owner 和 publisher source 均永久 spent。
每个 material phase 必须创建新的 standalone research document。

为消除 Phase-17D commit-grouping 模糊，步骤 13 只执行 transaction、不提交代码；步骤 14 在 artifact-only
regression 通过后形成一个明确 evidence commit，并在 result record 中记录“没有独立 durable pre-commit
test transcript”时的证明边界。不得声称无法由 Git 历史证明的运行时序。

## 十三、停止规则与结果解释

### Selection pass

29/29、artifact regression、spec和completion audit 全部通过后，只授权起草 final protocol。Final 仍需新的
pure owner/publisher source、receipt、preflight和exact-once transaction。

### Mechanics false gate

任一 gate false 时：

- result 有效且完整保留；
- final 永久封闭于该 selection identity；
- 不因效果量、symmetry、N/A、hard gate 或负对照失败创建同问题重试；
- completion audit 决定研究以 negative result 收口，或提出真正不同且预注册的新问题。

### Execution failure

Receipt 后 failure：

- source spent、不得重试；
- 若 failure 属于新基础设施能力缺口，只能在保留当前 evidence 后提出一个新版本问题；
- 不得读取 selection content诊断 mechanics；
- final保持全零。

## 十四、隐私、伦理和主张边界

协议、source、receipt、result、failure、spec 和研究记录不得包含：

- raw selection/final candidate/context/turn；
- group/session/case/speaker/addressee/referent token；
- style marker、echo phrase、fact text、prompt、URL、QQ 标识；
- repository private path、unrelated Git entry、TREE payload；
- per-case score、bootstrap draw、random state、exception或errno。

允许在 selection result 后主张的上限：

- deterministic authored selection mechanics pass/false gate；
- exact selection artifact/source/receipt identity；
- typed applicability、ablation、negative control和hard invariant 的 aggregate结果；
- final operation counts zero。

即使 selection 29/29，也禁止声称：

- 机器人已经更像真人；
- 用户更喜欢、信任或愿意继续聊天；
- 模型能够生成这些回复；
- 跨群、跨模型或生产泛化；
- exact-once 提供外部密码学不可篡改；
- final 已经通过或获得直接访问授权。

## 十五、当前唯一下一门禁

本协议提交后，下一步只能创建 protocol documentation anchor。Anchor 必须固定本协议 commit 和 pre-anchor
Git blob，并继续保持：

```text
selection implementation = unauthorized
selection locator/read = 0
fixed selection outputs = absent
final operations = 0
```

在 anchor 提交前不得开始 pure selection owner implementation。
