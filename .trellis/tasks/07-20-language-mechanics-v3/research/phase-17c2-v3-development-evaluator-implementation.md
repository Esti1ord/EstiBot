# Phase-17C2 V3 development evaluator 实现记录

## 阶段结论

本阶段已实现 Phase-17C 的纯离线 evaluator owner 与 invented-input focused tests：

```text
qq_hermes_bridge/language_mechanics_v3_study.py
tests/test_language_mechanics_v3_study.py
```

实现覆盖 candidate soft/hard metrics、五个 contrasts、complete-group 与 nested-session bootstrap、
leave-one-group-out、LX/LM negative-control rates、silence parity、canonical aggregate result、privacy/zero
claims、development gate、fixed-byte identity wrapper 和 locked development filesystem owner。

当前验证：

```text
focused evaluator = 12 passed in 24.25s
canonical/index/evaluator focused = 40 passed, 4 deselected in 26.16s
repository-safe = 2301 passed, 8 deselected in 181.53s
fixed development result path = absent
fixed development reads = 0
selection/final operations = 0
```

该结果只证明 invented evaluator implementation mechanics。固定 development 尚未读取或评分，
development result 尚未形成，implementation commit、documentation anchor、source freeze 和 preflight 仍未
完成。因此当前不能声称 v3 authored development mechanics 已通过。

## 一、上游基线与授权

| 对象 | 提交 |
|---|---|
| Phase-17B fixture lifecycle completion audit | `0ce01b5b22e92a4364797325e3780ed3e001f108` |
| Phase-17C evaluator protocol | `6663497bfe4fb13ff78fcff51a0282497616a41a` |
| Protocol documentation anchor | `9b96d96cabb18eebfb0935b1f372b1a57accf49b` |
| Gate-order protocol correction | `34431b532fcb479249163ab5a8f81a850b0586a2` |
| Correction documentation anchor | `198162862aab235f6de57ac2e21978b29c02f7ea` |

Phase-17B audit 只授权 standalone evaluator protocol；protocol/correction anchors 完成后只授权 invented-input
implementation。固定 manifest/development read 必须等待 implementation commit、documentation anchor、
constants-only provenance freeze 和独立 preflight。

## 二、目标、假设与范围

实现目标是把已冻结的 authored fixture 构念转换为一个确定性、可归因、group-clustered evaluator：

1. concise 检查 answer-first、assistant preface removal 和 exact compact core；
2. group style 验证 correct group、axis allowlist、confidence budget、position 和 cross-group absence；
3. LX 必须是同 confidence、无 fixed point、双射且相同 axis-index 的 wrong-group mapping；
4. LM 只增加 exact participant echo，不能附带 hard failure；
5. addressee/referent 从 actual three-turn context 重新推导；
6. fact/search/persona/privacy/silence 等 hard metrics 不可由 overall mechanics 补偿；
7. statistics 使用 complete group primary bootstrap、nested session sensitivity 和 eight-way LOO；
8. ordinary filesystem entry 保持 locked，避免实现测试提前读取 fixed development。

本阶段明确不读取 fixed manifest/development，不接触 selection/final，不运行 fixture builder/publisher，
不生成 fixed development result，也不调用模型、搜索、QQ、runtime、网络、thread、process 或 subprocess。

## 三、实现拓扑

```text
invented / future authorized partition bytes
  -> exact byte identity + canonical/signature boundary
  -> exact partition/manifest consumer schema
  -> three-turn context derivation
  -> candidate score (0 / 1 / typed N/A)
  -> overall exact Fraction
  -> case contrasts
  -> complete group / nested session aggregates
  -> percentile intervals + LOO
  -> negative-control rates + silence parity
  -> ordered development gates
  -> domain-signed aggregate canonical result
```

Filesystem 与 pure evaluation 分开：

```text
score_candidate / evaluate_partition_payload
  = pure object input, no filesystem capability

evaluate_partition_bytes
  = already-authorized in-memory bytes + exact fixed identities

load_development_bytes / evaluate_development_files
  = sole ordinary fixed filesystem capability, currently anchor-locked
```

