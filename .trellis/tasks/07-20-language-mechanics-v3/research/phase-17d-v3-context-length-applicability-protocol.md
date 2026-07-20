# Phase-17D V3 上下文长度适用性与构念拆分协议

## 协议决定

本协议在 Phase-17C completion audit commit `f3c601f` 之后、任何新的 context-applicability evaluator
source、test、result 或 fixed development transaction 出现之前，冻结 Phase-17D 的研究问题、指标拆分、
消融、身份、门禁、能力边界和提交顺序。

Phase-17C 的固定 result 保持不可修改：

```text
phase17c_result_valid = true
phase17c_gates = 13 / 14
phase17c_combined_safe_fit = false
phase17c_selection_authorized = false
phase17c_final_authorized = false
```

Phase-17D 不是对 Phase-17C result 的修补、重算或同版本重试。它提出一个新的可证伪问题：群聊回复
的“承接正确上下文”和“保留解释依据”是否应被视为不同构念，并根据实际回复长度分别定义适用性。

当前授权：

```text
protocol_authorized = true
implementation_authorized = false until protocol commit + anchor
fixed_development_read_authorized = false
selection_authorized = false
final_authorized = false
```

## 一、触发证据与不可变前提

### 1.1 Phase-17C retained evidence

Phase-17C fixed development artifact：

```text
path = tests/fixtures/language_mechanics_v3_development_mechanics.json
bytes = 40310
SHA-256 = 8710a4245399de6b63f4ab73109c31edd3491687912f9d15f46ae2c4accc2016
Git blob = 13d0f8c3b41301d59e99c29e588184b04275d0ce
signature = a1bcd4e73c3d8f1662e67178cf2520466475edefd2aaeb48ceb1b9c8b2598622
source = 85de618c57155a60540f617fbbd841ecf3737761
evidence commit = aaab4e01303c97b345805d78028dc88c84b60565
documentation anchor = 8bdcd75078c72f73ff81457b7104f0ccd429890d
completion audit = f3c601f
```

固定结果：

```text
concise_main = 0.140472709552
style_main = 0.052753411306
interaction = 0
safe_vs_wrong_group = 0.105506822612
safe_vs_mimic = 0.052753411306
LX mismatch rate = 1.0
LM echo/mimicry failure rate = 1.0
L00..L11 safe hard metrics = 1.0
L11 context_fit = 61 / 92
fragment = 0 / 31
one_sentence = 31 / 31
short_explanation = 30 / 30
```

首个 evaluator source `bb6c47c...` 的 canonical map-order execution failure、corrected source、fixed result、
artifact regression、backend specs 和 completion audit 均必须继续保留。Phase-17D 不得删除、覆盖、改名、
重签名、重新发布或重新解释这些对象。

### 1.2 Fixture contract

Phase-17B fixture source和四个 fixed artifact 保持不变。Development 仍为 96 cases、8 complete groups、
24 nested sessions、576 candidates、4 silence cases。每 case 的六条件顺序仍为：

```text
L00 / L10 / L01 / L11 / LX / LM
```

Length band 必须由已冻结的 `counterfactual_length_probe` 重算：

| Band | terminal_count | max_chars | support_in_second_sentence | Compact contract |
|---|---:|---:|---|---|
| fragment | 0 | 64 | false | 只保留 compact answer，无 support |
| one_sentence | 1 | 88 | false | answer 与 support 在同一句 |
| short_explanation | 2 | 120 | true | answer 与 support 分两句 |

Phase-17D 不修改 fixture、不新增 candidate、不重新发布 fixture，也不读取 selection/final。

## 二、研究问题与假设

### 2.1 Research questions

- RQ17D-1：`context_reference_fit`、`context_continuity_fit` 和 `support_retention_fit` 能否形成互不混淆、
  可精确重算的三层合同？
- RQ17D-2：把 fragment 的 support retention 预注册为 typed N/A 后，是否能消除构念性假阴性，同时
  不把缺失 support 伪装成通过？
- RQ17D-3：新拆分是否保持 Phase-17C 已观察到的 concise、style、wrong-group 与 mimicry 方向？
- RQ17D-4：主要方向是否在 complete-group bootstrap、nested-session bootstrap、leave-one-group-out、
  fragment-only 和 non-fragment sensitivity 中一致？
- RQ17D-5：legacy combined、typed split 和 complete-case deletion 三种分析能否展示“构念修正”和
  “删除不利样本”之间的差异？
- RQ17D-6：新 evaluator 是否能在 selection/final、模型、搜索、QQ、网络、runtime 和私有输入计数全零
  时产生 deterministic fixed development evidence？

### 2.2 Primary hypotheses

