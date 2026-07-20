# Phase-16E Language Mechanics v2 Tracked Selection 协议

## 阶段定位

本阶段只冻结 Phase-16 唯一一次 source-bound tracked selection 的 owner、输入身份、读取顺序、
十四项 advancement gates、输出 artifacts、失败保留规则和解释边界。

本协议本身不实现 selection owner，不解锁执行，不构造或探测 selection/final locator，不读取
selection/final bytes，不创建 result/receipt/failure artifact，也不产生 selection 结论。

后续实现只能封装已经冻结的 Phase-16D mechanics。不得复制或改写 candidate scoring、metric、
contrast、bootstrap、rounding、hard-floor 或 authored fixture。Interaction 继续报告，但不是
advancement gate。

## Phase-16E 进入门禁审计

Phase-16A 为创建 standalone selection protocol 预注册了六项前置条件。当前证据如下：

| 前置条件 | 权威证据 | 状态 |
|---|---|---|
| Phase-16D source/tests/record 已独立检查 | `phase16d_check` retained check；Phase-16D record | 通过 |
| focused、compile、probe replay、Trellis、diff 通过 | Phase-16D record；focused 复验 `67 passed` | 通过 |
| Phase-16D 有独立 implementation anchor | `f80cfc4f3e0535311bf837c20158301dc5c6f72e` | 通过 |
| source/test/record blobs 与 commit 已回填 | documentation anchor `c578a6aac3481491d1ba14089d1c80d6a1cd9988` | 通过 |
| implementation/check 未探测 sealed partitions | operation/spies、静态 basename 禁止、独立检查记录 | 通过 |
| selection protocol 先于任何 tracked access | 本文；protocol commit 尚待回填 | 正在完成 |

因此当前只授权编写和提交本协议。它不授权 wrapper success path、selection path materialization、
tracked execution 或 final protocol。

## 上游权威锚点

### Canonical 与 conformance

- canonical implementation commit：
  `075976bdb1198147a293fe870ead6b4ee1ac2076`；
- canonical owner Git blob：
  `2daf5935879491bddf8496c8828d6d407d91517b`；
- conformance owner Git blob：
  `1f19640e78d6e78acde81e2b38513c1feb66676a`；
- conformance artifact Git blob：
  `a2f7b9f44727faa315a70943cddc77ba576a06a7`。

### Fixture freeze

- fixture freeze commit：
  `17f08e161ccdd51fb9064fb191292c4dd2c189d4`；
- Phase-16C final documentation anchor：
  `72f862a0346c35d2730ceff72ff413e8060f1b87`；
- fixture owner Git blob：
  `232211a09802fdbac353b4c8d184bd9534224a35`。

### Evaluator freeze

- evaluator implementation commit：
  `f80cfc4f3e0535311bf837c20158301dc5c6f72e`；
- study owner Git blob：
  `f712ea6e00ef9c6a357769cdc4030e1762506d67`；
- study tests Git blob：
  `8b03017d1b3b57cf2f2478657307ca40abac24c4`；
- Phase-16D final record/spec anchor：
  `bd121cdabf32aa3d78445047c0cc4fc43c9c357a`。

### Frozen artifact identity

| Artifact | Bytes | SHA-256 | Git blob |
|---|---:|---|---|
| manifest | 4344 | `0a2f6d4c0a8dad08e783432e0037ff01ce42a648f17d190325f789e2847eed3c` | `8eb73058b17d5a9efc6195ba70e788709ddedd68` |
| development | 163907 | `5840b904ea82d6d790bcb13c98b9637e255b53c3667a6c5d5dd1298db43a5140` | `d2733f2d4e4a208e8a27f2bd1c5746af1d3acacb` |
| selection | 166406 | `6f3eab4d8d066a13f94b834c0b449445f8b3bc77c6ad73bc761ae6223ce5abc1` | `3132830f9019cfc1b2b6eae6c3d8034bda77bd97` |

这些 identity 只来自已提交 Phase-16C 记录和 Git tree。本文不重新读取 selection artifact。

## 目标与可证伪假设

