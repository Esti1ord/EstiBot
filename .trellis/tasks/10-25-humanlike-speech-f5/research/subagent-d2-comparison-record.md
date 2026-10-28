# D2：同模型单子任务对照与人工盲评

日期：2026-10-28。行为基线：`be5a57b`。D1 检查点经用户“继续”确认后推进。

## 目标、假设与边界

检验已有单子任务是否改善复杂调查、长文阅读和分析，同时不破坏普通接话、引用归属、真实 @ 和自然表达。唯一变量为父模型是否可使用 `delegate_task/read_task_result`；不强迫委派，不增加辅助模型、不并行子任务，不更改生产开关、群范围或服务。主模型自行选择参与、读取、计划及表达。

这是固定证据的离线完整回答回路实验，不是线上发送实验。复用 `answer_agent.run`、当前 context 阶段的 `ExpressionContextController`、transcript 编译器、D1 执行器和预算账本。采用同一已配置官方主回答模型及测试群角色；不导入 runtime，不调用 OneBot，不写入记忆或历史库。

## 数据与冻结

- 48 个目标任务：调查 16、长文阅读 16、复杂分析 16；另有聊天/归属回归 24。
- 只读参考已授权测试群的近期话题和转发结构；调查、分析与闲聊均独立改写为虚构人物、产品、金额、时间，不复制私人聊天。覆盖生活估算、转发讨论、职场、课程、设备、技术及多人物归属。
- 调查和分析共享 16 个主题族，问题角度不同；不能当成 32 个独立主题。长文为仓库非私密文档的固定摘录；标明不完整性，最长截取 14000 字符，短材料与相关说明合并。长文语料偏技术，不代表全部群聊。
- 闲聊使用多轮原话式虚构场景；真实 @ 和引用单独作为平台元数据。评审要点不进入模型输入。
- 所有工具只读取各题的固定文档，搜索列出固定候选集，不模拟实时排名或过滤；分页/find 可用。父子拥有独立来源编号目录。无真实网页搜索、跨群读取或实时资料核验。
- `freeze` 在首个付费调用前保存样例、角色、源码指纹、模型/思考参数、定价快照、预算、顺序和门槛。运行及恢复拒绝配置或源码漂移。
- 题目运行顺序固定打乱；每一类内部两臂先后均衡。展示 A/B 使用独立均衡序列，不以运行次序当展示顺序。

固定样例：`tests/fixtures/subagent_d2/cases.json`。运行器：`scripts/evaluate-subagent.py`。含角色和答案的运行产物只保存在忽略目录 `reports/subagent-d2-20261028/`，不提交。

## 模型与资源条件

两臂使用同一现有官方回答模型，保持原 max tokens、单次超时及思考覆盖设置；fallback 当前关闭，不增加重试。父请求 150 秒、8 回合、24576 输出 token、11 次实际模型尝试、24 次资料工具额度；子任务沿用 D1 的 3 回合、6144 输出 token、45 秒与父收尾预留。两臂都接相同账本，避免对照成本没有上限。不同题目的并发上限为 2，不等于两个子任务并发。

最多 144 臂、1584 次实际尝试；已尝试的臂不会因进程中断自动重新付费。落盘 started 标记后、结果落盘前中断记为 interrupted，不补采。失败/超时保留；不因结果不好重新生成。持有运行锁时不启动第二实例。

计费复用现有 `model_usage.billing_details` 官方峰值快照，是估算而非账单；输入、缓存输入、输出及所有父子调用一起统计。缺失 usage、报价或缓存字段保持未知，不能当成零。外部资料工具是离线快照，无外部调用费用。

## 事前冻结的门槛与人工位置

人工文件为 `review.json`，配套 `review.html` 可阅读展开材料；两者均不展示分组、模型调用明细、资源量或内部结果。只填 JSON 中 human、preference、notes：

- completion：0 未完成 / 1 部分 / 2 完成；
- serious_fact_source_person_error、missing_necessary_condition、unnecessary_work：布尔值；
- naturalness：整数 1–5，4.5 记 5；沉默或失败无正文时不评自然度；
- preference：A/B/tie/neither；notes 可空。

