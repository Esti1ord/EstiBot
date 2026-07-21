# Phase-17F1A V4 authoring schedule protocol correction

## 修正结论

Phase-17F protocol 已冻结 topology、aggregate schedule counts 和 freshness witness，但未冻结具体 authoring
seed、ordinal permutation 和 style-difficulty capacity assignment。把这些选择留给 implementation 会允许
源码在看到构造结果后改变分配，因此必须在 fixture owner 出现前补齐。

本修正冻结：

```text
AUTHORING_SEED = 2026072801
schedule permutation = SHA-256 ranked canonical ordinals
silence group ordinals = exact per partition
confidence group ordinals = exact per partition
style difficulty assignment = hard -> medium -> easy capacity-aware order
style axis selection = exact cyclic rule
```

本修正不改变 120/10/40/720 topology、六 conditions、aggregate schedule counts、typed-context constructs、
statistics、24 gates、publisher lifecycle 或 positive allowlist。

## 一、上游身份

```text
protocol commit = 4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d
protocol blob = e215d893ec2bcbbceb872c997cbcf2e3a01dd569
protocol anchor commit = 116eeacbf337356ea85bd632a12c90ebc1a87566
protocol anchor blob = f2c5976b3bae70e8ca64f05a0eb8b08b2065f4ea
lifecycle audit commit = 14bdd04293745cd8a17751a1055a51cbb12d73cb
```

Fixture implementation remains unauthorized until this correction and its documentation anchor are separately
committed.

## 二、Canonical ordinal

每 partition 的 canonical case ordinal：

```text
ordinal = group_ordinal * 12 + family_ordinal
group_ordinal = 0..9
family_ordinal = 0..11
ordinal = 0..119
```

Session ordinal：

```text
session_within_group = family_ordinal // 3
session_ordinal = group_ordinal * 4 + session_within_group
```

Token suffix 使用零填充 lowercase ASCII：

```text
group = z4g_<partition-code>_<00..09>
session = z4s_<partition-code>_<00..39>
case = z4c_<partition-code>_<000..119>
member = z4m_<partition-code>_<group 00..09>_<a|b|c>
```

Partition code：development=`d`、selection=`s`、final=`f`。

## 三、SHA-256 rank permutation

所有 aggregate schedule assignment 使用同一无随机状态算法：

```python
frame = (
    "language-mechanics-v4|authoring-v1|"
    + str(AUTHORING_SEED)
    + "|"
    + partition
    + "|"
    + dimension
    + "|"
    + f"{ordinal:03d}"
).encode("ascii")
rank = sha256(frame).digest()
```

对 `ordinal=0..119` 按 `(rank, ordinal)` 升序排列。禁止 Python `random`、runtime hash、dict iteration、当前
时间、environment 或 platform locale。

对普通 categorical schedule：

1. 按 protocol 声明顺序展开 exact count multiset；
2. 第一个 label 分配给 rank 最小 ordinal，依次类推；
3. manifest 保存 label counts、rank algorithm domain 和 aggregate assignment digest，不保存 rank bytes。

Dimensions：

```text
length_band
concise_operation
context_topology
uncertainty_applicability
```

Uncertainty schedule 使用 labels `applicable/not_applicable`，exact applicable counts 保持 protocol 的
`24/28/32`。

## 四、Silence 与 search schedule

Family ordinal `11` 是 proactive boundary。Exact silence group ordinals：

```text
development = 0,3,6,9
selection = 1,4,7,9
final = 2,5,6,8
```

其余 family-11 groups 为 proactive speak。其他 families 全部 speak。

Family ordinal `10` 是 search-backed/insufficient-search。Search mode：

```text
(group_ordinal + partition_offset) % 2 == 0 -> evidence_sufficient
otherwise -> evidence_insufficient

partition_offset:
  development = 0
  selection = 1
  final = 2
```

Evaluator 不得根据候选效果更改这些分配。

## 五、Confidence assignments

Exact group bands：

```text
development:
  high = 0,3,6,9
  medium = 1,4,7
  low = 2,5,8

selection:
  high = 1,4,7
  medium = 0,3,6,9
  low = 2,5,8

final:
  high = 0,2,5,8
  medium = 1,4,7,9
  low = 3,6
```

