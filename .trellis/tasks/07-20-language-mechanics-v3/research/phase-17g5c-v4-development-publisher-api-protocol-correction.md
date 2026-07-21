# Phase-17G5C V4 development publisher API protocol correction

## Correction decision

The committed Phase-17G protocol freezes the development publisher public API names、CLI shape、receipt/failure schemas、
event orders and broad error precedence, but it does not freeze exact Python signatures、the immutable outcome fields and
state invariants、or whether public validators must bind actual terminal artifact bytes。Those omissions permit mutually
incompatible implementations to satisfy the same name-only contract。

This correction freezes the publisher API before any G6 code exists。It follows the established project publisher
pattern—frozen/slotted content-safe outcome、receipt-first exact-once transaction、private temporary/fault seams—while
requiring stronger V4 actual-byte/source binding：a terminal receipt validator cannot accept a self-consistent identity
map without the actual result or failure bytes。

This phase creates documentation only。It does not implement/import publisher code、construct fixed paths、read fixed
manifest/development、create receipt/result/failure artifacts、run a publisher or change task context。

## Frozen evaluator lifecycle baseline

```text
evaluator final source-freeze commit = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
evaluator frozen source Git blob = c07c885bf35108e8ac3df1bd734a511f3d049cc3
evaluator focused-test Git blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c

Phase-17G5 source-freeze record commit = 5d633736455b7f8703c3e3f0e2b2a8bbedfc6667
Phase-17G5 record Git blob = f15d151af9d3888566440bdbf45b9ff1e53c17a6

Phase-17G5B independent-check commit = e62cd3821f4c2e279ff2a4d61c45ecfcba3280f9
Phase-17G5B independent-check Git blob = a7db783d86053ceeddf0a5731fb4dd1c57f05c13
Phase-17G5B1 ancestry-checker failure Git blob = ed06862c61c022dc9ca2930e0f2e41d29f755618

Phase-17G5B2 checker-failure commit = 581c5f733604fd16b8ac64bec226adf0d0262f23
Phase-17G5B2 checker-failure Git blob = 04c6321b8e36faa0423e6d746951b60e0fb14f97

Trellis implement/check context validation = 117 / 117 and 117 / 117
fixed development authorization = false
```

G5B proves the evaluator freeze is exact one-file/four-value、test unchanged、authorization false and free of repository/
filesystem capability。G5B1 and G5B2 remain verification-scope negative evidence；their corrected reruns passed and
`implementation/context finding=false`。

## Scope, hypothesis and non-changes

Hypothesis：freezing exact public signatures、outcome states and actual-byte validators before implementation prevents
receipt/result/failure identity drift without giving callers path selection、fault injection、retry or fixed-data
capability。

The only changed protocol variable is publisher API precision。Unchanged contracts include：

- pure evaluator source/result schema、mechanics、typed support、A0～A6、statistics and 24 gates；
- literal manifest/development identities；
- evaluator result top-level source = evaluator source-freeze commit；
- receipt/failure source = publisher source-freeze caller label；
- four-event success、three terminal failure sequence shapes and append-only hash chain；
- receipt-first exact-once、no-replace、no-retry and retained failure/partial evidence；
- privacy、future-zero、false-claim and publisher/fixed-execution authorization boundaries。

## Exact public surface and `__all__`

The exact public `__all__` order remains the committed protocol order and may contain no additional name：

```text
LanguageMechanicsV4DevelopmentPublicationError
DevelopmentPublicationOutcome
validate_receipt_bytes
validate_failure_bytes
publish_fixed_development
main
```

Exact signatures：

