"""Context cache persistence, compaction, memory helpers, and atmosphere glue."""
from __future__ import annotations
from datetime import datetime
import re
from typing import Any
from . import conversation_state

def context_retention_limit(rt: Any) -> int:
    """Keep the existing un-compacted block, including across restarts."""
    if rt.PROMPT_RENDERER == "transcript_v1":
        return min(100, rt.CONTEXT_MAX_MESSAGES + max(1, rt.CONTEXT_SUMMARIZE_BATCH) - 1)
    return rt.CONTEXT_MAX_MESSAGES

def _sync_legacy_recent_messages(rt: Any, group_id: int | None = None) -> None:
    if group_id is not None and group_id != rt.TARGET_GROUP_ID:
        return
    items = list(rt._recent_messages_by_group.get(rt.TARGET_GROUP_ID) or ())[-rt.CONTEXT_MAX_MESSAGES:]
    rt._recent_messages.clear()
    rt._recent_messages.extend(items)

async def save_context_cache_async(rt: Any) -> None:
    if not rt.CONTEXT_CACHE_FILE:
        return
    if rt.os.getenv("PYTEST_CURRENT_TEST") and rt.CONTEXT_CACHE_FILE == rt.BASE_DIR / "logs" / "recent_context.jsonl":
        return
    await rt.asyncio.to_thread(rt.save_context_cache)

def save_context_cache(rt: Any) -> None:
    if not rt.CONTEXT_CACHE_FILE:
        return
    if rt.os.getenv("PYTEST_CURRENT_TEST") and rt.CONTEXT_CACHE_FILE == rt.BASE_DIR / "logs" / "recent_context.jsonl":
        return
    rt.CONTEXT_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with rt.CONTEXT_CACHE_FILE.open("w", encoding="utf-8") as f:
        for group_id, summaries in rt._context_summaries_by_group.items():
            for summary in list(summaries)[-rt.CONTEXT_SUMMARY_MAX:]:
                record = rt.context_store.normalize_summary(summary, max_chars=rt.CONTEXT_SUMMARY_MAX_CHARS)
                row = record if type(record) is dict else {"text": record}
                f.write(rt.json.dumps({**row, "kind": "summary", "group_id": group_id}, ensure_ascii=False) + "\n")
        for group_id, messages in rt._recent_messages_by_group.items():
            for item in list(messages)[-rt.context_retention_limit():]:
                if rt.context_store.is_pending_bot_context_item(item):
                    continue
                row = dict(item)
                if row.get("ocr_text_nonpersistent") and not rt.OCR_PERSIST_TEXT_IN_CONTEXT:
                    row["text"] = row.get("text_without_ocr") or row.get("text")
                row.pop("text_without_ocr", None)
                row.pop("ocr_text_nonpersistent", None)
                row.pop("media_refs", None)
                row.pop("_context_observation", None)
                row["kind"] = "recent"
                row["group_id"] = group_id
                f.write(rt.json.dumps(row, ensure_ascii=False) + "\n")

def load_context_cache(rt: Any) -> None:
    try:
        lines = rt.CONTEXT_CACHE_FILE.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return
    except Exception as exc:
        rt.log({"type": "context_cache_error", "error": type(exc).__name__})
        return
    rt._recent_messages.clear()
    rt._recent_messages_by_group.clear()
    rt._context_summaries_by_group.clear()
    recent_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    for line in lines:
        try:
            item = rt.json.loads(line)
        except Exception:
            continue
        if not isinstance(item, dict):
            continue
        kind = item.get("kind") or "recent"
        if kind == "summary" and item.get("text"):
            summary_rows.append(item)
        elif {"user_id", "name", "text"} <= set(item):
            if not rt.context_store.is_pending_bot_context_item(item):
                recent_rows.append(item)
    for item in summary_rows[-rt.CONTEXT_SUMMARY_MAX * max(1, len(rt.ALLOWED_GROUP_IDS)):]:
        group_id = int(item.get("group_id") or rt.TARGET_GROUP_ID)
        rt.context_summaries_for_group(group_id).append(rt.context_store.normalize_summary(item, max_chars=rt.CONTEXT_SUMMARY_MAX_CHARS))
    for item in recent_rows[-rt.context_retention_limit() * max(1, len(rt.ALLOWED_GROUP_IDS)):]:
        group_id = int(item.get("group_id") or rt.TARGET_GROUP_ID)
        clean = {"user_id": item.get("user_id"), "name": item.get("name"), "text": item.get("text")}
        for key in ("message_id", "id", "msg_id", "message_seq", "real_id"):
            if item.get(key) not in (None, ""):
                clean[key] = item.get(key)
        recorded = rt.prompt_time.message_timestamp(item.get("timestamp"))
        if recorded is not None:
            clean["timestamp"] = recorded
        if type(item.get("annotation")) is str and item["annotation"].strip():
            clean["annotation"] = rt.text_utils.clip_context_text(item["annotation"], 1000)
        delivery = rt.reply_actions.normalize_history_delivery(item.get("delivery"))
        if delivery:
            clean["delivery"] = delivery
        if item.get("reply_requested") is True:
            clean["reply_requested"] = True
        if item.get("role"):
            clean["role"] = item.get("role")
        status = rt.search_provenance.normalize(item.get("web_research_status"))
        if status:
            clean["web_research_status"] = status
        capsule = rt.evidence_capsule.normalize(item.get("public_evidence"))
        if capsule:
            clean["public_evidence"] = capsule
        shared = rt.message_content.normalize_snapshot(item.get("shared_message"), group_id)
        if isinstance(item.get("group_files"), list):
            files = [rt.group_file_reader._descriptor(entry) for entry in item["group_files"][:8] if isinstance(entry, dict)]
            if files:
                clean["group_files"] = files
        if shared:
            clean["shared_message"] = shared
        rt.recent_messages_for_group(group_id).append(clean)
    rt._sync_legacy_recent_messages()
    for group_id, messages in rt._recent_messages_by_group.items():
        rt.metrics.set_context_messages(group_id, len(messages))