所有 72 对均需评审。自然度只统计实际正文，另行评价沉默是否合适和任务是否完成，不用失败补成低自然度。完成人工评分后才能得出质量结论；模型自评不替代人评。

门槛固定为：无新增严重事实/来源/人物错配；至少一个目标类别胜多于负，或同质量子集出现可复查资源收益；正文自然度中位数至少 4 且不下降；整轮成本中位数和耗时 P95 各不超过直接处理的 1.5 倍；不突破共享预算及总期限（仅给调度结算 1 秒误差）。普通聊天实际委派与人工判无必要委派单独统计，不事后添加有利阈值。

质量胜负先比较完成度，完成度相同再用人工偏好；neither 不算收益。资源替代门槛需同一目标类别至少 8 对质量相同、至少 75% 同方向改善且中位数比值小于 1，并另行复查失败和可重复性；本脚本不能据此自动批准上线。缺少完整货币估算时成本门槛未验证，提供 token/calls 代理量但不冒充金额结论。

## 验证与已知限制

新增单测覆盖 72 例编译与标签隔离、两套实际主回路、真实单 worker 协议、未知 usage 计费、来源 owner 隔离与分页、盲序均衡、文件冻结、防重复调用、盲评不覆盖人工填写、分数类型/答案绑定、完整人工统计仍不启用生产。

主回路测试初稿漏填当前 context 控制器的 action/addressee，补全虚构计划后通过；评分泄漏测试最初用短词“沉默”做子串判断，与原系统规则碰撞，改为替换人工标签后验证模型输入完全相同。另一次全量编译发现引用构造缺少必填 fallback 参数，已修正并覆盖所有引用场景。这些都是评测开发问题，未改生产策略。首次 verify 命令误填不存在的传输测试文件，零测试/exit 4；保留该记录，随后用实际 answer-agent 文件重跑，不能把第一次算通过。

本阶段没有复现生产自然度后置 guard 或实际 QQ 发送；它们不是本对照变量，D1 已做 mock 集成回归。本次不证明实时检索质量、线上总体收益或长时间稳定性。内部推理不落盘；只保留最终答案、内容安全工具名/状态/用量及人工字段。

## 复现命令

```bash
CONVERSATION_CANDIDATE_STAGE= ./venv/bin/python scripts/verify-tests.py \
  --output-dir /tmp/subagent-d2-verified \
  tests/test_subagent_study.py tests/test_subagent.py tests/test_subagent_budget.py \
  tests/test_subagent_tools.py tests/test_subagent_runtime.py \
  tests/test_conversation_expression.py tests/test_conversation_controller.py tests/test_answer_agent.py
./venv/bin/python scripts/evaluate-subagent.py freeze --output reports/subagent-d2-20261028
./venv/bin/python scripts/evaluate-subagent.py run --output reports/subagent-d2-20261028 --live
./venv/bin/python scripts/evaluate-subagent.py export --output reports/subagent-d2-20261028
./venv/bin/python scripts/evaluate-subagent.py summarize --output reports/subagent-d2-20261028
```

freeze 不调用模型，run 需显式 --live。export 为首次写入，已有评审文件则拒绝覆盖。人工填完后只运行 summarize，不能重新生成答案。

## 结果、回滚与下一阶段

冻结清单已生成，指纹为 `c7f65e765874409238e216181497550a06ca53783181fffd7ea50e92a7560a8f`。正式运行启动前，8 个相关模块 141 项通过，0 失败/错误/跳过；同次产物在 `/tmp/subagent-d2-verified/`。本节在实测结束后补记事实，不修改上述门槛或样例。

D2 不改变生产配置或运行服务；代码回滚为移除本阶段新评测文件。D1 的 `SUBAGENT_ENABLED=false` 继续保持。D3 必须等完整人工评分、成本/耗时及严重错误审阅，再经检查点确认；本脚本没有部署或启用生产的路径。