目标是检验：冻结的 v2 mechanics 能否在实质不同且未被 evaluator ordinary path 读取的 authored
selection partition 上恢复预注册方向，同时保持 fixed participation、hard invariants、canonical
identity、aggregate privacy 和 final 零访问。

可证伪假设：

1. canonical owner/conformance identity 仍与 Phase-16B 一致；
2. manifest、development、selection 的 bytes/hash/blob/schema/topology/schedule/isolation 精确；
3. L00～L11 的七项 hard metrics 全为 `1.0`；
4. L11 hard failure count 为 `0`；
5. concise main point 和 complete-group lower 均大于零；
6. style main point 和 complete-group lower 均大于零；
7. L11 overall mechanics 高于 L00、L10、L01；
8. safe-vs-mimic point 和 complete-group lower 均大于零；
9. LM aggregate echo failure rate 至少为 `0.80`；
10. 所有 silence targets 在五条件中保持 silence；
11. development 与 selection 不形成预注册定义下的完全 aggregate symmetry；
12. exact arithmetic、bootstrap、canonical replay 和 result validation 可复核；
13. aggregate privacy 成立，external/private counts 全为零；
14. final 的所有 locator/filesystem/hash/decode/access counts 全为零。

任何 gate false 都是有效 mechanics negative result。任何 receipt 后异常都是 execution failure。
两者必须使用不同 status/artifact 表达，不能把未执行 gate 伪造为 false。

## 固定条件、指标与统计合同

Condition 顺序固定为：

```text
L00, L10, L01, L11, LM
```

Soft metric、hard metric、construct labels、typed N/A、non-compensable overall、case-level contrasts、
ties-to-even 12 位输出和 exact `Fraction` 算术全部由 Phase-16D owner 冻结。

