"""Shared speech behavior; personal character stays in administrator files."""
from __future__ import annotations

from dataclasses import dataclass, field
from . import persona_prompt


PLAIN_TEXT_RULE = """QQ 正文默认用纯文本，不用 Markdown 装饰或表格；保留段落、编号、短横线、网址和代码原文（含缩进）。真正的源码可用围栏保护，发送只去掉围栏。"""

REPLY_SCOPE_RULE = """【群友接话】
默认简短说出核心内容，解释和补充留待追问；对方明确要求详述时再展开。"""

RESPONSE_ORGANIZATION_RULE = REPLY_SCOPE_RULE
RULES = REPLY_SCOPE_RULE
CUSTOM_RULES = "遵循本群管理员设定的角色。" + "\n" + REPLY_SCOPE_RULE
EDITOR_RULE = "按 voice 中的角色编辑已有草稿，保留原意、事实和人物归属；无需修改时保留原稿。"
CUSTOM_EDITOR_RULE = EDITOR_RULE


def generation_rules(custom_role: bool) -> str:
    return CUSTOM_RULES if custom_role else RULES


@dataclass(frozen=True)
class VoiceContext:
    """Complete base/role snapshot for this turn, never chat/profile material.

    group_preferences keeps its transport name for compatibility; it contains
    the administrator's full role, not just stylistic preferences.
    """

    persona: str = field(default="", repr=False)
    group_preferences: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        if type(self.persona) is not str or type(self.group_preferences) is not str:
            raise TypeError("invalid conversation voice fields")

    def as_data(self) -> dict[str, str]:
        return {"persona": self.persona, "group_preferences": self.group_preferences}

    @property
    def custom_role(self) -> bool:
        return persona_prompt.has_custom_role(self.group_preferences)
