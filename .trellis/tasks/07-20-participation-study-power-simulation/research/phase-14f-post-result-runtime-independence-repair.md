# Phase-14F Retained Result 后的运行时独立性修复

## 阶段定位

Phase-14E unique artifact 生成后，第一次全仓回归得到：

```text
1 failed, 2066 passed in 107.13s
```

失败项：
`tests/test_runtime_independence.py::test_runtime_has_no_hermes_process_or_session_access`。

原因是 Phase-14D wrapper 为执行前检查 source cleanliness 与 commit ancestry 导入了 Python
`subprocess` 并调用 `git status`/`git merge-base`。项目的全包硬约束禁止 `qq_hermes_bridge/*.py`
导入外部进程接口，以保证 qq-hermes 与 Hermes/CLI/session 完全独立。

该问题没有改变唯一仿真的 P0～P6 生成、随机数、统计、nested/outer artifact 或 hash，但属于必须
修复的集成回归。Artifact 不得重跑或替换。

## 修复内容

`participation_power_rehearsal.py` 移除 `subprocess`，改为 standard-library 文件级 Git 验证：

1. 读取 `.git/HEAD`、loose ref 或 `packed-refs` 获得 HEAD；
2. 使用 `zlib` 解压 loose Git commit/tree/blob object；
3. 解析 commit 的 tree/parent；
4. 解析二进制 tree entry，定位 core/wrapper 在 HEAD 中的 blob；
5. 用 Git blob SHA-1 公式比较工作区精确 bytes；
6. 要求 source-bound 文件为 regular、single-link；
7. 从 HEAD 沿 parent graph 遍历，证明 Phase-14A～D anchors 可达。

整个包不再导入 subprocess，也不调用 Git executable。

## Fail-closed 边界

当前 tracked run 的 commit objects 均为 loose objects。若未来 checkout 只保留 packfile、对象缺失、
tree 格式异常、source hardlink/symlink 或 bytes 不同，检查固定失败为
`source_commit_repository/source_worktree_dirty`，不会降级到 subprocess 或跳过验证。

因为 unique tracked result 已经生成，后续 result regression 不调用这些 repository probes；它只按
retained bytes/hash 重建 outer/nested contracts。

## Artifact 不变性

修复前后固定 artifact：

- SHA-256：
  `1c84b52aa2c2080a526f50654b2115d9f7dfcdb6f2711e7600cf5a546af7727e`；
- mode/size/link：`0600 / 73584 / 1`；
- nested SHA-256：
  `cf8eef629ec791fe5836832369300f511a5157c82d530790fab6a2b5e81937c8`。

没有调用 canonical owner、tracked runner 或 writer，没有生成第二个 artifact。

## 验证

修复后定向 suite：

```text
52 passed in 1.34s
```

包含：

- 24 core tests；
- 18 wrapper tests；
- 7 retained-result tests；
- 3 runtime-independence tests。

完整 repository suite 修复后结果：

```text
2067 passed in 106.63s
```

原唯一失败已消失。

## 已知限制

- 当前 pure Git reader 只读取 loose commit/tree/blob objects；遇到 packed-only objects 会 fail closed；
- 这是 repository provenance gate，不是 Git 实现替代品；
- SHA-1 在这里用于匹配 Git 自身 blob identity，不作为安全签名；
- retained artifact 仍属于 invented planning evidence，不受该集成修复升级为真人证据。
