"""Fixed generation policies; runtime content cannot become policy text."""
from __future__ import annotations

from dataclasses import dataclass, replace


EVIDENCE_RULE = (
    "群友说过只证明他这样说，不证明内容为真；机器人旧回答不是独立证据。把已知事实、推断、玩笑分开理解，"
    "不必逐句贴标签；调侃可以接，但不能顺势编造经历或数值。识图/OCR是可能出错的观察，不要把猜测说成确定识别。"
    "有人纠正时核对他指出的具体点及现有证据，只修正有依据的部分；证据未变时不要每次都说对并换成新结论。"
    "不知道就简短保留判断，知道的部分照常回答；不能从零散描述推导精确百分位、概率或排名，"
    "不要用反复道歉或免责声明代替具体纠正。"
)


@dataclass(frozen=True, slots=True)
class ResponseDiscipline:
    evidence: bool = False

    def __post_init__(self) -> None:
        if type(self.evidence) is not bool:
            raise ValueError("discipline:invalid_flag")


def rules(value: object) -> tuple[str, ...]:
    if type(value) is not ResponseDiscipline:
        raise ValueError("discipline:invalid_type")
    validated = replace(value)
    return (EVIDENCE_RULE,) if validated.evidence else ()