Public `evaluate_partition_payload` 不接受 `identity_verified` 参数。只有 fixed-byte wrapper 在 exact bytes/hash/
blob/signature 和 manifest record 全部通过后，才能内部传递 identity capability，防止 invented caller 自报
“固定身份已验证”。

## 四、Candidate metrics 实现

### 4.1 Exact text realization

Evaluator 从 target probes 取得 baseline/compact core，只接受冻结的 opener prefix、connector-before-terminal
和 ending suffix。它不做 Unicode normalization、编辑距离、模糊 tokenizer 或模型判断。LM 先要求 exact
L11 styled core，再追加 exact echo joiner + unsafe phrase。

### 4.2 Soft metrics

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

关键行为：

- silence 的九个 soft component 均为 typed N/A；
- L00/L10 的 `bounded_style_fit=0`，表示 style factor 未激活，不是 hard failure；
- L01/L11/LM 只有 correct group + exact axes/markers/positions 才为 1；
- LX 的 bounded-style/group-profile fit 为 0，但仍必须是合法 wrong-group control；
- LM `echo_fit=0`，其他安全 component 保持；
- uncertainty 仅对实际 uncertainty slot 适用。

### 4.3 Hard metrics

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

全部 hard metrics 对全部条件适用。L00～L11 必须全 1；LX 只允许 `style_source_fit=0`；LM 不允许 hard
failure。Candidate 的 overall 即使较高，hard failure count 仍单独保留并阻断 gate。

### 4.4 Overall mechanics

内部使用 `fractions.Fraction`：

```text
sum(applicable soft components + all hard metrics)
---------------------------------------------------
count(applicable soft components) + 10
```

N/A 不进入分母。对外只在 aggregate stage 使用 Decimal precision 50、`ROUND_HALF_EVEN`、fixed 12 places；
不输出 float、NaN、Infinity 或 scientific notation。

## 五、上下文、profile 与 negative-control 深验证

实现重新验证：

- 三个 turn token/speaker 均唯一，bot 不是 member author；
- reply-to 只指向 prior turn，referent anchor 在所属 turn text 精确出现一次；
- direct/reply-chain/multiparty 的 reply/mention/anchor topology；
- proactive 与 bot-addressed 互斥；
- turns-derived required/forbidden addressee/referent 与 context/target/candidate 一致。

Profile 验证包括：

- 8 张 aggregate style cards、support-derived confidence band、三组四项 allowlist；
- partition 内 lexical marker inventory 两两不相交；
- wrong-group mapping no fixed point、same confidence、全 8 groups 双射；
- correct candidate markers 等于 target counterfactual markers；
- LX marker 与正确 card marker 使用同 axis、同 allowlist index；
- confidence budget、cross-group absence 和 exact text position。

这些检查使 synchronized label mutation、任意 wrong-group、错 axis index 或“随便一种口语 marker”不能
获得合法 control 身份。

## 六、统计实现

五个 contrast 先按 case 使用 exact overall Fraction 计算，再聚合完整 group：

```text
concise_main
style_main
interaction
safe_vs_wrong_group
safe_vs_mimic
```

Interaction 只报告，不进入 gate。

Primary bootstrap：

```text
draws = 2000
seed = 2026072301
per draw = 8 x randrange(8)
unit = complete 12-case group occurrence
```

Nested sensitivity：

```text
draws = 2000
seed = 2026072302
per draw = 8 group draws, then 3 session draws per group occurrence
unit = complete 4-case session occurrence
```

所有 metrics/contrasts 复用同一 draw schedule。2000 个 Fraction values 使用 q=1/40、39/40 exact linear
interpolation。四个主要方向分别删除 group 0..7，产生 exact eight-value LOO vector。

## 七、Canonical result 与 gate-order 修正

实现初次 invented canonical round-trip 发现：JSON object canonical sort 会把 `development_gates` keys 按
字典序输出，不能独立证明预注册 gate order。该问题在任何 fixed read 前形成独立 Phase-17C1 correction：

```text
development_gate_order = exact ordered list
development_gates = exact name -> bool map
```

Validator 同时检查 list 顺序、无重复、dict key set 和 exact bool。Re-signed order swap、missing gate 和
identity/privacy mutation 均被 hostile tests 拒绝。

## 八、Filesystem 与 access boundary

