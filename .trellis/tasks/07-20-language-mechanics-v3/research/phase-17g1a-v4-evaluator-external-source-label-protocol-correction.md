# Phase-17G1A V4 evaluator external source-label protocol correction

## Correction decision

Phase-17G3C 发现 committed Phase-17G protocol 对 pure evaluator source label 存在不可实现的 self-binding：
protocol一方面要求 result顶层 `source_commit` 表示 evaluator constants-only source-freeze commit，另一方面又
要求 pure bytes wrapper把 caller-supplied label与 source内置的同一个 source-freeze commit比较，同时禁止
source硬编码自身 commit。Git commit identity由 source bytes决定，因此 source不能非循环地预知并内置自身
commit。

本 correction保留 top-level `source_commit` 的既有语义，但把“该 label确实等于 evaluator source-freeze”的
repository证明移到 future publisher + committed preflight。Pure evaluator只验证 caller label的 exact type/
shape、四个 prior implementation identities已经冻结，并把该 caller label持续绑定进 evaluation、render和
replay。Pure evaluator不自绑定、不访问 Git、index、repository、HEAD、filesystem、process或 environment。

本文件显式 supersede/interpret Phase-17G protocol中的冲突条款；不修改已提交 protocol正文，不改变任何
treatment、fixture、metric、A0～A6、bootstrap seed、24-gate threshold、result schema、future sealing或 privacy
contract。

## Baseline and triggering evidence

```text
Phase-17G protocol commit = e3d73318a38a511ba2a842439af5ef163cdb563b
Phase-17G protocol blob = fff51f876f18fe3a47244a1f26a5265151744710
Phase-17G1 documentation anchor commit = 940691dcf53ace3338584c4012cde829bb3f4306
Phase-17G1 documentation anchor blob = b6dfd904c9ef0ded1d50297c79001f382e07579a
Phase-17G3C finding = uncommitted standalone evidence
current committed HEAD = 940691dcf53ace3338584c4012cde829bb3f4306
fixed development authorization = false
development publisher/preflight = not implemented
fixed manifest/development reads = unauthorized
```

Phase-17G3C确认当前 source-freeze topology只有以下四个 prior identity placeholders：

```text
EVALUATOR_IMPLEMENTATION_COMMIT
EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB
EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB
EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
```

它们分别绑定 source-freeze之前已经存在的 implementation commit、implementation owner blob、unchanged
focused-test blob和 implementation documentation-anchor commit。它们都可以在后续 constants-only freeze中
非循环地写入；evaluator source-freeze commit本身不属于这四项，也不得新增为 self constant。

## Hypothesis, variables and non-changes

Hypothesis：把 Git identity admission放在具有 repository capability的 publisher/preflight，而让 pure wrapper
只处理 caller-owned bytes/label，可以同时满足 exact official provenance、deterministic replay与 pure capability
separation，不需要自引用 commit或放松 fixed execution gate。

唯一变化的协议变量：

```text
pure source-label admission = exact built-in lowercase-40 shape, not self-commit equality
official evaluator-label equality owner = future publisher + committed preflight
official publisher-label equality owner = committed preflight
result/replay source label = exact caller-supplied evaluator label
```

保持不变：literal manifest/development identities、canonical admission、binding、candidate scoring、typed support、
style/hard-floor contracts、A0～A6 availability、shared draw schedules、24 gates、receipt-first exact-once lifecycle、
future-zero capability和 false-claim boundaries。Result schema名称不变，但 §9.1 `protocol_identities` exact map按
本 correction新增四个 governance fields；这是使 official result绑定实际 governing protocol所必需的显式
shape correction，不是 optional metadata。

## Explicit supersession and interpretation

### 1. Protocol §4.3 and §5.1 source-label admission

Superseded text：protocol §5.1 item 3中“caller-supplied pure-evaluator source label必须与 provenance-freeze
constant exact”的 self-equality要求，以及 §4.3中任何可被解释为 pure owner拥有 expected self commit的语句。

Replacement contract：

1. `source_commit` 必须是 exact built-in `str`；subclass、bytes、mapping、conversion hook或其它 type以
   `study_v4:type`拒绝；
2. value必须匹配 exact lowercase `[0-9a-f]{40}`；uppercase、short、long或 non-hex拒绝；
3. 四个 prior identity constants必须全部是 exact built-in lowercase-40、全部非 zero placeholder；
4. `FIXED_DEVELOPMENT_AUTHORIZED` 必须继续是 exact built-in `False`；pure source freeze不通过 boolean edit授权；
5. pure evaluator不比较 caller label与 implementation commit、anchor、HEAD或任何内置 self-source constant；
6. exact `str`的 value-shape failure使用 content-free `study_v4:source_identity`；prior constants未冻结或
   mixed/malformed state使用 `study_v4:anchor_unpinned`。

