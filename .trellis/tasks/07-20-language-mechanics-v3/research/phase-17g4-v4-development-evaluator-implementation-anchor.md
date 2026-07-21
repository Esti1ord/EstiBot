# Phase-17G4 V4 development evaluator implementation anchor

## Anchor decision

Phase-17G2 pure evaluator implementation及 Phase-17G3 independent check已经提交。Exact committed source/test在
independent-check commit中保持 byte-identical；focused invented suite、named compile、external capability scan、
governance/mechanics assertions与 retained-failure audit均通过。

本 anchor接受 implementation commit `f307500a53457e196e96cff5695069de7eaece0b`，并且只授权下一
Phase-17G5 constants-only evaluator source freeze。它不授权 publisher、fixed manifest/development read、fixed
receipt/result/failure creation、artifact regression或任何 future partition access。

本 anchor不在自身 bytes中预写或猜测自身 commit/blob。提交形成 actual anchor Git identity后，Phase-17G5
source freeze才可把 actual anchor commit写入第四个 placeholder。Anchor blob不进入这四个 source-freeze
constants，也不得为了“自证”写回本文件。

## Exact implementation identities

```text
implementation commit = f307500a53457e196e96cff5695069de7eaece0b
implementation source Git blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
implementation test Git blob = 266bfe45c20665dc245863c73ec644bb5059ac32

independent-check commit = 39973aafc01b07ebf88ee08975cbeb9fd9d370be
Phase-17G3 independent-check Git blob = 9d1d8a67ee3708f38c091d1f58237815d60a46e0
Phase-17G3D checker-failure Git blob = fc38bfd295578a9606de8dae524ec0fe7e2f3bc7
```

Named Git projection confirms：

```text
source blob at independent-check commit = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
test blob at independent-check commit = 266bfe45c20665dc245863c73ec644bb5059ac32
implementation commit is ancestor of independent-check commit = true
```

## Exact standalone implementation and negative-evidence records

All supplied abbreviated identities were independently expanded with
`git rev-parse <owning-commit>:<exact-path>`：

| Record | Owning commit | Exact Git blob | Evidence role |
|---|---|---|---|
| Phase-17G2 implementation | `f307500a53457e196e96cff5695069de7eaece0b` | `fe77819f3755c969bbec22e0576bc92166997ecb` | Initial pure evaluator implementation and invented evidence |
| Phase-17G2A scope failure | `f307500a53457e196e96cff5695069de7eaece0b` | `f09d86a09c17eefb8d4cab046109540885c8b7b1` | Retained `_core` card-group scope failure |
| Phase-17G2B correction implementation | `f307500a53457e196e96cff5695069de7eaece0b` | `745f3e9474c1ac63b20eb7d7c58f67f157edffd9` | External-label and 16-key governance implementation |
| Phase-17G2B1 test-oracle failure | `f307500a53457e196e96cff5695069de7eaece0b` | `cb46eff5702605f021b3af3ddd7ce7e97d6a3b3a` | Retained canonical-map iteration-order test failure |
| Phase-17G3 independent check | `39973aafc01b07ebf88ee08975cbeb9fd9d370be` | `9d1d8a67ee3708f38c091d1f58237815d60a46e0` | Final independent implementation acceptance |
| Phase-17G3A hostile-envelope failure | `f307500a53457e196e96cff5695069de7eaece0b` | `1c09663868d32d741359802103266e9e9bd4d38e` | Retained canonical-precedence test-fixture failure |
| Phase-17G3B AST-allowlist failure | `f307500a53457e196e96cff5695069de7eaece0b` | `2d5263518781794003b927f15facdf6d50518c53` | Retained external checker `__future__` omission |
| Phase-17G3D zero-count checker failure | `39973aafc01b07ebf88ee08975cbeb9fd9d370be` | `fc38bfd295578a9606de8dae524ec0fe7e2f3bc7` | Retained erroneous 28-vs-authoritative-27 expectation |

G2A、G2B1、G3A、G3B与 G3D均保留 negative history。它们没有被后续 pass覆盖，也没有改变 fixed data、
mechanics thresholds或 source identities。G3D corrected checker比较 authoritative 27-name tuple后通过，明确
`implementation finding = false`。

