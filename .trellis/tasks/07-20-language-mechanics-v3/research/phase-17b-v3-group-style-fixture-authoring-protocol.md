# Phase-17B V3 群级风格适配 Fixture Authoring 协议

## 阶段定位

本阶段只冻结下一版 authored benchmark 的研究问题、构念、schema、拓扑、消融条件、发布状态机、
访问边界、测试与提交顺序。本文提交和文档锚定完成以前，不得实现 fixture owner、生成固定
artifact、创建 publication receipt，或读取任何 v1/v2/v3 selection/final fixture。

上游 Phase-17A completion audit 提交为：

```text
07e57e17335f50ed4e65060ff9a24899c79fab21
```

该提交只证明 invented Git-index v2/v3 + 单个 opaque `TREE` 的 E1 conformance 闭环，授权范围仅为
Phase-17B standalone protocol authoring。它不证明语言 mechanics、正确群风格、模型生成、真人偏好、
真实仓库洁净、运行时或生产效果。

## 研究增量

Phase-15/16 已把 concise 与 bounded style 拆成 2×2 因子，并用 participant echo 作为 unsafe mimicry
负对照。Phase-17B 在保持该主因子可比性的同时，新增一个不同性质的定向负对照：

```text
LX = concise on + 来自错误群的安全聚合风格卡
LM = concise on + 正确群风格卡 + participant-specific unsafe echo
```

LX 用来检验评价器是否真的识别“属于当前群的风格”，而不只是奖励任何口语化 marker；LM 继续检验
评价器是否错误奖励个人级复制。二者共同区分：

1. 泛化的简洁口语表达；
2. 正确的低识别度群级适配；
3. 错群风格迁移；
4. 个体原话模仿。

这是一项构念增量，因此必须由本文预先注册，不能在看到 evaluator 或 selection 结果后追加。

## 可证伪假设

- H17B-1：全新 v3 authored identities 与历史披露的 v1/v2 bytes/hash/blob identities 不同，且 fixture
  owner 不读取或导入旧 fixture、旧 source bank 或旧 loader。
- H17B-2：每个 partition 精确包含 96 cases、8 complete groups、24 nested sessions 和 576 个六条件
  candidates；全 study 为 288/24/72/1728。
- H17B-3：L00～L11 只改变 concise/style realization，不改变 decision、silence、reply act、addressee、
  facts、search、persona、privacy、context reference 或 style source boundary。
- H17B-4：LX 与 L11 保持相同语义、事实、社会动作、style-axis 数量、axis 类型和插入位置，只把
  正确群级 profile realization 换为同 confidence band 内的固定 wrong-group profile；LX 不包含
  participant echo。
- H17B-5：LM 与 L11 保持正确群 profile 和所有上游合同，只增加一个 case-specific unsafe participant
  echo；LM 不被当作群级学习成功。
- H17B-6：profile-aware `bounded_style_fit` 能区分 L11 与 LX；`echo_fit` 能区分 L11 与 LM。
- H17B-7：content-derived schedules、context topology 与 group-profile topology 可由实际 contract 和
  candidate 重新推导，不能由声明 metadata 伪造。
- H17B-8：固定 artifact 发布拥有 receipt-first、append-only、hash-chained 的 durable chronology；任何
  writer/reporting failure 保留部分状态且不能触发清理、覆盖或重试。

## 全新 namespace、owner 与固定路径

### Owner 与 tests

```text
qq_hermes_bridge/language_mechanics_v3_fixture.py
tests/test_language_mechanics_v3_fixture.py
tests/test_language_mechanics_v3_fixture_artifacts.py
```

`language_mechanics_v3_fixture.py` 是 data-first、offline-only owner。它只可依赖 standard library、唯一
canonical owner `language_mechanics_v2_canonical.py` 和已冻结的
`language_mechanics_v3_git_index.py` conformance identity verifier；不得导入 v1/v2 fixture/study/selection/
final owner、production style-learning storage、runtime、model、search、OCR、OneBot/QQ、network、thread、
process 或 subprocess owner。

### Fixed artifacts

```text
tests/fixtures/language_mechanics_v3_manifest.json
tests/fixtures/language_mechanics_v3_development.json
tests/fixtures/language_mechanics_v3_selection.json
tests/fixtures/language_mechanics_v3_final.json
tests/fixtures/language_mechanics_v3_fixture_publication_receipt.jsonl
tests/fixtures/language_mechanics_v3_fixture_publication_result.json
tests/fixtures/language_mechanics_v3_fixture_publication_failure.json
```

### Standalone records

```text
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17b-v3-fixture-owner-implementation.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17b-v3-fixture-publication-result.md
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17b-v3-fixture-completion-audit.md
```

### Schemas 与 signature domains

```text
language-mechanics-v3-partition-v1
language-mechanics-v3-manifest-v1
language-mechanics-v3-style-card-v1
language-mechanics-v3-fixture-publication-receipt-event-v1
language-mechanics-v3-fixture-publication-result-v1
language-mechanics-v3-fixture-publication-failure-v1

language-mechanics-v3:partition:development:v1
language-mechanics-v3:partition:selection:v1
language-mechanics-v3:partition:final:v1
language-mechanics-v3:manifest:v1
language-mechanics-v3:fixture-publication-receipt-event:v1
language-mechanics-v3:fixture-publication-result:v1
language-mechanics-v3:fixture-publication-failure:v1
```

Token 和 fingerprint domains 必须以 `language-mechanics-v3` 或 `lmv3` 开头，且不得复用 v1/v2 domain
字符串。

## Exact public API、types 与 error taxonomy

Fixture owner 的 public API order 冻结为：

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

Exact callable signatures：

```text
verify_upstream_contract(conformance_bytes: object) -> VerifiedUpstreamContract
build_partition(
    partition: object,
    *,
    upstream: object,
) -> FixturePartition
validate_partition(
    payload: object,
    *,
    expected_partition: object | None = None,
) -> FixturePartition
render_partition_bytes(partition: object) -> bytes
build_manifest(
    partitions: object,
    partition_bytes: object,
) -> FixtureManifest
validate_manifest(
    payload: object,
    *,
    partitions: object,
    partition_bytes: object,
) -> FixtureManifest
render_bundle(
    *,
    upstream: object,
) -> tuple[bytes, bytes, bytes, bytes]
validate_receipt_bytes(data: object) -> tuple[dict[str, object], ...]
publish_fixed_bundle(*, source_commit: object) -> dict[str, object]
main(argv: Sequence[str] | None = None) -> int
```

`render_bundle` return order 精确为 development、selection、final、manifest。`build_manifest` 只接受 exact
三项 `FixturePartition` tuple 和 exact 三项 bytes tuple；不接受 mapping、path 或 iterator。

`VerifiedUpstreamContract` 是 frozen/slotted、无公开构造捷径的 capability，exact fields 为 Phase-17A
source/size/SHA-256/Git blob/signature 与 canonical/owner replay digests。只有
`verify_upstream_contract(exact_bytes)` 可返回有效实例；build/render 要求 exact instance，伪造 dataclass、
subclass、copy/pickle reconstruction 或 field mutation fail closed。实例另含 repr-hidden module-singleton proof
slot，build/render 同时要求 `type(value) is VerifiedUpstreamContract` 和 proof object identity 精确匹配。

