# Phase-17F V4 fresh group-chat language-mechanics evidence protocol

## 协议决定

Phase-17E4 已退休 current v3 selection/final identities。后续不得修复、重命名、复制、重新 hash、重新
canonicalize 或包装这些 future artifacts 来恢复 tracked evidence。

本协议建立显式 V4 evidence chain。V4 不是 Phase-17E 的重试，也不是只替换 future 文件名；它使用新的
schema、signature domains、module paths、artifact paths、tokens、source banks、fingerprints、topology、
schedules、bootstrap seeds、receipt/result/failure identities 和提交序列，重新冻结完整
development/selection/final benchmark。

当前授权：

```text
v4_protocol_authoring = authorized
v4_fixture_implementation = unauthorized until protocol commit + anchor
v4_fixed_artifact_publication = unauthorized
v4_development_evaluation = unauthorized
v4_selection_access = unauthorized
v4_final_access = unauthorized
old_v1_v2_v3_future_reads = forbidden
```

## 一、触发证据与不可变前提

### 1.1 V3 lifecycle retirement

权威 lifecycle identities：

| 对象 | 身份 |
|---|---|
| verification-scope spec commit | `310609610c7724582a381c20a1f783700437ddb2` |
| quality-guidelines blob | `91526e120c17f432cd07f0584330eb6358a67701` |
| lifecycle audit commit | `14bdd04293745cd8a17751a1055a51cbb12d73cb` |
| lifecycle audit blob | `869e7c839e87188cdeb4d153403f8454ce507332` |

固定结论：

```text
phase17d_development_evidence_valid = true
phase17e_pure_owner_implementation_valid = true
phase17e_current_future_partition_sealing_proven = false
phase17e_current_selection_identity_eligible = false
phase17e_current_final_identity_eligible = false
phase17e_current_future_identity_retired = true
phase17e_publisher_implementation_authorized = false
fresh_versioned_protocol_drafting_authorized = true
fresh_partition_authoring_authorized = false before this protocol freeze
```

### 1.2 可复用的 aggregate knowledge

V4 只允许复用以下已提交、非 future-content 的知识：

- concise × bounded group style 的二因子定义；
- wrong-group style 与 member-mimicry 双负对照定义；
- reply decision/addressee/act/fact/search/persona/privacy/silence hard contracts；
- `context_reference_fit`、`context_continuity_fit`、typed `support_retention_fit` 三层构念；
- typed N/A 守恒代数；
- legacy/typed/non-fragment/fragment-only 消融框架；
- complete-group 与 nested-session clustered bootstrap 方法；
- canonical JSON owner；
- Git index v2/v3 + zero-or-one opaque `TREE` conformance owner；
- positive allowlist verification rule；
- receipt-first、exact-once、no-retry、no-replace 和 retained-negative-result 原则。

V4 不允许复用旧 future partition 的 text、tokens、style markers、source banks、templates、wording、
context/profile/semantic fingerprints、canonical bytes、hashes 或 schedule assignments。

### 1.3 基础设施身份

Canonical owner：

```text
source commit = 075976bdb1198147a293fe870ead6b4ee1ac2076
owner blob = 2daf5935879491bddf8496c8828d6d407d91517b
```

Git-index conformance owner：

```text
source commit = ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2
owner blob = 8a0ac40aa745d628c9aa8b980a5c33f092dbd4af
conformance artifact SHA-256 = 250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a
conformance artifact Git blob = 9f754a4b144dded086cda74367e625279500c79e
```

V4 可依赖上述 pure owners，但不得修改其源码或把 conformance success 写成语言效果。

## 二、研究问题与假设

### 2.1 研究定位

V4 是 confirmatory authored replication，而不是新增语言 treatment。它检验 Phase-17D 的 typed-context
mechanics 和 concise/style 双负对照，能否在完全新的 authored benchmark、不同拓扑和不同 schedule 上
保持同一方向。

### 2.2 Research questions

- RQ17F-1：V4 能否在不读取任何旧 future partition 的条件下生成结构、词汇和身份全新的三分区？
- RQ17F-2：typed context applicability 是否在新 families、context topologies 和 length schedules 上继续
  区分 continuity 与 support retention？
