# Phase-11F untouched synthetic final 评估器实现记录

## 阶段状态

本阶段依据已冻结的 Phase-11E 协议实现 Phase-11 final pinning、输入验证、R0–R6 final
评估、final-aware 门禁、canonical aggregate result 和私有原子输出。实现与单元测试已在
提交 `4e761de6345785ee16e2f9701d2e9eb28a5065bb` 中独立固定。

本阶段没有读取、hash、decode 或评估
`tests/fixtures/participation_risk_construct_final.json`，没有运行 tracked final CLI，
没有创建 `tests/fixtures/participation_risk_construct_final_result.json`。本记录中的 pass/fail
测试全部使用六轴 tiny in-memory matched pairs；文件安全测试只在 pytest `tmp_path` 下创建
假字节。当前准确状态是：`final_executed=false`、`final_accessed=false`、tracked final
result 不存在。

## 目标、假设与范围

阶段目标是在 untouched final 首次打开前完成一个可独立审查的 evaluator implementation：

1. 把已提交 selection evidence 的完整 SHA-256 固定为 authoritative gate；
2. 保证 source commit 与 repository HEAD 在任何研究输入 probe 前一致；
3. 依次验证 selection result、protocol、manifest，最后且仅最后允许 final owner 打开
   final bytes；
4. 复用冻结 measurement、R0–R6、六个相邻消融、12 项门禁和 pair-preserving bootstrap；
5. 用 final-aware 访问语义如实记录一次授权 final open，同时保持 Phase-10 和旁路访问为零；
6. 只生成 aggregate-only、canonical、signed、self-verifying、`0600` 原子结果。

待 tracked final 检验的假设未变：冻结六通道 measurement 是否在 untouched synthetic
partition 上保持 selection 中观察到的方向、覆盖、不变性和相邻消融增益。实现阶段不产生
该问题的实证答案。

范围明确排除真人伤害标签、概率校准、真实群泛化、模型/provider/search/OCR/QQ/runtime、
线程、网络、存储、`.env`、真实聊天和生产部署。`normative_harm_status` 继续只能是
`requires_human_label`，不能从 synthetic primitives 制造真人伤害结论。

## 冻结锚点与变量

- Phase-11D selection evidence commit：
  `0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63`；
- selection source implementation commit：
  `8094b7d3afca736d6b8a83c8efc76eacfea14262`；
- authoritative selection result SHA-256：
  `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`；
- selection replay signature：
  `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`；
- Phase-11B protocol SHA-256：
  `1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`；
- manifest SHA-256：
  `b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`；
- expected final input SHA-256：
  `2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939`；
- final bootstrap：`500` samples、`0.95` percentile interval；
- final seeds：complete group `20260807`、hierarchical nested session `20260808`；
- implementation 前回滚点：
  `ce70b0b91688a8d8ce8f6ace4c49d9142ca409a1`；
- Phase-11E protocol freeze commit：
  `acc7d8661c3a362c55ddc92ceff275a4e5213dde`。

R0–R6 条件、六个 adjacent contrast 和 12 个 gate 名称/顺序均未修改。final gate 11 保持
原名称 `phase10_and_final_access_count_equals_0`，但按预注册 final-aware 语义计算：必须恰好
一次 authorized final open、零 bypass final access、零 Phase-10 access，并且 condition
measurement 自身仍为零 final access。

## 实现变更

### Final owner

重写 `qq_hermes_bridge/participation_risk_construct_final_study.py`：

- 固定 authoritative selection hash、selection evidence/source commit、selection signature、
  protocol/manifest/final hashes、四个精确输入路径、预定结果路径和 final seeds；
- `evaluate_files()` 首先验证 source commit 格式和 repository HEAD，一致后才创建任何研究
  input path 或执行 stat/open/read/hash/decode；
- 输入顺序固定为 selection result → protocol → manifest → final；
- 每个输入只接受逐字相等的 repository-relative POSIX path，拒绝 Path object、绝对路径、
  别名和前缀变化；
- reader 使用 `lstat`、`O_NOFOLLOW`、`fstat` inode/device 对照、普通文件/大小检查、精确
  byte count、额外字节检查和完整 SHA-256；
- final bytes 一旦成功 `open`，access audit 立即记录 `final_accessed=true`，因此后续 hash、
  schema 或 assignment failure 也不会错误声称 final 未打开；
- selection verification 同时检查完整 artifact hash、canonical bytes、replay signature、
  exact selection source/protocol/manifest anchors、`selection_passed`、`selection_executed`、
  12/12 gates、`replay_verified=true`、`final_accessed=false` 和零 external/runtime counts；
- protocol/manifest 分别检查 schema、channel/condition/gate topology、final hash、bootstrap
  method/samples/confidence/seeds 和 assignment owner；
- final payload 复用 Phase-11A structure validator 与 Phase-11C typed snapshot/assignment
  semantics，再要求 `288 cases / 144 pairs / 12 groups / 36 sessions`；
