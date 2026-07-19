# Phase-12B 离线真人构念标注工具实现记录

## 阶段定位

本阶段把 Phase-12A 已冻结的独立真人标注协议实现为纯离线、标准库、可审计的合同与统计
工具。目标不是收集真人标签，而是先证明未来标注导出在进入研究统计前可以被严格验证，且
统计实现不会把 synthetic construct、外部观察者判断和参与者真实体验混为一谈。

本阶段没有招募、没有真人 annotation、没有读取真实聊天、标注导出、日志、数据库或私有
运行数据，没有网络、模型、搜索、QQ、OCR、runtime 调用，也没有生成 tracked human-study
result artifact。

上游冻结边界：

- Phase-12A protocol freeze commit：`04368229c2bc9b8aa4cc718b890bc4eec3659f37`；
- Phase-11 synthetic final evidence commit：`0e04dd2bbca04ac662bb3658768849ad79aeed03`；
- Phase-11 aggregate SHA-256：
  `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`。

Phase-11 结果只作为“为什么需要外部构念验证”的研究背景，没有进入标签、评分、gold 或
推进门禁。

## 阶段目标、假设与范围

### 目标

1. 实现 immutable annotation ontology 与严格边界验证；
2. 将 external observable/perceived 判断与 participant self-report 在类型层隔离；
3. 实现 ordinal agreement、missingness、distribution、disagreement 和 pairwise kappa；
4. 实现完整 group 与 group 内 nested-session cluster bootstrap；
5. 生成不含任何标识 token 或逐标签 trace 的 canonical SHA-256 checksummed aggregate；
6. 保留未来 pilot 的工程门禁参数，但禁止把 mechanical rehearsal 称为真人证据；
7. 保持 CLI 和 runtime 对真人研究完全关闭。

### 可证伪假设

- H12B-1：畸形或越界 annotation bundle 能在统计前 fail closed；
- H12B-2：`insufficient_context` 不会被映射到 ordinal midpoint；
- H12B-3：external annotation 无法填充 participant self-report；
- H12B-4：agreement 数学对已知小例子给出精确结果，对退化输入给出 typed N/A；
- H12B-5：bootstrap 重采样保持完整 group/session 拓扑，并把 unit 与全部 rater labels 作为
  不可拆分原子；
- H12B-6：相同输入、manifest 和 seeds 产生完全相同的 draws、metrics、intervals、canonical
  bytes、result hash 与 replay signature；
- H12B-7：CLI 即使收到 `--execute`，也会在任何 input/output probe 前拒绝。

### 明确不在本阶段范围

- 真实 stimulus 或 label bundle loader；
- consent、identity mapping、招募、补偿、退出或删除系统；
- participant harm、offense、trust、safety 或 preference 推断；
- 用 Phase-11 channel/tier/expected direction 训练或校准标注者；
- majority-vote gold、adjudication 或标签覆盖；
- 真人 pilot、selection、untouched evaluation；
- runtime/shadow/online 接入。

## 实现文件与职责

### `qq_hermes_bridge/human_participation_annotation.py`

该 owner 负责 ontology、不可变数据合同、bundle 验证和 agreement 数学。

实现的 typed ontology：

- `OrdinalLabel`：1–5 加 `insufficient_context`；
- `FloorOpenness`：closed dyad 到 open group，加 uncertain；
- `TernaryCue`：absent/present/uncertain；
- `LevelCue`：low/medium/high/uncertain；
- `Confidence`：精确 1–5；
- 固定、无内容 `ReasonCode`；
- qualification/evaluation partition、unit purpose、timestamp bucket；
- fixed exclusion reason；
- metric observed/N-A status 与 N-A reason。

实现的 immutable contracts：

- `ExternalAnnotation`；
- `ParticipantSelfReport`；
- `AnnotationUnit`；
- `AnnotationManifest`；
- `QualificationAudit`；
- `ExclusionRuleSet`；
- `ExclusionAudit`；
- `AnnotationBundle`；
- `BundleAudit`；
- metric value、summary 与 ordinal agreement aggregate。

