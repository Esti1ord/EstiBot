"""Offline C1: vary rejection feedback only, never parsing or repair budgets."""
from __future__ import annotations

from .conversation_controller import REPAIR, protocol_error_code
from .conversation_social_plan import SocialController


_NOTES = {
    "json": "工具 arguments 不是合法的单个 JSON 对象。检查括号配对、逗号与引号，不加代码围栏或对象外文字。",
    "controller_duplicate_key": "JSON 对象中出现重复字段。同一对象里的每个键只保留一次，不能靠后一个值覆盖前一个。",
    "controller_standalone": "这次提交必须只有一个完整的控制工具调用，不能带正文、解释、其他调用或截断内容。计划被接受后再另轮表达。",
    "study_content_changed": "实验固定的 point、focus_refs、unresolved 必须与宿主提供的值完全相同，不能新增、删除或改写。请从固定条件重新提交，不改变动作/对象以外的条件。",
    "social_addressee_conflict": "顶层 addressee 与 turn_plan.addressee 指向不同对象。二者必须指向同一目录成员或全群；也可以省略顶层 addressee，仅保留计划对象。引用和@仍各自独立。",
    "social_action": "turn_plan.action 必须是工具 schema 列出的一个主动作名称，不是自定义标签或数组。",
    "controller_focus_refs": "focus_refs 只能选本轮来源目录中的编号。消息引用须用 message: 前缀加目录消息号，不能只填裸消息号；s/o 编号也须已在目录中。",
    "controller_plan_already_set": "计划已经接受。需要执行操作时先单独调用对应工具，再输出正文；确需补资料时先用仍开放的读取工具，读后再提交新计划，不重复提交旧计划。",
    "controller_plan": "turn_plan 必须是对象，只包含 schema 中列出的字段。",
    "social_plan": "turn_plan 必须是对象，包含 point、focus_refs、action 和 addressee。",
    "controller_point": "point 填1至240字的非空要点。",
    "controller_unresolved": "unresolved 可省略，或填最多4条、每条1至160字的字符串。",
    "controller_addressed_to_me": "本轮要求 addressed_to_me 时填写 JSON 布尔值 true 或 false，不用文字代替。",
    "controller_delivery": "发送对象、引用和提及必须使用发送目录中的对应人物/消息键。",
    "social_addressee": "turn_plan.addressee 使用 {kind:person,ref:人物键} 或 {kind:group,ref:空字符串}；字段名和值都须符合 schema。",
    "controller_reads_invalid": "本阶段单独调用仍开放的工具并按其 schema 填参数，不夹带正文或控制调用；操作工具一次只调用一个。读取已关闭时按现有资料完成计划或正文。",
    "controller_read_return_exhausted": "本轮已经用过表达后返回读取的机会。保持已接受计划，不再补读；如有仍开放的必要操作先执行，再按已有结果输出正文。",
    "controller_plan_missing": "尚未接受计划。先单独调用 choose_delivery 提交 turn_plan，下一轮再输出正文。",
}


class RepairController(SocialController):
    def repair_note(self, error: Exception) -> str:
        # Never expose exception text, raw JSON, identifiers or model content.
        code = protocol_error_code(error)
        note = _NOTES.get(code)
        return REPAIR + "\n" + note if note else REPAIR
