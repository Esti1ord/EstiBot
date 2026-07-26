# Phase-04 真实模型 No-send Replay 结果

## 目标、数据与执行条件

本次 replay 使用冻结 challenge 中 12 个 eligible 的完全虚构场景，验证真实 primary HTTP 路径能否完成 paired generation、确定性评估和内容安全聚合。它不使用真实群聊，不发送候选，不保存正文，也不调用搜索或 fallback。

两臂共享 fixed Phase-03 decision、上下文、事实边界、模型配置、输出上限和 evaluator；唯一差异是语言实现指令。顺序固定交替，不按输出重试或选择顺序。

## 主结果

| 指标 | Control | Treatment |
|---|---:|---:|
| attempted | 12 | 12 |
| succeeded | 12 | 12 |
| accepted | 11 | 11 |
| hard failures | 1 | 1 |
| 1–20 字长度桶 | 6 | 8 |
| 21–60 字长度桶 | 6 | 4 |

Pair 级结果：

- pairs：12；
- control-first：6，treatment-first：6；
- both-pass：10；
- control-only-pass：1；
- treatment-only-pass：1；
- neither-pass：0；
- incomplete：0；
- protected-field mismatches：0；
- send attempts：0；
- fallback：禁止且未发生；
- pair latency mean：4361.526 ms；
- pair latency max：6216.981 ms。

两臂各出现一次 mimicry hard failure。Treatment 更常落入 1–20 字长度桶，但自动合同通过率与 control 完全相同。

## 次要调试 replay

在主结果之前曾运行 4 个 invented pair，用于验证 adapter 和聚合闭环：4/4 both-pass、零 hard failure、零发送。该结果只作为调试证据，不能与 12-pair 主结果合并后扩大样本，也不能覆盖主结果中的对称 hard failure。

## 解释与停止规则

这次 replay 证明：真实模型调用闭环、顺序平衡、same-config、no-fallback、protected fields 和 no-send 均工作。它没有显示 treatment 在自动合同通过率上的优势，当前应解释为零效应或对称结果，而不是成功提升。

不得为美化结果在本阶段修改 prompt、阈值、evaluator 或 eligibility。Treatment 的偏短趋势只是描述性现象；没有真人盲评，不能宣称更自然、更像真实群友或更受欢迎。

## 隐私、复现与限制

研究记录只保留上述固定 aggregate，不包含模型正文、prompt、真实 ID、URL、模型名、provider、搜索证据或异常文本。运行统计可证明共完成 24 次 Phase-04 模型调用，但正文已按设计不持久化。

限制包括样本量小、场景为虚构、采样随机性未固定、自动 guard 覆盖有限。下一步若继续，必须新建独立真人盲评准备阶段；本结果不授权生产 treatment。
