# Phase-11C 可观测风险证据实现记录

## 阶段状态

本阶段已经按冻结协议提交
`50997b7a1d2e6193cde032b38be34f7afb6ab710` 和协议 SHA-256
`1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`
实现测量、development/calibration/selection study 以及 fail-closed final 骨架。
实现提交仍待主会话完成；tracked development/calibration/selection 尚未执行，任何
selection 指标、门禁结果、canonical result hash 或 final 结论都不存在。

本阶段只读取了 allowlist 内 protocol、manifest 和 development 的结构字节，用于验证
loader/hash/schema 与 typed snapshot 转换。没有读取 calibration 或 selection 分区，
没有运行冻结分区的 R0–R6 条件，也没有对 final 执行 `Path/stat/open/read/hash/decode`。

## 目标、假设与范围

目标是把 Phase-11B 已预注册的可解释测量协议实现为三条职责分离的纯离线 owner：

1. 从 `ParticipationSnapshot` 的 16 个不相交 primitive owner path 计算六通道证据；
2. 在 development/calibration/selection 上执行 R0–R6、配对指标、相邻消融、门禁、
   pair-preserving bootstrap 和 canonical replay；
3. 在 selection 结果尚未单独钉住时，让 final owner 在任何路径探测前固定返回
   `selection_unpinned`。

待后续 tracked execution 检验的假设仍是：冻结的结构 primitive 足以恢复六轴匹配对的
预注册方向，而规范性社会伤害保持 `requires_human_label`。本实现阶段只证明代码忠实于
协议以及 reduced invented fixtures 上的机械正确性，不报告冻结 selection 的实证结果。

范围明确排除 learned weights、模型、拟合、预测、概率、校准、发言动作、
`participation.decide()`、runtime/search/OCR/QQ、网络、线程、子进程、存储、`.env`、真实
群聊数据和 Phase-10 artifact 输入。

## 基线、变量与实验条件

- Phase-11A freeze commit：`41347ce1813fd27b6d4fc31d978fa063090f5945`；
- Phase-11A manifest SHA-256：
  `b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`；
- Phase-11B protocol commit：`50997b7a1d2e6193cde032b38be34f7afb6ab710`；
- Phase-11B protocol SHA-256：
  `1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`；
- rollback point：`50997b7a1d2e6193cde032b38be34f7afb6ab710`；
- conditions：`r0_constant` 至 `r6_full`，依次增加 floor ownership、explicit
  rejection、agent saturation、speaker monopoly、sensitivity/conflict、reopening
  relief；
- ordinal tiers：`low [0,.25)`、`elevated [.25,.6)`、`high [.6,1]`；
- comparison tolerance：`1e-12`；
- tracked bootstrap：每种 cluster unit 500 次，种子逐字复用 protocol；
- implementation tests：只使用 invented in-memory six-axis pairs 或 reduced draws，
  不打开 tracked numeric conditions。

## 实现内容与重要决策

### 纯测量 owner

新增 `qq_hermes_bridge/participation_risk_construct.py`：

- 定义 immutable typed `EvidenceChannel`、`RiskCondition`、`EvidenceReason`、
  `HazardTier`、`NormativeHarmStatus`；
- 定义 frozen/slots `RiskEvidenceChannel`、`ParticipationRiskEvidence`、
  `StructuralHazardIndex`、`NormativeHarmObservation` 和
  `ParticipationRiskMeasurement`；
- 六个公式严格按 protocol 的 primitive 读取、类型校验、transform、乘权重、binary64
  左到右求和与外层 clamp 顺序实现；
- pressure 按五通道固定顺序执行 `1-product(1-value)`，reopening relief 只通过
  `gross*(1-.75*relief)` 减压并最终 clamp；
- disabled channel 是 `observed=false/value=null/disabled_by_ablation`，与已观测零值、
  normative unknown 均保持不同类型；
- R0 不把 disabled channel 强转为数值，R6 也不制造概率或发言动作；
- 所有错误使用固定、content-free `risk_construct:<code>`。

### allowlisted study owner

新增 `qq_hermes_bridge/participation_risk_construct_study.py`：

- 路径参数只接受五个精确 repository-relative POSIX string；字符串 membership 在
  `Path` 构造及所有 filesystem/hash/decode 动作之前完成；
- final、Phase-10、绝对路径、`.`/`..`、反斜杠、NUL、`Path` object 和所有非
  allowlist alias 在 pre-probe 阶段拒绝；
- protocol、manifest、partition 先验证精确 SHA-256，再 JSON decode；partition 复用
  Phase-11A structure validator，并转换成 canonical typed `ParticipationSnapshot`；