def cooldown_key(rt: Any, group_id: Any, user_id: Any) -> str:
    return rt.user_controls.cooldown_key(group_id, user_id)

def should_rate_limit(rt: Any, group_id: Any, user_id: Any, now: float | None = None) -> tuple[bool, str]:
    return rt.user_controls.should_rate_limit(
        group_id,
        user_id,
        replied_at=rt._last_user_reply_at,
        cooldown_seconds=rt.USER_COOLDOWN_SECONDS,
        now=now,
    )

def mark_user_replied(rt: Any, group_id: Any, user_id: Any, now: float | None = None) -> None:
    rt.user_controls.mark_user_replied(group_id, user_id, replied_at=rt._last_user_reply_at, now=now)

def should_rate_limit_direct_enqueue(rt: Any, group_id: Any, user_id: Any) -> tuple[bool, str]:
    return False, ""

def should_skip_unclear_mention(rt: Any, user_text: str) -> bool:
    return rt.user_controls.should_skip_unclear_mention(user_text)

def apply_punctuation_style(rt: Any, text: str) -> str:
    return rt.text_utils.apply_punctuation_style(text, enabled=rt.PUNCTUATION_STYLE_ENABLED)

def normalize_reply_linebreaks(rt: Any, text: str) -> str:
    """QQ 群短回复不保留段落空行，避免模型把三句话拆成多段气泡感。"""
    return rt.text_utils.normalize_reply_linebreaks(text)

def finalize_reply_with_limit(rt: Any, text: str, max_chars: int, *, preserve_paragraphs: bool = False) -> str:
    return rt.text_utils.finalize_reply(
        text,
        max_chars=max_chars,
        empty_reply=rt.pick_template("empty_reply", text or ""),
        punctuation_style_enabled=rt.PUNCTUATION_STYLE_ENABLED,
        preserve_paragraphs=preserve_paragraphs,
    )

def finalize_reply(rt: Any, text: str) -> str:
    return rt.finalize_reply_with_limit(text, rt.MAX_REPLY_CHARS)

def finalize_direct_reply(rt: Any, text: str) -> str:
    cap = rt.direct_max_output_chars()
    clean = rt.text_utils.prepare_reply_text(text, punctuation_style_enabled=rt.PUNCTUATION_STYLE_ENABLED, preserve_paragraphs=True)
    if cap == 0:
        return clean or rt.pick_template("empty_reply", text or "")
    return rt.text_utils.clip_answer_text(clean, cap) if clean else rt.finalize_reply_with_limit(text, cap, preserve_paragraphs=True)

def prepare_reply_text(rt: Any, text: str) -> str:
    """清理回复文本但不做长度截断；需要硬限制的调用方自行压缩。"""
    return rt.text_utils.prepare_reply_text(text, punctuation_style_enabled=rt.PUNCTUATION_STYLE_ENABLED)

def review_generated_reply(rt: Any, text: object) -> str:
    reviewed = rt.text_utils.review_reply_format(text)
    if reviewed.issues:
        rt.log({"type": "reply_format_review", "status": reviewed.status,
             "issues": list(reviewed.issues), "output_chars": len(reviewed.text)})
    return reviewed.text

def conversation_turn_signals(rt: Any, text: object, *, is_bot_turn: bool = False) -> conversation_state.TurnSignals:
    clean = str(text or "")[:300]
    return rt.conversation_state.classify_turn_signals(
        clean,
        is_bot_turn=is_bot_turn,
        is_sensitive=rt.matching.contains_any_phrase(clean, rt._SENSITIVE_TOPIC_KEYWORDS),
    )

_AMBIGUOUS_FOLLOWUP_RE = re.compile(
    r"^(?:这个|那个|哪个|哪一个|谁|多少|然后|接着|今天|昨天|明天|咋办|怎么办)"
    r"(?:的)?(?:呢|啊|呀|吗|么)?[?？]?$"
)

def search_fact_mode_for_result(rt: Any, search_result: object) -> conversation_state.FactMode:
    if type(search_result) is not dict:
        return rt.conversation_state.FactMode.LOCAL_CONTEXT
    explicit = search_result.get("_conversation_fact_mode")
    if type(explicit) is rt.conversation_state.FactMode:
        return explicit
    decision = search_result.get("decision")
    status = str(search_result.get("status") or "")
    if status == "ok" and rt.search_result_has_usable_evidence(search_result):
        return rt.conversation_state.FactMode.SEARCHED
    if (
        type(decision) is rt.search_v2_contracts.SearchIntent
        and decision.action == "search"
    ) or status in {"failed", "disabled"}:
        return rt.conversation_state.FactMode.UNCERTAIN
    if type(decision) is rt.search_v2_contracts.SearchIntent and decision.reason == "stable_knowledge":
        return rt.conversation_state.FactMode.STABLE_KNOWLEDGE
    return rt.conversation_state.FactMode.LOCAL_CONTEXT

