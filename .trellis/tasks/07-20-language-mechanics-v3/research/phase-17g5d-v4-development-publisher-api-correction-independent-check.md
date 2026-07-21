# Phase-17G5D V4 development publisher API correction independent check

## Check goal、baseline and exact scope

本 documentation-only check独立审查 Phase-17G5C是否在 G6 code/test出现前唯一冻结 publisher public API、outcome
lifecycle、actual terminal artifact binding、receipt/failure prefix semantics、CLI inertness和 non-circular source
governance。

Baseline：

```text
Phase-17G5C correction commit = 24eabd518a0af31092ae9fb628c14d979f9ef18e
Phase-17G5C correction blob = 76fd072cd0d6ff445c9c6bcde1a66e5c632eafee

evaluator source-freeze commit/blob = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd / c07c885bf35108e8ac3df1bd734a511f3d049cc3
evaluator focused-test blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
G5 record commit/blob = 5d633736455b7f8703c3e3f0e2b2a8bbedfc6667 / f15d151af9d3888566440bdbf45b9ff1e53c17a6
G5B check commit/blob = e62cd3821f4c2e279ff2a4d61c45ecfcba3280f9 / a7db783d86053ceeddf0a5731fb4dd1c57f05c13
fixed development authorization = false
```

Scope只含 committed Phase-17G/G1A/G5/G5B/G5C documentation和 source-state identity text。没有创建/import
publisher source/test，没有运行 pytest、py_compile、CLI、publisher、artifact regression或 fixed/future reader，
也没有修改 context或 evaluator source/test。

## Public API and signature audit

G5C exact `__all__`只有六项且 order固定。五个 callable/type signatures现在冻结 parameter kinds/defaults：

- outcome前四 fields required positional-or-keyword，result/failure exact default None；
- receipt validator只有 receipt bytes可 positional，其余 keyword-only，artifact defaults exact None；
- failure validator只有 failure bytes可 positional，receipt/source keyword-only required；
- fixed publisher source keyword-only required；
- main argv positional-or-keyword，default exact None；
- no variadic、overload、alias或 public seam。

`Sequence`固定来自 `collections.abc`且只表达 annotation；runtime argv仍只接受 exact list/tuple of exact strings。

独立审查发现原 draft把“全部 public exceptions是 fixed code”扩展到了 Python signature binding，这是不可实现的：
unknown keyword/missing/duplicate/wrong arity在函数体前产生 built-in `TypeError`。G5C现明确把这类 TypeError作为
public seam不存在的 exact证据；domain fixed-code承诺从成功 argument binding后开始。这样无需引入 forbidden
`*args/**kwargs`。

## Outcome states、repr and actual evidence audit

`DevelopmentPublicationOutcome` frozen/slotted、field order/default/repr contract exact。Source在 bound constructor
中先验证；其余 status/count/bytes/invariants用 receipt code。Count必须由 actual canonical LF receipt lines重算。

三种且只有三种 statuses：

```text
passed = four-event result_committed + actual result bytes only
failed = 2/3/4-event failure_committed + actual failure bytes only
failed_receipt_incomplete = 1..3-event nonterminal durable prefix + at most one actual retained artifact
```

Terminal outcomes必须通过 public actual-byte validators；identity-only/self-consistent map不够。Bytes fields不进入
repr或 exception text。

### Incomplete prefix clarification

Original draft没有唯一说明 append/readback failure后哪些 receipt bytes可进入 outcome。现冻结为最后一个完整
canonical LF line prefix，且每行已经 append、fsync、readback验证；unconfirmed partial append不进入 bytes/count。
若连 durable/readback-valid `attempt_started`都不能证明，不得伪造 incomplete outcome，只能抛 earliest fixed code
并留 external partial state给 audit。

Result bytes只可在 result-intent prefix及完整 target operations后出现；failure bytes只可在 actual failure target
create/write/fsync/readback/private validation后出现；两者互斥且可同时为 None。Visibility必须和 cumulative counts/
prefix一致。

## Receipt/failure recursion and prefix audit

Public receipt validator只接受 terminal receipt并要求对应 actual terminal artifact。Success重算 result identity并
绑定 evaluation/result-intent/result-committed三处；failure调用 actual failure validator。

Public failure validator使用 private non-recursive receipt parser，避免：

```text
validate_receipt -> validate_failure -> validate_receipt recursion
```

Failure root的 `receipt_event_count`是 `failure_committed`之前 prefix长度，而 outcome count是完整 terminal receipt
长度；`receipt_prefix_sha256`绑定 exact prefix bytes。Private candidate validator可在 terminal append前验证 current
prefix，但不能替代 public terminal validator。该 topology可实现且不形成 failure-bytes/terminal-event circularity：
failure bytes先绑定 prefix，terminal event随后绑定 actual failure identity。

## Source lifecycle and dual-label audit

Publisher source有四个 all-zero prior implementation placeholders和 exact false authorization。Pending/mixed/
malformed在 source boundary停止；later freeze只替换四项且不嵌入自身 source-freeze commit。External preflight拥有
exact publisher source label/repository proof。

