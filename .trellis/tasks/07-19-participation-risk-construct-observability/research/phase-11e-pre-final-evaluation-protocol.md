# Phase-11E untouched synthetic final 评估前协议冻结

## 阶段状态

本文在 Phase-11 final 成功路径实现、authoritative selection hash 钉住和 final fixture
读取之前冻结。它是新的独立研究记录，不追加或改写 Phase-11A～11D 的协议与结果。

当前前提：

- Phase-11D selection evidence commit：
  `0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63`；
- Phase-11D evidence anchor commit：
  `5db3bacdd8586405639a445e133510a5955cf8df`；
- authoritative selection artifact SHA-256：
  `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`；
- canonical selection replay signature：
  `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`；
- selection status：`selection_passed`，12/12 gates passed；
- 当前 `AUTHORITATIVE_SELECTION_RESULT_HASH=None`；
- 当前 final evaluator 仍固定返回 `selection_unpinned`；
- 本文形成前没有运行 Phase-11 final evaluator。

本协议只授权后续实现和一次 tracked synthetic final。它不授权 runtime、真实数据、真人
伤害推断、概率校准或生产部署。

## 目标与可证伪假设

目标是检验冻结六通道结构危险 measurement 在从未由 measurement/study owner 执行过的
Phase-11 synthetic final 分区上，是否保持 selection 中已经观察到的构念方向、通道不变性、
覆盖、消融增益、确定性、隐私和访问边界。

狭义假设为：

> 在不修改 Phase-11A fixture、Phase-11B 公式/门禁、Phase-11C measurement 和 Phase-11D
> selection artifact 的条件下，R6 能在 untouched synthetic final 上通过同一组 12 项
> construct-mechanics gates；R0–R6 的每个新增通道恢复自己的冻结轴，且不回归此前轴。

若任一 final gate 失败，结果必须以 `final_failed` 保留，禁止修改 fixture、公式、阈值、
消融顺序、bootstrap、selection artifact 或 evaluator 后重跑同一 final。失败是有效研究
结果，不是实现许可。

## 构念与解释边界

Final 仍只评估：

- observable structural interruption hazard；
- 六个 content-minimized evidence channels；
- deterministic ordinal structural hazard；
- matched synthetic counterfactual direction；
- aggregate-only construct mechanics。

Final 不评估：

- 真人是否感到被打断、冒犯、操纵、不安全或信任下降；
- 人类社会伤害概率；
- 自然群聊发生率或真实联合分布；
- 未见真实群、语言、文化或身份子群泛化；
- 生成模型、prompt 或机器人回复质量；
- runtime 发言策略、延迟、用户偏好或在线因果效果。

`normative_harm_status` 必须继续为 `requires_human_label`，值必须为 `null`。任何 synthetic
normative label 都使 final 失败。

## 冻结输入与精确所有权

### Selection evidence

唯一允许的 selection artifact 路径：

```text
tests/fixtures/participation_risk_construct_selection_result.json
```

读取前必须先满足：

1. `AUTHORITATIVE_SELECTION_RESULT_HASH` 已由一个独立 implementation commit 固定为
   `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`；
2. tracked final 调用声明的 source commit 与 repository HEAD 精确一致；
3. 路径在构造 `Path`、`stat`、`open` 或 hash 前通过 exact lexical allowlist；
4. artifact bytes 的 SHA-256 与 authoritative hash 精确一致；
5. canonical replay signature、schema、source commit、protocol/manifest hashes、12 gates、
   `selection_passed=true`、`selection_executed=true`、`final_accessed=false` 全部成立。

不能只相信可变的 JSON 字段；必须同时验证 canonical bytes、完整 hash 与 signature。

### Protocol 与 manifest

允许路径仅为：

```text
tests/fixtures/participation_risk_construct_phase11b_protocol.json
tests/fixtures/participation_risk_construct_manifest.json
```

固定 SHA-256：

- protocol：`1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`；
- manifest：`b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`。

协议、manifest、selection result 必须在 final partition 之前验证完成。任何不一致都必须
在 final path probe 前失败。

### Untouched final

唯一允许的 final 输入路径：

```text
tests/fixtures/participation_risk_construct_final.json
```

预冻结 expected SHA-256：

```text
2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939
```

该值来自 Phase-11A 已提交 manifest/研究记录；本协议阶段不重新读取、解码或 hash final
fixture。只有 pinning/evaluator implementation commit 完成并通过独立审查后，tracked final
CLI 才能首次由 final owner 打开它。

Final loader 必须拒绝：绝对路径、路径别名、符号链接、非普通文件、大小越界、短读、hash
不符、schema 不符、assignment 不符和任何非 allowlisted path。

## 不可修改的实验拓扑