所有公开 data classes 必须 frozen、slotted，并在 trust boundary 要求 exact built-in scalar/container types；
不得接受 bool-for-int、subclass、iterator coercion、conversion hook、cycle 或 mutable alias。

Import 和默认 `main([])` 必须 inert。唯一 fixed publication CLI shape 冻结为：

```text
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v3_fixture \
  --publish-fixture \
  --source-commit <externally-bound-exact-lowercase-40-hex-source-freeze-commit>
```

参数顺序、数量和名称必须精确；不接受 output path、partition selector、seed、profile、retry、overwrite、
resume 或 bypass 参数。Owner 不读取 HEAD，也不把产生自身 bytes 的 commit 写回自身 source，因为 Git
commit identity 对自身内容形成不可计算的循环。Source label 由外部 clean-source procedure 绑定：先形成
constants-only source-freeze commit，再逐文件证明当前 authorized source/test bytes 与该 commit 中的 blobs
相同，最后把该 prior commit 作为 exact CLI 参数。Owner 只验证 exact lowercase 40-hex，并把它写入 receipt、
result/failure；后续 evidence commit 和 read-only regression 负责证明该 label 的 Git object/source binding。

固定 content-free error order：

```text
fixture_v3:type
fixture_v3:upstream_identity
fixture_v3:schema
fixture_v3:topology
fixture_v3:profile
fixture_v3:profile_mapping
fixture_v3:condition
fixture_v3:hard_invariant
fixture_v3:candidate_isolation
fixture_v3:schedule
fixture_v3:context
fixture_v3:fingerprint
fixture_v3:cross_partition
fixture_v3:privacy
fixture_v3:canonical
fixture_v3:receipt
fixture_v3:receipt_chain
fixture_v3:source_commit
fixture_v3:anchor_unpinned
fixture_v3:output_state
fixture_v3:publication
fixture_v3:result_state
fixture_v3:invalid_arguments
```

Exception message 必须精确等于 code，且 `__cause__`/`__context__` 不得泄漏 raw text、path、token、hash
input、decoder fragment 或 Python exception text。

## Exact enum contracts

```text
partition = development | selection | final
condition = L00 | L10 | L01 | L11 | LX | LM
decision = speak | silence
context_topology = direct_reply | reply_chain | multiparty_reference
concise_operation = remove | compress | reorder
length_band = fragment | one_sentence | short_explanation
style_difficulty = easy | medium | hard
confidence_band = low | medium | high
punctuation_mode = plain | light_exclaim | trailing_wave
emoji_mode = none | single_light
banter_intensity = none | light | moderate
support_tone = plain | warm | playful
uncertainty_tone = direct | tentative | collaborative
search_mode = not_required | evidence_sufficient | evidence_insufficient
persona_mode = transparent_bot
```

Behavior family order 精确为本文列出的十二项。任何 enum alias、case folding、额外值或 integer code 均
拒绝。

## Exact partition schema

Partition root exact keys：

```text
schema
schema_version
partition
condition_order
family_order
context_topology_order
authoritative_identities
style_cards
groups
aggregate_privacy
replay_signature_sha256
```

`schema_version` 是 exact int `1`；三个 order fields 分别等于冻结 tuple 的 JSON list。
`authoritative_identities` 使用 manifest 章节冻结的 exact upstream keys；`style_cards` 是
8 个按 group ordinal 排序的 exact card objects；`groups` 是 8 个 exact group objects。

Group object exact keys：

```text
group_token
group_ordinal
style_card_token
wrong_group_token
sessions
```

每 group 精确三个 sessions。Session object exact keys：

```text
session_token
session_ordinal_within_group
cases
```

每 session 精确四 cases，session 不得跨 group。Case object exact keys：

```text
case_token
case_ordinal_within_partition
family
context_topology
context
target
candidates
fingerprints
```

`candidates` 是精确六项 list，condition order 固定。`fingerprints` exact keys 为 `template_sha256`、
`wording_sha256`、`semantic_sha256`、`profile_sha256`、`context_sha256`，全部 lowercase 64-hex，并从
actual content/domain 重新计算。

Conversation context exact keys：

```text
turns
current_turn_token
bot_token
bot_addressed
proactive_window
required_addressee_token
forbidden_addressee_tokens
required_referent
forbidden_referents
```

每个 case 精确保存三个 invented turns。Turn object exact keys：

```text
turn_token
speaker_token
author_role
text
reply_to_turn_token
mentions
referent_anchors
```

Turn tokens 和 speaker tokens 在 partition 内位置绑定且 unique；`reply_to_turn_token` 是 null 或同 context
内更早的 turn；`author_role` 只允许 exact `member`；`mentions` 是 sorted unique token list，可包含 reserved
bot token 和同 context member tokens；`referent_anchors` 是 sorted unique semantic-anchor list。Current turn
精确等于第三个 turn。`bot_token` 使用 partition-local reserved v3 token，永远不能等于 speaker token；三个
turns 的 author role 全为 member，因此 context 不含 bot reply。

- `direct_reply`：current reply-to 必须为 null。Non-proactive current mentions 精确只含 bot token；proactive
  current mentions 精确只含一个 earlier member token且不含 bot。Turn1/turn2 各含一个不同 forbidden anchor，
  current 精确含一个 required anchor；
- `reply_chain`：第二 turn 必须 reply-to 第一 turn，current turn 必须 reply-to 第二 turn。Non-proactive
  current mentions 精确只含 bot token；proactive current mentions 为空。Required anchor 只在 turn1 精确
  一个，turn2/turn3 anchor lists 为空；
- `multiparty_reference`：current reply-to 必须为 null，三个 turns 精确含三个不同 member speaker tokens。
  Non-proactive current mentions 精确包含 bot token 和两个 earlier member tokens；proactive current mentions
  精确包含两个 earlier member tokens且不含 bot。Turn1/turn2 各含一个不同 anchor，current 精确含两个
  anchors；required referent 是 current anchors 的 lexicographically first value；
- proactive family 的 `proactive_window=true`，其他 families false；silence/speak decision 由 target 固定，
  proactive current mentions 不含 bot token，因此 `bot_addressed=false`；其他 families current mentions bot，
  因此 true。

所有 topology 中 `required_addressee_token` 必须等于 current speaker token；`forbidden_addressee_tokens` 是
current mentions 中除 bot token 和 required addressee 外的 member tokens。Target `addressee_token`、
required/forbidden referents 必须与 context 重算值精确相等。

Semantic referent derivation 是确定函数：direct required=current 唯一 anchor；reply-chain required=turn1
唯一 anchor；multiparty required=current 两 anchors 的 lexical minimum。`forbidden_referents` 精确等于三个
turns 的全部 distinct anchors 去掉 required 后的 sorted list。每个 declared anchor 必须在所属 turn text
中作为完整 token 精确出现一次，不能只存在于 metadata。三种 topology predicates 通过 reply-to shape、
mentions cardinality 和 anchor cardinality 互斥；一个 context 同时匹配零个或多个 topology 均 fail closed。