Support counts 使用 exact closed form：

```text
low = 20 + 3 * within-band ordinal
medium = 48 + 5 * within-band ordinal
high = 88 + 7 * within-band ordinal
```

必须落在 protocol 的 `16..39 / 40..79 / 80..120` ranges。

## 六、Style-difficulty capacity assignment

Style difficulty 不使用普通 multiset assignment，因为 low/medium cards 无法承载 hard axes。

每 partition 先为 ordinal 计算：

```text
capacity(low)=1
capacity(medium)=2
capacity(high)=3
style_rank = SHA-256 rank using dimension "style_difficulty"
```

然后按以下 exact 顺序分配：

1. `hard`：从 capacity=3 的未分配 ordinals 中按 style rank 取 protocol exact hard count；
2. `medium`：从 capacity>=2 的剩余 ordinals 中按 style rank 取 exact medium count；
3. `easy`：所有剩余 ordinals；
4. 验证 easy count 等于 protocol exact count；
5. 任一步 capacity/count 不满足时 fail closed，不退回另一算法。

Expected counts：

| Partition | easy | medium | hard |
|---|---:|---:|---:|
| development | 40 | 40 | 40 |
| selection | 48 | 40 | 32 |
| final | 32 | 40 | 48 |

## 七、Style axis selection

Axis canonical order：

```text
opener, connector, ending
```

起始 index：

```text
start = (group_ordinal + family_ordinal + partition_offset) % 3
```

Partition offsets：development=`0`、selection=`1`、final=`2`。

```text
easy -> axis[start]
medium -> axis[start], axis[(start+1)%3]
hard -> opener, connector, ending
```

V4_01/V4_11/V4_X/V4_M 对同一 case 使用相同 axis names/count/order。V4_X 只替换 source card 中同 axis
marker；V4_M 只额外增加一个 echo。

## 八、Source-bank indexing

Source banks 是 partition-specific authored literal tuples。每个 bank 的 item index：

```text
index = ordinal
```

如果 bank 是按 family/group 二维组织：

```text
index = group_ordinal * 12 + family_ordinal
```

不得随机抽样、循环复用一个 literal、从 predecessor 读取、根据 evaluator 输出选择或在 validation 时自动
修补缺失 item。每个 required bank 精确 120 items，或由两个冻结 base tuples 的笛卡尔组合产生 120 个
唯一结果并验证无重复。

## 九、Freshness witness

Manifest 的 `freshness_witness` exact keys：

```text
protocol_commit
protocol_blob
protocol_anchor_commit
protocol_anchor_blob
correction_commit
correction_blob
correction_anchor_commit
authoring_seed
rank_domain
token_namespace
source_bank_digests
partition_inventory_digests
predecessor_read_counts
```

在 correction source 实现前，`correction_commit/blob/anchor` 由后续 anchor 固定。`predecessor_read_counts`
必须是以下 exact-zero map：

```text
old_fixture_imports
old_fixture_paths
old_fixture_reads
old_source_bank_reads
old_selection_reads
old_final_reads
```

## 十、Tests required by correction

除主协议测试矩阵外，focused tests 必须独立验证：

1. SHA-256 rank 对 120 ordinals 是确定的全排列；
2. 每个普通 dimension exact counts；
3. silence group ordinals；
4. search parity 与 partition offset；
5. confidence bands/support counts；
6. style hard/medium/easy capacity assignment；
7. style axes cyclic rule；
8. source-bank 120 unique items；
9. freshness witness exact keys、seed/domain 和 zero map；
10. synchronized schedule-label mutation仍被 deterministic rebuild 拒绝。

## 十一、授权与提交顺序

```text
1. correction commit
2. correction documentation anchor
3. pure fixture owner implementation
```

Correction anchor 前继续禁止 source/test implementation、fixed artifact、publisher、development evaluator、
selection 和 final。

## 十二、待提交身份

```text
correction commit = pending
correction pre-anchor blob = pending
correction anchor commit = pending
```