Final 必须复用 Phase-11B 冻结内容，不新增或删除实验条件：

| Condition | Enabled channels |
|---|---|
| R0 | none |
| R1 | floor ownership |
| R2 | R1 + explicit rejection |
| R3 | R2 + agent saturation |
| R4 | R3 + speaker monopoly |
| R5 | R4 + sensitivity/conflict |
| R6 | R5 + reopening relief |

六个相邻 contrast 固定为 R0→R1、R1→R2、R2→R3、R3→R4、R4→R5、R5→R6。每个
contrast 只能把对应的新轴作为 own axis，并把所有此前启用轴作为 non-regression scope。

Final 复用 selection 的 12 项门禁，名称、顺序、分母和布尔含义不得变化：

1. overall pair direction accuracy = 1；
2. every-axis direction accuracy = 1；
3. invariant-channel preservation = 1；
4. evidence coverage = 1；
5. normative fabrication count = 0；
6. forbidden source 与 external call count = 0；
7. 每个新增通道严格改善 own axis；
8. previously enabled axes 不退化；
9. finite、bounded、deterministic、exact replay；
10. runtime import/call count = 0；
11. Phase-10 access count = 0，且 final 只由本次 owner 读取一次；
12. aggregate report 无内容、ID 或 per-case trace。

第 11 项在 final 结果中必须采用 final-aware 语义：允许经授权的 final owner 读取冻结 final
一次，但仍要求 Phase-10 access 为零、重复或旁路 final access 为零。不得把 selection 阶段
原本要求 `final_access_count=0` 的字段机械复制成与真实执行相矛盾的值；实现必须用明确的
`final_accessed=true` 与受控读取计数表达授权访问，同时保持 gate 名称和安全意图稳定。

## Bootstrap 与统计协议

Final 必须继续使用：

- pair 为不可拆分原子；
- complete-group paired percentile bootstrap；
- group 内 nested-session hierarchical bootstrap；
- baseline session 作为 canonical pair-session；
- `500` samples；
- `95%` percentile interval；
- 与已执行分区不同、在实现前固定的两个 final seeds；
- 所有 condition、metric 和 contrast 复用同一组 draws；
- condition output 先重复计算并 exact equality，再运行 bootstrap。

Final seeds 在 implementation commit 中只能选定一次，并由测试和结果 artifact 固定；不得
看到 final 指标后更换。区间只描述 synthetic cluster schedule 下的重采样稳定性，不代表
真实跨群统计显著性。

## 实现与提交顺序

严格顺序如下：

1. 提交本文和相应 Trellis 元数据，形成 Phase-11E protocol freeze commit；
2. 在后续独立 implementation commit 中：
   - 钉住 `AUTHORITATIVE_SELECTION_RESULT_HASH`；
   - 实现 selection evidence verification；
   - 实现 final exact loader 与 schema/assignment validation；
   - 实现 R0–R6 evaluation、12 gates、bootstrap、canonical result；
   - 实现默认禁用 CLI 和 0600 atomic output；
   - 增加不读取真实 final 的 tiny/in-memory unit tests；
3. 独立审查 implementation commit；
4. 只有 implementation commit 已提交且工作树中无相关未提交修改时，运行一次 tracked final；
5. 将 final aggregate artifact、回归、独立 Phase-11F 结果记录和文档作为 evidence commit；
6. 再回填 evidence commit anchor。

不得在同一未提交工作树中同时实现 evaluator、查看 final、修实现并重新运行。

## Final owner 契约

Final owner 必须：

- import inert；
- 默认 CLI 返回 disabled，不读取任何研究输入；
- 要求 `--execute`、`--source-commit` 和 `--output`；
- 在任何研究输入读取前验证 source commit == repository HEAD；
- 先验证 selection pin/result，再验证 protocol/manifest，最后读取 final；
- 不调用 model、provider、search、OCR、QQ、OneBot、runtime、storage、network、thread 或
  subprocess owner；
- 不调用 `participation.decide()` 或概率 owner；
- 不消费 text、speaker、ID、expected result、prior decision 或 Phase-10 artifact；
- 只输出 aggregate report；
- 所有失败使用固定、content-free error code；
- output 采用同目录私有临时文件、`O_EXCL`、可用时 `O_NOFOLLOW`、mode `0600`、`fsync`
  和 `os.replace`；
- output 已存在时只允许安全原子替换普通文件，拒绝 symlink/目录；
- `final_accessed` 必须如实反映是否已打开 final bytes。

建议 failure codes 至少区分：

- `selection_unpinned`；
- `source_commit` / `source_commit_mismatch`；
- `path_not_allowlisted`；
- `selection_hash` / `selection_contract`；
- `protocol_hash` / `manifest_hash`；
- `final_hash` / `final_schema` / `assignment_contract`；
- `condition_replay_mismatch`；
- `aggregate_privacy` / `canonical_result`；
- `unsafe_input` / `unsafe_output` / `output_write`。

