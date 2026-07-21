# Phase-17G3 V4 pure development evaluator independent check

## Check goal、baseline 与 exact scope

本阶段以 trellis-check身份独立审查并修正 Phase-17G2 pure evaluator。目标不是仅证明 focused pytest为绿，
而是逐项确认 Phase-17G/G0A/G1冻结的 typed applicability、candidate reconstruction、A0～A6、shared clustered
statistics、24 gates、canonical replay、privacy与 future-zero capability都由 executable evidence支撑。

Baseline：

```text
Phase-17G protocol commit = e3d73318a38a511ba2a842439af5ef163cdb563b
Phase-17G documentation anchor commit = 940691dcf53ace3338584c4012cde829bb3f4306
Phase-17G correction evidence commit = 4891a2e953f95a89f084891d678ea89adf57ab2f
Phase-17G correction anchor commit = bddba8e0b08329c458754b76b51640a74ac52d1e
Phase-17F fixture evidence commit = adbd614a90b278ce9d964eb5c8a675dd72da953f
Phase-17F9 lifecycle audit commit = ea739284c633dc220056892601feabc54a981edf
evaluator implementation commit = f307500a53457e196e96cff5695069de7eaece0b
evaluator source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
evaluator test blob = 266bfe45c20665dc245863c73ec644bb5059ac32
fixed development authorization = false
```

Executable scope精确限制为：

```text
qq_hermes_bridge/language_mechanics_v4_study.py
tests/test_language_mechanics_v4_study.py
```

只运行 exact focused pytest、named `py_compile`、named external AST scan、named whitespace checks和 Trellis
validation。没有读取、stat、hash或 decode fixed manifest/development；没有运行 fixture owner/publisher、artifact
regression、repository-root pytest或任何 future reader。

## Material findings 与直接修正

### 1. Public immutable envelopes可由 exact-type forged values绕过

原 `CandidateScore` 只检查 order，未拒绝 malformed tuple/value、non-applicable hard metric或 overall projection
不一致；`DevelopmentEvaluation` 也未绑定 payload-only/fixed envelope、canonical mechanics、signed result与 gates。

修正后两个 dataclass都对 exact tuple、exact public value type、hard applicability、Fraction范围、overall bit、
payload-only字段、fixed 24-gate字段、internal replay count、canonical mechanics和 signed result projection fail
closed。所有 constructor内部异常只暴露 fixed `study_v4:*` code。

### 2. Manifest opaque slots只验 key-set，未验 value-shape

原 owner正确地没有投影 opaque held-out values，但没有验证两个 opaque partition records以及 freshness maps的
exact scalar/digest shape。修正后只做不命名 role的 shape validation：positive non-bool bytes、lowercase SHA/blob/
signature、exact digest-map keys/types；仍只索引和输出 development record。

### 3. Complete topology identity不完整

原实现未拒绝重复 style-card token、case token或跨 group复用 session token，也会在 condition precheck中对
dict subclass调用 `.get()`。修正后先要求六个 exact dict并验证签名，再检查 10个 unique group/card tokens、
120 unique case tokens和40个由单一 group拥有的 nested session tokens；condition order仍 exact。

### 4. Negative controls可被非预注册 realization替代

原 full-payload core只检查 V4_X source group，缺失/错误 V4_M echo仍可能产生较低 score与正向 mimic contrast，
从而让错误负对照通过。修正后 full payload从 target、context、correct/wrong cards、ordinal和 exact echo规则重建
六个 condition candidates，逐字段验证 text、metadata、style axes/markers/source和 exact-one echo。Public
`score_candidate`仍可对 invented single-candidate mutations给出 hard/soft diagnostic，但完整 fixture原子不接受
替代 control。

### 5. Hard/continuity reconstruction覆盖不足

修正后 fact要求 authored answer exact once；insufficient-search保持 exact answer且无绝对化；context continuity
要求 answer exact once；transparent persona拒绝 invented turn speaker self-claim。所有 hard failure继续不可补偿，
typed support仍完全不进入 overall。

### 6. A0没有真正重建 legacy combined component

原 A0只在 concise fragment overall中人工加入0，condition metric仍显示 A1 continuity，gate也只统计 support N/A。
修正后每个 speaking candidate显式重建：

```text
legacy combined = context_continuity pass AND support applicable AND support pass
```

该 component替换 A1 continuity进入 A0 overall与 condition aggregate。Invented full topology精确得到四个 concise
conditions各40个 fragment failure，V4_00/V4_01及全部 non-fragment combined values无额外 failure。Gate同时验证
expected fragment failures与 other-failure zero。

### 7. A2/A3错误复用 full-sample negative-control rates

原 A2/A3 contrasts/bootstrap按 filtered complete cases重算，但 mismatch/mimic rates仍复用120-case controls。
修正后每个 view从自己的 complete rows重算 controls；invented topology的 A2/A3 speaking denominators分别为
76和40。A5不读取/估计 wrong-group control，A6不读取/估计 mimic control，被移除值仍使用 frozen typed
unavailable reason而不是0。

