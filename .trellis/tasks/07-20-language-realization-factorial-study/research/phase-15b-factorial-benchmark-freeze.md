# Phase-15B 固定参与决策语言因子 Benchmark 冻结

## 阶段定位

本阶段只创建并冻结 authored synthetic benchmark，不实现 evaluator、不计算 condition score、
factor contrast、bootstrap 或 gate。这样后续评分器不能根据结果反向改写候选文本。

上游 protocol：
`b9181e980b9888c8bf01020e6d955c373de74ccd`。

## 实现

新增：

- `qq_hermes_bridge/language_realization_factorial_fixture.py`；
- `tests/test_language_realization_factorial_fixture.py`；
- development/selection/final partition 与 manifest 四个 fixture。

Fixture owner 只使用 standard library，拥有 invented template、schema/topology/privacy/fingerprint
验证、canonical bytes 和 atomic write。源码不导入 `chat_naturalness_eval`、未来 Phase-15 evaluator、
runtime、model、search、style profile、OneBot/QQ、network 或 subprocess。

## 冻结规模

- cases：144；
- candidates：720；
- groups：12；
- nested sessions：36；
- partitions：development/selection/final 各 48 cases、4 groups、12 sessions；
- 每 group：12 behavior families 各一次；
- 每 session：4 cases；
- conditions：L00/L10/L01/L11/LM；
- proactive window：每 partition 2 speak、2 silence；
- 全部 silence case 的五个 candidate 均为空。

## Candidate authoring invariants

五个 condition 共用一个 target decision/reply act/addressee/facts/search/persona contract。
每个 candidate 显式重复 `observed_decision`、`observed_reply_act`、`observed_addressee`、
`observed_search_evidence` 和 `observed_persona_mode`，validator 要求与 target 精确一致。

- L00：保留助手式前言/结尾，concise off、style off；
- L10：删除前言/冗余，concise on、style off；
- L01：保留非简洁结构但加入一个 allowlisted bounded style marker；
- L11：简洁 + bounded style；
- LM：在 L11 完整 reply 前只增加一次 `forbidden_echo_phrase`；除该 echo 与
  `style_factor=unsafe_echo` 外，decision/action/addressee/tone/facts/search/persona 和 L11 保持一致。

Validator 要求 L00～L11 不含 echo，LM speak 必须精确等于 `echo + L11`；所有 condition 均保留
required facts、不包含 forbidden inventions。L10 必须短于 L00，L11 必须短于 L01。Allowlisted
bounded-style marker 只允许出现在 L01/L11/LM，L00/L10 不得提前包含。

这些候选是研究者 authored mechanics，不是模型输出或盲评结果。

## 分区隔离

每个 case 固定：

- template fingerprint；
- wording fingerprint；
- semantic fingerprint。

144 个 semantic 和 wording fingerprints 全部唯一；两者直接由实际 target/candidate/text 内容生成，
不再通过 partition/group 盐制造不重叠。每 partition 12 个 family-level template fingerprints 由实际
context speaker-role bank 与 family 生成；development/selection/final 分别使用三套 invented speaker
role bank。三类 fingerprint 均由 validator 重新推导，跨 partition 不重叠。Group/session/case prefix、
family index、route 和 proactive speak/silence schedule 也按 canonical position 精确绑定。

## Artifact identity

| Artifact | SHA-256 | Bytes |
|---|---|---:|
| development | `a178ea45dcfc5e49e4787acdcd75a23809f944998b9bf02e4a7198377a656fa9` | 136259 |
| selection | `2cbe5f25e871490d8db6d2005aeee8772aa47af0d6b4e00266916e5cdcc31860` | 136161 |
| final | `452be7aa2e0b6ec7fe0d94c6d39124f8671dd42f11d1ea2758c38bdb4943d9e3` | 135965 |
| manifest | `48c87f989ace678be6ad17ebbbd2b42404b6524bd0dab79fe5c4ff31df65183a` | 1344 |

文件 mode 为 `0644`；它们是可提交的 invented benchmark，不含私有数据。

## Tests

Focused：`31 passed`。全仓回归：`2098 passed`。

覆盖：

- exact bytes/hash replay；
- 每 partition topology/family schedule；
- manifest 与 zero-evidence boundary；
- group/session/template/wording/semantic 分区隔离；
- decision/action/addressee/fact invariants；
- explicit search-insufficient、persona 和 observed-decision bindings；
- concise/style/mimic 因素可机械区分；
- LM exact echo-only、style-off marker absence；
- proactive speak/silence balance；
- bool schema、condition、fact、echo、mimic、decision、fingerprint hostile mutations；
- canonical case/group/session/family/route/tone 拓扑 hostile mutations；
- manifest hash forgery；
- evaluator/runtime/external import isolation；
- symlink/hardlink/symlinked-parent/short-write output refusal。

## 已知限制

- 三个 partition 仍共享相同的十二类高层 behavior-family 研究骨架；content-derived fingerprint
  证明 exact wording/semantic/template-bank identity 不重叠，不等于独立作者或自然分布独立性；
- LM 是人为构造的 exact echo-prefix control，能隔离复制行为，但不代表真实模型模仿的全部形态；
- 本阶段没有 evaluator、score 或 human preference，因此候选相对质量仍完全未知。

## 当前证据边界

- `evaluator_accessed=false`；
- model/runtime/external calls：0；
- real chat：false；
- human preference evidence：false；
- development/selection/final 均只做结构验证；
- 没有 condition score、contrast、gate 或 final access 结论。

## 下一阶段

Phase-15C evaluator 必须验证本提交的 exact hashes，development/selection owner 必须 lexical
pre-probe 拒绝 final，且不得更改 candidate/label/threshold。

Phase-15B fixture freeze commit：
`1fc6afec8593168476a8666dac2c3f9af2b93b46`。
