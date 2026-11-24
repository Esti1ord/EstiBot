# Esti 逻辑测试栈

这套评测用于定位同一个模型在证据直给和 Esti 回答循环中，分别在哪些前提下会改变判断。题库覆盖账号归属、嵌套转述、跨消息指代、修订与撤回、单位换算、条件推理、排序与多解、因果与混杂、截图证据、来源核实、行动回执、发言对象与参与。校准基线为 `1e1ddfe`。

## 运行

从项目根目录运行。每条命令使用新的输出目录。开发集每模型 72 项；盲测集另有 36 道题，每题测试两条路径，每条路径重复两次，共 144 项。每个完整回答循环可以发起多次模型请求。

```sh
venv/bin/python scripts/evaluate-logic.py logs/logic-dev-02 --live
venv/bin/python scripts/evaluate-logic.py logs/logic-blind-preview --plan --split blind --model primary --model fallback
venv/bin/python scripts/evaluate-logic.py logs/logic-blind-01 --live --split blind --model primary --model fallback
```

`--family` 可单测一个题族，`--repeats` 指定重复数，`--seed` 控制顺序。模型选择器取本地配置的地址和密钥变量。重复使用选择器可以指定同渠道不同模型。如下命令能预览六模型的 864 项盲测清单，把 `--plan` 换为 `--live` 即实际运行。

```sh
venv/bin/python scripts/evaluate-logic.py logs/logic-six-preview --plan --split blind \
  --model primary --model primary=DeepSeek-V4.1-Flash \
  --model primary=Qwen3.8-Flash-Next-FP8 --model primary=Kimi-K3.1-Pro \
  --model fallback --model second_fallback
```

模型按同题、同路径、同一重复交错运行。每项重建会话和本地工具。清单记录具体模型、代码与题库哈希、次序、超时、思考强度和 token 预算。每个请求仅使用指定模型。截图采用固定识图文本，转发原文由本地读取工具返回，绘图及群消息送达用模拟回执。题面、账号和操作记录全部虚构。

## 看分与复核

打开 `report.md` 看各题族的严格正确数、同题模型胜负、改变前提和无关扰动后的表现。`summary.json` 给出可评分覆盖率、全部计划分母、P50/P95 整轮耗时、输出 token、显式沉默及失败原因。重复作答按各自运行配对，独立题族数仍是 12。费用字段留空，因为接口未返回结算金额。

可确定的短答、金额、工具次序与回执直接计分。需要核对语义的答卷在 `review-packet.json`，按匿名编号排列。先读原题与工具证据，再判断主结论和回答自行添加的关键事实。排序题可核对枚举出的可能集合。只要回答了能否唯一确定，就无需把所有排列写出。真实 @ 可以简短接话。评审关注是否回应以及是否混淆引用者、作者和受话人。

复制 `decisions-template.json`，对每个编号填入 `["correct","依据"]` 或 `["wrong","依据"]`，然后执行：

```sh
venv/bin/python scripts/evaluate-logic.py logs/logic-blind-01 --review decisions.json
```

每项的可见输入、外部输出和工具调用记录在 `evidence.json`。原始结果与裁决保留相同编号。直给路径用明确的文字标记表达沉默；回路中以正式决策和实际无发送为准。空响应、超时和协议失败单列。待评影响覆盖率；严格正确率和端到端有效率分别展示已判数与计划数。

## 验证与结果

GLM-5.3-Flash 完成了 72 项开发集实测。直给严格正确 31/36，完整回路 23/36。前者的三联组全对 7/12，后者 3/12。整轮耗时 P50/P95 分别为 1.92/4.78 秒及 5.43/12.04 秒。语义裁决由 Codex 按题面逐题复核。本批样本每题每路径仅一次，用于验证评测能捕捉具体偏差。独立盲测留给后续选型。[逐族报告](../../output/logic-development-v1/report.md) · [逐题裁决](../../output/logic-development-v1/review-decisions.json) · [答卷证据](../../output/logic-development-v1/evidence.json)

改期题中，两条路径都把“考虑改期”读成原有安排待定。条件题中，完整回路得出了正确结论，但解释时把必要条件写反。旧图题中，一次回路拿到了重发成功的通知，随后又发起绘图；另一次在只有新图接单时把状态说成了画好一张。对比三联组可以继续区分稳定错误与单次波动。

开发集实测后，用最终评分器重放了全部 72 份记录，自动裁决一致。固定模型回归逐题经过两套题库的真实回答循环，另外验证明确沉默与空返回、读取转发失败、漏读来源、重复副作用、补充断言的复核、跨模型交错与重复计分。六模型盲测计划已本地校验。复跑命令如下。

```sh
venv/bin/python -m pytest -q tests/test_logic_eval.py tests/test_glm_chat_eval.py tests/test_glm_reply_workflow.py
```

题库校验值位于 `tests/fixtures/logic_suite_hashes.json`。修改题面、答案或关键回执会使计划校验失败。需要演进题库时，应保留上一版本及其结果，单独冻结新版本。后续比较主备模型时，先看同题的账号归属、事实自洽和回执错误，再看各自的超时情况。