- 每个 pair 只保留内部 typed baseline/challenge、axis、direction、invariant channel 和
  canonical baseline group/session；这些 key 不进入 aggregate report；
- 指标使用显式 numerator/denominator：overall、per-axis、target、invariant、coverage，
  tie 一律错误，tier matrix 包含全部 pair；
- invariant 指标比较完整 `observed/value/reason` typed output，不重新比较 raw snapshot；
- 六个相邻 contrast 固定 new-axis strict improvement 与 earlier-axis nonregression；
- complete-group bootstrap 按完整群 occurrence 展开全部 pair；层级 bootstrap 先抽群，
  再在该 occurrence 内抽 canonical baseline session，challenge 始终随 pair 保留；
- 两套 draw 在全部 condition、metric 和 contrast 间复用，percentile 使用
  `p*(n-1)` 线性插值；
- condition typed outputs 计算两次并 exact equality 后才执行一次 bootstrap；
- aggregate rate/interval/delta 只输出六位字符串和整数计数，不输出 raw unrounded
  values、IDs 或 per-case trace；
- canonical JSON 使用排序键、紧凑 separators、UTF-8、禁止 NaN、结尾换行；移除自身
  signature 字段后计算 SHA-256，并可 exact reload/reverify；
- `StudyRun` 构造时重新核对 result SHA-256、canonical signature、selection gate
  booleans、`selection_passed` 与 status，拒绝字节内容和对象字段互相矛盾的证据；
- `run_tracked_study()` 是唯一 tracked 入口，import 无执行/拟合/写入副作用；
- tracked runner 在读取 protocol、manifest 或任一 partition 前，用标准库解析 repository
  `.git/HEAD` 并要求 `source_commit` 精确等于当前 HEAD；格式正确但非当前提交的值固定以
  `source_commit_mismatch` 失败；
- 默认 CLI 返回 disabled，只有显式 `--execute --source-commit --output` 才运行；
- optional output 通过同目录 `O_EXCL|O_NOFOLLOW` 临时文件、`0600`、`fsync` 和
  `os.replace` 原子写入；valid gate failure 保留结果并返回 CLI 1。

### fail-closed final owner

新增 `qq_hermes_bridge/participation_risk_construct_final_study.py`。常量
`AUTHORITATIVE_SELECTION_RESULT_HASH` 保持 `None`，`evaluate_files()` 删除但不解析
所有路径参数，并在任何 final 探测前固定返回
`risk_construct_final_study:selection_unpinned`。成功路径尚不存在。

### 冻结协议测试的生命周期修正

原 Phase-11B protocol test 曾把“三个 future owner 当前不存在”作为当前工作树断言。
实现阶段开始后，该断言会因预期中的 owner 文件出现而失效，但这不代表 protocol 字节或
预注册内容发生变化。本阶段删除了这项 brittle current-filesystem absence assertion；
协议测试仍固定三个声明路径互异、protocol 不导入/执行 owner 以及 exact hash。Phase-11C
新测试单独验证三个 owner 已存在且职责分离。protocol artifact 本身未修改，SHA-256
保持不变。

## 测试与当前结果

新增：

- `tests/test_participation_risk_construct.py`；
- `tests/test_participation_risk_construct_study.py`；
- `tests/test_participation_risk_construct_final_study.py`。

覆盖精确公式/顺序、immutability、typed absence/unknown、R0–R6、tier 边界、bool/int
alias、nonfinite/out-of-range、pair denominator/tie、owner invariance、六 contrasts、gate
strict/tolerance comparator、group/session pair-preserving bootstrap、draw determinism/reuse、
percentile、strict pre-probe loader、hash-before-decode、snapshot conversion、aggregate privacy、
canonical signature/replay、optional atomic/private output、disabled CLI、valid failed CLI 1 和
selection-unpinned final pre-probe。

阶段完成前验证命令：

```bash
./venv/bin/python -m pytest -q \
  tests/test_participation_risk_construct.py \
  tests/test_participation_risk_construct_study.py \
  tests/test_participation_risk_construct_final_study.py \
  tests/test_participation_risk_construct_phase11b_protocol.py \
  tests/test_participation_risk_construct_fixture.py

./venv/bin/python -m compileall -q \
  qq_hermes_bridge/participation_risk_construct.py \
  qq_hermes_bridge/participation_risk_construct_study.py \
  qq_hermes_bridge/participation_risk_construct_final_study.py \
  tests/test_participation_risk_construct.py \
  tests/test_participation_risk_construct_study.py \
  tests/test_participation_risk_construct_final_study.py

python3 ./.trellis/scripts/task.py validate \
  07-19-participation-risk-construct-observability

git diff --check
```