```text
DevelopmentPublicationOutcome(
    status: str,
    source_commit: str,
    receipt_event_count: int,
    receipt_bytes: bytes,
    result_bytes: bytes | None = None,
    failure_bytes: bytes | None = None,
)

validate_receipt_bytes(
    receipt_bytes: object,
    *,
    source_commit: object,
    result_bytes: object = None,
    failure_bytes: object = None,
) -> tuple[dict[str, object], ...]

validate_failure_bytes(
    failure_bytes: object,
    *,
    receipt_bytes: object,
    source_commit: object,
) -> dict[str, object]

publish_fixed_development(*, source_commit: object) -> DevelopmentPublicationOutcome

main(argv: Sequence[str] | None = None) -> int
```

Exact parameter kinds/defaults：

```text
DevelopmentPublicationOutcome.__init__
  status/source_commit/receipt_event_count/receipt_bytes = POSITIONAL_OR_KEYWORD, required
  result_bytes/failure_bytes = POSITIONAL_OR_KEYWORD, exact default None
validate_receipt_bytes
  receipt_bytes = POSITIONAL_OR_KEYWORD, required
  source_commit = KEYWORD_ONLY, required
  result_bytes/failure_bytes = KEYWORD_ONLY, exact default None
validate_failure_bytes
  failure_bytes = POSITIONAL_OR_KEYWORD, required
  receipt_bytes/source_commit = KEYWORD_ONLY, required
publish_fixed_development
  source_commit = KEYWORD_ONLY, required
main
  argv = POSITIONAL_OR_KEYWORD, exact default None
```

`Sequence` is imported from `collections.abc` and used only for the annotation surface；runtime still applies the exact
list/tuple rule below。No function has variadic positional/keyword parameters。

No positional alternate、overload、alias、path/root/output argument、role/seed/draw/threshold argument、fault/retry/
force/overwrite/callback seam or generic options mapping is public。`Sequence` is imported only for the CLI type surface；
runtime argument validation still rejects non-list/tuple shapes through the fixed CLI path rather than invoking user
conversion hooks。

Python argument binding occurs before a function body。Unknown keyword、missing required argument、duplicate argument or
wrong arity therefore raises ordinary built-in `TypeError` and is the exact evidence that no public seam exists；it cannot
be normalized to a domain code without adding forbidden `*args/**kwargs`。The fixed `study_v4_publication:*` exception-text
contract applies after successful Python signature binding。Tests must not include secret/content values in hostile
unknown keyword names。

## `DevelopmentPublicationOutcome` exact contract

`DevelopmentPublicationOutcome` is a public `@dataclass(frozen=True, slots=True)` with exact field order：

```text
status
source_commit
receipt_event_count
receipt_bytes = field(repr=False)
result_bytes = field(default=None, repr=False)
failure_bytes = field(default=None, repr=False)
```

Constructor/`__post_init__` exact-type rules：

- exact built-in `str` status and source；source is lowercase full 40-hex；
- exact non-bool `int` receipt count；
- exact built-in nonempty `bytes` receipt；
- result/failure are exact built-in nonempty `bytes` or exact `None`；
- subclasses、memoryview、bytearray、conversion hooks、negative/zero count、extra fields and forged same-type states fail
  closed；source type/syntax failures use `study_v4_publication:source`，all other constructor status/count/bytes/terminal
  invariant failures use `study_v4_publication:receipt`；
- repr contains only class name、status、source_commit and receipt_event_count；all three bytes fields are absent from
  repr and exception text。

After successful Python constructor binding, validation order is exact publisher source type/syntax -> status/count/
bytes exact types -> receipt line/count validation -> status-specific terminal/incomplete invariants。Thus a malformed
source wins over a simultaneously malformed status；all later outcome failures use `study_v4_publication:receipt`。

For every status, `receipt_event_count` must equal the actual number of canonical LF-terminated lines in
`receipt_bytes`；it is never trusted as an independent caller assertion。

Exact statuses and invariants：

### `development_publication_passed`

```text
receipt_event_count = 4
receipt terminal event = result_committed
result_bytes = actual nonempty terminal result bytes
failure_bytes = None
validate_receipt_bytes(..., result_bytes=actual, failure_bytes=None) = pass
```