## Accepted implementation surface

Accepted source/test精确为：

```text
qq_hermes_bridge/language_mechanics_v4_study.py
tests/test_language_mechanics_v4_study.py
```

Independent check证明：

- exact public API与 frozen/slotted hostile envelopes；
- literal manifest/development admission identities与 development-only projection；
- typed support、style-off baseline、V4_X hard floor、V4_M exact echo和 silence parity；
- A0 legacy combined reconstruction、A1 typed primary、A2/A3 filtered controls、A4 sentinel、A5/A6 unavailable
  algebra；
- shared complete-group/nested-session schedules、exact percentile、LOO与 no-silent-strengthening 24 gates；
- caller-owned external source label、two label-free core evaluations、two same-label result constructions与 full
  result replay；
- 16-key protocol-governance exact map和 source-label correction identities；
- 27 exact zero counters、7 false claims及 pure Git/filesystem/runtime/future capability zero。

Accepted verification history includes：

```text
post-commit focused suite = 22 passed in 78.44s
post-commit named py_compile = pass, 2 / 2 files
post-commit external AST/import/capability scan = pass, 2 / 2 files
corrected governance/mechanics assertions = pass
protocol identities / ablations / gates / zero / false = 16 / 7 / 24 / 27 / 7
label-free core / same-label result / signatures = 2 / 2 / 2
```

These are invented/offline conformance results. They do not prove model generation, human preference, real-group
naturalness, runtime behavior, production improvement or selection/final mechanics。

## Exact Phase-17G5 source-freeze authorization

At implementation commit, the only four authorized placeholders are：

```text
EVALUATOR_IMPLEMENTATION_COMMIT = "0" * 40
EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40
FIXED_DEVELOPMENT_AUTHORIZED = False
```

After this anchor is committed, one constants-only Phase-17G5 commit may change exactly four value expressions in
`qq_hermes_bridge/language_mechanics_v4_study.py`：

```text
EVALUATOR_IMPLEMENTATION_COMMIT
  zero placeholder -> f307500a53457e196e96cff5695069de7eaece0b

EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB
  zero placeholder -> ffc35f07039ed4552775a4526c3ea62d8f4b9ce0

EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB
  zero placeholder -> 266bfe45c20665dc245863c73ec644bb5059ac32

EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  zero placeholder -> actual committed Phase-17G4 anchor commit
```

The G4 anchor commit is obtained only after this document is committed. It must be an exact lowercase full commit and
must contain this anchor as reviewed. It is not inferred from branch name、abbreviation、environment、mutable HEAD at
runtime or source self-reference。

`FIXED_DEVELOPMENT_AUTHORIZED`必须保持 exact built-in `False`。Source freeze不能修改 boolean、expected input
identities、protocol/governance map、metrics、A0～A6、seeds、gates、errors、replay、zero counters、imports、API、
comments、formatting或任何其它 source line。

## Exact freeze diff and commit boundary

Phase-17G5 freeze commit必须满足：

```text
changed tracked file count = 1
changed file = qq_hermes_bridge/language_mechanics_v4_study.py
changed semantic assignments = exact four placeholders only
test file changes = 0
research/spec/context changes in source-freeze commit = 0
FIXED_DEVELOPMENT_AUTHORIZED = False before and after
fixed artifact operations = 0
```

The freeze verifier must reconstruct the frozen source from blob
`ffc35f07039ed4552775a4526c3ea62d8f4b9ce0` by exactly four unambiguous replacements, verify the focused test remains
blob `266bfe45c20665dc245863c73ec644bb5059ac32`, and verify implementation/check/G4 ancestry. Mixed、partial、extra、
duplicate、malformed、uppercase或 wrong-value replacement全部 fail closed。

The source-freeze commit contains only the source file. After it commits, create a separate Phase-17G5 source-freeze
record and a separate independent source-freeze check record. Those documentation commits may bind the actual freeze
commit/blob and focused results; they must not be folded into or retroactively amend the source-freeze commit。

## Permitted Phase-17G5 checks

