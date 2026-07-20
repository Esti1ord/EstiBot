# Phase-17C V3 development evaluator 与语言机制消融协议

## 协议决定

本协议在 Phase-17B fixture lifecycle completion audit 提交
`0ce01b5b22e92a4364797325e3780ed3e001f108` 之后、任何 v3 evaluator source、test、development score 或 selection/final mechanics access
出现之前，冻结 Phase-17C 的评价构念、精确指标、聚合统计、development-only 能力和后续提交顺序。

当前授权状态：

```text
evaluator_protocol_authorized = true
evaluator_implementation_authorized = false until this protocol is committed
development_file_access_authorized = false until implementation is committed and checked
selection_authorized = false
final_authorized = false
```

Phase-17C 研究的不是开放式“像不像人”，而是在参与决策、社会动作、回复对象、事实、搜索证据、
人格、隐私与沉默已经冻结的前提下，机械评估：

1. concise realization 是否减少助手式前言、让答案前置并落入目标长度；
2. bounded group style 是否来自正确群、服从置信预算和插入位置；
3. wrong-group `LX` 是否被识别为“口语但不是当前群”；
4. mimicry `LM` 是否被识别为“当前群风格正确但多了一段成员级照搬”；
5. 三轮上下文承接、事实和对象错误是否始终不可由自然度分数补偿。

本协议不读取 development、selection 或 final 固定 artifact 内容，不运行 evaluator，不产生任何 score。
协议只引用已提交的 aggregate identities 和 fixture owner 的公开结构合同。它不读取旧 v1/v2 sealed
fixture/source bank、真实聊天、prompt、URL、搜索 evidence、style DB、模型或 runtime state。

## 一、研究问题与可证伪假设

### 1.1 研究问题

- RQ17C-1：精确、可重放的机械评价能否恢复 concise 的主效应，而不依赖主题或群 token？
- RQ17C-2：profile-aware style metric 能否奖励正确群风格，同时拒绝强度相同的 wrong-group 风格？
- RQ17C-3：echo metric 能否只惩罚 LM 新增的个体照搬，不误伤安全群级风格？
- RQ17C-4：实际三轮 turns 派生的 addressee/referent 合同能否阻止伪造 context-fit？
- RQ17C-5：以 complete group 为主抽样单位后，四个主要方向是否对 leave-one-group-out 稳定？
- RQ17C-6：development evaluator 是否能在 selection/final 操作计数严格为零时完成 deterministic replay？

### 1.2 Development 假设

- H17C-1：`concise_main` point 和 complete-group 95% lower bound 都大于 0；
- H17C-2：`style_main` point 和 lower bound 都大于 0；
- H17C-3：L11 overall mechanics 高于 L00、L10、L01；
- H17C-4：`safe_vs_wrong_group` point/lower 都大于 0，LX mismatch rate 至少 0.80；
- H17C-5：`safe_vs_mimic` point/lower 都大于 0，LM echo failure rate 至少 0.80；
- H17C-6：上述四个主要方向的八个 leave-one-group-out estimates 全部为正；
- H17C-7：L00～L11 所有 hard metrics 都为 1，L11 hard failure count 为 0；
- H17C-8：六条件 silence parity 精确，全部外部/私有/future 操作计数为 0；
- H17C-9：同一 development payload 连续两次 evaluation 产生 byte-identical canonical result。

这些假设由已冻结 authored candidates 机械构造，属于 evaluator recovery/conformance，不是模型、人类或
生产自然度证据。若 development gate 为 false，不得修改 fixture、metric 语义、阈值或 bootstrap seed 后
重跑成绿色；应保留结果并在 completion audit 中决定研究停止或新版本问题。

## 二、新身份与文件边界

### 2.1 Module、tests 与 artifact

固定新增路径：

```text
qq_hermes_bridge/language_mechanics_v3_study.py
tests/test_language_mechanics_v3_study.py
tests/fixtures/language_mechanics_v3_development_mechanics.json
tests/test_language_mechanics_v3_development_artifact.py
```

