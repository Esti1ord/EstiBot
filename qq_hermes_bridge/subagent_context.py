"""Ephemeral source snapshots, with request-local identifiers and JSON paging."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Callable


def encode(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def parse(raw: str) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate_key")
            result[key] = value
        return result
    value = json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("constant")))
    if type(value) is not dict:
        raise ValueError("object_required")
    return value


def page(text: str, *, offset: int, limit: int, metadata: dict | None = None) -> str:
    """The limit covers encoded JSON, including escaping and continuation fields."""
    if type(offset) is not int or not 0 <= offset <= len(text) or type(limit) is not int or not 200 <= limit <= 12000:
        return encode({"error": "invalid_page"})
    def build(size):
        end = offset + size
        return encode({**(metadata or {}), "offset": offset, "total_chars": len(text),
                       "next_offset": end if end < len(text) else None,
                       "complete": end == len(text), "text": text[offset:end]})
    low, high = 0, min(limit, len(text) - offset)
    while low < high:
        mid = (low + high + 1) // 2
        if len(build(mid)) <= limit:
            low = mid
        else:
            high = mid - 1
    if len(build(low)) > limit or (low == 0 and offset < len(text)):
        return encode({"error": "page_budget_too_small"})
    return build(low)


def compact_result(raw: str) -> str:
    """A parent with little room retains a valid continuation, never half JSON."""
    try:
        value = parse(raw)
    except (ValueError, TypeError):
        return encode({"error": "result_unavailable"})
    return encode({"task_id": value.get("task_id"), "status": value.get("status", "stored"),
                   "report_truncated": True, "read_more": "read_task_result"})


@dataclass(repr=False)
class Evidence:
    ref: str
    kind: str
    content: str
    available: Callable[[], bool] = field(repr=False)

    def data(self) -> dict:
        return {"ref": self.ref, "source_kind": self.kind, "content": self.content,
                "state": "captured_snapshot", "source_completeness": "as_reported_in_content",
                "local_handles": "worker_only"}


@dataclass(repr=False)
class Task:
    ident: str
    available: Callable[[], bool]
    status: str = "failed"
    reason: str = ""
    report: dict = field(default_factory=dict)
    evidence: dict[str, Evidence] = field(default_factory=dict)
    invalidated: bool = False

    def valid(self) -> bool:
        if not self.invalidated:
            try:
                self.invalidated = not self.available() or any(not e.available() for e in self.evidence.values())
            except Exception:
                self.invalidated = True
        if self.invalidated:
            self.status = "cancelled"
            self.reason = "parent_cancelled" if self.reason == "parent_cancelled" else "source_changed"
            self.report.clear()
            self.evidence.clear()
        return not self.invalidated

    def capture(self, kind: str, content: str, available: Callable[[], bool]) -> Evidence:
        ref = f"{self.ident}:e{len(self.evidence) + 1}"
        evidence = Evidence(ref, kind, content, available)
        self.evidence[ref] = evidence
        return evidence

    def data(self) -> dict:
        self.valid()
        return {"task_id": self.ident, "status": self.status, "reason": self.reason,
                **self.report, "evidence": [e.data() for e in self.evidence.values()]}

    def report_data(self) -> dict:
        """Report plus source directory; raw snapshots require an evidence read."""
        self.valid()
        return {"task_id": self.ident, "status": self.status, "reason": self.reason,
                **self.report, "evidence": [
                    {key: value for key, value in e.data().items() if key != "content"}
                    for e in self.evidence.values()]}

    def preview(self, limit: int = 6000) -> str:
        value = self.report_data()
        value["report_truncated"] = False
        if len(encode(value)) <= limit:
            return encode(value)
        # Whole findings are omitted together: never cut off their conditions.
        value = {"task_id": self.ident, "status": self.status, "reason": self.reason,
                 "report_truncated": True, "read_more": "read_task_result section=report",
                 "evidence_refs": list(self.evidence)}
        return encode(value)

    def read(self, section: str, ref: str | None, offset: int, limit: int) -> str:
        if not self.valid():
            return encode({"task_id": self.ident, "status": "cancelled", "reason": "source_changed"})
        if section == "report" and ref is None:
            content = encode(self.report_data())
        elif section == "evidence" and ref in self.evidence:
            content = encode(self.evidence[ref].data())
        else:
            return encode({"error": "unknown_task_reference"})
        return page(content, offset=offset, limit=limit, metadata={"task_id": self.ident, "section": section})


def materials(messages: list[dict], view_refs=()) -> dict[str, str]:
    """Only host-declared view aliases; never interpret ref-looking quoted text."""
    result = {}
    for message in messages:
        if message.get("role") not in {"user", "assistant"}:
            continue
        raw = message.get("content", "")
        try:
            value = parse(raw)
        except (ValueError, TypeError):
            continue
        if value.get("ref") in view_refs:
            result[value["ref"]] = raw
            if value.get("slot") == "current_message":
                result["current"] = raw
    if "current" not in result:
        current = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        result["current"] = encode({"kind": "current_input", "content": current,
                                    "source_completeness": "retained_prompt_only"})
    return result