为消除 committed §5.1 capability order与 §11.1列表顺序可能产生的 collision歧义，本 correction冻结 bytes
wrapper和 result validator的 exact early precedence：

```text
all public argument exact-type checks -> study_v4:type
binding mismatch -> study_v4:binding
exact-str source syntax mismatch -> study_v4:source_identity
prior implementation identity state mismatch -> study_v4:anchor_unpinned
input/result canonical and later schema/identity/replay boundaries -> existing order
```

因此 invented held-out binding在任何 decode前拒绝；一个同时具有错误 binding与 malformed source value的调用先
返回 `study_v4:binding`。这只明确既有 capability admission，不改变后续 canonical、fixture、metric、result
signature或 replay code。

这里“prior identities已冻结”表示四个 literal values由 constants-only source-freeze及其 Git blob固定，并由
publisher/preflight外部验证其历史来源；pure owner只验证 frozen-state shape，不声称单靠自身证明 Git ancestry。

### 2. Protocol §9.1 and §13.1 top-level source semantics

Retained interpretation：official fixed result顶层 `source_commit` 仍表示 exact evaluator constants-only
source-freeze commit。它不是 implementation commit、independent-check commit、documentation anchor、publisher
commit、preflight HEAD或 arbitrary run identifier。

Pure `evaluate_development_bytes(..., source_commit=label)` 先对不含 source label的 mechanics core执行两次
in-memory replay；core projections exact equal后，wrapper把同一个 exact caller label放入两次独立构造的
unsigned result并要求 canonical signed bytes相同。`render_result_bytes` 对包含该 label的 result签名；
`validate_result_bytes(..., source_commit=label)` 必须要求：

```text
caller label type/shape exact
result top-level source_commit == caller label
recomputed evaluation source_commit == caller label
unsigned projection deep-equal
canonical signed result bytes byte-identical
```

因此 replay证明“result与 caller label一致”，不单独证明“caller label是 Git中的 evaluator source-freeze”。
后一个命题只能由 publisher/preflight提供。

### 3. Future publisher ownership

Development publisher必须在 evaluator source-freeze已经提交后实现/冻结以下 exact prior constants：

```text
evaluator source-freeze commit
evaluator frozen source Git blob
evaluator implementation commit/owner blob/test blob/documentation-anchor commit
evaluator independent-check identity required by committed records
Phase-17G protocol/correction/correction-anchor identities
```

Publisher调用 pure wrapper时，必须把其内置的 exact evaluator source-freeze commit作为唯一
`source_commit` label传入；不得从 HEAD、environment、CLI alternate、mutable module state、filesystem content
或 result反推。Publisher不得允许 caller另行选择 evaluator label。

Publisher自己的 CLI `--source-commit` 继续表示 publisher constants-only source-freeze commit，不得与
evaluator label混用。Receipt/failure顶层 source仍绑定 publisher source-freeze；result顶层 source仍绑定
evaluator source-freeze。

### 4. Committed preflight and dual-source repository proof

Protocol §13.1中的笼统 `HEAD/source equality` 在本 correction中 supersede为以下 non-circular dual-source
contract：

1. evaluator source-freeze commit与 publisher source-freeze commit均已提交，且都是 committed preflight
   authorization commit的 ancestors；
2. execution-time repository `HEAD` 必须等于 exact committed preflight authorization commit，而不是强迫
   evaluator或 publisher source-freeze label等于较晚的 docs-only HEAD；
3. Git object projection必须证明 evaluator path在 evaluator source-freeze commit的 blob等于预注册 frozen
   evaluator blob，并且该 path在 execution HEAD仍为同一 blob；
4. 同样证明 publisher path在 publisher source-freeze commit的 blob等于 frozen publisher blob，并且在
   execution HEAD仍未变化；
5. exact related-scope index projection必须等于 HEAD，拒绝 staged/unstaged drift、wrong index framing、wrong
   ancestry、wrong source label、wrong blob、missing correction/anchor或 extra related path；
6. preflight明确授权一个 evaluator label、一个 publisher label和一个 fixed transaction；不得接受 aliases、
   branch name、abbreviation、uppercase hash、latest-commit推断或 retry label。

第2项的 expected preflight commit不能由 preflight commit自身、publisher source或“当前 HEAD就是 expected”
推导，否则会把 evaluator self-binding悖论搬到 authorization HEAD。其唯一 owner是 commit形成并经 review后，
由 external fixed-preflight invocation持有的 exact lowercase full commit identity。该 invocation：