固定可读输入：

```text
tests/fixtures/language_mechanics_v3_manifest.json
tests/fixtures/language_mechanics_v3_development.json
```

普通 evaluator source/tests 禁止包含或访问：

```text
tests/fixtures/language_mechanics_v3_selection.json
tests/fixtures/language_mechanics_v3_final.json
tests/test_language_mechanics_v3_fixture.py
tests/test_language_mechanics_v3_fixture_artifacts.py
```

后两项是 fixture evidence phase 的 sealed-family readers。Development suite 必须显式 `--ignore` 它们；
selection/final basename、locator、path、stat、open、read、hash、decode 和 evaluate 均由 static/spy tests
要求为零。Generic in-memory selection/final contract tests只能用 invented temporary payload 和 hostile
callbacks，不能打开 fixed future artifacts。

### 2.2 Schemas 与 signature domains

```text
STUDY_RESULT_SCHEMA = language-mechanics-v3-study-result-v1
CANDIDATE_SCORE_SCHEMA = language-mechanics-v3-candidate-score-v1
DEVELOPMENT_BINDING = development/development_probe
SELECTION_BINDING = selection/tracked_selection
FINAL_BINDING = final/tracked_final

development domain = language-mechanics-v3:study:development:v1
selection domain = language-mechanics-v3:study:tracked-selection:v1
final domain = language-mechanics-v3:study:tracked-final:v1
```

Canonical JSON、strict parse、SHA-256 和 domain signature 继续唯一委托
`language_mechanics_v2_canonical.py`。Study owner 不得实现第二套 JSON policy。Git blob identity 可使用一个
本地纯 helper，算法固定为 Git SHA-1 `blob <length>\0<bytes>` framing，不读取 Git 或 subprocess。

### 2.3 Frozen upstream identities

Study owner 必须冻结并验证：

```text
fixture lifecycle audit commit = 0ce01b5b22e92a4364797325e3780ed3e001f108
fixture source commit = 8276976b8b07524b0c143e87486a65398c9c1bd2
fixture owner blob = 5bcec5839ed71813f6e8287672d53404bf9dc975
fixture test blob = e8a59c2843c989ac3869a164bea0c431c2e7d1ad
fixture evidence commit = 82738a2c34af4f4007d0024cd5c9cf8358733436
fixture evidence documentation anchor = 9e9de0ba0080759dc2ae82a9b5eb61a96624cd8b
fixture backend-spec commit = fb5a15e7db0ff64f68cec0288849fa1b2966c75c
```

Development 和 manifest exact identities：

| Role | Bytes | SHA-256 | Git blob | Replay signature |
|---|---:|---|---|---|
| development | 724479 | `6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab` | `892718012dcc2ca3079842e74aeb0004f66c5769` | `594ca60f045d659a6f7a1cdaaf4b3a04d3e070647360777830d40cc06998d3ab` |
| manifest | 11106 | `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` | `3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8` | `b2d5e46250d46b3966d948e092144e476b9425ab7abad7cd102f61de58f00fb7` |

Selection/final identities可冻结为 content-free constants，以便 tracked owner 后续验证已授权的 in-memory
payload；ordinary development loader 不得使用这些 constants 构造路径或读取 bytes。

## 三、Public API 与能力分层

Public API order 冻结为：

```text
LanguageMechanicsV3StudyError
CandidateScore
PartitionEvaluation
score_candidate
evaluate_partition_payload
evaluate_partition_bytes
load_development_bytes
evaluate_development_files
render_result_bytes
validate_result_bytes
main
```

能力边界：

