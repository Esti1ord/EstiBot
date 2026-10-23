# 直接回应与必要澄清

日期：2026-10-23。基线：`fbf034e`。用户指出 Esti 喜欢提问追问，要求不要用问题
回答问题。本阶段仅收紧提示词里的追问偏好，不改变参与、交流对象或模型选择。

## 原因与修改

原有回答组织规则虽要求不靠惯例追问撑话题，但没有明确区分直接作答与把问题
抛回去；默认角色仍有连续反问示例，部分兼容策略笼统允许“信息不足可以追问”。
本次统一为先回答能确定的部分，利用已有上下文或可用资料核对，不索取已经讲过
的信息；不知道或查不到时如实说明，不自动要求补资料。只在无法自行核实且缺失
条件会实质改变答案时，才简短澄清关键点。删去维持聊天、表现好奇或接梗而追加
的反问；用户明确要求提问、访谈、出题，以及引文/代码中的问句仍保留。

共享规则由 `conversation_voice.RESPONSE_ORGANIZATION_RULE` 承载，默认/独立
角色生成和可选编辑均使用。两个编辑分支明确允许删去草稿中的无必要追问，
但不补造缺失答案。默认 Esti 文件收紧相处方式，并把几个反问示例改为直接接话。
`prompt_service` 的搜索失败、uncertain、clarify 及兼容策略同步必要澄清边界；
不修改决定这些分支的分类逻辑，不修改冻结实验或历史负面夹具。

## 边界与验证

不按问号裁剪、不新增固定回话或拒绝规则，不强开编辑、不增加模型轮次或费用。
保留事实不确定性、归属、完整代码、必要详细解答和独立角色身份。未读取真实
聊天、未向 QQ 发送测试消息；语义效果需真实使用反馈，不能由提示词断言或 mock
回复推导实际追问率下降。

运行已有角色组合、主回答/编辑快照、social 编译及搜索规则一致性回归。修改
Python 共享规则后需重启现有服务；默认角色文件则按新请求重新读取。回滚还原
本次提示词文件并重启，不涉及数据库迁移或历史改写。对应文件的回滚点为
`fbf034e`；不要用全工作区回退覆盖其他已有改动。

## 工程验证

`GROUP_IDS=101,202 TARGET_GROUP_ID=101 venv/bin/python -m pytest -q
tests/test_group_role_prompts.py tests/test_role_policy_selection.py
tests/test_conversation_voice.py tests/test_persona_and_commands.py
tests/test_social_prompt_compiler.py tests/test_reply_compression.py
tests/test_reply_focus.py tests/test_search_rules_single_owner.py
tests/test_turn_understanding.py`：**201 passed，8.70 秒**。
首次较小范围运行因旧测试依赖 uncertainty 提示的既有措辞而有 1 个失败，
保留“自然说明目前缺的关键点”并加入必要澄清限制后，以上回归通过；未修改测试
或冻结失败夹具。Python 模块编译及 `git diff --check` 通过。

重启前确认 QQ 已连接在线，队列、worker 和 direct/proactive inflight 均为零；
私聊与主动发言关闭。

## 已部署检查点

实现提交：`4e311e7`。已重启现有服务，重启后第 25 秒确认健康检查成功，
QQ connected/online 均为 true；服务 active/running，自动重启次数为零。
结构化理解仍处于 active，私聊与主动发言仍关闭。本次启动已完成，日志聚合
没有 error priority 或 traceback。没有 QQ 测试发送或模型质量试验；本记录
证明更新已加载及服务可用，实际反问/追问频率仍需使用反馈确认。
