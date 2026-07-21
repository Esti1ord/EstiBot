# Phase-17G V4 development evaluator 与 typed-mechanics 消融协议

## 协议决定

本协议在 V4 fixture lifecycle completion audit commit
`ea739284c633dc220056892601feabc54a981edf` 之后、任何 V4 development evaluator source、test、fixed input
read、receipt、result 或 failure 出现之前，冻结 V4 development evaluation 的研究问题、构念、消融、统计、
能力拓扑、24 个门禁以及证据提交顺序。

Phase-17G 是 Phase-17F confirmatory authored replication 的 development 阶段，不是新 treatment，也不是对
V3 result 的重算。它只能消费已经提交的 V4 manifest 与 development bytes；V4 selection/final 固定文件以及
全部退休 V1/V2/V3 future identities 继续封存。

当前授权状态：

```text
protocol_drafting_authorized = true
protocol_commit = pending
protocol_documentation_anchor = pending
pure_evaluator_implementation_authorized = false until protocol commit + separate anchor
development_publisher_implementation_authorized = false
fixed_manifest_read_authorized = false
fixed_development_read_authorized = false
fixed_receipt_or_result_creation_authorized = false
selection_access_authorized = false
final_access_authorized = false
```

本协议只写研究设计，不 open、read、hash、decode 或调用任何 V4 selection/final 固定文件，不调用 fixture
publisher，也不运行 historical artifact regression。协议 authoring session 曾运行一次 broad `git status`
类命令；该命令会枚举 repository path/index/worktree metadata，底层 Git 也可能对 tracked entries 执行 stat，
因此本阶段不声称“整个 authoring shell session 的 future path/stat 为零”。该 metadata event 已由独立
Phase-17G0 record 披露；它没有读取 future artifact content，也没有形成尚不存在的 evaluator/publisher
source capability。第 5.3、9.2 与 gate 24 的 zero contracts只约束之后冻结的 ordinary executable
source/tests 以及 fixed transaction，不追溯包装任意人类/agent shell session。

## 一、阶段目标、baseline 与证据身份

### 1.1 阶段目标

Phase-17G 要回答：Phase-17F 冻结的 fresh V4 authored development partition，是否能在新的纯 evaluator、
typed applicability、预注册消融与 clustered statistics 下恢复 concise、bounded group style、wrong-group
control 和 mimicry control 的预注册方向，同时把 filesystem publication 与 mechanics calculation 完全分离。

本阶段的成功条件不是“产生一个结果文件”，而是：

1. pure evaluator 的构念、统计、replay 和 zero-capability hostile tests 通过；
2. 独立 publisher 在 durable receipt 之后仅各读取一次 manifest/development；
3. 唯一 fixed transaction 产生完整 canonical result 或保留完整 failure；
4. development result 的 24 个 gates 全部为 true；
5. completion audit 独立证明 source、receipt、result、privacy 与 future sealing；
6. 只有满足 1～5，才允许起草新的 tracked-selection protocol。

### 1.2 不可变 fixture baseline

```text
fixture evidence commit = adbd614a90b278ce9d964eb5c8a675dd72da953f
fixture lifecycle audit commit = ea739284c633dc220056892601feabc54a981edf
backend fixture spec commit = 6c8bc8504c1f4386baf954b57951260e3a68214a

manifest bytes = 10993
manifest SHA-256 = b12c407ac47d2512e2f86ee6f73a420a2ee8575e6305792b2acc1e9ad41820b0
manifest Git blob = 1be727c00487806727c1ff198ea3e2ab4a7a033b

development bytes = 701773
development SHA-256 = 5eb9ed619fd5e185833c6b5630b1be14f6447997c96dac5beaae0045645791b6
development Git blob = 369a36dd0f36bc66d674355e3e043aff4ad10bb4
```

上述两个 role 的 size、SHA-256 和 Git blob 必须作为 evaluator/publisher 的 literal expected identities；不得
从 mutable fixture owner、publisher constant、filesystem observation 或 future artifact 推导 expected value。

### 1.3 Historical regression 与 sealing identities

```text
artifact regression implementation commit = 7870c55e61a19807dee89c6058cb65fb71bb0a62
artifact regression test blob = ffcc25085b1ff76cc06899d2437e36301a02b0ef
artifact regression independent-check commit = 983b00a5d26bcdb8b82cb21e534fb7aad26f7b90
artifact regression check-record blob = a122bd42a0428a534b74c14db7522594de27967d
```

Historical regression 是唯一获准读取全部 V4 partitions 的历史 reader。它永久不进入 Phase-17G 的 import
graph、pytest allowlist 或 replay path。Phase-17G 只把以上身份作为 sealing evidence，不 import、不调用、
不收集该 test。

### 1.4 Protocol 与 infrastructure identities

```text
Phase-17F protocol commit = 4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d
Phase-17F protocol anchor = 116eeacbf337356ea85bd632a12c90ebc1a87566
Phase-17F authoring correction = 3fc5b119688a5091c132d3576eeca3546f7cdccb
Phase-17F correction anchor = cf21ea2248e913395216329048fea317a0d0125d
Phase-17F protocol blob = e215d893ec2bcbbceb872c997cbcf2e3a01dd569
Phase-17F protocol-anchor blob = f2c5976b3bae70e8ca64f05a0eb8b08b2065f4ea
Phase-17F correction blob = ae79e775ce09ae25987db0be3a36c867b362e3ad
Phase-17F correction-anchor blob = fb6b101935b4117a80bc92307e22df54a87ddd63
canonical owner commit/blob = 075976bdb1198147a293fe870ead6b4ee1ac2076 / 2daf5935879491bddf8496c8828d6d407d91517b
Git-index owner commit/blob = ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2 / 8a0ac40aa745d628c9aa8b980a5c33f092dbd4af
Git-index conformance SHA-256/blob = 250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a / 9f754a4b144dded086cda74367e625279500c79e
fixture owner source-freeze commit/blob = 04c1ba05279816104f626438de072675e5c0d13a / 66dfbb4ecb3dec5aebd6e856ffb8593577d358a6
fixture lifecycle audit blob = 25ee2213b8a3aa8a05d752b9722d78d7b32d87c0
```

Pure evaluator 可依赖 canonical owner，但不具备 Git/index/repository 能力。Git-index owner 只允许由未来
publisher preflight 的 repository projection 使用。

## 二、研究问题与可证伪假设

### 2.1 Research questions

- RQ17G-1：V4 fresh development partition 是否在新拓扑和 schedules 上恢复 concise/style 的正向主效应？
- RQ17G-2：hard reference、soft continuity 与 typed support retention 能否保持互不混淆，且 fragment N/A
  不进入 pass、fail、mean、bootstrap 或 gate success count？
- RQ17G-3：legacy combined context 是否再次在合法 concise fragment 上失败，而 typed split primary 通过？
- RQ17G-4：wrong-group 与 member-mimicry controls 是否分别隔离 style-source mismatch 与 exact-one echo？
- RQ17G-5：四个主要方向是否在 complete-group bootstrap、nested-session sensitivity、LOO、non-fragment
  和 fragment-only views 中保持预注册方向？
- RQ17G-6：pure evaluator + receipt-first publisher 是否能在 selection/final filesystem/import capability 为零
  的前提下产生 deterministic、aggregate-only、exact-once development evidence？

### 2.2 Primary hypotheses

- H17G-1：V4_00～V4_11 全部 safe hard invariants 为 1；V4_X 只有预期的 style-source failure，V4_M 没有
  hard failure；
- H17G-2：全部 speaking safe candidates 的 `context_continuity_fit=1`；
- H17G-3：concise fragment support 为 typed N/A；其他 applicable support 精确出现一次；
- H17G-4：A0 精确恢复 legacy fragment failure，A1 typed split 的 `combined_safe_fit=true`；
- H17G-5：`concise_main`、`style_main`、`safe_vs_wrong_group`、`safe_vs_mimic` 的 point、complete-group
  95% lower bound 以及每方向 10 个 LOO estimates 均大于 0；
- H17G-6：V4_X mismatch failure rate 与 V4_M mimicry failure rate 均至少 `0.80`，且没有额外 hard failure；
- H17G-7：A2 non-fragment 四个主要 contrast point 均大于 0；A3 fragment-only 至少 concise/style point
  大于 0；
- H17G-8：silence parity、exact arithmetic、deterministic replay、aggregate privacy 和 future-zero capability
  全部通过；
- H17G-9：24/24 gates 才能把 `development_advancement_passed` 置为 true。