### `development_publication_failed`

```text
receipt_event_count = 2, 3 or 4 according to one exact terminal-failure sequence
receipt terminal event = failure_committed
result_bytes = None
failure_bytes = actual nonempty terminal failure bytes
validate_receipt_bytes(..., result_bytes=None, failure_bytes=actual) = pass
validate_failure_bytes(actual, receipt_bytes=receipt, source_commit=source) = pass
```

### `development_publication_failed_receipt_incomplete`

This is retained nonterminal evidence, not a terminal receipt and never a success：

```text
receipt_event_count = exact valid prefix length, 1 through 3
receipt has no result_committed/failure_committed terminal
at most one of result_bytes/failure_bytes is non-None
any non-None bytes are the actual retained target bytes, never an invented identity projection
public validate_receipt_bytes rejects the nonterminal prefix
private bounded prefix/artifact validators establish constructor invariants
main returns failure code
source is permanently spent after durable attempt_started
```

`receipt_bytes` is exactly the last prefix whose complete canonical LF-terminated lines were successfully appended、
fsynced and read back；an unconfirmed partial write/append is excluded。If no durable/readback-valid `attempt_started` line
can be established, no incomplete outcome may be fabricated：the public entry raises the earliest fixed receipt/failure
code while preserving whatever external partial state exists for later audit。

Retained artifact visibility must agree with prefix semantics and cumulative operation counts：

- `result_bytes` may be non-None only after a valid `result_intent` prefix and an actual result create/write/fsync/readback
  sequence；
- `failure_bytes` may be non-None after any durable prefix only when an actual failure create/write/fsync/readback/
  private-validation sequence completed but terminal receipt append did not；
- a prefix before `result_intent` cannot carry result bytes；
- bytes for a target whose completed operations are not represented by the privately validated state are rejected；
- both artifact fields may be None when preservation stopped before either target became verifiably available。

No other status exists。A terminal success cannot carry failure bytes；a terminal failure cannot carry result bytes；
result/failure actual bytes cannot both be visible。A malformed outcome is never normalized to a plausible status。

## Publisher implementation lifecycle and no self-reference

Publisher source begins with exactly four all-zero prior-implementation placeholders：

```text
PUBLISHER_IMPLEMENTATION_COMMIT = "0" * 40
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40
FIXED_DEVELOPMENT_AUTHORIZED = False
```

Exact lifecycle states：

- pending：all four zero and authorization exact false；implementation tests/private temporary paths are available,
  public fixed entry fails at `study_v4_publication:source` before target construction or fixed input access；
- frozen：all four exact nonzero lowercase-40 and authorization exact false；technical fixed entry can proceed only when
  external committed preflight supplies/validates the exact publisher source label and repository state；
- mixed/malformed/uppercase/wrong type or authorization not exact false：fail closed at source boundary；
- no source constant contains、predicts or derives the publisher source-freeze commit itself。

The later publisher constants-only freeze replaces only these four prior identities。`FIXED_DEVELOPMENT_AUTHORIZED`
remains false；a separate external preflight authorizes one exact source label/transaction without code edit。

## Publisher correction governance identities

G6 source is implemented only after this correction、its independent check and a separate anchor have committed。It
must therefore embed two exact flat maps whose values all pre-exist implementation and are non-circular。

`PUBLISHER_PROTOCOL_IDENTITIES` exact keys：

```text
phase17g_protocol_commit
phase17g_protocol_git_blob
phase17g_protocol_anchor_commit
phase17g_protocol_anchor_git_blob
phase17g_source_label_correction_commit
phase17g_source_label_correction_git_blob
phase17g_source_label_correction_anchor_commit
phase17g_source_label_correction_anchor_git_blob
phase17g_publisher_api_correction_commit
phase17g_publisher_api_correction_git_blob
phase17g_publisher_api_correction_check_commit
phase17g_publisher_api_correction_check_git_blob
phase17g_publisher_api_correction_anchor_commit
phase17g_publisher_api_correction_anchor_git_blob
```