Dual labels保持分离：

```text
evaluator result source = embedded 8ca8b6ac...
receipt/failure source = external publisher source-freeze label
publisher CLI source = publisher label only
```

Publisher不得接受 caller evaluator label，也不从 HEAD/environment/path/result推导。

## Non-circular governance correction

审查发现 draft虽规定 correction -> check -> anchor -> G6 sequence，却没有要求 G6 source把该 governing correction
固定为 literals。现新增两个 exact maps：

- `PUBLISHER_PROTOCOL_IDENTITIES`：Phase-17G/G1A identities加 G5C correction、G5D check、future G5E anchor共14项；
- `PUBLISHER_EVALUATOR_IDENTITIES`：evaluator freeze commit/blob/test、G5 record commit/blob、G5B check commit/blob
  共7项。

G5C correction commit/blob exact `24eabd... / 76fd07...`；G5D/G5E identities只在各自 commit形成后由 G6 source
写入，禁止 placeholders或 HEAD inference。因此全部 governance values早于 implementation且非循环。

`attempt_started.protocol_identities_sha256`和 `fixture_identities_sha256`分别绑定 exact maps，不增加 receipt
keys。G5B1/G5B2作为 retained checker failures不冒充 normative aliases。

## Error precedence and failure preservation audit

Public receipt/failure validators现在明确先验证 publisher source type/syntax，再验证 artifact byte types与后续
canonical/schema/binding。Outcome constructor同样 source先于 status/count/bytes。CLI binding/shape先于 source，
但 exact flag shape加 invalid source value进入 `source`，不会误标为 `cli`。

Transaction order继续：

```text
cli -> source -> index -> output -> receipt -> input -> evaluation -> result -> readback -> failure
```

Durable attempt后禁止 retry/delete/replace。Preservation失败只有在存在 privately validated durable prefix时才返回
incomplete outcome；否则抛 earliest code，不伪造 evidence。False mechanics gate仍产生完整 result而不是 retry。

## CLI runtime and public/private seam audit

Import、default、help、invalid shape保持 fixed-path/evaluator inert。Help只允许 fixed static usage；status写 stdout，
fixed errors写 stderr，均 exact single bounded line。Exact CLI shape但 malformed source进入 source code。

Public surface无 path/root/output/fault/retry/force/callback/reader/writer seam。Implementation tests只能经 private
transaction/helper使用 tmp_path、invented repository/bytes与 bounded exact fault plan；private names不进 `__all__`
或 CLI。Unexpected public seam keyword由 Python signature TypeError拒绝。

## Counts、privacy and fixed-zero audit

Success exact operation counts保持 manifest/development各1/1/1、wrapper1、core2、result operations各1、failure0。
Failure/incomplete只报告已完成 operations，不预报。Receipt source/zero/false/detail key sets、terminal exclusivity与
actual artifact identity都 fail closed。

```text
publisher source/test created = 0 / 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
evaluator source/test modifications = 0 / 0
publisher/CLI/import execution = 0
```

Correction/check不含 fixture leaves、chat、QQ identifier、URL、prompt、secret、search evidence或 private path。

## Material corrections made during check

1. 冻结 exact Parameter kinds/defaults及 Python binding TypeError boundary；
2. 冻结 incomplete prefix durability/readback和 artifact visibility conservation；
3. 冻结 outcome/receipt/failure source-first collision precedence；
4. 区分 CLI shape failure与 valid-shape invalid source，并固定 stdout/stderr behavior；
5. preservation没有 valid attempt prefix时禁止 fabricated incomplete outcome；
6. 新增 non-circular 14-key publisher protocol map与7-key evaluator lifecycle map。

这些修正只消除 API/lifecycle歧义，不实现代码、不改 committed Phase-17G receipt schemas/event order/metrics/gates。

## Named checks and results

```text
G5C commit/blob and G5/G5B/G1A identity assertions = pass
exact signatures/kinds/defaults/statuses/repr assertions = pass
terminal actual-byte/recursion/prefix semantics assertions = pass
lifecycle/dual-label/error/CLI/private-seam assertions = pass
non-circular correction/check/anchor/G6 governance assertions = pass
named G5C/G5D whitespace checks = pass
Trellis implement/check validation = pass, 117 / 117 and 117 / 117
pytest/pycompile/import/publisher/fixed readers = not run
```

## Authorization decision and next gate

```text
publisher API correction independent check = passed after recorded clarifications
blocker = none
publisher implementation = still unauthorized
```

下一步只允许 separate Phase-17G5E correction documentation anchor。G5E不得在自身 bytes中预写自身 commit/blob；
其 commit形成后，G6 source才能写入 actual G5C/G5D/G5E governance identities并实现 publisher + invented temporary
tests。G5E不授权 fixed entry、fixed reads、publication或 future access。

```text
next authorized phase = Phase-17G5E correction anchor only
G6 implementation before G5E = unauthorized
fixed development execution = unauthorized
independent-check commit/blob = pending
```