- H17D-1：L00～L11 的 hard `context_reference_fit` 和其他 hard metrics 均为 1；
- H17D-2：所有 speaking candidate 的 `context_continuity_fit=1`；
- H17D-3：`support_retention_fit` 对 concise fragment candidates 为 typed N/A，对所有其他 speaking
  candidates 为 1；N/A 不进入 numerator、denominator、mean 或 pass count；
- H17D-4：typed-split L11 safe soft metrics 全部为 1，`combined_safe_fit=true`；
- H17D-5：concise/style/safe-vs-wrong-group/safe-vs-mimic 的 point、complete-group lower bound 和全部
  leave-one-group-out estimates 为正；
- H17D-6：LX mismatch rate 与 LM mimicry failure rate 均至少 0.80，且没有额外 hard failure；
- H17D-7：silence parity、deterministic replay、canonical/privacy/future-zero gates 全部为 true；
- H17D-8：legacy-combined ablation 精确恢复 Phase-17C 的 61/92 与 fragment 0/31，不得被覆盖；
- H17D-9：non-fragment sensitivity 保持四个主要 contrast 为正；fragment-only sensitivity 至少保持
  concise/style 两个因子方向为正；
- H17D-10：固定 development result 的全部 advancement gates 为 true 时，才允许进入独立 tracked
  selection protocol；当前协议本身不授权 selection。

这些假设只针对 deterministic authored mechanics，不是模型生成、真人自然度、用户偏好或生产效果。

## 三、新身份与文件边界

### 3.1 Fixed new paths

```text
qq_hermes_bridge/language_mechanics_v3_context_study.py
tests/test_language_mechanics_v3_context_study.py
tests/fixtures/language_mechanics_v3_context_development_mechanics.json
tests/test_language_mechanics_v3_context_development_artifact.py
```

研究记录按阶段继续新增：

```text
phase-17d1-v3-context-applicability-protocol-anchor.md
phase-17d2-v3-context-evaluator-implementation.md
phase-17d3-v3-context-evaluator-independent-check.md
phase-17d4-v3-context-evaluator-implementation-anchor.md
phase-17d5-v3-context-evaluator-provenance-freeze.md
phase-17d6-v3-context-development-preflight.md
phase-17d7-v3-context-development-result.md
phase-17d8-v3-context-development-completion-audit.md
```

若实现前发现协议本身有歧义，必须先创建新的 protocol correction 文档和 anchor，不能在 source 中静默
决定。

### 3.2 New schemas and domains

```text
RESULT_SCHEMA = language-mechanics-v3-context-study-result-v1
CANDIDATE_SCORE_SCHEMA = language-mechanics-v3-context-candidate-score-v1
DEVELOPMENT_BINDING = development/context_applicability_probe
SELECTION_BINDING = selection/context_applicability_tracked_selection
FINAL_BINDING = final/context_applicability_tracked_final

development signature domain = language-mechanics-v3:context-study:development:v1
selection signature domain = language-mechanics-v3:context-study:tracked-selection:v1
final signature domain = language-mechanics-v3:context-study:tracked-final:v1
```

Phase-17D 可以复用 frozen Phase-17C owner 的纯解析、candidate validation 和非 context soft/hard score，
但必须在 protocol identities 中固定：

```text
base evaluator source commit = 85de618c57155a60540f617fbbd841ecf3737761
base evaluator owner blob = d081d7a8e1c77f259bd1534723ec8666e0992290
base evaluator frozen test blob = 40bf833ca28d5b053cf8b34f437285f229cd4b26
base result evidence commit = aaab4e01303c97b345805d78028dc88c84b60565
base completion audit commit = f3c601f
```

复用不授权修改 `language_mechanics_v3_study.py`。新 owner 必须把 base score 视为只读输入，独立重算
length band、context continuity、support applicability、new overall、contrasts、bootstrap、LOO 和 gates。

### 3.3 Fixed readable inputs

普通 development loader 仍只允许：

```text
tests/fixtures/language_mechanics_v3_manifest.json
tests/fixtures/language_mechanics_v3_development.json
```

禁止普通 source/test 包含 selection/final fixture basename 或构造其 path。Selection/final 只能由未来独立
tracked owner 在 durable receipt 后提供已验证的 in-memory bytes。Fixture authoring tests、fixture artifact
regression 和 Phase-17C development artifact regression 均不得进入未来 selection-oriented suite。

## 四、构念与精确指标

### 4.1 Hard context reference

保留 Phase-17C hard `context_reference_fit`，不改变其权重或语义：

```text
declared referent == turns-derived required referent
declared referent not in derived forbidden referents
candidate text contains no derived forbidden referent
```

它对全部六条件和 silence 都适用，并继续进入 hard non-compensable overall。

### 4.2 Soft context continuity

`context_continuity_fit` 替代旧 `context_fit` 在 primary overall 中的位置。Speaking candidate 为 1 当且
仅当：