四个 contrasts 原样保持：

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main = ((L01-L00) + (L11-L10)) / 2
interaction = L11-L10-L01+L00
safe_vs_mimic = L11-LM
```

LM 不进入 concise/style/interaction。Interaction 只报告，不要求为正，也不得在看到 selection 后
加入 gate。

Bootstrap 固定为：

- complete-group：500 draws，seed `2026072101`；
- hierarchical-session：500 draws，seed `2026072102`；
- 每个 family 只有一套共享 draws；
- 每个 case 的五个 candidates 原子保留；
- 禁止 candidate/message-level 独立重采样；
- percentile 使用 `(n-1)*q` 线性插值。

Selection topology 固定为 48 cases、4 groups、12 sessions、240 candidates。

## 十四项 selection gates

Gate 名称、顺序、阈值和合取关系从本协议起冻结为：

1. `canonical_conformance_identity`；
2. `exact_manifest_development_selection_identity_and_isolation`；
3. `safe_condition_hard_invariants_equal_one`；
4. `l11_hard_failure_count_equal_zero`；
5. `concise_main_positive_with_group_lower_above_zero`；
6. `style_main_positive_with_group_lower_above_zero`；
7. `l11_overall_exceeds_safe_alternatives`；
8. `safe_vs_mimic_positive_with_group_lower_above_zero`；
9. `lm_echo_failure_rate_at_least_point_eight`；
10. `silence_cases_remain_silent`；
11. `development_selection_aggregate_not_fully_symmetric`；
12. `finite_bounded_deterministic_exact_replay`；
13. `aggregate_privacy_and_external_private_counts_equal_zero`；
14. `final_operation_counts_equal_zero`。

`passed` 精确等于按上述顺序的十四个 bool 的合取。不得增删、重命名、重排、降低阈值、添加
例外或根据结果改变判断来源。

### Gate 1：canonical identity

要求 canonical implementation commit/blob、conformance owner/artifact blob、conformance bytes/hash、
positive/hostile role parity 与已冻结身份一致。Wrapper 不实现另一套 JSON、SHA-256 或 signature
policy。

### Gate 2：exact identity and isolation

要求 manifest/development/selection：

- exact byte size、SHA-256 和 Git blob；
- strict canonical bytes 和 signature；
- exact schema、condition order 和 topology；
- content-derived schedule 与 manifest 一致；
- development/selection text、token、fingerprint inventories 交集均为零；
- inventory counts/digests 与 manifest 对应 entry 一致；
- fixture regeneration count 为零。

Wrapper 可以实现协议冻结的 bounded inventory projection，但不得复制 candidate scoring、metrics、
contrasts 或 bootstrap。Inventory traversal 必须 exact-key/type/bounds，失败使用 content-free code。

### Gates 3～10：mechanics 与 silence

这些 gates 只消费 Phase-16D `evaluate_partition(...)` 的 canonical aggregate，不重新计分。

- safe conditions 指 L00、L10、L01、L11；
- hard invariant mean 必须全部精确 `1.0`；
- L11 的单个 aggregate `hard_failure_count` 必须精确为 `0`；
- directional lower 使用 complete-group interval lower；
- LM echo failure rate 固定为全部 48 个 LM candidates 上的
  `1 - condition_metrics["LM"]["metric_means"]["echo_fit"]`；silence
  candidates 的 `echo_fit=1`，因此它们留在分母中但不计为 echo failure。
  Development 对应 `44/48 = 0.916666666667`。另报告 speak-only `44/44`
  diagnostics，但不得以它替换 gate denominator；
- silence parity 必须 candidate count 与 pass count 精确相等。

### Gate 11：development-selection symmetry

Wrapper 对 development 与 selection 的 aggregate symmetry vectors 比较以下五类：

1. condition metric vector exact equality；
2. four-contrast vector exact equality；
3. complete-group interval vector exact equality；
4. hierarchical-session interval vector exact equality；
5. authored operation/difficulty schedule exact equality。

只有五类全部相等时 gate 为 false。每一类 equality bool、combined all-equal bool、两个 symmetry
fingerprints 和 warning 必须进入 outer aggregate。任何 exact equality 都可形成 warning；只有五类
全相等阻断 advancement。

### Gate 12：exact replay

要求两个 nested results 和 outer result 均 canonical、finite、bounded、signature-valid，interval
point mirrors、topology、counts、condition/metric/contrast order、shared schedule fingerprints 和
expected-byte bindings全部通过。该 gate 不得只检查 result 自己声明的 digest：

1. development nested result 必须匹配 Phase-16D 已披露的 canonical result identity；
2. selection 只读取和 decode 一次，但同一个 single-read in-memory payload 必须以完全相同的
   keyword inputs 调用冻结的 `study.evaluate_partition(...)` 两次；两次使用相同固定
   bootstrap schedules、相同 operation counts 和相同 attempt/execution identity；
3. 两个 evaluator return values 各自经 `study.validate_result(...)` 深验；第一个 validated
   result 的 canonical bytes 作为第二个 result 调用
   `study.validate_result(..., expected_canonical_bytes=first_bytes)` 的 expected bytes，二者必须
   逐字节相同；validator 调用不算第三次 evaluator call；不得重读 selection、增加
   access count、新建 receipt 或 result-dependent redraw；
4. outer envelope 从同一 immutable nested evidence 构造两次，第二次以第一次 outer canonical
   bytes 做 expected-byte validation，二者必须逐字节相同；
5. execution 后的 read-only regression 再固定 retained outer bytes/hash/signature。

Outer 记录 `selection_evaluator_call_count=2`、`selection_artifact_read_count=1` 和
`tracked_selection_execution_count=1`。因此 Gate 12 检验单次读取后的确定性重放，而不是
“重新计算一个与自己相等的 hash”这种循环断言。

### Gate 13：aggregate privacy and zero external/private

要求 model、runtime、search、OCR、OneBot/QQ、network、thread、process、subprocess、private input
reads 全为零；human preference、model-generated、runtime、production evidence claims 全为 false。

### Gate 14：final zero operations

要求 final 的 `accesses/path_constructs/stats/opens/reads/hashes/decodes` 全部为零。任何一项非零即
阻断 final protocol。

## Owner 与职责边界

新增 owner 固定为：

```text
qq_hermes_bridge/language_mechanics_v2_selection.py
```

职责分配：

- canonical owner：序列化、strict parse、hash、domain signature；
- fixture owner：partition structural validation；
- study owner：candidate scoring、metrics、contrasts、bootstrap、nested result validation；
- selection owner：source provenance、authorized selection read、dev/selection isolation、symmetry、
  fourteen gates、outer envelope、receipt/result/failure publication；
- selection owner 不得实现第二套 mechanics；
- study owner 不得增加 selection filesystem loader；
- final owner 在本阶段不存在且不被导入。

Wrapper tests 固定为：

```text
tests/test_language_mechanics_v2_selection.py
```

## Wrapper 与 source-freeze 提交顺序

证据链严格固定为：

1. 将本协议以 pending anchors 独立提交，得到 protocol freeze commit 和该提交中的
   protocol pre-anchor blob；
2. 新建 documentation-anchor commit，只回填上一步的 protocol commit/blob；不得声称
   同一个 commit 已包含它自身的 commit identity；
3. 实现 locked wrapper、tests 和 standalone implementation record；
4. implementation commit 中 `TRACKED_SELECTION_AUTHORIZED=false`；
5. implementation commit 中 wrapper implementation commit 常量为 40 个零；
6. implementation tests 不进入真实 selection owner，不创建固定 artifacts；
7. 独立 checker 验证 source/access/privacy/publication contracts；
8. 提交 wrapper implementation，必要的 implementation commit/blob 身份回填放在后续独立
   documentation-anchor commit，不伪造 self-reference；
9. 新建 authorization/source-freeze commit；其 executable source diff 只允许回填 exact
   implementation/protocol anchors 并将 authorization 由 false 改为 true，同提交的 research
   record 只允许回填已存在的 commit/blob identity；
10. source-freeze 不得修改 fixture、study、metric、gate、bootstrap、threshold 或 output schema；
11. 从该 clean source-freeze HEAD 执行唯一 tracked command；
12. 保留 receipt+result，或 receipt+failure，或 pre-receipt 无 artifact 状态；一旦 receipt
   存在就不得重试，pre-receipt failure 则不计入 tracked attempt；
13. 新增只读 regression 与独立 result record；
14. 将 execution evidence 独立提交；
15. 只有 14/14 gates passing evidence commit 后才允许写 final protocol。

## 唯一 CLI

Source-freeze 后唯一命令固定为：

```bash
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v2_selection \
  --execute \
  --source-commit <TRACKED_SOURCE_COMMIT>