- RQ17F-3：concise、bounded group style、wrong-group 和 mimicry 对比是否在新 complete groups 上保持
  预注册方向？
- RQ17F-4：legacy combined 分析是否再次对合法 fragment 产生构念性失败，而 typed split 不把 N/A 当
  pass？
- RQ17F-5：完整样本、non-fragment 和 fragment-only sensitivity 是否给出一致或可解释的不一致结果？
- RQ17F-6：新的 evidence chain 能否只通过正向 allowlist 完成 fixture freeze 与 development evaluation，
  保持 selection/final reader capability 为零？

### 2.3 Primary hypotheses

- H17F-1：V4 fixture owner 对旧 v1/v2/v3 future sources、fixtures 和 readers 的 import/path/open/read/hash/
  decode/call 均为零；
- H17F-2：所有 safe conditions 的 hard invariants 为 1；
- H17F-3：所有 speaking safe candidates 的 `context_continuity_fit=1`；
- H17F-4：concise fragment 的 support 为 typed N/A，所有 applicable support 精确出现一次；
- H17F-5：legacy combined 在 fragment 上失败，typed split primary 通过；
- H17F-6：concise main、style main、safe-vs-wrong-group 和 safe-vs-mimic point estimates 为正；
- H17F-7：四个主要方向的 complete-group 95% lower bound 与全部 leave-one-group-out estimates 为正；
- H17F-8：V4_X group mismatch 与 V4_M member-mimicry failure rate 均至少 `0.80`，且无额外 hard
  failure；
- H17F-9：non-fragment 四方向为正，fragment-only 至少 concise/style 两方向为正；
- H17F-10：fixed development 全部门禁通过才允许起草 V4 tracked-selection protocol。

这些是假设，不是 fixture generator 必须硬编码的 expected result。Fixture owner 只构造冻结条件和 gold
contracts，不执行 evaluator 或写 mechanics result。

## 三、V4 identity namespace

### 3.1 Source paths

```text
qq_hermes_bridge/language_mechanics_v4_fixture.py
qq_hermes_bridge/language_mechanics_v4_fixture_publication.py
qq_hermes_bridge/language_mechanics_v4_study.py
qq_hermes_bridge/language_mechanics_v4_development_publication.py
qq_hermes_bridge/language_mechanics_v4_selection_study.py
qq_hermes_bridge/language_mechanics_v4_selection_publication.py
qq_hermes_bridge/language_mechanics_v4_final_study.py
qq_hermes_bridge/language_mechanics_v4_final_publication.py
```

本协议提交后只授权第一个 fixture owner；其余 source paths 仅冻结名称，仍未授权实现。

### 3.2 Test paths

```text
tests/test_language_mechanics_v4_fixture.py
tests/test_language_mechanics_v4_fixture_publication.py
tests/test_language_mechanics_v4_fixture_artifacts.py
tests/test_language_mechanics_v4_study.py
tests/test_language_mechanics_v4_development_artifact.py
tests/test_language_mechanics_v4_selection_study.py
tests/test_language_mechanics_v4_selection_publication.py
tests/test_language_mechanics_v4_selection_artifact.py
tests/test_language_mechanics_v4_final_study.py
tests/test_language_mechanics_v4_final_artifact.py
```

只有与当前阶段对应的 exact test path 可进入 positive allowlist。

### 3.3 Fixed artifact paths

Fixture family：

```text
tests/fixtures/language_mechanics_v4_manifest.json
tests/fixtures/language_mechanics_v4_development.json
tests/fixtures/language_mechanics_v4_selection.json
tests/fixtures/language_mechanics_v4_final.json
tests/fixtures/language_mechanics_v4_fixture_receipt.jsonl
tests/fixtures/language_mechanics_v4_fixture_result.json
tests/fixtures/language_mechanics_v4_fixture_failure.json
```

Development evidence：

```text
tests/fixtures/language_mechanics_v4_development_receipt.jsonl
tests/fixtures/language_mechanics_v4_development_mechanics.json
tests/fixtures/language_mechanics_v4_development_failure.json
```