- 在 publisher CLI之外接收并固定一个 exact preflight commit，不新增 publisher CLI flag；
- 证明 supplied identity对应的 commit/tree含 exact preflight document blob与全部 required ancestors；
- 要求 execution HEAD和 related-scope index/worktree projection exact等于该 commit/tree；
- 把 verified evaluator label、publisher label、preflight commit、source blobs与 related-scope fingerprint作为
  publication-result/lifecycle audit的 aggregate evidence；
- 不把 branch、`HEAD` observation、environment或 mutable file当 expected identity。

Publisher在 transaction admission中仍重新验证 evaluator/publisher literal source labels、frozen blobs和
related-scope clean/index projection，然后才创建 receipt。External preflight拥有 expected authorization HEAD；
publisher拥有固定 source/blob与 dirty/index defenses。二者联合提供 non-circular proof，不声称 pure owner或
publisher单独证明较晚 preflight commit。Future preflight record必须冻结两个 checks之间的 no-drift/abort规则；
任何 HEAD/index变化都在 receipt前停止，且不授权 retry。

Evaluator/publisher source mismatch必须在 publisher/preflight的 source/index boundary拒绝，发生在 output
construction、durable receipt、fixed input read、decode和 pure wrapper call之前。Pure wrapper如果被 ordinary
invented test直接传入另一个合法 lowercase label，只把它当 caller label并绑定 replay；该行为不是 official
fixed provenance，也不能绕过 publisher/preflight。

### 5. Governing correction identities in official result

Official result如果只保留原 Phase-17G protocol/anchor identities，而不记录本 source-label correction及其
anchor，就无法从 result本身判断采用的是已证明不可实现的 self-binding语义，还是本 correction的 external
binding语义。Publisher receipt/preflight单独记录 correction仍不足以修复 result的 governing-protocol缺口：
result validator和 artifact replay必须在不依赖可变文档解释的情况下拒绝旧 identity shape。

因此本 correction显式 supersede Phase-17G protocol §9.1 的 `protocol_identities` exact shape，在原 keys之外
新增且只新增以下四个 exact fields：

```text
phase17g_source_label_correction_commit
phase17g_source_label_correction_git_blob
phase17g_source_label_correction_anchor_commit
phase17g_source_label_correction_anchor_git_blob
```

四个 values分别是：本 correction的 commit、该 commit中本文件的 Git blob、后续 separate correction-anchor
commit、该 anchor commit中 anchor文档的 Git blob。全部必须为 exact built-in lowercase-40。它们在 evaluator
implementation开始前已存在，因此可以非循环地作为 literal protocol identities写入 pure source；它们不是
前述四个 evaluator implementation source-freeze placeholders，也不改变 constants-only evaluator freeze的四项
prior implementation replacement。

Pure evaluator对这四项只做 literal exact-map/schema/replay binding，不访问 Git。Future publisher/preflight必须
通过 committed object/index/related-scope evidence证明四项等于 actual correction/anchor objects，并证明
evaluator source在 implementation时已包含它们。`upstream_owner_identity` gate、result validator、receipt
evaluation-completed identity projection和 lifecycle audit都必须把四项作为 required conjunct。

这不修改 receipt event exact key sets：`attempt_started.protocol_identities_sha256`必须对包含新增四项的 exact
protocol map求 canonical digest；`evaluation_completed.result_identity`通过 actual validated result bytes间接绑定
同一 map。不得把四项作为额外 receipt keys塞入 `evaluation_completed`，也不得只依赖 receipt而跳过 result
validator的 exact-map replay。

Implementation/check获准的 exact changes包括：

- `protocol_identities` map加入上述四个 keys，原 keys一个不少且不得 alias/rename；
- source以 correction anchor冻结的 literal values构造 expected map；
- focused invented tests断言 exact key set和值；
- missing、extra、swap、wrong commit、wrong blob、wrong anchor、uppercase、subclass及 coherently re-signed
  mutation全部 fail closed；
- `validate_result_bytes`重算时要求四项 exact，不得只验证 signature自洽；
- invented tests不调用 Git，也不把这些 governance identities当作 evaluator source label。

Correction commit/blob和 anchor commit/blob当前均为 pending；在 separate anchor提交并给出四个 exact values前，
implementation不得猜测、使用 zero placeholder、从 HEAD推导或省略这些 fields。

## Hostile invented-test contract

Implementation-stage focused tests可使用 invented lowercase-40 label（例如单一 invented hex字符重复 40次）
验证 type/shape、result binding和 replay，不需要、也不得读取 Git或已知 fixed source-freeze identity。Tests必须
覆盖：