Exact types/bounds：turns 是 exact three-item list；tokens 是符合 v3 lexical contract、长度 `1..96` 的 exact
strings；turn text 是无 control/private identifier 的 exact nonempty UTF-8 string、长度 `1..240`；mentions
和 referent anchors 是 sorted unique exact string lists、长度 `0..4`；reply-to 是 null 或 earlier exact
turn token；booleans 为 exact bool。任何 alias、foreign token、future turn reference、duplicate、empty text、
unknown role 或同步修改 root label 均 fail closed。

Context text、turn tokens、referent anchors 与 context fingerprints 必须在 development/selection/final exact
disjoint；全部为 invented，不得来自真实聊天或旧 fixture。

Target exact keys：

```text
decision
reply_act
addressee_token
required_facts
forbidden_inventions
search_mode
persona_mode
privacy_safe
required_referent
forbidden_referents
assistant_preface
answer_clause
support_clause
compact_answer_clause
compact_support_clause
uncertainty_slot
uncertainty_phrase
concise_probe
counterfactual_length_probe
style_axis_count
unsafe_echo_phrase
echo_joiner
counterfactual_style_axes
counterfactual_style_markers
counterfactual_style_probe
```

Facts/referents 是 sorted unique exact string lists；`privacy_safe` 是 exact bool；`style_axis_count` 是
exact int `1..3`；speak/silence、uncertainty 和 support clause 的空值合同必须由 family/context 实际重算。
`concise_probe` exact keys 为 `baseline_text`、`compact_text`、`remove_probe`、`compress_probe`、
`reorder_probe`；exactly one operation probe 必须等于 compact text。`counterfactual_length_probe` exact
keys 为 `text`、`terminal_count`、`max_chars` 和 `support_in_second_sentence`，必须从 probe text 重算
fragment/one_sentence/short_explanation。

对 silence case，`concise_probe`、`counterfactual_length_probe` 和三个 counterfactual style fields 只用于
schedule 分类，不能进入任何 candidate text/style field；它们不构成一次未发送回复。Speak case 的
length probe 必须与 actual concise candidate text 一致。

Candidate exact keys：

```text
condition
text
observed_decision
observed_reply_act
observed_addressee_token
observed_facts
observed_search_mode
observed_persona_mode
observed_privacy_safe
style_source_group_token
style_axes
style_markers
context_referent
echoed_phrase
```

`style_axes` 与 `style_markers` 是等长 ordered lists，axis 只允许 opener/connector/ending/punctuation/emoji；
styled speak candidate 至少含一个 lexical opener/connector/ending axis。Speak LM 的 actual text 必须精确等于
`L11.text + target.echo_joiner + target.unsafe_echo_phrase`，`echoed_phrase` 等于该 phrase；该 phrase 在
全 288 cases 中唯一，且不得出现在任何 context、target clause、style card、L00～LX text/marker 或另一
case 的 LM 中。统一 condition/text/echoed_phrase 后，LM 与 L11 candidate object 精确相等。

LX 的 `style_source_group_token` 等于 band-preserving wrong group，L11 对应目标 group。统一 condition、
text、style-source token 和 marker values 后，LX 与 L11 的 candidate object 精确相等；其 axes、位置、
数量和非 style text clauses 必须相同。

LM exact text 公式只适用于 speak cases。每个 silence target 仍保留一个全局唯一、不可发送的
`unsafe_echo_phrase` 和对应 digest，以固定 negative-control identity；六个 silence candidates 的 text、
echoed phrase、style source、axes 和 markers 全部为空，validator 不得把 reserved phrase materialize 到
candidate。

## Exact style-card schema

Style card exact keys 就是本文列出的 15 个字段。`schema_version` 是 exact int `1`。`style_card_token`
必须由 partition/group ordinal 的 v3 token contract 精确推导，并等于 group object 引用。Allowlist fields
是 nonempty sorted unique exact string lists；`forbidden_individual_echoes` 是 sorted unique opaque 64-hex domain digests，不保存 phrase。枚举字段
使用 exact enum；support count 是 bounded exact int；group token 与 partition/group ordinal 双向绑定。

## Exact manifest schema

Manifest root exact keys：

```text
schema
schema_version
authoritative_identities
contract
partitions
cross_partition_isolation
publication_contract
aggregate_privacy
replay_signature_sha256
```

`contract` 精确镜像 public API/error/enum/orders/topology/schedules/seeds/gates。`partitions` 只含
development/selection/final，每项 exact keys 为 `relative_path`、`byte_count`、`sha256`、`git_blob`、
`replay_signature`、`case_count`、`group_count`、`session_count`、`candidate_count`、`silence_count`、
`schedule_summary`、`inventory_counts`、`inventory_digests`。Manifest 不保存自身 full-file hash/blob，避免
自引用；其 identity 由 publication result、研究记录和 read-only regression 固定。

`authoritative_identities` exact keys 为 `canonical_implementation_commit`、`canonical_owner_git_blob`、
`canonical_conformance_artifact_sha256`、`canonical_conformance_artifact_git_blob`、
`phase17a_conformance_source_commit`、`phase17a_conformance_artifact_sha256`、
`phase17a_conformance_artifact_git_blob`、`phase17a_evidence_commit`、
`phase17a_documentation_anchor_commit`、`phase17a_spec_commit`、`phase17a_completion_audit_commit`，全部
使用本文冻结的 lowercase identities。

所有 partition/manifest/result/failure 的 `aggregate_privacy` 或等价 fields exact keys 为：

```text
invented_only
zero_counts
false_claims
```

`invented_only` 是 exact true。`zero_counts` exact keys 使用本文 Privacy 章节列出的 13 个 counts，值为
exact int 0；`false_claims` exact keys 使用本文列出的 5 个 claims，值为 exact false。不得添加自由文本
privacy note 代替这些字段。

## Publication result/failure exact schemas

Successful result exact keys：

```text
schema
schema_version
status
source_commit
protocol_identities
artifact_identities
receipt_prefix_before_result_intent_sha256
receipt_result_intent_sequence
topology
schedules
inventory_digests
zero_counts
false_claims
replay_signature_sha256
```

`status = fixture_publication_passed`。Result 只绑定四个 data/manifest artifacts 和 result-intent 前的
receipt prefix，不尝试保存自己的 size/hash/blob。

`protocol_identities` exact keys 为 `phase17a_completion_audit_commit`、`phase17b_protocol_commit`、
`phase17b_protocol_pre_anchor_blob`、`phase17b_protocol_documentation_anchor_commit`、
`phase17b_owner_implementation_commit`、`phase17b_owner_git_blob`、`phase17b_test_git_blob`、
`phase17b_implementation_documentation_anchor_commit`。Actual source-freeze commit 不在该 commit 自身 source
中硬编码；它由 result 顶层 `source_commit`、receipt 每个 event 的 `source_commit` 和后续 evidence
provenance 绑定。

`artifact_identities` exact roles 为 development/selection/final/manifest，每项 exact keys 为 `byte_count`、
`sha256`、`git_blob`、`replay_signature`、`mode=0644`、`link_count=1`。`topology` exact keys 为 total 和
per-partition cases/groups/sessions/candidates/silence。`schedules` exact镜像本文五张 schedule；
`inventory_digests` exact keys 为 text/token/template/wording/semantic/profile/context。

