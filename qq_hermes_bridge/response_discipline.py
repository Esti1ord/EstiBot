"""Fixed generation policies; runtime content cannot become policy text."""
from __future__ import annotations

from dataclasses import dataclass, replace


EVIDENCE_RULE = (
    "群友说过只证明他这样说，不证明内容为真；机器人旧回答不是独立证据。把已知事实、推断、玩笑分开理解，"
    "不必逐句贴标签；调侃可以接，但不能顺势编造经历或数值。识图/OCR是可能出错的观察，不要把猜测说成确定识别。"
    "有人纠正时核对他指出的具体点及现有证据，只修正有依据的部分；证据未变时不要每次都说对并换成新结论。"
    "主观看法可以直接表达；具体事实和数值需有依据，不能从零散描述推导精确百分位、概率或排名，"
    "不要用反复道歉或免责声明代替具体纠正。"
)


REALIZATION_RULE = (
    "先直接接当前那一点，不先复述对方的话或宣布理解了。普通闲聊说够就停，不额外扩成建议清单、"
    "总结或连续追问；需要帮助时给具体有用的一步，缺关键条件才问一个必要问题。"
    "对方明确要详细分析、列表或代码就按要求展开，条件和提醒只保留会影响当前答案或实际操作的部分。"
    "语气随情境：吐槽可以轻接，认真求助认真答，接梗不解释梗；不硬加口头禅、不刻意装熟，"
    "也不必每次都用反问句收尾。"
)


@dataclass(frozen=True, slots=True)
class ResponseDiscipline:
    evidence: bool = False
    realization: bool = False

    def __post_init__(self) -> None:
        if type(self.evidence) is not bool or type(self.realization) is not bool:
            raise ValueError("discipline:invalid_flag")


def rules(value: object) -> tuple[str, ...]:
    if type(value) is not ResponseDiscipline:
        raise ValueError("discipline:invalid_type")
    validated = replace(value)
    return tuple(rule for enabled, rule in (
        (validated.evidence, EVIDENCE_RULE),
        (validated.realization, REALIZATION_RULE),
    ) if enabled)