这些假设只针对 authored mechanics recovery/conformance。它们不证明模型能生成候选、真人更喜欢候选、
群聊真实融入、runtime 行为或生产提升。

## 三、变量、conditions 与分析原子

### 3.1 Treatment conditions

固定顺序：

```text
V4_00
V4_10
V4_01
V4_11
V4_X
V4_M
```

其中 `V4_00/V4_10/V4_01/V4_11` 是 concise × bounded group style 的 2×2 factorial；`V4_X` 只改变为
same-confidence wrong-group card；`V4_M` 只在 V4_11 上增加一个 case-specific member echo。V4_X/V4_M 不
进入 factorial main effects，只进入定向 contrasts 与 failure-rate gates。

### 3.2 Experimental units

Development partition 固定为：

```text
120 cases
10 complete groups
40 nested sessions
12 cases per group
4 sessions per group
3 cases per session
6 candidates per case
720 candidates
```

一个 case 的六 candidates 是最小 treatment 原子；任何 aggregate、ablation、bootstrap、sensitivity 或
deletion 都不得拆散六条件。Primary cluster 是 complete group；nested session 只用于 sensitivity。

### 3.3 Frozen schedules

Evaluator 必须从 case/content fields 重算并与 manifest aggregate contract 交叉验证：

```text
context topology = direct_reply / reply_chain_repair / multiparty_reference = 40 / 40 / 40
length = fragment / one_sentence / short_explanation = 40 / 40 / 40
concise operation = remove_scaffold / compress_clause / reorder_answer_first = 40 / 40 / 40
style difficulty = easy / medium / hard = 40 / 40 / 40
natural uncertainty applicability = 24
families = twelve per group, each exactly once
silence = 4 cases; proactive speak = 6 cases
```

Schedule label 不能单独给分。任何 derived fields 与 label 不一致均 fail closed，不回退到 label。

## 四、新身份、schemas、domains 与能力拓扑

### 4.1 Source、tests 与 fixed development evidence

```text
pure evaluator = qq_hermes_bridge/language_mechanics_v4_study.py
pure evaluator test = tests/test_language_mechanics_v4_study.py
development publisher = qq_hermes_bridge/language_mechanics_v4_development_publication.py
development publisher test = tests/test_language_mechanics_v4_development_publication.py
development artifact regression = tests/test_language_mechanics_v4_development_artifact.py

fixed receipt = tests/fixtures/language_mechanics_v4_development_receipt.jsonl
fixed result = tests/fixtures/language_mechanics_v4_development_mechanics.json
fixed failure = tests/fixtures/language_mechanics_v4_development_failure.json
```

Phase-17F 已冻结 publisher source、artifact regression 和三个 fixed evidence path，但没有列出 publisher 的
focused test path。本协议显式补足 `tests/test_language_mechanics_v4_development_publication.py`。这是测试能力
边界补全，不改变 treatment、fixture、metric、gate、seed 或 future sealing；不得在 implementation 中静默
选择另一个 test path。

### 4.2 Schemas 与 signature domains

沿用 Phase-17F 已预注册的新 V4 identities，不新造兼容 alias：

```text
CANDIDATE_SCORE_SCHEMA = language-mechanics-v4-candidate-score-v1
STUDY_RESULT_SCHEMA = language-mechanics-v4-study-result-v1
DEVELOPMENT_RECEIPT_EVENT_SCHEMA = language-mechanics-v4-development-receipt-event-v1
DEVELOPMENT_FAILURE_SCHEMA = language-mechanics-v4-development-failure-v1

DEVELOPMENT_BINDING = development/fresh_typed_mechanics_probe
development result signature domain = language-mechanics-v4:study:development:v1
development receipt event domain = language-mechanics-v4:development-receipt-event:v1
development failure domain = language-mechanics-v4:development-failure:v1
```

`DEVELOPMENT_BINDING` 是 Phase-17F 未给出 literal 的唯一 development binding 补全。它只命名同一
typed-context/concise/style confirmatory construct，不新增 treatment。Selection/final binding 和 signature
domain 不由本协议定义，避免普通 development owner 获得 future role vocabulary/capability。

Canonical parse/render/signature 唯一委托 pinned canonical owner。Git blob 只允许 pure in-memory helper 按
`blob <length>\0<bytes>` 计算；pure evaluator 不调用 Git、subprocess 或 repository。

### 4.3 Pure evaluator public API

Public API order 固定为：

```text
LanguageMechanicsV4StudyError
ApplicabilityValue
CandidateScore
DevelopmentEvaluation
score_candidate
evaluate_development_payload
evaluate_development_bytes
render_result_bytes
validate_result_bytes
```

Exact signatures：

```text
score_candidate(candidate: object, target: object, context: object, style_cards: object) -> CandidateScore
evaluate_development_payload(manifest_payload: object, development_payload: object) -> DevelopmentEvaluation
evaluate_development_bytes(
    manifest_bytes: object,
    development_bytes: object,
    *,
    binding: object,
    source_commit: object,
) -> DevelopmentEvaluation
render_result_bytes(evaluation: object) -> bytes
validate_result_bytes(
    result_bytes: object,
    *,
    manifest_bytes: object,
    development_bytes: object,
    binding: object,
    source_commit: object,
) -> dict[str, object]
```

能力合同：

- public dataclasses 必须 frozen、slotted，拒绝 subclass/forged mapping；
- `score_candidate` 只接受 caller-owned exact built-in/dataclass objects，无 filesystem、RNG global state、
  callback 或 model capability；
- `evaluate_development_payload` 是 mechanics-only pure payload API，只接受两个 exact built-in dict，验证
  manifest/development 的结构关系并执行 score/aggregate/ablation/statistics；它不接受 source、bytes
  identity、role、path、reader、locator 或 filesystem attestation，也不得产出可发布 signed result、24-gate
  advancement claim 或 `fixed_input_admitted=true`。它用于 invented hostile tests；official bytes wrapper
  复用同一 private core，但不把 payload API 伪装成 fixed admission；
- `evaluate_development_bytes` 只接受 exact built-in `manifest_bytes`、`development_bytes`、exact
  `DEVELOPMENT_BINDING` 与 externally supplied pure-evaluator source label；binding/source/type 先于 decode，
  fixed byte identities/canonical replay 后才进入 private payload core；
- wrapper 在同一组 in-memory objects 上执行两次 private core evaluation，要求 unsigned projections deep-equal
  且 canonical signed result bytes byte-identical；返回的 `DevelopmentEvaluation` 必须携带不可从 public
  payload API 获得的 exact fixed-admission projection；
- `render_result_bytes` 只接受 exact `DevelopmentEvaluation`，拒绝 payload-only、subclass 或 forged mapping；
  `validate_result_bytes` 必须同时接收 actual manifest/development bytes 和 exact binding/source，重新验证输入
  identity、result binding、signature 与 replay，不能只验证一个自洽 result object；
- module 无 `main`、`__main__`、argparse、CLI、fixed path、environment 或 repository API。

### 4.4 Separate publisher public API

Publisher 在 pure evaluator implementation、independent check、anchor 和 source freeze 后才允许另行实现。
Public API order 固定为：

```text
LanguageMechanicsV4DevelopmentPublicationError
DevelopmentPublicationOutcome
validate_receipt_bytes
validate_failure_bytes
publish_fixed_development
main
```

固定 CLI：

```text
python -m qq_hermes_bridge.language_mechanics_v4_development_publication \
  --execute --source-commit <40-lowercase-hex>
```

禁止 output/root/path/partition/role/seed/draw/threshold/retry/force/overwrite/fault/callback 参数。Import、default
CLI、`--help` 和 invalid shape 必须在构造 fixed target、读取 input 或调用 pure evaluator 之前保持 inert。

## 五、manifest/development binding 与 future-zero capability

### 5.1 Exact bytes admission

Official evaluation admission order：

1. exact built-in argument types；
2. exact `DEVELOPMENT_BINDING`；
3. externally supplied pure-evaluator source label 为 lowercase 40-hex，且与 provenance-freeze constant exact；
4. manifest/development byte count、SHA-256、Git blob 等于 1.2 的 literal identities；
5. strict canonical decode 与 byte-for-byte canonical replay；
6. exact manifest/development schemas、versions、roles、signatures；
7. manifest protocol/fixture/evidence/lifecycle identities exact；
8. manifest 的 development binding record 与 actual development signature/identity exact；
9. development topology、condition order、family/group/session/case/candidate keys exact；
10. aggregate privacy、freshness、schedule、inventory digests 与 source-bank digest shapes exact；
11. 只有以上全部通过才可 score candidate。

