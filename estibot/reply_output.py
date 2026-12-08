"""Deterministic review of model reply formatting, not truth or topic policing.

Run before conversational assessment, QQ envelope construction and history writes.
Code/quoted examples are preserved; only recognized machinery is removed.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
import unicodedata
from typing import Literal


@dataclass(frozen=True)
class OutputReview:
    text: str = field(repr=False)
    status: Literal["accepted", "cleaned", "empty"]
    issues: tuple[str, ...] = ()


_BOT = r"(?:Esti1?lord|Esti|小E)"
_TRANSCRIPT = re.compile(rf"^\s*#\d{{1,4}}\s+{_BOT}(?:〔成员\d+〕)?\s*[:：]\s*", re.I)
_BOT_PREFIX = re.compile(rf"^\s*{_BOT}\s*[:：]\s*", re.I)
_TOOL_NAMES_RE = (
    r"(?:send_text|send_meme|finish_reply|skip_reply|choose_delivery|send_sticker|send_pjsk_sticker"
    r"|sing_song|recall_memory|search_history|query_history|search_images|open_images"
    r"|web_search|read_url|read_evidence|read_shared_message|read_group_file"
    r"|save_memory_note|delete_memory_note|set_reminder|list_reminders|cancel_reminder"
    r"|calculate|draw|speak|moderate_user|set_proactive_threshold|wordcloud|daily_report"
    r"|sticker_catalog|make_sticker|resend_draw|stat|jrrp|show_context)"
)
_TOOL_NAME_EXACT = re.compile(rf"^(?:functions\.)?{_TOOL_NAMES_RE}$", re.I)
_ORPHAN_TOOL_ACTION_TAIL = re.compile(r"^\s*(?:发送|已发送|发出|执行|调用|完毕)[。！!.]?\s*$")


def is_send_text_tool_json(obj: object) -> bool:
    """Recognize bare send_text tool-call payloads (batch messages or delivery-controlled text)."""
    if type(obj) is not dict or not obj:
        return False
    keys = set(obj.keys())
    allowed = {"text", "messages", "end_turn", "addressee", "reply_to", "mentions"}
    if not keys <= allowed or ("text" in keys and "messages" in keys):
        return False
    if "end_turn" in obj and type(obj["end_turn"]) not in (bool, str):
        return False
    if "messages" in obj:
        msgs = obj["messages"]
        if type(msgs) is not list or not 1 <= len(msgs) <= 5:
            return False
        bubble_allowed = {"text", "addressee", "reply_to", "mentions"}
        return all(
            type(m) is dict and bool(m) and set(m.keys()) <= bubble_allowed and type(m.get("text")) is str
            for m in msgs
        )
    if "text" in obj and type(obj["text"]) is str:
        # Bare {"text": "..."} alone can be literal user data; require at least one delivery/turn control key.
        return bool(keys & {"end_turn", "addressee", "reply_to", "mentions"})
    return False


def is_internal_tool_json(obj: object) -> bool:
    """Recognize EstiBot tool-call / controller argument dicts serialized directly into prose."""
    if type(obj) is not dict or not obj:
        return False
    if is_send_text_tool_json(obj):
        return True
    keys = set(obj.keys())
    # Participation / delivery / opt-out controller schemas (choose_delivery, skip_reply)
    control_allowed = {
        "opt_out_minutes", "addressed_to_me", "addressee", "reply_to", "mentions",
        "turn_plan", "output_mode", "voice_script", "voice_translation",
    }
    if keys <= control_allowed and bool(
        keys & {"opt_out_minutes", "addressed_to_me", "turn_plan", "reply_to", "mentions", "addressee", "voice_script"}
    ):
        return True
    # Planner / generic tool wrapper JSON: {"tool": "send_text", "args": {...}}
    if keys <= {"tool", "args", "arguments"} and type(obj.get("tool")) is str and _TOOL_NAME_EXACT.fullmatch(obj["tool"].strip()):
        return True
    if keys <= {"name", "args", "arguments"} and type(obj.get("name")) is str and _TOOL_NAME_EXACT.fullmatch(obj["name"].strip()):
        return True
    # send_meme
    if "meme_id" in keys and keys <= {"meme_id", "reply_to"} and type(obj.get("meme_id")) is str:
        return True
    # History / memory / image search arguments (including hallucinated keyword/keywords variants)
    history_allowed = {
        "query", "keyword", "keywords", "days", "hours", "speaker", "after", "before",
        "order", "mention", "reply_to", "direction", "message_type", "scope", "forward_speaker",
        "limit", "cursor", "topic", "mode", "message", "offset", "find", "before_count", "after_count",
    }
    if keys <= history_allowed and (
        (("keyword" in keys or "keywords" in keys) and bool(keys & {"limit", "days", "hours", "speaker", "scope", "order", "cursor"}))
        or ("query" in keys and bool(keys & {"limit", "days", "hours", "speaker", "scope", "order", "cursor", "forward_speaker", "direction", "topic"}))
        or ("mode" in keys and "message" in keys)
    ):
        return True
    # Vision / reminder / note / source reader arguments
    if keys == {"images", "question"} and type(obj.get("images")) is list:
        return True
    if keys == {"reminder_id"} and type(obj.get("reminder_id")) is str:
        return True
    if keys == {"note_id"} and type(obj.get("note_id")) is str:
        return True
    if "message" in keys and bool(keys & {"daily_time", "run_at"}) and keys <= {"message", "daily_time", "run_at"}:
        return True
    if keys <= {"source", "previous", "record", "file", "url", "offset", "limit", "find"} and bool(keys & {"source", "previous", "record"}):
        return True
    return False


def _strip_unfenced_tool_json_blocks(text: str) -> tuple[str, bool]:
    """Remove unfenced, unquoted multi-line or single-line internal tool JSON objects."""
    if "{" not in text:
        return text, False
    decoder = json.JSONDecoder()
    out: list[str] = []
    pos = 0
    n = len(text)
    fence = ""
    stripped_any = False

    while pos < n:
        line_end = text.find("\n", pos)
        if line_end < 0:
            line_end = n
        line = text[pos:line_end]
        lstripped = line.lstrip()
        marker = re.match(r"(`{3,}|~{3,})", lstripped)
        if marker:
            if not fence:
                fence = marker[1]
            elif marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                fence = ""
            out.append(text[pos : min(n, line_end + 1)])
            pos = min(n, line_end + 1)
            continue

        if (
            not fence
            and not line.startswith(("    ", "\t"))
            and lstripped.startswith("{")
        ):
            brace_idx = pos + (len(line) - len(lstripped))
            try:
                parsed, end_idx = decoder.raw_decode(text, brace_idx)
            except (ValueError, RecursionError):
                parsed, end_idx = None, pos
            if is_internal_tool_json(parsed):
                # Only strip if nothing non-whitespace follows on the closing line
                tail_nl = text.find("\n", end_idx)
                if tail_nl < 0:
                    tail_nl = n
                if not text[end_idx:tail_nl].strip():
                    stripped_any = True
                    pos = min(n, tail_nl + 1)
                    continue

        out.append(text[pos : min(n, line_end + 1)])
        pos = min(n, line_end + 1)

    cleaned = "".join(out)
    if stripped_any and _ORPHAN_TOOL_ACTION_TAIL.fullmatch(cleaned):
        cleaned = ""
    return cleaned, stripped_any
_SERIALIZED_TOOL_CALL_LINE = re.compile(
    rf"^\s*(?:[【\[<（(]\s*)?(?:functions\.)?{_TOOL_NAMES_RE}(?:\s*[】\]>）)])?"
    r"(?:"
    r"\s*\(.*\)\s*$"
    r"|\s*[:：]?\s*[\{\[].*"
    r"|\s+(?:https?://\S+|[A-Za-z_]\w*\s*=).*"
    r")",
    re.I,
)
_TOOL_PREFIX = re.compile(
    rf"^\s*(?:[【\[<（(]\s*)?(?:functions\.)?{_TOOL_NAMES_RE}(?:\s*[】\]>）)])?\s*[:：]\s*",
    re.I,
)
_TOOL_NAME_ONLY_LINE = re.compile(
    rf"^\s*(?:[【\[<（(]\s*)?(?:functions\.)?{_TOOL_NAMES_RE}(?:\(\s*\{{?\s*\}}?\s*\))?(?:\s*[】\]>）)])?\s*[:：]?\s*$",
    re.I,
)
_MENTION = re.compile(r"^\s*(?:@\d{5,12}(?!\d)|\[CQ:(?:at|reply),[^\]\n]*\])\s*")
_MARK = re.compile(r"^\s*(?:⟦回复\s*(?:#\d{1,4}|更早的消息)⟧|⟦\d{2}-\d{2} \d{2}:\d{2}⟧)\s*")
_INTERNAL_TAG = re.compile(r"(?:〔成员\d+〕|⟦(?:拥有者|你|同名\d+|依据[:：][^⟧\n]*)⟧)")
_END_TURN_MARKER = re.compile(
    r"(?i)^\s*(?:finish_reply(?:\(\s*\{?\s*\}?\s*\))?"
    r"|[【\[<（(]\s*(?:对话结束|结束对话|本轮结束|回复结束|结束回复"
    r"|END(?:[_\s-]*OF[_\s-]*(?:TURN|REPLY|CONVERSATION))?)\s*[】\]>）)])\s*$"
)
_CONTROL_MARKER_LINE = re.compile(
    r"(?i)^(?:<\s*SILENT\s*>"
    r"|[【\[<（(]\s*(?:对话结束|结束对话|本轮结束|回复结束|结束回复"
    r"|无需回复|无需发言|不需要回复|不回复|不发言|保持沉默|沉默"
    r"|SILENT|END(?:[_\s-]*OF[_\s-]*(?:TURN|REPLY|CONVERSATION))?)\s*[】\]>）)]"
    r"|(?:finish_reply|skip_reply)(?:\(\s*\{?\s*\}?\s*\))?)\s*$"
)


def is_end_turn_marker(value: object) -> bool:
    return type(value) is str and bool(_END_TURN_MARKER.fullmatch(value))
_TOOL = re.compile(r"<\s*[｜|](?:DSML[｜|])?\s*(?:tool_calls|tool_call|invoke|function_calls)\b|<\s*(?:tool_calls?|function_call|invoke|antml:invoke)\b", re.I)
_INLINE_CODE = re.compile(r"(`+)(.*?)(?<!`)\1(?!`)")
_EMPHASIS = re.compile(r"(?<![\w*])(\*{2,3})(?=\S)(.+?)(?<=\S)\1(?![\w*])")


_TEXT_LINK = re.compile(r"!?\[([^\]\n]*)\]\((https?://[^\s()]*(?:\([^\s()]*\)[^\s()]*)*)\)")
_TEXT_URL = re.compile(r"https?://[^\s<>]+")
_TEXT_BOLD = re.compile(r"(?<![A-Za-z0-9_*])(\*{2,3})(?=\S)(.+?)(?<=\S)\1(?![A-Za-z0-9_*])")
_TEXT_UNDER = re.compile(r"(?<!\w)(_{2,3})(?=\S)(.+?)(?<=\S)\1(?!\w)")
_TEXT_ITALIC = re.compile(r"(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])")
# Escaped paragraph breaks are presentation artifacts in prose, not a request
# to JSON/unicode-decode the body. A lone \n before ASCII letters is ambiguous
# (paths, LaTeX commands); leave it literal. Code/quoted spans are shielded below.
_PROSE_NEWLINE = re.compile(r"(?<!\\)(?:(?:\\r\\n|\\n){2,}|(?:\\r\\n|\\n)(?![A-Za-z_]))")
_QUOTED_TEXT = re.compile(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|“[^”]*”|「[^」]*」|『[^』]*』''')
_RULE_LINE = re.compile(r"^ {0,3}(?:(?:\*\s*){3,}|(?:-\s*){3,}|(?:_\s*){3,})$")


def _plain_prose(line: str) -> str:
    """Remove display syntax; ambiguous identifiers and arithmetic stay literal."""
    line = re.sub(r"^ {0,3}#{1,6}\s+", "", line)
    line = re.sub(r"^ {0,3}>(?!\s*[\d=])\s?", "", line)
    line = re.sub(r"^(\s*)[*+]\s+", r"\1- ", line)
    line = _TEXT_BOLD.sub(r"\2", line)
    # __init__ and similar standalone names are valid text, not decoration.
    line = _TEXT_UNDER.sub(lambda m: m[0] if re.fullmatch(r"[A-Za-z_]\w*", m[2]) else m[2], line)
    return _TEXT_ITALIC.sub(r"\1", line)


def _plain_line(line: str) -> str:
    # Shield literal contents before removing enclosing emphasis. The prefix is
    # chosen absent from the input, so user text cannot collide with these slots.
    prefix = "\x01plain"
    while prefix in line:
        prefix += "_"
    parts, literals = [], []
    cursor = 0
    while cursor < len(line):
        matches = [(m, kind) for rx, kind in ((_INLINE_CODE, "code"), (_TEXT_LINK, "link"), (_TEXT_URL, "url"),
                                                     (_QUOTED_TEXT, "quote"))
                   if (m := rx.search(line, cursor)) is not None]
        if not matches:
            break
        match, kind = min(matches, key=lambda item: item[0].start())
        literal = (match[2] if kind == "code" else
                   _plain_prose(match[1]) + (" " if match[1] else "") + match[2] if kind == "link" else match[0])
        parts.extend((line[cursor:match.start()], prefix + str(len(literals)) + "\x02"))
        literals.append(literal)
        cursor = match.end()
    parts.append(line[cursor:])
    prose = "".join(parts)
    def linebreak(match):
        # A standalone escape token surrounded by whitespace may be the
        # subject of the sentence. Preserve it without guessing the topic.
        after = prose[match.end():match.end() + 1]
        before = prose[:match.start()].rstrip()[-1:]
        if (match[0] in (r"\n", r"\r\n")
                and (not before or not unicodedata.category(before).startswith('P'))):
            return match[0]
        if (match[0] in (r"\n", r"\r\n")
                and prose[max(0, match.start() - 1):match.start()].isspace()
                and (not after or after.isspace() or unicodedata.category(after).startswith('P'))):
            return match[0]
        return match[0].replace(r"\r\n", "\n").replace(r"\n", "\n")
    prose = _PROSE_NEWLINE.sub(linebreak, prose)
    rendered = "\n".join(_plain_prose(part) for part in prose.split("\n"))
    for index, literal in enumerate(literals):
        rendered = rendered.replace(prefix + str(index) + "\x02", literal)
    return rendered


def _table_cells(line: str) -> list[str] | None:
    if not line.strip().startswith("|") or not line.strip().endswith("|"):
        return None
    return [cell.strip().replace(r"\|", "|") for cell in re.split(r"(?<!\\)\|", line.strip()[1:-1])]


def plain_text_reply(value: str) -> str:
    """Convert the final body once, after review/editing and before send/storage.

    QQ prose retains its line breaks with no blank lines between paragraphs. Code contents retain all characters, spacing
    and line breaks; only their surrounding fences/backticks are removed. Do not
    rerun this conversion on an already converted body: code may itself describe
    Markdown. No model call, message splitting or answer-length rule is involved.
    """
    # A requested JSON object/array is data, including formatting in its strings.
    if value.lstrip().startswith(("{", "[")):
        try:
            if isinstance(json.loads(value), (dict, list)):
                return value
        except (ValueError, RecursionError):
            pass
    lines = value.replace("\r\n", "\n").split("\n")
    output: list[str] = []
    fence = ""
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if fence:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}\s*", line):
                fence = ""
            else:
                output.append(line)
            continue
        marker = re.fullmatch(r" {0,3}(`{3,}|~{3,})[^`~]*", line)
        if marker:
            fence = marker[1]
            continue
        if not line.strip():
            continue
        # Indented code and explicitly quoted original text stay literal.
        if line.startswith(("    ", "\t")) or line.lstrip().startswith(('“', '「', '『', '"')):
            output.append(line)
            continue
        if _RULE_LINE.fullmatch(line):
            continue
        headers = _table_cells(line)
        separators = _table_cells(lines[index]) if index < len(lines) else None
        if (headers and len(headers) >= 2 and separators and len(headers) == len(separators)
                and all(re.fullmatch(r":?-{3,}:?", cell) for cell in separators)):
            rows = []
            end = index + 1
            while end < len(lines):
                cells = _table_cells(lines[end])
                if cells is None or len(cells) != len(headers):
                    break
                rows.append(cells)
                end += 1
            if rows:
                for cells in rows:
                    output.append("；".join(f"{_plain_line(h)}：{_plain_line(c)}" for h, c in zip(headers, cells)))
                index = end
                continue
        output.extend(part for part in _plain_line(line).split("\n") if part.strip())
    return "\n".join(output).strip("\r\n")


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
    text, stripped_tool_json = _strip_unfenced_tool_json_blocks(text)
    if stripped_tool_json:
        note("tool_call_tail")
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
        if _CONTROL_MARKER_LINE.fullmatch(stripped):
            note("silence_marker")
            continue
        if _TOOL_NAME_ONLY_LINE.fullmatch(stripped):
            note("tool_prefix")
            continue
        if _SERIALIZED_TOOL_CALL_LINE.fullmatch(stripped):
            note("tool_call_tail")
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
                             (_BOT_PREFIX, "speaker_prefix"), (_TOOL_PREFIX, "tool_prefix"),
                             (_MENTION, "leading_mention")):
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
