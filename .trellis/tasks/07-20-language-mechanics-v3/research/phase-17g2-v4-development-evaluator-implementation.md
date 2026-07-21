# Phase-17G2 V4 pure development evaluator implementation

## 阶段决定、目标与范围

本阶段在 Phase-17G protocol commit `e3d73318a38a511ba2a842439af5ef163cdb563b` 与 documentation anchor
commit `940691dcf53ace3338584c4012cde829bb3f4306` 之后，实现独立、纯内存、invented-input-testable 的 V4
development evaluator。

实现目标是把 candidate mechanics、typed support、A0～A6 消融、clustered statistics、24 gates 与 canonical
result replay放在一个无 filesystem/CLI/repository/runtime/model/search/QQ/network/process 能力的 owner中，同时
保持固定发布仍未授权。

本阶段只创建：

```text
qq_hermes_bridge/language_mechanics_v4_study.py
tests/test_language_mechanics_v4_study.py
phase-17g2-v4-development-evaluator-implementation.md
phase-17g2a-v4-development-evaluator-card-group-scope-implementation-failure.md
```

没有创建 development publisher、receipt、result、failure fixed artifact、artifact regression或任何 tracked
selection owner。没有读取 repository fixed manifest/development bytes。

## Baseline、变量、feature groups 与条件

Baseline 是 Phase-17F committed fixture lifecycle：120 development cases、10 complete groups、40 nested
sessions、720 candidates，以及固定顺序 `V4_00/V4_10/V4_01/V4_11/V4_X/V4_M`。本阶段不修改 fixture、condition、
metric、seed、draw count、gate threshold或 source identities。

实现的 feature groups：

1. exact schema/signature/admission owner；
2. candidate soft/hard mechanics与 hard floor；
3. typed `support_retention_fit` applicability ledger；
4. condition aggregate、five case-first contrasts与 A0～A6；
5. shared complete-group/nested-session bootstrap、percentile和 LOO；
6. aggregate-only signed result、two-core deterministic replay与 validator；
7. exact 24-gate order、generic future-zero counters与 false-claim surface。

Focused tests使用独立 invented English tokens/text、invented opaque held-out slots和 caller-supplied in-memory
bytes。它们不 import fixture owner，不复用 authored fixture leaves，也不指向 fixed path。

## Public API 与 immutable types

Public API严格按协议顺序：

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

三个 public dataclass均为 `frozen=True, slots=True`。Public boundaries使用 exact built-in/dataclass type checks，
拒绝 mapping subclass、bool-as-int、conversion hook形态以及 forged `DevelopmentEvaluation`。

`ApplicabilityValue`只允许：

```text
N/A  = applicable false / value null
fail = applicable true  / value 0
pass = applicable true  / value 1
```

所有 public exceptions只输出一个 `study_v4:*` fixed code；未知异常归一为 `study_v4:type`，不把 input、field、
path或 Python exception text带出 owner。

## Payload 与 bytes capability separation

`evaluate_development_payload`：

- 只接受两个 exact dict；
- 验证完整 120-case mechanics schema与 manifest/development关系；
- 返回 `fixed_input_admitted=false`；
- 不返回 signed result、gate order、gate map或 advancement claim；
- 用于 invented hostile tests。

`evaluate_development_bytes`：

- type 与 binding在 decode前检查；invented `heldout_probe`被 binding拒绝；
- source label要求 lowercase 40-hex；implementation placeholders未冻结时 fail closed；
- literal expected size/SHA-256/Git-blob admission constants已内置；
- tests只通过 monkeypatch private implementation/admission constants来使用 invented bytes；
- canonical decode/replay后，对同一 in-memory objects运行两次 independent core evaluation；
- 两次 unsigned projections和 canonical signed result bytes必须 exact equal；
- 返回 fixed-admitted immutable envelope，publisher未来只需调用一次 wrapper。

四个 evaluator implementation identity constants保持全零 placeholders，`FIXED_DEVELOPMENT_AUTHORIZED=false`。
它们只能在后续 independent check、documentation anchor之后执行 constants-only freeze；本阶段不伪造 source
freeze commit。

## Manifest、fixture identity 与 privacy projection

实现 literal pin：

- Phase-17F protocol/correction/anchors；
- Phase-17G protocol/documentation anchor；
- canonical/index owners与 conformance identity；
- fixture implementation/anchor/source freeze/lifecycle/evidence；
- artifact-regression implementation/test/check identities；
- official manifest/development byte identities。

Manifest整体经过 exact canonical signature验证，但只投影 `partitions["development"]`。后两个 distinct opaque
slots只验证 key-set/value-shape和 manifest signature coverage；owner不保存、不索引、不输出它们的真实 role、
path、domain或 identity。

Freshness witness验证 exact protocol/seed/rank/token namespace、三槽 map shape与 predecessor-zero conservation，
只重算并比较 development source-bank/inventory digests。Result只输出 development projection。

## Candidate mechanics 与 typed support

Candidate evaluator重建 correct/concise/styled/wrong-group/mimic text realization，验证 same-confidence derangement、
style axes/marker position、three-turn reply chain、target probes与 exact echo。

Primary soft顺序、10 hard顺序以及 non-compensable hard floor全部按协议实现。关键边界：

