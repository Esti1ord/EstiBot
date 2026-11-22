"""Request-local A1 projection of already selected transcript material.

No retrieval, model, persistence, participation or delivery owner lives here.
Refs locate this view only; existing tool/message identifiers remain unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import json
from collections.abc import Callable

from . import prompt_envelope as pe, prompt_time
from .group_registration import MAX_GROUP_ID

# Source selection keeps its original budget. Only the enrolled projection may
# spend this bounded headroom on wrappers; leave room in the 100k answer loop
# for planning, tool observations and the expression handoff.
VIEW_WRAPPER_HEADROOM_CHARS = 32000
VIEW_EXPANSION_CEILING_CHARS = 80000


def parse_test_group(raw: str) -> int | None:
    value = raw.strip()
    if not value.isascii() or not value.isdigit() or len(value) > 20:
        return None
    group = int(value)
    return group if 0 < group < MAX_GROUP_ID else None


@dataclass(frozen=True, repr=False)
class ViewContext:
    group_id: int
    source_epoch: int
    current_message_id: str
    current_time: float | None
    real_at: bool
    trigger: str


@dataclass(frozen=True, repr=False)
class SourceRef:
    scope: ViewContext
    alias: str


@dataclass(frozen=True)
class SourceMetadata:
    kind: str
    basis: str = "source"
    author_ref: str | None = field(default=None, repr=False)
    observed_at: float | None = field(default=None, repr=False)
    completeness: str = "unknown"
    origin_key: str = field(default="", repr=False)
    author_is_self: bool | None = None


@dataclass(frozen=True, repr=False)
class SourceRecord:
    ref: SourceRef
    slot: str
    metadata: SourceMetadata
    content: str
    origin_refs: tuple[str, ...] = ()

    def prompt_text(self) -> str:
        """Keep the source body singly encoded; full metadata stays in memory."""
        m = self.metadata
        header = {"ref": self.ref.alias, "kind": m.kind}
        if m.basis != "source":
            header["basis"] = m.basis
        if m.completeness != "full":
            header["completeness"] = m.completeness
        if self.origin_refs:
            header["origin_refs"] = list(self.origin_refs)
        # Message bodies are already JSON-encoded by the transcript compiler.
        # Other source prose remains a quoted string, never host metadata.
        body = self.content if m.kind == "message" else json.dumps(self.content, ensure_ascii=False)
        return json.dumps(header, ensure_ascii=False, separators=(",", ":")) + "\n" + body

    def prompt_data(self) -> dict:
        m = self.metadata
        return {
            "ref": self.ref.alias, "slot": self.slot, "kind": m.kind,
            "basis": m.basis, "author_ref": m.author_ref,
            **({"author_is_self": m.author_is_self} if m.kind == "message" else {}),
            "observed_at": prompt_time.message_timestamp(m.observed_at), "valid_time": None,
            # Old cache records have no individual revision/completeness proof.
            "version": None, "state": "snapshot", "completeness": m.completeness,
            "origin_refs": list(self.origin_refs), "expand_ref": None,
            **({"event_type": "unknown"} if m.kind == "platform_event" else {}),
            "content": self.content,
        }


def directory_history(sources, people) -> dict[str, str]:
    """Project complete history against the delivery directory of this request."""
    names = {label: name for _, _, name, label in people}
    replacements = {}
    for source in sources:
        if source.metadata.kind != "message" or source.metadata.completeness != "full":
            continue
        ordinal, _, payload = source.content.partition(" ")
        if not ordinal.startswith("#") or not ordinal[1:].isdigit():
            continue
        try:
            row = json.loads(payload)
        except ValueError:
            continue
        if not isinstance(row, dict) or not row.get("name") or names.get(row.get("author")) != row["name"]:
            continue
        del row["name"]
        original = source.prompt_text()
        header = original.partition("\n")[0]
        replacements[original] = header + "\n" + ordinal + " " + json.dumps(
            row, ensure_ascii=False, separators=(",", ":"))
    return replacements


def same_name_authors_visible(sources, targets) -> bool:
    """Both distinct members must have original lines in the selected history."""
    current = next(((name, label) for _, uid, name, label in targets.people
                    if uid == targets.initiator_id), None)
    if current is None or not current[0] or current[0] in {"未取得显示名", targets.initiator_id}:
        return False
    peers = {label for _, uid, name, label in targets.people
             if uid not in (targets.initiator_id, targets.self_id) and name == current[0]}
    authors = {s.metadata.author_ref for s in sources if s.slot.startswith("history_")
               and s.metadata.kind == "message" and s.metadata.completeness == "full"}
    return current[1] in authors and bool(peers & authors)


def section_metadata(key: str) -> SourceMetadata:
    if key in {"summary_context", "background_facts"}:
        return SourceMetadata("memory", "interpretation", completeness="summary")
    if key in {"sender_profile", "mentioned_profiles", "related_profiles", "episodic_memory"}:
        return SourceMetadata("memory", "mixed_or_unknown")
    if key in {"external_search", "media_context"}:
        return SourceMetadata("tool_result", "observation")
    if key == "quoted_context":
        return SourceMetadata("quote", completeness="excerpt")
    if key == "turn_focus":
        return SourceMetadata("interpretation", "candidate")
    return SourceMetadata("runtime_context", "host_projection")


def validate_sources(records: tuple, refs: tuple[str, ...]) -> None:
    """Validate the private carrier without examining source prose."""
    if type(records) is not tuple:
        raise TypeError("invalid view sources")
    aliases = set()
    scope = None
    for record in records:
        if (type(record) is not SourceRecord or type(record.ref) is not SourceRef
                or type(record.ref.scope) is not ViewContext
                or type(record.ref.alias) is not str or record.ref.alias not in refs
                or record.ref.alias in aliases or type(record.metadata) is not SourceMetadata
                or type(record.content) is not str):
            raise TypeError("invalid view source")
        if scope is not None and record.ref.scope != scope:
            raise ValueError("mixed view source scope")
        aliases.add(record.ref.alias)
        scope = record.ref.scope


READING_GUIDE = (
    "【本轮信息视图 v1】\n"
    "每条 ref 来源头之后是资料正文；ref 仅定位本视图，展开仍用原工具和消息ID。"
    "recent 是原话，catalog 是已有材料，self_events 是本账号发言及平台记录。发言自述不证明实际执行过。"
    "kind/basis 标明来源；completeness 只描述可见范围，整份视图都是本轮快照，不保证真实或归档完整。\n"
)


def project(baseline: pe.RenderedPromptEnvelope, entries: list[tuple],
            metadata: dict[tuple[str, int], SourceMetadata], *, context: ViewContext,
            message_limit: int, compose: Callable[[list[tuple]], tuple[pe.PromptMessage, ...]]) -> pe.RenderedPromptEnvelope:
    """Wrap exactly the baseline parts, or return it whole if overhead won't fit."""
    if (type(context) is not ViewContext or type(context.group_id) is not int
            or not 0 < context.group_id < MAX_GROUP_ID):
        raise ValueError("invalid_conversation_view_scope")
    occurrences: dict[str, int] = {}
    first_refs: dict[str, str] = {}
    records: list[SourceRecord] = []
    projected: list[tuple] = []
    for entry in entries:
        key, role, body, _, _, original_chars = entry
        ordinal = occurrences.get(key, 0)
        occurrences[key] = ordinal + 1
        if role == "system":
            content = body
        else:
            meta = metadata.get((key, ordinal), section_metadata(key))
            if original_chars > len(body) and meta.completeness != "summary":
                meta = replace(meta, completeness="excerpt")
            if key == "current_message":
                meta = replace(meta, observed_at=context.current_time)
            alias = f"s{len(records) + 1}"
            origin = first_refs.get(meta.origin_key)
            record = SourceRecord(SourceRef(context, alias), key, meta, body,
                                  (origin,) if origin else ())
            first_refs.setdefault(key, alias)
            records.append(record)
            content = record.prompt_text()
        projected.append((key, role, content, *entry[3:]))
    header = {
        "schema_version": 1,
        "trigger": {"kind": context.trigger, "real_at": context.real_at,
                    "reply_required": context.real_at,
                    "current_ref": first_refs.get("current_message")},
        "recent": [r.ref.alias for r in records if r.metadata.kind == "message"],
        "catalog": [r.ref.alias for r in records if r.metadata.kind in {"memory", "tool_result", "quote"}],
        "self_events": [r.ref.alias for r in records
                        if r.metadata.kind == "platform_event" or r.metadata.author_is_self is True],
        "coverage": {
            "scope": "retained_prompt_only", "archive_complete": False,
            "source_versions": "unknown", "refs_valid_for": "this_request_snapshot_only",
            "omitted_parts": [d.key for d in baseline.diagnostics if not d.rendered_char_count],
            "excerpt_refs": [r.ref.alias for r in records if r.metadata.completeness == "excerpt"],
            "unknown_origin_refs": [r.ref.alias for r in records
                                    if r.metadata.kind in {"memory", "tool_result", "quote"} and not r.origin_refs],
        },
    }
    introduction = READING_GUIDE + json.dumps(header, ensure_ascii=False, separators=(",", ":"))
    # Preserve the reusable system prefix and chronological order, including the
    # final current message. Records travel only with this request's prompt.
    messages = list(compose(projected))
    insert_at = next((i for i, m in enumerate(messages) if m.role != "system"), len(messages))
    messages.insert(insert_at, pe.PromptMessage("user", introduction))
    text = "\n\n".join(f"[{m.role}]\n{m.content}" for m in messages)
    source_budget = baseline.total_budget_chars or 48000
    view_budget = source_budget + min(VIEW_WRAPPER_HEADROOM_CHARS,
                                     max(0, VIEW_EXPANSION_CEILING_CHARS - source_budget))
    if len(messages) > message_limit or len(text) > view_budget:
        return baseline
    overhead = len(text) - len(baseline.compatibility_text)
    diagnostic = pe.PromptPartDiagnostic(
        key="conversation_view", layer="current_task", trust="trusted",
        precedence=pe.PROMPT_PRECEDENCE["current_task"], original_char_count=overhead,
        rendered_char_count=overhead, truncated=False)
    return replace(baseline, messages=tuple(messages), compatibility_text=text,
                   diagnostics=baseline.diagnostics + (diagnostic,), profile="conversation_view_v1_direct",
                   total_budget_chars=source_budget if len(text) <= source_budget else view_budget,
                   source_text=baseline.compatibility_text, view_refs=tuple(r.ref.alias for r in records),
                   view_sources=tuple(records))