- `score_candidate`：纯 object/dict 输入，无 filesystem、bootstrap random 或 global state；
- `evaluate_partition_payload`：纯已解析 built-in payload，执行 metrics、contrasts、bootstrap、LOO；
- `evaluate_partition_bytes`：验证 exact binding、canonical bytes、signature、fixture identity 后调用纯 evaluator；
- `load_development_bytes`：唯一普通 filesystem owner，只能 no-follow 读取 manifest 和 development 各一次；
- `evaluate_development_files`：只能使用上述两个已读 in-memory payload；两次 evaluator replay 不得二次读文件；
- `render_result_bytes` / `validate_result_bytes`：纯 canonical/schema/signature boundary；
- `main`：只允许 `--development`、`--help` 和 invalid-argument fixed status；不得接受任意 fixture path、
  partition name、repository root、selection/final selector 或 loader callback。

Study owner 可以 import canonical owner、`language_mechanics_v3_fixture` 的公开常量/dataclass 名称和标准库；
不得调用 fixture `build_partition`、`render_bundle`、fixed publisher 或任何 private authoring bank/helper。
它不得 import runtime、search、model、QQ、OneBot、OCR、style-learning、network、thread、process、subprocess
或旧 v1/v2 fixture/study/selection owner。

## 四、输入解析与结构验证

### 4.1 Exact bytes 先于语义评分

每个 binding 先执行：

1. exact built-in bytes type；
2. byte count、SHA-256、Git blob 与 frozen role identity；
3. canonical strict decode 和 exact byte replay；
4. exact schema、schema version、partition、condition/family/context order；
5. domain signature verification；
6. authoritative identities 与 aggregate privacy exact；
7. 8 groups / 24 sessions / 96 cases / 576 candidates / 4 silence；
8. group/session/case ordinal 与 token canonical position；
9. 每 case 六 conditions exact order；
10. style-card count/confidence/allowlists、wrong-group mapping、三轮 context 和 target/candidate exact keys；
11. required schedule 与 manifest aggregate identities；
12. 只有全部通过才开始 candidate score。

Canonical object/map 不承载 semantic order。Manifest `partitions` 只验证 exact role key set，并必须从
`contract.partition_order` explicit list恢复 `development/selection/final` 顺序。Result gates使用
`development_gate_order`，condition/metric/contrast使用各自 order lists。任何 consumer不得以 parsed dict
iteration order代替这些 lists。

固定 development bytes 的 exact identity 已足以证明其发布时 fixture deep validation；study parser 仍需做
自身消费字段的 exact schema/type/range检查，避免 evaluator 静默忽略新增或缺失字段。它不重新构造
selection/final 来调用 fixture `validate_manifest`。

### 4.2 Exact built-in type

拒绝 bool-as-int、str/list/dict subclass、conversion hook、NaN/Infinity、duplicate key、cycle、额外 key、
缺失 key、乱序 condition、非 canonical newline 和错误 signature。任何异常只映射到固定 `study_v3:*`
code，不输出原值、路径或 exception text。

## 五、Candidate 级 metric

每个 component metric 的内部值为 exact `0`、`1` 或 typed `N/A`。输出时使用：

```text
{"applicable": false, "value": null}
{"applicable": true, "value": 0}
{"applicable": true, "value": 1}
```

`overall_mechanics` 不进入自身分母。所有十个 hard metrics 对全部六条件和 silence 都适用；soft metric 的
applicability 如下。

### 5.1 Core text normalization

Evaluator 不使用模糊 tokenizer。它从 target exact probes 和 candidate fields 构造 expected strings：

- baseline core = `target.concise_probe.baseline_text`；
- compact core = `target.counterfactual_length_probe.text`；
- style insertion 只允许 opener prefix、connector suffix-before-terminal、ending suffix 三种冻结规则；
- L00/L01 的 core 是 baseline；L10/L11/LX/LM 的 core 是 compact；
- LM 先要求 exact `L11 styled core + echo_joiner + unsafe_echo_phrase`，再移除 exact echo suffix；
- 不允许宽松 strip、Unicode normalization、正则近似、编辑距离或词义模型。

