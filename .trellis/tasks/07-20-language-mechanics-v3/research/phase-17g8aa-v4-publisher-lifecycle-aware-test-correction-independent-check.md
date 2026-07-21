# Phase-17G8AA V4 publisher lifecycle-aware test correction independent check

## Check goal, baseline and exact scope

本 documentation-only check 严格参照 Phase-17G4AA evaluator lifecycle-aware correction check，独立审查
committed Phase-17G9A failure 与 Phase-17G8A publisher focused-test correction。目标是确认首次 publisher
source-freeze 尝试的根因、完整 rollback、显式 lifecycle state、test-only lineage 与未来新 freeze 绑定均可实现、
非循环且不触碰固定路径。

Baseline：

```text
correction evidence commit = e2339b9bac689349b042d2d73b48f7812f5d3e4b
Phase-17G8A correction Git blob = 370041e46c9bf43695dccdadd3075ec7e83f0f6b
Phase-17G9A failure Git blob = f018a0129aa58e7e3a7e3cc2d8e0e0d92a45b26f

accepted publisher implementation commit = fea0535c9a4c0e54cc9c1586ff449df4e5f3831b
accepted publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
accepted focused-test Git blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
accepted independent-check commit = 4ef96e37e9ecc8da8b57d02d50459068ccb59997
superseded old Phase-17G8 anchor commit = e7413244627bbf95660d136d27917f0817570cf6

failed uncommitted freeze source Git blob = 144a9387ea18c3a2a7be05a4cf9957f114baec1b
FIXED_DEVELOPMENT_AUTHORIZED = false
```

Scope 只含 G8、G9A、G8A、G4AA 文档，publisher source/test 的 Git object/blob/diff metadata，以及
rollback/fence/placeholder assertions。没有修改 source/test/context/spec，没有运行 pytest、py_compile 或 import，
没有调用 publisher、fixture publisher、artifact regression，也没有读取 fixed manifest/development 或 future artifact。

## Root-cause classification audit

G9A 的分类正确：exact four replacements 会把 `_publisher_ready()` 从 pending 变为 frozen-ready。旧 focused CLI
case 对 valid lowercase source 的 `study_v4_publication:source` 预期并未显式安装 pending state，而是依赖 module
base 恰好为四个零。正确 freeze 后，该 case 会越过 readiness 并可能构造真实 fixed `Path`。

因此问题属于 focused-test lifecycle protocol，而不是 publisher source behavior、API、14/7 governance maps、
evaluator replay、event/receipt/failure schema、operation accounting、filesystem conservation、privacy 或 future-zero
capability。让 frozen publisher 继续返回 pending source code 会破坏 freeze 语义；把 fixed-path 行为当作 focused
evidence 又会违反 invented-only boundary。test-only lifecycle correction 是最小且正确的变量。

## Rollback and committed source/test identity proof

Evidence commit `e2339b9...` 只新增 G9A/G8A 两份文档。其 parent、commit tree 与当前 worktree 的 executable
identity 均为：

```text
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
focused-test Git blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
source four identities = exact "0" * 40 placeholders
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
source/test diff in correction commit = empty
current source/test diff from correction commit = empty
```

从 accepted source 只做旧 G8 exact four replacements 可重建
`144a9387ea18c3a2a7be05a4cf9957f114baec1b`。Git history 的 `--find-object` 检查为空，证明该 attempted blob 未进入
任何 commit。它只作为 retained negative identity，不得成为新 freeze base、owner blob 或 rollback target。

## Explicit five-field lifecycle-state audit

G8A 冻结四个 lifecycle classes；每个 class 都必须显式安装五个 state fields：四个 publisher implementation
identities 加 exact built-in `FIXED_DEVELOPMENT_AUTHORIZED=False`。测试不得读取 import-time base state。

```text
pending = four explicit zeros + False
mixed = at least one explicit nonzero lowercase-40 and at least one zero + False
malformed = four explicit assignments with at least one wrong type/uppercase/non-hex/wrong length + False
frozen = four explicit distinct nonzero built-in lowercase-40 invented values + False
```

Pending/mixed/malformed direct public-entry evidence必须在 Path/evaluator 前返回
`study_v4_publication:source`。Valid-source CLI pending case还必须在自身 monkeypatch context 内安装完整 pending
五字段，并把任何真实 fixed `Path` construction 或 evaluator call 设为即时 test failure，证明 source readiness
边界而不是偶然的 fixed-path error。

Frozen evidence必须限定为：

- `_publish_in_directory(tmp_path, ...)` 与既有 private invented fault seams；或
- 在调用 `main` 前 monkeypatch `publish_fixed_development` 的 CLI dispatch/status test；或
- 不能解析 repository fixed fixture path 的等价 private invented seam。

实际 frozen `publish_fixed_development` 不得在 focused test 中调用。不得把 fixed path 的 construct/stat/open/read/
hash/decode/evaluate/write 或其失败结果当作 lifecycle evidence。