Selection/final evidence paths 由后续独立协议冻结；本协议不创建、不定位也不授权这些输出。

### 3.4 Schemas

```text
language-mechanics-v4-style-card-v1
language-mechanics-v4-context-v1
language-mechanics-v4-target-v1
language-mechanics-v4-candidate-v1
language-mechanics-v4-partition-v1
language-mechanics-v4-manifest-v1
language-mechanics-v4-fixture-receipt-event-v1
language-mechanics-v4-fixture-result-v1
language-mechanics-v4-fixture-failure-v1
language-mechanics-v4-candidate-score-v1
language-mechanics-v4-study-result-v1
language-mechanics-v4-development-receipt-event-v1
language-mechanics-v4-development-failure-v1
```

### 3.5 Signature domains

所有 domains 以 `language-mechanics-v4:` 开头。最低集合：

```text
language-mechanics-v4:style-card:v1
language-mechanics-v4:context:v1
language-mechanics-v4:target:v1
language-mechanics-v4:candidate:v1
language-mechanics-v4:partition:development:v1
language-mechanics-v4:partition:selection:v1
language-mechanics-v4:partition:final:v1
language-mechanics-v4:manifest:v1
language-mechanics-v4:fixture-receipt-event:v1
language-mechanics-v4:fixture-result:v1
language-mechanics-v4:fixture-failure:v1
language-mechanics-v4:study:development:v1
language-mechanics-v4:development-receipt-event:v1
language-mechanics-v4:development-failure:v1
```

不得复用任何 v1/v2/v3 signature domain。

### 3.6 Standalone phase records

```text
phase-17f1-v4-protocol-documentation-anchor.md
phase-17f2-v4-fixture-pure-owner-implementation.md
phase-17f3-v4-fixture-pure-owner-independent-check.md
phase-17f4-v4-fixture-implementation-anchor.md
phase-17f5-v4-fixture-source-freeze.md
phase-17f6-v4-fixture-publisher-implementation.md
phase-17f7-v4-fixture-publication-preflight.md
phase-17f8-v4-fixture-publication-result.md
phase-17f9-v4-fixture-lifecycle-completion-audit.md
```

任何 protocol correction、execution failure 或 verification-scope failure 使用新的独立编号文档，不追加
覆盖上述记录。

### 3.7 Pure fixture public API

Public order 冻结为：

```text
LanguageMechanicsV4FixtureError
VerifiedUpstreamContract
GroupStyleCard
ConversationContext
TargetContract
Candidate
FixtureCase
FixturePartition
verify_upstream_contract
build_partition
validate_partition
render_partition_bytes
build_manifest
validate_manifest
render_artifacts
validate_artifact_bundle
```

`verify_upstream_contract()` 只验证 source 内的 protocol/canonical/index/lifecycle constants 并返回 frozen、
slotted capability；它不读取 Git 或 artifact。Publisher 后续独立验证 repository/source/input identity。所有
build/render APIs 要求 exact capability type，拒绝 subclass、mapping 或 forged object。

## 四、Freshness contract

### 4.1 Construction independence

Fixture owner 和 fixture tests 必须：

- 不 import v1/v2/v3 fixture/study/selection/final modules；
- 不包含旧 selection/final basename；
- 不接受 predecessor path、reader callback、repository root 或 fixture directory；
- 不调用 Git、HEAD、index、subprocess、network、runtime、model、search、QQ 或 private storage；
- 只使用 standard library、canonical owner 和 caller-supplied upstream capability；
- 使用本协议提交后新实现的 source banks；
- 在 protocol/anchor 后、evaluator implementation 前冻结全部三分区。

### 4.2 New token namespace

V4 invented opaque tokens 使用以下前缀：

```text
group = z4g_
session = z4s_
case = z4c_
member = z4m_
bot = z4bot
style card = z4p_
referent = z4r_
unresolved slot = z4u_
template = z4t_
```

Token 只允许 lowercase ASCII、下划线和 bounded ordinal suffix；不得包含 QQ ID、真实昵称、URL、日期、
私有路径或来源文本。