### 8. Gate 11、12与21证据过弱

- gate 11现在读取实际 A0 combined pass/fail而非 typed N/A替身；
- gate 12显式要求 V4_11 support为 pass或合法 fragment N/A；
- gate 21从 observed candidate decisions/text重算六 condition silence counts、nonempty text和hard/soft parity，
  不再输出 hard-coded zero/count。

### 9. Public unknown errors可能泄漏 Python exception

`evaluate_development_payload`、bytes wrapper和 result validator原先没有统一 unknown-error normalization。修正后
所有 public boundaries保留已知 fixed code，未知异常统一为 `study_v4:type`且不含 input/field/exception text。

## Source-label finding、correction and post-commit resolution

初始 independent check发现的 self-binding circularity由 Phase-17G3C保留为 negative evidence。随后 exact
correction/independent-check/anchor已提交：

```text
correction evidence commit = 4891a2e953f95a89f084891d678ea89adf57ab2f
Phase-17G1A correction blob = 16b82b456428e06973e03da704013c43da4f5765
Phase-17G1AA independent-check blob = d82298298429fc3dc1ce11fcf9cbc213bbef4aa3
Phase-17G3C finding blob = c8cf91df94b8fae88d51236a2b9a5f976c9f68d4
correction anchor commit = bddba8e0b08329c458754b76b51640a74ac52d1e
correction anchor blob = 3c31713ef68e3c2d57f322bc17703b41ec31a40d
```

Committed implementation现精确实现 correction：pure wrapper只验证 exact built-in lowercase-40 caller label与
prior identity frozen state；mechanics core执行两次且不接收 label；随后构造两个独立、同-label unsigned/signed
results。Official label是否等于 evaluator source-freeze仍由 future publisher + external committed preflight的
Git/index proof负责，pure owner不访问 repository。

Result `protocol_identities` exact map从原12项显式 supersede为16项，新增且只新增：

```text
phase17g_source_label_correction_commit
phase17g_source_label_correction_git_blob
phase17g_source_label_correction_anchor_commit
phase17g_source_label_correction_anchor_git_blob
```

Source literals与上述 actual objects exact equal；focused tests覆盖 missing/extra/swap/wrong/uppercase/subclass及
coherently re-signed mutations。Post-commit check确认 type -> binding -> source syntax -> anchor precedence、changed
caller-label replay rejection和 exact-map validator均通过。因此 prior source-label correction requirement已经满足，
不再阻止 implementation acceptance；它仍不授权 source freeze、publisher或 fixed execution。

## API、metrics、A0～A6 与 24-gate verification

最终检查确认 public `__all__` order和五个 signatures exact；三个 public dataclasses均 frozen/slotted且 hostile
same-type constructions fail closed。

Candidate verification确认：

- style-off `bounded_style_fit=0`且 `style_source_fit=1`；
- V4_X soft仍计算、唯一 expected hard source failure令 overall为0；
- V4_M hard全1、exact-one echo令 `echo_fit=0`；
- silence前九 soft与 support均 N/A，十 hard均1，overall为1；
- concise fragment support N/A，baseline/style-only fragment support applicable pass；
- hard fact/privacy/persona/context failure不能被 soft values补偿。

A0～A6均输出 exact availability envelope。A4 case count为0、只保留 sentinel true，全部 estimate
`hostile_sentinel_only`；A5/A6各自 removed control contrast、bootstrap、LOO和rate均 unavailable，未编码成0。

24 gates按 frozen order exact 24 bool。检查确认没有 silent strengthening：

- concise/style只要求 point与 complete-group lower > 0；
- interaction和全部 nested-session intervals只报告；
- combined superiority只比较三个 point means；
- LOO gate只读取4×10 primary estimates；
- A2 gate只读取四个 primary direction points；
- A3 gate只读取 concise/style points；
- A2/A3 interval、LOO及 negative-control directions不进入 advancement。

## Statistics、result 与 replay

Named tests和source inspection确认：

```text
complete-group seed/draw/calls = 2026072701 / 3000 / 30000
nested-session seed/draw/calls = 2026072702 / 3000 / 150000
draw schedules = one pre-generated pair shared by A0/A1/A2/A3/A5/A6 metrics
percentile = exact (n-1)q Fraction interpolation at 1/40 and 39/40
decimal = Context(prec=50), ROUND_HALF_EVEN, fixed 12 digits, positive zero
LOO = four exact 10-value vectors in group ordinal order
```

Bytes wrapper使用 invented monkeypatched admission constants执行同一 in-memory core两次，比较 complete unsigned
projection与 canonical signed result bytes。Result validator重新接收 actual bytes/binding/source，验证 exact root、
domain signature并完整 replay；re-signed advancement mutation被 `study_v4:result_replay`拒绝。Payload API仍不
包含 signed result、gate order/map或 advancement claim。