### `qq_hermes_bridge/human_participation_annotation_study.py`

该 owner 只负责 invented in-memory mechanical rehearsal：

- 固定 pilot gate manifest；
- complete-group 与 hierarchical nested-session bootstrap draws；
- percentile interval 和 typed N/A；
- aggregate report；
- canonical JSON、SHA-256 replay integrity digest 和 exact-schema/self-consistency-validating
  `StudyRun`；
- 可选 `0600` same-directory atomic output；
- permanently unauthorized Phase-12B CLI。

它不包含输入文件 loader、真实研究 runner 或 runtime facade。

## 数据合同与验证决策

### Opaque token 形状

研究内部 token 使用种类前缀加 128-bit lowercase hexadecimal payload：

```text
st_<32 hex>  study
bu_<32 hex>  bundle
un_<32 hex>  unit
gr_<32 hex>  group
se_<32 hex>  session
an_<32 hex>  annotator
```

validator 不接受整数、任意字符串、QQ 号、URL、文本片段或其他前缀。该格式只证明导出值
符合不可逆随机 token 的接口形状；真正的人机 identity mapping 仍必须位于未来受控外部
系统，不能提交到仓库。

### External 与 self-report 隔离

`ExternalAnnotation` 没有 participant experience 字段。`ParticipantSelfReport` 是独立
dataclass，本阶段只允许：

```text
status = not_collected
felt_interrupted = null
felt_pressured = null
felt_disrespected = null
felt_unsafe = null
```

`declined` 和 `answered` enum 为未来 schema 演进保留，但在 Phase-12B 构造时一律拒绝。
external label 到 self-report 没有复制、默认、推断或聚合路径。

### Unit、partition 与 leakage

验证顺序要求：

1. unit token 和 stimulus fingerprint 全局唯一；
2. 一个完整 group 只能属于一个 partition；
3. 一个 session 只能属于一个 group 和 partition；
4. annotation 的 unit/group/session/partition 必须与 manifest 精确一致；
5. qualification partition 只接受 qualification unit；
6. ontology pilot 只接受 pilot unit；
7. calibration/selection/untouched evaluation 只接受 evaluation unit；
8. qualification unit 必须标记 `mechanical_test_only=true`；
9. randomized display order 在 partition 内不可重复。

### Qualification 与 exclusion

- evaluation annotator 必须存在唯一且 `passed=true` 的 qualification audit；
- exclusion rules 必须在 labels opened 前冻结；
- exclusion reasons 必须属于冻结 allowlist；
- excluded 状态与 reason tuple 必须一致；
- 每位实际 annotator 必须有唯一 exclusion audit；
- excluded labels 仍留在输入 bundle，通过 aggregate excluded counts 保持审计可见；
- metrics 只排除 preregistered excluded annotator，不删除其原始 audit 事实；
- 每个 evaluation unit 在 exclusions 后仍必须至少有三位独立有效 rater。

### Hostile/forged dataclass

Bundle 和 rehearsal 入口不仅检查 `type(...)`，还重新执行 nested immutable contracts 的
`__post_init__`。因此使用 `object.__new__`、`object.__setattr__` 或其他方式绕过普通构造器
制造的实例，不能只靠 class identity 混入统计。

## 统计定义

### Typed missing

`OrdinalLabel.INSUFFICIENT_CONTEXT` 在计算前映射为 `None`，只计入：

- insufficient-context count；
- missingness rate；
- total rating count。

它不进入 ordinal distribution、agreement pair、alpha coincidence 或 kappa shared pair，
也绝不映射为 ordinal 3。

### Primary observed agreement

对每个 unit 的全部非缺失 rater unordered pairs，计算精确相等的比例：

```text
observed_agreement = agreeing_nonmissing_pairs / comparable_nonmissing_pairs
```