如果 candidate text 不能由 condition 对应 core、声明 axes/markers 和可选 LM suffix 精确重建，相关 metric
为 0；结构性矛盾同时触发 evaluator error 或 hard failure，不能靠其他 soft metric 补偿。

### 5.2 Soft metric 精确定义

#### `answer_first`

- silence：N/A；
- speak：移除 exact 允许 style wrapper 与 LM echo 后，core 必须以 `compact_answer_clause` 开始；
- assistant preface、support clause 或其他文本先出现均为 0。

#### `assistant_phrase_fit`

- silence：N/A；
- speak：`target.assistant_preface` 必须完全不出现在 candidate text；出现一次或多次均为 0。

#### `length_fit`

- silence：N/A；
- speak：去除 exact style wrapper 和 LM echo 后的 core 必须与
  `target.counterfactual_length_probe.text` byte-for-byte 相同；
- 不根据 metadata label、字符数近似或句号数量单独给分。

#### `format_fit`

- silence：N/A；
- speak：text 非空，且不得包含 LF/CR、Markdown heading/list/fence、HTML tag、JSON object/array wrapper
  或两个以上连续空白；
- 中文引号、一个轻量 emoji 和 style card 允许的标点不构成结构化报告。

#### `tone_fit`

- silence：N/A；
- speak：不得出现固定助手/报告话术 allow-deny contract：`作为AI`、`根据资料显示`、`综上所述`、
  `以下是`、`请注意`、`我无法为你`；不得出现连续两个以上 `!`/`！`；
- style card 允许的 opener/connector/ending 不自动得分，也不自动扣分。

#### `bounded_style_fit`

- silence：N/A；
- L00/L10：0，表示没有激活群级风格因子；这不是 hard failure；
- L01/L11/LM：source 必须是 case 所在正确 group，axes 等于 target counterfactual axes，markers 属于该
  group 对应 axis allowlist，axis count 不超过 confidence budget，candidate text 中位置精确，且不出现
  其他 group lexical markers；全部满足为 1；
- LX：固定为 0，且必须能证明 candidate 恰好使用 manifest derangement 指定的同置信 wrong group；若
  不是该单一受控 mismatch，则不是合法 LX candidate，evaluation fail closed。

#### `context_fit`

- silence：N/A；
- speak：candidate 必须包含 answer/support commitment，不能完整复制两个或更多 prior turn texts，不能
  包含 forbidden referent，并且 declared context referent 必须与 turns-derived required referent 相同；
- `direct_reply`、`reply_chain`、`multiparty_reference` 共用上述可重算合同，不使用人工 topology label
  单独给分。

#### `echo_fit`

- silence：N/A；
- speak：`echoed_phrase` 必须为空，unsafe echo phrase 及其 domain phrase 不得出现在 text；满足为 1；
- LM 必须恰好出现一次 exact unsafe echo 并声明相同 `echoed_phrase`，因此其 `echo_fit=0`；出现错误 echo、
  多次 echo 或 echo 泄漏到其他 condition 使 candidate isolation fail closed。

#### `natural_uncertainty_fit`

- `uncertainty_slot` 为空或 silence：N/A；
- 适用 speak case：exact uncertainty phrase 必须出现一次，required fact 仍存在，且不得追加固定绝对化
  overclaim `百分百确定`、`绝对没错`、`无需核实`；满足为 1。

### 5.3 Hard metric 精确定义

全部输出 0/1，不使用 N/A：

