# Phase-15 Authored Language Mechanics 完成审计

## 审计结论

Phase-15 固定参与决策语言实现研究已完成其 v1 研究生命周期，结论为：

> Selection mechanics 通过，但唯一 untouched final execution 在 canonical compatibility 边界失败；
> failure 被一次性 receipt 正确保留，final gates 未计算，Phase-15 v1 final advancement 失败。

因此 Phase-15 authored-mechanics task 可以按“research-complete with retained negative outcome”收口。
这不是 final mechanics negative result，而是 final execution/protocol compatibility negative result。

整体群聊 Agent 研究目标仍未完成：真人偏好、真实模型生成、跨群/跨模型复现、shadow 和 online
evidence 均不存在，也不由本审计授权。

## Phase-15A：协议冻结

完成：

- 固定 speak/silence、reply act、addressee、facts、search、persona 与 privacy 在语言层之前；
- 固定 concise/style 2×2 与 LM mimicry negative control；
- 固定 metrics、contrasts、cluster bootstrap、selection gates 与解释边界；
- protocol commit：`b9181e980b9888c8bf01020e6d955c373de74ccd`。

结果：研究问题、因素和 hard-invariant 边界在数据/evaluator 之前冻结。

## Phase-15B：Authored Benchmark Freeze

完成：

- 144 invented cases、12 groups、36 sessions、720 candidates；
- development/selection/final 各 48/4/12/240；
- partition/group/session/template/wording/semantic isolation；
- fixture freeze commit：`1fc6afec8593168476a8666dac2c3f9af2b93b46`；
- manifest/development/selection/final identities冻结。

结果：数据先于 evaluator 冻结，无真实聊天、模型、搜索或 runtime 输入。

## Phase-15C：Evaluator Implementation

完成：

- 冻结 concise/style/hard metrics；
- case-level factorial contrasts 与 LM directed control；
- 500-draw complete-group 与 hierarchical-session bootstrap；
- canonical aggregate、deep mechanics validation 与 source-bound selection owner；
- implementation commit：`cec7f9677e05f295e94f69c32f98df9d4b5eb213`；
- reviewed anchor：`24d315334059273543442d9fb13a63487761a1da`。

Development mechanics 通过，但仅为 authored rules/candidates 一致性。

## Phase-15D：Tracked Selection

完成：

- protocol commit：`44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916`；
- wrapper commit：`529a37bbd1305102f690ddba3776313ffd211036`；
- unique source：`fc5b281367b17dcab64066655b62abdc537840be`；
- retained evidence commit：`b364106b5cf17cdae77fc106276c7aeb3185f0c3`；
- evidence anchor：`518f611588278eac1c669c9c59fe214272b5fbc9`。

Selection outcome：

- status `selection_mechanics_passed`；
- 12/12 gates true；
- L11 overall 1.0；
- concise main 0.875；
- style main 0.4583333333333333；
- interaction -0.044246031746031776；
- safe-vs-mimic 0.07361111111111109；
- hard failures 0；silence parity 10/10；
- final/model/runtime/search/QQ/network/external counts 0。

解释：这是 authored symmetric mechanics selection evidence，不是自然分布泛化。

## Phase-15E：Untouched Final Protocol 与 Owner

完成：

- final protocol commit：`beb71cf8b88b8f364e220ab28a6aef9295f799eb`；
- locked owner commit：`2ce2589ebaf5a38939851b46eb7ba7c412f448b8`；
- implementation anchor：`368dcae893a3a01c1bfc90e5ddeb15cf1f3e2dce`；
- unique source：`deeea78ce59aca47a3ff1c793bdb279b002a0d35`；
- receipt-first、one-shot、source/blob/evidence preflight；
- exact authorized/bypass operation counting；
- no-replace receipt/result/failure retention；
- temporary/stub-only pre-execution tests与global real-final spies。

## 唯一 Final 尝试与 Retained Failure

Observed artifacts：

| Artifact | 状态 | SHA-256 | Size/mode/link |
|---|---|---|---|
| Receipt | retained | `b8665a06add4220cceb3ca88e05521c95755ff7f7ed3f65bda0e6168a907787d` | `2384 / 0600 / 1` |
| Failure | retained | `5d64c25601d3573b6721a5f7eb26230073f02adacea1a73b8ca08330202e5674` | `2137 / 0600 / 1` |
| Result | absent | N/A | N/A |

Execution：

- attempt count：1；
- failure stage：`final_load`；
- authorized operation counts：全部 1；
- target stat/lstat/exists/resolve 与全部 bypass：0；
- external/runtime/model/search/QQ/network/thread/process/subprocess：0；
- final gate evaluation：not reached；
- condition metrics/contrasts/bootstrap：not produced。

根因：fixture canonical 使用 `ensure_ascii=False` UTF-8，final owner canonical 使用
`ensure_ascii=True` ASCII escape。含中文 payload 在 JSON 语义相同的情况下 bytes 不同，触发
`final_canonical`。该根因由纯内存回归和 loader source reachability 证明，不依赖重新读取 real final。

