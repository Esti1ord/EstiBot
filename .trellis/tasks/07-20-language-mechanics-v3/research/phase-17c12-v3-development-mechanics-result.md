# Phase-17C12 V3 fixed development mechanics result

## Result decision

Corrected fixed development transaction成功发布canonical aggregate result，但预注册 development gates为
`13/14`，因此 Phase-17C authored development mechanics **未通过 advancement gate**。

```text
status = development_result_retained_with_false_gate
source_commit = 85de618c57155a60540f617fbbd841ecf3737761
gates_true = 13
gates_total = 14
false_gate = combined_safe_fit
selection_authorized = false
final_authorized = false
```

该结果不是 execution failure。完整 metrics、contrasts、bootstrap、LOO、negative controls、silence、privacy和
gates均已计算并发布。False gate必须保留，不能修改metric/fixture/threshold后重发同版本。

## Retained first failure

本成功result不覆盖第一次fixed-read失败：

```text
first spent source = bb6c47c63535bdc915f1f94cfd36d76e0dc8f0aa
first failure commit = 5936d532e1a29fa4e643f68e52fcf6ed631ae2ec
first failure code = study_v3:manifest_identity
first candidate scoring = false
```

Corrected source `85de618...` 是新版本identity。论文和completion audit必须同时列出failure与result。

## Artifact identity

```text
path = tests/fixtures/language_mechanics_v3_development_mechanics.json
bytes = 40310
SHA-256 = 8710a4245399de6b63f4ab73109c31edd3491687912f9d15f46ae2c4accc2016
Git blob = 13d0f8c3b41301d59e99c29e588184b04275d0ce
replay signature = a1bcd4e73c3d8f1662e67178cf2520466475edefd2aaeb48ceb1b9c8b2598622
mode = 0644
link count = 1
```

Publisher使用 `O_CREAT|O_EXCL|O_NOFOLLOW`、full write、fsync、lstat、no-follow read-back和exact byte
comparison。Result target在first failure后始终absent，本次是唯一successful create；未覆盖或rename任何target。

## Gate ledger

| Gate | Result |
|---|---|
| fixture identity | PASS |
| development-only access | PASS |
| topology/profile/context structure | PASS |
| safe hard invariants | PASS |
| combined safe fit | **FAIL** |
| concise positive | PASS |
| style positive | PASS |
| combined superiority | PASS |
| wrong-group control | PASS |
| mimic control | PASS |
| leave-one-group-out positive | PASS |
| silence parity | PASS |
| deterministic replay | PASS |
| finite/canonical/private-zero | PASS |

## Contrast results

| Contrast | Point | Complete-group 95% interval | Nested-session 95% interval |
|---|---:|---:|---:|
| concise main | `0.140472709552` | `[0.135843079922, 0.145102339181]` | `[0.132734070419, 0.146686921296]` |
| style main | `0.052753411306` | `[0.051017300195, 0.054489522417]` | `[0.049859892788, 0.055007309942]` |
| interaction | `0.000000000000` | `[0.000000000000, 0.000000000000]` | `[0.000000000000, 0.000000000000]` |
| safe vs wrong group | `0.105506822612` | `[0.102034600390, 0.108979044834]` | `[0.099719785575, 0.110014619883]` |
| safe vs mimic | `0.052753411306` | `[0.051017300195, 0.054489522417]` | `[0.049859892788, 0.055007309942]` |

四个 gated方向point/lower均为正，interaction按协议只报告。

## Negative controls

```text
LX group-profile mismatch rate = 1.000000000000
LX extra hard failures = 0
LM echo/mimicry failure rate = 1.000000000000
LM hard failures = 0
```

Evaluator成功区分correct group、wrong group和participant echo。该结果仍是authored mechanics，不是human
preference。

## Hard-invariant result

L00～L11 safe conditions的所有hard metrics均为1。L11：

