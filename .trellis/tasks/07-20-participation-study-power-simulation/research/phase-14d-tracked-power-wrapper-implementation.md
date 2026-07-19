# Phase-14D Source-bound 功效仿真 Wrapper 实现

## 阶段定位

本阶段实现 Phase-14C 已冻结的 tracked evidence wrapper 和对抗测试，但不执行 full canonical
P0～P6，不创建固定 result artifact。Core `participation_power.py` 的 CLI 继续保持锁死。

锚点：

- Phase-14A protocol：`91be4be6bc00ce021831cd45d5912a21806187b8`；
- Phase-14B implementation：`e197963b9e471cc70779c1d6f89eafb831b53868`；
- Phase-14C tracked protocol：`72342149534308d9e276f1de117a68f73512afce`。

## 实现内容

新增：

- `qq_hermes_bridge/participation_power_rehearsal.py`；
- `tests/test_participation_power_rehearsal.py`。

Wrapper 固定：

- Phase-14A/B/C commit anchors；
- P0～P6、12 gate 和 `[4,6,8,10,12,16,20]` 顺序；
- `tests/fixtures/participation_power_invented_rehearsal_result.json`；
- outer schema、domain-separated signature、false/zero fields；
- default CLI inert 与 `--execute --source-commit` 唯一路径。

## Source-before-output 顺序

`run_tracked_power_rehearsal()` 的顺序为：

1. lexical source commit 验证；
2. 直接读取 repository `.git/HEAD`/loose ref/packed ref；
3. source 与 HEAD 精确比较；
4. 检查 Phase-14D implementation commit 已回填；
5. 检查 Phase-14A～14D commit anchors 均为当前 HEAD 的祖先；
6. 检查 core 与 wrapper 两个 source-bound 执行文件相对 HEAD 无 tracked/untracked 修改；
7. 之后才构造固定 output `Path` 并检查是否已存在；
8. 无参数调用 canonical nested owner一次；
9. 构造 outer envelope并写入 private artifact。

测试用失败探针证明 source mismatch、wrapper unpinned、commit-anchor mismatch 和 dirty source
均不会进入 nested simulation、固定 output probe 或 writer。

## Nested 与 outer self-check

Outer 保留完整 nested aggregate、nested bytes/hash/signature/byte count。构造时 canonical core 只
执行一次；`PowerTrackedRun` 随后从 retained nested bytes 重建 `PowerPlanningRun`，验证完整 protocol、
conditions、派生统计、recommendation 和 gates，而不第二次运行 2,800 datasets。

Outer 另固定 source/phase commits、condition/gate/group order、recommendation 摘要、tracked flag、
false/zero fields、privacy 和 outer signature。同步重签但修改 recommendation 的 artifact 被拒绝。
Outer `mechanical_gates_passed` 必须与 nested 同名字段完全一致；nested
`exact_replay_verified` 必须为精确布尔 true，schema version 不接受 bool-as-int。

## 固定输出安全

- output 已存在或为 symlink 时 fail closed；
- 复用已审查的 private atomic writer；
- writer 拒绝 hardlink、symlinked parent 和 short write；
- 新文件 mode `0600`；
- 测试在 `tmp_path` 中验证单链接、固定相对路径和 retained result 不覆盖；
- repository 固定 result 仍不存在。

## Tests

Wrapper focused：`18 passed`。

与 core focused 合并：`42 passed`。

覆盖：

- exact commits/orders/output；
- 不调用 full simulation 的 fake canonical nested aggregate；
- complete nested binding；
- synchronized re-sign rejection；
- source mismatch before nested/output；
- unpinned wrapper failure；
- commit-anchor ancestry 与 dirty-source pre-output failure；
- canonical nested owner exactly once；
- outer/nested gate binding、nested exact-replay binding 与 exact scalar type；
- pinned temp-path success、`0600`、single link；
- existing regular/symlink/hardlink result refusal、symlinked-parent 与 short-write refusal；
- default/invalid CLI inert；
- import 不创建固定 result；
- runtime/external import isolation。

Compile、Trellis、JSON 和 diff checks 在提交前执行。

## 当前锁定状态

`PHASE14D_IMPLEMENTATION_COMMIT` 当前为 40 个零，因此真实 tracked success path 必然返回
`wrapper_unpinned`。实现与独立检查提交后，必须把该常量回填为精确 implementation commit 并形成
新的 tracked source commit；只有该 source HEAD 可以执行唯一命令。

## 已知限制

- Wrapper hash/signature 是完整性与 provenance，不是有密钥身份认证；
- Outer self-check 不重新执行 canonical simulator，避免把一次 tracked run变为重复计算；
- 完全同步修改 nested aggregate、所有派生字段与两层无密钥 signature 的恶意重签，仍需依赖
  tracked source execution流程和后续 retained-result 完整 bytes/hash pin 防御；
- Result regression 后续应固定完整 bytes/hash，并在 runner/HEAD/writer/CLI failure probes 下重建；
- 本阶段没有 power curve、recommendation 或真人证据。

Phase-14D implementation commit 在提交后回填。
