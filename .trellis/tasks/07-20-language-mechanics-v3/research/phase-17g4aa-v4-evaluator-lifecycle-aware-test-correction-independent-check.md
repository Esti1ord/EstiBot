# Phase-17G4AA V4 evaluator lifecycle-aware test correction independent check

## Check goal、baseline and exact scope

本 documentation-only check独立审查 committed Phase-17G5A failure与 Phase-17G4A correction，确认首次 source-freeze
failure的根因分类、rollback、explicit lifecycle states、test-only lineage、new freeze binding和 final source-only
boundary可实现且非循环。

Baseline：

```text
correction evidence commit = d74d86e5753510b7b77baa1fd832c9a24baff3d4
Phase-17G4A correction blob = 0f394ed6d4903bae51a3cad299f0038a7f20ef7c
Phase-17G5A failure blob = d83350791ca518c64563aff0e2caf3e38ea19d45

accepted implementation commit = f307500a53457e196e96cff5695069de7eaece0b
accepted source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
accepted test blob = 266bfe45c20665dc245863c73ec644bb5059ac32
accepted independent-check commit = 39973aafc01b07ebf88ee08975cbeb9fd9d370be
Phase-17G4 anchor commit/blob = f27152cce5e603630e712edae96e852ec085aef7 / 9597419ed278ba54b8484360aae95983307a24b3

failed uncommitted freeze source blob = 85e148aa79d951be4e74239658429900f6aace8f
fixed development authorization = false
```

Scope只含 G4、G5A、G4A、current source/test text与 Git object/blob/diff metadata。没有修改 source/test/context，
没有运行 pytest、py_compile或 import，没有调用 publisher/artifact regression，也没有读取 fixed manifest、
development或 future artifacts。

## Root-cause classification audit

G5A的分类正确：四个 replacement本身使 `_implementation_frozen()`从 pending变为 frozen，因此一个 valid
binding/source call应越过 `anchor_unpinned`并到达更后的 boundary。失败 test没有显式安装 pending state，而是
依赖 pre-freeze module base恰好全零；source freeze后同一 assertion自然得到 `fixture_identity`。

这不是 evaluator precedence、source reconstruction、mechanics、typed support、A0～A6、bootstrap、24 gates、
privacy或 future-zero failure。把 evaluator改回永远返回 `anchor_unpinned`会破坏 freeze语义；只把旧 expected code
改成 `fixture_identity`又会丢失 pending/mixed/malformed evidence。因此 lifecycle-aware test-only correction是最小且
正确的变量。

## Rollback and committed source-state proof

Correction evidence commit只增加 G5A/G4A两份 docs。其 tree中的 source/test blobs以及 current worktree都为：

```text
source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
test blob = 266bfe45c20665dc245863c73ec644bb5059ac32
source four identities = all zero placeholders
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
source/test worktree diff = empty
```

因此 failed four-value attempt已完全 rollback，没有 partial/mixed frozen source进入 commit。Read-only historical
four-replacement reconstruction必须且确实产生 retained negative blob `85e148...`；该 blob只作 failure identity，
不得被新 freeze复用为 expected output。

## Explicit lifecycle-state audit

Corrected focused test必须为每个 case显式安装四个 implementation identities和
`FIXED_DEVELOPMENT_AUTHORIZED=False`，不读取 import-time base state：

```text
pending = four explicit zeros
mixed = at least one explicit nonzero lowercase-40 + at least one explicit zero
malformed = four explicit assignments with at least one wrong type/uppercase/non-hex/wrong length
frozen = four explicit distinct nonzero exact built-in lowercase-40 invented values
```

Pending/mixed/malformed对 `evaluate_development_bytes`与 `validate_result_bytes`都在 valid binding/source后返回
`study_v4:anchor_unpinned`。Type、binding和 source-syntax collisions继续按：

```text
type -> binding -> source_identity -> anchor_unpinned -> fixture_identity/later boundaries
```

### Frozen validator ambiguity and correction

G4A draft最初把 frozen next boundary概括为 invented noncanonical input都返回 `fixture_identity`，但 validator先验证
`result_bytes` canonical/schema/signature。若 result自身 noncanonical，正确结果是更早的 `study_v4:canonical`，不能
证明 manifest/development next boundary。

G4A现明确冻结 API-specific evidence：

