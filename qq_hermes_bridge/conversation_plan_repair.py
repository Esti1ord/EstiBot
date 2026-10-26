"""Offline C1: vary rejection feedback only, never parsing or repair budgets."""
from __future__ import annotations

import json

from .conversation_controller import REPAIR
from .conversation_social_plan import SocialController


_NOTES = {
    "json": "工具 arguments 不是合法的单个 JSON 对象。检查括号配对、逗号与引号，不加代码围栏或对象外文字。",
    "controller_duplicate_key": "JSON 对象中出现重复字段。同一对象里的每个键只保留一次，不能靠后一个值覆盖前一个。",
    "controller_standalone": "这次提交必须只有一个完整的控制工具调用，不能带正文、解释、其他调用或截断内容。计划被接受后再另轮表达。",
    "study_content_changed": "实验固定的 point、focus_refs、unresolved 必须与宿主提供的值完全相同，不能新增、删除或改写。请从固定条件重新提交，不改变动作/对象以外的条件。",
    "social_addressee_conflict": "顶层 addressee 与 turn_plan.addressee 指向不同对象。二者必须指向同一目录成员或全群；也可以省略顶层 addressee，仅保留计划对象。引用和@仍各自独立。",
    "social_action": "turn_plan.action 必须是工具 schema 列出的一个主动作名称，不是自定义标签或数组。",
}


class RepairController(SocialController):
    def repair_note(self, error: Exception) -> str:
        # Never expose exception text, raw JSON, identifiers or model content.
        if isinstance(error, json.JSONDecodeError):
            code = "json"
        elif type(error) is ValueError and len(error.args) == 1 and type(error.args[0]) is str:
            code = error.args[0]
        else:
            code = ""
        note = _NOTES.get(code)
        return REPAIR + "\n" + note if note else REPAIR