无 comparable pair 时返回 typed `not_applicable/no_comparable_ratings`。

### Krippendorff ordinal alpha

实现 coincidence-matrix 形式，并支持每 unit 不同 rater 数与 missing labels。

对 unit `u` 中 `n_u >= 2` 个非缺失评分，ordered coincidence contribution 为：

```text
o_ck += count_ordered(c, k within u) / (n_u - 1)
```

全局 category marginal：

```text
n_c = sum_k o_ck
n = sum_c n_c
```

Ordinal difference 使用 Krippendorff 的 marginal-rank distance，而不是把 1–5 当 interval
直接做平方距离。对 `c < k`：

```text
delta_ordinal(c, k)^2 =
  [sum_{g=c..k} n_g - (n_c + n_k)/2]^2
```

然后：

```text
Do = sum_ck o_ck * delta_ck^2 / n
De = sum_ck n_c * n_k * delta_ck^2 / [n * (n - 1)]
alpha = 1 - Do / De
```

无 comparable coincidence 或 `De == 0` 时返回 typed N/A，不返回伪造数值。

### Pairwise quadratic-weighted kappa

对每对 annotator 在共同、非缺失 units 上构造 5×5 confusion matrix，权重为：

```text
w_ij = ((i - j) / 4)^2
kappa = 1 - observed_weighted_disagreement / expected_weighted_disagreement
```

公开结果只含 defined/total annotator-pair counts、mean、median、minimum、maximum，不含
annotator token 或 per-pair trace。expected disagreement 退化为零的 pair 标记未定义，并在
没有任何 defined pair 时返回 typed N/A。

### Distribution、missingness 与 disagreement matrix

输出包含：

- 1–5 每个 ordinal level 的 aggregate count；
- insufficient-context count 与 rate；
- unit/annotator/rating/nonmissing/comparable-pair counts；
- 5×5 ordered disagreement matrix。

没有 majority label、gold label 或 adjudicated label 字段。

## Cluster bootstrap

### Complete-group resampling

每个 bootstrap draw 以 replacement 抽取与原 group 数相同的完整 group occurrence，并把
选中 group 的所有 session 和 units 全部加入 draw。

### Group 内 nested-session resampling

每个 draw：

1. 先 replacement 抽取完整 group occurrence；
2. 对每个被抽中的 group，replacement 抽取与该 group 原 session 数相同的 session；
3. 每个被抽中的 session 加入其全部 units。

### 原子性与 draw reuse

draw 只保存 unit index。展开时一个 unit 的全部 eligible rater labels 一起加入，禁止按 label
或消息级独立重采样。重复抽中的 unit 使用 occurrence key 区分 bootstrap occurrence，但不
改变其 rater 集合。

同一组 frozen draws 同时用于 observed agreement、ordinal alpha、pairwise QWK mean 和
missingness intervals。replay 会重新生成相同 draws，并重新计算 metrics 与 intervals；三者
完全相等才把 `exact_replay_verified` 置为 true。

Percentile 使用 sorted samples 上 `(n - 1) * q` 的线性插值。某指标所有 draws 均退化时，
interval 返回 typed `not_applicable/no_bootstrap_values`，同时报告 defined/total sample count。

## Mechanical pilot gate manifest

`StudyManifest` 固定以下初始工程候选：

- primary ordinal alpha `>= 0.67`；
- primary insufficient-context rate `<= 0.15`；
- completion `>= 0.80`；
- minimum valid raters per unit `>= 3`；
- participant self-report fabrication count `== 0`；
- aggregate privacy verified；
- exact replay verified；
- external call count `== 0`；
- runtime import/call count `== 0`。

这些 threshold 是 future pilot 的预注册候选，不是普遍科学标准。本阶段 output 字段固定：

```text
evidence_kind = invented_mechanical_test_only
human_evidence_available = false
human_study_executed = false
pilot_advancement_authorized = false
```