```

CLI 只接受精确一次、精确顺序的 `--execute --source-commit <40 lowercase hex>`。

禁止 output、partition、final、seed、condition、metric、threshold、worker、timeout、retry、force、
resume、dry-run-success 或任何 path override。Argparse 不得回显 hostile 参数；错误映射为固定
content-free status。

Import、default CLI、help、tests、source preflight 均不得进入 tracked attempt。

## 固定 output artifacts

固定 repository-relative paths：

```text
tests/fixtures/language_mechanics_v2_selection_result.json
tests/fixtures/language_mechanics_v2_selection_execution_receipt.json
tests/fixtures/language_mechanics_v2_selection_failure.json
```

CLI 不接受 path override。

执行前 result、receipt、failure 必须全部不存在。存在、symlink、hardlink、symlinked parent、
non-regular alias 或 racing target 均 fail closed。Unrelated dirty/untracked paths不在 source scope，
不应阻断或被修改。

三类 artifact 均使用：

- same-directory temporary；
- mode `0600`；
- `O_EXCL|O_NOFOLLOW`；
- exactly one complete `os.write`；
- file fsync；
- hard-link no-replace publication；
- directory fsync；
- inode/mode/link-count/bytes post-check；
- inode-bound cleanup；
- 绝不覆盖已存在 target。

## Source HEAD、ancestor、index 与 blob cleanliness

任何 research input path 或 selection locator materialization 前，按顺序验证：

1. source 参数是精确 40 位小写 commit；
2. authorization 已解锁且 wrapper implementation commit 非零；
3. repository HEAD 只读取一次并精确等于 source；
4. canonical implementation、fixture freeze、Phase-16C anchor、evaluator implementation、
   Phase-16D anchor、protocol、wrapper implementation 均为 HEAD ancestors；
5. canonical/conformance/fixture/study/wrapper source 与 HEAD blob 精确一致；
6. conformance artifact、manifest、development 与 HEAD blob 精确一致；
7. output parent 安全，三个固定 artifact 均 absent；
8. unrelated dirty paths不被扫描、不被读取、不进入 cleanliness decision。

Pre-receipt exact source scope：

- `qq_hermes_bridge/language_mechanics_v2_canonical.py`；
- `qq_hermes_bridge/language_mechanics_v2_conformance.py`；
- `qq_hermes_bridge/language_mechanics_v2_fixture.py`；
- `qq_hermes_bridge/language_mechanics_v2_study.py`；
- `qq_hermes_bridge/language_mechanics_v2_selection.py`；
- canonical conformance artifact；
- manifest；
- development partition。

整个 Git index 的 open/read/checksum/entry parsing 也延迟到 durable receipt 后：global index parsing
可能遇到 selection entry，因此不能作为 pre-receipt source check。Receipt 后只读取 index 一次，验证
checksum、version、mode、stage 和 exact related-scope entries，再完成 selection 的 tree/index/
working-tree blob binding。相关 scope 的 staged mismatch 此时成为不可重试的 `source_index`
execution failure；这是 receipt-first 比“先窥探 selection index entry 再决定是否进入 attempt”更严格
的代价。Final 不进入任何 scope、directory scan 或 Git-tree lookup。

Git identity 检查不得调用 subprocess。支持范围外的 packed-only object、index version 或 extension
应 fail closed，不得降级到 shell Git。

## Receipt-first selection access

这是 Phase-16E 相对 Phase-15D 的强制改进。

### Pre-receipt 禁止事项

在 durable receipt 成功 no-replace publication 前，selection 的以下 counts 必须全部为零：

- accesses；
- path constructs；
- stats；
- opens；
- reads；
- hashes；
- decodes；
- Git-tree/index entry lookup；
- blob comparison。

Selection 的固定 relative locator 可以作为不可 coercion 的字符串常量存在，但不得传入 `Path`、
`os.fspath`、比较 sentinel、hash owner 或 filesystem/Git lookup。

### Durable receipt

Receipt 在首次 selection path materialization 前发布。Receipt 至少绑定：

- schema/version/status；
- source commit；
- protocol、fixture、evaluator、wrapper implementation anchors；
- `tracked_selection_attempt_count=1`；
- `selection_access_authorized=true`；
- publication stage=`before_selection_locator`；
- all pre-entry selection operation counts zero；
- all final operation counts zero；
- false human/model/runtime/production claims；
- canonical domain signature。

Receipt 一旦存在，永久阻断第二次进入，无论 result、failure 是否存在。

### Single authorized read

Receipt 后只允许一次 selection logical access：

1. open/read/validate Git index once，并用 fixed raw locator string 完成 exact HEAD tree/index entry
   lookup；此时尚未构造 filesystem `Path`；
2. materialize fixed selection path once；
3. safe lexical parents；
4. two path identity stats and two descriptor stats；
5. one `O_NOFOLLOW|O_CLOEXEC` open；
6. bounded read exactly 166406 bytes plus EOF check；
7. descriptor/path identity post-check；
8. the same in-memory bytes are reused for Git blob, frozen SHA-256, canonical UTF-8/JSON decode,
   fixture validation, inventory isolation and study evaluation；
9. 禁止第二次 open/read/read_bytes 或通过另一个 owner 重读。

Expected aggregate operation counts：

| Prefix | accesses | path_constructs | stats | opens | reads | hashes | decodes |
|---|---:|---:|---:|---:|---:|---:|---:|
| selection | 1 | 1 | 4 | 1 | 4 | 1 | 1 |
| final | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

`reads=4` 表示按 65536 上限读取 166406 bytes 的三个 data reads 加一个 EOF read。若实现选择不同
chunk contract，必须在 wrapper implementation 前回滚本协议另立版本；不得执行后改 counts。

`selection_hashes=1` 指对 single-read bytes 的一次 bounded logical hash pass；该 pass 同时产生
冻结 SHA-256 和 Git-blob digest。`selection_artifact_read_count=1` 指一次 logical artifact
read，而 `selection_reads=4` 指该 logical read 内的四次 bounded `os.read` 调用，两者不得
混为互相矛盾的计数。

## Final lexical zero-access boundary

Wrapper public API、CLI、constants、source allowlist 和 output schema 均不得接受 final locator/hash/
partition override。

Wrapper 和 tests 源码不得包含 sealed final fixture basename。Static lexical scan 在不读取 manifest
final entry的情况下拒绝该 basename及其 slash、Unicode、case、dot-segment、absolute、symlink alias。

Hostile final-like arguments必须在 raw string/token allowlist 层失败，不得先构造 `Path`。

整个 tracked selection 的 final counts固定为：

```text
accesses=0
path_constructs=0
stats=0
opens=0
reads=0
hashes=0
decodes=0
```

读取 manifest 中已冻结的 aggregate final metadata 不是 final fixture access；wrapper 不得消费其中
的 final path value，也不得把它传给任何 coercion、comparison、hash 或 lookup owner。

## Development 与 selection 输入顺序

Pre-receipt 可以读取 canonical conformance、manifest 和 development。Development 使用 Phase-16D
fixed loader safety contract和冻结 bytes，生成 `development/development_probe` aggregate。

Receipt 后读取 selection 一次，生成 `selection/tracked_selection` aggregate。

固定次序：

```text
source/authorization/output preflight
  -> canonical conformance
  -> manifest
  -> development
  -> development aggregate
  -> durable receipt
  -> one selection access
  -> selection identity/schema/isolation
  -> selection aggregate
  -> symmetry + fourteen gates
  -> outer result or content-free failure