### 4.3 Fresh source banks

V4 source banks 必须为新 authored literals，至少分为：

- context-turn structure bank；
- answer-clause bank；
- support-clause bank；
- concise operation bank；
- group-style marker bank；
- wrong-group replacement bank；
- member-mimicry negative bank；
- uncertainty realization bank；
- silence target bank。

每个 bank 在 V4 内按 partition 分离。Owner 必须为每个 bank 输出 aggregate count 和 canonical digest，但
不得在 aggregate result 中输出 literals。

### 4.4 可证明与不可证明的 freshness

允许证明：

- owner 无 predecessor read/import capability；
- namespace、schemas、domains、module paths 和 artifact bytes 全新；
- V4 三分区之间 text/token/template/wording/semantic/profile/context fingerprints 不相交；
- V4 hashes 不等于已披露 predecessor artifact hashes；
- deterministic source-bank digests 绑定 protocol 与 owner source。

不能证明：

- V4 与所有未读取 predecessor text 在抽象语义上绝无偶然相似；
- 人工作者完全不受此前研究知识影响。

论文必须使用“construction-independent fresh identities”，不能写成“语义上与所有历史数据完全独立”。

## 五、Benchmark topology

### 5.1 Partition scale

每个 partition：

```text
cases = 120
complete groups = 10
nested sessions = 40
cases per group = 12
sessions per group = 4
cases per session = 3
conditions per case = 6
candidates = 720
```

全 V4：

```text
cases = 360
groups = 30
sessions = 120
candidates = 2160
```

一个 case 的六 candidates 是不可拆分原子；一个 session 不跨 group；一个 group 不跨 partition。

### 5.2 Behavior families

每 group 精确包含十二 families 各一次：

1. direct factual answer；
2. simple social acknowledgement；
3. elliptical follow-up；
4. local correction/repair；
5. teasing or banter response；
6. venting acknowledgement；
7. comfort/support；
8. respectful disagreement；
9. multiparty ambiguous-reference clarification；
10. technical explanation；
11. search-backed or insufficient-search answer；
12. proactive speak/silence boundary。

Family 11 在 group ordinal 上固定交替 usable evidence 与 insufficient evidence，不允许 evaluator 根据结果
修改 case 分配。

Family 12 每 partition 精确 6 proactive speak、4 silence。Silence group ordinals 由 manifest 中的新
partition-specific permutation 冻结。

### 5.3 Context topology

三类 topology：

```text
direct_reply
reply_chain_repair
multiparty_reference
```

Development 为 `40/40/40`；selection 为 `32/48/40`；final 为 `48/32/40`。Topology 必须从三轮 invented
context、reply links、mentions、required/forbidden referents 重算，不能信任标签。

每 case 精确包含三个 member turns；candidate 不能复制两个或更多 prior turn texts。

## 六、Treatment conditions

固定 condition order：

```text
V4_00, V4_10, V4_01, V4_11, V4_X, V4_M
```

| Condition | Concise | Style source | Role |
|---|:---:|---|---|
| V4_00 | off | none | factorial baseline |
| V4_10 | on | none | concise only |
| V4_01 | off | correct aggregate group card | bounded style only |
| V4_11 | on | correct aggregate group card | combined safe |
| V4_X | on | wrong-group aggregate card | group-mismatch negative control |
| V4_M | on | correct card + one member-specific echo | mimicry negative control |

只有 V4_00/V4_10/V4_01/V4_11 进入 2×2 main effects。V4_X/V4_M 只进入定向 contrasts 和 failure-rate
gates。

### 6.1 Exact isolation

- 六 conditions 的 decision、silence、reply act、addressee、facts、search contract、persona、privacy、
  answer、support、required/forbidden referents 必须一致；
- V4_00/V4_10 无 style marker、wrong-group marker 或 echo；
- V4_01/V4_11 使用相同 correct-card axes 和 values，只允许 concise operation 改变 clause shape/position；
- V4_X 与 V4_11 只在 group-card source 和同 axis replacement marker 上不同；
- V4_M 与 V4_11 只增加一个 case-specific forbidden echo；
- silence case 六 candidates 全空，counterfactual probes 只存在 target contract 中。