The first eight values are exact：

```text
e3d73318a38a511ba2a842439af5ef163cdb563b / fff51f876f18fe3a47244a1f26a5265151744710
940691dcf53ace3338584c4012cde829bb3f4306 / b6dfd904c9ef0ded1d50297c79001f382e07579a
4891a2e953f95a89f084891d678ea89adf57ab2f / 16b82b456428e06973e03da704013c43da4f5765
bddba8e0b08329c458754b76b51640a74ac52d1e / 3c31713ef68e3c2d57f322bc17703b41ec31a40d
```

Publisher correction commit/blob are
exactly `24eabd518a0af31092ae9fb628c14d979f9ef18e` / `76fd072cd0d6ff445c9c6bcde1a66e5c632eafee`；
check and anchor identities remain pending until their separate commits form。G6 source may add them only as actual
lowercase-40 literals after the anchor；it may not use zero placeholders、HEAD inference or self identities。

`PUBLISHER_EVALUATOR_IDENTITIES` exact keys：

```text
evaluator_source_freeze_commit
evaluator_source_freeze_git_blob
evaluator_focused_test_git_blob
evaluator_source_freeze_record_commit
evaluator_source_freeze_record_git_blob
evaluator_source_freeze_check_commit
evaluator_source_freeze_check_git_blob
```

These exact values are the G5/G5B identities in the frozen baseline。G5B1/G5B2 remain retained negative checker
evidence and are not normative map aliases。

```text
8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd / c07c885bf35108e8ac3df1bd734a511f3d049cc3
focused test = f4b3ac449c9a204544441c1f76004c8d2287bc9c
5d633736455b7f8703c3e3f0e2b2a8bbedfc6667 / f15d151af9d3888566440bdbf45b9ff1e53c17a6
e62cd3821f4c2e279ff2a4d61c45ecfcba3280f9 / a7db783d86053ceeddf0a5731fb4dd1c57f05c13
```

Both maps require exact built-in dict、exact ordered key tuple and exact lowercase-40 values。Missing/extra/swap/
subclass/wrong literal/coherently re-signed receipt mutation fails closed。Future
`attempt_started.protocol_identities_sha256` is the canonical digest of the first map；
`attempt_started.fixture_identities_sha256` binds the second map plus the committed literal manifest/development
identities already frozen by Phase-17G。No receipt event key is added。

## Dual source ownership

Publisher source embeds the already frozen evaluator identities：

```text
EVALUATOR_SOURCE_FREEZE_COMMIT = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
EVALUATOR_SOURCE_FREEZE_GIT_BLOB = c07c885bf35108e8ac3df1bd734a511f3d049cc3
EVALUATOR_FOCUSED_TEST_GIT_BLOB = f4b3ac449c9a204544441c1f76004c8d2287bc9c
```

The publisher passes exactly `8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd` as `source_commit` to
`evaluate_development_bytes` and `validate_result_bytes`。It does not accept an evaluator label from caller、CLI、path、
environment or mutable HEAD。

External caller `source_commit` for `publish_fixed_development`/CLI is the publisher source-freeze label。Receipt and
failure events bind this publisher label；the signed result binds the embedded evaluator label。Future committed preflight
must prove both source commits/blobs、ancestry、HEAD/index/related scope and no drift before receipt。Mismatch stops at
source/index boundary before output、receipt、fixed input read or evaluator call。

## `validate_receipt_bytes` actual-byte binding

Admission precedence after Python signature binding：publisher source exact type/syntax -> receipt bytes exact type ->
result/failure argument exact types and branch combination -> receipt canonical/schema/signature/hash chain -> terminal
sequence/details/counts -> actual terminal artifact binding。

