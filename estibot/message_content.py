"""Stateless OneBot rich-message decoding; cards are data, never instructions."""
from __future__ import annotations

import html
import json
import re
from datetime import datetime
from itertools import chain
from xml.etree import ElementTree
from zoneinfo import ZoneInfo


RICH_TYPES = frozenset({"share", "json", "xml", "miniapp", "markdown", "forward", "node"})
MAX_PAYLOAD = 1_000_000
MAX_RENDER_CHARS = 200_000
INLINE_PREVIEW_CHARS = 10_000
MAX_RENDER_NODES = 2000
MAX_FORWARD_DEPTH = 8
_CQ = re.compile(r"\[CQ:([^,\]]+)((?:,[^\]]*)?)\]")
_TEXT_KEYS = frozenset({"title", "desc", "description", "summary", "prompt", "brief", "tag", "name"})
_RENDER_URL_KEYS = frozenset({"url", "qqdocurl", "jumpurl", "jump_url", "target", "link", "docurl", "newsurl"})
_URL_KEYS = _RENDER_URL_KEYS | {"content_url", "sourceurl", "source_url", "webviewurl", "oriurl"}
_RAW_URL = re.compile(r'''https?://[^\s<>"'\]）】]+''', re.I)
_MARKDOWN_URL = re.compile(r'''\]\(<?(https?://[^\s<>"')\]]+)>?|(''' + _RAW_URL.pattern + ')', re.I)
FACE_NAMES = {
    "0": "惊讶", "1": "撇嘴", "4": "得意", "5": "流泪", "6": "害羞", "9": "大哭",
    "10": "尴尬", "11": "发怒", "12": "调皮", "13": "呲牙", "14": "微笑", "15": "难过",
    "18": "抓狂", "20": "偷笑", "21": "可爱", "22": "白眼", "25": "困", "27": "流汗",
    "28": "憨笑", "32": "疑问", "33": "嘘", "39": "再见", "66": "爱心", "76": "赞",
    "77": "踩", "99": "鼓掌", "101": "坏笑", "105": "鄙视", "106": "委屈", "107": "快哭了",
    "111": "可怜", "118": "抱拳", "124": "OK", "172": "眨眼睛", "174": "无奈",
    "178": "斜眼笑", "179": "doge", "182": "笑哭", "193": "大笑", "194": "不开心",
    "201": "点赞", "212": "托腮", "264": "捂脸",
}


def expression_text(segment: dict) -> str:
    data = _data(segment)
    typ = segment.get("type")
    if typ == "face":
        raw = data.get("raw")
        raw = raw if isinstance(raw, dict) else {}
        name = str(raw.get("faceText") or "").strip().lstrip("/") or FACE_NAMES.get(str(data.get("id")), "")
        return "[表情：" + name + "]" if name else "[表情]"
    if typ == "mface":
        name = str(data.get("summary") or "").strip("[] ")
        return "[表情包：" + name + "]" if name else "[表情包]"
    if typ in {"file", "onlinefile"}:
        name = data.get("name") or data.get("fileName") or data.get("file")
        return "[文件：" + str(name) + "；正文未读取]" if name else "[文件；正文未读取]"
    if typ == "dice":
        return "[骰子：" + str(data.get("result") or "结果未提供") + "]"
    if typ == "rps":
        name = {"1": "石头", "2": "剪刀", "3": "布"}.get(str(data.get("result")), "结果未提供")
        return "[猜拳：" + name + "]"
    return ""


def markdown_text(body: str) -> str:
    def link(match):
        label, target = match.group(1), match.group(2)
        return label + "（" + target + "）" if _public_link(target) else label
    body = re.sub(r"!\[([^\]]*)\]\([^\n)]*\)", lambda m: "[图片" + ("："+m[1] if m[1] else "") + "]", body)
    body = re.sub(r"\[([^\]]*)\]\(([^\n)]*)\)", link, body)
    # Retain code/layout that carries meaning; drop QQ style headings only.
    return re.sub(r"(?m)^#{1,6}\s+", "", body).strip()


def segments(message: object) -> list[dict]:
    """Array, single segment and CQ strings use the same card/forward decoder."""
    if isinstance(message, list):
        return [s for s in message if isinstance(s, dict)]
    if isinstance(message, dict) and isinstance(message.get("type"), str):
        return [message]
    if not isinstance(message, str):
        return []
    result = []
    start = 0
    for match in _CQ.finditer(message):
        if match.start() > start:
            result.append({"type": "text", "data": {"text": html.unescape(message[start:match.start()])}})
        data = {}
        for field in match[2].lstrip(",").split(","):
            if "=" in field:
                key, value = field.split("=", 1)
                data[key] = html.unescape(value)
        result.append({"type": match[1], "data": data})
        start = match.end()
    if start < len(message):
        result.append({"type": "text", "data": {"text": html.unescape(message[start:])}})
    return result