- style-off `bounded_style_fit=0`但 `style_source_fit=1`；
- V4_X soft仍计算，唯一预期 hard source failure把 overall压到 0；
- V4_M hard保持 1，exact-one echo令 `echo_fit=0`；
- legal silence前九 soft均 N/A、十 hard均 1、overall精确为 1；
- `support_retention_fit`不进入 primary overall；
- concise fragment support为 N/A，baseline/style-only fragment support仍 applicable；
- N/A不进入 pass/fail/numerator/denominator或 gate success count。

Fraction作为所有 candidate/mean/contrast/interval/LOO内部算术。Public fraction projection包含 reduced numerator、
positive denominator和 `ROUND_HALF_EVEN` 12位 Decimal；negative zero归一为正零。

## Aggregates、A0～A6 与 statistics

Condition metrics只输出 aggregate count/fraction，无 case/group/session/text/profile/marker/echo leaves。Five contrasts
先在 complete case atom上计算，再聚合。

A0～A6 exact availability envelope全部实现：

- A0保留 concise-fragment legacy combined failure；
- A1为 typed split primary；
- A2/A3按 derived length过滤完整六-candidate cases；
- A4 case count 0，仅 `sentinel_conformance=true`，全部 estimate typed unavailable；
- A5/A6只把对应 removed control contrast/rate标为固定 reason unavailable；
- missing不编码成 numeric 0或 gate pass。

Bootstrap：

```text
complete-group seed = 2026072701
complete-group draws/calls = 3000 / 30000
nested-session seed = 2026072702
nested-session draws/calls = 3000 / 150000
```

所有 views/metrics复用同一预生成 schedules；A2/A3只在 occurrence展开后过滤 eligible complete cases。Result
只保存 seed/draw/call count和 canonical schedule SHA-256，不保存 sample indices或 RNG state。Percentile使用
`(n-1)q` exact interpolation；四个 primary directions各输出 group ordinal顺序的10-value LOO vector。

## 24 gates 与 invented positive result

Implementation-stage invented full topology明确产生：

```text
development gate count = 24
development gates true = 24
development_advancement_passed = true
internal core evaluations per bytes wrapper = 2
result validation replay = byte-identical
```

这是 invented mechanics/conformance evidence，不是 official V4 development result。它不证明真实 model generation、
human preference、real-group效果、runtime behavior、production improvement或 held-out mechanics。

## Hostile tests、commands 与结果

唯一 pytest target：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
```

最终覆盖18个 test cases，包括：

- API order/signatures、frozen/slotted与 content-safe error；
- bool/int、N/A-as-zero/pass/fail applicability attacks；
- style-off、wrong-group hard floor、mimic echo、silence parity；
- fragment support N/A与 baseline applicable conservation；
- fact/privacy/double-echo/context-chain/confidence-band mutation；
- mapping subclass rejection；
- A0～A6 removed-control/hostile availability algebra；
- exact percentile、Decimal half-even、negative zero；
- two shared 3000-draw schedules与 exact RNG call counts；
- payload-only capability、bytes admission、24/24 gate result；
- re-signed result mutation replay rejection；
- manifest freshness mutation before scoring；
- invented held-out binding rejection before decode。

Run history：

```text
first focused run = 5 passed in 78.66s
topology-strengthening run = 2 failed, 3 passed in 0.81s
corrected five-test run = 5 passed in 78.29s
expanded hostile run = 18 passed in 78.15s
final explicit 24/24 assertion run = 18 passed in 75.72s
final strengthened hard/support/continuity invariant run = 18 passed in 79.34s
named py_compile = pass
named AST/import/capability scan = pass, 2 files
```

失败 run由独立 Phase-17G2A记录保留；它没有 fixed read或 substantive mechanics result。

## Static capability proof

Named AST checker只扫描 evaluator source与 focused test，证明：

- 无 filesystem/path/CLI/repository/environment/dynamic-import module；
- 无 direct `open/exec/eval/compile/__import__/getattr/setattr` builtin-name call surface；focused test仅通过
  pytest `monkeypatch.setattr`替换 invented admission placeholders，不向 evaluator增加 dynamic attribute capability；
- 无真实 sealed role literal、fixed basename、future domain；
- 无 fixture publisher/historical reader module literal；
- imports只含 standard pure computation modules、canonical owner和 focused pytest dependencies。

Dynamic result的所有 generic `future_partition_*`、external/private/runtime counters均为 exact integer 0，所有 fixed
false claims为 exact false。

## Privacy、安全、observability 与 rollback

- source/tests不读取真实聊天、QQ identifiers、URLs、prompts、secrets、search evidence或 private input；
- tests只使用 invented in-memory leaves，不写 temp/repository artifacts；
- result/error/repr不输出 candidate/context/turn/group/session/member/marker/echo leaves；
- source无 global RNG mutation，两个 local seeded schedules deterministic；
- source freeze前可回滚本实施；Phase-17G2A negative record必须保留；
- fixed development authorization保持 false；任何后续 fixed read必须经过 independent check、anchor、constants-only
  freeze、separate publisher lifecycle和 committed preflight。

## Known limitations 与下一 gate

本实施仍不是 independent verification，也没有 official fixed bytes evidence。四个 implementation identity constants
仍是 placeholders；publisher不存在；selection/final保持 sealed。

下一 gate只能是 Phase-17G3 independent evaluator check，使用同一 exact focused allowlist、named compile、外部
static checker和 source/test diff审查。通过后先提交 Phase-17G4 documentation anchor，再执行 exact four-constant
source freeze。不得直接实现 publisher或读取 fixed input。

```text
implementation commit = pending
implementation owner Git blob = pending
implementation test Git blob = pending
implementation record commit/blob = pending
fixed development execution authorized = false
```
