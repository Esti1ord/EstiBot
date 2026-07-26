# Phase-04 预实现冻结清单更正

## 更正原因

主冻结文档在列举 challenge 覆盖时写入了 `quoted_sender` addressee，但主 fixture 首次冻结的 16 个
case 实际只包含 `current_sender` 和 `group`。这是冻结清单与机器可读数据的可审计不一致，不应通过
静默改写已生成的主 fixture 掩盖。

## 更正方式

在任何实现代码开始前，新增一个独立的补充 fixture：

```text
tests/fixtures/fixed_decision_language_realization_shadow_quoted_challenge.json
```

它只补充一个完全虚构的 `quoted_sender + clarify + tentative + one_sentence` case。主 fixture 保持
原字节不变。后续 challenge runner 必须同时读取两个文件，并将它们作为同一个 Phase-04
preimplementation challenge set 报告：

- 主 fixture：16 cases；
- quoted supplement：1 case；
- 总计：17 cases。

## 研究解释

本更正发生在 evaluator、prompt renderer、runtime integration 和 challenge execution 之前，没有观察
任何实现结果，也没有改变 arm、门禁或 expected pair direction。它修复的是预实现清单完整性，不是
事后调参。
