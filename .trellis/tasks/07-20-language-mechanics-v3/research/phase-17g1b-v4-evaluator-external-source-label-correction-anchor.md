# Phase-17G1B V4 evaluator external source-label correction anchor

## Anchor decision

Phase-17G external source-label correction evidence已经提交并独立通过。本 anchor恢复且仅恢复 current pure
evaluator implementation/test 的 invented-input implementation授权，使其可以实现 Phase-17G1A/G1AA冻结的
external caller-label语义、四项 governance identities、exact-map validation/replay、hostile tests与 early error
precedence。

本 anchor不在自身 bytes中预写或猜测自身 commit/blob。该 Git identity只在本文件形成 committed object后存在；
后续 evaluator source必须由 external implementation step取得并写入 actual anchor commit/blob。这样不会把
self-binding circularity从 evaluator source转移到 anchor文档。

## Exact committed correction evidence

```text
correction evidence commit = 4891a2e953f95a89f084891d678ea89adf57ab2f
Phase-17G1A correction Git blob = 16b82b456428e06973e03da704013c43da4f5765
Phase-17G1AA independent-check Git blob = d82298298429fc3dc1ce11fcf9cbc213bbef4aa3
Phase-17G3C finding Git blob = c8cf91df94b8fae88d51236a2b9a5f976c9f68d4

Phase-17G protocol commit = e3d73318a38a511ba2a842439af5ef163cdb563b
Phase-17G protocol Git blob = fff51f876f18fe3a47244a1f26a5265151744710
Phase-17G1 initial anchor commit = 940691dcf53ace3338584c4012cde829bb3f4306
Phase-17G1 initial anchor Git blob = b6dfd904c9ef0ded1d50297c79001f382e07579a
```

The three correction records are exact blobs in the same committed correction-evidence commit. Phase-17G3C is the
retained negative finding; Phase-17G1A owns normative supersession; Phase-17G1AA owns the independent feasibility,
precedence, label-free-core, receipt-binding and non-self-referential-anchor check.

## Hypothesis, scope and variables

Hypothesis：在 anchor identity形成后，把 actual correction/anchor identities作为 four exact protocol-governance
literals加入 pure source，可以让 result自描述 governing correction，同时保持 pure evaluator无 repository
capability，并让 official Git provenance继续由 future publisher/preflight证明。

唯一获准修改的 executable paths：

```text
qq_hermes_bridge/language_mechanics_v4_study.py
tests/test_language_mechanics_v4_study.py
```

唯一获准新增/完成的 correction variables：

```text
phase17g_source_label_correction_commit
phase17g_source_label_correction_git_blob
phase17g_source_label_correction_anchor_commit
phase17g_source_label_correction_anchor_git_blob
```

前两项 actual values由本 anchor固定为 correction evidence commit与 Phase-17G1A blob。后两项必须使用提交本
anchor后形成的 actual anchor commit以及该 commit中本文件的 actual Git blob；它们不写入本文件，不使用
placeholder、不从 branch/latest HEAD推断，也不以 correction evidence commit或 initial G1 anchor冒充。

这四项是 result `protocol_identities` governance fields，不是 evaluator顶层 `source_commit`，也不是以下四个
later source-freeze prior-implementation placeholders：

```text
EVALUATOR_IMPLEMENTATION_COMMIT
EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB
EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB
EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
```

后四项在 current implementation仍保持 all-zero pending state，只有后续 implementation/check/documentation
anchor全部提交后才能进行 constants-only source freeze。

## Exact implementation authorization

Initial Phase-17G1对 pure evaluator mechanics implementation的授权因 G3C finding暂停。本 anchor在以下严格
边界内恢复 current implementation/test：

1. 保留 committed Phase-17G protocol的原 `protocol_identities` keys；新增且只新增四个 governance keys；
2. Source以四个 actual literals构造 expected exact map；不把 G3C或 G1AA另加为 result keys；
3. `upstream_owner_identity` gate与 `validate_result_bytes`必须重算并逐项验证 expanded exact map；
4. Missing、extra、swap、wrong correction commit/blob、wrong anchor commit/blob、uppercase、subclass和
   coherently re-signed mutation全部 fail closed；
5. `attempt_started.protocol_identities_sha256`未来对 expanded map求 digest，receipt schema不新增 keys；
6. caller-supplied source label只要求 exact built-in lowercase-40 shape；pure owner不和 self commit比较；
7. Mechanics core继续不接收 source label：执行两次 label-free core，再用同一 caller label独立构造两次
   unsigned/signed result并比较 exact bytes；
8. `validate_result_bytes`要求 result top-level label、caller label和 recomputed result label exact equal；
9. Pure source/test不新增 Git/index/repository/HEAD/path/filesystem/environment/process/subprocess capability；
10. All mechanics、metrics、typed support、A0～A6、seeds/draw schedules、24 thresholds、privacy、zero counts和
    false claims保持 byte-contract语义不变。

Current source/test可以完成原 G1 invented evaluator范围及上述 correction delta，但不得借此加入 publisher、CLI、
fixed-path、repository proof、artifact reader或 held-out fixed-role capability。任何 correction之外的 material
construct/statistics/schema change必须新建 standalone protocol correction，不能由本 anchor默许。

## Frozen early precedence