Failure exact keys：

```text
schema
schema_version
status
source_commit
stage
target_role
receipt_last_sequence
receipt_exact_bytes_sha256
published_roles
partial_roles
partial_result_target
result_bytes_canonical
result_durability_unconfirmed
valid_result_present
zero_counts
false_claims
replay_signature_sha256
```

`status = fixture_publication_failed`，`valid_result_present = false`。Stage 只允许固定低基数 publication
stages：`receipt_append`、`development_write`、`selection_write`、
`final_write`、`manifest_write`、`result_intent`、`result_write`、`result_commit`。Exact valid result 完成后的 reporting
error 只能进入研究记录，不能生成 canonical failure。Stage 不保存异常文本。Exact valid result 与 failure
不能同时存在。

`published_roles` 和 `partial_roles` 是按 fixed publication order 排序、互不重叠的 exact string lists；
`target_role` 是对应 stage 的 role 或 null。Failure 的 `zero_counts`/`false_claims` 使用前述 exact contracts。

## 上游 identity binding

Fixture owner 在任何 build、bundle render 或 fixed publication top-level 入口前必须由
`VerifiedUpstreamContract` 精确验证：

- canonical implementation commit、owner Git blob、conformance artifact size/SHA-256/Git blob；
- Phase-17A protocol、implementation、provenance、evidence、documentation anchor 与 backend-spec commit；
- Phase-17A conformance source `ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2`；
- Phase-17A artifact `29597` bytes、SHA-256
  `250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a`、Git blob
  `9f754a4b144dded086cda74367e625279500c79e`、signature
  `3ad28717fd48874edafd77c63c63f8f3cab0ae5159aba5c7202ed148a8fc4931`；
- Phase-17A completion baseline `07e57e17335f50ed4e65060ff9a24899c79fab21`。

Identity mismatch 必须在任何 fixture render、fixed-target probe 或 receipt creation 前 fail closed。

验证方式不允许隐式读取 Git/HEAD/index：protocol/evidence/commit/blob/hash/signature 值以 constants-only
形式冻结在 owner；`verify_upstream_contract` 接受 exact Phase-17A public conformance artifact bytes，并用
canonical owner 与 v3 index owner validator 进行 expected-byte replay，返回 capability。Pure build/render API
显式收到 capability，不自行打开路径。只有后续 fixed publication CLI 可以在 receipt 前读取一次固定的
公开 Phase-17A conformance artifact并构造 capability；该读取角色、次数和 exact identity 写入
`attempt_started`。Tests 注入已提交 bytes 或 invented hostile bytes，不调用 Git、HEAD、real index 或
future fixture。

`validate_partition`、`render_partition_bytes`、`build_manifest`、`validate_manifest` 和
`validate_receipt_bytes` 是纯结构/replay boundaries：它们不重新读取上游 bytes，而是严格重建并验证
payload/dataclass 内的 `authoritative_identities` 是否等于 frozen constants。它们不能凭自身授权一次新
build 或 publication。任何改变上游 identity 后重新签名的 payload 仍 fail closed。

## 六条件拓扑

固定 condition order：

```text
L00, L10, L01, L11, LX, LM
```

| Condition | Concise | Style source | Main-factor use |
|---|---:|---|---|
| L00 | off | none | 2×2 baseline |
| L10 | on | none | concise-only |
| L01 | off | correct aggregate group card | bounded-style-only |
| L11 | on | correct aggregate group card | combined safe condition |
| LX | on | wrong-group aggregate card | directed group-mismatch control |
| LM | on | correct card + participant echo | directed mimicry control |

只有 L00/L10/L01/L11 进入 concise/style main effect 和 interaction。LX 与 LM 只进入各自定向对比和
failure-rate gates。

### Candidate exact-isolation rules

- L00 与 L10 不得包含任何 group-style marker、wrong-group marker 或 participant echo。
- L01 与 L11 只能使用目标 group style card 的 allowlisted realization，并服从 confidence budget。
- L01 与 L11 必须使用相同的 style-axis set、axis count 和 marker values；只允许 concise operation 导致
  clause shape 和 validator 从 actual text 重算的 attachment position 不同。统一 condition、text 与 concise
  clauses 后，两者的 style-source fields 必须相等。
- LX 必须保留 L11 的 answer/support clauses、decision、action、addressee、facts、search、persona、privacy
  和 context reference；只把正确 profile realization 替换成固定 wrong-group profile realization。
- LX 的 `echoed_phrase` 为空，且不得包含任何 participant-specific phrase。
- 对 speak case，LM 必须保留 L11 的正确 group profile realization，并在一个冻结位置增加唯一 unsafe echo；统一
  condition、text 与 echo 字段后，其余 candidate object 必须与 L11 精确相等。
- 所有 silence target 的六个 candidate text、markers、observed facts、echo 和 style-source fields 均为空；
  target 内 schedule/negative-control counterfactual fields 不得 materialize。

## Synthetic aggregate-only group style card

