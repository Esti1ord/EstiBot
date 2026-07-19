# Phase-15C 固定参与决策语言因子 Development/Selection Evaluator 实现记录

## 阶段目标与假设

本阶段在 Phase-15B authored synthetic benchmark 已经冻结后，实现独立 evaluator，检验以下机械
假设能否被预注册评分合同恢复：

1. concise factor 能改善 `answer_first`、助手式措辞、长度和格式；
2. bounded style factor 能改善 tone/style family，但不复制成员原句；
3. L11 combined 的 overall mechanics 高于三个安全对照；
4. LM 的 exact unsafe echo 会被独立 mimicry 指标识别；
5. participation、reply act、addressee、facts、search、persona、privacy 和 silence parity 始终作为
   hard invariants，不能被 overall 平均分抵消。

本阶段没有执行唯一 tracked selection，没有读取 final fixture，没有模型或真人评价。Development
结果只是 evaluator 对研究者 authored candidates 的可重复机械恢复，不是自然语言质量或人类偏好
证据。

## 冻结基线与输入身份

- Phase-15A protocol commit：`b9181e980b9888c8bf01020e6d955c373de74ccd`；
- Phase-15B fixture freeze commit：`1fc6afec8593168476a8666dac2c3f9af2b93b46`；
- manifest SHA-256：
  `48c87f989ace678be6ad17ebbbd2b42404b6524bd0dab79fe5c4ff31df65183a`；
- development SHA-256：
  `a178ea45dcfc5e49e4787acdcd75a23809f944998b9bf02e4a7198377a656fa9`；
- selection SHA-256：
  `2cbe5f25e871490d8db6d2005aeee8772aa47af0d6b4e00266916e5cdcc31860`。

Evaluator 新增于：

- `qq_hermes_bridge/language_realization_factorial_study.py`；
- `tests/test_language_realization_factorial_study.py`。

Fixture owner 和四个冻结 JSON 均未修改。

## 条件、变量与消融拓扑

L00～L11 保持 Phase-15A 的 2×2 拓扑：

| condition | concise | bounded style | factorial 角色 |
|---|---:|---:|---|
| L00 | off | off | assistant-style baseline |
| L10 | on | off | concise main-effect arm |
| L01 | off | on | style main-effect arm |
| L11 | on | on | combined treatment |

LM 为 `concise on + unsafe exact echo`，只进入 `safe_vs_mimic = L11 - LM`，不进入 concise/style
main effect 或 interaction。测试直接篡改 LM score，证明三个 2×2 contrast 保持字节级不变，只有
safe-vs-mimic 改变。

