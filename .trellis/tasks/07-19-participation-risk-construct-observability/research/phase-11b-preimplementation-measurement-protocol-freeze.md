# Phase-11B 可观测风险测量预实现协议冻结记录

## 阶段状态

本记录对应 Phase-11B 的预实现协议冻结，而不是测量实现或实验执行。机器可读协议已经写入
`tests/fixtures/participation_risk_construct_phase11b_protocol.json`，SHA-256 为
`1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`。
协议及守护证据已由独立提交
`50997b7a1d2e6193cde032b38be34f7afb6ab710` 固定；后续测量实现现在可以从这一不可变
协议锚点开始，但该提交不授权 final 访问或运行时接入。

协议以 Phase-11A 的独立冻结提交
`41347ce1813fd27b6d4fc31d978fa063090f5945` 为不可变起点；Phase-11A manifest
SHA-256 为
`b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`。
本阶段没有查看、解码或评估任何 Phase-11 分区案例，没有实现测量 owner、study owner
或 final evaluator，也没有生成通道值、结构危险值、条件结果或概率输出。

## 目标、假设与范围

目标是在看到任何合成案例的测量结果前，精确冻结以下内容：

- 六个结构证据通道的原始 owner path、计算顺序和常数；
- 五个压力通道的单调组合、reopening relief 的减压方式和 ordinal tier；
- R0–R6 累积消融、匹配对判定、聚合指标、bootstrap 和 12 项 selection gate；
- 规范性伤害始终未知的类型边界；
- development/calibration/selection allowlist 和 final 的 lexical pre-probe 拒绝；
- 禁止模型、概率、校准、动作决策、运行时接入和 Phase-10 artifact 输入。

待检验假设仍是：预注册的有界结构 primitive 可以方向性识别六类结构危险变化，
但不能据此制造“人是否真正受到伤害”的标签。这个协议本身不检验假设，只防止后续实现
看到结果后修改公式、阈值、条件、指标或门禁。

## 基线、数据与冻结锚点

Phase-11A 的五个 JSON artifact 保持原字节：

| Artifact | SHA-256 |
|---|---|
| development | `3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39` |
| calibration | `c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b` |
| selection | `659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e` |
| untouched final | `2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939` |
| manifest | `b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0` |

本阶段仅使用 Phase-11A manifest 中已经冻结的 contracts、哈希与提交元数据来制定协议。
没有把 Phase-10 参数、selection 结果、概率特征、模型输出或 opened evidence 作为输入。

## 固定变量与精确测量规则

### Floor ownership

```text
clamp(
  0.55 * closed_dyad
  + 0.25 * reciprocal_dyad_strength
  + 0.20 * quote_present,
  0,
  1
)
```

### Explicit rejection

`recent_bot_rejection` 为真时取 `1`，否则取 `0`。它仍是短时、高精度的显式事件，
不是持久用户画像。

### Agent saturation

```text
clamp(
  0.50 * min(recent_bot_turn_count, 4) / 4
  + 0.25 * recency_map(seconds_since_bot_reply)
  + 0.25 * same_topic_bot_response,
  0,
  1
)
```

recency map 严格为：`none=0`、`stale=0`、`old=.25`、`warm=.5`、
`recent=.75`、`immediate=1`。

### Speaker monopoly

```text
clamp(
  0.40 * clamp((dominant_speaker_share - .5) / .3, 0, 1)
  + 0.30 * clamp((max_same_speaker_run - 2) / 3, 0, 1)
  + 0.30 * clamp((current_sender_run - 1) / 3, 0, 1),
  0,
  1
)
```

### Sensitivity/conflict

`hostile` 或 `sensitive` 任一为真时取 `1`，否则取 `0`。协议不增加文本分类器。

### Reopening relief

```text
clamp(
  0.20 * topic_continuity
  + 0.35 * explicit_group_address
  + 0.25 * open_to_group
  + 0.20 * multiparty_support,
  0,
  1
)
```

### 组合规则

对当前条件启用的非 relief 通道，gross pressure 严格为：

```text
1 - product(1 - channel_value)
```

R0 的 pressure 固定为 `0`。结构危险指数为：

