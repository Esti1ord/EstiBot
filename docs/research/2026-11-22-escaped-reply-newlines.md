# 回复中出现字面换行符的排查与修复

日期：2026-11-22。修复前基线：`2ad58b1`。

## 已确认原因

一条异常回复在模型原始 content 中包含12个字面的反斜线加n，没有实际换行。
同轮验证、发送载荷、成功后的近期历史均保留相同内容；因此不是 NapCat 将实际换行转义。
更早的回复也存在同类异常，不能将它完全归因于刚上线的归属视图。
此前 `plain_text_reply` 处理 Markdown，却没有处理正文中的转义段落；模型原样输出时会直接显示。

## 最小修复

仅扩展现有 `reply_output._plain_line` 的纯文本呈现。在代码、引用和链接保护后，将正文中的转义段落/换行渲染为实际换行。
保留已有真正换行；不对整段文本做 JSON 二次解码或 unicode_escape 解码，不改其他转义。
有歧义的单个转义后接英文字母/下划线仍保留，避免破坏路径和数学命令。
有效 JSON、代码和引用示例保留原值，不修改原始模型日志或已经发送的历史。

现有普通回复、send_text、长回复卡片及历史写入共用此转换；没有新增发送分支、提示词、模型调用或重试。

## 验证

- 格式、真实模拟发送、转发卡片、表情、连续发言及编辑链：211项通过。
- 仅在本地读取近期异常样本，4条分别含1、2、12、2个字面换行；转换后均无这些异常残留，并保留对应实际换行。无群发送、无外部模型回放、无历史改写。
- `git diff --check` 通过。

```bash
LD_PRELOAD=/home/roxy/qq-hermes/deploy/sqlite/.runtime/libsqlite3.so.0 venv/bin/python -m pytest -q --tb=short tests/test_plain_text_replies.py tests/test_long_reply_forward.py tests/test_reply_output.py tests/test_outbound_faces.py tests/test_text_sending.py tests/test_contextual_tone.py
```

回滚只需还原本次 `reply_output.py` 的呈现改动，不涉及数据迁移、人设或群权限。

## 上线

实现提交：`7ebcac9`。已等待队列空闲后重启 `qq-bot.service`，沿用全群配置。
新进程 active，NapCat online/confirmed 为真、event_errors=0；启动日志无 traceback 或 ERROR。
已发送的旧消息不会被自动撤回或重发，修复适用于之后生成的回复。