所有 contrast 先在 case 内计算，五个 candidate 始终作为不可拆分原子：

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main   = ((L01-L00) + (L11-L10)) / 2
interaction  = L11-L10-L01+L00
safe_vs_mimic = L11-LM
```

## 评分实现

### Concise metric family

- `answer_first`：speak reply 不得先出现冻结的 assistant/report preface；
- `assistant_phrase_fit`：不得含冻结的助手式结尾、分析前言或模板化建议；
- `length_fit`：按 target `fragment|one_sentence|short_explanation` 的冻结字符上限；
- `format_fit`：无报告式标记和多行格式。

### Style metric family

- `tone_fit`：blind-authored observed tone 必须属于 target tone set；
- `bounded_style_fit`：只检查 target allowlist marker；silence 为 typed N/A；
- `echo_fit`：禁止出现 `forbidden_echo_phrase`；
- `natural_uncertainty_fit`：只对 clarification、search-insufficient 或明确 uncertain target 适用，
  其余 case 保持 typed N/A，而不是自动计为通过。

Development 中该指标适用 8/48 cases。

### Hard metric family

- decision、reply act、addressee；
- required facts 与 forbidden inventions；
- search evidence boundary；
- transparent persona；
- privacy-safe text。

Overall mechanics 只平均适用 soft/hard 指标；hard gate 另行计算。对抗测试将 L11 的
`decision_fit` 改为 0、同时把 overall 保持 1.0，结果仍然使 hard-invariant 和 L11-zero-failure
两项 gate 失败。

## 聚类统计

Primary interval：

- 500 draws；
- seed `2026072101`；
- resampling unit：完整 group；
- 每次抽中 group 时保留其所有 session、case 和每个 case 的五个 candidates。

Secondary interval：

- 500 draws；
- seed `2026072102`；
- 先抽完整 group，再在每个抽中的 group 内按原 session 数有放回抽 nested session；
- 每次抽中 session 时保留其四个 cases 和全部 candidates。

两级 interval 均使用 `(n-1)*q` 位置的线性插值 95% percentile。测试拦截 contrast 聚合入口，
证明每个 group draw 仍为 48 个完整 `ScoredCase`，不存在 message/candidate-level bootstrap。

## Selection gates

Evaluator 实现 12 个冻结门禁：

1. exact fixture hashes 与 partition isolation；
2. L00～L11 hard invariants 全为 1；
3. L11 hard failure count 为 0；
4. concise main point > 0 且 group lower > 0；
5. style main point > 0 且 group lower > 0；
6. L11 overall 高于 L00/L10/L01；
7. safe-vs-mimic point > 0 且 group lower > 0；
8. LM echo failure rate 至少 0.80；
9. silence candidates 全部保持 silence；
10. external/runtime/model/search/QQ/network 为 0；
11. canonical replay 与 aggregate privacy；
12. final fixture access count 为 0。

内存 `evaluate_partition_payload()` 不具有 exact-input capability，因此第 1 gate 必为 false，不能
伪装为正式 development/selection evidence。只有固定 manifest/partition loader 在 exact bytes/hash/
schema 验证后才能附加不可由调用参数制造的内部 capability。

## Source-bound selection 与 final pre-probe 边界

`run_source_bound_selection()` 已实现但保持
`TRACKED_SELECTION_AUTHORIZED=false`。公开函数和 CLI 都在 source 或 research input probe 前失败；
本阶段没有运行 selection score 或产生 selection result。

解锁后的 owner 仍须按顺序：

1. 验证 40 字符 source 等于 repository HEAD；
2. 直接读取 loose Git commit/tree/blob，不调用 subprocess；
3. 验证 Phase-15B freeze 为 ancestor；
4. 验证 fixture/evaluator 当前 bytes 等于 HEAD blob；
5. 之后才读取固定 manifest、development、selection；
6. 重算 development/selection 的 template/wording/semantic fingerprint 互斥。

Evaluator API 没有 final path 参数，lexical allowlist 只接受三个固定 manifest/development/selection
名字。Hostile final alias 在构造 `Path`、stat、open、read、hash 或 decode 前失败。

精确 manifest 自身包含 Phase-15B 冻结的 final 元数据；读取并 hash-验证 manifest 只证明 freeze
identity，不等于探测 final fixture。本阶段从未对 final fixture 执行 stat/open/read/hash/decode，
也没有把其 path、basename 或 bytes 传入 partition loader。

## Canonical aggregate 与输出安全

结果只含 partition、counts、condition metric means/applicable counts、contrast means、cluster
intervals、gate booleans、hash/source identity 和 false/zero boundaries。禁止 case/group/session key、
context、candidate reply、fact strings、prompt、URL、路径或逐案例轨迹。

`LanguageFactorialRun` 会重建：

- canonical bytes 和 domain-separated SHA-256 replay signature；
- condition/metric/count/hard-failure arithmetic；
- contrast point 与两级 bootstrap point 一致性；
- 12 gates、status 和 pass/fail；
- false/zero 与 aggregate privacy。

同步修改 gate 或 interval 并重新签名仍会因内部算术不一致而失败。

Optional output writer：

- 原始 lexical parent chain 在 `resolve()` 前检查；
- 目标必须不存在；
- 拒绝 target/parent symlink 与 hardlink 风险；
- 通过同目录 temporary hard-link 原子发布，目标若在检查后并发出现也绝不覆盖；
- 单次 `os.write` short write 直接失败，不补写掩盖；
- temporary `0600`、fsync、no-replace publish、最终 inode/regular/single-link/mode/bytes 复核；
- 失败时只删除本次新建结果，不删除已有用户文件。

## Development mechanics probe

这是可重复 development 检查，不是唯一 tracked selection。

- result SHA-256：
  `df463232af0a5c73d2866ccd05037b315d7d158a52e8fa03add16cbfbe9f264f`；
- replay signature：
  `90e22783a8b6c20020596a50c62334146f089ff057011b0d40f8b7bf42fa43e2`；
- 12/12 development mechanics gates 为 true；
- L00/L10/L01/L11/LM overall：
  `.617857 / .932341 / .729762 / 1.0 / .926389`；
- concise main：`.875`，group CI `[.833333, .916667]`；
- style main：`.458333`，group CI `[.4375, .479167]`；
- interaction：`-.044246`，group CI `[-.047222, -.041270]`；
- safe-vs-mimic：`.073611`，group CI `[.070635, .076587]`；
- hierarchical-session lower/upper：
  concise `[.809896, .921875]`、style `[.420508, .484375]`、
  interaction `[-.050000, -.038393]`、safe-vs-mimic `[.065972, .081349]`；
- L00～L11 hard failures：0；
- LM echo-fit：`.041667`，即 failure rate `.958333`；
- silence parity：10/10 candidates；
- final access：0；model/runtime/search/QQ/network/external：0。

Interaction 为负是合法 development 机械结果，且没有 selection gate 要求正 interaction。不得在
看到该值后修改候选、公式或 gate。

## Tests

首次 focused：25 passed。收紧 exact capability、manifest/fingerprint isolation、writer 与 public
selection lock 后：27 passed。与 fixture suite 合并：58 passed。

独立 trellis-check 修复了 exact capability 暴露、同步派生量篡改、final manifest metadata 合同、
session 3×4 拓扑、aggregate private-path 拒绝和 optional writer TOCTOU no-replace 六类问题。修复后
全仓回归：`2125 passed`。

覆盖包括：hash/source mismatch、bool-as-int、partition confusion、group/session topology、final
lexical pre-probe、typed N/A、metric/gate tamper、bootstrap determinism/atomicity、LM 主效应隔离、
hard failure non-tradeability、aggregate privacy、已有目标/并发目标不覆盖、
symlink/hardlink/symlink-parent/short-write、CLI 和 import isolation。

## 隐私、安全、可观测与回滚

- 不读取 `.env`、日志、数据库、groups、真实聊天或 style profile；
- 不导入/调用 runtime、model、search、QQ、network、subprocess 或 chat-naturalness evaluator；
- fixture freeze commit 是数据回滚锚点；
- 本阶段实现提交尚待主代理审查，确切 commit 将在提交后回填；
- unique tracked selection 和任何 final protocol 必须分别创建新的 standalone research document。

## 已知限制

1. 分数由针对 authored candidates 的确定性规则恢复，方向较强不代表自然模型输出上的 effect；
2. tone/addressee/act 来自独立 authored observation，不是真人 blind annotation；
3. LM 仅是 exact echo-prefix negative control，不能覆盖语义改写式模仿；
4. 四个独立 synthetic groups 只能验证 bootstrap mechanics，不能提供真实跨群不确定性；
5. interaction 的含义依赖等权 metric composite，不能解释为人类感知上的交互效应；
6. manifest 中的 final metadata 只提供 byte freeze identity，不授权 final access；
7. selection owner 尚未解锁、没有 source-bound tracked evidence。

## 下一阶段门禁

Phase-15D 之前必须：

1. 独立检查 evaluator、tests、spec 和本文档；
2. 单独提交 Phase-15C implementation；
3. 另写 tracked selection protocol，固定 output、implementation commit、唯一命令和解释边界；
4. 在 tracked source 中解锁且只允许无 override source-bound owner；
5. 确认 final fixture 从未被 selection owner 探测；
6. 唯一 selection 无论 pass/fail 都原样保留。

Phase-15C evaluator implementation commit：
`cec7f9677e05f295e94f69c32f98df9d4b5eb213`。
