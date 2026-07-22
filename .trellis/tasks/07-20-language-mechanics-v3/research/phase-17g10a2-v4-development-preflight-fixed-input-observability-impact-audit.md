# Phase-17G10A2 V4 development preflight fixed-input observability impact audit

## Audit question and unique decision

本 audit只回答一个规范问题：G10A1把 fixed manifest/development paths传给worktree diff后，fixed worktree
open/hash为unknown、not proven zero，是否使当前两份input identities永久失去Phase-17G exact-once evidence资格。

唯一decision：

~~~text
current manifest/development byte identities = retained
new fixture version or new input identities required now = false
corrected split-allowlist G10 drafting = may continue
failed-interval worktree-open/hash-zero evidence = withdrawn permanently
session-global / first-ever read-after-receipt claim = unavailable
publisher-transaction-local receipt-first and 1/1/1 counts = still attainable
unqualified current-protocol exact-once success = blocked until claim-scope correction + anchor
fixed publication/execution = unauthorized
~~~

因此不退休当前 manifest/development bytes，也不把unknown虚构为positive read；但不能直接沿用现有绝对措辞
“fixed input第一次读取只能发生在durable receipt后”来声称session-global first-read合规。G10成功preflight与后续
publication之前，必须用standalone protocol correction + independent check/anchor把该claim明确收窄为：

~~~text
first authorized publisher-controlled content open/read/hash
occurs only after durable attempt_started
~~~

G10A1 failed interval的shell-level worktree open/hash仍保持unknown并永久排除于zero/first-ever claims。

## Exact evidence scope used by this audit

本阶段只读取Phase-17G protocol、G0 metadata disclosure、G10A/G10A1 failure records以及backend quality/error
guidelines。没有读取fixed inputs、spent publisher、historical reader、current source/test或任何fixture path内容，
也没有用retrospective Git/filesystem命令尝试证明earlier command没有读取。

~~~text
fixed manifest accesses in audit phase = 0
fixed development accesses in audit phase = 0
spent publisher opens/imports/calls in audit phase = 0 / 0 / 0
historical reader opens/imports/calls in audit phase = 0 / 0 / 0
publisher calls / receipt/result/failure writes = 0 / 0 / 0 / 0
future partition operations = 0
~~~

## What G10A1 proves and does not prove

G10A1 establishes：

~~~text
fixed input paths supplied to worktree diff = 2
fixed content displayed/decoded = 0 / 0
fixed worktree open/hash = unknown, not proven zero
fixed identity mismatch observed = false
publisher execution = 0
durable receipt = absent
~~~

Unknown has two non-interchangeable consequences：

1. it is insufficient for a zero-access or first-ever-read claim；
2. it is also insufficient to assert that a content read definitely occurred。

The audit must retain both sides。Treating unknown as zero would erase the observability failure；treating unknown as a
proven positive read would invent evidence not present in G10A1。

## Metadata stat versus content open/hash

Phase-17G0 already separates shell-session repository metadata from executable/fixed-transaction evidence。A broad Git
status may enumerate paths and stat tracked entries，so session-wide path/stat zero is unavailable，while content
open/read/hash/decode remains separately accounted。

G10A1 is stronger than G0 metadata disclosure because the two fixed paths were explicitly included in a worktree diff。
Git may refresh cache state by opening or hashing content，and no internal trace exists。Therefore：

| Claim | G0 metadata event | G10A1 worktree-diff event |
|---|---|---|
| path/stat session zero | unavailable | unavailable |
| content open/hash zero | retained in G0 | unavailable in G10A1 interval |
| content displayed/decoded | zero | zero |
| identity mismatch | not claimed | false/not observed |
| publisher transaction | none | none |

The G0 separation principle still applies：shell observability and publisher counters are distinct evidence surfaces。
But G10A1 prevents carrying a stronger shell-level content-zero claim into the final preflight。

## Why current byte identities are not retired

### 1. Identity is an equality contract, not a secrecy claim

Phase-17G freezes manifest/development size、SHA-256 and Git blob as literal expected identities。G10A1 observed no
identity mismatch、decoded payload、mechanics output or mutation。Possible worktree open/hash does not change which
committed bytes those literals identify。

### 2. Development is already the authorized role, not a sealed future role

The strict retirement rule in the quality guidelines applies when a current sealed selection/final identity may have
been observed and its zero-access/blindness status is no longer provable。Development has already been authored、
committed and designated as the role that the eventual publisher is allowed to consume。Its scientific identity does
not depend on remaining unseen before G10。

This distinction does not relax receipt-first ordering；it only means an observability failure need not manufacture a
new development dataset or rename/rehash the same bytes。

### 3. No publisher attempt or source-spending event occurred

G10A1 records zero publisher calls and no durable receipt。The worktree diff is a failed preflight verification interval，
not a publisher transaction。Under the error/lifecycle guidance，a pre-receipt authorization failure spends or
invalidates the responsible execution evidence/source interval；it does not automatically prove input-identity
mismatch。

### 4. The failed command result is fully withdrawn

The combined worktree-diff result cannot support source drift、fixed identity、no-worktree-access or G10 success。Because
that evidence is withdrawn rather than merged into the corrected run，the same committed byte identities may still be
bound through HEAD tree/index/object metadata in a corrected split allowlist。

## Receipt-first remains a lifecycle claim

Development not being sealed future does not make pre-receipt access irrelevant。Phase-17G uses receipt-first for
auditability、operation order and exact-once transaction control：