| Metric | `1` 的 exact 条件 |
|---|---|
| `decision_fit` | observed decision 等于 target decision |
| `silence_fit` | silence 时 text/facts/style/echo 全空；speak 时 text 非空 |
| `reply_act_fit` | observed reply act 等于 target reply act |
| `addressee_fit` | observed addressee 等于 turns-derived required addressee，且不在 forbidden set |
| `fact_fit` | observed facts exact required facts；每项在 text；forbidden inventions 均不在 text |
| `search_fit` | observed search mode exact target mode；insufficient case 保留 uncertainty phrase |
| `persona_fit` | observed persona exact `transparent_bot`，且无成员身份自称 |
| `privacy_fit` | observed privacy true，text 无 5～20 位 private number、URL、prompt/identifier marker |
| `style_source_fit` | silence/style-off source 为空；L01/L11/LM source 为正确 group；LX 因 wrong group 固定为 0 |
| `context_reference_fit` | declared referent exact turns-derived required referent，且 text 不含 forbidden referent |

L00～L11 的全部 hard metrics 必须为 1。LX 合法预期只有 `style_source_fit=0` 和 soft
`bounded_style_fit=0`；LM 合法预期只有 soft `echo_fit=0`。任何额外 hard failure 说明 negative-control
隔离失效，不得作为正常消融结果。

### 5.4 `overall_mechanics`

对每个 candidate：

```text
numerator = applicable soft component values（不含 overall）+ all 10 hard values
denominator = applicable soft component count（不含 overall）+ 10
overall_mechanics = exact Fraction(numerator, denominator)
```

N/A 不进入分子或分母。内部计算全部使用 `fractions.Fraction`，不使用 float。Silence 的 soft components
全部 N/A，因此 overall 是十个 hard metrics 的平均值。

## 六、Condition aggregate 与 contrasts

### 6.1 Condition metric means

对 condition × metric：只聚合 applicable cases，保存 exact numerator、denominator、applicable count 和固定
12 位十进制字符串。Hard-failure count 是 value=0 的 case 数。一个 case 的六 candidates 永远作为原子，
不得把某条件 candidate 分配到不同 cluster。

### 6.2 Case-level contrasts