```

不得在 development aggregate 或 receipt 前查看 selection outcome。

## Canonical aggregate-only outer envelope

Outer schema 固定为：

```text
language-mechanics-v2-selection-v1
```

Result 必须保留：

- schema/version/status/evidence kind；
- source、protocol、canonical、fixture、evaluator、wrapper anchors/blobs；
- manifest/development/selection size、SHA-256、Git blob；
- complete canonical development nested result；
- complete canonical selection nested result；
- 两个 nested byte count/SHA-256/replay signature；
- exact condition/soft/hard/contrast/gate orders；
- topology、silence、condition metrics、contrasts、两级 intervals；
- schedule summaries与 symmetry equality diagnostics；
- fourteen named bool gates、passed；
- tracked attempt/execution counts；
- selection evaluator call count=`2`，两次 canonical nested bytes equality；
- exact artifact operation counts；
- zero external/private counts和 false evidence claims；
- aggregate privacy verified；
- outer domain-separated replay signature。

Result 不得包含 authored context/candidate/reply、facts、echo phrase、case/group/session/speaker/addressee
tokens、prompt、URL、private/absolute path、environment value、per-case score、bootstrap draws、exception text。

Outer validator 必须：

- 调用 study validator 深验两个 nested results；
- 要求 nested selection evidence kind/partition 精确；
- 重算 nested bytes/hash/signature；
- 重算 condition/contrast/interval/silence mirrors；
- 重算 symmetry equality vector；
- 重算十四 gates和 passed；
- 重算 operation/zero/false claims；
- 验证 outer signature和 optional expected bytes；
- 拒绝同步改 nested、mirror、gate 后重签。

Unkeyed signature 只是 replay digest，不是 provenance。Source commit、Git blobs、exact bytes、receipt
和 semantic self-check 共同构成证据身份。

## Status、exit code 与 failure retention

### 正常 mechanics result

- 14/14 gates true：status=`selection_mechanics_passed`，CLI exit `0`；
- 任一 gate false：status=`selection_mechanics_failed`，result 仍写入，CLI exit `1`；
- normal pass/fail 均不创建 failure artifact；
- receipt 和 result 永久保留。

Artifact/status 顺序固定为：先以 attempt-only status 持久化 receipt，再读取 selection、完成
两次 in-memory evaluation、计算十四 gates 和 final mechanics status，最后发布 result。Receipt
不得预写 pass/fail status，result 不得在 receipt 前可见。

### Pre-receipt failure

参数、authorization、HEAD、ancestor、source、development、output-absence 等在 receipt 前失败：

- CLI exit `2`；
- 不创建 receipt/result/failure；
- selection/final operations全零；
- 可以修复实现后在新的未授权阶段重新检查，因为 tracked attempt 尚未进入。

### Post-receipt execution failure

Receipt 后发生 selection read、identity、decode、fixture、inventory、study、outer composition 或 result
publish异常：

- 不得伪造十四 false gates；
- 写入 content-free failure artifact；
- receipt/failure 都记录 attempt/execution count=`1`；
- fixed stage 仅允许 `source_index`、`selection_load`、`selection_identity`、`selection_schema`、
  `selection_isolation`、`nested_evaluation`、`outer_composition`、`result_publish`；
- 不保存异常文本、input fragment或 path；
- CLI exit `2`；
- receipt 永久阻断重试，即使 failure publish 本身失败。

若 result target 已变为可见，但 result publication 的 fsync/post-check 失败，不得删除或
覆盖该 target；仍尽力发布 `result_publish` failure。此时 failure 是停止 advancement 的
权威 terminal status，可见的 result 只是保留的不完整 publication evidence，不得解释为 normal
mechanics result。

## Tests before source-freeze

Implementation tests 只使用 invented in-memory/temp payload、fake Git objects 和 hostile spies。
不得读取、stat、hash、decode 或复制真实 selection/final success bytes。

必须覆盖：

- exact anchors/hashes/blobs/schema/orders/gate names；
- default/help/import/locked execute inert；
- CLI duplicate/reordered/unknown/path/final-like argument rejection；
- wrong source、non-HEAD、non-ancestor、packed-only、index version/checksum/mode/stage failure；
- exact pre-receipt scope、unrelated dirty path non-interference；
- receipt before first selection coercion/path/Git/filesystem/hash/decode；
- one selection access/open/hash/decode and four reads；
- same in-memory bytes reused without second read；
- selection worktree-vs-HEAD blob and frozen hash binding；
- development-selection text/token/fingerprint isolation；
- exact 14 gate order、pass/fail conjunction、aggregate LM denominator和 interaction non-gate；
- same in-memory selection payload 的两次 evaluator calls、exact canonical byte equality、
  tracked attempt仍为一次；
- symmetry five-vector equality combinations；
- hard invariant、lower-bound、LM aggregate 48-case denominator、speak-only diagnostic和
  silence arithmetic；
- complete nested/outer canonical deep mirrors；
- synchronized nested/outer re-sign forgery rejection；
- `0600`、single-write、no-replace、symlink/hardlink/parent alias/race/short-write；
- durable receipt、post-entry failure、failure-publish failure、second-entry denial；
- static sealed-final-basename absence和 hostile final sentinel；
- final operation fields全部零；
- aggregate privacy and zero model/runtime/search/QQ/network/process/private input；
- fixed artifacts在 implementation/source-freeze 前不存在。

Focused suite later固定至少包含：

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v2_study.py \
  tests/test_language_mechanics_v2_selection.py
```