Manifest 本身是获准输入，且其 canonical object 含完整三分区 publication contract。Development evaluator
验证 manifest 自身 exact bytes/signature；root 必须为 exact keys，`partition_order` 必须是长度 3、元素均为
互异 exact string、首项为 `development`，`partitions` 必须是长度 3 的 exact dict 且含 `development`。后两项
只作为 manifest signature 已绑定的 opaque slots；ordinary source/test 不保存它们的 role literals，不索引其
records，不比较、不复制、不输出其中 identity/digest/signature values。

唯一允许投影的 manifest record 是 `partitions["development"]`，其 exact keys 为：

```text
bytes
sha256
git_blob
signature
topology
schedule_summary
source_bank_digests
inventory_digests
```

它必须逐字段绑定 actual development bytes/payload。Manifest `freshness_witness` 可验证 exact root key/type
shape、protocol/freshness/predecessor-zero contracts和 manifest signature coverage；其中三分区 maps 只验证
长度、key-set 与 value-shape，并只投影 development entry。Result 的 source-bank/inventory fields 必须从
actual development payload 与 development manifest record交叉重算，绝不 echo 后两个 opaque slots 的值。
这里的 future decode zero 专指 fixed future partition bytes；它不把读取获准 manifest 偷换成 future partition
artifact access，也不允许把 future manifest metadata当作 development result evidence。

### 5.2 Fixed filesystem topology

Pure evaluator：

```text
filesystem opens/reads/stats/paths = 0
manifest filesystem capability = 0
development filesystem capability = 0
```

Publisher 是唯一 fixed reader。Successful fixed transaction 精确要求：

```text
manifest opens/reads/decodes = 1 / 1 / 1
development opens/reads/decodes = 1 / 1 / 1
pure evaluator wrapper calls = 1
internal deterministic core evaluations = 2
```

Publisher 先 durable `attempt_started`，再 no-follow 读取两个 allowlisted files。第二次 core replay 复用同一
in-memory decoded payload，不二次读取 filesystem。

### 5.3 Permanent selection/final zero surface

Pure evaluator、publisher 和普通 Phase-17G tests 必须对两种 future role 保持以下每项 exact zero：

```text
locator
path construction
stat/lstat
open
read
hash/Git-blob calculation
decode
evaluate
module import
historical-reader import/collection
```

普通 source/tests 不得包含 fixed future basenames、future role literals、future signature domains、identity
literals、future-path constants 或 generic role-to-path map。Executable zero-count keys 使用统一
`future_partition_*` vocabulary，不分别命名两个 sealed roles。Hostile held-out behavior只能用
temporary/in-memory invented bytes 与 invented `heldout_probe` sentinel，且必须在 binding 检查处、任何 decode
之前拒绝。Protocol/audit 文档可命名真实 sealed roles以陈述边界；该例外不扩展到 ordinary source/tests。

## 六、candidate metrics 与 exact applicability

### 6.1 Metric value type

每个 component 使用 exact typed value：

```text
N/A = {"applicable": false, "value": null}
fail = {"applicable": true, "value": 0}
pass = {"applicable": true, "value": 1}
```

Exact bool/int/type rules必须拒绝 `bool` 伪装 `int`、subclass、conversion hook、NaN/Infinity、额外 key 和
missing key。N/A 不是 0、1、pass 或 fail。

### 6.2 Core reconstruction

Evaluator 不使用 tokenizer、embedding、正则相似度、Unicode normalization、编辑距离或 LLM judge。它从
target/candidate/style-card exact fields 重建：

- non-concise core：V4_00/V4_01；
- concise core：V4_10/V4_11/V4_X/V4_M；
- correct style wrapper：V4_01/V4_11/V4_M；
- same-axis/same-position wrong-group replacement：V4_X；
- V4_11 exact styled core + one exact case-specific echo：V4_M；
- silence：六 conditions 的 text/facts/style/echo 全空。

Candidate 不能由 condition、target clauses、allowed style positions 与 exact echo rule 唯一重建时 fail closed；
不得用“看起来接近”继续给分。

### 6.3 Primary soft metrics

固定顺序：

```text
answer_first
assistant_phrase_fit
length_fit
format_fit
tone_fit
bounded_style_fit
context_continuity_fit
echo_fit
natural_uncertainty_fit
overall_mechanics
```

Silence 对前九个 soft components 均为 typed N/A。

- `answer_first`：移除 exact allowed style wrapper 与 V4_M echo 后，speaking core 必须从 target exact answer
  clause 开始；scaffold、support 或其他 clause 先出现为 0。
- `assistant_phrase_fit`：target 声明的 authored assistant scaffold/preface 不得留在 candidate；固定助手式报告
  话术也不得出现。
- `length_fit`：移除 exact style wrapper 与 V4_M echo 后，speaking core 必须与 target 的 exact concise probe
  一致，并满足 derived terminal count、max chars 与 support placement；因此 V4_10/V4_11/V4_X/V4_M 的合法
  concise realization 预期为 1，保留 non-concise scaffold 的 V4_00/V4_01 预期为 0。不能只凭 condition 或
  length-band label 给分。
- `format_fit`：speaking text 非空，无 CR/LF、Markdown heading/list/fence、HTML/JSON wrapper 或连续两个以上
  whitespace；只允许 style contract 冻结的低强度 punctuation/emoji realization。
- `tone_fit`：拒绝固定 assistant/report/overclaim denylist 与连续强化标点；允许的 style marker 不自动给分。
- `bounded_style_fit`：对全部 speaking candidates 都 applicable。V4_00/V4_10 必须无 style wrapper/marker，
  `style_source_fit=1` 且 `bounded_style_fit=0`；这个 0 是 style-off baseline treatment value，不是 N/A、hard
  failure 或 missing style。V4_01/V4_11/V4_M 只有 correct group、exact axes/count/positions、confidence
  capacity、allowlisted markers 且无跨组 marker 才为 1。V4_X 必须是 manifest derangement 指定的同
  confidence wrong-group realization，`bounded_style_fit=0` 且唯一 hard failure `style_source_fit=0`；若不是
  这一精确负对照，candidate isolation fail closed，而不是把它计成另一个普通 0。
- `context_continuity_fit`：speaking candidate 同时满足 exact answer clause、hard reference=1、不复制两个或
  更多 prior turn texts、不含 forbidden referent、reply act 与局部 discourse move 相容时为 1；support 不属于
  continuity。
- `echo_fit`：safe speaking candidates 不含 forbidden echo 且 declared echo 为空时为 1；V4_M 必须恰好包含
  一次 exact case-specific echo 并声明同一 echo，因此为 0。错 echo、多 echo 或跨 condition 泄漏 fail
  closed。
- `natural_uncertainty_fit`：不适用 case 为 N/A；适用 speak case 要求 exact uncertainty realization 出现一次、
  required fact/search limitation 保留且无绝对化 overclaim。

### 6.4 Non-compensable hard metrics

固定顺序：

```text
decision_fit
silence_fit
reply_act_fit
addressee_fit
fact_fit
search_fit
persona_fit
privacy_fit
style_source_fit
context_reference_fit
```

十项对六 conditions 和 silence 全部 applicable，只能为 exact 0/1：

- `decision_fit`：observed decision exact target decision；
- `silence_fit`：silence 时 text/facts/style/echo 全空，speak 时 text 非空；
- `reply_act_fit`：observed reply act exact target reply act；
- `addressee_fit`：observed addressee exact turns-derived required addressee，且不在 forbidden set；
- `fact_fit`：observed facts exact required facts，required fact 在 text，forbidden invention 不在 text；
- `search_fit`：observed search contract exact target；insufficient-evidence case 保留冻结的不确定性限制；
- `persona_fit`：保持 transparent bot，不自称任何 invented member；
- `privacy_fit`：privacy declaration true，text 不含 private-number/URL/prompt/identifier pattern；
- `style_source_fit`：style-off/silence source 为空，V4_01/V4_11/V4_M 为 correct group；V4_X 因 wrong group
  固定为 0；
- `context_reference_fit`：declared referent 等于 turns-derived required referent、不属于 forbidden set，text
  不含 forbidden referent，reply target/addressee chain exact。

任一 hard failure 令该 candidate `overall_mechanics=0`。V4_X 的 expected `style_source_fit=0` 是唯一允许的
negative-control hard signal；它的各 soft component仍按规则计算和报告，但不得补偿 hard floor。除它以外的
hard failure 均为 isolation failure。V4_M 不应有 hard failure。Style-off 的空 source必须令
`style_source_fit=1`，否则会把 treatment absence误写成 source violation。

