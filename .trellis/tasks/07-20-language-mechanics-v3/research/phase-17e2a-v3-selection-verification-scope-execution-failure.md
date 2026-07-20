# Phase-17E2A V3 selection verification-scope execution failure

## Failure decision

在 Phase-17E pure selection owner 的 invented-only 实现检查中，一条 broad repository pytest 命令使用了不完整
的 `--ignore` 列表。它明确排除了部分 v3 readers，但遗漏了
`tests/test_language_mechanics_v3_fixture_artifacts.py`，也没有完整排除旧 v1/v2 sealed readers。

该进程运行约 63 秒后被 main session 终止。Quiet pytest 可见最高进度为 `27%`，期间出现多个 `F`，但没有
显示最后执行的 test node。当前没有 durable test transcript 可以证明遗漏的 fixture artifact reader 尚未运行。

因此，本次命令保守分类为：

```text
failure_kind = incomplete_repository_safe_exclusion
possible_unauthorized_v3_selection_read = true
possible_unauthorized_v3_final_read = true
possible_old_v1_v2_sealed_reader_execution = true
selection_access_zero_for_session = not_proven
final_access_zero_for_session = not_proven
repository_safe_result = invalid_and_discarded
tracked_selection_attempt_started = false
phase17e_receipt_created = false
phase17e_result_or_failure_created = false
publisher_executed = false
tracked_selection_progression = blocked_pending_lifecycle_audit
```

“Possible”不是“已证明读取”，但 completion discipline 要求不确定证据按未达成处理。不得把缺少最后 node
输出解释为未读取。

## Invalid command

被终止的命令为：

```bash
./venv/bin/python -m pytest -q tests \
  --ignore=tests/test_language_realization_factorial_fixture.py \
  --ignore=tests/test_language_mechanics_v2_fixture.py \
  --ignore=tests/test_language_mechanics_v3_fixture.py \
  --ignore=tests/test_language_mechanics_v3_development_artifact.py \
  --ignore=tests/test_language_mechanics_v3_context_development_artifact.py \
  --ignore=tests/test_language_mechanics_v3_context_publication.py
```

该命令没有排除至少以下高风险类别：

- `tests/test_language_mechanics_v3_fixture_artifacts.py`：全分区 artifact reader；
- old v1/v2 selection/final result或artifact readers；
- Phase-17D context historical lifecycle tests；
- 其他不属于 Phase-17E pure-owner allowlist 的 evidence-phase readers。

本记录不进一步运行这些文件、不读取其 fixture，也不通过 stat/atime 猜测是否已经执行。

## Root cause

根因是用“逐个补 `--ignore` 的 broad suite”代替了 protocol 要求的 selection-safe allowlist。随着研究阶段增加，
reader集合不断扩展；负向 ignore list 漏一项就可能使 pytest collection/execution获得 future-partition能力。

这不是 pure owner mechanics、typed N/A、symmetry 或 source binding 的失败，而是 verification orchestration
失败。它仍然属于研究证据链，因为 reader capability 本身是 Phase-17E 的预注册变量。

## Observed boundary

能够确认：

- 新 pure owner source/focused tests 没有 fixed basename、filesystem或publisher能力；
- 当前 Phase-17E pure owner尚未提交、anchor/freeze不存在；
- Phase-17E publisher source、authorization manifest、receipt、result和failure均不存在；
- 没有运行 Phase-17E fixed CLI；
- protocol意义上的 tracked selection attempt没有 durable receipt，因此没有开始。

不能确认：

- broad process是否已经执行 v3 fixture artifact reader；
- selection/final logical read/hash/decode counts是否为零；
- old v1/v2 sealed reader是否已执行。

Source-level focused safety不能抵消session-level broad command的不确定访问。

## Evidence use

该 broad run 的所有 progress、pass、failure 和 elapsed time全部作废：

- 不计入 focused verification；
- 不计入 repository-safe；
- 不计入 selection/final zero-access evidence；
- 不用于提交或授权 publisher；
- 不用于论文效果或可信执行主张。

后续只允许引用“命令被终止且访问边界无法证明”这一 content-safe aggregate事实。

## Required correction

1. Pure owner implementation只运行显式 allowlist：新 focused test、py_compile、documentation consistency、
   Trellis validation和diff check；
2. 任何 repository-safe suite必须从已审核 allowlist生成，或完整列出所有 sealed/evidence readers并在运行前
   独立检查；
3. 不得用新的 broad run尝试证明旧 run没有读取；
4. 建立独立 lifecycle audit，决定当前 v3 selection/final identity是否仍可作为 tracked future partition；
5. 在 lifecycle decision前，publisher implementation、source freeze、authorization manifest、tracked selection和
   final全部禁止；
6. 若 zero-access无法获得强证据，必须放弃当前 future identity并建立新版本partition，不能事后放宽协议。

## Current authorization

本 failure record只授权：

- 对 uncommitted pure owner source/test做 invented-only independent review；
- 在保留本 failure 后提交或拒绝该纯代码实现；
- 创建独立 Phase-17E lifecycle decision/audit。

它不授权 pure-owner provenance freeze、publisher、authorization manifest、selection/final locator或任何 fixed
future read。