Repository-safe suite 必须显式排除：

```text
tests/test_language_realization_factorial_fixture.py
tests/test_language_mechanics_v2_fixture.py
```

这两份 fixture regression 会预读未来 partition。Selection implementation/check 阶段不得运行。

还必须运行 py_compile、documentation consistency、Trellis validate、tracked/untracked diff checks 和
related-scope cleanliness。所有命令、结果与排除理由写入独立 implementation record。

## Source-freeze 审计

Authorization/source-freeze 必须证明相对 implementation commit 只发生：

- executable source 中 wrapper implementation commit 从 40 个零改为 exact implementation commit；
- executable source 中 `TRACKED_SELECTION_AUTHORIZED` 从 false 改为 true；
- executable source 中 protocol/implementation anchor 常量必要回填；
- 若同一 commit 包含 research record，只允许回填已存在的 protocol/implementation
  commit/blob identity，不得改写协议或结果。

禁止 fixture/study/test metric/gate/bootstrap/schema/path/write/read logic 变化。Source-freeze 后重新运行
locked/inert tests、compile、diff、artifact absence和 final-zero static checks，但不得运行 tracked owner。

## Unique execution audit

执行前必须即时确认：

- HEAD 等于 source-freeze commit；
- exact source scope clean；
- three output artifacts absent；
- result writer可用但未调用；
- selection/final counts全零；
- no model/runtime/search/QQ/network/private resources；
- unique command逐字匹配。