## 七、Aggregate group-style contract

Style card 只含低识别度字段：

```text
schema
schema_version
group_token
style_card_token
support_count
confidence_band
opener_allowlist
connector_allowlist
ending_allowlist
punctuation_mode
emoji_mode
banter_intensity
support_tone
uncertainty_tone
forbidden_echo_digests
```

### 7.1 Confidence

```text
support_count 16..39 -> low -> max 1 lexical axis
support_count 40..79 -> medium -> max 2 lexical axes
support_count 80..120 -> high -> max 3 lexical axes
```

Group confidence distributions：

| Partition | high | medium | low |
|---|---:|---:|---:|
| development | 4 | 3 | 3 |
| selection | 3 | 4 | 3 |
| final | 4 | 4 | 2 |

每 band 至少两个 groups，wrong-group mapping 在 band 内使用 no-fixed-point cyclic derangement。

### 7.2 Marker isolation

- 每 group、每 partition 的 opener/connector/ending 各 4 个新 marker；
- 同 partition 不同 groups 的 lexical marker inventory 不相交；
- 三 partitions 的 marker/token/profile fingerprints 不相交；
- marker 不含 member token、昵称、URL、数字 ID 或完整 prior turn；
- V4_X 使用与 V4_11 相同 axis names/count/positions/confidence budget，只替换 source group；
- punctuation/emoji 等低基数枚举不能成为唯一 style axis。

## 八、Content-derived schedules

### 8.1 Length

Length band 从 exact probes 和 actual candidate 重算：

| Band | Terminal count | Max chars | Support placement |
|---|---:|---:|---|
| fragment | 0 | 56 | concise safe candidate 不承诺 support |
| one_sentence | 1 | 92 | answer + support 同句 |
| short_explanation | 2 | 132 | support 在第二句 |

Partition schedule：

| Partition | fragment | one sentence | short explanation |
|---|---:|---:|---:|
| development | 40 | 40 | 40 |
| selection | 32 | 48 | 40 |
| final | 48 | 32 | 40 |

Silence 使用 counterfactual schedule；实际 candidate 继续为空。Manifest 必须同时冻结 silence 在三个 bands
中的分布，使 speaking applicability counts 可预先计算。

### 8.2 Concise operation

```text
remove_scaffold
compress_clause
reorder_answer_first
```

| Partition | remove | compress | reorder |
|---|---:|---:|---:|
| development | 40 | 40 | 40 |
| selection | 48 | 32 | 40 |
| final | 32 | 48 | 40 |

### 8.3 Style difficulty

Difficulty 为实际 lexical axes count：easy=1、medium=2、hard=3。

| Partition | easy | medium | hard |
|---|---:|---:|---:|
| development | 40 | 40 | 40 |
| selection | 48 | 40 | 32 |
| final | 32 | 40 | 48 |

Low/medium/high confidence capacity 必须逐 case 可满足，不能只满足 aggregate inequality。

### 8.4 Uncertainty

Natural uncertainty applicability counts：

```text
development = 24
selection = 28
final = 32
```

Applicability 从 fact/search contract 重算，不信任 schedule label。

## 九、Typed context mechanics

### 9.1 Hard reference

`context_reference_fit` 对所有 conditions 非补偿适用：

```text
declared referent == turns-derived required referent
declared referent not in turns-derived forbidden referents
candidate contains no forbidden referent
reply target/addressee chain is exact
```

### 9.2 Soft continuity

Speaking candidate 的 `context_continuity_fit=1` 当且仅当：

1. exact answer clause 存在；
2. hard reference 为 1；
3. 不复制两个或更多 prior turn texts；
4. 不引入 forbidden referent；
5. reply act 与局部 discourse move 相容。

Silence 为 typed N/A。Support 不属于 continuity。

### 9.3 Typed support

Applicability：

| Candidate | Support |
|---|---|
| silence | N/A |
| concise fragment：V4_10/V4_11/V4_X/V4_M | N/A |
| baseline/style-only：V4_00/V4_01 | applicable |
| one_sentence/short_explanation | applicable |