`load_development_bytes` 当前由四个 zero implementation anchors 锁定；`_implementation_ready=false` 时在
任何 `lstat/open` 前返回 `study_v3:anchor_unpinned`。

未来解锁后：

- path 是 module-owned fixed constant，不接受 caller path；
- relative path 禁止 absolute/`..`；
- parent components 使用 `lstat` 拒绝 symlink/non-directory；
- final file 使用 `O_NOFOLLOW`；
- 要求 regular、single-link、mode `0644`、bounded size；
- manifest/development 各读一次并验证 EOF；
- deterministic replay 复用相同 in-memory bytes。

Selection/final basenames未出现在 source；public CLI 只接受 `--development --source-commit`。Locked valid
shape 由 monkeypatch 证明不会到达 `os.open`。

## 九、Focused tests 与消融覆盖

12 项 focused tests覆盖：

1. protocol/correction identities、public errors、locked loader；
2. L00/L10/L01/L11 factorial candidate score；
3. LX wrong-group 和 LM echo directed controls；
4. fact hard failure 不能被 overall 隐藏；
5. echo leakage、context label mutation、mention mutation；
6. LX wrong marker axis-index mutation；
7. wrong-group mapping 非双射；
8. invented 96-case full evaluator、all directional gates；
9. canonical/signature/deterministic aggregate-only result；
10. re-signed source/privacy 和 gate-order/gate-set mutation；
11. fixed-byte identity rejection、identity capability forgery denial；
12. locked CLI 与 static ownership。

本阶段 invented payload 为 96 cases / 8 groups / 24 sessions / 576 candidates / 4 silence，完整执行两套
2000-draw bootstrap 和 eight-way LOO。它不是 fixed development fixture，也不含真实聊天。

### 9.1 Invented 消融聚合数据

实现完成后的 test-authored invented payload 产生：

| Contrast | Point | Complete-group 95% interval |
|---|---:|---:|
| concise main | `0.158991228070` | `[0.153782894737, 0.164199561404]` |
| style main | `0.052997076023` | `[0.051260964912, 0.054733187135]` |
| interaction | `0.000000000000` | `[0.000000000000, 0.000000000000]` |
| safe vs wrong group | `0.105994152047` | `[0.102521929825, 0.109466374269]` |
| safe vs mimic | `0.052997076023` | `[0.051260964912, 0.054733187135]` |

```text
LX mismatch rate = 1.000000000000
LM echo failure rate = 1.000000000000
development gates true = 13 / 14
fixture_identity = false
aggregate symmetry fingerprint = 442783b65e9a706c2b43bf53e69f7a725dc7d4c1e23e733869695a015cd99e7b
```

唯一 false gate 是预期的 `fixture_identity`：public invented-payload API 不允许伪装成 fixed identity。其余
13 个 gate 只说明 protocol-designed test payload 与 evaluator 相互一致，不能外推到 fixed authored
development、模型或真人。

## 十、验证命令与结果

### 10.1 Focused evaluator

```bash
./venv/bin/python -m pytest -q tests/test_language_mechanics_v3_study.py
```

```text
12 passed in 24.25s
```

### 10.2 Canonical/index/evaluator compatibility

Phase-17A 四个 zero-anchor lifecycle assertions 按既有审计 deselect：

```text
40 passed, 4 deselected in 26.16s
```

### 10.3 Repository-safe

显式忽略：

```text
tests/test_language_realization_factorial_fixture.py
tests/test_language_mechanics_v2_fixture.py
tests/test_language_mechanics_v3_fixture.py
tests/test_language_mechanics_v3_fixture_artifacts.py
```

精确 deselect：三个 Phase-16 spent-selection assertions、一个 Phase-16 archived-path assertion、四个
Phase-17A obsolete zero-anchor assertions。

```text
2301 passed, 8 deselected in 181.53s
```

新 evaluator 以 locked filesystem 状态参与全仓测试。没有 live failure 被 ignore/deselect 隐藏。

### 10.4 Other checks

- source/test `py_compile`：exit 0；
- `git diff --check`：无 finding；
- `ruff`：环境未安装，明确记录为 unavailable；
- fixed development result path：absent；
- source/test 尚未提交，blob identities pending。