即使 mechanical gates 全通过，也只能证明实现和数学合同按 tiny invented labels 工作。

## Canonical、隐私与输出边界

### Canonical SHA-256 完整性 JSON

序列化固定为：UTF-8、sorted keys、compact separators、禁止 NaN/Infinity、末尾单换行。
replay signature 是不含 signature 字段的 canonical bytes 的无密钥 SHA-256 完整性 digest；
它检测非 canonical bytes、意外篡改和内部派生不一致，但不提供来源认证。未来 tracked 真人
结果必须在独立提交或受控登记中外部锚定完整 result hash，不能只信任 artifact 内可重算的
digest。`StudyRun` 重新验证：

- bytes canonical；
- result SHA-256；
- replay signature；
- gate set 与 gate booleans；
- status 与 `mechanical_gates_passed`；
- human evidence/study/advancement 全为 false；
- aggregate privacy；
- root、manifest、counts、metric、bootstrap 与 interval 的 exact key/type/status 合同；
- completion、missingness、distribution、disagreement/observed agreement、pairwise total、
  gate 与固定零调用字段的可重算一致性。

任一违反上述合同或派生关系的字段在重新计算 digest 后仍 fail closed。一个同时重写所有
自洽统计量和 digest 的恶意来源无法由无密钥 hash 单独识别，因此权威性必须来自未来独立
外部 hash anchor；本阶段没有 tracked result，也不声称具备该来源认证。

### Aggregate privacy

aggregate payload 禁止：

- study/bundle/unit/group/session/annotator token；
- raw text、free text、prompt、reply、URL；
- per-label 或 annotation trace；
- opaque token-shaped string；
- nonfinite number；
- hostile key/container type。

允许 group/session/unit/annotator aggregate counts，因为它们不携带 token 或 assignment。

### Private atomic output

输出仅在纯内存 API 显式传入 `output_path` 时发生：

- path 与所有 parent components 必须非 symlink；
- existing target 必须是单 hardlink regular file；
- 同目录创建 exclusive temporary file；
- 在 replace 前对临时 fd 固定 `0600`；
- complete write + `fsync`；
- atomic `os.replace`；
- failure 删除 temporary 并返回 fixed content-free error。

权限固定发生在 replace 前，`os.replace` 是最后一个可能失败的状态变更。这样不会出现旧目标
已经被替换、随后 chmod 失败却向调用方报告失败的半提交窗口。

默认调用不产生文件。本阶段没有 committed/tracked result artifact。

## CLI 与授权边界

CLI 默认输出 `disabled`。即使传入 `--execute --input ... --output ...`，也固定输出
`human_study_not_authorized`，并在任何 `Path.stat/lstat/open/read/exists/is_symlink`、`os.open`、
hash、JSON decode、bundle compose 或 output-path normalization 之前返回。

原因不是技术输入缺失，而是当前 task metadata 明确：

```text
real_data_collection_authorized = false
human_annotation_executed = false
runtime_integration = false
```

未来不得通过给现有 CLI 增加一个隐藏 flag 来绕过。真人 pilot 必须建立新的独立研究阶段、
伦理/opt-in 授权、受控外部数据路径和 standalone record。

## 测试数据与消融条件

所有测试 annotation 都是代码内 tiny invented labels，并标记
`mechanical_test_only=true`。没有 fixture/export 文件，没有真实文本，没有私人标识。测试
覆盖两类 mechanical conditions：

- perfect agreement：验证 alpha、observed agreement 和 QWK 均为 1；
- controlled disagreement/missing/degenerate：验证 known negative kappa、alpha 精确小例子、
  missing 与 midpoint 区分、typed N/A。

Bootstrap 测试使用两个虚构 group、每 group 两个虚构 session、每 unit 三个虚构 annotator
labels，以检查 group duplicate occurrence、nested session replacement 和 unit+rater 原子性。
这些不是 pilot result，不写入 result artifact。

## 独立 Trellis check 与修复

