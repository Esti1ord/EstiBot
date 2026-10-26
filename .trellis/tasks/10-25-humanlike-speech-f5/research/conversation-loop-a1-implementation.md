# A1：同资料信息视图实现与开发对照

日期：2026-10-26。状态：候选实现；语义门未通过，默认关闭，未替换线上或测试群版本。
本工作直接服务群聊中的来源归属、未知保留和实际行为识别，不引入辅助模型。

## 目标、基线与范围

设计基线为 `conversation-loop-detail/01-information-view.md` 与第06篇；
代码基线为详细设计提交 `56cc5b3` 后现有 transcript/native 路径。
旧F5已回滚，其证据、人工空白表和验收时钟均不改动。
本轮用户允许替换测试群版本，但要求大多数群聊保持现有版本。

唯一主要行为变量是把相同的已选资料投影为带来源元数据的视图。
不增加读取、模型、搜索、参与分类、机会概率、输出风格pass或后台写入。
不启用 F5 intent/gate/consistency/probe；不启用主动或私聊发言。
真实@义务仍来自平台解析，名字不会因新视图成为强制发言。

## 实现与工程决定

- `conversation_view.py`：纯函数投影，包含请求内 SourceRef/SourceRecord、
  trigger、recent、catalog、self_events 和 coverage；不生成 scene_hint。
- `transcript_prompt.py`：先执行原有选材、预算、整段淘汰、引用恢复，再投影视图。
  所有原资料、顺序、角色、消息/账号标识及原 #/previous 索引保留。
  新格式超过相同预算时整份退回原投影，不额外减少资料来制造“收益”。
- 来源类型由添加资料的宿主调用点指定；不扫描文本猜平台事件。
  旧缓存缺少修订号、适用时间、动作类型和依赖时保留未知。
  `state=snapshot` 表示本轮可见，不冒充全局 active；没有新展开接口，expand_ref 为 null。
- 原话中的 author_is_self 来自平台账号绑定。自身事件同时列出实际观察到的
  本账号消息和对应宿主记录，区分发出提示、生成回答、文本自述的其他动作。
- `source_text` 仅在现有不可变 prompt DTO 中携带原有选材结果，供原图片资料去重。
  这是避免 JSON 转义造成重复注入所必需的请求内字段；不作为额外模型消息或独立存储。
- `CONVERSATION_VIEW_ENABLED=false`；`CONVERSATION_VIEW_TEST_GROUP_ID` 必须是一个
  有效群号，缺失/非法不代表全群。仅选中群、明确group事件、native回答和live
  transcript编译路径可用；其他编译器及rollout shadow保持原路径。
- 管理页 eligible 只说明范围/native前提；实际请求是否采用由固定prompt profile区分。
  预算回退仍显示原profile，不假报视图已使用。

发现的安全前提缺口：关闭F5后，原发送前删除校验并非在所有native路径启用。
本轮仅对新视图选中群捕获删除epoch，并在原发送锁内、等待结束后及引用失败重发前检查。
处理中关闭开关不能释放已经失效的输出。这是来源生命周期修复，不是新的沉默或话题策略；
普通群路径保持原样。

## 验证

针对性回归：68 passed。覆盖单群/空配置/私聊/旧编译器隔离、关闭和群外请求逐字一致、
同名不同账号、引用/原话/宿主记录顺序、摘要未知来源、截断与预算回退、消息槽位预留、
快照不被新消息替换、跨群快照拒绝、native同调用次数、真实@发送、可选沉默、
生成中及限速等待中源撤回、开关中途关闭、带换行/引号的图片资料不重复注入、DTO复制。
另外将选择性暂存的tracked内容导出到独立临时目录，同一组68项测试再次全部通过；
实现不依赖工作区原有的未提交watchdog或文档修改。

```bash
./venv/bin/python -m pytest tests/test_conversation_view.py tests/test_conversation_view_runtime.py tests/test_transcript_prompt.py tests/test_input_optimization.py tests/test_rollout_transcript_renderer.py tests/test_speech_consistency_runtime.py -q
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-conversation-a1-final
git diff --check
```

首轮完整验证在开发对照发现自身事件目录遗漏后主动中止，exit 2，记录3024通过、
18既有失败、1跳过；总数不完整，不能当作完整回归通过。
修正后独立完整验证：5775 passed / 18 frozen failures / 1 skipped，0 errors、
0 unexpected failures，失败集合与冻结清单精确相等，总数核对一致；pytest exit 1原样保留。
589份源码指纹在验证前后不变，耗时约660秒。语法编译与diff检查通过。
完整manifest/result/JUnit/log及源码稳定性记录保存在上述独立输出目录。

## 一次真实模型开发对照

在最终自身事件目录修正之前，执行一次24组完全虚构的开发片段、每组两臂、共48次请求。
12类覆盖多话题、转述、同名、条件继承、玩笑、情绪、已答问题、纠正、时间、
未读图片、自身平台事件及未确定安排。没有重放群史，也没有向QQ发送测试消息。

两臂固定同一现有官方备用路由与模型、角色、输入资料、48000字符预算、768输出tokens、
20秒时限和reasoning=off；两组并发，臂顺序交替，无工具、无自动重试。
生产主/备路由配置未改。这是单轮信息投影的开发诊断，不是完整Agent工具循环或生产延迟试验。
不使用旧F4漏计的e2e指标作比较。

| 项目 | 原投影 | A1初始投影 |
| --- | ---: | ---: |
| 调用成功 | 24/24 | 24/24 |
| 输出截断 | 0 | 0 |
| 平均输入字符 | 5922.5 | 7685.1 |
| 总输出tokens | 655 | 723 |
| 人工评分完成 | 0/24 | 0/24 |

格式增加约29.8%的输入字符；调用成功不能代表理解改善。
阅读结果发现A1仍会出现条件/逻辑额外扩展、把他人提到的图片识别写成自己看过、
将本账号发出的平台错误提示与“不是自己发的”混淆等问题；原投影也有来源归属、
时间和自我行为叙述错误。这里只记录可定位现象，不填写人工分数、不宣称胜率。

原始开发结果、冻结输入、运行条件、执行脚本、两份当时的投影源码、解盲映射和
24行空白人工表保留在本地忽略的 `reports/conversation-a1-development/`。
人工表只显示必要上下文/输出，不展示可暴露臂的输入长度与耗时。
最终修正仅补齐已知本账号消息的元数据与目录，不重跑同一组结果来证明“已解决”；
本次48份输出属于修正前版本，不得归到最终版本名下。

## 发布决定、回滚与后续门

保留候选默认关闭，未修改部署环境、未重启服务、未覆盖测试群或其他群。
这不是缺少用户授权，而是现有负面证据不足以支持可见试运行。
没有恢复旧F5、启动新的72小时窗口或把开发结果计入100例线上验收。

回滚无需迁移数据：关闭新开关或清空测试群配置即可；本文件随候选实现提交，
精确提交可用 `git log --diff-filter=A -1 --format=%H -- qq_hermes_bridge/conversation_view.py` 定位；
本阶段之前的回滚点为 `56cc5b3ab269b418eec62774c9ccface3a881b8c`。
已有普通群文件、角色、记忆与32例旧人工标签不变。

下一门：人工核对开发对照的来源关系与错误类型，再冻结独立确认材料与条件。
A1结构机制完成不等于语义门通过；不能只凭标签更多就推进下一行为变量。
如果信息视图独自收益不足，应保留负面结果，明确修订后续对照设计，不能默认添加辅助模型。
当前不实施A2；B/C/D的统一控制、社会动作和表达仍是独立后续步骤。