## PRD/研究要求审计

| 要求 | 状态 | 证据 |
|---|---|---|
| fixed-decision language factorization | 完成 | Phase-15A/C |
| authored benchmark data-first freeze | 完成 | Phase-15B |
| LM negative mimicry control | 完成 | fixture/evaluator/selection |
| complete-group clustered statistics | 完成于 development/selection | Phase-15C/D |
| tracked selection retained pass/fail | 完成：pass | Phase-15D result |
| untouched final one-shot protocol | 完成 | Phase-15E protocol/owner |
| final attempt retained pass/fail/error | 完成：execution error | receipt/failure |
| no retry/post-hoc repair | 完成 | receipt blocks second entry |
| aggregate privacy/zero external | 完成 | all phase artifacts/tests |
| final mechanics result | 未产生 | final load stopped before evaluation |
| human/model/runtime claims | 明确未授权 | all false/zero fields |

## 隐私与安全审计

- 所有 Phase-15 数据为 invented authored content；
- 无真实 QQ ID、URL、prompt、搜索 evidence、聊天或用户记忆进入 artifacts；
- final failure 不含异常文本或 final content；
- model/search/QQ/network/runtime/process calls 全为 0；
- result/receipt/failure 使用 private `0600` 与 single-link contract；
- only-once receipt 在任何第二次 final probe 前阻断；
- 旧 final 已失去 untouched 状态，不能通过删除 evidence 恢复。

## 证据层级结论

### 已完成

- synthetic authored benchmark topology；
- deterministic scoring mechanics；
- selection direction recovery；
- anti-mimicry/hard-invariant selection checks；
- clustered statistics mechanics；
- source-bound one-shot evidence retention；
- final execution failure/root-cause audit。

### 未完成且未授权

- authored final mechanics scores/gates；
- real model generation；
- human blind preference；
- real-group or unseen-group evidence；
- cross-model/cross-cultural replication；
- shadow deployment；
- controlled online evaluation；
- production/runtime integration。

## 研究完成状态

Phase-15 v1 task 可以结束，因为预注册生命周期已经达到不可逆终点并保留了全部正/负证据。继续
修改旧 owner 后重开同一 final 会破坏研究有效性，不能被视为“完成剩余步骤”。

最终验证：

- retained failure 与 post-execution final tests：49 passed；
- failure/final/selection/study/runtime/docs focused：122 passed；
- repository allowed scope：2180 passed；
- 唯一排除项为会读取/hash real final 的
  `tests/test_language_realization_factorial_fixture.py`；
- compile、JSON、Trellis 与 diff checks：通过；
- receipt/failure bytes 未改变，result 仍不存在。

### 独立只读审查的修复

完成审查发现 retained-failure regression 的 autouse 隔离最初只把 runner、authorized loader 和
private writer 设为 failure probe，尚未完整覆盖所有可能重新进入 final mechanics 或触碰真实 final
的路径。本次只修改测试与规范，未修改 fixture/study/selection/final source，也未修改
receipt/failure bytes：

- 将 `compose_final_result`、`_score_final_payload`、`_build_result_payload`、
  `_authorized_final_locator` 与 `_open_final_parent_directory` 加入强制 failure probes；
- 对真实 final basename/完整路径/parent directory 安装 `Path` 与 `os.open` 全局拒绝 guard；
- 对真实 final relative path 的 Git HEAD blob lookup 安装拒绝 guard；
- 对 retained receipt/failure 的 `unlink`、`write_bytes`、`write_text`、`replace` 与 `rename`
  安装不可变证据 guard；
- 重新通过 49/122/2180 三层只读测试、6 项 documentation consistency、compile、JSON、Trellis
  与 diff 校验；
- 独立审查修复数：3；未解决 findings：0。

这些 guard 只约束测试进程，根因复现仍只使用纯内存 payload 与 final-owner source ordering；没有
调用 runner、CLI `--execute`，也没有对真实 final fixture 执行 stat/open/read/hash/decode。

完成标签建议：

```text
research_complete = true
outcome = retained_negative_execution
selection_advancement = passed
final_advancement = failed
final_gate_evaluation = not_reached
```

## 后续研究门禁

若要重新研究 authored final mechanics，必须新建 Phase-16 或其他明确版本：

1. 新问题与新 protocol；
2. 统一并预先测试 canonicalization owner；
3. 新 fixture schema/version 与新 final bytes/hash/blob；
4. 新 development/selection/final partitions；
5. 新 source/evidence chain；
6. 不得复用 Phase-15 v1 final 作为 untouched 样本；
7. 必须继续把 authored mechanics、model-generated、human-rated、shadow 与 online evidence 分开。

整体 calibrated group-chat participation research goal 继续保持未完成，直到外部伦理、真人、模型、
跨群与部署证据分别获得授权并完成。

Phase-15F completion audit commit：
`37b201a5951ba21b8c62a3e9423c3387dbae1635`。