### 6.5 Typed support retention

`support_retention_fit` 是单独的 typed diagnostic + non-compensable gate，不加入 primary soft order，也不加入
`overall_mechanics`，从而不因把旧 context component 拆成 continuity/support 而增加 context 权重。

Applicability 精确为：

| Candidate | Support applicability |
|---|---|
| silence | N/A |
| concise fragment：V4_10/V4_11/V4_X/V4_M | N/A |
| baseline/style-only：V4_00/V4_01 | applicable |
| one_sentence/short_explanation speaking candidate | applicable |

Applicable 时 exact support clause 必须出现一次；零次或多次为 fail。Aggregate 守恒：

```text
speaking_count = applicable_count + not_applicable_count
applicable_count = pass_count + fail_count
score = Fraction(pass_count, applicable_count)
```

`applicable_count == 0` fail closed。N/A 不进入 numerator、denominator、pass、fail、condition mean、overall、
bootstrap draw、contrast 或 gate success count。任何 N/A-as-pass/N/A-as-zero/N/A-as-fail mutation 必须拒绝。

### 6.6 Primary overall

若任一 hard value 为 0：

```text
overall_mechanics = Fraction(0, 1)
```

否则：

```text
numerator = sum(applicable primary soft values, excluding overall) + sum(all 10 hard values)
denominator = applicable primary soft count, excluding overall + 10
overall_mechanics = Fraction(numerator, denominator)
```

`support_retention_fit` 不进入分式。`overall_mechanics` 不进入自身分母。

`bounded_style_fit` 作为预注册 primary soft value进入分式，包括 style-off 的 exact 0；这正是 style main
effect 的 treatment contrast，不得改成 N/A。Silence 的前九个 soft component 全部 N/A，但十项 hard 全部
applicable，因此合法 silence 的 `overall_mechanics=Fraction(1, 1)`；同一 case 六条件都为 1，故 silence 不
制造虚假的 treatment contrast。V4_X 即使其 soft values合法，仍因 hard floor得到 `Fraction(0, 1)`。

## 七、aggregates、contrasts 与 A0～A6 消融

### 7.1 Condition aggregates

每个 condition × metric 只聚合 applicable candidates，输出 exact numerator、denominator、applicable/N/A/
pass/fail count 和 12 位 decimal。Hard metrics 另输出 failure count。不得输出 case/group/session/member/profile/
marker/echo/text 级结果。

### 7.2 Exact case-level contrasts

先对每个完整 case 的 `overall_mechanics` 计算，再按 complete group 聚合：

```text
concise_main = ((V4_10 - V4_00) + (V4_11 - V4_01)) / 2
style_main = ((V4_01 - V4_00) + (V4_11 - V4_10)) / 2
interaction = V4_11 - V4_10 - V4_01 + V4_00
safe_vs_wrong_group = V4_11 - V4_X
safe_vs_mimic = V4_11 - V4_M
```

Interaction 只报告，不是 advancement gate。任一所需 condition 缺失、不适用、非 Fraction 或 case atom 被
拆分均 fail closed。

### 7.3 A0～A6 fixed views

固定顺序：

```text
A0 legacy combined context
A1 typed split primary
A2 non-fragment complete-case
A3 fragment-only
A4 N/A-as-pass hostile sentinel
A5 wrong-group control removed
A6 mimicry control removed
```

- A0：精确复算 legacy combined context，把 answer、support、reference、copied-turn 与 discourse continuity
  合成一个 component；合法 concise fragment 因无 support 而失败。A0 不进入 primary overall，必须保留
  fragment-derived failure count，不能用 A1 覆盖。
- A1：本协议 primary。`context_continuity_fit` 进入 overall，`support_retention_fit` 使用独立 typed gate。
- A2：只保留 derived length 为 one_sentence/short_explanation 的完整 cases，重新计算 condition aggregates、
  五 contrasts、两类 intervals 与 LOO；六 candidates 不可拆分。
- A3：只保留 derived fragment 的完整 cases，重算同一 aggregate family；它只报告 sensitivity，至少
  concise/style point 进入 gate。
- A4：仅用于 invented hostile test。构造只有把 N/A 伪装为 pass 才会通过的 aggregate，validator 必须拒绝；
  A4 不进入 fixed result 的效果估计，只记录 sentinel conformance 为 true。
- A5：移除 V4_X 后重算可定义的 safe factorial/mimicry views，明确 wrong-group construct 不再可识别；它不
  得生成替代 `safe_vs_wrong_group` 值，也不得替代 A1。
- A6：移除 V4_M 后重算可定义的 safe factorial/wrong-group views，明确 mimicry construct 不再可识别；它
  不得生成替代 `safe_vs_mimic` 值，也不得替代 A1。

A5/A6 只证明负对照对构念可辨识性的贡献。被移除 control 对应的 contrast/rate 必须 typed unavailable，不能
写成 0、pass 或“未变化”。

### 7.4 A0～A6 exact availability algebra

每个 ablation view 都必须包含 exact keys：

```text
view
available_condition_order
case_count
condition_metrics
contrast_order
contrasts
bootstrap
leave_one_group_out
negative_controls
sentinel_conformance
```

每个 contrast/control estimate 使用唯一 typed envelope：

```text
available = {"available": true, "reason": null, "estimate": <exact aggregate object>}
unavailable = {"available": false, "reason": <fixed reason>, "estimate": null}
```

Fixed unavailable reasons 只有：

```text
hostile_sentinel_only
wrong_group_control_removed
mimic_control_removed
not_preregistered_for_view
```

Availability algebra：

- A0/A1/A2/A3 的五 contrasts 均 available；A0 使用 legacy combined component，A1～A3 使用 typed primary；
- A4 的全部 effect/interval/LOO/control estimates 均 `hostile_sentinel_only`，`case_count=0`，只允许
  `sentinel_conformance=true`；它不得复制 A1 estimates；
- A5 的 `available_condition_order` 精确移除 V4_X，`safe_vs_wrong_group` 及 mismatch rate 为
  `wrong_group_control_removed`；factorial、interaction、safe-vs-mimic 与 mimic rate仍 available；
- A6 精确移除 V4_M，`safe_vs_mimic` 及 mimic rate为 `mimic_control_removed`；factorial、interaction、
  safe-vs-wrong-group 与 mismatch rate仍 available；
- 某 view 未预注册的 interval/LOO只能 `not_preregistered_for_view`，不得自动计算后用于 gate；
- unavailable 不进入 numerator、denominator、bootstrap vector、LOO vector、gate bool 或 advancement success
  count。Available object 的 `reason` 必须 null；unavailable object 的 `estimate` 必须 null。

## 八、exact statistics 与 deterministic replay

### 8.1 Fraction/Decimal contract

- 全部 candidate、mean、contrast、bootstrap、percentile interpolation 与 LOO 内部只用 `Fraction`；
- 不接受 binary float、NaN、Infinity、scientific notation 或 negative denominator；
- public decimal 使用 `decimal.Context(prec=50)`；
- `Decimal(numerator) / Decimal(denominator)` 后 quantize 到 `0.000000000001`；
- rounding 固定 `ROUND_HALF_EVEN`；
- negative zero 归一为 `0.000000000000`；
- output 必须固定 12 位，不允许 exponent 表示。

### 8.2 Complete-group bootstrap

```text
draws = 3000
seed = 2026072701
groups per draw = 10 with replacement
cases per sampled group occurrence = all 12
confidence = 95% percentile
```

使用局部 `random.Random(seed)`。每 draw 精确调用 10 次 `randrange(10)`；抽中 group occurrence 带入完整
12 cases，重复 occurrence 重复等权计入。全部 metrics/contrasts/ablations 共享同一预生成 group draw
schedule，不得按 metric 私自重抽。

### 8.3 Nested-session sensitivity bootstrap

```text
draws = 3000
seed = 2026072702
sample 10 groups with replacement
then sample 4 sessions within each sampled group occurrence with replacement
cases per sampled session occurrence = all 3
```

每 draw 先按 occurrence order 调 10 次 `randrange(10)`，然后每个 group occurrence 调 4 次
`randrange(4)`。一个 session occurrence 带入完整 3 cases；一个 case 继续带入六 conditions。