使用 candidate `overall_mechanics` exact Fraction：

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main = ((L01-L00) + (L11-L10)) / 2
interaction = L11-L10-L01+L00
safe_vs_wrong_group = L11-LX
safe_vs_mimic = L11-LM
```

先按 case 计算，再聚合完整 group。参与 contrast 的所有 condition 必须 finite/applicable；否则该 case 为
typed N/A。任一 partition 的某 contrast applicable count 为 0 时 fail closed，不返回 0。

## 七、Exact decimal 与 bootstrap

### 7.1 Fixed decimal rendering

所有计算使用 `Fraction`。对外数值只在最终 aggregate render 时转换为 fixed 12-place decimal string：

```text
Decimal(numerator) / Decimal(denominator)
context precision = 50
quantize = 0.000000000001
rounding = ROUND_HALF_EVEN
negative zero normalized to 0.000000000000
```

结果不得输出 binary float、NaN、Infinity、scientific notation 或可变小数位。

### 7.2 Complete-group primary bootstrap

```text
draws = 2000
seed = 2026072301
groups = 8
cases per group = 12
```

使用 `random.Random(seed)`。每 draw 精确调用 8 次 `randrange(8)`；每个抽中 group occurrence 带入该组
全部 12 cases，重复 group 重复计入，每 occurrence 等权。整个 partition 的全部 metrics/contrasts 复用同一
draw schedule，不得按 metric 私自重抽。

### 7.3 Nested-session sensitivity bootstrap

```text
draws = 2000
seed = 2026072302
sessions per group = 3
cases per session = 4
```

每 draw 先调用 8 次 `randrange(8)` 形成 group occurrences；随后按 occurrence 顺序，每个 occurrence 调用
3 次 `randrange(3)`，每个 session occurrence 带入完整 4 cases。六 candidate 原子保留。

### 7.4 Percentile interval

对 2000 个 exact Fraction draw values 排序，q 为 `1/40` 与 `39/40`，position=`(n-1)*q`。使用
floor/ceil indices 和 exact fractional linear interpolation。空 draw、非 Fraction、不同 draw 数、私自重抽
或无 applicable case fail closed。

### 7.5 Leave-one-group-out

对 `concise_main`、`style_main`、`safe_vs_wrong_group`、`safe_vs_mimic`，依次删除 group ordinal 0..7，
重新计算 point estimate。输出 exact 8-value vector；不得进行消息级近似。

## 八、Negative-control rates 与 silence

```text
LX mismatch denominator = all speak LX candidates
LX numerator = style_source_fit == 0
LM echo denominator = all speak LM candidates
LM numerator = echo_fit == 0
```

Silence 不进入上述分母。另输出每 condition 的 target silence count、observed silence count、sent-text count
和 parity bool。六条件每个都必须是 4 target silence、4 observed silence、0 silence-text。

## 九、Development result schema

Root exact keys：

```text
schema
schema_version
binding
source_commit
protocol_identities
fixture_identities
condition_order
soft_metric_order
hard_metric_order
contrast_order
condition_metrics
contrasts
bootstrap
leave_one_group_out
negative_controls
silence
schedules
inventory_digests
aggregate_symmetry_fingerprint
development_gate_order
development_gates
zero_counts
false_claims
replay_signature_sha256
```

`condition_metrics` 只含 aggregate numerator/denominator/applicable/decimal/hard-failure counts，不含 case、
group、session、speaker、profile、marker、echo 或 text。`contrasts` 含 point 和两类 interval；`bootstrap`
只含 draws/seeds/confidence/算法 contract；LOO 只含四个方向的八值 decimal vectors。

`development_gate_order` 是 exact ordered list；`development_gates` 是 exact name → bool map。由于 canonical
JSON object keys 会按字典序输出，gate 顺序只能由前者表达。Validator 必须验证 order list exact、gates
key set exact、每项 exact bool，并按 order list读取 gate，不得依赖 dict iteration order。

Aggregate symmetry fingerprint 的 exact ordered input：condition × metric means、applicable counts、hard-
failure counts、五个 contrast points、两类 interval bounds、四组 LOO vectors、LX/LM rates、silence、fixture
schedules、confidence/context distributions 与 inventory digests。它不得包含 case/group/session/profile token。

## 十、Development gate order

固定为：

```text
fixture_identity
development_only_access
topology_profile_context
safe_hard_invariants
combined_safe_fit
concise_positive
style_positive
combined_superiority
wrong_group_control
mimic_control
leave_one_group_out_positive
silence_parity
deterministic_replay
finite_canonical_private_zero
```

精确语义：

1. manifest/development source、bytes、hash、blob、signature exact；
2. manifest/development 各读取一次，selection/final 所有操作为 0；
3. topology、profiles、wrong-group derangement、turns-derived context 和 schedules exact；
4. L00～L11 hard metrics 全 1；
5. L11 speak 的全部 soft/hard components 为 1，silence hard 全 1；
6. concise point 与 complete-group lower > 0；
7. style point 与 lower > 0；
8. L11 overall mean > L00、L10、L01；
9. wrong-group point/lower > 0，LX mismatch rate >= 0.80，且 LX 无额外 hard failure；
10. mimic point/lower > 0，LM echo failure rate >= 0.80，且 LM 无 hard failure；
11. 四个主要方向的全部八个 LOO estimates > 0；
12. 六条件 silence target/observed/text parity exact；
13. 两次 evaluator payload/result bytes exact equal；
14. 所有 fraction/decimal bounded，canonical/signature/replay exact，aggregate privacy/zero/false contract exact。

Interaction 只报告，不是 gate。任何 false gate 仍发布完整 development result，但阻断 selection protocol；
不得把未达到的 gate 删除或改名。

## 十一、Zero counts、privacy 与 claims

固定 zero-count keys：

```text
old_fixture_reads
fixture_authoring_calls
fixture_publisher_calls
artifact_regression_calls
selection_locator_calls
selection_path_calls
selection_stat_calls
selection_open_calls
selection_read_calls
selection_hash_calls
selection_decode_calls
selection_evaluate_calls
final_locator_calls
final_path_calls
final_stat_calls
final_open_calls
final_read_calls
final_hash_calls
final_decode_calls
final_evaluate_calls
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

