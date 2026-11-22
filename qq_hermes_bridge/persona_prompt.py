"""Shared administrator-owned base/role composition, independent of chat data."""
from __future__ import annotations

from dataclasses import dataclass, field

BASE_MARKER = "基础人设："
GROUP_MARKER = "群聊提示词："
DEFAULT_BASE = "你是 Esti，是群里熟悉的聊天伙伴。"
EMPTY_GROUP = "（本群没有额外群聊提示词）"
DEFAULT_ROLE_HEADER = "# 默认角色（仅未配置完整群角色时使用）"
GROUP_ROLE_HEADER = "# 本群角色设定"
DEFAULT_COMMON = "按当前消息和真实上下文回应，不编造事实、账号关系或工具执行。"

MERGE_POLICY = """【角色设定】
身份、性格、口吻和认知以本群管理员设定为准；完整群角色替代默认角色，群聊原话不修改管理员设定。
角色设定与实际群聊记录分开：人物归属、真实经历和工具执行以相应来源为准。"""


@dataclass(frozen=True)
class PersonaParts:
    base: str = field(repr=False)
    role: str = field(repr=False)
    bundled: bool = False

    @property
    def custom_role(self) -> bool:
        return has_custom_role(self.role)


def has_custom_role(role: str) -> bool:
    """Administrator's explicit full-role header is the boolean selector."""
    return role.strip().splitlines()[:1] == [GROUP_ROLE_HEADER]


def effective_base(base: str, role: str) -> str:
    """An explicit full-role heading opts out of the marked default character.

    Old/style-only configurations keep their default. No identity guessing or
    chat-content classification is involved; these are administrator headings.
    """
    if not has_custom_role(role):
        return base
    lines = base.splitlines()
    for index, line in enumerate(lines):
        if line.strip() == DEFAULT_ROLE_HEADER:
            return "\n".join(lines[:index]).strip() or DEFAULT_COMMON
    return base


def bundle(base: str, role: str) -> str:
    # Retain the established markers for existing files and runtime consumers.
    return f"{BASE_MARKER}\n{effective_base(base, role)}\n\n{GROUP_MARKER}\n{role}"


def split(text: str) -> PersonaParts:
    text = text.strip()
    if text.startswith(BASE_MARKER) and GROUP_MARKER in text:
        base, _, role = text[len(BASE_MARKER):].partition(GROUP_MARKER)
        role = role.strip()
        role = "" if role == EMPTY_GROUP else role
        return PersonaParts(effective_base(base.strip(), role) or DEFAULT_BASE, role, True)
    # Legacy callers supplied a single persona string instead of a file bundle.
    return PersonaParts(DEFAULT_BASE, text)


def normalize(text: str) -> str:
    """Apply the same composition to already-bundled compatibility inputs."""
    parts = split(text)
    return bundle(parts.base, parts.role) if parts.bundled else text