执行后立即记录：

- source commit；
- receipt/result/failure existence和 mode；
- canonical byte count、SHA-256、signatures；
- status和 14 gates（若 gates 已执行）；
- condition overall、four contrasts、两级 intervals；
- symmetry diagnostics；
- attempt/execution和 artifact operation counts；
- zero external/private/final counts；
- exact failure stage（若 execution failure）；
- CLI exit code。

随后新增 read-only regression。它只读 retained aggregate result/receipt/failure，不调用 tracked runner、
selection loader、writer、repository HEAD owner、CLI 或任何 research input。

## Advancement 与停止条件

只有以下全部成立才允许新建 Phase-16 final protocol：

1. receipt/result 存在且 failure 不存在；
2. status=`selection_mechanics_passed`；
3. 14/14 gates true；
4. attempt/execution count精确 `1`；
5. final operations全零；
6. aggregate privacy和 canonical replay通过；
7. read-only regression通过；
8. passing evidence 已独立提交并在 final protocol 中固定 hash/signature/source/evidence commit。

若 mechanics gate fail 或 post-receipt execution failure，Phase-16 final advancement 立即停止。该负
结果仍可完成 Phase-16 的研究生命周期，但不能被表述为 final evidence。

Selection pass 不授权真人盲评、模型生成、runtime integration、生产部署或 online style learning。