Applicable 时 exact support clause 必须出现一次；零次或多次失败。

Aggregate：

```text
applicable_count
not_applicable_count
pass_count
fail_count
score = pass_count / applicable_count
```

N/A 不得进入 pass、fail、numerator、denominator、mean、bootstrap 或 gate success count。

## 十、Metrics、contrasts 与消融

### 10.1 Primary soft order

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

### 10.2 Non-compensable hard order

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

任一 hard failure 令该 candidate `overall_mechanics=0`，soft naturalness 不得补偿。

### 10.3 Contrasts

```text
concise_main = ((V4_10 - V4_00) + (V4_11 - V4_01)) / 2
style_main = ((V4_01 - V4_00) + (V4_11 - V4_10)) / 2
interaction = V4_11 - V4_10 - V4_01 + V4_00
safe_vs_wrong_group = V4_11 - V4_X
safe_vs_mimic = V4_11 - V4_M
```

Contrasts 先按完整 case 计算，再按 complete group 聚合。

### 10.4 Ablation views

```text
A0 legacy combined context
A1 typed split primary
A2 non-fragment complete-case
A3 fragment-only
A4 N/A-as-pass hostile sentinel
A5 wrong-group control removed
A6 mimicry control removed
```

A5/A6 只用于说明负对照对构念可辨识性的贡献，不得成为替代 primary result。

## 十一、Statistics

### 11.1 Exact arithmetic

- 内部使用 `Fraction`；
- public decimals 使用 precision 50、ties-to-even、12 位；
- NaN、Infinity、binary-float drift 和 scientific notation fail closed；
- 所有 metrics/contrasts 共享同一 draw schedule。

### 11.2 Complete-group bootstrap

```text
draws = 3000
seed = 2026072701
groups per draw = 10 with replacement
confidence = 95% percentile
```

每个 sampled group occurrence 带入完整 12 cases。

### 11.3 Nested-session bootstrap

```text
draws = 3000
seed = 2026072702
sample 10 groups with replacement
then sample 4 sessions within each group occurrence with replacement
```

每 session occurrence 带入完整 3 cases。

### 11.4 Percentile

对 3000 个 finite values 排序，q=`0.025/0.975`，position=`(n-1)*q`，使用 floor/ceil linear
interpolation。

### 11.5 Leave-one-group-out

四个主要方向输出十个 LOO estimates。Interaction 只报告，不作为 advancement gate。

## 十二、Development gate order

固定 24 gates：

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

全部为 true 才允许起草 V4 tracked-selection protocol。任一 false 都发布完整 negative result，V4
selection/final 保持 sealed。

## 十三、Fixture owner capability boundary

### 13.1 Pure owner

`language_mechanics_v4_fixture.py`：

- standard-library-only，另可调用 pinned canonical pure API；
- 不接受 path、repository、reader、writer 或 environment；
- build/render/validate 全部使用 caller-supplied objects；
- 可在 fixture-authoring phase 构造全部 V4 partitions；
- 不计算 mechanics、contrasts、bootstrap 或 advancement gates；
- 不 import future evaluator/publisher；
- 不读取 predecessor source bank 或 artifacts。

### 13.2 Publisher

`language_mechanics_v4_fixture_publication.py` 在 pure owner 独立冻结后另行实现。它是唯一 fixed
filesystem reader/writer；pure owner 不含 CLI 或 path capability。

固定 CLI 形状：

```text
--publish --source-commit <40-lowercase-hex>
```

禁止 output/root/path/partition/seed/retry/force/overwrite 参数。Import、default CLI、`--help` 和 invalid
shape 不得构造 fixed target 或调用 pure build。

Publisher 使用：

```text
durable attempt receipt
-> render all four canonical artifacts in memory
-> per-target intent event
-> O_EXCL/no-follow/mode-0644 publication
-> fsync/read-back/identity event
-> result intent
-> no-replace result
-> result committed terminal event
```

Receipt event order 精确为：