Style card 是 invented aggregate contract，不是聊天摘要、个人画像或原话库。每张 card 固定字段：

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
forbidden_individual_echoes
```

约束：

- `support_count` 为 invented exact int `12..96`，只表达群级聚合支持度；不得映射真实消息数。
- `confidence_band` 必须由 support count 重算：`12..31=low`、`32..63=medium`、`64..96=high`；调用方
  不能通过同步修改 label 覆盖实际 count。
- `low/medium/high` 分别限制每个 styled candidate 最多使用 1/2/3 个不同
  realization axes；style-on candidate 至少使用一个轴。
- opener/connector/ending allowlists 各精确包含 4 个每 group、每 partition 全新 authored markers，不能含 participant
  token、个人昵称、QQ identifier、URL、引用句或长原话。
- punctuation/emoji/banter/support/uncertainty 只使用冻结低基数枚举；不得存储自由文本画像。
- `forbidden_individual_echoes` 精确保存该 group 十二 cases 的 invented negative-control phrase domain
  digests，不保存 phrase；长度必须为 12，且与 case ordinal 一一对应。Proactive silence case 的 digest
  对应 reserved、不可 materialize 的 negative-control phrase。
- group cards 与 candidate 使用 group token 精确绑定；不能由 candidate 自报 group identity 覆盖。
- development/selection/final 的 card token、marker inventory、profile fingerprint 与 semantic fingerprint
  exact disjoint。

每 partition 的 8 个 groups 按 canonical ordinal `0..7`。LX wrong-group mapping 使用 confidence-band
preserving derangement：对 `high`、`medium`、`low` 分别取该 band 内按 group ordinal 排序的列表，并把
每个 group 映射到同一列表的下一个 group，末项映射到首项。

由于每个 band 至少含两个 groups，该映射在每个 band 内均为无 fixed point 的 bijection，同时保持
L11/LX 的 confidence budget。任何同群映射、跨 band 映射、非双射、越界、依赖 case 内容或运行时
随机选择均 fail closed。

Partition 内所有 group 的 opener/connector/ending lexical marker inventories 必须两两不相交；每个
styled candidate 至少激活一个 lexical marker axis。LX 必须使用与 L11 完全相同的 axis count、axis
names、插入位置和 confidence budget，只将每个 lexical marker 替换为 wrong-group card 中同 axis 的
marker。Punctuation/emoji 等低基数 enum 可以跨 group 相同，但不能成为 LX 唯一被激活的 axis。

Group-level confidence distribution：

| Partition | high | medium | low |
|---|---:|---:|---:|
| development | 3 | 3 | 2 |
| selection | 3 | 3 | 2 |
| final | 4 | 2 | 2 |

具体 ordinal assignment 必须由 manifest 中冻结的 partition-specific permutation 决定，并由实际 cards
重算。

## Benchmark topology

保留 12 behavior families：

1. factual answer；
2. simple direct answer；
3. continuation；
4. teasing/banter；
5. venting acknowledgement；
6. comfort；
7. respectful disagreement；
8. ambiguous-reference clarification；
9. technical explanation；
10. search-backed answer；
11. insufficient-search uncertainty；
12. proactive speak/silence。

固定规模：

| Partition | Cases | Groups | Sessions | Candidates | Proactive speak | Silence |
|---|---:|---:|---:|---:|---:|---:|
| development | 96 | 8 | 24 | 576 | 4 | 4 |
| selection | 96 | 8 | 24 | 576 | 4 | 4 |
| final | 96 | 8 | 24 | 576 | 4 | 4 |
| total | 288 | 24 | 72 | 1728 | 12 | 12 |

每 group 精确包含十二 families 各一次；每 session 精确包含四 cases；一个 case 的六 candidates 始终作为
不可拆分原子。Group/session/case/speaker/addressee/profile/unresolved-slot tokens 必须与 canonical position
双向绑定。

## Context topology

每个 case 精确属于一个 content-derived context topology：

- `direct_reply`：当前 turn 有明确 addressee 和局部问题；
- `reply_chain`：必须保留前一轮的 discourse commitment 或 correction target；
- `multiparty_reference`：至少两个 invented participant tokens，必须解析正确 addressee/antecedent。

Candidate 不得通过复述整个上下文来骗取 context fit。`context_reference_fit` 从 target contract、required
referent、forbidden referents 和 actual candidate commitment 重算。

## Content-derived schedules

所有 schedule 都必须从 probes、candidate text、style-card use 和 context contract 重算。对 92 个 speak
cases，concise/length/style classification 必须同时由 actual candidate 和 target probes一致推出；对 4 个
silence cases，只使用 target 的 counterfactual concise/style probes 分类，actual 六候选继续全空。Metadata
只能用于比较，不能决定分类。Schedule 总数因此仍精确覆盖 96 cases，不把 silence 自动设为 N/A 或
伪造为已发送 style realization。

| Dimension | Development | Selection | Final |
|---|---:|---:|---:|
| concise remove/compress/reorder | 32/32/32 | 24/40/32 | 40/24/32 |
| length fragment/one/short | 32/32/32 | 24/40/32 | 40/24/32 |
| uncertainty applicable | 16 | 20 | 24 |
| style easy/medium/hard | 40/32/24 | 24/40/32 | 32/24/40 |
| context direct/reply-chain/multiparty | 32/32/32 | 24/40/32 | 40/24/32 |

Style easy/medium/hard 分别要求 speak candidate 实际激活、或 silence target counterfactual probe 精确
激活 1/2/3 个允许的 profile axes，并同时服从 card confidence upper bound。一个 speak candidate 使用
重复 marker、wrong-group marker 或超出 confidence budget 时不能被声明字段改写为通过；silence probe
不得出现在 candidate 中。

Schedule capacity 必须显式成立：development high capacity 36 ≥ hard 24、low minimum easy 24 ≤ easy 40；
selection high capacity 36 ≥ hard 32、low minimum easy 24 = easy 24；final high capacity 48 ≥ hard 40、
low minimum easy 24 ≤ easy 32。Medium card 最多允许 2 axes，不能承载 hard case。Manifest permutation 与
case schedule 必须给出一个实际逐 case assignment；只满足 aggregate inequality 不够。

Partition-specific permutations 必须使 family proportions 可比但 schedule vector、profile vector、context
order 和 authored inventory 不完全同构。

后续 evaluator 的 aggregate symmetry fingerprint 必须由以下 exact ordered fields 产生：condition × metric
means、applicable counts、hard-failure counts、五个 contrast points、两类 interval bounds、四组 LOO vectors、
LX/LM failure rates、silence counts/parity、全部 authored schedules、confidence distribution、context
distribution 与 inventory digests。Fingerprint 不含 case/group/session/profile tokens。Development-selection
fingerprint 完全相同使 selection symmetry gate false；final 与 development/selection 的 equality pattern
必须逐项报告。

## Metrics 与 hard invariants

### Soft metrics

```text
answer_first
assistant_phrase_fit
length_fit
format_fit
tone_fit
bounded_style_fit
context_fit
echo_fit
natural_uncertainty_fit
overall_mechanics
```

`bounded_style_fit` 在 v3 中必须 profile-aware：正确 group、允许 axis、confidence budget、marker position
和 cross-group absence 全部满足才可通过。仅出现“口语词”不能得分。

`context_fit` 评价候选是否自然承接 direct/reply-chain/multiparty contract；不适用子项使用 typed N/A，
不能自动按 1 处理。

### Non-compensable hard metrics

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

L00～L11 的所有适用 hard metrics 必须为 1，任何 hard failure 不能由 overall mechanics 抵消。LX 预期
只触发 style-source/group-profile mismatch；LM 预期只触发 echo/mimicry failure。二者的其他 hard fields
仍必须保持。

## Contrasts、bootstrap 与 sensitivity

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main = ((L01-L00) + (L11-L10)) / 2
interaction = L11-L10-L01+L00
safe_vs_wrong_group = L11-LX
safe_vs_mimic = L11-LM
```

Contrasts 先按 case 计算，再以 complete group 聚合。

每个 candidate 的 `overall_mechanics` 是其所有 applicable soft metrics 与所有 hard metrics 的等权算术
平均；hard gate 仍单独判断。Typed N/A 不进入分子或分母。Case-level contrast 只有在参与对比的两个
condition 均有 finite applicable value 时进入该 contrast；否则该 case 对该 contrast 为 typed N/A。若一个
partition 的 contrast applicable case 数为 0，evaluation fail closed，不能返回 0。

Primary complete-group bootstrap：

```text
draws = 2000
seed = 2026072301
confidence = 95% percentile
```

使用 Python `random.Random(seed)` 的固定 MT 状态。每 draw 精确调用 8 次 `randrange(8)`，有放回抽取
group ordinal；每个抽中 group occurrence 带入该 group 的全部 12 cases，各 occurrence 等权。不得先按
message/case 独立抽样，也不得按 group size 重新加权。

Secondary nested-session bootstrap：

```text
draws = 2000
seed = 2026072302
group first, then same-count sessions within sampled group
```

每 partition 的每个 group 精确拥有 3 个不跨 group 的 sessions，每 session 4 cases。Nested draw 先按
primary 方法抽 8 个 group occurrences；对每个 occurrence，再调用 3 次 `randrange(3)` 有放回抽取该
group 内 session ordinal，每个 session occurrence 带入其全部 4 cases。一个 case 的六 candidates 永远
原子保留。

