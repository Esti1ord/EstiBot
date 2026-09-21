"""Deterministic review of model reply formatting, not truth or topic policing.

Run before conversational assessment, QQ envelope construction and history writes.
Code/quoted examples are preserved; only recognized machinery is removed.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Literal


@dataclass(frozen=True)
class OutputReview:
    text: str = field(repr=False)
    status: Literal["accepted", "cleaned", "empty"]
    issues: tuple[str, ...] = ()


_BOT = r"(?:Esti1?lord|Esti|小E)"
_TRANSCRIPT = re.compile(rf"^\s*#\d{{1,4}}\s+{_BOT}(?:〔成员\d+〕)?\s*[:：]\s*", re.I)
_BOT_PREFIX = re.compile(rf"^\s*{_BOT}\s*[:：]\s*", re.I)
_MENTION = re.compile(r"^\s*(?:@\d{5,12}(?!\d)|\[CQ:(?:at|reply),[^\]\n]*\])\s*")
_MARK = re.compile(r"^\s*(?:⟦回复\s*(?:#\d{1,4}|更早的消息)⟧|⟦\d{2}-\d{2} \d{2}:\d{2}⟧)\s*")
_INTERNAL_TAG = re.compile(r"(?:〔成员\d+〕|⟦(?:拥有者|你|同名\d+|依据[:：][^⟧\n]*)⟧)")
_TOOL = re.compile(r"<\s*[｜|](?:DSML[｜|])?\s*(?:tool_calls|tool_call|invoke|function_calls)\b|<\s*(?:tool_calls?|function_call|invoke|antml:invoke)\b", re.I)
_INLINE_CODE = re.compile(r"(`+)(.*?)(?<!`)\1(?!`)")
_EMPHASIS = re.compile(r"(?<![\w*])(\*{2,3})(?=\S)(.+?)(?<=\S)\1(?![\w*])")


def review_reply_format(value: object) -> OutputReview:
    """Return cleaned body plus fixed issue codes; no IO, retries or raw logs.

    Ambiguous bare #numbers and arbitrary speaker names are not stripped.
    A tool-call tail is cut as a unit, never turned into visible argument text.
    """
    if type(value) is not str:
        return OutputReview("", "empty", ("invalid_type",))
    issues: list[str] = []

    def note(code: str) -> None:
        if code not in issues:
            issues.append(code)

    text = value.replace("\r\n", "\n").strip("\n\r")
    if "\x00" in text:
        text = text.replace("\x00", "")
        note("control_character")
    if re.match(r"(?i)^<think>", text):
        end = re.search(r"(?i)</think>", text)
        text = text[end.end():].lstrip() if end else ""
        note("reasoning_block")
    lines: list[str] = []
    fence = ""
    for original in text.splitlines():
        stripped = original.lstrip()
        marker = re.match(r"(`{3,}|~{3,})", stripped)
        if marker:
            if not fence:
                fence = marker[1]
            elif marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                fence = ""
            lines.append(original)
            continue
        if fence or stripped.startswith((">", "“", "「", "『", '"')) or original.startswith(("    ", "\t")):
            lines.append(original)
            continue
        if re.fullmatch(r"(?i)\[assistant\]|<\|assistant\|>", stripped):
            note("role_marker")
            continue
        if re.fullmatch(r"(?i)\[(?:user|system)\]|<\|(?:user|system)\|>", stripped):
            note("foreign_role_tail")
            break
        if re.fullmatch(r"(?i)<\s*SILENT\s*>", stripped):
            note("silence_marker")
            continue
        if re.match(r"^⟦检索记录⟧", stripped):
            note("trace_marker")
            continue
        line = original
        # Inline code shields literal examples from markup interpretation.
        chunks: list[str] = []
        cursor = 0
        cutoff = False
        for match in list(_INLINE_CODE.finditer(line)) + [None]:
            end = match.start() if match else len(line)
            plain = line[cursor:end]
            tool = _TOOL.search(plain)
            if tool:
                plain = plain[:tool.start()]
                note("tool_call_tail")
                cutoff = True
            clean, count = _INTERNAL_TAG.subn("", plain)
            if count:
                note("identity_marker")
            clean, count = _EMPHASIS.subn(r"\2", clean)
            if count:
                note("markdown_emphasis")
            chunks.append(clean)
            if cutoff or match is None:
                break
            chunks.append(match[0])
            cursor = match.end()
        line = "".join(chunks)
        # Markdown may wrap a transcript label. Remove the exposed label in
        # this pass; every iteration strictly removes characters.
        while True:
            previous = line
            line, count = re.subn(r"^\s{0,3}#{1,6}\s+(?!\d)", "", line)
            if count:
                note("markdown_heading")
            for rx, code in ((_MARK, "quote_marker"), (_TRANSCRIPT, "transcript_prefix"),
                             (_BOT_PREFIX, "speaker_prefix"), (_MENTION, "leading_mention")):
                line, count = rx.subn("", line, count=1)
                if count:
                    note(code)
            if line == previous:
                break
        lines.append(line)
        if cutoff:
            break
    result = "\n".join(lines).strip("\n\r").rstrip()
    if not result.strip():
        result = ""
    # CQ codes execute even inside code fences in QQ. Preserve examples visually
    # but make them inert; real reply/at segments are attached by the adapter later.
    if "[CQ:" in result:
        result = result.replace("[CQ:", "［CQ:")
        note("cq_literal")
    status = "empty" if not result else "cleaned" if issues else "accepted"
    return OutputReview(result, status, tuple(issues))