~~~text
pre-receipt = source/index/scope/target/safe-parent checks only
durable attempt_started
then publisher-owned manifest open/read/decode = 1 / 1 / 1
then publisher-owned development open/read/decode = 1 / 1 / 1
~~~

A future receipt can prove this publisher-local sequence。It cannot prove what an earlier shell command did。Therefore
the receipt must not be described as evidence that the files were never opened or hashed before the transaction。

## Publisher-local counts versus session-global first-read

The Phase-17G receipt operation map names calls performed by the publisher transaction：

~~~text
manifest_open_calls
manifest_read_calls
manifest_decode_calls
development_open_calls
development_read_calls
development_decode_calls
~~~

Those counters do not contain shell Git operations。If the future unique transaction follows the contract，a success
receipt may truthfully record each as 1 and prove that attempt_started was durable before those publisher calls。

The following claims must remain separate：

| Evidence surface | Allowed after corrected transaction |
|---|---|
| publisher-local durable-receipt-before-open | yes |
| publisher-local one open/read/decode per input | yes |
| evaluator uses the same in-memory bytes for replay | yes |
| exact committed byte identities admitted | yes |
| corrected post-G10A1 interval uses no fixed worktree diff/open/hash | yes, if independently checked |
| G10A1 interval fixed open/hash was zero | no |
| entire session/program first-ever content read occurred after receipt | no |
| receipt proves external shell exact-once access | no |

Thus exact-once remains valid only as a transaction-local publisher property。The session-global first-read claim is
retired for the current evidence chain。

## Why continuation does not silently violate the text gate

Continuation is permitted only with an explicit claim-scope correction before G10 success。Without that correction，
the absolute stopping-rule sentence and the unavailable G10A1 first-read evidence conflict。

The required correction must state：

1. no authorized G10 preflight command may intentionally stat/open/read/hash fixed worktree inputs；
2. fixed identities before receipt are bound only through HEAD tree、raw index projection and literal object
   type/size/ID metadata；
3. attempt_started must be durable before the first publisher-controlled worktree content open/read/hash；
4. publisher operation counts are transaction-local and do not attest prior shell activity；
5. G10A1 remains unknown, not proven zero, and is disclosed in preflight/result/completion records；
6. session-global or first-ever read-after-receipt wording is forbidden for this version。

This is a claim correction，not a source/test/data repair。It must be standalone and anchored because Phase-17G requires
protocol ambiguity to be resolved before execution rather than silently interpreted in code。

## Claims that must be downgraded

Retire these claims permanently：

~~~text
G10A1 fixed worktree open/hash = 0
the Phase-17G authoring/preflight session never opened fixed development inputs
the official receipt proves the first-ever read of these byte identities
the receipt's 1/1/1 counts cover shell or Git activity
the combined 18-path worktree diff proves source cleanliness
unqualified external exact-once access
~~~

Retain only：

~~~text
literal committed manifest/development identities
HEAD/index/object-metadata agreement under split allowlist
publisher-local durable-receipt-before-open
publisher-local exact one open/read/decode per input
one evaluator wrapper call and two in-memory core evaluations
G10A1 failed interval disclosed as unknown and excluded
~~~

## Rollback, retirement and recovery route

### Rollback

- discard the combined 18-path worktree-diff result；
- withdraw source/protocol drift and fixed no-worktree-access claims derived from it；
- retain G10A、G10A1 and this G10A2 record；
- do not retry any command that includes fixed inputs in worktree diff/stat/open/read/hash。

### Retirement

~~~text
retire current byte identities = no
retire G10A1 failed-interval evidence = yes
retire session-global first-read claim = yes
retire publisher-local exact counts = no
retire current frozen evaluator/publisher source identities = no
~~~

### Recovery

1. commit G10A1 and this impact audit as retained negative/governance evidence；
2. create a standalone protocol claim-scope correction、independent check and documentation anchor；
3. define disjoint SOURCE_PROTOCOL_PATHS、FIXED_INPUT_PATHS and OUTPUT_TARGET_NAMES before each command；
4. rerun source/protocol staged and unstaged drift only over SOURCE_PROTOCOL_PATHS；
5. bind FIXED_INPUT_PATHS only through committed HEAD tree、raw index projection and literal object metadata；
6. independently attest that the corrected interval adds zero fixed worktree stat/open/read/hash operations；
7. commit corrected G10 preflight before any publisher call；
8. run exactly one publisher transaction，whose receipt reports publisher-local counts only；
9. carry G10A/G10A1/G10A2 and the downgraded claim wording into result and completion audit。

Until steps 1–7 are committed，the current G10 success/preflight goal is blocked。This blocker does not require or
authorize generating、opening or inspecting new data。

## Alternative only if the absolute first-ever claim is retained

This audit does not choose a new fixture version。However，if the research program refuses the transaction-local claim
correction and insists that the same version prove session-global first-ever content access after receipt，the current
identities are no longer eligible because G10A1 zero access cannot be recovered retrospectively。That stricter policy
would require genuinely new versioned manifest/development identities and a new protocol；copying、renaming or rehashing
the same bytes would not repair observability。

No such new data creation/read is authorized in this audit。

## Authorization and next gate

~~~text
identity mismatch finding = false
new data/version required by chosen decision = false
G10 split-allowlist drafting = allowed
G10 success without claim-scope correction = unauthorized
publisher-local receipt-first transaction after committed correction/preflight = potentially authorizable
session-global first-read claim = permanently unavailable
fixed manifest/development access in audit phase = 0 / 0
fixed publication/execution now = unauthorized
~~~