def has_rich_content(message: object) -> bool:
    return any(s.get("type") in RICH_TYPES for s in segments(message))


def extract_public_urls(message: object, *, limit: int = 12) -> tuple[str, ...]:
    urls = {}
    visited = 0

    def full():
        return visited >= MAX_RENDER_NODES or len(urls) >= limit

    def walk(value, key="", depth=0):
        nonlocal visited
        if full() or depth > 12:
            return
        visited += 1
        if isinstance(value, str):
            if str(key).lower() in _URL_KEYS and (url := _public_link(value)):
                urls[url] = None
            return
        if isinstance(value, ElementTree.Element):
            children = chain(value.attrib.items(), [(value.tag, value.text)], (("", child) for child in value))
        elif isinstance(value, dict):
            children = value.items()
        elif isinstance(value, list):
            children = enumerate(value)
        else:
            return
        for child_key, child in children:
            if full() or depth == 12:
                break
            walk(child, child_key, depth + 1)

    for segment in segments(message):
        if full():
            break
        visited += 1
        typ, data = segment.get("type"), _data(segment)
        if typ in ("text", "markdown"):
            body = data.get("text") if typ == "text" else data.get("content") or data.get("data")
            if isinstance(body, dict):
                body = body.get("content")
            if isinstance(body, str):
                pattern = _MARKDOWN_URL if typ == 'markdown' else _RAW_URL
                for match in pattern.finditer(body[:MAX_PAYLOAD]):
                    url = match[match.lastindex or 0]
                    urls[url.rstrip("。，、；：！？.,;:!?)）]】}")] = None
                    if len(urls) >= limit:
                        break
        elif typ in ("share", "miniapp", "json", "xml"):
            for key, child in data.items():
                if full():
                    break
                if key == 'data' and isinstance(child, str):
                    child = xml_data(segment) if typ == 'xml' else card_data(segment)
                walk(child, key)
    return tuple(urls)


def _data(segment: dict) -> dict:
    value = segment.get("data")
    return value if isinstance(value, dict) else {}


def card_data(segment: dict) -> dict:
    raw = _data(segment).get("data", {})
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str) or len(raw) > MAX_PAYLOAD:
        return {}
    try:
        value = json.loads(raw)
    except (ValueError, RecursionError):
        return {}
    return value if isinstance(value, dict) else {}


def xml_data(segment: dict):
    raw = _data(segment).get("data")
    if not isinstance(raw, str) or len(raw) > MAX_PAYLOAD or re.search(r"<!\s*(DOCTYPE|ENTITY)", raw, re.I):
        return None
    try:
        return ElementTree.fromstring(raw)
    except (ElementTree.ParseError, ValueError):
        return None


def _public_link(value: object) -> str:
    return value.strip() if isinstance(value, str) and re.match(r"^https?://", value.strip(), re.I) else ""


def forward_id(segment: dict) -> str:
    typ, data = segment.get("type"), _data(segment)
    if typ == "forward":
        value = data.get("id") or data.get("resid") or data.get("res_id")
    elif typ in {"json", "miniapp"}:
        card = card_data(segment)
        if card.get("app") != "com.tencent.multimsg":
            return ""
        meta = card.get("meta")
        detail = meta.get("detail") if isinstance(meta, dict) else None
        value = (detail.get("resid") or detail.get("resId") or detail.get("m_resid")) if isinstance(detail, dict) else None
    elif typ == "xml":
        root = xml_data(segment)
        value = root.get("m_resid") if root is not None else None
    else:
        return ""
    return str(value) if isinstance(value, (str, int)) and not isinstance(value, bool) else ""


def inline_forward(segment: dict) -> list | None:
    if segment.get("type") != "forward":
        return None
    data = _data(segment)
    value = data.get("content", data.get("messages"))
    return value if isinstance(value, list) else None