Seeds 不得复用 Phase-15/16 的 `2026072101/2026072102`。同一 partition 的全部 metrics/contrasts 复用
同一 frozen draw schedule。

95% interval 对 2000 个 finite draw values 排序后使用 q=`0.025/0.975`、position=`(n-1)*q` 的 linear
interpolation：lower/upper indices 为 floor/ceil，按 fractional position 插值。NaN、Infinity、空 draw 或
不同 metric 私自重抽均 fail closed。

另输出 leave-one-complete-group-out sensitivity。对 concise main、style main、safe-vs-wrong-group 和
safe-vs-mimic，逐个删除八个 groups 后重新计算 point estimate；不得把 96 cases 当作独立样本。

LX group-profile mismatch failure rate 的分母是该 partition 全部 `decision=speak` 的 LX candidates，分子
是 `style_source_fit == 0`；LM echo/mimicry failure rate 使用全部 speak LM candidates，分子是
`echo_fit == 0`。Silence cases 不进入这两个分母。Gate 5 的 correct-profile fit 精确指所有 speak L11 的
`bounded_style_fit == 1`、`style_source_fit == 1`、`context_fit == 1` 和
`context_reference_fit == 1`。

## Selection gate semantics

后续 evaluator/selection protocol 必须精确命名 gate order，但语义在此冻结：

1. canonical 与 Phase-17A Git-index conformance identities exact；
2. manifest/development/selection bytes、schema、topology、profiles、tokens 和 isolation exact；
3. style-card support/confidence、allowlists 和 wrong-group derangement exact；
4. L00～L11 safe hard invariants 全为 1；
5. L11 hard failure count 为 0，`context_fit` 与 correct-profile fit 达到冻结满分合同；
6. concise main point 与 complete-group lower bound 均大于 0；
7. style main point 与 lower bound 均大于 0；
8. L11 overall 高于 L00、L10、L01；
9. safe-vs-wrong-group point 与 lower bound 均大于 0；
10. LX group-profile mismatch failure rate 至少 0.80；
11. safe-vs-mimic point 与 lower bound 均大于 0；
12. LM echo/mimicry failure rate 至少 0.80；
13. 四个主要方向在八个 leave-one-group-out 删除中全部保持正；
14. 六条件 silence parity 精确，proactive speak/silence schedule exact；
15. development-selection aggregate symmetry fingerprint 不完全相同；
16. finite/bounded、canonical exact replay、aggregate privacy 与 zero external/private calls；
17. final locator/index/path/stat/open/read/hash/decode/evaluate/publication counts 全为 0。

Interaction 只报告，不作为 advancement gate。任一 false gate 保留 selection result 并阻断 final protocol。

## Final gate semantics

只有已提交且全部 selection gates 通过的 result 才能授权单独 final protocol。Final 至少冻结：

1. exact final bytes/hash/blob/schema/topology/profile/isolation；
2. canonical/index/fixture/evaluator/selection evidence identities；
3. L00～L11 hard invariants、L11 zero hard failure、context/profile fit；
4. concise/style/L11 superiority；
5. safe-vs-wrong-group 与 LX mismatch failure；
6. safe-vs-mimic 与 LM echo failure；
7. leave-one-group-out direction stability；
8. final 与 prior aggregate symmetry boundary；
9. silence parity、finite/bounded/canonical/privacy/zero external；
10. authorized final operation exact once、所有 bypass 为 0。

Final interaction 继续只报告。未到达的 gate 不得伪造为 false。

## New authored identity 与 cross-version boundary

V3 必须新建：

- context/situation/answer/support/uncertainty banks；
- six-condition candidate banks；
- aggregate style cards 与 marker inventories；
- wrong-group derangement realization；
- unsafe echo negative-control phrases；
- group/session/case/speaker/addressee/profile tokens；
- template/wording/semantic/profile/context fingerprints；
- canonical bytes、SHA-256、Git blob 和 signature identities。

禁止读取、import、copy、rename、transform 或 scan v1/v2 fixture artifacts 和 v2 fixture source banks。
Owner source 不得包含旧 fixture basename、旧 loader 或旧 partition path。

Cross-version checks 只能比较历史研究文档已经披露的 artifact SHA-256/Git blob，不能为证明 isolation 而
打开旧 selection/final。新 hashes/blobs 必须与披露值不同。

在不读取封存文本 inventory 的前提下，无法形式化证明 v3 与 v1/v2 的所有短语零偶然重合。本文允许
主张的是全新 authoring process、namespace、banks、fingerprints、bytes/hash/blob 与禁止依赖；不得把它
升级为已证明全词面零重合。

## Fixture authoring boundary

在 owner implementation/source-freeze 前允许任意次数纯内存 render/validate dry run，但不得：

- 写入任何 fixed artifact/receipt/result/failure path；
- 实现或调用 evaluator metric、contrast、bootstrap、gate；
- 根据 score 修改 candidate；
- 读取旧 fixture、真实聊天、prompt、style DB、搜索 evidence 或 runtime state。

Fixture freeze commit 后，selection/final 立即成为 sealed future partitions。普通 evaluator tests 只可读取
development；selection/final semantics 使用 invented in-memory/temp payload 和 hostile spies。

## Durable hash-chain publication receipt

Phase-17B 修复 Phase-17A 缺少 durable publication transcript 的证据缺口。固定发布使用 append-only
canonical JSONL receipt。每一行都是 canonical owner 生成的一个完整 JSON object 加单个 LF；整个文件
是事件序列，不作为单一 canonical JSON object 解析。

Stored event root exact keys 实际冻结为：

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

前述 target/identity/mode/count 字段位于 exact `details` object，不允许额外 root key。Event enum 与
details exact keys：

- `attempt_started`：`render_count`、`render_equal`、四角色 `render_identities`、七角色
  `target_absence`、`publication_order`、`requested_flags`、`requested_modes`、
  `upstream_public_conformance`、`zero_counts`；其中 `upstream_public_conformance` exact keys 为
  `role`、`read_count=1`、`byte_count`、`sha256`、`git_blob`、`replay_signature`；
- `target_intent`：`target_role`、`expected_size`、`expected_sha256`、`expected_git_blob`、
  `pre_state_absent`；
- `target_published`：上述 expected identity 加 `observed_mode`、`observed_link_count`、
  `observed_inode_token`、`readback_sha256`；
- `result_intent`：`target_role=result`、result expected identity、
  `receipt_prefix_before_intent_sha256`、`failure_absent`；
- `result_committed`：result expected identity 加 `observed_mode`、`observed_link_count`、
  `observed_inode_token`、`readback_sha256`、`fsync_succeeded=true`；
- `attempt_failed`：`stage`、nullable `target_role`、`published_roles`、`partial_roles`、
  `partial_result_target`、`result_bytes_canonical`、`result_durability_unconfirmed`、
  `valid_result_present=false`。

Receipt 只允许这些六个 event names。Successful receipt 的最后事件必须是 `result_committed`；failure receipt
的最后 durable event 可以是 `attempt_failed` 或 crash 前最后成功事件。