## Test-only lineage and non-circular freeze audit

G8A 的 evidence sequence 与 G4AA 同构且无 self-reference：

1. G9A/G8A 与本 check 先形成 documentation evidence；
2. separate G8B correction anchor 提交，且不得在自身 bytes 中预写自身 commit/blob；
3. test-only implementation 只修改 focused test，source 保持 `e6e28b...`；
4. implementation commit 形成后，new test blob 与 commit identity 才能由外部取得；
5. post-commit independent check 与 separate corrected implementation anchor 随后形成；
6. 更晚的 source-only freeze 才写入已存在的 implementation/test/anchor lineage。

Future freeze 四值必须绑定：

```text
PUBLISHER_IMPLEMENTATION_COMMIT = new test-only implementation commit
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB = new lifecycle-aware focused-test blob
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = new corrected implementation anchor commit
```

G8A 没有猜测任何 future commit/blob，也没有把自身 commit/blob 写入 correction。旧 G8 anchor
`e741324...` 仍是历史实现证据，但其“test unchanged / old tuple” freeze authorization 已被 G9A 明确 supersede，
不得作为 corrected freeze 的第四值或继续授权旧 test blob。

## Source-behavior and protocol-boundary audit

Correction 只授权未来 test-only delta，明确要求：

```text
publisher source behavior changes = 0
publisher source blob during test-only implementation = e6e28b...
public API/governance identities = unchanged
event/receipt/failure schemas and order = unchanged
operation counts and error precedence = unchanged
filesystem/inode/retained-artifact boundaries = unchanged
privacy/future-zero capability = unchanged
```

Focused-test edit 在本 check 和 separate correction anchor 提交前明确 unauthorized。Correction 不允许 readiness
bypass、authorization true、source edit、old attempted blob reuse，或用 fixed path error 迎合旧 assertion。

## Privacy, safety, observability and rollback boundaries

```text
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
fixture publisher/artifact regression imports or calls = 0 / 0
pytest/py_compile/import/publisher calls = 0 / 0 / 0 / 0
source behavior changes authorized before final freeze = 0
```

记录只含 aggregate Git identities、lifecycle topology 与授权边界，不含 fixture leaves、聊天、私有标识、提示词、
URL、secret、private path、search evidence 或 model output。

Rollback before test-only implementation 是 exact accepted source/test pair
`e6e28b... / 69bd3e...`。After future corrected test-only implementation，rollback 必须返回其 committed
unchanged-source/new-test pair。不得恢复 attempted blob `144a938...` 或旧 G8 tuple。

## Material findings and clarification decision

独立检查未发现需要修改 G8A 的规范性歧义。G8A 已同时明确：

1. 四种 lifecycle class 的五字段显式安装；
2. valid-source pending CLI 的 fixed-Path/evaluator 零触碰；
3. frozen evidence 只走 tmp/private seam 或 monkeypatched public call；
4. old G8 authorization 被 supersede；
5. anchor 前 test edit 与任何 source behavior change 均 unauthorized。

因此本 check 不修改 G8A/G9A、source/test/context/spec，也没有产生 checker-failure record。

## Named checks and results

本 phase 只运行 documentation/Git checks：

```text
correction commit changed paths = exact G8A + G9A docs, pass
G8A/G9A Git blobs = 370041... / f018a0..., pass
accepted -> independent check -> old G8 -> correction ancestry = pass
correction parent/commit/current source blob = e6e28b... / e6e28b... / e6e28b..., pass
correction parent/commit/current test blob = 69bd3e... / 69bd3e... / 69bd3e..., pass
source four placeholders + exact False = pass
old G8 four-replacement reconstruction = 144a938..., pass
attempted blob present in commit history = false, pass
explicit five-field lifecycle and fixed-Path-zero assertions = pass
test-only/new-freeze non-circular lineage assertions = pass
G8A/G9A whitespace check = pass
G8A/G9A Markdown fence counts = 32 / 16, both even
pytest/py_compile/import/publisher/fixed/artifact regression = not run
```

## Authorization decision and next gate

```text
G9A root-cause classification = accepted
rollback source/test identity = accepted
lifecycle-aware focused-test correction = passed without clarification
old G8 test-unchanged freeze authorization = superseded
non-circular test-only/new-freeze lineage = accepted
blocker = none
```

下一步只允许 separate Phase-17G8B correction documentation anchor。G8B commit 前不得编辑 focused test；G8B
只恢复 test-only implementation authorization，不授权 source change、source freeze、publisher/fixed execution 或
fixed reads。Test-only implementation 之后仍须 standalone record、post-commit independent check 与 new corrected
implementation anchor，之后才可开始新的 source-only four-value freeze。

```text
next authorized phase = Phase-17G8B correction anchor only
test-only implementation before G8B = unauthorized
publisher source freeze = unauthorized
fixed development execution = unauthorized
independent-check commit/blob = pending
```