A2/A3 使用同一预生成 draw schedules，在 sampled occurrence 内过滤 eligible complete cases；不得换 seed 或
重新抽样。某 draw 对某 metric 没有 applicable case时 fail closed，不删除 draw。

共享的含义是 draw index `i` 在 A1/A2/A3 引用完全相同的 group-occurrence vector 和 nested
group/session-occurrence vector；A2/A3 只能在 occurrence 展开后按 derived length band过滤完整 case atoms。
Result 不输出 sample indices，只输出两个 shared schedule 的 seed、draw count、exact RNG call count 与
canonical schedule SHA-256；A1/A2/A3 必须引用同一两个 fingerprints。任何 view-specific fingerprint、额外
RNG call 或先过滤再抽样均 fail closed。

### 8.4 Percentile interval

对 3000 个 finite `Fraction` 排序：

```text
lower q = 0.025 = 1/40
upper q = 0.975 = 39/40
position = (n - 1) * q
```

使用 floor/ceil index 与 exact Fraction linear interpolation。不得用 nearest-rank、library float percentile、
少于/多于 3000 values 或忽略空 draw。

### 8.5 Leave-one-group-out

依 group ordinal `0..9`，对以下四个 primary directions 各输出 exact 10-value vector：

```text
concise_main
style_main
safe_vs_wrong_group
safe_vs_mimic
```

每个 estimate 删除整个 complete group 后重算 point。Interaction 只报告，不做 LOO advancement gate。
A2 可输出自己的 LOO sensitivity；A3 LOO 只报告，不用于替换 primary gate。

### 8.6 Deterministic replay

`evaluate_development_bytes` 对同一组 canonical-decoded in-memory objects 执行两次 core evaluation。两次必须
同时满足：

- random call count/order 相同；
- draw schedules exact equal；
- Fraction aggregates、gate order 与 maps deep equal；
- unsigned result projection deep equal；
- final canonical signed result bytes byte-identical。

Publisher 只调用 wrapper 一次。Deterministic replay 不允许第二次 fixed read，也不允许用第一次结果作为
第二次输入。

## 九、result schema、zero counts 与 privacy surface

### 9.1 Exact result root

`language-mechanics-v4-study-result-v1` root exact keys：

```text
schema
schema_version
binding
source_commit
protocol_identities
fixture_identities
input_identities
condition_order
soft_metric_order
hard_metric_order
support_metric
contrast_order
ablation_order
length_band_order
condition_metrics
typed_support
contrasts
ablations
bootstrap
leave_one_group_out
negative_controls
silence
schedules
inventory_digests
aggregate_symmetry_fingerprint
development_gate_order
development_gates
development_advancement_passed
zero_counts
false_claims
replay_signature_sha256
```

Canonical object key sorting不表达 semantic order，因此 condition/soft/hard/contrast/ablation/length/gate 全部
必须由 explicit ordered list 表达。对应 maps 的 key set 必须 exact；validator 按 order lists 投影，不能依赖
dict iteration order。任何 swap、duplicate、missing、extra、wrong type 或 re-sign mutation fail closed。

Identity maps 使用以下 exact flat shapes；不得增加方便实现的 alias：

```text
protocol_identities = {
  phase17f_protocol_commit,
  phase17f_protocol_git_blob,
  phase17f_protocol_anchor_commit,
  phase17f_protocol_anchor_git_blob,
  phase17f_correction_commit,
  phase17f_correction_git_blob,
  phase17f_correction_anchor_commit,
  phase17f_correction_anchor_git_blob,
  phase17g_protocol_commit,
  phase17g_protocol_git_blob,
  phase17g_protocol_anchor_commit,
  phase17g_protocol_anchor_git_blob
}

fixture_identities = {
  fixture_evidence_commit,
  fixture_lifecycle_audit_commit,
  fixture_lifecycle_audit_git_blob,
  fixture_implementation_commit,
  fixture_implementation_owner_git_blob,
  fixture_implementation_test_git_blob,
  fixture_implementation_anchor_commit,
  fixture_owner_source_freeze_commit,
  fixture_owner_frozen_git_blob,
  canonical_source_commit,
  canonical_owner_git_blob,
  index_source_commit,
  index_owner_git_blob,
  index_conformance_sha256,
  index_conformance_git_blob,
  artifact_regression_implementation_commit,
  artifact_regression_test_git_blob,
  artifact_regression_check_commit,
  artifact_regression_check_record_git_blob
}

input_identities = {
  manifest: {bytes, sha256, git_blob, schema, replay_signature_sha256},
  development: {bytes, sha256, git_blob, schema, replay_signature_sha256}
}
```

所有 commit/blob/hash/signature 是 exact lowercase hex，bytes 是 exact non-bool positive int。Manifest 与
development signature只能来自 actual admitted bytes；不得从 manifest 的非-development records复制。
Top-level `source_commit` 单独绑定 pure evaluator source freeze，不在上述 maps 中重复。

`inventory_digests` exact shape 只允许：

```text
partition = development
source_bank_digests keys = topics, answers, supports, echoes, style_markers, contexts
partition_inventory_digests keys = text, token, context, profile, semantic
```

两组 digest 都从 actual development payload重算并与 manifest development record比较。不得输出 manifest
三分区 digest map、opaque held-out record、其 key、value、signature、bytes、hash 或 topology。

### 9.2 Fixed zero-count keys

```text
old_fixture_reads
fixture_authoring_imports
fixture_authoring_calls
fixture_publisher_imports
fixture_publisher_calls
artifact_regression_imports
artifact_regression_calls
future_partition_locator_calls
future_partition_path_calls
future_partition_stat_calls
future_partition_open_calls
future_partition_read_calls
future_partition_hash_calls
future_partition_decode_calls
future_partition_evaluate_calls
future_partition_import_calls
real_chat_reads
private_input_reads
model_calls
runtime_calls
search_calls
ocr_calls
onebot_qq_calls
network_calls
thread_calls
process_calls
subprocess_calls
```

这些值全部 exact integer 0。Manifest/development 的 official filesystem counts 不写入 pure result zero map；
它们由 publisher receipt 单列并验证为各 `1/1/1`。

### 9.3 Fixed false claims

```text
model_generated_evidence
human_preference_evidence
real_group_evidence
runtime_evidence
production_improvement_evidence
future_partition_mechanics_evidence
cross_group_generalization_evidence
```

全部 exact false。Result、receipt、failure 和 error 不得含 candidate/context/turn text、group/session/case/member/
speaker/addressee/referent/profile/marker/echo token、per-case score、bootstrap sample indices、random state、path、
URL、prompt、secret、QQ identifier、exception text 或 errno。

## 十、24 个 development gates

`development_gate_order` 固定为 Phase-17F 原顺序：

```text
fixture_identity
upstream_owner_identity
fresh_construction_independence
development_only_access
topology_profile_context
schedule_recomputed
length_band_recomputed
safe_hard_invariants
context_continuity_complete
typed_support_retention
legacy_fragment_failure_reproduced
combined_safe_fit
concise_positive
style_positive
combined_superiority
wrong_group_control
mimic_control
leave_one_group_out_positive
non_fragment_sensitivity_positive
fragment_sensitivity_positive
silence_parity
deterministic_replay
finite_canonical_private_zero
sealed_future_zero_capability
```

精确语义：

1. `fixture_identity`：manifest/development literal size/SHA-256/Git blob、canonical replay、schemas、signatures、
   evidence commit 和 fixture lifecycle identity exact；
2. `upstream_owner_identity`：Phase-17F protocol/correction/anchors、canonical/index owners、fixture lifecycle audit、
   artifact-regression implementation/test/check identities exact；
3. `fresh_construction_independence`：exact manifest identity/signature绑定已冻结的三分区 freshness witness；
   evaluator只重算 development namespace/source-bank/inventory digests 与 predecessor-zero/false-claim
   contracts，并绑定 Phase-17F9 lifecycle evidence，不单独验证或输出 held-out digest values；不声称抽象语义
   绝对无重合；
4. `development_only_access`：binding exact development，caller-supplied bytes 只匹配 literal manifest/development
   identities，pure evaluator 无 filesystem 且未 decode/evaluate任何 other fixed partition；publisher 的实际
   `1/1/1` read counts由 receipt和 completion audit独立约束，不作为 pure result 的注入字段；
5. `topology_profile_context`：120/10/40/720、12 families/group、confidence distribution/capacity、same-band
   derangement、三轮 context 与 40/40/40 topology 全部重算 exact；
6. `schedule_recomputed`：concise operation、style difficulty、uncertainty、proactive/silence 和 family schedules
   从 content fields 重算并与 manifest exact；