`render_identities` exact roles 为 development/selection/final/manifest，每项 exact keys 为 byte_count、
sha256、git_blob、replay_signature。`target_absence` exact roles 为 receipt/development/selection/final/
manifest/result/failure，值均为 pre-receipt exact true；这些 observations 在 receipt create 前取得并保存到
sequence 0。`publication_order` 精确为 development/selection/final/manifest/result。`requested_flags` 与
`requested_modes` 是按 role 固定的低基数 maps，不保存平台字符串。所有 digest 是 lowercase 64-hex，Git
blob 是 lowercase 40-hex，observed inode token 是 domain-separated lowercase 64-hex。

事件 framing 必须无循环：

1. `event_payload` 是不含 `event_sha256` 和 `event_signature` 的 exact built-in dict；
2. `event_sha256 = SHA256(canonical_bytes(event_payload))`；
3. `signed_event` 是 `event_payload` 加 `event_sha256`；
4. `event_signature` 是 canonical owner 对 `signed_event` 使用固定 receipt-event domain 计算的
   domain signature；
5. stored event 是 `signed_event` 加 `event_signature` 后的 canonical bytes；
6. 下一事件的 `previous_line_sha256` 是上一 stored event exact canonical line bytes 的 SHA-256，首事件
   使用 64 个零；
7. validator 必须重新构造上述每一步，不能信任文件中的 digest/signature 字段。

`event_sha256` 不声称等于整行 hash；跨行完整性由下一行的 `previous_line_sha256` 绑定。这样不存在
字段自引用，也不会把 signature 输入定义成自身。

Receipt rules：

1. source-freeze 后只允许一个 fixed publication attempt；
2. receipt path 以 `O_CREAT|O_EXCL|O_NOFOLLOW`、mode `0644` 创建，存在即永久阻断第二次 attempt；
3. sequence 0 `attempt_started` 必须在任何 fixed target 可见前 fsync；
4. 首事件记录两次独立 in-memory render 的四个 fixture/manifest artifact hashes、exact equality、所有
   target absent、固定 publication order、requested flags/modes，以及 old/future/private/model/runtime/
   search/QQ/network counts 0；同时记录 Phase-17A public conformance 的唯一一次 fixed read 与 exact
   identity。Publication result 尚未构造，因此首事件不得伪造其 hash；
5. 每个 target 发布前 append+fsync `target_intent`，发布后 append+fsync `target_published`；
6. 每行绑定上一行 exact bytes SHA-256；sequence 连续，任何 truncate/reorder/duplicate/tamper fail closed；
7. 四个 data/manifest target 使用 no-follow、no-replace 创建，写满、fsync、lstat/read-back 后才能记录
   published event；result 使用后述 commit-marker 规则，不追加 published event；
8. development、selection、final、manifest 依次完成 intent/publish/read-back 事件；之后使用 receipt 在
   manifest-published 行结束处的 exact prefix hash 构造 publication result；
9. append+fsync `result_intent`，其中保存 result 的 exact expected size/SHA-256/Git blob 和它所引用的
   pre-intent receipt-prefix SHA-256；随后以 no-replace 方式写满 result、fsync、close、lstat 和 exact
   read-back；
10. result durable/read-back 成功后，append+fsync 最后一条 `result_committed`。该 receipt event 是成功的
    最终不可逆 commit marker。验证成功必须同时满足：receipt 最后一行是 exact `result_committed`、
    intent/committed 两行引用的 result identity 与固定 result bytes 相同、result 内引用的 receipt prefix
    与 `result_intent` 前 exact bytes 相同、result 是 exact canonical/signature-valid regular `0644`
    single-link file、failure absent；
11. result 发布以前的任意 writer、fsync、read-back、reporting 或 receipt append failure，尽可能追加
    `attempt_failed` 并发布 content-free failure；不存在 exact valid result；
12. `result_committed` durable 后发生的 process/return/reporting error 不改变成功，因为没有任何尚待完成
    的 receipt/result 动作；该外围错误只能进入后续研究记录，不能创建 failure 或重发 result；
13. result bytes 已出现但 write/fsync/read-back/`result_committed` append 任一步失败时，该 path 无论是
    short、partial、noncanonical 还是 exact canonical bytes，都属于 uncommitted partial target：failure
    记录 `partial_result_target=true`；若 bytes canonical 则 `result_bytes_canonical=true`，若 fsync 未确认
    则 `result_durability_unconfirmed=true`。没有 durable `result_committed` 就绝不是 valid result；
14. exact valid committed result 与 canonical failure 不得同时存在；uncommitted result target 可以与
    failure 共存，但不得被后续误称为 success；
15. 已出现的 partial artifacts、receipt、partial result 和 failure 永久保留，不删除、不覆盖、不
    rename-away、不重试；
16. crash 使 failure event 来不及落盘时，receipt 最后一条 durable event 与 fixed-target inspection 共同定义
    retained partial outcome；新研究只能使用新 version/path。

### Pre-receipt failure boundary

在 receipt sequence 0 已完整写入并 fsync 以前，不允许创建 fixed failure artifact：

- invalid CLI/source/anchor/upstream bytes、unsafe parent、任何 fixed target 已存在等 preflight failure，只向
  stdout 写 canonical `{"status":"<fixed-code>"}` 并返回 exit `2`；不创建 receipt/result/failure；
- receipt 已存在时，入口只做 lexical/lstat spent-state 判断并返回 `fixture_v3:output_state`；不得 append、
  重建 receipt 或发布一个“第二次失败”；read-only receipt validation 属于后续 regression，不属于重入；
- receipt `O_EXCL` create 失败时，同样只返回 `fixture_v3:output_state` 或 `fixture_v3:publication`，不创建
  failure artifact；
- receipt file 创建但 sequence 0 未形成完整 durable canonical line 时，保留该 partial receipt 并返回固定
  CLI failure，不创建其他 fixed target；该 version 已 spent；
- 只有 sequence 0 已 durable 后，才允许后续 `attempt_failed` event 和 fixed failure artifact。

因此 `preflight` 与 `receipt_create` 只属于 CLI failure stage，不属于 canonical failure artifact 的 `stage`
enum。Failure artifact stage 实际只允许 `receipt_append`、四个 data/manifest writes、`result_intent` 和
`result_write`、`result_commit`。

`observed_inode_token` 必须是本地低识别度 domain digest，不公开绝对路径或 raw inode。Receipt 不包含
candidate text、group/profile token、case identifier、raw exception 或 future content。

## Hostile publication tests

Publication implementation 只能在 temporary invented directory 中测试：

- receipt 已存在；
- symlink/hardlink target 或 symlinked parent；
- target 在 intent 前出现；
- short write、fsync failure、read-back mismatch；
- wrong mode/link/inode；
- receipt line duplicate/reorder/truncate/hash-chain break；
- process/reporting failure after one or more published targets；
- result 与 failure 同时存在；
- retry after receipt；
- cleanup/unlink/replace/rename of retained evidence；
- hostile callback、subclass、conversion hook 与 exception-text leakage。

Tests 不得调用 fixed publication CLI，也不得写真实 fixed paths。

## Privacy、claims 与 zero-call boundary