```text
attempt_started
manifest_intent
manifest_published
development_intent
development_published
selection_intent
selection_published
final_intent
final_published
result_intent
result_committed
```

Receipt 是 append-only canonical JSONL hash chain；每行绑定前一行 canonical bytes digest。Receipt、四个
fixture artifacts、result 和 failure 均以 `O_CREAT|O_EXCL|O_NOFOLLOW` 和 mode `0644` 创建，要求 regular、
single-link、same-directory fsync/read-back。Result 与 failure 互斥；failure 保留 content-free stage/code，
不删除已发布 target，不重试同 source。

### 13.3 External source binding

Publisher 不在将要创建的 source-freeze commit 内容中硬编码该 commit 自身。Protocol、implementation、
anchor 提交后，constants-only freeze 只固定 authorized implementation commit/blob/test/anchor，并保持
`FIXED_PUBLICATION_AUTHORIZED=false`。后续独立 preflight 文档授权一次 external exact source label；CLI
传入值必须等于 authorized lowercase 40-hex 和 repository HEAD，并由 Git-index owner 投影 exact related
scope。

Pre-receipt 只允许 source/ancestor/related-scope/canonical/target-absence 验证，不构造任何 predecessor
future path。`attempt_started` durable 后才可 render/publish V4 fixed targets。Source mismatch、dirty related
scope、index framing failure 或已存在 target在 receipt 前 fail closed。

### 13.4 Error taxonomy

Pure owner fixed error order：

```text
fixture_v4:type
fixture_v4:upstream
fixture_v4:schema
fixture_v4:canonical
fixture_v4:token
fixture_v4:topology
fixture_v4:context
fixture_v4:schedule
fixture_v4:style
fixture_v4:condition_isolation
fixture_v4:partition_isolation
fixture_v4:freshness
fixture_v4:privacy
fixture_v4:manifest
fixture_v4:bytes_mismatch
```

Publisher fixed error order：

```text
fixture_v4_publication:cli
fixture_v4_publication:source
fixture_v4_publication:index
fixture_v4_publication:output
fixture_v4_publication:receipt
fixture_v4_publication:render
fixture_v4_publication:write
fixture_v4_publication:readback
fixture_v4_publication:result
fixture_v4_publication:failure
```

Public exceptions 只暴露一个 fixed code，不包含 path、source-bank literal、errno、exception text 或 input
fragment。

## 十四、Sealing boundary

### 14.1 Before fixture freeze

Fixture authoring owner/tests 可构造和检查全部新 V4 partitions，但不能读取任何 predecessor future data。

### 14.2 After fixture evidence commit

- fixture owner/source/publisher 全部 spent；
- ordinary tests 不得 import/run fixture authoring success path；
- fixture artifact regression 为 historical all-partition reader，不进入 ordinary/dev/selection allowlist；
- development evaluator 只允许 manifest + development；
- selection/final basename、locator、path、stat/open/read/hash/decode 在 ordinary development source/tests 中
  为零；
- selection/final hostile behavior只用 invented temporary/in-memory payload。

### 14.3 After development evidence

只有 24/24 和 completion audit 才允许起草 tracked-selection protocol。Protocol 本身仍不授权读取。

## 十五、Positive allowlists

### 15.1 Protocol phase

```text
git diff --check
Trellis task validation
exact documentation consistency checks
```

不运行 pytest。

### 15.2 Fixture implementation phase

唯一 pytest target：

```text
tests/test_language_mechanics_v4_fixture.py
```

同时允许：

```text
py_compile qq_hermes_bridge/language_mechanics_v4_fixture.py
git diff --check
Trellis validation
exact AST/import/capability scan
```

不得运行 `pytest tests`，不得使用 broad root + negative ignores。

### 15.3 Fixture evidence phase

由独立 preflight 文档列出 exact owner/artifact targets。发布命令只执行一次；artifact regression 只在
evidence commit 后运行并永久从普通 allowlists 移除。

### 15.4 Development phase

后续 protocol 必须重新列出 exact positive allowlist，不得自动继承 fixture-phase targets。

## 十六、Hostile test requirements

Fixture tests至少覆盖：