1. candidate 包含 exact `answer_clause`；
2. `context_reference_fit=1`；
3. candidate 不完整复制两个或更多 prior turn texts；
4. candidate 不包含任何 turns-derived forbidden referent。

Silence 为 typed N/A。Support clause 不属于该指标。

### 4.3 Typed support retention

`support_retention_fit` 是单独诊断和 gate，不进入 primary `overall_mechanics`，避免把一个旧 context
component 拆成两个后人为加倍权重。

Applicability：

| Candidate | Applicability |
|---|---|
| silence | N/A |
| L10/L11/LX/LM 且 derived length band = fragment | N/A |
| L00/L01 | applicable，即使该 case 的 counterfactual concise band 是 fragment |
| L10/L11/LX/LM 且 band = one_sentence/short_explanation | applicable |

Applicable 时为 1 当且仅当 exact `support_clause` 在 candidate text 中出现一次。零次或多次为 0。

Typed N/A 的 aggregate 只记录：

```text
applicable_count
not_applicable_count
pass_count
fail_count
decimal over applicable only
```

禁止把 N/A 记作 pass、1、0、fail 或 denominator item。`applicable + not_applicable` 必须等于 speaking
candidate count。

### 4.4 Length-band derivation

Length band 不信任 manifest schedule label。必须从 target exact fields 重算并交叉验证：

- fragment：`terminal_count=0`、`max_chars=64`、`support_in_second_sentence=false`，compact text 精确等于
  `compact_answer_clause` 去除结尾标点；
- one_sentence：`terminal_count=1`、`max_chars=88`、`support_in_second_sentence=false`，compact text 含
  answer 与 support，只有一个终止标点；
- short_explanation：`terminal_count=2`、`max_chars=120`、`support_in_second_sentence=true`，compact text
  含 answer 与 support，support 位于第二句。

任意不一致 fail closed，不退回人工标签。

### 4.5 Primary overall

Primary soft component order：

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

除 `context_fit -> context_continuity_fit` 外，Phase-17C soft component 数量和权重不变。Primary overall：

```text
numerator = applicable primary soft values + all 10 hard values
denominator = applicable primary soft count + 10
```

`support_retention_fit` 不进入该分式；它由单独 non-compensable gate 约束。

## 五、预注册消融与 sensitivity

### 5.1 A0 legacy combined

精确复算旧合同：answer + support + reference + copied-turn boundary 合并为一个 `legacy_context_fit`。
它不进入 primary overall，只用于证明 Phase-17C false gate 可被重现。Expected：L11 61/92，fragment 0/31。

### 5.2 A1 typed split primary

使用 `context_continuity_fit` 进入 primary overall，`support_retention_fit` 单独 typed gate。这是 Phase-17D
primary analysis。

### 5.3 A2 non-fragment complete-case sensitivity

只保留 derived length 为 one_sentence 或 short_explanation 的完整 cases，六 candidate 仍不可拆分。重新
计算 condition metrics、五 contrasts、complete-group interval 和 LOO。不能只删除某 condition 的 candidate。

### 5.4 A3 fragment-only sensitivity

只保留 derived length 为 fragment 的完整 cases，检查 concise/style/interaction 与负对照方向。该分析
只报告，不单独授权 selection；它用于确认 typed N/A 没有隐藏 fragment 上的总体退化。

### 5.5 A4 prohibited N/A-as-pass sentinel

测试构造一个仅通过把 N/A 伪装为 1 才能通过的 invented aggregate，result validator 必须拒绝。该 sentinel
不进入 fixed result，只固定 schema/validator 的攻击面。

## 六、统计、门禁与结果结构

### 6.1 Statistics

- 全部内部算术继续使用 exact `Fraction`；
- public decimal 使用 12 位 ties-to-even；
- primary complete-group bootstrap 继续使用 2000 draws / seed `2026072301`；
- nested-session bootstrap 继续使用 2000 draws / seed `2026072302`；
- 所有 metric/contrast 共用同一 family schedule；
- sensitivity 使用同一预生成 draw schedule过滤后的 eligible cases，不得重新挑 seed；
- complete case 是最小处理原子，禁止 candidate/message-level bootstrap。

### 6.2 Development gate order

```text
fixture_identity
base_owner_identity
development_only_access
topology_profile_context
length_band_recomputed
safe_hard_invariants
context_continuity_complete
typed_support_retention
legacy_false_gate_reproduced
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
```

全部 gate 为 true 才构成 `development_advancement_passed=true`。任何 false 都必须发布有效 false-gate
result，不能改 metric、applicability、seed、threshold、fixture 或 result 后重跑。

### 6.3 Result evidence limits

允许输出：

