# Phase-17C7 canonical map semantic-order protocol correction

## Correction decision

Phase-17C first fixed development attempt retained
`study_v3:manifest_identity` at commit
`5936d532e1a29fa4e643f68e52fcf6ed631ae2ec`。Root cause 是 evaluator 把 canonical JSON
object iteration order误当成 manifest semantic partition order。

本修正冻结一条适用于全部 Phase-17C consumer/result schema 的一般规则：

> Canonical JSON object只表达 exact key/value map；任何实验 semantic order必须由独立 exact list表达。

本修正在新 evaluator source实现和第二次 fixed attempt以前提交。旧 source
`bb6c47c63535bdc915f1f94cfd36d76e0dc8f0aa` 已 spent，不得重跑。

## Evidence boundary

Retained failure：

```text
failure commit = 5936d532e1a29fa4e643f68e52fcf6ed631ae2ec
failure record blob = b140aee6881b2ac2f4d036266960876acf85fb51
manifest reads = 1
development reads = 1
candidate scoring = 0
result absent = true
```

Diagnosis 只读取公开 aggregate manifest keys：

```text
parsed partition map keys = development, final, selection
protocol semantic order = development, selection, final
manifest.contract.partition_order = development, selection, final
```

Canonical owner使用 `sort_keys=true`，所以 parsed map按lexicographic order排列是正确行为。

## Corrected manifest contract

`manifest.partitions` validator必须：

1. require exact built-in dict；
2. require exact key set `development/selection/final`；
3. validate each role record by explicit role lookup；
4. never compare `tuple(map)` or rely on iteration order；
5. require `manifest.contract.partition_order` exact equal
   `development/selection/final`；
6. use the explicit list for any ordered traversal、fingerprint input或result rendering。

Map keys may appear in canonical lexicographic order without failure。

## Systematic map-order audit

Source audit发现两个 `tuple(dict)` sites：

1. `tuple(record["partitions"])`：external canonical map，错误，必须修正；
2. `tuple(result)` in `_development_gates`：internal pre-canonical construction assertion，并且最终 result已有
   explicit `development_gate_order`；可保留作为 source-construction check，但validator不得依赖 parsed map
   order。

其他 `.items()` / `.values()` sites只用于 set union、sum、all、local pre-aggregation或以名称访问的map构造，
不赋予 iteration order研究语义。Result已经保存 condition/soft/hard/contrast/gate explicit order lists；fixture
partition保存 condition/family/context orders；manifest contract保存 partition和其他enum orders。

## Implementation delta allowed

新 source只允许：

- 把 manifest partition iteration-order equality改为 exact key-set equality；
- 从 `manifest.contract.partition_order`读取并验证 explicit order；
- 增加 canonical-order positive test、wrong explicit order、missing/extra role和 re-signed mutation tests；
- 更新 correction/provenance identities与新 source freeze。

不得改变：

- candidate soft/hard metrics；
- overall Fraction/Decimal；
- contrasts、bootstrap、percentile、LOO；
- development gates名称、顺序、阈值；
- fixture bytes、manifest bytes、result path；
- source-label、privacy、filesystem或selection/final denial。

## Test requirements

1. Canonical manifest parsed keys为 `development/final/selection` 时通过；
2. explicit `contract.partition_order` exact original order通过；
3. order swap、duplicate、missing/extra role fail `study_v3:manifest_identity`；
4. map insertion order任意但key/value相同不影响result；
5. gate-order correction仍由 explicit `development_gate_order`保护；
6. all invented metrics/contrasts bytes在修正前后保持相同；
7. old fixed failure remains committed and result target stays absent until new preflight。

## Versioned continuation

流程必须重新形成：

```text
correction commit
  -> correction documentation anchor
  -> corrected implementation commit
  -> corrected implementation anchor
  -> constants-only new source freeze
  -> new preflight referencing old failure
  -> second fixed development transaction
```

使用同一未创建 result path是允许的，因为 first attempt在 create前失败且 target始终 absent；但新 result
必须绑定新 source commit，并在研究记录中同时引用 old failure。不得称为 `bb6c47c...` recovery。

## Authorization

Correction anchor完成后只授权 corrected evaluator implementation。当前：

```text
corrected_implementation_authorized = false until correction anchor
fixed_development_read_authorized = false
selection_authorized = false
final_authorized = false
```

## Correction identities

```text
correction commit = 191d254d9c8fe27e1f39cb36b78d18ca77937ff5
corrected protocol Git blob = 7f9055ed886f67226d6e4fc7c7b2a9e24b2e73da
correction record pre-anchor Git blob = 17bd22379dbf686c82e77e995d013340e7cc86d3
```

包含本回填的后续 documentation-only commit是 correction anchor，不能在自身正文中自我命名。Anchor后：

```text
corrected_implementation_authorized = true
fixed_development_read_authorized = false
selection_authorized = false
final_authorized = false
```