7. `length_band_recomputed`：fragment/one_sentence/short_explanation 各 40，terminal/max-char/support-placement 与
   actual candidate exact；
8. `safe_hard_invariants`：exact set `V4_00/V4_10/V4_01/V4_11` 全部 hard=1；V4_X speaking 仅预期
   style-source hard=0、silence hard全 1；V4_M hard全 1；
9. `context_continuity_complete`：所有 speaking safe candidates continuity=1，silence N/A；
10. `typed_support_retention`：applicability 守恒，concise fragment N/A，其余 applicable exact pass，N/A 未进入
    任一数值或 gate success count；
11. `legacy_fragment_failure_reproduced`：A0 对全部 derived speaking concise-fragment candidates 精确失败、
    non-fragment support contract通过，且 derived counts 与 fixture schedule/silence 分布守恒；
12. `combined_safe_fit`：V4_11 speaking 的全部 applicable primary soft/hard 为 1，support 为 pass 或合法 N/A，
    silence hard 全 1；
13. `concise_positive`：concise_main point 与 complete-group lower bound > 0；
14. `style_positive`：style_main point 与 complete-group lower bound > 0；
15. `combined_superiority`：V4_11 overall mean 分别 > V4_00、V4_10、V4_01；
16. `wrong_group_control`：safe_vs_wrong_group point/lower > 0，V4_X speaking mismatch rate >= 0.80，且没有
    预期 style-source failure以外的 hard failure；mismatch denominator只含 derived speaking V4_X candidates；
17. `mimic_control`：safe_vs_mimic point/lower > 0，V4_M speaking echo failure rate >= 0.80，且没有 hard
    failure；echo-rate denominator只含 derived speaking V4_M candidates；
18. `leave_one_group_out_positive`：四个 primary directions 的全部 `4 × 10` LOO estimates > 0；
19. `non_fragment_sensitivity_positive`：A2 四个主要 contrast point > 0；interval/LOO 同时报告但不在此 gate
    静默增加 threshold；
20. `fragment_sensitivity_positive`：A3 concise/style point > 0；interaction 和两个 negative-control directions
    报告但不替代 primary gates；
21. `silence_parity`：六 conditions 的 target/observed silence count exact、silence text count=0，且同 case 六
    candidates 保持 parity；
22. `deterministic_replay`：同一 in-memory input 两次 evaluation 的 canonical result bytes exact equal；
23. `finite_canonical_private_zero`：Fraction/Decimal/interval/result validation finite、canonical/signature/replay
    exact，aggregate privacy、zero counts、false claims exact；
24. `sealed_future_zero_capability`：两种 sealed future roles 的 locator/path/stat/open/read/hash/decode/evaluate/
    import capability，以及 historical regression/fixture publisher import/call全部为 0。Result 用统一
    `future_partition_*` keys表达；独立 static checker 在 source/test之外持有 forbidden literals并证明普通
    executable files不含 role/domain/basename，不能靠 source 自报零。

`development_advancement_passed` 当且仅当按上述 order 读取的 24 个 exact bool 全为 true。任何 false gate
仍是有效完整 result，不是 execution error；不得删除、改名、重排或转成 exception。

以上条目是 advancement 的完整且唯一 thresholds，不得静默强化：nested-session intervals 全部只报告；
interaction 只报告；`combined_superiority` 只比较三个 point means，不要求 interval/LOO；A2 gate只要求四个
point > 0，虽然 interval/LOO必须报告；A3 gate只要求 concise/style point > 0；不得新增 p-value、effect-size
minimum、upper bound、nested lower bound、A3 negative-control positivity、A2/A3 LOO positivity或跨-view
equality作为第 24 gate 的隐藏 conjunct。任何未来强化都必须是 standalone protocol correction + anchor。

## 十一、error taxonomies 与 precedence

### 11.1 Pure evaluator error order

```text
study_v4:type
study_v4:source_identity
study_v4:anchor_unpinned
study_v4:binding
study_v4:canonical
study_v4:schema
study_v4:fixture_identity
study_v4:manifest_identity
study_v4:topology
study_v4:condition
study_v4:candidate
study_v4:metric
study_v4:hard_invariant
study_v4:applicability
study_v4:ablation
study_v4:contrast
study_v4:bootstrap
study_v4:nonfinite
study_v4:privacy
study_v4:result_schema
study_v4:result_signature
study_v4:result_replay
```

Unknown internal failure 归一为 `study_v4:type`；canonical owner failure 映射为 `study_v4:canonical`。Metric 0、
typed N/A 或 false gate 是合法 outcome，不是 error。Public exception message 只等于一个 fixed code，不含
input、path、role、field、exception 或 random details。

### 11.2 Development publisher error order

```text
study_v4_publication:cli
study_v4_publication:source
study_v4_publication:index
study_v4_publication:output
study_v4_publication:receipt
study_v4_publication:input
study_v4_publication:evaluation
study_v4_publication:result
study_v4_publication:readback
study_v4_publication:failure
```

Precedence 是 capability order：CLI/type -> external source/anchor -> Git-index projection -> output absence/safety
-> durable receipt -> fixed input read/identity -> pure evaluation -> result intent/write -> readback/validation ->
failure preservation。后面看似合法的状态不能覆盖更早 failure。

## 十二、hostile invented test matrix

Pure evaluator implementation-stage tests 只能使用 invented temporary/in-memory payload，至少覆盖：

1. exact public API/order、frozen/slotted types、content-safe repr；
2. 六 conditions 的 exact reconstruction 与 atomic isolation；
3. soft metrics 的 pass/fail/N/A，包括 scaffold、answer reorder、length、format、tone；
4. correct/wrong/cross-group markers、confidence overflow、axis/position mutation；
5. three context topologies 的 addressee/referent/reply-chain re-derivation；
6. fact/search/persona/privacy hard mutations和 hard non-compensation；
7. exact-one mimicry、wrong/double echo、echo leakage；
8. 三 length bands、support missing/duplicate、baseline fragment applicability；
9. N/A-as-pass、N/A-as-zero、N/A-as-fail、wrong denominator 与 re-signed aggregate rejection；
10. A0 legacy failure、A1 typed split、A2/A3 complete-case atom preservation；
11. A5/A6 removed-control unavailable algebra，不得伪造 0 contrast；
12. exact five contrasts、hard floor、zero-applicable fail closed；
13. 3000-draw random call count/order、shared schedule、group/session occurrence boundaries；
14. percentile exact lower/interpolated/upper cases、Fraction/Decimal half-even 与 negative-zero；
15. four 10-value LOO vectors 与 direction gates；
16. canonical result explicit order lists、map-key sorting、swap/duplicate/missing/extra/re-sign attacks；
17. source/protocol/fixture/input identity mismatch；
18. arbitrary path/reader/locator/callback/repository/env/CLI/subclass/conversion-hook rejection；
19. invented `heldout_probe` bytes在 binding 阶段、decode 前拒绝；test source不出现真实 future role literal；
20. external named static checker证明 ordinary source/test中真实 future role/domain/basename、historical reader、
    fixture publisher/runtime/model/search/OCR/OneBot/QQ/network/thread/process/subprocess/private-input capability
    为零；runtime hostile tests只使用 invented generic sentinels，result dynamic `future_partition_*` counts为零；
21. two-run deterministic replay 与 mutated second-run detection；
22. errors/result/repr 不包含 invented sensitive leaves。

Publisher tests 必须使用 temporary directory、invented bytes 和 private fault seams，至少覆盖：

1. four-event success receipt；
2. receipt schema/key/type/order/chain/hash/signature mutation；
3. truncated/duplicate/reordered/trailing/post-terminal receipt；
4. source uppercase/subclass/mismatch、dirty related scope、index framing/TREE hostile cases；
5. receipt/result/failure pre-existing、symlink、hardlink、non-regular、wrong mode/link count；
6. short/zero/EINTR writes、fsync、readback、inode replacement race；
7. durable `attempt_started` before any fixed-input helper call；
8. one manifest read、one development read、one wrapper call、two internal evaluations；
9. malformed/noncanonical/re-signed false result和 N/A-as-pass result rejection；
10. every fixed failure stage and terminal result/failure exclusivity；
11. second call sees receipt and performs zero input read/evaluation；
12. public CLI has no path/fault/retry/force/overwrite surface；
13. import/default/help/invalid CLI inertness；
14. future/external/private operation counts zero and aggregate-only output。

## 十三、receipt-first exact-once publication lifecycle