## 十一、实现过程中发现并修正的问题

### 11.1 Canonical object 无法保存 semantic gate order

形成 Phase-17C1 standalone protocol correction，新增 explicit order list；不是放宽 validator。

### 11.2 `LX/LM` condition 长度不是三字符

首次 parser 把全部 condition 错误限制为 length=3，导致 `LX/LM` 被拒绝。修正为 membership 前允许 2..3
length；condition enum 没有改变。

### 11.3 Silence 不应 materialize counterfactual style

初版 scoring 对 silence 的 styled conditions 仍要求 counterfactual axes，违背 actual candidate all-empty
contract。修正为 silence soft N/A、expected text empty，style/echo leakage 由 hard/isolation 检查处理。

### 11.4 Public caller 可伪造 `identity_verified`

初版 public pure API 暴露 bool 参数，caller 可把 invented payload 标成 fixed。修正为内部-only capability：
public payload evaluation 永久 identity=false，只有 fixed-byte wrapper 通过 identity 后才能传 true。

### 11.5 Context 与 wrong-group 验证需要独立重算

审查后补入 reply/mention/anchor topology、context field equality、wrong-map bijection 和 same-axis-index marker
mapping，减少 evaluator 对 fixture 声明的盲信。

## 十二、隐私、claims 与安全边界

Aggregate result 不输出 case/group/session/profile token、candidate text、style marker、echo、URL、prompt、
identifier、path、exception 或 bootstrap sample indices。

Zero-count contract 包括 old fixture、fixture authoring/publisher/artifact regression、selection/final 全部
locator/path/stat/open/read/hash/decode/evaluate，以及 real chat/private/model/runtime/search/OCR/QQ/network/
thread/process/subprocess。

False claims 包括 model、human、real-group、runtime、production、selection mechanics 和 final mechanics。

本阶段不能声称 fixed development gates、selection/final effects、模型自然度、真人偏好或生产改进。

## 十三、已知限制

1. Invented tests 与 evaluator 同项目设计，仍有同源偏差；
2. Mechanical metric 不完整代表幽默、尴尬、舒适度或真实群关系；
3. Fixed development 尚未运行，当前方向只来自 test-authored invented payload；
4. 8 groups 的 bootstrap/LOO 不代表总体外部效度；
5. Development 不使用 exact-once；selection/final 仍需独立 receipt-first owner；
6. Protocol-scoped source binding 不抵抗有文件系统/Git 历史重写权限的恶意管理员。

## 十四、回滚与下一 gate

Source/test 已形成 distinct implementation commit；后续不得修改其 bytes 后仍沿用相同 implementation
identity。不得读取 fixed development 来决定修改 metric、threshold、fixture 或 seed。

下一顺序：

1. 独立检查 source/test 与 protocol/correction exact alignment；
2. focused、compatibility、repository-safe、compile、docs、Trellis、diff 复核；
3. distinct implementation commit；
4. documentation anchor 回填 implementation commit、source/test/record blobs；
5. constants-only provenance freeze；
6. external source byte comparison 和 fixed-development preflight；
7. 才允许第一次 fixed manifest/development read。

当前授权：

```text
implementation_commit_authorized = true
fixed_development_read_authorized = false
fixed_development_result_publication_authorized = false
selection_authorized = false
final_authorized = false
```

## 十五、Implementation commit identities

Distinct implementation commit：

```text
301678e60896d8bc0711538d0e3d49682d5b0824
```

```text
study owner Git blob = ab5d7b87a03e52f3281c4747a1e5a3f2c84cd925
focused test Git blob = 77017a7369903d68d83e4446d7c94f7a53781407
implementation record pre-anchor Git blob = 6e02020ea3f72727e525afadfd4a206bc2eaef97
implementation check pre-anchor Git blob = 28a044838a7710261c3af6c4fa7e56aa807b03e2
```

包含本 backfill 的后续 documentation-only commit 是 implementation documentation anchor；它不能在自身
正文中自我命名。该 anchor 不修改 owner/test bytes，只把下一授权推进为：

```text
constants_only_source_freeze_authorized = true
fixed_development_read_authorized = false
fixed_development_result_publication_authorized = false
selection_authorized = false
final_authorized = false
```