Current implementation/test必须精确实现并验证 Phase-17G1AA冻结的顺序：

```text
all public argument exact-type checks -> study_v4:type
binding mismatch -> study_v4:binding
exact-str source syntax mismatch -> study_v4:source_identity
prior implementation identity state mismatch -> study_v4:anchor_unpinned
canonical and later schema/identity/metric/result/replay boundaries -> committed existing order
```

因此 string subclass属于 `study_v4:type`；只有 exact `str`的 uppercase、non-hex或 39/41长度属于
`study_v4:source_identity`。Binding与 malformed source同时存在时先返回 `study_v4:binding`，且全部在 decode前
停止。Governance exact-map mismatch进入既有 result schema/replay边界，不得覆盖 earlier type/binding/source/
anchor failure。

## Focused hostile-test authorization

唯一 pytest target仍为：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
```

Focused tests获准且必须覆盖：

- four governance actual literals及 expanded exact key set；
- missing/extra/swap/wrong correction/anchor commit/blob/uppercase/subclass/re-signed mutations；
- exact type -> binding -> source syntax -> prior-anchor collision precedence；
- invented lowercase-40 caller label进入 invented bytes path但不形成 official provenance claim；
- caller label改变导致 validate/replay拒绝；
- two label-free core evaluations与 two same-label result constructions；
- four later source-freeze placeholders的 all-zero/mixed/malformed/frozen invented states；
- pure import/static/dynamic Git/index/repository/path/environment/process/subprocess/future capability exact zero；
- no fixed manifest/development/future reads and no publisher/artifact-regression import/call。

Tests只能使用 invented in-memory/caller-supplied payload/bytes/labels。不得读取 fixed artifacts、运行 fixture
owner/publisher/historical regression或把 actual correction identities描述为 mechanics effect。

## Privacy, observability and rollback

```text
fixed manifest reads = 0
fixed development reads = 0
fixed receipt/result/failure creations = 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
pure Git/index/repository/process/subprocess calls = 0
publisher implementation authorized = false
source freeze authorized = false
```

本 anchor只记录 aggregate commit/blob identities和 capability rules；不含 fixture leaves、chat、QQ identifier、
nickname、prompt、URL、secret、private path或 search evidence。它不产生 mechanics、model-generation、human
preference、real-group、runtime或 production claim。

Rollback：若 current uncommitted implementation无法在此 scope内通过，保留 failure/correction record并回到
committed correction evidence；不得修改本 anchor、猜测其 identity、删除 G3C negative history或放宽 exact map。

## Still unauthorized

本 anchor明确不授权：

- evaluator implementation success commit之外的 source freeze；
- evaluator implementation documentation anchor或 constants-only freeze提前发生；
- development publisher source/test/CLI；
- preflight、Git repository proof或 fixed transaction；
- fixed manifest/development read；
- fixed receipt/result/failure creation；
- historical artifact regression；
- selection/final locator、path、stat、open、read、hash、decode、evaluate或 import。

Future progression仍须：corrected implementation + focused tests + standalone record -> independent check ->
implementation documentation anchor -> exact constants-only evaluator source freeze。Publisher只有在上述全部提交后
才可能由后续 phase另行授权；fixed execution仍需 publisher implementation/check/anchor/freeze与 committed
dual-source preflight。

## Trellis context routing

Implementation/check agents必须同时读取且区分：

```text
Phase-17G3C = triggering retained self-binding finding
Phase-17G1A = normative external-label/governance correction
Phase-17G1AA = independent precedence/feasibility/non-circularity check
Phase-17G1B = narrow current implementation/test authorization
```

四份记录分别加入 `implement.jsonl` 和 `check.jsonl`，使用不同、准确的 reason，不能以单一 aggregate row或重复
path代替。

## Named checks and next gate

本阶段只允许：

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g1b-v4-evaluator-external-source-label-correction-anchor.md
git diff --check -- \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g1b-v4-evaluator-external-source-label-correction-anchor.md \
  .trellis/tasks/07-20-language-mechanics-v3/implement.jsonl \
  .trellis/tasks/07-20-language-mechanics-v3/check.jsonl
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named context-row and identity assertions over only G3C/G1A/G1AA/G1B plus implement/check JSONL
```

不运行 pytest、py_compile、import、publisher、fixture owner、artifact regression或 fixed artifact command。

Named check结果：

```text
anchor untracked whitespace check = pass
anchor Markdown fence parity = pass
named anchor/implement/check diff check = pass
G3C/G1A/G1AA/G1B implement-context uniqueness = 4 / 4
G3C/G1A/G1AA/G1B check-context uniqueness = 4 / 4
Trellis implement context validation = 98 / 98
Trellis check context validation = 98 / 98
pytest/py_compile/import/publisher/artifact regression/fixed artifact access = not run, as required
```

提交本 anchor后，implementation agent必须先取得 committed anchor的 actual commit/blob，再把四个 actual
governance literals写入 current evaluator source/test并运行 exact focused checks。本 anchor不授权 source freeze、
publisher或 fixed reads。

```text
correction evidence = committed and independently checked
current evaluator implementation/test authorization = granted only after this anchor commit
evaluator source freeze = unauthorized
development publisher = unauthorized
fixed development execution = unauthorized
future access = unauthorized
```