## Focused commands 与结果

Committed implementation identity复核：

```text
implementation commit = f307500a53457e196e96cff5695069de7eaece0b
implementation source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
implementation test blob = 266bfe45c20665dc245863c73ec644bb5059ac32
Phase-17G2 implementation record blob = fe77819f3755c969bbec22e0576bc92166997ecb
Phase-17G2A failure record blob = f09d86a09c17eefb8d4cab046109540885c8b7b1
Phase-17G2B correction implementation blob = 745f3e9474c1ac63b20eb7d7c58f67f157edffd9
Phase-17G2B1 governance-order failure blob = cb46eff5702605f021b3af3ddd7ce7e97d6a3b3a
Phase-17G3A hostile-envelope failure blob = 1c09663868d32d741359802103266e9e9bd4d38e
Phase-17G3B AST-allowlist failure blob = 2d5263518781794003b927f15facdf6d50518c53
```

全部 values由 `git rev-parse <implementation-commit>:<exact-path>`重新取得并与 supplied identities exact equal。
Source/test在 post-commit check期间没有修改。

完整 run history：

```text
pre-check implementation baseline = 18 passed in 77.26s
named py_compile after corrections = pass, 2 exact files
first strengthened focused run = 1 failed, 20 passed in 78.22s
corrected strengthened focused run = 21 passed in 80.33s
first external AST scan = failed, __future__ allowlist omission only
corrected external AST/import/capability scan = pass, 2 / 2 files
final named py_compile = pass, 2 / 2 files
named whitespace checks = pass, 8 / 8 files
Trellis implement/check context validation = pass, 94 / 94 and 94 / 94
post-commit focused run = 22 passed in 78.44s
post-commit named py_compile = pass, 2 / 2 files
post-commit external AST/import/capability scan = pass, 2 / 2 files
first post-commit governance AST run = failed, checker expected 28 instead of authoritative 27 zero keys
corrected governance/mechanics AST assertions = pass
post-commit protocol identities/ablations/gates/zero/false = 16 / 7 / 24 / 27 / 7
post-commit label-free core/same-label result/sign calls = 2 / 2 / 2
post-commit named whitespace checks = pass, 10 / 10 files
post-commit Trellis implement/check validation = pass, 98 / 98 and 98 / 98
```

首个 strengthened pytest failure由 Phase-17G3A记录；AST checker false positive由 Phase-17G3B记录。两个负证据
都没有被删除或改写。Post-commit checker把 zero-count numeric expectation误写为28的 verification-scope failure由
Phase-17G3D独立记录；corrected checker比较完整 authoritative 27-name tuple后通过，没有 implementation finding。

## Privacy、安全、observability 与 capability proof

External AST checker证明两个 ordinary executable files：

- imports只含 pure standard computation/test modules与 pinned canonical owner；
- 无 filesystem/path/CLI/environment/repository/dynamic-import/network/process/thread capability；
- 无 direct `open/exec/eval/compile/__import__/getattr/setattr` builtin call；
- 无 fixture publisher、historical artifact reader module literal；
- 无外部 checker持有的真实 sealed-role/domain/basename literal；
- hostile future behavior只使用 invented generic `heldout_probe`，在 binding/decode前拒绝。

Dynamic result的所有 `future_partition_*`、external/private/runtime counters为 exact integer 0，fixed false claims
全为 false。Errors和repr不含 hostile invented sensitive leaf。研究记录没有保存 fixture text、chat、QQ identifier、
URL、prompt、secret、search evidence或 private path。

## Gate decision 与下一步

Pure mechanics、typed applicability、A0～A6、shared statistics、24-gate computation、16-key governance map、
external-label replay和 executable future-zero capability已在 exact committed source/test上重新通过。Implementation
commit、source/test blobs和全部 retained implementation/failure records identities均已独立绑定。

Phase-17G1A/G1AA/G1B已经解决并锚定原 source self-binding问题；post-commit tests/static checks证明 current
implementation符合 correction。Phase-17G3D只记录 external checker错误的28-key expectation，corrected 27-name
checker通过，不构成 implementation blocker。

因此本 gate接受 `f307500a53457e196e96cff5695069de7eaece0b` 为 Phase-17G2 pure evaluator implementation
commit。下一步只能建立 separate Phase-17G4 evaluator implementation documentation anchor；anchor提交后才能执行
exact constants-only source freeze并新建 Phase-17G5记录。不得跳到 publisher、fixed inputs或 future access。

```text
post-commit independent check = passed
protocol source-label correction required = false
implementation commit accepted = true
next authorized phase = Phase-17G4 implementation documentation anchor
evaluator source freeze before G4 anchor = unauthorized
development publisher = unauthorized
fixed development execution authorized = false
check commit/blob = pending
```