def conversation_input_for_event(rt: Any, 
    event: dict[str, Any],
    text: str,
    *,
    route: conversation_state.ReplyRoute = conversation_state.ReplyRoute.DIRECT,
    fact_mode: conversation_state.FactMode = conversation_state.FactMode.LOCAL_CONTEXT,
) -> conversation_state.ConversationInput:
    group_id = rt.group_id_from_event(event)
    recent_items = list(rt.recent_messages_for_group(group_id)) if group_id is not None else []
    current_user = event.get("user_id")
    if (
        recent_items
        and str(recent_items[-1].get("user_id")) == str(current_user)
        and str(recent_items[-1].get("text") or "").strip() == str(text or "").strip()
    ):
        recent_items = recent_items[:-1]
    recent_items = recent_items[-8:]
    recent = tuple(
        rt.conversation_turn_signals(
            item.get("text"),
            is_bot_turn="机器人" in str(item.get("role") or ""),
        )
        for item in recent_items
    )
    recent_people = {
        str(item.get("user_id"))
        for item in recent_items[-6:]
        if item.get("user_id") not in (None, "") and "机器人" not in str(item.get("role") or "")
    }
    recent_bot_count = sum(1 for item in recent_items[-3:] if "机器人" in str(item.get("role") or ""))
    quoted_segments = rt.reply_segments(event)
    quote_present = bool(quoted_segments)
    reply_to_bot = rt.is_reply_to_me(event)
    if not reply_to_bot and group_id is not None:
        for segment in quoted_segments:
            message_id = rt.reply_segment_message_id(segment.get("data") or {})
            cached = rt.recent_message_by_id(group_id, message_id) if message_id else None
            if cached and (
                "机器人" in str(cached.get("role") or "")
                or str(cached.get("user_id") or "") == rt.bot_id_for_event(event)
            ):
                reply_to_bot = True
                break
    current = rt.conversation_turn_signals(text)
    compact_current = rt.re.sub(r"\s+", "", str(text or ""))[:80]
    ambiguous = bool(
        current.is_question
        and current.is_short_followup
        and not quote_present
        and not recent_items
        and _AMBIGUOUS_FOLLOWUP_RE.fullmatch(compact_current)
    )
    return rt.conversation_state.ConversationInput(
        route=route,
        current=current,
        recent=recent,
        fact_mode=fact_mode,
        quoted_sender_present=quote_present,
        # A quote is evidence for the current speaker's question, not an
        # instruction to address its author. Explicit relay requests remain
        # available in the current task for the model to interpret.
        quote_is_target=False,
        reply_to_bot=reply_to_bot,
        explicit_group_address=rt.matching.contains_any_phrase(text, ("大家", "你们", "群里")),
        ambiguous_intent=ambiguous,
        callback_signal=rt.matching.contains_any_phrase(text, ("刚才", "上次", "之前", "还记得")),
        active_speaker_count=min(32, max(1, len(recent_people | ({str(current_user)} if current_user is not None else set())))),
        recent_bot_turn_count=min(16, recent_bot_count),
    )

def resolve_conversation_reply(rt: Any, 
    event: dict[str, Any],
    text: str,
    *,
    route: conversation_state.ReplyRoute = conversation_state.ReplyRoute.DIRECT,
    fact_mode: conversation_state.FactMode = conversation_state.FactMode.LOCAL_CONTEXT,
) -> conversation_state.ReplyDecision:
    decision = rt.conversation_state.resolve_reply(rt.conversation_input_for_event(
        event,
        text,
        route=route,
        fact_mode=fact_mode,
    ))
    rt.log({"type": "conversation_state", **rt.conversation_state.brief_diagnostics(decision)})
    return decision

def current_date_context(rt: Any, now: datetime | None = None) -> str:
    return rt.prompt_time.current_date_context(now)

def summary_source_line(rt: Any, message: dict[str, Any]) -> str:
    role = str(message.get("role") or "").strip()
    role_note = f"，{role}" if role else ""
    return f"- {message.get('name')}（QQ: {message.get('user_id')}{role_note}）：{message.get('text')}"

def summarization_prompt(rt: Any, group_id: int, messages: list[dict[str, Any]]) -> str:
    lines = "\n".join(rt.summary_source_line(m) for m in messages)
    instructions = f"""请把下面 QQ 群聊天片段压缩成一句中文上下文摘要，用于之后机器人理解前情。
要求：
- 只保留话题、关键事实、群友态度或待回答线索。
- 如果包含 Esti/机器人发言，只总结它在回应什么或造成了什么连续对话效果，不要保留机器人旧笑话、旧措辞或重复口头禅。
- 不要把已经过去的旧词写得像当前仍在继续的话题；除非群友明确还在接它。
- 不要加入评价，不要编造。
- 不超过 {rt.CONTEXT_SUMMARY_MAX_CHARS} 字。
- 直接输出一句话，不要标题。"""
    data = f"""群号：{group_id}
聊天片段：
{lines}"""
    return rt.generation_service.StructuredPromptText(instructions + "\n\n" + data,
        (rt.prompt_envelope.PromptMessage("system", instructions), rt.prompt_envelope.PromptMessage("user", data)))