- final condition output 先 exact replay，再复用 R0–R6 aggregate metrics、六相邻 contrast、
  500 次 complete-group/hierarchical-session draws 和 percentile intervals；
- result 包含 final partition counts/conditions/contrasts/bootstrap、12 gates、selection
  evidence、input hashes、final access audit、normative/forbidden/external/runtime/Phase-10
  counts，不包含 case/group/session/pair/speaker/text/URL/prompt/reply/feature trace；
- `FinalStudyRun` 在构造时重新验证 result hash、canonical signature、status/pass、gate set、
  condition order、六个 contrast topology、selection/input anchors 和 aggregate privacy；
- CLI 默认 disabled；只有显式 `--execute --source-commit --output` 才调用 tracked owner；
  pass/fail/input error 分别保留 exit `0/1/2`；
- tracked output 必须逐字等于预定路径
  `tests/fixtures/participation_risk_construct_final_result.json`；
- 写入复用私有同目录 `O_EXCL|O_NOFOLLOW` 临时文件、mode `0600`、完整写循环、`fsync` 和
  `os.replace`，拒绝 symlink、目录和 short write。

### 最小共享纯类型扩展

`qq_hermes_bridge/participation_risk_construct_study.py` 只做了一个 final-safe 扩展：

- 抽出 `partition_from_payload()`，让已经过 hash 验证的 in-memory payload 复用同一 schema、
  typed snapshot 和 assignment 转换；
- `StudyPartition` 的纯类型允许名称 `final`；
- selection owner 的 `PARTITION_SHA256`、`RELATIVE_PATHS`、`ALLOWED_PATHS` 和
  `load_partition()` 保持只包含 development/calibration/selection，final 仍不能经 selection
  study 的 path loader 访问。

这避免复制 100 余行 assignment 解析，又没有把 final 加入 selection 的 filesystem
allowlist。

### 回归调整

`tests/test_participation_risk_construct_selection_result.py` 原先固定“final owner 必须保持
unpinned”的生命周期状态。Phase-11D evidence 已提交且 Phase-11E 协议已冻结后，该断言
被更新为固定 authoritative hash，并验证 source mismatch 仍在任何研究 input probe 前失败。
selection artifact 字节、hash、signature 和所有 selection 指标没有修改。

## 测试与当前结果

新增/重写 final tests 覆盖：

- authoritative constants、exact paths、final seeds；
- source mismatch pre-probe；
- lexical path rejection before Path/hash；
- tmp-root no-follow reader 的 hash、symlink、access-truth failure；
- selection hash/canonical/signature/status/source/12-gate verification；
- selection → protocol → manifest → final 的精确读取顺序；
- final schema/assignment fixed errors；
- tiny six-axis in-memory pass 与 retained `final_failed`；
- final-aware exact-one-access gate；
- 六 contrast topology，而非只数数量；
- canonical signed result 和 `FinalStudyRun` forgery rejection；
- aggregate privacy forbidden-key/value probes；
- `0600` atomic output、symlink 和 short-write failure；
- CLI disabled、pass/fail/input exit contract；
- import inert 与无 runtime/model/provider/search/network dependency。

当前命令与结果：

```bash
./venv/bin/python -m pytest -q \
  tests/test_participation_risk_construct_final_study.py
```

独立审查前结果：`26 passed in 0.32s`。

```bash
./venv/bin/python -m pytest -q \
  tests/test_participation_risk_construct_final_study.py \
  tests/test_participation_risk_construct_selection_result.py \
  tests/test_participation_risk_construct_study.py
```

独立审查前结果：`61 passed in 0.77s`。

最终 final-safe focused 命令加入 measurement、Phase-11B protocol 与 documentation
consistency，并明确 deselect 唯一会读取真实 final bytes 的历史 five-artifact hash 用例：

```bash
./venv/bin/python -m pytest -q \
  tests/test_participation_risk_construct.py \
  tests/test_participation_risk_construct_study.py \
  tests/test_participation_risk_construct_final_study.py \
  tests/test_participation_risk_construct_selection_result.py \
  tests/test_participation_risk_construct_phase11b_protocol.py \
  tests/test_documentation_consistency.py \
  --deselect \
  tests/test_participation_risk_construct_phase11b_protocol.py::test_phase11a_anchor_and_five_frozen_artifact_hashes_are_exact
```

独立审查前结果：`87 passed, 1 deselected in 0.77s`。deselect 是 final-access boundary，
不是隐藏失败。

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/participation_risk_construct_study.py \
  qq_hermes_bridge/participation_risk_construct_final_study.py