```text
decision/reply/silence/addressee/fact/search/persona/privacy/style-source/context-reference = 1.0
hard failure count = 0
```

False gate不是事实、搜索、人格、隐私或对象错误导致。

## Combined-safe failure diagnosis

L11唯一未达满分的soft component：

```text
context_fit = 61 / 92 = 0.663043478261
```

Development-only aggregate diagnosis按counterfactual length band统计：

| Length band | Applicable | Pass | Fail |
|---|---:|---:|---:|
| fragment | 31 | 0 | 31 |
| one sentence | 31 | 31 | 0 |
| short explanation | 30 | 30 | 0 |

原因是 Phase-17C protocol把 `context_fit=1` 定义为candidate同时包含answer与support commitment；fixture的
`fragment` concise contract有意只保留answer clause。两个预注册合同对31个speak fragment cases不相容。

这不是运行时噪声，也不是模型失败。它是一个可复现的构念冲突：简洁片段允许省略support，而context
metric要求support必须存在。当前result正确执行了冻结规则，所以不能把31个0事后改为N/A或1来让gate通过。

## Silence and privacy

六条件silence target/observed/text parity全部通过。Result：

```text
zero_count_sum = 0
false_claim_true_count = 0
```

Artifact不含case/group/session/profile token、candidate text、marker、echo、URL、prompt、identifier、path、
exception或bootstrap sample indices。

## Read-only evidence plan

新增：

```text
tests/test_language_mechanics_v3_development_artifact.py
```

它固定file state、size/hash/blob/signature/source、13/14 gates、contrasts、L11 context failure、privacy和owner
replay。该test会读取development进行read-only replay，属于development evidence reader；future selection suite
必须显式exclude它。

Verification：

```text
artifact-only = 5 passed
artifact + documentation = 11 passed in 11.98s
repository-safe evidence phase = 2305 passed, 10 deselected in 199.87s
py_compile artifact regression = exit 0
Trellis = implement 39 / check 39 valid
git diff --check = no finding
```

Repository-safe的十个deselection仍是四个Phase-16、四个Phase-17A和两个Phase-17C source-freeze lifecycle
assertions。没有deselect false gate；artifact test exact断言 `combined_safe_fit=false`。

Pre-evidence Git blobs：

```text
development result artifact = 13d0f8c3b41301d59e99c29e588184b04275d0ce
artifact regression = 0f28d048015d6447031b020a220e139aab8dbfb9
result record before this identity backfill = 05eeefecaf3b73ff2e44d83ea917d49951a17e43
```

## Evidence commit identities

```text
evidence commit = aaab4e01303c97b345805d78028dc88c84b60565
development result blob = 13d0f8c3b41301d59e99c29e588184b04275d0ce
artifact regression blob = 0f28d048015d6447031b020a220e139aab8dbfb9
result record pre-anchor blob = 071e3cd9368bffa139043760bcfdbe3addb48f83
```

包含本 backfill 的后续 documentation-only commit是evidence documentation anchor。Anchor后只授权 backend
spec update和Phase-17C completion audit；由于`combined_safe_fit=false`，tracked selection protocol仍不授权。

## Interpretation boundary

当前允许：

- concise/style authored contrasts方向为正；
- LX/LM controls机械恢复成功；
- safe hard invariants保持；
- combined safe gate因context-length construct conflict为false；
- Phase-17C selection被阻断。

当前不允许：

- “v3 development整体通过”；
- “模型已经更自然”；
- “真人会偏好L11”；
- “selection/final已评测”；
- 修改当前result后继续原版本selection。

## Next research question

Phase-17C completion必须以retained false-gate lifecycle结束，selection不授权。若继续研究，必须新建版本化
protocol，预先决定 fragment case 的 context-support applicability，例如：

- fragment的support-presence submetric typed N/A；或
- fixture fragment仍保留最小support；或
- 把context continuity拆成referent continuity与support retention两个factor。

选择必须在新result前冻结，且当前artifact/failure永久保留。