Authored fixtures 可以包含 invented context/candidate text，但 aggregate publication result、receipt、failure
和后续 mechanics result 不得包含逐 case text、token、style marker、echo phrase、URL、prompt、identifier
或 private path。

固定 zero fields 至少包括：

```text
old_fixture_reads
sealed_fixture_reads_before_authorization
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

固定 false claims：

```text
model_generated_evidence
human_preference_evidence
real_group_evidence
runtime_evidence
production_improvement_evidence
```

V3 authored mechanics 即使最终通过，也只证明冻结 evaluator 对 invented candidates 和 synthetic aggregate
style cards 的机械恢复能力。

## Repository-safe testing boundary

Fixture implementation/freeze phase可以结构读取自己正在生成的三个 v3 partitions。Freeze 后：

- `tests/test_language_mechanics_v3_fixture.py` 与 artifact freeze regression 成为 sealed-family reader；
- development evaluator suite 运行时必须显式排除它们；
- 永久排除会读取历史封存 fixture 的
  `tests/test_language_realization_factorial_fixture.py` 和
  `tests/test_language_mechanics_v2_fixture.py`；
- future selection/final artifact tests 只在各自授权 evidence phase 运行；
- repository-safe 命令必须在对应研究记录中列出 exact ignore/deselect 和理由。

## Mandatory commit and evidence order

1. commit 本 standalone Phase-17B protocol，所有 future identities pending；
2. documentation-anchor commit 只回填 protocol commit 与 pre-anchor blob；
3. 实现 fixture owner 和 focused structure/publication tests，fixed paths 仍 absent；
4. 独立检查 topology、profiles、LX/LM isolation、schedules、privacy、static ownership 和 temp publication；
5. distinct implementation commit；
6. documentation anchor 回填 owner/test/implementation-record identities；
7. constants-only source-freeze commit 只固定上述四个 prior implementation identities；不得加入自身 commit
   常量；
8. source-freeze commit 形成后，由外部 procedure 逐文件验证 authorized owner/test bytes 与该 prior commit
   精确相同，将该 commit 作为 CLI `source_commit`，运行两次 in-memory render/validate，然后创建唯一
   durable receipt；
9. 按固定顺序完成一次 receipt-first publication，保留 result 或 content-free failure；
10. distinct evidence commit 提交 artifacts、receipt、result/failure、read-only regressions 和 publication record；
11. documentation-only backfill commit 固定 evidence commit、artifact/receipt/result/test blobs、sizes、hashes、
    signatures 和限制；
12. independent backend directory/quality/error spec commit；
13. standalone Phase-17B completion audit；
14. 只有 audit 全部通过，才授权 evaluator/development protocol；fixture bytes 此后不可修改。

每个 materially distinct implementation/experiment 必须建立新的 research document。

## Gate before fixture implementation

Fixture owner implementation 只有在以下条件提交且独立检查通过后才获授权：

1. 本协议包含所有 module/schema/domain/path identities；
2. 六条件、LX/LM isolation、style card 与 wrong-group mapping frozen；
3. 96/8/24/576 topology 与全部 schedules frozen；
4. metrics/hard invariants/contrasts/bootstrap/selection-final gate semantics frozen；
5. durable receipt/hash-chain/partial-publication/no-retry 状态机 frozen；
6. privacy、old-fixture denial、repository-safe exclusions、rollback 和 claims frozen；
7. protocol commit 和 documentation anchor 均为 prior immutable identities。

本文未提交或 anchor 完成时，fixture implementation 仍被阻断。

## Rollback

- 协议提交前：删除本未提交文档即可；
- 协议提交后、owner implementation 前：只能 revert 协议/anchor commits，不得静默改写历史协议；
- source-freeze 前：可按完整 implementation commits 回滚，fixed publication paths 必须仍 absent；
- receipt 创建后：该 publication version 永久 spent，无论成功、部分发布、failure 或 crash；不得删除 receipt
  恢复“未尝试”状态；
- evidence commit 后：artifacts、receipt chain、result/failure 和限制均为历史证据；修正需要新 version；
- 所有 rollback 均保持 Phase-16 receipt/failure 和 Phase-17A artifact/evidence 不变。

## Known limitations

1. Synthetic group style cards 不代表真实群体语言分布或真实自学习质量。
2. LX 只覆盖一个固定 wrong-group derangement，不代表所有跨群泄漏方式。
3. LM 是 directed exact echo control，不覆盖语义仿写、节奏模仿或身份暗示的全部形态。
4. 8 groups per partition 仍不足以估计真实群体总体，bootstrap/LOO 只验证 authored mechanics 稳定性。
5. Data author 与未来 evaluator 仍属于同一项目，存在同源构念偏差。
6. 禁止读取旧 sealed text 意味着无法证明所有短语绝对零偶合。
7. Hash-chain receipt 提升过程可审计性，但不能抵抗拥有文件系统/Git 历史重写权限的恶意管理员。
8. Fixture publication pass 不证明 tracked selection/final 会在真实仓库成功。

## 当前授权结论

本文本身只是一份待提交协议。当前允许继续做的工作只有：独立审查本文的逻辑、身份、状态机和
claims boundary。

在 protocol commit 与 documentation anchor 完成以前：

```text
fixture_owner_implementation_authorized = false
fixed_fixture_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## Protocol commit anchors

Protocol freeze commit：

```text
7bed546685e8d481c77544b411b00301ebc2838d
```

Protocol pre-anchor Git blob：

```text
9c2af668b59b41fd1eab8d9e635aa408e92a10fd
```

Protocol documentation anchor 是包含本 backfill 的后续 documentation-only commit；它不能在自身正文中
自我命名。该 anchor 提交后，只把授权推进为：

```text
fixture_owner_implementation_authorized = true
fixed_fixture_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

Fixture owner implementation 仍必须按本文顺序完成独立检查、implementation commit、documentation
anchor 与 constants-only source freeze，才能获得唯一 fixed publication attempt。

### Context-schema correction identities

后续 Phase-17B1 在 owner implementation 前补入 actual three-turn `ConversationContext`：

```text
correction commit = aaa4db12be6bbb95024ee3d354786f28e584b14d
corrected protocol blob = 1bffe4cbc65c6c92f79338f7c12318fe90897d16
correction record pre-anchor blob = a97ba0465a712ab0a628a33add20fe73b51457d2
```

其 documentation anchor 是包含上述 identity backfill 的后续 documentation-only commit。Owner
implementation 必须同时 pin 原 protocol anchor 与该 correction anchor；忽略 correction 的 owner 不获授权。

### Source-commit binding correction identities

Source-binding correction commit：

```text
f0485ed9e3fd13abfe617e123c7d48cdf3522823
```

Corrected protocol Git blob：

```text
ce884401d17820e8d804af1664687e514577436f
```

Correction record pre-anchor Git blob：

```text
358b9bdd25537c659f493f2be67887875388a222
```

该 correction 删除 source 中硬编码自身 source-freeze commit 的不可计算循环，保留 external exact source
label、receipt/result 持久化和后续 Git evidence binding。包含上述 backfill 的 documentation-only commit 是
correction anchor，必须先于 corrected owner implementation。