Phase-11 focused 结果为 `64 passed in 1.89s`；加入 documentation consistency 后的组合复验
为 `70 passed in 1.82s`。`compileall` 通过；Trellis validate 通过，`implement.jsonl=9`、
`check.jsonl=6`；tracked 与 untracked 新文本的 whitespace/diff check 均无输出。六个冻结
文件的 SHA-256 逐一复算仍与协议一致，Phase-11A 六个 artifact、
Phase-10 owner/artifact、`bridge.py`、`runtime.py` 和 `participation.py` 的 scoped tracked
diff 均为 0。tracked selection 未执行，因此本记录不填写任何冻结 partition 指标或
result hash。

独立审查随后发现并修复三项证据完整性缺陷：tracked runner 原先只检查提交号格式而不
绑定当前 HEAD；gate helper 原先只检查 contrast 数量而不核对六个相邻 contrast 的
`earlier/later/new_axis/previous_axes` 固定拓扑；`StudyRun` 原先只检查字段外形而不验证
bytes/hash/signature/status 一致性。新增回归证明三类伪造都会在 tracked 输入读取前或
证据对象构造时失败。首次审查修复后的五文件 focused suite 为 `65 passed in 1.83s`；
随后增加真实 repository HEAD reader 对照回归，并排除 Phase-11A fixture suite，Phase-11C
三个 owner 测试与 protocol 守护组成的 final-safe focused 子集最终为
`52 passed in 0.50s`；加入 documentation consistency 后为 `58 passed in 0.64s`。

主会话随后完成 repository final-safe：`1823 passed in 100.78s`。该范围明确排除三个
职责就是打开历史 frozen final 的测试文件，并额外排除
`tests/test_participation_risk_construct_fixture.py`，以避免后实现阶段第三次读取 Phase-11A
calibration/selection/final 的冻结结构字节。Phase-11A fixture、测试和 artifact 已在独立
冻结提交中验证，本次 scoped diff 仍为 `0`；该排除不代表跳过 Phase-11C owner、protocol、
文档或其余 repository regression。本次 repository final-safe 没有运行 tracked study、
没有生成 condition/selection output，也没有访问 final evaluator。

需要保留一项审计偏差：独立审查会话和主会话各误运行了一次包含 Phase-11A fixture
regression 的 65-test 命令。该历史 suite 会读取 calibration、selection 与 final 的冻结
结构字节，但没有调用 Phase-11C measurement、R0–R6 condition、tracked runner 或 final
evaluator，也没有生成任何 tracked output。因此可以确认
`tracked_selection_executed=false`、`final_evaluator_accessed=false`，但不能再声称整个
后实现审查过程零结构字节读取。后续测试均排除该 fixture suite。

## 隐私、安全、可观测性与回滚

- 没有读取 `.env`、日志、groups、SQLite、真实 QQ 数据、prompt、回复、URL 或搜索证据；
- aggregate 输出只有固定 schema/version/status、条件/轴名、计数、六位 rate/interval、
  gate boolean 和 hash；
- 本阶段没有网络、模型、provider、OCR、OneBot/QQ、线程、子进程、runtime call 或写入；
- development 仅用于 loader/hash/schema 结构检查；其完整 numeric conditions 未执行；
- Phase-11C study owner 未读取 calibration、selection 或 final；但后实现独立审查与主
  会话各一次 Phase-11A fixture regression 读取了这三者的冻结结构字节，未执行测量；
- final evaluator 的 authoritative selection hash 仍为 `None`；
- 回滚删除三个 Phase-11C owner、三个新测试和本记录，并恢复 docs/spec/task meta；不存在
  数据库、配置、生产状态或 runtime migration。

## 已知限制与下一门禁

- 当前只证明协议实现与 invented/reduced fixtures 的机械正确性，不证明冻结 selection
  会通过；
- deterministic ordinal index 不是概率，也不是人类感知伤害标签；
- synthetic primitive 的构造有效性仍需真人标注、真实未见群、跨模型、shadow 和 opt-in
  在线研究；
- 实现提交必须先单独完成，随后才允许执行一次 tracked
  development/calibration/selection；
- tracked execution 无论通过或失败，都必须写新的独立 selection 记录并保留 exact result
  bytes/hash/signature；
- 只有 selection 12 项门禁全部通过并单独提交后，才可钉住 authoritative selection hash
  并在另一阶段实现/打开 final；失败则 final 继续 `selection_unpinned`。

本阶段实现提交：待主会话提交后回填。