def node_info(node: dict) -> tuple[str, str, object]:
    value = node.get("data") if node.get("type") == "node" else node
    if not isinstance(value, dict):
        return "作者未标注", "", None
    sender = value.get("sender")
    sender = sender if isinstance(sender, dict) else {}
    name = sender.get("card") or sender.get("nickname") or value.get("nickname") or value.get("name") or "作者未标注"
    name = " ".join(str(name).split())[:100].replace("[", "［").replace("]", "］")
    stamp = ""
    try:
        raw = value.get("time")
        if raw is not None and not isinstance(raw, bool):
            stamp = datetime.fromtimestamp(float(raw), ZoneInfo("Asia/Shanghai")).isoformat()
    except (ValueError, TypeError, OverflowError, OSError):
        pass
    return name, stamp, value.get("message") or value.get("content") or value.get("raw_message")


def node_header(name: str, stamp: str, depth: int) -> str:
    return "\n" + "  " * depth + "[转发作者：" + name + ("；时间：" + stamp if stamp else "") + "] "


def render_inline(message: object, *, leaf_text=None, max_chars: int = INLINE_PREVIEW_CHARS) -> tuple[str, bool]:
    """Render already received bodies, without RPC or model calls.

    The same cumulative bounds cover nested records; omitted data stays available
    through the full reader. A newline after each block protects following text's
    attribution. leaf_text supplies group-bound mention and image resolutions.
    """
    from . import onebot
    leaf_text = leaf_text or (lambda s: onebot.message_to_text([s], include_rich=False))
    limit = min(MAX_RENDER_CHARS, max(1, max_chars))
    parts, used, nodes, complete = [], 0, 0, True
    def append(text):
        nonlocal used, complete
        room = limit - used
        if len(text) > room:
            complete = False
        parts.append(text[:max(0, room)])
        used += min(len(text), max(0, room))
    def node(value, depth):
        nonlocal nodes, complete
        if not isinstance(value, dict):
            complete = False
            append("[转发节点格式不可用]")
            return
        nodes += 1
        name, stamp, body = node_info(value)
        append(node_header(name, stamp, depth))
        if body is None:
            complete = False
            append("[节点正文未提供]")
        else:
            walk(body, depth)
    def walk(body, depth):
        nonlocal nodes, complete
        for s in segments(body):
            if used >= limit or nodes >= MAX_RENDER_NODES or depth > MAX_FORWARD_DEPTH:
                complete = False
                return
            nodes += 1
            typ = s.get("type")
            if typ == "forward" or forward_id(s):
                entries = inline_forward(s)
                if entries is None:
                    complete = False
                    append("[转发聊天记录；正文可用 read_shared_message 读取]\n")
                    continue
                append("\n[转发记录开始，共 " + str(len(entries)) + " 条；内部作者为记录标注]\n")
                for i, entry in enumerate(entries):
                    if used >= limit or nodes >= MAX_RENDER_NODES or depth >= MAX_FORWARD_DEPTH:
                        complete = False
                        append("\n[尚有 " + str(len(entries)-i) + " 条未展示]")
                        break
                    node(entry, depth+1)
                append("\n[转发记录结束]\n")
            elif typ == "node":
                node(s, depth+1)
            elif typ in RICH_TYPES:
                append(rich_segment_text(s) + "\n")
            elif typ in {"face", "mface", "file", "onlinefile", "dice", "rps"}:
                append(expression_text(s))
            else:
                append(leaf_text(s))
    walk(message, 0)
    text = "".join(parts).strip()
    if not complete:
        text += "\n[此为部分内容；可用 read_shared_message 继续读取完整记录]"
    return text, complete