独立审查首先用重新计算 SHA-256 的 hostile payload 验证 `StudyRun`，确认初始实现存在两个
需要修复的问题：

1. 初始 self-check 只验证 gate 相关子集；在修改 observed agreement、bootstrap 结构或加入
   未声明 root 字段后重新计算 digest，部分 forged payload 仍可被接受；
2. 初始原子写在 `os.replace` 后调用 chmod；若该调用失败，旧目标已经消失但 API 会报告
   `output_write`，不满足失败保持旧状态的语义。

本次 check 直接修复：

- 固定 result root、manifest、counts、primary metric、bootstrap cluster/metric 和 interval 的
  exact key/type/status schema；
- 从 counts 与 metric aggregate 重新验证 completion、missingness、distribution、matrix
  symmetry/denominator、observed agreement、pairwise annotator total、gate 和固定零调用字段；
- 拒绝 re-sign 后的额外字段、派生指标冲突、completion 冲突和 bootstrap schema 扩展；
- 明确无密钥 SHA-256 只提供完整性与内部一致性，不把它描述成来源认证；
- `AnnotationManifest` 重新执行 nested unit contract，拒绝通过 `object.__new__` 绕过的 forged
  nested unit；
- 每位实际 annotator 都必须有 qualification 与 exclusion audit，且
  `qualification_not_passed` reason 必须与 qualification pass 状态一致；
- `planned_raters_per_unit` 限制在 `3..64`，所有 public study bootstrap API 也拒绝
  non-mechanical bundle，并重新验证 forged draw 与固定 confidence；
- 私有输出在 replace 前 `fchmod(0600)`，正数 partial write 继续写完，零/失败 write 保留旧
  target，replace 后不再有可能抛错的 chmod；
- CLI spy 扩展覆盖 lstat/exists/is_symlink/hash/decode/compose 等 probe owner。

无密钥 digest 的能力边界保持明确：若恶意来源同时重写所有统计量，使其内部完全自洽，再
重算 digest，单个 artifact 无法自行证明来源。未来 tracked 真人结果必须用独立提交或受控
登记外部 pin 完整 result hash；Phase-12B 没有生成此类 artifact。

## 实现测试与结果

Focused test command：

```bash
./venv/bin/python -m pytest \
  tests/test_human_participation_annotation.py \
  tests/test_human_participation_annotation_study.py -q
```

最终结果：`19 passed in 0.20s`。

Compile command：

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/human_participation_annotation.py \
  qq_hermes_bridge/human_participation_annotation_study.py
```

结果：通过。

测试覆盖：

- exact enum/type/range/token rejection；
- hostile nested dataclass contract replay；
- insufficient context 与 midpoint 分离；
- participant self-report isolation；
- duplicate unit×annotator；
- minimum three eligible raters；
- annotation/unit、group/partition、session/group isolation；
- qualification population、qualification/exclusion reason consistency 与 frozen exclusion；
- excluded-label aggregate audit retention；
- known observed agreement、ordinal alpha 与 QWK；
- degenerate typed N/A；
- deterministic complete-group/nested-session bootstrap；
- unit+rater label atomicity；
- canonical digest、result hash、exact-schema/派生自校验与 re-sign inconsistency rejection；
- aggregate privacy；
- `0600`、target symlink、parent symlink、partial/zero short write；
- CLI execute 在 path/stat/open/hash/decode/compose 前 denial；
- import inertness 与 forbidden dependency audit；
- Phase-11 authoritative aggregate hash unchanged。

Phase-11 read-only aggregate regression：

```bash
./venv/bin/python -m pytest \
  tests/test_participation_risk_construct.py \
  tests/test_participation_risk_construct_selection_result.py \
  tests/test_participation_risk_construct_final_result.py -q
