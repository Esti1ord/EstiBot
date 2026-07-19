# Phase-14C 唯一 tracked 完整群功效仿真协议

## 阶段定位

本阶段在执行完整 P0～P6 canonical simulation 之前，冻结 source-bound tracked wrapper、唯一命令、
固定输出和解释规则。它不执行仿真、不创建 result artifact，也不修改 Phase-14A 的条件、群数、
400 replicates、300 group-bootstrap draws、seeds 或推进门禁。

上游锚点：

- Phase-14A protocol：`91be4be6bc00ce021831cd45d5912a21806187b8`；
- Phase-14B implementation/source：`e197963b9e471cc70779c1d6f89eafb831b53868`。

Phase-14B 已公开一次开发性能探针：P0、20 groups、20 replicates、30 draws，输出 power `0.5`。
它不是 tracked evidence，但构成先验查看，必须在最终论文/记录中保留；不得据此修改 canonical
协议。

## 唯一研究问题

在已经冻结的 P0～P6 invented assumptions 下，完整群数量从 4 增至 20 时，各 condition 的联合
推进 power 如何变化；P5 always-silent、P4 recall erosion 和 P6 null 是否按预注册门禁被阻断；
是否有 condition 达到 0.80 planning threshold？

结果仍然只是 invented planning sensitivity，不是 pilot-derived power、真实样本量、真人效果或
研究授权。

## Wrapper ownership

新增独立模块：

```text
qq_hermes_bridge/participation_power_rehearsal.py
```

Core `participation_power.py` 继续保持 `CANONICAL_REHEARSAL_AUTHORIZED=false`，其 CLI 不得被解锁。
Wrapper 是唯一 tracked success owner，必须：

1. 验证调用方提供的 40 字符 source commit；
2. 在任何 output stat/read/write 前验证当前 repository HEAD 等于 source commit；
3. 固定 Phase-14A 和 Phase-14B commit anchors；
4. 无参数调用 canonical `run_invented_power_rehearsal()`；
5. 拒绝 protocol/scenario/seed/group-count/replicate/bootstrap override；
6. 保留完整 nested canonical bytes、nested SHA-256、nested replay signature 和 byte count；
7. 建立外层 source-bound canonical envelope；
8. 只写固定 repository-relative private output；
9. 结果普通文件、非 symlink、单链接、mode `0600`；
10. default CLI inert，只有 `--execute --source-commit <exact>` 可进入成功路径。

## 固定输出

```text
tests/fixtures/participation_power_invented_rehearsal_result.json
```

Wrapper 不接受其他 output。执行前该文件必须不存在。Source、protocol、wrapper implementation 和
tracked-source anchor 必须先分别提交。唯一执行后，不得通过覆盖或第二个 artifact 重新选择结果。

## 外层 evidence schema

外层只包含：

- schema/status/evidence kind；
- source commit、Phase-14A protocol commit、Phase-14B implementation commit、Phase-14C protocol
  commit 和 Phase-14D wrapper commit；
- `tracked_rehearsal_executed=true`；
- nested result 的完整 aggregate、byte count、SHA-256 和 replay signature；
- condition/gate/group order；
- 每个 condition recommendation 的 typed status/group count；
- `mechanical_gates_passed`、nested/outer exact replay 和 aggregate privacy；
- real-pilot/human-study/runtime false；
- filesystem research input/external/runtime/network/model/search/QQ zero；
- outer replay signature。

不得包含 per-replicate、per-group trace、真实 token、聊天、prompt、reply、URL、路径、环境值或
系统信息。固定 output path 不进入 artifact 字段。

## 固定命令

Wrapper implementation 和 source anchor 提交后，唯一 tracked 命令为：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_power_rehearsal \
  --execute \
  --source-commit <TRACKED_SOURCE_COMMIT>
```

不设置额外随机种子、timeout override、并行 worker、group subset、condition subset 或 output。

## 运行资源边界

完整 canonical 约包含：

- 2,800 condition × group-count simulated datasets；
- 840,000 complete-group bootstrap draws；
- 约 6,384 万次整群抽样累积；
- 约 2,043 万 simulated windows。

允许唯一命令运行数分钟。主线程必须周期性轮询并向用户更新，不得因耗时中止后修改协议重跑。
进程异常、资源失败或 gate failure 都作为唯一结果保留；只有未进入 canonical owner 的 pre-probe
失败可以在修复 wrapper 后重新尝试。

## 结果解释

### 若 mechanical gates passed

只能主张：冻结仿真在 invented P0～P6 下完成，安全/负面对照和证据门禁按协议成立。各 condition
的 power 和 recommendation 只能作为未来 pilot 后重新估参的规划敏感性参考。

### 若 P0 recommendation 为数值 group count

只能写成“在 P0 invented assumptions 下，首个达到 joint power 0.80 的完整群数”。不能写成真实
研究最低样本量，也不能授权招募。

### 若 P0 为 `not_reached`

这是合法负结果：在最多 20 groups 的 P0 invented design 下未达到规划阈值。不得扩展 grid、改变
effect/ICC/seed/gate 后覆盖结果。后续只能在真实 pilot 提供参数后建立全新版本的预注册仿真。

### 若 mechanical gates failed

保留 artifact 和失败原因。不能把部分 condition 或有利 group count 单独改名为结果。

## Phase-14D implementation tests

Wrapper tests必须覆盖：

- exact commits/output/condition/gate/group order；
- default CLI inert；
- source validation before output probe；
- wrong/dirty/non-HEAD source failure；
- fixed output and absent-before-run contract；
- protocol/scenario override impossible；
- complete nested bytes/hash/signature binding；
- outer synchronized re-sign forgery rejection；
- recommendation extraction exactness；
- private `0600` symlink/hardlink/short-write safety；
- false/zero fields；
- import isolation；
- tests不得调用 full canonical success owner或创建 tracked artifact。

## 执行前提交序列

1. 提交本 Phase-14C protocol；
2. 实现 wrapper/tests/Phase-14D record，但不执行；
3. 独立检查并提交 wrapper implementation；
4. 回填 Phase-14C/14D commit constants并提交 tracked source anchor；
5. 确认固定 result 不存在、工作区只有无关用户改动；
6. 运行唯一 tracked 命令一次；
7. 立即记录完整 bytes/hash/signature/status/power/recommendation；
8. 新增只读 result regression，禁止再次调用 tracked runner。

Phase-14C protocol freeze commit：
`72342149534308d9e276f1de117a68f73512afce`。
