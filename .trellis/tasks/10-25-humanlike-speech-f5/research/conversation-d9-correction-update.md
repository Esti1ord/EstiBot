# D9 / S3：用当前计划承接纠正

日期：2026-11-02；基线/回滚点 `420b605`。用户授权继续完成八步计划，同时保持最简实现。

只在已有控制器计划前加入一条指导：定位被纠正的旧话，结合原消息/图片重新判断；
旧机器人回答不能给自己作证；若主体/条件改变，更新现有 point；用户纠正也可能有误。
不增加跨轮状态表、自动认错分类器、永久争议记录或新模型。当前请求仍自行选择已有工具。
这直接针对 D5 的“用旧猜测抵抗纠正”，不替代长期记忆的 supersedes/retractions。

验证沿用现有指代/计划/来源交接回归；它们证明提示注入、原流程和删除边界，不能证明
模型必然接受正确纠正。后续真实语境验收需同时包含正确纠正、错误纠正、仅语气质疑、
纠正另一人的信息和重新读原图，不以一律认错作为通过标准。

没有新增隐私流向、持久化、参与范围或模型调用；主动发言保持关闭。仅撤销本步提交
即可回滚，不覆盖其他工作。

验证命令：`./venv/bin/python scripts/verify-tests.py --output-dir /tmp/esti-s3-tests tests/test_conversation_attribution.py tests/test_address_semantics.py tests/test_conversation_controller.py tests/test_conversation_source_handoff.py tests/test_expression_rule_retirement.py`。
结果：80 passed，0 failed/error/skipped，pytest_exit_code=0，totals_match=true。