Only the exact positive allowlist may run：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
./venv/bin/python -m py_compile qq_hermes_bridge/language_mechanics_v4_study.py
named external AST/import/capability scan over exact source + focused test
named historical four-replacement source reconstruction
git diff --check -- exact source and current standalone G5 records
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
```

Do not run repository-root/broad pytest、fixture owner/publisher tests、historical artifact regression、development
artifact test或任何 fixed input command。No fixed file is needed to prove source identity freeze。

## Privacy, observability and rollback

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
publisher/artifact regression imports or calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

This anchor records aggregate identities、counts、fixed error classes and authorization topology only. It contains no
fixture leaves、chat、QQ identifiers、nickname、prompt、URL、secret、private path或 search evidence。

Rollback：source freeze前可撤销 uncommitted four-line edit。Source freeze提交后必须保留该 exact source identity；
若 four-replacement reconstruction、focused test、AST scan或 ancestry任一失败，创建 standalone failure record并
停止，不追加第五处修改、不修改 test、不把 `FIXED_DEVELOPMENT_AUTHORIZED`改成 true，也不进入 publisher。

## Still unauthorized

This anchor does not authorize：

- any evaluator edit except the exact four-value freeze；
- source-freeze commit containing docs、tests、context或 spec；
- development publisher source/test/CLI；
- fixed manifest/development filesystem access；
- receipt/result/failure publication；
- development artifact regression；
- selection/final locator、path、stat、open、read、hash、decode、evaluate或 import；
- mechanics、threshold、seed、gate、privacy或 result-schema changes。

Publisher remains blocked until the evaluator source-freeze commit、separate G5 record and independent G5 check are all
committed and separately audited. Fixed execution remains blocked until the later publisher implementation/check/
anchor/source-freeze and committed dual-source preflight全部完成。

## Trellis context routing

Implementation and check agents must receive each of the following as a separate context row：

```text
Phase-17G2 = accepted implementation baseline
Phase-17G2A = retained card-group scope failure
Phase-17G2B = accepted external-label/governance implementation
Phase-17G2B1 = retained canonical-map test-oracle failure
Phase-17G3 = independent implementation acceptance and complete result history
Phase-17G3A = retained hostile-envelope fixture failure
Phase-17G3B = retained AST allowlist checker failure
Phase-17G3D = retained zero-count checker expectation failure
Phase-17G4 = exact four-value source-freeze authorization
```

Each path must occur exactly once in `implement.jsonl` and exactly once in `check.jsonl`, with an accurate distinct
reason. Existing Phase-17G3C context remains exactly once and must not be added again。

## Named checks and next gate

This phase permits only：

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g4-v4-development-evaluator-implementation-anchor.md
git diff --check -- \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g4-v4-development-evaluator-implementation-anchor.md \
  .trellis/tasks/07-20-language-mechanics-v3/implement.jsonl \
  .trellis/tasks/07-20-language-mechanics-v3/check.jsonl
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named Git identity/context uniqueness assertions over G2/G2A/G2B/G2B1/G3/G3A/G3B/G3D/G4
```

No pytest、py_compile、import、publisher、artifact regression或 fixed artifact command runs in the anchor phase。

Named check results：

```text
anchor untracked whitespace check = pass
anchor Markdown fence parity = pass
named anchor/implement/check diff check = pass
implementation/check source-test Git identity checks = pass
source/test worktree modifications = 0 / 0
G2/G2A/G2B/G2B1/G3/G3A/G3B/G3D Git blob checks = 8 / 8
G2/G2A/G2B/G2B1/G3/G3A/G3B/G3D/G4 implement-context uniqueness = 9 / 9
G2/G2A/G2B/G2B1/G3/G3A/G3B/G3D/G4 check-context uniqueness = 9 / 9
existing G3C implement/check context count = 1 / 1
Trellis implement context validation = 107 / 107
Trellis check context validation = 107 / 107
pytest/py_compile/import/publisher/artifact regression/fixed artifact access = not run, as required
```

After this anchor commits, the only next implementation is the exact four-value source-only freeze described above。

```text
implementation accepted = true
independent check passed = true
constants-only evaluator source freeze = authorized only after this anchor commit
development publisher = unauthorized
fixed development execution = unauthorized
future access = unauthorized
```