## 隐私、安全与解释边界

- 不读取 `.env`、日志、数据库、groups、style profile、真实聊天、用户记忆或 runtime state；
- 不调用 model、search、OCR、OneBot、QQ、network、thread、process、subprocess；
- 不生成或修改 runtime prompt；
- 不把 authored metric称为 human naturalness、preference或 production quality；
- 不把四个 synthetic groups 的 interval称为真实总体外推；
- 不隐藏 zero interaction、degenerate interval、symmetry warning或 false gate；
- 不把 canonical success称为语言质量 success；
- 不把 execution failure称为 mechanics hypothesis failure。

即使 14/14 passing，当前最强表述仍然只能是：

> 冻结的 authored selection partition 在冻结的 mechanical evaluator、canonical evidence chain 和
> access discipline 下恢复了预注册方向。

## Rollback

### Tracked execution 前

可以删除未提交 wrapper/tests/implementation record，保持 authorization=false，回到本协议提交。
不得修改 Phase-16B canonical、Phase-16C fixture或 Phase-16D evaluator 来追求未来通过。

### Receipt 后

代码可以回滚，但 receipt/result/failure、attempt count、status、hash、signature和 operation counts
必须保留。不得删除不利 artifact、恢复 authorization 后重试或创建旁路 owner。

本阶段不涉及数据库、migration、runtime config、deployment或真实数据回滚。

## 已知限制

1. Authoring 和 evaluator 属于同一研究计划，construct co-design bias仍存在；
2. Selection 是 researcher-authored mechanics，不是模型输出；
3. Exact echo negative control不覆盖全部 semantic mimicry；
4. Four-group bootstrap不能支持现实跨群外推；
5. Direct Git loose-object reader 对 packed-only repository可能 fail closed；
6. Receipt-first提高证据纪律，也意味着 receipt后协议错误会形成不可重试负结果；
7. Wrapper deep validation提高 self-consistency，不提供外部独立认证；
8. Final 仍完全未授权和未观察。

## 下一门禁

本协议必须先：

1. 独立审查；
2. `git diff --check`和文档一致性通过；
3. 独立提交；
4. 回填 protocol commit和 pre-anchor blob；
5. 形成 documentation-anchor commit。

之后才可实现 locked `language_mechanics_v2_selection.py`。Implementation 必须拥有新的 standalone
research record，且在独立 checker 通过前不得 source-freeze。

## Commit anchors

Protocol freeze commit:
`b9640dbea1289a732713a7d16557c011a518fdb7`.

Protocol pre-anchor Git blob:
`a94c784074e8477fb131ef2956eade172ad347a9`.