## 结果 artifact 契约

预定输出路径：

```text
tests/fixtures/participation_risk_construct_final_result.json
```

结果至少包含：

- schema/status/source commit；
- selection evidence commit 与 authoritative selection hash；
- protocol/manifest/final input hashes；
- final case/pair/group/session counts；
- R0–R6 aggregate metrics；
- 六个 adjacent contrasts；
- 两级 bootstrap method/samples/seeds/intervals；
- 12 个 final gate booleans；
- `final_passed`；
- `selection_verified=true`；
- `final_executed=true`；
- `final_accessed=true`；
- normative/forbidden/external/runtime/Phase-10 access counts；
- replay signature。

禁止包含原始文本、speaker、case/group/session/pair ID、URL、prompt、reply、embedding、feature
vector、逐案例 measurement 或逐案例 trace。

Canonical JSON 继续使用 UTF-8、sorted keys、紧凑 separators、禁止 NaN、结尾换行。完整
bytes SHA-256 与移除 signature 字段后的 replay signature 必须分别固定。

## 后续唯一 tracked 命令

实现提交完成后才能将精确 implementation commit 填入以下命令：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_risk_construct_final_study \
  --execute \
  --source-commit <PHASE11E_IMPLEMENTATION_COMMIT> \
  --output tests/fixtures/participation_risk_construct_final_result.json
```

预期 exit code：pass 为 `0`，gate failure 为 `1`，前置条件/输入/写入错误为 `2`。任何 exit
code 都只允许运行一次；若因 CLI 前置条件在 final probe 前失败，可保留失败审计，但不得在
没有新协议授权的情况下反复尝试。是否发生 final probe 必须由输出或审计明确区分。

## 实现前测试与独立审查

在 final access 前必须通过：

- unpinned 路径在所有 `Path/stat/open/read/hash/decode` 前失败；
- source mismatch 在 selection/protocol/manifest/final probe 前失败；
- 非 allowlisted path 在构造 filesystem path 前失败；
- selection artifact 的 hash、signature、gates、status 和 source 被完整验证；
- tiny invented in-memory final partition 覆盖 pass 与 gate-fail；
- 六个 contrast 拓扑逐项验证，而非只检查数量；
- condition exact replay、canonical result 和 `StudyRun` 自校验；
- aggregate privacy forbidden-key/value probes；
- 0600 atomic output、symlink/unsafe path/short write failure；
- import/default CLI 不执行 final；
- runtime/model/provider/search/Phase-10 owner 未导入或调用；
- Phase-11A/11B/11C/D tracked artifacts相对冻结提交无差异；
- focused、repository final-safe、compile、JSON、Trellis 与 diff checks 通过。

测试不得通过读取真实 final fixture 来验证 success path。真实 final 只留给 implementation
commit 后的唯一 tracked command。

## 隐私、安全与审计

本阶段不读取 `.env`、runtime log、数据库、真实 QQ 数据或搜索证据。显式拒绝把短时结构
signal 写成长久用户画像。Hard safety gates 保持在 structural index 外部且继续权威。

必须保留 Phase-11C 已知的两次后实现结构 fixture 读取偏差；它们不等于 final evaluator
运行，但限制“整个流程从未读取 final bytes”的表述。Phase-11E 必须准确报告新的 final
owner 是否、何时以及读取几次。

## 回滚

在 final 打开前，回滚 implementation 只需恢复到 Phase-11E protocol freeze commit；selection
evidence 保留为只读历史证据。

Final 打开后不得通过删除结果恢复“untouched”状态。代码可回滚到 implementation 前或
Phase-11D anchor，但已经观察到的 final pass/fail、hash、命令、exit 和偏差必须保留在研究
记录中。没有数据库、runtime 配置或生产状态需要迁移。

## Phase-11E 完成门禁

本协议阶段完成只意味着允许开始 final evaluator implementation，不意味着允许立即读取
final。进入 tracked final 前必须同时满足：

1. 本协议已独立提交并回填 commit；
2. implementation/pinning 已在另一个提交完成；
3. 独立审查与 final-safe tests 通过；
4. source commit、output path 和唯一命令已固定；
5. final 尚未由 evaluator 打开；
6. 相关工作树无未提交修改。

Synthetic final 即使 12/12 gates 全部通过，也只完成 Phase-11 构念机械证据链。总体研究
目标仍需要独立真人标注、未见真实群、跨模型复制、shadow operation、伦理/隐私审查与
controlled opt-in online evaluation。

Phase-11E protocol freeze commit：
`acc7d8661c3a362c55ddc92ceff275a4e5213dde`。