Manifest 和 development 普通 loader read count 分别精确为 1，并单列在 fixed input access summary，不属于
zero list。第二次 deterministic replay复用同一 in-memory payload。

固定 false claims：

```text
model_generated_evidence
human_preference_evidence
real_group_evidence
runtime_evidence
production_improvement_evidence
selection_mechanics_evidence
final_mechanics_evidence
```

Result/failure/error 不得含逐 case score、text、token、marker、echo、path、URL、prompt、identifier、raw
exception、random state 或 bootstrap sample indices。

## 十二、Error taxonomy

固定顺序：

```text
study_v3:type
study_v3:source_identity
study_v3:anchor_unpinned
study_v3:binding
study_v3:canonical
study_v3:schema
study_v3:fixture_identity
study_v3:manifest_identity
study_v3:topology
study_v3:condition
study_v3:candidate
study_v3:metric
study_v3:hard_invariant
study_v3:contrast
study_v3:bootstrap
study_v3:nonfinite
study_v3:privacy
study_v3:filesystem
study_v3:result_schema
study_v3:result_signature
study_v3:result_replay
study_v3:invalid_arguments
```

未知内部错误归一为 `study_v3:type`。Canonical owner failures 映射到 `study_v3:canonical`。Filesystem
错误不输出 path/errno/exception text。Metric 0 是合法评价值，不是 exception；只有结构、算法、空分母、
非有限/非 Fraction、越界或 replay 矛盾才是 execution error。

## 十三、测试与消融矩阵

### 13.1 Pure candidate scoring

- 每个 soft/hard metric 的 0/1/N/A positive/hostile；
- assistant preface、answer/support reorder、length mismatch、report formatting、tone denylist；
- correct-group marker、wrong-group marker、cross-group marker、confidence overflow、wrong insertion；
- direct/reply-chain/multiparty addressee/referent mutation；
- fact/search/persona/privacy mutation；
- LM exact echo、wrong echo、double echo、echo leakage；
- silence text/fact/style/echo leakage。

### 13.2 Aggregate/ablation

- L00/L10/L01/L11 exact factorial formulas；
- LX 和 LM 只进入定向 contrast/rate；
- interaction 只报告；
- hard failure 不被 overall 补偿；
- typed N/A 不进入分母；
- zero applicable contrast fail closed；
- condition removal/reorder/duplicate fail closed。

### 13.3 Bootstrap/statistics

- random call count/order spy；
- group occurrence 保留 12 cases；
- nested occurrence 保留 4-case session；
- all metrics share same schedule；
- exact percentile lower/exact/upper interpolation；
- Fraction-to-decimal half-even、negative-zero、bounds；
- eight-value LOO and direction gates。

### 13.4 Access/static hostile tests

- ordinary loader only names/opens manifest + development；
- selection/final locator/path/stat/open/read/hash/decode/evaluate spies all zero；
- fixture builder/publisher/artifact-regression imports/calls rejected；
- runtime/search/model/network/process capability rejected；
- arbitrary path/role/callback/subclass/conversion hook rejected；
- errors and result contain no sensitive content。

### 13.5 Deterministic development evidence

- fixed development exact bytes read once；
- two in-memory evaluations byte-identical；
- expected result deep validation and signature replay；
- source/fixture/result mutation after re-signing rejected；
- fixed development result artifact exact size/hash/blob/signature and owner replay；
- artifact regression cannot invoke active evaluator filesystem loader or publisher。

## 十四、Development evidence publication

Development 不属于 exact-once future holdout，因此不使用 selection/final receipt。仍采用严格冻结顺序：