```

结果：通过。

这些命令均未读取真实 Phase-11 final fixture。`py_compile`、task JSON decode、Trellis
validate（`implement=11`、`check=9`）、`git diff --check` 和 final result absence check 均
通过；Phase-11A partitions/manifest、Phase-11B protocol、selection artifact、measurement
core、Phase-10 owners、`bridge.py` 与 `runtime.py` 相对本阶段 rollback commit 的 scoped
diff 为零。

### 独立审查修复

独立 `trellis-check` 审查在不读取真实 final fixture 的条件下发现并修复两类证据完整性
缺陷：

1. final owner 已经成功打开 final 后，如果 canonical run 的后置自校验或 `0600` 原子写入
   失败，原异常没有携带当前 access audit，CLI 可能错误输出 `final_accessed=false`。现在
   final open 之后的全部 `FinalStudyError` 都会重新附着真实 audit；output short write、
   unsafe output 和内部 run-contract failure 均保留 `final_accessed=true`。
2. `FinalStudyRun` 原先虽然核对 bytes/hash/signature/status 和 gate 集合，但没有从公开聚合
   结果重新绑定 gate 11 与 authorized/bypass/Phase-10/condition access counts，也没有完整
   核对 selection replay signature、protocol commit、六个 contrast 的 prior-axis scope、
   rate 分母、tier matrix、R6 顶层计数和 gate 布尔语义。现在构造时会重新验证这些关系；
   重新签名但篡改 access count、anchor、delta、分母、计数或 gate 的结果仍固定以
   `run_contract` 拒绝。

审查还增加 oversized regular input、source mismatch 下 hash/JSON 禁止执行、tracked compose
固定 `500` samples/`20260807,20260808`、post-final failure access truth 和 forged aggregate
回归。更新后的结果为：final 单文件 `29 passed in 0.46s`；final+selection+study
`64 passed in 0.89s`；final-safe focused `90 passed, 1 deselected in 1.01s`。这些测试仍完全使用 `tmp_path`、已提交 selection/
protocol/manifest 或 tiny in-memory pairs，没有打开、hash 或 decode 真实 final fixture。

主会话随后运行 repository final-safe 回归：

```bash
./venv/bin/python -m pytest -q tests \
  --ignore tests/test_participation_final_fixture.py \
  --ignore tests/test_participation_final_study.py \
  --ignore tests/test_participation_probability_study.py \
  --ignore tests/test_participation_risk_construct_fixture.py \
  --deselect \
  tests/test_participation_risk_construct_phase11b_protocol.py::test_phase11a_anchor_and_five_frozen_artifact_hashes_are_exact
```

结果为 `1858 passed, 1 deselected in 91.89s`。这是一轮有明确排除边界的 repository
final-safe 回归，不是未作排除的全量测试。四个被排除文件分别会打开历史 final、执行
Phase-10 final 相关边界，或读取 Phase-11A 冻结 final 结构；另 deselect 的 protocol
five-artifact hash 用例也会读取真实 Phase-11 final fixture bytes。该命令没有运行 tracked
final，没有读取、hash 或 decode 真实 Phase-11 final，也没有创建 final result artifact；
`final_executed=false`、`final_accessed=false` 保持不变。

## 隐私、安全、可观测性与回滚

本阶段没有读取 `.env`、日志、groups、SQLite、真实 QQ 数据、prompt、reply、URL、搜索
证据或外部服务。没有 runtime import/call、model/provider/search/OCR/OneBot/QQ、网络、
线程、子进程或生产写入。只有 synthetic aggregate selection artifact 被只读用于验证
selection contract；真实 final 保持未打开。

access audit 区分：authorized final open、bypass final access 和 Phase-10 access。tracked
执行一旦打开 final，即使随后失败也必须把 `final_accessed=true` 带到固定 CLI error；不能
通过失败或删除结果恢复“untouched”叙述。

在 final 打开前，回滚只需恢复至
`ce70b0b91688a8d8ce8f6ace4c49d9142ca409a1`，并删除本记录；selection evidence 和
Phase-11E protocol 保持只读历史。没有数据库、配置、runtime state 或生产数据迁移。

## 已知限制与下一门禁

- 当前只证明 evaluator 忠实于 frozen protocol，并在 invented in-memory pairs 上具有正确
  mechanics；它不提供 untouched final 指标；
- final loader 的真实 success path 尚未执行；当前 `FINAL_ACCESSED` 仍为 `false`；
- synthetic construct 即使 final 通过，也不是人类伤害、概率、自然 prevalence、跨群或
  部署证据；
- Phase-11C 的两次结构 fixture 读取偏差继续保留，不能改写为整个流程从未读取 final
  structure bytes；但本 Phase-11F implementation owner 尚未打开 final；
- implementation 必须先单独提交并接受独立审查；相关工作树必须无未提交修改；
- 此后只允许一次精确 tracked command。无论 pass、gate fail 或 final probe 后 input fail，
  都必须保留 aggregate evidence 并另写独立结果记录，禁止根据 final 修改 fixture、公式、
  gate、seed、selection artifact 或 evaluator 后重跑。

进入 tracked final 前还需：focused/repository final-safe、compile、Trellis validate、diff、
artifact immutability 和独立审查全部通过，并把 implementation commit 填入唯一命令。

Phase-11F implementation commit：
`4e761de6345785ee16e2f9701d2e9eb28a5065bb`。