def summarize_context_messages(rt: Any, group_id: int, messages: list[dict[str, Any]]) -> str:
    if not messages:
        return ""
    try:
        summary = rt.generate_text(rt.summarization_prompt(group_id, messages), group_id=group_id, purpose="context_summary")
    except Exception as exc:
        rt.log({"type": "context_summary_error", "group_id": group_id, "error": type(exc).__name__})
        summary = "；".join(str(m.get("text") or "") for m in messages)
    return rt.finalize_summary(summary)

def finalize_summary(rt: Any, text: str) -> str:
    return rt.context_store.finalize_summary(
        text,
        max_chars=rt.CONTEXT_SUMMARY_MAX_CHARS,
        is_low_value_fn=rt.is_low_value_summary,
    )

def summary_dedupe_key(rt: Any, text: str) -> str:
    return rt.context_store.summary_dedupe_key(text)

def summary_ngrams(rt: Any, text: str, n: int = 3) -> set[str]:
    return rt.context_store.summary_ngrams(text, n=n)

def is_low_value_summary(rt: Any, text: str) -> bool:
    return rt.context_store.is_low_value_summary(text)

def visible_context_summaries(rt: Any, group_id: int | None, limit: int = 5) -> list[str]:
    return rt.context_store.visible_context_summaries(
        group_id,
        target_group_id=rt.TARGET_GROUP_ID,
        limit=limit,
        context_summaries_for_group_fn=rt.context_summaries_for_group,
        finalize_summary_fn=rt.finalize_summary,
    )

def _apply_context_summary(rt: Any, group_id: int, old_messages: list[dict[str, Any]], summary: str, *, start: float | None = None, async_mode: bool = False, persist_now: bool = True) -> None:
    messages = rt.recent_messages_for_group(group_id)
    summary = rt.finalize_summary(summary)
    if summary:
        rt.context_summaries_for_group(group_id).append(rt.context_store.summary_record(summary, old_messages))
        rt.log({
            "type": "context_compacted",
            "group_id": group_id,
            "messages": len(old_messages),
            "summary_len": len(summary or ""),
            "async": async_mode,
        })
    if rt.CONTEXT_PERSIST_ENABLED and persist_now:
        rt.save_context_cache()
    rt.runtime_stat(
        "context_compaction",
        group_id=group_id,
        messages_compacted=len(old_messages),
        summary_len=len(summary or ""),
        recent_context_count=len(messages),
        summary_count=len(rt.context_summaries_for_group(group_id)),
        pending_batches=len(rt._context_compaction_pending_by_group.get(group_id) or ()),
        duration_ms=rt.runtime_elapsed_ms(start) if start is not None else 0,
        ok=True,
        async_mode=async_mode,
    )

def compact_context_messages(rt: Any, group_id: int, old_messages: list[dict[str, Any]], *, start: float | None = None, async_mode: bool = False) -> None:
    summary = rt.summarize_context_messages(group_id, old_messages) if rt.CONTEXT_SUMMARIZE_ENABLED else "；".join(str(m.get("text") or "") for m in old_messages)
    rt._apply_context_summary(group_id, old_messages, summary, start=start, async_mode=async_mode)

def forget_message(rt, group_id, recalled_id):
    def retained(records):
        for item in records:
            if any(str(item.get(key) or '') == recalled_id for key in ('message_id', 'id', 'msg_id', 'message_seq', 'real_id')):
                continue
            rt.reply_resolution.scrub_quote(item, recalled_id)
            yield item

    recent = rt.recent_messages_for_group(group_id)
    remaining = list(retained(recent))
    recent.clear()
    recent.extend(remaining)
    rt._sync_legacy_recent_messages(group_id)
    rt.context_summaries_for_group(group_id).clear()
    pending = rt._context_compaction_pending_by_group.get(group_id)
    if pending:
        batches = [list(retained(batch)) for batch in pending]
        pending.clear()
        pending.extend(batch for batch in batches if batch)


async def run_context_compaction_worker(rt: Any, group_id: int) -> None:
    try:
        while True:
            pending = rt._context_compaction_pending_by_group.get(group_id)
            if not pending:
                return
            old_messages = pending.popleft()
            epoch = rt._reply_trace_epochs.get(group_id, 0)
            start = rt.runtime_now()
            try:
                summary = await rt.asyncio.to_thread(rt.summarize_context_messages, group_id, old_messages) if rt.CONTEXT_SUMMARIZE_ENABLED else "；".join(str(m.get("text") or "") for m in old_messages)
                if epoch != rt._reply_trace_epochs.get(group_id, 0):
                    continue
                rt._apply_context_summary(group_id, old_messages, summary, start=start, async_mode=True, persist_now=False)
                if rt.CONTEXT_PERSIST_ENABLED:
                    await rt.save_context_cache_async()
            except Exception as exc:
                rt.log({"type": "context_compaction_error", "group_id": group_id, "error": type(exc).__name__})
                rt.runtime_stat(
                    "context_compaction",
                    group_id=group_id,
                    messages_compacted=len(old_messages),
                    summary_len=0,
                    recent_context_count=len(rt.recent_messages_for_group(group_id)),
                    summary_count=len(rt.context_summaries_for_group(group_id)),
                    pending_batches=len(rt._context_compaction_pending_by_group.get(group_id) or ()),
                    duration_ms=rt.runtime_elapsed_ms(start),
                    ok=False,
                    async_mode=True,
                    error=type(exc).__name__,
                )
    finally:
        current = rt.asyncio.current_task()
        if rt._context_compaction_tasks_by_group.get(group_id) is current:
            rt._context_compaction_tasks_by_group.pop(group_id, None)
        pending = rt._context_compaction_pending_by_group.get(group_id)
        if pending:
            rt.schedule_context_compaction_worker(group_id)