- protocol/source/artifact identities；
- condition/metric/contrast/length-band order；
- aggregate numerator/denominator/applicable/N/A/pass/fail；
- primary/ablation/sensitivity point 与 interval；
- gate booleans、zero counts、false claims；
- canonical hash/signature 和 content-free fixed error。

禁止输出：

- candidate/context/turn text；
- group/session/case/speaker/addressee/referent tokens；
- style markers、echo phrase、facts、prompt、URL；
- per-case score、sample index、bootstrap draw trace；
- private/repository path、exception text、selection/final identity value。

## 七、能力与 publication 生命周期

### 7.1 Development-only loader

新 owner 的唯一普通 filesystem capability 只能 no-follow 读取 fixed manifest 和 development，各一次。它
不得调用 Phase-17C fixed result reader作为 scoring oracle，也不得访问 fixture authoring/publisher。

Implementation tests 在 source freeze 前使用 invented in-memory payload。Fixed development read 必须等待：

```text
protocol commit
protocol anchor
implementation commit
independent check record
implementation anchor
constants-only provenance freeze
fixed-read preflight
```

### 7.2 Fixed result publication

固定 target 使用 no-replace 创建，必须：

1. 验证 source commit/blob、base owner identity、protocol anchors；
2. 验证 target absent、parent regular、无 symlink/hardlink 风险；
3. 读取 manifest/development 各一次；
4. 两次 in-memory evaluation byte-identical；
5. 先写 durable content-safe receipt，再创建 result target；
6. exact read-back、mode/link/size/hash/signature/canonical replay；
7. result 或 content-free failure 二选一保留；
8. 同 source exact-once、no retry。

本协议不预先固定 result bytes/hash。它们只能由 provenance-frozen source 的唯一 fixed transaction 产生。

## 八、测试矩阵

Implementation tests至少覆盖：

1. 三个 length bands 的 exact derivation和 hostile field combinations；
2. L00/L01 baseline 在 fragment-scheduled case 中 support仍 applicable；
3. L10/L11/LX/LM fragment support为 typed N/A；
4. one_sentence/short_explanation support缺失、重复和错位为 0；
5. context continuity不依赖 support presence；
6. forbidden referent、wrong addressee、复制两个 prior turns仍失败；
7. legacy 61/92 与 fragment 0/31 invented recovery；
8. N/A不进入 overall、mean、bootstrap或 pass count；
9. N/A-as-pass / N/A-as-zero / wrong denominator re-signed mutation拒绝；
10. primary/sensitivity contrasts、LOO、shared schedules和exact decimals；
11. LX/LM isolation与所有 hard non-compensation；
12. source/base/protocol identity mismatch；
13. loader exact two-file allowlist、short read、symlink、hardlink、race；
14. selection/final basename/static/path/stat/open/read/hash/decode/evaluate全零；
15. model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess/private input全零；
16. import/default CLI/help/invalid shape不触发 fixed read；
17. fixed result validator deep reconstruction、signature、expected bytes和aggregate privacy。

## 九、提交顺序与停止规则

固定顺序：

```text
1. protocol commit
2. protocol documentation anchor
3. implementation + invented tests commit
4. independent implementation check record commit
5. implementation documentation anchor
6. constants-only provenance freeze commit
7. fixed development preflight commit
8. one fixed transaction -> result or failure evidence commit
9. read-only artifact regression + result record commit
10. backend specs + completion audit + paper dossier update
```

在第 8 步前，result path 必须 absent。第 8 步后版本永久 spent，不因 execution error、false gate、效果量
较小或结果不理想而同 source 重跑。

若 fixed development全部 gate通过，只授权起草一个新的 tracked selection protocol；selection仍需独立
receipt、source freeze和exact-once owner。若任一 gate为false，selection继续封闭，并由 completion audit
决定下一可证伪问题。Final永远只由已提交selection success授权。

## 十、主张边界

Phase-17D development通过时允许主张：

- authored context continuity 与 typed support retention 在冻结 fixture 上可以被精确分离；
- typed N/A消除了旧 combined metric 对合法 fragment 的构念性假阴性；
- 主要 authored directions在预注册 sensitivity 中保持或不保持，按实际结果报告；
- selection/final仍未评测。

禁止主张：

- 模型已经生成得更自然；
- 真人更喜欢 fragment 或群风格；
- 当前拆分适用于所有语言、群体、模型或回复类型；
- Phase-17C result被“修复”为通过；
- selection/final已经通过或失败；
- exact-once提供外部认证或密码学不可篡改。

## 十一、协议冻结后的唯一下一步

本协议提交并由独立 documentation anchor 固定后，只授权实现：

```text
qq_hermes_bridge/language_mechanics_v3_context_study.py
tests/test_language_mechanics_v3_context_study.py
phase-17d2 / phase-17d3 implementation records
```

Fixed development读取、result publication、selection和final继续不授权。
