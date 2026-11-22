"""Offline C1: vary rejection feedback only, never parsing or repair budgets."""
from __future__ import annotations

from .conversation_controller import protocol_error_code
from .conversation_social_plan import SocialController


_NOTES = {
    "json": "工具 arguments 不是合法的单个 JSON 对象。检查括号配对、逗号与引号，不加代码围栏或对象外文字。",
    "controller_duplicate_key": "JSON 对象中出现重复字段。同一对象里的每个键只保留一次，不能靠后一个值覆盖前一个。",
    "controller_standalone": "这次提交必须只有一个完整的控制工具调用，不能带正文、解释、其他调用或截断内容。计划被接受后再另轮表达。",
    "study_content_changed": "实验固定的 point、focus_refs、unresolved 必须与宿主提供的值完全相同，不能新增、删除或改写。请从固定条件重新提交，不改变动作/对象以外的条件。",
    "social_addressee_conflict": "交流对象只填写 turn_plan.addressee，省略顶层 addressee。引用和@仍各自独立。",
    "social_action": "turn_plan.action 必须是工具 schema 列出的一个主动作名称，不是自定义标签或数组。",
    "controller_focus_refs": "focus_refs 只能选本轮来源目录中的编号。消息引用须用 message: 前缀加目录消息号，不能只填裸消息号；s/o 编号也须已在目录中。",
    "controller_plan_already_set": "计划已经接受。需要执行操作时先单独调用对应工具，再输出正文；确需补资料时先用仍开放的读取工具，读后再提交新计划，不重复提交旧计划。",
    "controller_plan": "turn_plan 只需 point；可选 focus_refs、unresolved、action、addressee。reply_to、mentions 可放在顶层或计划内，不要加入其他字段。",
    "controller_delivery_conflict": "顶层与 turn_plan 内的同一发送字段给出了不同值。只保留你实际要用的一份 reply_to、mentions、addressed_to_me 或 opt_out_minutes。",
    "social_plan": "turn_plan 必须是对象，只需 point。其他计划字段均可省略。",
    "controller_point": "point 填1至240字的非空要点。",
    "controller_unresolved": "unresolved 可省略，或填最多4条、每条1至160字的字符串。",
    "controller_addressed_to_me": "本轮要求 addressed_to_me 时填写 JSON 布尔值 true 或 false，不用文字代替。",
    "controller_delivery": "发送对象、引用和提及必须使用发送目录中的对应人物/消息键。",
    "social_addressee": "turn_plan.addressee 可省略以回应当前发言者，或填目录人物键、空字符串表示全群；也支持 kind/ref 对象。不要填不存在的账号或自己。",
    "controller_reads_invalid": "按 schema 调用本阶段开放的工具；操作工具一次只调用一个，不混入控制调用。读取已关闭时使用已有资料。",
    "controller_plan_missing": "尚未接受计划。先单独调用 choose_delivery 提交 turn_plan，下一轮再输出正文。",
}


class RepairController(SocialController):
    def repair_note(self, error: Exception) -> str:
        # Never expose exception text, raw JSON, identifiers or model content.
        code = protocol_error_code(error)
        note = _NOTES.get(code)
        if self.plan_optional and code == 'controller_plan_missing':
            note = '先确认是否参与，或单独 skip_reply 保持沉默。'
        base = super().repair_note(error)
        return base + "\n" + note if note else base