def schedule_context_compaction_worker(rt: Any, group_id: int) -> bool:
    try:
        rt.asyncio.get_running_loop()
    except RuntimeError:
        return False
    task = rt._context_compaction_tasks_by_group.get(group_id)
    if task is not None and not task.done():
        return True
    task = rt.asyncio.create_task(rt.run_context_compaction_worker(group_id))
    rt._context_compaction_tasks_by_group[group_id] = task
    rt.log({"type": "context_compaction_scheduled", "group_id": group_id, "pending_batches": len(rt._context_compaction_pending_by_group.get(group_id) or ())})
    return True

def compact_context_if_needed(rt: Any, group_id: int) -> None:
    messages = rt.recent_messages_for_group(group_id)
    overflow = len(messages) - rt.CONTEXT_MAX_MESSAGES
    batch_size = max(1, rt.CONTEXT_SUMMARIZE_BATCH)
    if overflow < batch_size:
        return
    take = min(max(batch_size, overflow), len(messages) - rt.CONTEXT_MAX_MESSAGES)
    old_messages = [messages.popleft() for _ in range(take)]
    rt._sync_legacy_recent_messages(group_id)
    old_messages = [item for item in old_messages if not rt.context_store.is_pending_bot_context_item(item)]
    if not old_messages:
        return
    start = rt.runtime_now()
    if rt.CONTEXT_SUMMARIZE_ENABLED:
        rt._context_compaction_pending_by_group.setdefault(group_id, rt.deque()).append(old_messages)
        if rt.schedule_context_compaction_worker(group_id):
            rt.emit_perf_stat(
                "context_compaction_scheduled",
                group_id=group_id,
                messages_compacted=len(old_messages),
                recent_context_count=len(messages),
                pending_batches=len(rt._context_compaction_pending_by_group.get(group_id) or ()),
            )
            return
        pending = rt._context_compaction_pending_by_group.get(group_id)
        if pending:
            try:
                pending.pop()
            except IndexError:
                pass
    rt.compact_context_messages(group_id, old_messages, start=start, async_mode=False)

def remember_message_item(rt: Any, group_id: int, item: dict[str, Any], *, persist_now: bool = True) -> None:
    rt._context_observation_sequence += 1
    item["_context_observation"] = rt._context_observation_sequence
    rt.recent_messages_for_group(group_id).append(item)
    rt.compact_context_if_needed(group_id)
    rt.metrics.set_context_messages(group_id, len(rt.recent_messages_for_group(group_id)))
    rt._sync_legacy_recent_messages(group_id)
    if rt.CONTEXT_PERSIST_ENABLED and persist_now:
        rt.save_context_cache()

def atmosphere_lease(rt: Any, group_id):
    return (rt._reply_trace_epochs.get(group_id, 0),
            tuple(sorted(rt.GROUP_MODERATION.groups.get(group_id, ()))))

def atmosphere_snapshot(rt: Any, group_id):
    if not rt.ATMOSPHERE_SETTINGS.enabled or not rt.group_access_enabled(group_id):
        return None
    items = [item for item in rt.recent_messages_for_group(group_id)
             if rt.sender_access_permitted({"group_id": group_id, "user_id": item.get("user_id")})]
    accounts = rt.account_roster_for_event({"message_type": "group", "group_id": group_id,
                                        "self_id": rt.bot_id_for_group(group_id)})
    rows = rt.atmosphere_observer.context_rows(items, bot_id=rt.bot_id_for_group(group_id), accounts=accounts,
                                           limit=rt.ATMOSPHERE_SETTINGS.context_messages)
    if not rows:
        return None
    return rt.normal_chat_persona_bundle_for_prompt(group_id), rows, rt.atmosphere_lease(group_id)

def reply_opportunity_active(rt: Any, event, intent):
    gid = rt.group_id_from_event(event)
    return bool(intent.get("_atmosphere_entry")
                and rt.ATMOSPHERE_SETTINGS.enabled and rt.ATMOSPHERE_SETTINGS.send_enabled
                and rt.admin_routes.group_feature_enabled(rt, gid, "proactive")
                and rt.conversation_controller_active(event))