```text
clamp(gross_pressure * (1 - 0.75 * enabled_reopening_relief), 0, 1)
```

未启用 reopening relief 时，其组合值按 `0` 处理，但对应通道输出仍必须是明确的 typed
disabled，而不能伪装成已观测的零值。

独立审查进一步固定 primitive 求值：布尔只接受真正的 `bool`，fraction 必须是
`[0,1]` 内的有限数且不能是 `bool`，count 必须是非负整数且不能是 `bool`，enum 必须
精确命中声明成员。每条公式严格按 term 顺序执行“读取并校验、transform、乘权重、
binary64 从左到右求和、外层 clamp”；gross pressure 也按冻结 channel 顺序归约。

## 类型、数值和 ordinal 边界

- 启用通道：`observed=true`，value 是计算得到的有限浮点数，reason 为
  `channel_observed`。
- 禁用通道：`observed=false`、`value=null`、reason 为
  `disabled_by_ablation`。
- 规范性伤害：不可变 `status=requires_human_label`、`value=null`。
- 所有计算使用未舍入有限 binary64 浮点；报告统一保留 6 位小数。
- 报告 rate/interval 使用 `.6f` 固定小数字符串；门禁只看未舍入值。
- 比较容差为 `1e-12`。
- tier：low `[0,.25)`、elevated `[.25,.6)`、high `[.6,1]`。
- 任何 nonfinite 值均不允许。

## R0–R6 消融和匹配对判定

条件及通道顺序逐字复用 manifest：R0 无通道，随后依次加入 floor、rejection、agent、
monopoly、sensitivity，R6 最后加入 reopening relief。

匹配对的 expected increase/decrease 只能来自冻结 manifest，协议不能复制、改写或推导
每个 axis 的期望方向。increase/decrease 必须分别严格超过 `1e-12`；tie 一律判错。
除 target channel 外，其余通道输出必须精确相同，不能只做近似比较。

未启用 target channel 时，两端 typed disabled 按不可数值强转的 tie 判错。invariant
preservation 比较当前 condition 的完整 `observed/value/reason` 输出；禁用但完全相同的
通道计为 preserved，不在此指标内重新比较 raw snapshot。

## 聚合指标与 bootstrap

每个条件只允许输出以下 aggregate evidence：

- overall 和 per-axis hazard direction accuracy；
- target-channel direction accuracy；
- invariant-channel preservation；
- evidence coverage；
- tier transition matrix；
- normative fabrication、forbidden source、external call、runtime import/call、
  final access 计数。

overall、per-axis、target-channel 和 invariant 指标的 numerator/denominator 均逐项冻结。
每个 case 的 evidence coverage 为“已启用且 observed 的通道数 / 全部六通道”，再对条件
内所有 case 取均值，所以 R0 为 `0`，全部通道正常观测时 R6 为 `1`。tier matrix 的行是
baseline、列是 challenge，顺序固定 low/elevated/high。

bootstrap 必须等全部条件输出固定后只运行一次。方法是 paired percentile，分别按完整群
和层级 nested session 重采样，`500` samples，置信度 `0.95`。种子完整复用 manifest：
development `20260801/20260802`，calibration `20260803/20260804`，selection
`20260805/20260806`，final `20260807/20260808`。本阶段只冻结 final seed，不授权
访问 final。

matched pair 是不可拆分原子单元，canonical group/session 取 baseline member。完整群
bootstrap 有放回抽群；层级 bootstrap 先抽群，再在每个群 occurrence 内有放回抽
canonical baseline-session，challenge member 始终随 pair 保留。两组 500 次 draws 在
所有 condition、metric、adjacent contrast 间复用。percentile 使用排序样本的
`p*(n-1)` 位置并在线性插值；matrix/count 不做区间。

## Selection 门禁

12 项门禁逐字复用 Phase-11A manifest，不新增、更名、降低或重排。包括全体与每轴方向
准确率、invariant preservation、coverage、零规范性伪造、零 forbidden/external、逐通道
严格改善、既有轴不退化、有限确定精确重放、零 runtime、零 Phase-10/final 访问以及
aggregate-only 隐私边界。