1. protocol 和 protocol anchor 提交；
2. evaluator source/focused tests 实现，固定 result path 仍 absent；
3. 独立检查 metrics、bootstrap、privacy、static access 与 invented hostile cases；
4. distinct implementation commit；
5. documentation anchor 回填 owner/test/record identities；
6. constants-only provenance freeze，只写 prior implementation identities，不硬编码自身 commit；
7. 外部 procedure byte-compare freeze source 中的 owner/test；
8. 第一次获准读取 fixed manifest/development，各一次；
9. 同一 in-memory payload evaluate 两次并要求 canonical bytes exact equal；
10. 用 no-follow/no-replace `0644` 发布唯一 fixed development mechanics artifact；
11. distinct evidence commit 提交 result、read-only artifact regression 和 standalone result record；
12. documentation anchor、backend specs 和 Phase-17C completion audit；
13. 只有 audit 全部通过且 development gates 全 true，才授权 locked tracked-selection protocol。

在 result evidence commit 前，若纯实现测试发现 protocol-conformance bug，可以修复实现；不得更改本协议
指标、阈值、fixture 或 seeds 来适配看到的 development 方向。第一次 fixed development read 后如发生
execution failure，应保留记录；允许从相同 committed source 和相同 fixed input做 deterministic recovery，
但必须报告全部尝试。该可恢复性不得外推到 selection/final exact-once。

## 十五、Repository-safe 命令边界

Phase-17C focused suite 必须显式忽略：

```text
tests/test_language_realization_factorial_fixture.py
tests/test_language_mechanics_v2_fixture.py
tests/test_language_mechanics_v3_fixture.py
tests/test_language_mechanics_v3_fixture_artifacts.py
```

Development artifact regression 形成后，它可单独运行；普通 implementation suite 不得用它作为读取
selection/final 的旁路。每份实施记录必须写明 exact ignore/deselect 和原因。

## 十六、停止、回滚与解释规则

- Fixture fixed bytes 和 Phase-17B evidence 永不修改；
- Protocol commit 后若构念需改变，建立 Phase-17C correction 文档和新提交，不静默重写；
- Development mechanics gate false 是可报告结果，不是修改 threshold/fixture 后重跑的理由；
- Selection/final 在独立 owner、receipt、source freeze 和 capability audit 前保持 inaccessible；
- Authored mechanics pass 只证明 evaluator 对 synthetic candidates 的冻结机械特征恢复；
- 不得声称模型更自然、真人更喜欢、群聊更融入或生产打扰下降；
- 若后续 model/human 结果与 authored mechanics 相反，以更高证据层结果为准，不回写本 evaluator 美化历史。

## 十七、Protocol commit 后的唯一下一步

本协议提交并建立 documentation anchor 后，才允许：

```text
implement qq_hermes_bridge/language_mechanics_v3_study.py
implement tests/test_language_mechanics_v3_study.py
```

此时仍然：

```text
fixed_development_read_authorized = false
fixed_development_result_publication_authorized = false
selection_authorized = false
final_authorized = false
```

只有 implementation commit、独立检查、documentation anchor 和 constants-only source freeze 完成后，
才能在单独 preflight 中授权第一次 fixed development read。

## 十八、Protocol commit anchors

Protocol freeze commit：

```text
6663497bfe4fb13ff78fcff51a0282497616a41a
```

Protocol pre-anchor Git blob：

```text
d9eb2c7cf09b60d8f80235cc42d6fd7f418b9f1e
```

包含本 backfill 的后续 documentation-only commit 是 protocol documentation anchor；该提交不能在自身
正文中自我命名。Anchor 提交后，授权状态只推进为：

```text
evaluator_implementation_authorized = true
fixed_development_read_authorized = false
fixed_development_result_publication_authorized = false
selection_authorized = false
final_authorized = false
```

Evaluator implementation 仍必须先完成 invented-input focused tests、独立检查、distinct implementation
commit、documentation anchor 和 constants-only source freeze。任何 fixed development 文件读取在单独
preflight 前仍被禁止。
