# Phase-17G1AA V4 evaluator external source-label correction independent check

## Check goal、baseline 与 scope

本 check在任何 correction anchor、evaluator implementation commit、publisher或 fixed-input access之前，独立审查
Phase-17G1A source-label correction是否真正消除 Phase-17G3C发现的 self-binding circularity，同时保留 result
顶层 source语义、pure replay、exact governance identities、dual-source repository proof与 future-zero boundaries。

Baseline：

```text
Phase-17G protocol commit = e3d73318a38a511ba2a842439af5ef163cdb563b
Phase-17G protocol blob = fff51f876f18fe3a47244a1f26a5265151744710
Phase-17G1 anchor commit = 940691dcf53ace3338584c4012cde829bb3f4306
Phase-17G1 anchor blob = b6dfd904c9ef0ded1d50297c79001f382e07579a
Phase-17G3C source-label finding = uncommitted standalone evidence
Phase-17G1A correction = uncommitted draft
fixed development authorization = false
```

审查只读取 committed Phase-17G protocol、Phase-17G1 anchor、current Phase-17G3C finding、Phase-17G1A correction与
current pure source/test的 source text。没有 import或执行 evaluator，没有运行 pytest、fixture owner/publisher、
artifact regression或 fixed artifact command，也没有读取 manifest/development/future artifact bytes。

## Independent conclusion

经以下 material corrections后，Phase-17G1A真正把 official Git provenance与 pure replay分为两个可证命题：

```text
pure owner proves = caller label exact type/shape + result/replay binds that exact label
publisher proves = only its literal evaluator source-freeze label reaches official wrapper call
external committed preflight proves = evaluator/publisher labels and frozen blobs match reviewed Git objects
```

Pure owner不再需要预知自己的 source-freeze commit，也没有新增 Git/index/repository capability。Official result
顶层 `source_commit`仍表示 evaluator constants-only source-freeze commit；invented ordinary calls可以绑定另一个
合法 label，但不能获得 official provenance claim。

## Material findings and corrections

### 1. Source subclass error被错误归入 source syntax

Draft把 exact-type和 value-shape failure都写成 `study_v4:source_identity`，与 committed public exact-type boundary及
current source不一致。修正后：string subclass/bytes/其它 type统一 `study_v4:type`；只有 exact `str`的 uppercase、
non-hex或长度错误使用 `study_v4:source_identity`。

### 2. Binding/source/anchor collision precedence未冻结

Committed protocol的列表顺序与 capability-order prose可能被不同实现解释。Correction现显式冻结：

```text
type -> binding -> source syntax -> prior-anchor frozen state -> canonical/later boundaries
```

因此 held-out binding与 malformed source同时出现时先在 binding拒绝，且仍在任何 decode前停止。该顺序与 current
pure wrapper/result validator一致，不改变后续 canonical、fixture、metric、signature或 replay code。

### 3. Mechanics core被误写为“使用 source label”

Current core只计算 mechanics，不接受 source label。修正后文档准确表示：先执行两次 label-free core并比较；再以
同一个 caller label独立构造两次 unsigned/signed result并比较 bytes。这保持 source label不污染 metrics、bootstrap
或 gates，同时证明 result与 caller label绑定。

### 4. Preflight HEAD可能重现同一 self-binding

Draft要求 execution HEAD等于 preflight authorization commit，但未说明谁持有 expected commit。若 publisher、
preflight文档自身或“当前 HEAD”推导 expected value，原悖论只是从 evaluator移到 preflight。

修正后 expected authorization commit只能在 commit形成并 review后，由 external fixed-preflight invocation以 exact
full hash持有。External preflight验证 commit/tree/preflight blob/ancestors/HEAD/index/worktree；publisher另行重验
literal evaluator/publisher labels、source blobs和 dirty/index boundaries。二者联合形成 non-circular proof，且不
增加 publisher CLI flag。Future preflight record必须冻结 no-drift/abort rule；任何两检查间的 HEAD/index变化都在
durable receipt前停止且不授权 retry。

### 5. Receipt governance binding可能被误解为 schema expansion

Correction要求 receipt evaluation evidence绑定新增 governance identities，但 event schema没有四个新 keys。现明确：

- `attempt_started.protocol_identities_sha256` digest包含 expanded exact map；
- `evaluation_completed.result_identity`通过 actual validated result bytes间接绑定同一 map；
- 不向 receipt event增加额外 keys；
- result validator仍必须执行 exact-map replay，不能只信 receipt digest。

### 6. Correction anchor不能再次自写自身 commit

Correction现在明确 Phase-17G1B anchor文档不在自身 bytes中预写自己的 commit/blob。Git object identity在 anchor
commit形成后建立；之后 evaluator source才把 actual correction commit/blob与 actual anchor commit/blob四项作为
literal identities写入。这一顺序非循环。