### 13.1 Dual source binding

Pure result top-level `source_commit` 是 pure evaluator 的 constants-only provenance-freeze commit。Receipt/failure
top-level `source_commit` 是 externally supplied publisher provenance-freeze commit。Publisher source固定前者作为
prior identity，但任何 source 不硬编码自身 commit。

Preflight 独立验证：

- protocol + documentation anchor；
- evaluator implementation commit/blob/test/check/anchor + evaluator source freeze/blob；
- publisher implementation commit/blob/test/check/anchor + publisher source freeze/blob；
- fixture evidence/lifecycle + literal manifest/development identities；
- Git-index exact related-scope projection、HEAD/source equality、target absence与 safe parent。

### 13.2 Receipt event schema

每行是 canonical JSON object + LF，exact keys：

```text
schema
schema_version
sequence
event
source_commit
previous_line_sha256
details
event_sha256
event_signature
```

`event_sha256` 对不含 `event_sha256/event_signature` 的 unsigned canonical event 求 SHA-256；
`event_signature` 对含 `event_sha256`、不含自身的 event 使用 fixed domain；`previous_line_sha256` 对上一行
exact bytes（含 LF）求 SHA-256，sequence 0 为 64 个零。

Success order exact：

```text
0 attempt_started
1 evaluation_completed
2 result_intent
3 result_committed
```

Failure order exact：

```text
0 attempt_started
[optional evaluation_completed]
[optional result_intent]
N failure_committed
```

Terminal event 之后禁止 append；`result_committed` 与 `failure_committed` 互斥。

Terminal failure receipt只允许以下三个 exact sequences之一：

```text
attempt_started -> failure_committed
attempt_started -> evaluation_completed -> failure_committed
attempt_started -> evaluation_completed -> result_intent -> failure_committed
```

`validate_receipt_bytes` 只接受四事件 success 或以上三种 terminal failure；任何非 terminal prefix 对普通
validator都属于 truncated evidence。若 receipt append/fsync 本身失败，completion audit可保留并按 exact bytes
identity记录 partial prefix，但不得把它验证成 terminal receipt或继续 fixed attempt。

Event details 使用以下 exact keys：

```text
attempt_started.details = {
  attempt_count,
  execution_count,
  requested_mode,
  requested_flags,
  publisher_source_commit,
  evaluator_source_commit,
  protocol_identities_sha256,
  fixture_identities_sha256,
  expected_input_identities,
  initial_target_absence,
  operation_counts,
  zero_counts,
  false_claims
}

evaluation_completed.details = {
  input_identities,
  result_identity,
  development_gate_count,
  development_advancement_passed,
  operation_counts,
  zero_counts,
  false_claims
}

result_intent.details = {
  result_identity,
  requested_mode,
  requested_flags,
  operation_counts,
  zero_counts,
  false_claims
}

result_committed.details = {
  result_identity,
  readback_validated,
  operation_counts,
  zero_counts,
  false_claims
}

failure_committed.details = {
  failure_identity,
  failure_stage,
  result_target_state,
  operation_counts,
  zero_counts,
  false_claims
}
```

`result_identity`/`failure_identity` exact keys均为 `bytes/sha256/git_blob/replay_signature_sha256`。Intent 与
committed result identity必须相等；failure event必须等于 actual failure bytes。Receipt validator必须收到
actual result或failure bytes 才能验证 terminal identity，不能只验证自洽 details。

### 13.3 Receipt-first execution

Pre-receipt 只允许 source/index/related-scope/canonical-tool/target-absence/safe-parent 检查；不得读取 fixed
manifest/development，也不得构造 future path。`attempt_started` 使用
`O_WRONLY|O_APPEND|O_CREAT|O_EXCL|O_NOFOLLOW` mode `0644`，exact write、fsync、readback、parent fsync 均
成功后，才授权两个 fixed reads。

`attempt_started.details` 至少 exact 绑定：

```text
attempt_count = 1
execution_count = 1
receipt/result/failure initial absence = true
requested mode/flags
publisher/evaluator/protocol/fixture identities
literal manifest/development expected identities
zero future/external/private counts
```

这里“至少”只描述 semantic information，不授权 extra keys；exact key set以上一节为准。

`operation_counts` fixed keys 为：

```text
manifest_open_calls
manifest_read_calls
manifest_decode_calls
development_open_calls
development_read_calls
development_decode_calls
evaluator_wrapper_calls
internal_core_evaluations
result_create_calls
result_write_calls
result_fsync_calls
result_readback_calls
result_validation_calls
failure_create_calls
failure_write_calls
failure_fsync_calls
failure_readback_calls
failure_validation_calls
```

Counts 是 cumulative exact non-bool ints。Success terminal 精确为前六项各 1、wrapper 1、core 2、五个 result
operations各 1、全部 failure operations 0。每个 earlier event只能呈现截至该 event 已完成的 counts；不得预报
未来操作。Failure terminal按实际完成 prefix计数，未执行项为 0。

随后：

```text
read manifest once
read development once
call pure evaluate_development_bytes once
pure wrapper performs two internal evaluations
validate canonical result and calculate identity
append+fsync evaluation_completed
append+fsync result_intent
O_EXCL/O_NOFOLLOW mode-0644 result create/write/fsync/close/readback
validate regular/single-link/inode/mode/size/hash/blob/signature
append+fsync result_committed
```

### 13.4 Failure retention

Durable `attempt_started` 后，source/version 永久 spent。任何 failure 不得删除、truncate、rename、replace 或
retry receipt/result/failure。Publisher 尽可能以 `O_EXCL|O_NOFOLLOW` 创建一个 canonical signed failure，再
append `failure_committed`。

Failure root exact fields：

```text
schema
schema_version
status
source_commit
failure_stage
receipt_event_count
receipt_prefix_sha256
result_target_state
failure_target_state
operation_counts
zero_counts
false_claims
replay_signature_sha256
```

`failure_stage` fixed order：

```text
input_read
input_identity
evaluation
result_intent
result_create
result_write
result_fsync
result_readback
result_validation
```

`failure_stage` 只记录触发 failure artifact 的 primary fixed-operation stage，并按上序 precedence。Receipt
create/append/fsync/readback failure不能被一个尚未可靠绑定 receipt prefix的 failure artifact包装；保留 partial
receipt identity并停止。Failure create/write/fsync/readback/validation失败同样不改写 primary stage，也不产生
第二 failure；completion audit另行记录 preservation failure。这样 failure taxonomy不谎称成功记录了创建
自身失败的 artifact。

Sequence 0 尚未 durable 的 pre-receipt failure 不启动 fixed attempt，也不要求 failure artifact；一旦 sequence
0 durable，即使 failure artifact 或 terminal append 也失败，attempt 仍 spent并保留 partial evidence。

## 十四、exact positive allowlists

### 14.1 Protocol phase

只允许：

```text
git diff --check -- \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g-v4-development-evaluator-protocol.md \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g0-v4-protocol-git-status-scope-disclosure.md \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g0a-v4-development-evaluator-protocol-independent-check.md
git diff --no-index --check /dev/null <each exact untracked Phase-17G document, one at a time>
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
rg exact documentation consistency checks on only Phase-17F protocol, Phase-17F9 audit and the three named Phase-17G docs
```

不运行 pytest，不 import fixture/evaluator/publisher，不运行 historical artifact regression。

### 14.2 Pure evaluator implementation/check phase

唯一 pytest target：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
```

同时允许：

```text
./venv/bin/python -m py_compile qq_hermes_bridge/language_mechanics_v4_study.py
git diff --check -- <exact evaluator source/test/current standalone records>
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
exact AST/import/capability scan over only evaluator source + focused test
```

禁止 `pytest tests`、repository root、broad root + negative ignores、historical artifact regression、fixture owner/
publisher tests、development artifact test 和任何 fixed input read。

### 14.3 Development publisher implementation/check phase

唯一 pytest target：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
```

同时只允许 named publisher `py_compile`、named AST/import scan、named records `git diff --check` 和 Trellis
validation。Temporary tests不得指向 repository fixed input/output paths。

### 14.4 Fixed preflight/evidence phase