- evaluator使用 invented noncanonical manifest/development，返回 `fixture_identity`；
- validator使用一个 wholly in-memory、canonical、signed且通过 result前置验证的 invented result，再配合未被
  monkeypatch成 official identity的 invented manifest/development，重算时返回 `fixture_identity`；
- frozen validator + noncanonical result返回 `canonical`是合法但不属于 input-identity证据。

Invented valid result必须在同一 test内产生并显式恢复 temporary expected-input monkeypatch，不能读取 fixed data、
依赖另一 test输出或依赖 pytest order。

## Test-only lineage and non-circular freeze audit

Sequence可实现且无 self-reference：

1. G5A/G4A与本 check先作为 docs evidence存在；
2. separate G4B correction anchor提交，且不在自身 bytes中预写自身 commit/blob；
3. test-only implementation只改 focused test，source保持 blob `ffc35f...`；
4. implementation commit形成后，new test blob与 commit identity可由 post-commit check外部取得；
5. separate corrected implementation anchor在 check后形成，同样不自写 commit/blob；
6. 更晚的 source-only freeze才把已存在的 implementation commit、same source-owner blob、new test blob与 new
   anchor commit写入四个 constants。

Final freeze replacements必须绑定：

```text
EVALUATOR_IMPLEMENTATION_COMMIT = new test-only implementation commit
EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB = new lifecycle-aware test blob
EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = new corrected implementation anchor commit
```

所有四个 target identities都在 source-freeze commit之前形成，因此非循环。Final freeze commit只允许 source一个
tracked file、exact four replacements、test/docs/context/spec零变化并保持 authorization false。Verifier从 accepted
source blob执行同样四 replacements重建 final source blob，并独立绑定 new lineage；不得从 failed blob继续编辑。

## Privacy、future-zero and rollback boundaries

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
publisher/artifact regression imports or calls = 0 / 0
source behavior changes authorized before final freeze = 0
```

Test-only implementation继续只使用 invented in-memory bytes/labels。记录不含 fixture leaves、chat、QQ identifier、
URL、prompt、secret、search evidence或 private path。任何 test-only failure必须单独保留；不得恢复 failed worktree
blob、修改 evaluator行为或把 fixed read作为 lifecycle setup。

## Material findings and corrections

本 check对 G4A做两项明确化：

1. 每个 lifecycle state除四个 constants外，还必须显式安装 exact
   `FIXED_DEVELOPMENT_AUTHORIZED=False`；
2. frozen validator若要证明 next input boundary为 `fixture_identity`，必须先提供 preflight-valid invented result；
   noncanonical result正确停在 `canonical`。

这两项只消除测试协议歧义，不改变 source、test、error order、metrics、gates或 official label semantics。

## Named checks and results

本 check只运行 named documentation/source-state checks：

```text
G4A/G5A commit and blob identities = pass
correction commit changed paths = exact two docs
committed/current rollback source blob = ffc35f... / ffc35f...
committed/current test blob = 266bfe... / 266bfe...
source four placeholders + authorization false state = pass
historical failed four-replacement reconstruction = 85e148..., pass
pending/mixed/malformed/frozen and API-specific next-boundary assertions = pass
new implementation/test/anchor freeze-binding and source-only sequence assertions = pass
named G4A/G5A/G4AA whitespace checks = pass
Trellis implement/check context validation = pass, 107 / 107 and 107 / 107
pytest/py_compile/import/publisher/fixed readers = not run
```

## Authorization decision and next gate

```text
G5A root-cause classification = accepted
rollback/source/test identity = accepted
lifecycle-aware test correction = passed after recorded clarifications
non-circular test-only/new-freeze lineage = accepted
blocker = none
```

下一步只允许 separate Phase-17G4B correction documentation anchor。G4B提交前不得编辑 test；G4B只恢复
test-only implementation授权，不授权 source change、source freeze、publisher或 fixed reads。Test-only implementation
之后仍必须经过 standalone record、post-commit independent check和 new corrected implementation anchor，才能进入
新的 source-only freeze。

```text
next authorized phase = Phase-17G4B correction anchor only
test-only implementation before G4B = unauthorized
source freeze = unauthorized
development publisher = unauthorized
fixed development execution = unauthorized
independent-check commit/blob = pending
```