## Four governance identities exact-map audit

Phase-17G1A只在原 `protocol_identities` keys之外新增以下四项：

```text
phase17g_source_label_correction_commit
phase17g_source_label_correction_git_blob
phase17g_source_label_correction_anchor_commit
phase17g_source_label_correction_anchor_git_blob
```

Exact-map supersession充分且有界：

- 原 Phase-17G keys必须全部保留，不 alias、不 rename；
- 只新增上述四项，不加入 evaluator source label或 publisher/preflight identity；
- correction与anchor objects都早于 evaluator implementation source，因此能作为非循环 literals；
- 四项全部 exact lowercase-40 built-in strings，missing/extra/swap/wrong commit/blob/anchor/uppercase/subclass及
  coherently re-signed result mutation均 fail closed；
- current all-zero evaluator implementation placeholders仍是独立四项，不与 governance map混用；
- result validator重算 exact map；publisher/preflight再以 object/index evidence验证 literals的 Git真实性。

G3C finding identity不需要加入 official result map：它是触发/negative evidence，normative semantics由 committed
correction与anchor四项完整表示。Correction anchor仍应在自己的研究记录中固定 G3C finding identity以保留因果链。

## Publisher、preflight and dual-source feasibility

拓扑可实现且不混淆两个 source labels：

```text
result source_commit = evaluator source-freeze commit
receipt/failure source_commit = publisher source-freeze commit
publisher CLI --source-commit = publisher source-freeze commit only
publisher internal wrapper source label = literal evaluator source-freeze commit only
external preflight expected HEAD = reviewed preflight authorization commit
```

Publisher在 evaluator freeze之后实现，因此可以非循环地内置 evaluator freeze commit/blob及 correction governance
identities。Publisher自身 freeze随后形成；更晚的 external preflight再证明两个 frozen sources都是 authorization
commit ancestors且 execution tree未改变。Wrong label/blob/ancestry/index/related-scope state全部在 output、receipt、
fixed read、decode或 wrapper call之前拒绝。

External expected preflight identity不是 branch、abbreviation、environment或 latest-HEAD inference。它不进入 pure
owner/result schema，也不复用 publisher CLI source参数。Publication result/lifecycle audit必须记录 aggregate
preflight identity与 no-drift evidence，但不得把 private path、command output或 repository content写入 artifacts。

## Error、hostile-test、privacy and future-zero audit

Correction后的 hostile contract覆盖：

- exact type、binding、source syntax和 prior-anchor precedence；
- invented lowercase label进入 invented bytes path但不形成 official claim；
- changed caller label导致 result replay拒绝；
- four governance keys的 exact-map及 coherently re-signed attacks；
- pure source/import graph的 Git/index/repository/path/process/environment zero；
- future publisher tests使用 invented repository graph验证双 source、HEAD、blob和 related-scope，不让 pure tests
  承担 repository proof。

Correction不改变 treatment、fixture identities、metrics、typed support、A0～A6、draw seeds/calls、24 gates、receipt
event order、future-partition zero counters或 false claims。新增 governance identities只属于 aggregate protocol map；
不记录 fixture leaves、chat、QQ identifier、URL、prompt、secret、search evidence或 private path。

## Named checks and results

只运行 correction phase允许的 named documentation checks：

```text
named correction/independent-record whitespace checks = pass
committed conflict-clause and source-semantics presence checks = pass
Phase-17G1 anchor capability/authorization checks = pass
Phase-17G3C self-binding requirements = pass
four-prior/error/replay/governance/preflight/receipt assertions = pass
Trellis implement/check context validation = pass, 94 / 94 and 94 / 94
pytest/py_compile/import/publisher/artifact regression/fixed artifact access = not run
```

## Authorization decision and next gate

```text
source-label correction independent check = passed after recorded corrections
self-binding paradox eliminated = yes
top-level evaluator source semantics retained = yes
pure result/replay binding retained = yes
four governance identities non-circular/exact = yes
dual-source publisher/preflight topology implementable = yes
fixed development authorization = false
```

下一步可以把 Phase-17G3C finding、corrected Phase-17G1A与本 independent check作为 correction evidence提交。随后
必须单独提交 Phase-17G1B documentation anchor。Anchor commit形成后，current pure implementation/test才可加入四项
actual governance literals与新增 hostile assertions，并重新运行 Phase-17G3 exact checks；不得直接进入 evaluator
source freeze、publisher implementation或 fixed input access。

```text
independent-check commit/blob = pending
correction anchor = pending
implementation authorization restored only after correction anchor = false
```