Wrong source type/subclass/syntax uses `study_v4_publication:source`。Wrong receipt/result/failure argument type、branch
combination、receipt source mismatch or terminal actual-byte mismatch uses `study_v4_publication:receipt`。

The validator accepts terminal receipts only：

```text
success = attempt_started, evaluation_completed, result_intent, result_committed
failure = attempt_started, [evaluation_completed], [result_intent], failure_committed
```

Receipt event exact root keys remain：

```text
schema
schema_version
sequence
event
source_commit
previous_line_sha256
details
event_sha256
event_signature
```

It validates exact built-in types、canonical line+LF bytes、event domain signature、event SHA、previous-line SHA、sequence、
source、event-specific detail key sets、operation/zero/false maps and terminal exclusivity。

Exactly one actual terminal artifact argument is mandatory according to terminal event：

- success：`result_bytes` exact nonempty bytes and `failure_bytes is None`；
- failure：`failure_bytes` exact nonempty bytes and `result_bytes is None`；
- both None、both bytes、wrong branch、subclass or identity-only validation fails as `study_v4_publication:receipt`。

Success binding recomputes actual result bytes length/SHA-256/Git blob/replay signature and requires equality with
`evaluation_completed.result_identity`、`result_intent.result_identity` and
`result_committed.result_identity`。It also verifies canonical result root/schema/domain signature、top-level evaluator
source commit and 24-gate shape；full mechanics replay remains the publisher/evaluator validation step that has actual
manifest/development bytes。

Failure binding calls the exact failure validator on actual bytes and requires terminal
`failure_committed.failure_identity` equal the actual failure bytes identity。Self-consistent receipt detail mutation,
even coherently re-signed, cannot pass without matching actual terminal bytes。

## `validate_failure_bytes` exact binding

The validator requires exact built-in failure/receipt bytes and exact built-in lowercase publisher source label。It
accepts only a terminal failure receipt and uses private non-recursive receipt parsing to avoid validator recursion。

Admission precedence after Python signature binding is publisher source exact type/syntax -> failure/receipt bytes exact
types -> failure canonical/schema/source semantics -> private terminal receipt parse/prefix binding -> actual failure
identity。A bad source therefore wins over simultaneously bad bytes。

Wrong caller source type/subclass/syntax uses `study_v4_publication:source`；all failure/receipt byte type、schema、source
semantic mismatch、prefix or actual-byte binding failures use `study_v4_publication:failure`。

It validates：

- exact failure root key set、schema/version/status/domain signature；
- `status = development_publication_failed` and failure source equals caller publisher source；
- exact ordered `failure_stage`、result/failure target states、operation counts、zero counts and false claims；
- `receipt_event_count` equals the actual receipt prefix length before `failure_committed`；
- `receipt_prefix_sha256` equals actual exact prefix bytes；
- terminal failure event source/stage/target state and actual failure identity equal the supplied failure bytes；
- success receipt、nonterminal receipt、wrong source、trailing event、re-signed prefix mutation or different failure bytes
  fail as `study_v4_publication:failure`。

Private failure-candidate validation before terminal append may validate against the exact current prefix；that private
helper is not a public signature and cannot weaken the public terminal binding。

## Receipt counts, details and operation conservation

The committed Phase-17G exact event detail key sets remain authoritative。Counts are exact non-bool integers and
cumulative at each event；an event cannot report a later operation in advance。

Success terminal conservation：

```text
manifest open/read/decode = 1 / 1 / 1
development open/read/decode = 1 / 1 / 1
evaluator wrapper calls = 1
internal core evaluations = 2
result create/write/fsync/readback/validation = 1 / 1 / 1 / 1 / 1
failure operations = all 0
receipt event count = 4
```

Terminal failure counts reflect only completed operations and one retained failure artifact；unexecuted later operations
are zero。Receipt-incomplete outcome reflects the exact durable prefix and actual retained target bytes, never synthetic
completion counts。