def rich_segment_text(segment: dict) -> str:
    typ, data = segment.get("type"), _data(segment)
    if typ == "forward" or forward_id(segment):
        return render_inline([segment])[0]
    if typ == "node":
        return render_inline([segment])[0]
    if typ == "markdown":
        body = data.get("content") or data.get("data")
        if isinstance(body, dict):
            body = body.get("content")
        return "[Markdown 消息]\n" + markdown_text(body) if isinstance(body, str) else "[Markdown 消息内容不可用]"
    texts, urls = [], []
    def admit(key, value):
        if not isinstance(value, str) or not value.strip():
            return
        key = str(key).lower()
        if key in _TEXT_KEYS and value.strip() not in texts:
            texts.append(value.strip())
        elif key in _RENDER_URL_KEYS and (url := _public_link(value)) and url not in urls:
            urls.append(url)
    if typ == "share":
        for key, value in data.items():
            admit(key, value)
    elif typ in {"json", "miniapp"}:
        card = card_data(segment)
        meta = card.get("meta")
        preferred = []
        if isinstance(meta, dict):
            ordered = [meta[k] for k in ("news", "detail_1", "detail", "miniapp") if k in meta]
            ordered.extend(v for k, v in meta.items() if k not in {"news", "detail_1", "detail", "miniapp"})
            for entry in ordered:
                if isinstance(entry, dict):
                    preferred = [entry[k].strip() for k in ("title", "desc", "description", "summary")
                                 if isinstance(entry.get(k), str) and entry[k].strip()]
                    if preferred:
                        break
        pending = [(card, 0)]
        visited = 0
        while pending and visited < 2000:
            value, depth = pending.pop()
            visited += 1
            if depth > 12:
                continue
            if isinstance(value, dict):
                for key, child in value.items():
                    admit(key, child)
                pending.extend((child, depth+1) for child in reversed(list(value.values())) if isinstance(child, (dict, list)))
            elif isinstance(value, list):
                pending.extend((child, depth+1) for child in reversed(value) if isinstance(child, (dict, list)))
        if preferred:
            texts = list(dict.fromkeys(preferred))
    elif typ == "xml":
        root = xml_data(segment)
        if root is not None:
            for element in list(root.iter())[:2000]:
                for key, value in element.attrib.items():
                    admit(key, value)
                if element.tag.rsplit("}", 1)[-1].lower() in _TEXT_KEYS:
                    admit("title", "".join(element.itertext()))
    else:
        return f"[{typ}]"
    if not texts and not urls:
        return "[分享卡片：未解析到标题或可打开的链接]"
    return "[分享卡片；标题与摘要尚未核验]\n" + "\n".join(texts + ["链接：" + u for u in urls])


def snapshot(message: object, group_id: int) -> dict:
    """Retain only received message data in its existing group's context row."""
    parts = [s for s in segments(message) if s.get("type") != "reply"]
    if not has_rich_content(parts) or type(group_id) is not int or group_id <= 0:
        return {}
    try:
        raw = json.dumps(parts, ensure_ascii=False)
        if len(raw) > MAX_PAYLOAD:
            # Keep handles to large inline records when possible, with explicit omission.
            parts = [{"type": "forward", "data": {"id": forward_id(s), "inline_omitted": True}}
                     for s in parts if forward_id(s)]
            if not parts:
                return {}
            raw = json.dumps(parts, ensure_ascii=False)
        return {"version": 1, "group_id": group_id, "message": json.loads(raw)}
    except (ValueError, TypeError, RecursionError):
        return {}


def normalize_snapshot(value: object, group_id: int) -> dict:
    if not isinstance(value, dict) or value.get("version") != 1 or type(value.get("group_id")) is not int or value["group_id"] != group_id:
        return {}
    return snapshot(value.get("message"), group_id)


def expanded_snapshot(message: object, group_id: int, forwards: dict[str, list]) -> dict:
    """Retain fetched nodes in the existing source snapshot for later turns."""
    remaining = MAX_RENDER_NODES
    def expand(body, depth=0):
        nonlocal remaining
        if depth > MAX_FORWARD_DEPTH:
            return body
        result = []
        for segment in segments(body):
            remaining -= 1
            if remaining < 0:
                result.append({"type": "text", "data": {"text": "[部分节点未缓存；可重新读取原始转发]"}})
                break
            s = {**segment, "data": dict(_data(segment))}
            typ = s.get("type")
            if typ == "forward" or forward_id(s):
                nodes = inline_forward(s)
                if nodes is None:
                    nodes = forwards.get(forward_id(s))
                if nodes is not None:
                    entries = []
                    for entry in nodes:
                        remaining -= 1
                        if remaining < 0:
                            # Keep the original handle instead of claiming a
                            # truncated collection is the complete record.
                            return segments(body)
                        if not isinstance(entry, dict):
                            entries.append(entry)
                            continue
                        value = entry.get("data") if entry.get("type") == "node" else entry
                        if not isinstance(value, dict):
                            entries.append(entry)
                            continue
                        value = dict(value)
                        for key in ("message", "content", "raw_message"):
                            if value.get(key):
                                value[key] = expand(value[key], depth+1)
                                break
                        entries.append({**entry, "data": value} if entry.get("type") == "node" else value)
                    s = {"type": "forward", "data": {"id": forward_id(s), "content": entries}}
            elif typ == "node":
                for key in ("message", "content", "raw_message"):
                    if s["data"].get(key):
                        s["data"][key] = expand(s["data"][key], depth+1)
                        break
            result.append(s)
        return result
    return snapshot(expand(message), group_id)