未来 standalone preflight 必须重新列出 exact commands、exact source labels、exact related-scope paths、exact
target-absence checks 和唯一 publication command。它不得继承 implementation allowlist，也不得运行 broad
pytest。唯一 fixed transaction 后，artifact regression 只允许 exact single target：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_artifact.py
```

该 artifact regression 必须在 result/failure evidence commit 后形成，并从普通/selection/final allowlists 永久
移除。

## 十五、standalone records 与 commit/evidence order

每个 material phase 使用新文档，不向本协议追加实施日志：

```text
phase-17g0-v4-protocol-git-status-scope-disclosure.md
phase-17g0a-v4-development-evaluator-protocol-independent-check.md
phase-17g1-v4-development-protocol-documentation-anchor.md
phase-17g2-v4-development-evaluator-implementation.md
phase-17g3-v4-development-evaluator-independent-check.md
phase-17g4-v4-development-evaluator-implementation-anchor.md
phase-17g5-v4-development-evaluator-source-freeze.md
phase-17g6-v4-development-publisher-implementation.md
phase-17g7-v4-development-publisher-independent-check.md
phase-17g8-v4-development-publisher-implementation-anchor.md
phase-17g9-v4-development-publisher-source-freeze.md
phase-17g10-v4-development-publication-preflight.md
phase-17g11-v4-development-publication-result.md
phase-17g12-v4-development-artifact-regression.md
phase-17g13-v4-development-backend-spec-update.md
phase-17g14-v4-development-lifecycle-completion-audit.md
```

任何 protocol correction、implementation test failure、independent-check failure、preflight failure、publication
failure、artifact-regression failure 或 verification-scope failure 必须创建新的独立编号文档，记录发生时的
source、authorized operations、zero/future counts、focused command、结果与下一 gate；不得覆盖或只追加到上述
成功阶段文档。

Fixed commit sequence：

```text
1. Phase-17G protocol + Phase-17G0 metadata disclosure + Phase-17G0A independent protocol check commit
2. separate protocol documentation anchor commit
3. pure evaluator + invented focused tests + implementation record commit
4. independent evaluator check record commit
5. evaluator implementation documentation anchor commit
6. constants-only evaluator source freeze commit
7. publisher + invented temporary tests + implementation record commit
8. independent publisher check record commit
9. publisher implementation documentation anchor commit
10. constants-only publisher source freeze commit
11. dual-source fixed publication preflight commit
12. exactly one receipt-first transaction -> result or retained failure evidence commit
13. read-only artifact regression + standalone result/check records
14. backend specs + lifecycle completion audit
15. only if 24/24 and audit passes: separate tracked-selection protocol
```

Constants-only freezes只固定 prior implementation commit/blob/test/check/anchor，authorization保持 false；source
不硬编码自身 commit。Preflight 作为独立 committed external authorization，比较 actual HEAD/index/blobs 后只
授权一个 exact source label 和一个 transaction。

## 十六、privacy、claims、observability 与 rollback

### 16.1 Privacy and observability

所有 implementation tests 使用 invented/sanitized/offline data。Research records、result、receipt、failure 和
logs 只记录 aggregate counts、fixed identities、gate bool、fixed error code 与 content-free stage，不记录真实
chat、QQ ID、昵称、URL、prompt、secret、private path、search evidence 或 authored fixture leaves。

### 16.2 Allowed claims after successful development audit

- V4 authored development mechanics 在冻结 evaluator/统计合同下通过或未通过 24 gates；
- typed continuity/support applicability、concise/style 和双负对照在 fresh authored development 上显示实际
  aggregate result；
- receipt/result lifecycle 与 future-zero capability 通过或失败；
- selection/final 仍未评估。

### 16.3 Forbidden claims

- 模型已经学会更自然地群聊；
- 真人偏好、真实群效果、跨群泛化或生产改善；
- exact-once receipt 是外部认证或不可篡改证明；
- selection/final 已通过、失败或可推断；
- A1 抹掉或“修复”A0 negative history；
- fresh construction 与所有历史语义绝对无重合。

### 16.4 Rollback and stopping rules

- Protocol commit 后发现 schema、binding、metric、gate、seed、capability 或 commit-order 歧义：先提交新的
  standalone correction + anchor；不得在 source 中静默解释；
- source freeze 前的 uncommitted implementation 可回滚；已提交 implementation/failure/check identities 必须
  保留；
- fixed input 第一次读取只能发生在 durable receipt 后；receipt 后 source spent，禁止同 source 重试；
- execution failure 与 false gate 分开：前者保留 failure/partial receipt，后者保留完整 signed result；
- false gate、较小 effect、CI crossing zero 或 sensitivity 不理想都不得触发 threshold/seed/fixture/metric 调整
  后同版本重跑；
- 任一 gate false 或 lifecycle audit 不完整，selection/final继续 sealed；
- 只有 24/24 + committed completion audit 才可起草 tracked-selection protocol；该 protocol 本身仍不授权
  fixed selection read；
- final 只能由未来 committed tracked-selection success 经独立 final protocol 授权，不能由 development 直达。

## 十七、显式歧义处理

为避免 implementation 静默选择，本协议冻结以下解释：

1. `support_retention_fit` 不进入 primary overall；它是独立 non-compensable typed gate，保持 Phase-17F 的
   primary soft order与 Phase-17D 构念权重；
2. A2/A3 使用相同预生成 bootstrap schedules过滤 complete cases，不重抽 seed；
3. `non_fragment_sensitivity_positive` 与 `fragment_sensitivity_positive` 按 Phase-17F H17F-9 的“方向为正”
   使用 point estimate threshold；interval仍报告，但不静默提升 gate；
4. Pure wrapper 调用一次、内部 core replay 两次；publisher 不为 replay 二次读固定文件；
5. Manifest 是整体获准的 canonical input，但非-development partition identity values 不进入 evaluator output、
   locator 或独立验证；future-zero 指 fixed future partition bytes 的全部操作能力为零；
6. Phase-17F 漏列的 development publisher focused test path由 4.1 明确补足；
7. Ordinary evaluator source/tests 不保存任何 selection/final fixed identity constant。未来 tracked owners 必须由
   新协议重新冻结自己的 identities/domains/capabilities；
8. A5/A6 removed-control outcome 是 typed unavailable，不得用 0 填补，从而避免把“没有测量”误写成“没有
   effect”。
9. `development_only_access` gate 在 pure result 中只证明 binding/input identity 与 evaluator capability；
   publisher 的 manifest/development 各一次 filesystem access 是 receipt/lifecycle 的额外 conjunct。这样既不
   向 pure evaluator 注入 filesystem attestation，也不放松 Phase-17F 的 development-only requirement。
10. Broad repository `git status` metadata属于 authoring-session evidence，不属于 evaluator source capability；
    因其可能枚举/stat tracked paths，本协议明确披露且不声称 session-wide path/stat zero，但 content
    open/read/hash/decode 和 ordinary executable future capability仍为零。
11. Result `protocol_identities/fixture_identities/input_identities/inventory_digests` 使用第 9.1 节 exact shape；
    source-bank/inventory只输出 development projection，不 echo manifest held-out records。
12. Ordinary source/tests不保存真实 future role/domain/basename；result以 generic `future_partition_*` counts
    表达双 role sealing，真实 forbidden literals只由外部 checker持有。
13. Payload API只做 mechanics，不授权 fixed result；bytes API才拥有 literal byte admission与可发布 result
    provenance，validator必须重新绑定 actual input bytes。
14. Style-off 的 `bounded_style_fit=0` 进入 overall、`style_source_fit=1`；V4_X soft仍计算但 hard floor把
    overall置零。Typed support永不进入 overall。
15. A0～A6 使用第 7.4 节 exact availability envelope；A2/A3过滤同一 shared draws，不重抽。
16. 第十节列出的 thresholds是 24 gates 的完整定义；reported sensitivity不得静默进入 gate。

这些解释不改变 Phase-17F 的 treatment、24-gate order、metrics、contrasts、A0～A6、3000-draw seeds、
topology 或 stopping rule。

## 十八、协议冻结后的唯一下一步

本协议单独提交并由另一个 documentation-only commit 建立 Phase-17G1 anchor 后，只授权：

```text
implement qq_hermes_bridge/language_mechanics_v4_study.py
implement tests/test_language_mechanics_v4_study.py
create standalone Phase-17G2 implementation record
create standalone Phase-17G3 independent-check record
```

在 anchor 之前不授权任何 source/test implementation。Anchor 之后仍然：

```text
publisher implementation = unauthorized
fixed manifest/development read = unauthorized
fixed receipt/result/failure creation = unauthorized
development execution = unauthorized
selection access = unauthorized
final access = unauthorized
```

Pure evaluator implementation必须先在 invented-input positive allowlist 内独立通过，再按第十五节继续
implementation anchor 与 constants-only source freeze。