def atmosphere_dispatch(rt: Any, group_id, event, trigger):
    """Admit one source to the existing reply worker, never send from observation."""
    if (not rt.ATMOSPHERE_SETTINGS.enabled or not rt.ATMOSPHERE_SETTINGS.send_enabled
            or not rt.admin_routes.group_feature_enabled(rt, group_id, "proactive")
            or rt.group_id_from_event(event) != group_id or not rt.is_allowed_group(event)
            or event.get("_reply_trace_epoch") != rt._reply_trace_epochs.get(group_id, 0)):
        return {"ok": True, "ignored": "atmosphere_source_changed"}
    mid = rt.reply_actions.message_id(event)
    source = next((r for r in reversed(rt.recent_messages_for_group(group_id))
                   if mid and rt.reply_actions.message_id(r) == mid), None)
    if source is None or source.get("reply_requested") is True:
        return {"ok": True, "ignored": "atmosphere_source_handled"}
    if trigger != "at" and rt.speech_opt_out_blocks(event):
        return {"ok": True, "ignored": "speech_opt_out"}
    admitted = {**event, "_atmosphere_entry": trigger}
    text = rt.message_to_text(event.get("message"))
    action = rt.select_direct_route_action(admitted, text, group_id=group_id,
        base_context_text=rt.message_to_text(event.get("message"), bot_qq=rt.bot_id_for_event(event), include_at=False),
        message_identity=rt.message_identity_from_event(event))
    if action.get("kind") != "process_reply_intent":
        return action
    source["reply_requested"] = True
    if rt.CONTEXT_PERSIST_ENABLED:
        rt.save_context_cache()
    rt.trace_reply_event(event, "atmosphere_admission", trigger=trigger, status="queued")
    rt.increment_runtime_counter("direct_requests")
    return rt.ensure_reply_worker(group_id)

def atmosphere_threshold(rt: Any, group_id):
    return rt.atmosphere_observer.group_threshold(rt.GROUP_CONFIG_DIR, group_id, rt.ATMOSPHERE_SETTINGS)

def atmosphere_runtime(rt: Any):
    if rt._atmosphere_observer is None:
        rt._atmosphere_observer = rt.atmosphere_observer.Observer(rt.ATMOSPHERE_SETTINGS,
            rt.ATMOSPHERE_SETTINGS.model_config(rt.PRIMARY_MODEL_BASE_URL, rt.PRIMARY_MODEL_API_KEY_ENV),
            snapshot=rt.atmosphere_snapshot,
            available=lambda group, lease: (rt.ATMOSPHERE_SETTINGS.enabled and rt.group_access_enabled(group)
                                            and rt.admin_routes.group_feature_enabled(rt, group, "proactive")
                                            and int(rt.atmosphere_threshold(group)) < 100
                                            and rt.atmosphere_lease(group) == lease),
            busy=lambda group: bool(rt._direct_reply_inflight_groups.get(group) or rt.reply_queue_size(group)),
            record=lambda event, data: rt.trace_reply_event(event, "atmosphere_observation", **data),
            dispatch=rt.atmosphere_dispatch, threshold_for=rt.atmosphere_threshold)
    return rt._atmosphere_observer

def remember_bot_reply(rt: Any, group_id: int | None, text: str, self_id: Any = None, *, web_research_status: str = "", public_evidence: object = None) -> None:
    if group_id is None or not text:
        return
    bot_id = str(self_id or rt.bot_id_for_group(group_id) or "3975680980")
    rt.remember_message_item(
        group_id,
        rt.context_store.make_bot_reply_item(text, bot_id=bot_id, max_chars=rt.CONTEXT_MAX_CHARS_PER_MESSAGE,
                                         web_research_status=web_research_status, public_evidence=public_evidence,
                                         timestamp=rt.time.time()),
    )

def remember_bot_pending_reply(rt: Any, group_id: int | None, user_text: str, self_id: Any = None, *, pending_id: str = "") -> None:
    if group_id is None:
        return
    bot_id = str(self_id or rt.bot_id_for_group(group_id) or "3975680980")
    rt.remember_message_item(
        group_id,
        rt.context_store.make_bot_pending_reply_item(user_text, bot_id=bot_id, max_chars=rt.CONTEXT_MAX_CHARS_PER_MESSAGE, pending_id=pending_id),
    )

def drop_last_bot_pending_reply(rt: Any, group_id: int | None, *, pending_id: str = "") -> None:
    changed = rt.context_store.drop_last_bot_pending_reply(
        group_id,
        target_group_id=rt.TARGET_GROUP_ID,
        recent_messages_for_group_fn=rt.recent_messages_for_group,
        legacy_recent_messages=rt._recent_messages,
        pending_id=pending_id,
    )
    if changed:
        rt._sync_legacy_recent_messages(group_id)
        rt.metrics.set_context_messages(group_id, len(rt.recent_messages_for_group(group_id)))
    if changed and rt.CONTEXT_PERSIST_ENABLED:
        rt.save_context_cache()

def replace_last_bot_pending_reply(rt: Any, group_id: int | None, text: str, self_id: Any = None, *, web_research_status: str = "", public_evidence: object = None, pending_id: str = "") -> None:
    rt.drop_last_bot_pending_reply(group_id, pending_id=pending_id)
    if public_evidence:
        rt.remember_bot_reply(group_id, text, self_id, web_research_status=web_research_status, public_evidence=public_evidence)
    elif web_research_status:
        rt.remember_bot_reply(group_id, text, self_id, web_research_status=web_research_status)
    else:
        rt.remember_bot_reply(group_id, text, self_id)

def mark_repeated_bot_wording_for_human_message(rt: Any, group_id: int | None, item: dict[str, Any]) -> None:
    text = str(item.get("text") or "")
    if not text or group_id is None:
        return
    if rt.model_output.proactive_output_repeats_recent_bot_wording(text, rt.recent_bot_reply_texts_for_group(group_id, limit=3), min_key_chars=12, min_ngram_chars=16, overlap_threshold=0.88):
        item["annotation"] = "疑似复读/引用 Esti 旧回复，不一定是新事实或新主体"