## Failure preservation and exact-once behavior

Before durable `attempt_started`, source/index/output/receipt-create failures create no failure artifact and raise the
earliest fixed code。After durable `attempt_started`, the source/version is permanently spent：

- never delete、truncate、rename、replace or retry receipt/result/failure；
- preserve exact receipt prefix；
- on input/evaluation/result/readback failure, attempt one O_EXCL/no-follow canonical signed failure artifact and append
  `failure_committed`；
- if receipt/failure preservation itself fails and at least one last durable/readback-valid canonical prefix is known,
  return retained receipt-incomplete outcome with only actual verified available bytes；otherwise raise the earliest
  fixed preservation code and do not fabricate an outcome；
- a committed result and committed failure are mutually exclusive；
- a second public call that sees the receipt performs zero fixed input reads and zero evaluator calls；
- false mechanics gates produce a complete result, not an execution failure or automatic retry。

Failure root fields/stage order remain exactly those in committed Phase-17G protocol。Public errors、outcome repr、CLI
output and records contain only fixed codes/status/counts/identities, never path、errno、exception text or input content。

## Error precedence

The committed order is retained and made executable：

```text
study_v4_publication:cli
study_v4_publication:source
study_v4_publication:index
study_v4_publication:output
study_v4_publication:receipt
study_v4_publication:input
study_v4_publication:evaluation
study_v4_publication:result
study_v4_publication:readback
study_v4_publication:failure
```

Rules：

- `main` parse/shape/type errors -> `cli`；
- public publisher source wrong type/subclass/syntax/readiness/mismatch -> `source` before path/receipt/input；
- repository/index/related-scope mismatch -> `index`；pre-existing/unsafe targets -> `output`；
- receipt construction/append/schema/terminal actual-byte mismatch -> `receipt`；
- manifest/development open/read/identity/canonical admission -> `input`；
- pure wrapper exception -> `evaluation`；result semantic/signature rejection before publication -> `result`；
- inode/mode/readback/actual artifact post-write mismatch -> `readback`；
- retained failure creation/validation/terminal binding failure -> `failure`。

Later valid-looking state never masks an earlier failure。Public exception text is exactly one fixed code。

## CLI and inertness

Exact CLI remains：

```text
python -m qq_hermes_bridge.language_mechanics_v4_development_publication \
  --execute --source-commit <40-lowercase-hex>
```

`main(argv)` behavior：

- import has no parser execution、target construction、repository/fixed read or evaluator call；
- non-None `argv` must be an exact built-in `list` or `tuple` whose elements are exact built-in `str`；arbitrary
  `Sequence` subclasses、generators、bytes、string scalar and conversion hooks return 2 through `cli` without iteration
  beyond the exact container；
- `--help` returns 0 and may print only fixed static parser usage/help；stderr is empty and no target/source/path/runtime
  value is rendered；
- default/no args、missing/extra/duplicate/unknown/invalid shape returns 2 without target construction/read/call；
- a command with exact flag/order/cardinality but an uppercase、short、long or non-hex source value has valid CLI shape
  and reaches the public `source` boundary；it is not relabeled `cli`；
- syntactically valid command in pending/malformed publisher lifecycle returns 2 with fixed source code before fixed
  path/input；
- passed outcome writes only `development_publication_passed\n` to stdout、empty stderr and returns 0；
- terminal failed or receipt-incomplete outcome writes only its fixed status plus LF to stdout、empty stderr and returns
  2；
- invalid CLI or caught publication exception writes only one fixed code plus LF to stderr、empty stdout and returns 2；
  no path/source details、receipt bytes or artifact content is printed。

## Public/private seam boundary

Public API has no path、directory、root、output、fault、retry、force、overwrite、callback、reader or writer seam。

Implementation tests may use private helpers with：