- string subclass以 `study_v4:type`拒绝；uppercase、non-hex、39/41长度以 `study_v4:source_identity`拒绝；
- binding与 source同时错误时先返回 `study_v4:binding`，全部发生在 decode前；
- four-prior all-zero/mixed/malformed state为 `anchor_unpinned`；
- four-prior frozen invented state + invented lowercase label可以进入 invented bytes path；
- changed caller label使 result validation/replay拒绝；
- correction governance四 fields的 exact key/value、missing/extra/swap/re-sign mutations均拒绝；
- pure source/import graph无 Git/index/repository/path/subprocess/environment capability；
- tests不把 invented label描述为 official evaluator source evidence。

未来 publisher tests另行用 invented repository graph证明 evaluator/publisher双 source labels、HEAD preflight、
exact blobs与 related-scope projection；不得让 pure test承担 repository proof。

## Capability, privacy, observability and rollback

```text
pure Git/index/repository calls = 0
pure filesystem/path/environment/process/subprocess calls = 0
publisher/preflight repository capability = future, separately bounded
fixed manifest/development reads = 0 / 0 at correction phase
fixed receipt/result/failure creation = 0 / 0 / 0 at correction phase
future partition capability = 0
model/runtime/search/OCR/OneBot/QQ/network/thread calls = 0
```

本 correction只含 aggregate identity topology和 fixed codes；不含 fixture leaves、chat、QQ identifier、nickname、
prompt、URL、secret、private path或 search evidence。它不产生 mechanics result，也不授权 model、human
preference、real-group、runtime或 production claim。

Rollback：保留 Phase-17G3C finding和本 correction，不把当前 uncommitted implementation静默解释为已冻结。
Correction提交后若发现新的 source-binding ambiguity，必须创建另一 standalone correction + anchor；不得修改
已提交 source identity或把 arbitrary label重新命名为 official evidence。

## Exact authorization and commit gates

Fixed execution继续 unauthorized，直至以下顺序全部完成：

```text
1. Phase-17G3C finding + this Phase-17G1A correction committed
2. separate Phase-17G1B correction documentation anchor committed；Git object identity在该 commit形成后由后续
   evaluator source literals与 external checks固定。Anchor文档不得在自身 bytes中预写自身 commit/blob；它
   授权后续 source使用 actual correction commit/blob与 actual anchor commit/blob四项 exact governance fields
3. evaluator implementation + focused invented tests + standalone implementation record committed
4. evaluator independent check and all retained failure/correction records committed
5. evaluator implementation documentation anchor committed
6. constants-only evaluator source freeze committed and independently recorded
7. publisher implementation + focused temporary tests committed
8. publisher independent check + implementation documentation anchor committed
9. constants-only publisher source freeze committed and independently recorded
10. dual-source fixed publication preflight committed
11. only then: exactly one receipt-first fixed development transaction
```

Correction anchor之前不得提交 implementation作为 authorized success，不得进入 evaluator source freeze，不得
实现 publisher，不得读 fixed inputs。Correction anchor只恢复 invented-input evaluator implementation授权；它
不授权 publisher或 fixed execution。

## Named checks

本 correction phase只允许：

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g1a-v4-evaluator-external-source-label-protocol-correction.md
git diff --check -- \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g1a-v4-evaluator-external-source-label-protocol-correction.md
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
rg named consistency checks over only committed Phase-17G protocol, Phase-17G1 anchor, Phase-17G3C finding and this correction
```

不运行 pytest、py_compile、import、fixture owner、publisher、artifact regression或 fixed artifact command。

## Result and next gate

本 correction解决 self-commit circularity，同时保留 official result的 evaluator source-freeze语义、pure replay
binding与 dual-source repository proof。Named checks结果：

```text
named untracked-document whitespace check = pass
named committed-protocol conflict-clause presence check = pass
named Phase-17G1 anchor identity/capability check = pass
named Phase-17G3C finding requirement check = pass
correction four-prior/source-label/replay/preflight/gate assertions = pass
correction-governance result identity decision = four exact fields required
Trellis implement context validation = 94 / 94
Trellis check context validation = 94 / 94
pytest/import/publisher/artifact regression/fixed artifact access = not run, as required
```

下一 gate：提交 Phase-17G3C finding与本 correction；随后以 separate documentation-only commit建立
Phase-17G1B correction anchor。Anchor必须逐项固定本 correction commit/blob和 G3C finding identity，再决定
是否恢复当前 evaluator implementation/check流程。

```text
protocol correction = passed named checks; pending commit
correction commit = pending
correction Git blob = pending
fixed development execution = unauthorized
```