def _memory_private_directory_safe(rt: Any, path: Path) -> bool:
    try:
        absolute = path.absolute()
        current = rt.Path(absolute.anchor)
        for part in absolute.parts[1:]:
            current /= part
            try:
                metadata = current.lstat()
            except FileNotFoundError:
                continue
            if rt.stat.S_ISLNK(metadata.st_mode):
                return False
        return True
    except OSError:
        return False

def _memory_speaker_secret(rt: Any) -> bytes:
    """Load or create one private local HMAC key without exposing its path/value."""
    if rt._MEMORY_SPEAKER_SECRET is not None:
        return rt._MEMORY_SPEAKER_SECRET
    with rt._MEMORY_SPEAKER_SECRET_LOCK:
        if rt._MEMORY_SPEAKER_SECRET is not None:
            return rt._MEMORY_SPEAKER_SECRET
        configured = rt.os.getenv("MEMORY_SPEAKER_SECRET", "").encode("utf-8")
        if len(configured) >= 16:
            rt._MEMORY_SPEAKER_SECRET = rt.hashlib.sha256(configured).digest()
            return rt._MEMORY_SPEAKER_SECRET
        filename = ".memory_speaker_key"
        try:
            if not rt._memory_private_directory_safe(rt.GROUP_CONFIG_DIR):
                raise OSError("unsafe storage")
            rt.GROUP_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            directory_flags = rt.os.O_RDONLY | getattr(rt.os, "O_DIRECTORY", 0) | getattr(rt.os, "O_NOFOLLOW", 0)
            directory_fd = rt.os.open(rt.GROUP_CONFIG_DIR, directory_flags)
            try:
                directory_metadata = rt.os.fstat(directory_fd)
                if not rt.stat.S_ISDIR(directory_metadata.st_mode):
                    raise OSError("unsafe storage")
                if directory_metadata.st_mode & 0o077:
                    rt.os.fchmod(directory_fd, 0o700)
                read_flags = rt.os.O_RDONLY | getattr(rt.os, "O_NOFOLLOW", 0)
                try:
                    descriptor = rt.os.open(filename, read_flags, dir_fd=directory_fd)
                except FileNotFoundError:
                    generated = rt.os.urandom(32)
                    create_flags = rt.os.O_WRONLY | rt.os.O_CREAT | rt.os.O_EXCL | getattr(rt.os, "O_NOFOLLOW", 0)
                    descriptor = rt.os.open(filename, create_flags, 0o600, dir_fd=directory_fd)
                    try:
                        view = memoryview(generated)
                        while view:
                            written = rt.os.write(descriptor, view)
                            if written <= 0:
                                raise OSError("secret write failed")
                            view = view[written:]
                        rt.os.fsync(descriptor)
                    finally:
                        rt.os.close(descriptor)
                    rt.os.fsync(directory_fd)
                    stored = generated
                else:
                    try:
                        metadata = rt.os.fstat(descriptor)
                        if (
                            not rt.stat.S_ISREG(metadata.st_mode)
                            or metadata.st_nlink != 1
                            or metadata.st_uid != rt.os.geteuid()
                        ):
                            stored = b""
                        else:
                            if metadata.st_mode & 0o077:
                                rt.os.fchmod(descriptor, 0o600)
                            stored = rt.os.read(descriptor, 129)
                            if len(stored) > 128:
                                stored = b""
                    finally:
                        rt.os.close(descriptor)
            finally:
                rt.os.close(directory_fd)
            rt._MEMORY_SPEAKER_SECRET = rt.hashlib.sha256(stored[:128]).digest() if len(stored) >= 16 else b""
        except Exception:
            rt._MEMORY_SPEAKER_SECRET = b""
        return rt._MEMORY_SPEAKER_SECRET

def memory_opaque_key(rt: Any, group_id: int, namespace: str, value: object) -> str:
    secret = rt._memory_speaker_secret()
    if len(secret) < 16:
        raise RuntimeError("memory speaker key unavailable")
    return rt.speaker_identity.opaque_key(secret, group_id, namespace, value)

def group_notes_for_prompt(rt: Any, group_id: int | None, *, user_text: str = "", event: dict[str, Any] | None = None) -> str:
    if not rt.group_access_enabled(group_id):
        return ""
    parts: list[str] = []
    try:
        global_kb = rt.Path(rt.GROUP_CONFIG_DIR) / "global_knowledge.md"
        if global_kb.is_file():
            kb_text = global_kb.read_text(encoding="utf-8", errors="replace").strip()[:600]
            if kb_text:
                parts.append(f"【全局预设知识】\n{kb_text}")
    except Exception:
        pass
    try:
        notes = rt.admin_memory.render_group_notes_for_prompt(
            group_id,
            group_config_dir=rt.GROUP_CONFIG_DIR,
            max_chars=1600,
        )
        if notes:
            parts.append(notes)
    except Exception:
        pass
    try:
        if hasattr(rt, "memory_graph") and group_id is not None:
            sender_qq = (event or {}).get("user_id") or ""
            mentioned_qqs: list[str] = []
            if isinstance(event, dict) and isinstance(event.get("message"), list):
                for seg in event["message"]:
                    if isinstance(seg, dict) and seg.get("type") == "at":
                        qq = str((seg.get("data") or {}).get("qq") or "").strip()
                        if qq and qq != "all":
                            mentioned_qqs.append(qq)
            recent_texts = [
                str(m.get("text") or "")
                for m in list(rt.recent_messages_for_group(group_id))[-6:]
                if isinstance(m, dict)
            ]
            store = rt.memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, int(group_id))
            graph_ctx = store.render_prompt_context(
                user_text or "",
                sender_qq=sender_qq,
                mentioned_qqs=mentioned_qqs,
                recent_texts=recent_texts,
                max_chars=1500,
            )
            if graph_ctx:
                parts.append(graph_ctx)
    except Exception:
        pass
    return "\n\n".join(parts)