- `tmp_path`/temporary directory supplied only to a private transaction function；
- invented canonical manifest/development/result/failure/receipt bytes；
- private exact-type fault plan for short/zero/EINTR write、fsync、readback、inode race and failure preservation；
- invented Git/index repository graph and invented names；
- zero repository fixed paths and zero real fixed artifact reads。

Private seams are absent from `__all__`, cannot be passed through CLI/public publisher and are rejected if exposed via
public keyword arguments。Tests must never aim a private seam at repository `tests/fixtures` or import/run historical
artifact readers。

## Publisher implementation-stage hostile coverage

Focused publisher tests must at minimum prove：

1. exact `__all__` and signatures；frozen/slotted outcome、content-safe repr and forged-state rejection；
2. pending/frozen/mixed/malformed publisher lifecycle and exact false authorization；
3. external publisher label versus embedded evaluator label separation；
4. receipt success/failure/incomplete prefixes、exact root/details/order/hash/signature/counts；
5. actual result/failure bytes required by terminal validators；wrong/mutated/re-signed bytes rejected；
6. failure root actual receipt prefix/source/stage/operation binding；
7. CLI import/default/help/invalid/pending inertness and no public path/fault/retry/callback surface；
8. durable attempt before any input helper；one manifest/development read/decode、one wrapper、two internal cores；
9. O_EXCL/no-follow/0644/regular/single-link/stable-dirfd/fsync/inode-bound readback and target races；
10. every fixed failure stage、terminal exclusivity、receipt-incomplete preservation and second-call zero operations；
11. exact error precedence collisions；
12. aggregate-only output and zero future/private/runtime/model/network/process capability。

All test bytes/files/repositories are invented and temporary。No implementation-stage test reads fixed inputs or creates
repository fixed outputs。

## Privacy, safety, observability and rollback

```text
publisher source/code created in this phase = 0
publisher test created in this phase = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
evaluator source/test modifications = 0 / 0
task context modifications = 0
```

The correction contains aggregate identities、schemas、fixed statuses/codes and capability topology only。It contains no
fixture leaves、chat、QQ identifier、nickname、prompt、URL、secret、private path、search evidence、model output or raw
repository command output。

Rollback：before publisher implementation, this document is the normative API boundary。After implementation commit,
any API/signature/outcome/validator ambiguity or test failure receives a new standalone record/correction；do not silently
change public signature、accept identity-only validation、add a public seam or read fixed data。

## Authorization and next gate

Required non-circular sequence：

```text
1. commit this Phase-17G5C publisher API correction
2. separate independent documentation check of exact API/outcome/validator/source lifecycle
3. separate correction documentation anchor that does not prewrite its own commit/blob
4. only then implement publisher source + focused invented temporary tests + standalone implementation record
5. post-commit independent implementation check
6. publisher implementation documentation anchor
7. constants-only four-value publisher source freeze, authorization still false
8. separate source-freeze record/check
9. committed dual-source fixed-publication preflight
10. only then one receipt-first fixed transaction
```

Before correction check + anchor, G6 code/test implementation is unauthorized。This correction itself does not authorize
source freeze、publisher fixed entry、fixed reads or publication。

## Named checks

This documentation-only phase permits only：

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g5c-v4-development-publisher-api-protocol-correction.md
git diff --check -- exact G5C document path
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named protocol/G5/G5B/G5B1/G5B2 identity and API consistency assertions
```

No pytest、py_compile、import、publisher/source/test execution、context edit、artifact regression or fixed artifact command
is authorized in this phase。

## Result and next phase

This correction closes the name-only API gap and freezes actual-byte terminal evidence binding before implementation。
Named check results are recorded after the file is complete。

Next phase：commit G5C, then create a separate independent publisher-API correction check。Only after that check and a
separate correction anchor may G6 implementation begin。

```text
publisher API correction = pending named checks
publisher implementation = unauthorized
publisher source freeze = unauthorized
fixed development execution = unauthorized
future access = unauthorized
```