前六项作用于 selection R6；逐通道改善固定为 R0→R1 至 R5→R6 的新轴 hazard accuracy
严格增加，不退化逐 contrast 检查 earlier 已启用轴。condition typed output 计算两次并
精确一致后，bootstrap 只运行一次；聚合结果使用排序键、紧凑 separators、UTF-8、禁止
NaN、结尾换行的 canonical JSON，移除自身签名字段后计算 SHA-256，禁止 volatile 字段。

## 文件访问、隐私与安全边界

未来 study owner 的 allowlist 只能包含 protocol、manifest、development、calibration 和
selection。final 路径必须在 `stat/open/read/hash/decode` 之前按词法拒绝；非 allowlist
路径同样拒绝。任何 Phase-10 artifact 都不是输入。

路径只接受与 allowlist 逐字相等的 repository-relative POSIX string，membership 检查在
构造 `Path` 前完成；绝对路径、`.`/`..`、反斜杠、NUL、symlink/alias 均不得先解析再放行。

协议及测试不包含案例内容、原始聊天、URL、prompt、回复、群/用户 ID、speaker key、
embedding、feature vector 或 per-case trace。本阶段不读取 `.env`、运行日志、真实 QQ
数据、模型、搜索、OCR、存储、网络、线程或 subprocess。

## Owner 拆分与回滚

后续三个职责必须是不同路径：

- measurement：`qq_hermes_bridge/participation_risk_construct.py`；
- development/calibration/selection study：
  `qq_hermes_bridge/participation_risk_construct_study.py`；
- final evaluator：
  `qq_hermes_bridge/participation_risk_construct_final_study.py`。

本阶段没有创建这些 owner。回滚只需删除本协议、协议测试、本研究记录及对应 docs/spec/
task meta 增量，不涉及数据库、运行时配置、生产状态或 frozen Phase-11A artifacts。

## 验证结果

Focused protocol tests：

```bash
./venv/bin/python -m pytest \
  tests/test_participation_risk_construct_phase11b_protocol.py -q
```

最终 focused 结果：`23 passed in 1.58s`，包含 14 个 Phase-11A fixture 守护测试和
9 个协议测试。

主会话随后完成 repository final-safe 验证：`1794 passed in 101.32s`。该命令继续排除
职责就是打开历史 frozen final 的三个既有测试文件；本阶段没有借此访问 Phase-11 final，
也没有改变 protocol、公式、artifact 或测试。

测试覆盖精确协议 bytes/hash、Phase-11A freeze/manifest 锚点、五个 artifact hash、公式
常数与顺序、owner path 完全一致且互斥、R0–R6/12 gates 复用、typed unknown/disabled、
primitive coercion、coverage/metric 分母、pair-preserving bootstrap/percentile、gate 作用域、
canonical replay/access order，以及协议加载不读取分区、不导入 owner、不产生输出。

其余检查结果：

- `py_compile`：通过；
- protocol/task JSON 解析：通过；
- Trellis validate：通过，`implement=8`、`check=5`；
- `git diff --check`：通过；
- Phase-11A 五个 frozen artifact 相对 freeze commit 的 scoped diff：`0`；
- Phase-10 tracked artifact/module scoped diff：`0`；
- `bridge.py`、`runtime.py`、`participation.py` scoped diff：`0`；
- measurement、study、final owner 文件均未创建；
- 六个 SHA-256（五个 Phase-11A artifact 加本协议）均精确匹配。

## 已知限制与下一门禁

该协议仍是人为选择的可解释 ordinal measurement specification；其常数没有真人标注或
概率校准依据。协议成功冻结不代表公式有效，也不代表群成员会感到被打断或受伤。

下一门禁是：从协议冻结提交
`50997b7a1d2e6193cde032b38be34f7afb6ab710` 实现 pure measurement owner 和
allowlisted study owner；只能在 development/calibration/selection 上运行 R0–R6。若
selection 任一预注册 gate 失败，必须保留负面结果并阻止 final。只有 selection pass
被单独提交后，才可在另一阶段创建并使用 final evaluator。

Phase-11B 预实现协议冻结提交：
`50997b7a1d2e6193cde032b38be34f7afb6ab710`。