def direct_memory_tools_enabled(rt: Any, group_id: object) -> bool:
    return bool(
        rt.group_access_enabled(group_id)
        and rt.CHAT_ARCHIVE_CONFIG.enabled
        and "jsonl" in rt.CHAT_ARCHIVE_CONFIG.formats
    )

def build_memory_tools_for_group(rt: Any, group_id: int) -> memory_tools.MemoryTools:
    return rt.memory_tools.MemoryTools(
        rt.CHAT_ARCHIVE_CONFIG,
        group_id,
        keyer=rt.memory_opaque_key,
        image_store=rt.image_memory_store(group_id),
        bot_id=rt.bot_id_for_group(group_id),
    )

def remember_message(rt: Any, event: dict[str, Any], text_override: str | None = None, *, text_without_ocr: str | None = None, ocr_text_nonpersistent: bool = False) -> dict[str, Any] | None:
    """记录允许群最近消息，供被 @ 时作为上下文。"""
    if event.get("post_type") != "message" or event.get("message_type") != "group":
        return None
    if not rt.is_allowed_group(event):
        return None
    text = text_override if text_override is not None else rt.message_to_text(event.get("message"), bot_qq=rt.bot_id_for_event(event), include_at=False)
    if not text:
        text = "（非文本消息）"
    text = rt.text_utils.clip_context_text(text, rt.CONTEXT_MAX_CHARS_PER_MESSAGE)
    group_id = rt.group_id_from_event(event)
    if group_id is None:
        return None
    item = {
        "user_id": event.get("user_id"),
        "name": rt._sender_name(event),
        "text": text,
    }
    recorded = rt.prompt_time.message_timestamp(event.get("time"))
    if recorded is not None:
        item["timestamp"] = recorded
    shared = rt.message_content.snapshot(event.get("message"), group_id)
    descriptors = rt.group_file_reader.extract_file_descriptors(event.get("message"))
    if descriptors:
        item["group_files"] = descriptors
    if shared:
        item["shared_message"] = shared
    media_refs = rt.media.extract_media_refs(event.get("message"), max_refs=rt.OCR_MAX_IMAGES_PER_MESSAGE)
    if media_refs:
        item["media_refs"] = media_refs
    if text_without_ocr is not None:
        item["text_without_ocr"] = rt.text_utils.clip_context_text(text_without_ocr, rt.CONTEXT_MAX_CHARS_PER_MESSAGE)
    if ocr_text_nonpersistent:
        item["ocr_text_nonpersistent"] = True
    for key, value in rt.message_identity_from_event(event).items():
        item[key] = value
    quotes = rt.onebot.reply_segments(event)
    if quotes:
        quote_data = quotes[0].get("data") or {}
        item["reply_to"] = rt.onebot.reply_segment_message_id(quote_data)
        if quote_data.get("text"):
            item["quote_preview"] = {"author": rt.onebot.reply_segment_sender_qq(quote_data),
                                     "text": str(quote_data["text"])}
    mentions = rt.onebot.mentioned_account_ids(event.get("message"))
    if mentions:
        item["mentions"] = list(mentions)
        item["real_at_bot"] = rt.is_at_me(event)
    rt.mark_repeated_bot_wording_for_human_message(group_id, item)
    rt.remember_message_item(group_id, item)
    is_bot_message = str(event.get("user_id") or "") == rt.bot_id_for_event(event)
    if not is_bot_message and hasattr(rt, "memory_distiller"):
        rt.memory_distiller.note_group_message_for_distill(rt, group_id)
    if rt.ATMOSPHERE_SETTINGS.enabled and not rt.ATMOSPHERE_SETTINGS.send_enabled and not is_bot_message:
        rt.atmosphere_runtime().notify(group_id, {"group_id": group_id,
            "message_id": rt.message_id_from_event(event), "user_id": event.get("user_id"),
            "time": event.get("time"), "_reply_trace_epoch": rt._reply_trace_epochs.get(group_id, 0)})
    return item

def format_context_summaries(rt: Any, group_id: int | None = None) -> str:
    return rt.context_store.format_context_summaries(
        group_id,
        target_group_id=rt.TARGET_GROUP_ID,
        summary_max=rt.CONTEXT_SUMMARY_MAX,
        visible_context_summaries_fn=rt.visible_context_summaries,
    )

def format_recent_context(rt: Any, group_id: int | None = None) -> str:
    """格式化指定群最近群聊上下文；为空时给出明确说明。"""
    return rt.context_store.format_recent_context(
        group_id,
        target_group_id=rt.TARGET_GROUP_ID,
        context_max_messages=rt.CONTEXT_MAX_MESSAGES,
        recent_messages_for_group_fn=rt.recent_messages_for_group,
        legacy_recent_messages=rt._recent_messages,
    )