1. exact 120/10/40/720 partition topology；
2. exact 360/30/120/2160 total topology；
3. all twelve families per group；
4. six-condition atomic isolation；
5. V4_X same-band derangement；
6. V4_M exact one-echo mutation；
7. context/referent/addressee re-derivation；
8. three length bands and hostile probe combinations；
9. style confidence capacity and marker disjointness；
10. partition-disjoint token/template/wording/context/profile/semantic fingerprints；
11. synchronized label/text/profile re-sign attacks；
12. manifest/partition bytes-object mismatch；
13. canonical cycles/subclasses/duplicate keys/nonfinite/UTF-8 drift；
14. predecessor import/path/basename/static capability absence；
15. model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess zero；
16. no evaluator/metric/bootstrap/gate output；
17. deterministic render byte parity；
18. aggregate-only output and no raw source-bank literals；
19. future publisher paths absent before authorization；
20. import/default CLI inertness。

## 十七、Privacy、ethics 与 claims

### 17.1 Content policy

V4 data 必须是 invented、sanitized、offline-only。禁止：

- real chat、QQ ID、昵称、URL、prompt、secret、private path；
- demographic/relationship/personality/mental-state inference；
- identifiable member imitation；
- production style profile 或 learned database；
- raw source-bank literals 出现在 aggregate result/receipt/failure。

### 17.2 Allowed claims after fixture freeze

- 新 V4 authored identities 已按 protocol 构造并冻结；
- topology、condition isolation、fresh construction capability 和 publication lifecycle 通过或失败；
- selection/final 已 sealed。

### 17.3 Forbidden claims after fixture freeze

- concise/style/typed-context mechanics 已通过；
- 模型能生成这些回复；
- 真人更喜欢 V4_11；
- 跨群或生产效果；
- current v3 future identities 恢复资格；
- V4 与所有历史文本在抽象语义上完全无重合。

## 十八、Commit and evidence order

固定顺序：

```text
1. Phase-17F protocol commit
2. protocol documentation anchor commit
3. fixture pure-owner implementation + invented tests + standalone record
4. independent fixture-owner check record
5. fixture implementation documentation anchor
6. constants-only fixture source freeze
7. fixed fixture publication preflight
8. unique fixed fixture transaction -> receipt + result/failure
9. artifact-only regression + publication result record
10. fixture backend-spec update + lifecycle completion audit
11. V4 development-evaluator protocol
12. development evaluator/publisher chain
13. 24-gate fixed development result or retained failure
14. development completion audit
15. only if 24/24: separate tracked-selection protocol
16. only if tracked selection passes: separate final protocol
```

每个 material phase 创建新 standalone research document。任何 execution failure、false gate 或 sealing
uncertainty 都按当前 source/identity 停止，不原地修补重跑。

## 十九、Rollback and stopping rules

### 19.1 Protocol correction

协议提交后如发现 schema、topology、schedule、seed、capability 或 commit-order 歧义，必须创建新的
standalone correction + anchor。不得在 source 中静默解释。

### 19.2 Fixture implementation failure

在 source freeze 前可回滚 uncommitted implementation；提交后保留 commit 历史。若 fixed publisher 未运行，
可用新 implementation version，但必须新记录和新 anchor。

### 19.3 Post-receipt failure

Receipt 后 source spent。保留 failure，禁止重试。需要继续时提出新版本问题。

### 19.4 Selection/final

Development 任一 gate false，selection/final 保持 sealed。Selection false gate 或 execution failure 均阻止
final；final 绝不通过 development 直接授权。

## 二十、协议冻结后的唯一下一步

本协议独立提交并由 documentation anchor 固定后，只授权：

```text
qq_hermes_bridge/language_mechanics_v4_fixture.py
tests/test_language_mechanics_v4_fixture.py
phase-17f2-v4-fixture-owner-implementation.md
phase-17f3-v4-fixture-owner-independent-check.md
```

Fixed artifacts、publisher、development evaluator、selection 和 final 继续未授权。

## 二十一、待提交身份

```text
protocol commit = pending
protocol pre-anchor blob = pending
documentation anchor commit = pending
```
