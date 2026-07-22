<!-- TRELLIS:START -->
# Trellis Instructions

These instructions are for AI assistants working in this project.

This project is managed by Trellis. The working knowledge you need lives under `.trellis/`:

- `.trellis/workflow.md` — development phases, when to create tasks, skill routing
- `.trellis/spec/` — package- and layer-scoped coding guidelines (read before writing code in a given layer)
- `.trellis/workspace/` — per-developer journals and session traces
- `.trellis/tasks/` — active and archived tasks (PRDs, research, jsonl context)

If a Trellis command is available on your platform (e.g. `/trellis:finish-work`, `/trellis:continue`), prefer it over manual steps. Not every platform exposes every command.

If you're using Codex or another agent-capable tool, additional project-scoped helpers may live in:
- `.agents/skills/` — reusable Trellis skills
- `.codex/agents/` — optional custom subagents

Managed by Trellis. Edits outside this block are preserved; edits inside may be overwritten by a future `trellis update`.

<!-- TRELLIS:END -->

## Project Core Research Goal

除非用户明确改变研究方向，项目的长期核心任务是：以当前
`qq-hermes` 平台为基础，逐步减少并最终清零对 Hermes 的功能依赖，构建一个能像
真实群聊好友一样自然参与多人对话的独立聊天 Agent。当前第一优先级研究主线是
`docs/calibrated-group-chat-participation-research-protocol.md` 定义的“校准主动参与与
沉默”，而不是一般性的工程完备性或证据链扩建。

核心行为目标按以下顺序推进：

1. 判断未被直接点名时是否出现合适的社会介入窗口；
2. 在参与收益高于打断风险时发言，在不确定或高风险时把沉默作为正式动作；
3. 分离并校准 `speak/silence`、社会动作、被回复对象与最终语言生成；
4. 让最终回复简短、自然、贴合当前群聊关系和语境，减少引经据典、报告腔、客服腔
   和自我解释式的 AI 痕迹；
5. 通过单变量消融、可复现测试、Shadow 运行和受控在线验证，确认改动确实改善真实
   群聊行为，而不只是在离线夹具上得分更高。

当前最近的直接研究缺口是：已有 A5 社会角色参与控制器仍停留在离线评估，没有
进入真实运行链路。下一项有意义的实验应优先把 A4 与 A5 接入有界、默认不影响发送
结果的运行时 Shadow 对照，记录不含聊天内容的聚合差异；通过门禁后，才在独立阶段
研究 A5 对实际发送决策的控制。不要在同一首轮实验中同时修改参与决策和语言实现，
以免消融变量不可识别。

### Research Priority and Anti-Drift Rules

- 行为实现与真实运行闭环高于离线评估，离线评估高于文档整理，文档整理高于一般
  基础设施扩建。只要行为主线没有被实际阻塞，就不得用低优先级工作替代它。
- 每个阶段必须说明它直接改善哪个核心行为指标。无法建立直接因果关系的工作不得
  作为主研究阶段继续推进。
- 每次实验原则上只改变一个可识别变量，并保留明确基线、对照、测试、指标、隐私
  边界、回滚点和下一阶段门禁。
- 仅新增文档、证明材料、Git 溯源、签名、文件描述符或挂载证据，不算完成一次核心
  行为改进。此类工作只有在它阻塞运行时实验、复现、隐私或安全验证时才允许有界
  开展；得到足以解除阻塞的证据后必须立即返回行为主线。
- 已有失败或负面证据应保留，不得为了让结果好看而删除或改写；但也不得围绕同一
  失败无限延伸新的证明链。
- 一个“较大改进存档点”至少应包含：一个已接入运行时或 Shadow 路径的行为变量、
  对应消融或对照、自动化验证、实测或回放指标、独立研究记录以及可回滚提交。
- 每到一个较大存档点，暂停后续变量引入，向用户总结相对上一个存档点的行为变化、
  数据、限制和提交位置，等待审查。
- 不得因为局部测试通过、研究文档完整或基础设施证据充分而宣告根 goal 完成。只有
  核心行为目标已经进入实际链路并经过协议要求的验证，才可以停止或完成 goal。
- 每次开始或恢复研究前，先用一句话检查当前工作是否直接服务上述核心目标；发现
  偏航时，停止继续扩展偏航链，保留现有证据，并把下一步重定向到最近的行为缺口。

联网搜索、提示词风格学习和其他能力仍是项目的重要方向，但在当前参与研究中应作为
受控的后续变量：只有当它们服务于 `fact_mode/search_required` 或自然语言实现等明确
实验问题时才引入，不能与首轮参与控制变量混合，避免研究结论失去可解释性。

## Research Implementation Records

For this research program and future research-oriented implementation work,
every implementation phase or materially distinct experiment must create a new,
standalone research document. Do not record multiple phases only by appending to
an earlier document.

Each document must describe, in enough detail to reproduce and audit the work:

- the phase goal, hypothesis, and scope;
- the baseline, variables, feature groups, and experimental conditions;
- the implementation changes and important design decisions;
- privacy, safety, observability, and rollback boundaries;
- tests, commands, datasets or fixtures, results, and known limitations;
- the exact commit or rollback point once available;
- follow-up questions and the gate for the next phase.

Store these documents with the active Trellis task under its `research/`
directory unless the task defines a stricter location. Never include secrets,
private identifiers, raw chat content, prompts, search evidence, URLs, or other
sensitive runtime data in them.