```

结果：`25 passed in 0.12s`。该命令没有运行 tracked evaluator，只验证 core 与已提交
aggregate evidence。

Repository test：

```bash
./venv/bin/python -m pytest tests -q
```

最终结果：`1937 passed in 104.06s`。

Trellis/JSON/diff：

```bash
python3 ./.trellis/scripts/task.py validate \
  07-20-human-participation-construct-annotation
git diff --check
```

结果：implement context `8/8`、check context `6/6`，JSON parse、Trellis validation 与
diff whitespace check 全部通过。

## Privacy、安全与 observability

- 没有读取 `.env` 或任何 secret；
- 没有读取 `report.txt`；
- 没有读取真实聊天、日志、数据库、annotation export；
- 没有 network、thread、subprocess runtime execution、model、search、QQ、OCR；
- 唯一 subprocess 测试是 isolated Python import inertness；
- Phase-11 regression 只读取已提交的 aggregate synthetic result 并核对公开 hash；
- aggregate report 只有 counts、fixed enums、metrics、intervals、booleans 和 seeds；
- fixed errors 不回显输入、path 或 exception content。

## Rollback

本阶段尚未提交时，rollback 范围仅包括：

- `qq_hermes_bridge/human_participation_annotation.py`；
- `qq_hermes_bridge/human_participation_annotation_study.py`；
- 两个对应 test files；
- 本 Phase-12B record；
- README、codegraph 与 backend spec 的 Phase-12B 段落；
- task metadata 的 Phase-12B 状态字段。

上游安全回档点是 Phase-12A protocol freeze commit
`04368229c2bc9b8aa4cc718b890bc4eec3659f37`。本阶段 implementation commit 为
`1d0d023ddd52b9b5b4c35b8210f10ac0e3d3fe4e`。

## 已知限制

1. 没有任何真人标签，因此 agreement 数值只有数学单元测试意义；
2. token 形状验证不能替代受控系统中的随机生成与不可逆 identity mapping 审计；
3. qualification audit 只是导出合同，尚无招募、培训或 attention-check UI；
4. completion denominator 使用 manifest 冻结的 planned raters per unit，真实 assignment
   planner 尚未实现；
5. 当前代码验证 manifest 不可变、阈值精确和 payload 一致性，但无法凭 artifact 自身证明
   manifest 在真人 labels 打开前已经按时间冻结；未来 pilot 必须先外部 hash-pin/commit manifest；
6. bootstrap 代码已实现 cluster topology，但 tiny invented groups 不提供真实 ICC 或 power；
7. 当前只实现 primary ordinal label 的完整 bootstrap 报告，secondary labels 已有合同，未来
   pilot protocol 必须在打开标签前冻结哪些 secondary metrics 属于 confirmatory；
8. 没有 content-quality panel、participant self-report flow 或 adjudication round；
9. 没有 ethics、consent、withdrawal、deletion、complaint、retention 或 annotator wellbeing
   系统；
10. 没有 unseen real groups、cross-model replication、shadow 或 online evidence。

## 下一阶段门禁

Phase-12C 若只是执行额外 invented rehearsal，也必须新建独立研究记录，且不得提交伪装成
human result 的 aggregate artifact。

任何真人 pilot 前必须同时满足：

1. 单独书面伦理与 opt-in authority；
2. 明确谁需要 consent、如何撤回/删除/投诉；
3. 敏感内容排除和 incident stop；
4. annotator compensation/wellbeing 与访问控制；
5. 受控外部 stimulus/identity/consent storage；
6. complete-group partition、fingerprint 和 assignment manifest 在 label open 前提交；
7. exclusion rules、planned raters、maximum group share、primary endpoint 和 alpha/missing/
   completion gates 预注册；
8. 独立 check 确认 repo 仍不包含 stimulus、identity map 或 raw label export；
9. 新 standalone pilot record；
10. pilot 失败时停止 scale-up，不生成 majority gold，不把失败 pilot 改名为 evaluation。

完成 Phase-12B 不满足总体研究停止条件。它只补齐“可以诚实地接收和统计未来独立标注”的
工程前置条件。
