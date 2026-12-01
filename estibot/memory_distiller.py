"""Two-tier long-term memory distillation & nightly deep review pipeline.

- Tier 1 (Incremental): triggers every ~50 active group messages (or on-demand from /admin)
  to quickly capture new group slang, nicknames, alt-accounts, and episode summaries.
- Tier 2 (Nightly Deep Review): runs daily at 04:00 AM (or on-demand from /admin) using
  the strongest configured model to merge duplicate entities/alt-accounts, refine slang
  definitions, promote confirmed candidates, and retire outdated or joke claims.
"""
from __future__ import annotations

import asyncio
from datetime import datetime
import json
from pathlib import Path
import re
import time
from typing import Any

from . import memory_graph

DEFAULT_BATCH_MESSAGES = 50
MIN_INCREMENTAL_INTERVAL_SECONDS = 300.0
NIGHTLY_HOUR = 4

_DISTILL_LOCK = asyncio.Lock()
_PENDING_COUNTS: dict[int, int] = {}
_LAST_RUN_AT: dict[int, float] = {}

_INCREMENTAL_SYSTEM_PROMPT = """你是 QQ 小群长期记忆蒸馏器。你的任务是从一段真实的群聊记录中，提取值得长期记住的高价值事实，严格过滤一次性玩笑、反话、口嗨和普通寒暄。

请只输出严格合法的 JSON 对象（不要 Markdown 代码块，不要额外解释），格式如下：
{
  "people": [
    {"canonical_name": "最常用主称呼", "qq_ids": ["数字QQ号"], "aliases": ["外号/简称/谐音"], "summary": "一句话人物特点或身份", "confidence": 0.85}
  ],
  "slang": [
    {"term": "群内黑话/固定梗", "aliases": ["变体写法"], "meaning": "在本群里的真实含义与出处", "confidence": 0.85}
  ],
  "claims": [
    {"subject": "对应的人物主称呼或黑话词", "predicate": "identity|alt_account|preference|relation|event|rule", "object": "简洁客观的长期事实", "supersedes": "如果明确推翻了旧说法则填旧关键词，否则空串", "confidence": 0.8}
  ],
  "episodes": [
    {"title": "简短事件标题(15字内)", "summary": "谁在何时聊了什么重要话题及结论(80字内)", "keywords": ["关键词1", "关键词2"], "participants": ["人物名"]}
  ]
}

严格规则：
1. 固定外号、大小号（同一个人的多个 QQ 号或昵称）、常驻黑话/梗、明确偏好/雷区、重要澄清是最高优先级。
2. 机器人自己的发言不要当作群友事实记录（除非是群友明确纠正了机器人的认知）。
3. 纯属开玩笑、反讽、一次性表情包吐槽不要写入；不确定但有线索的给 confidence 0.55~0.70（进入候选），明确陈述或多次印证的给 0.78~0.95（自动生效）。
4. 若本段聊天没有值得长期沉淀的新信息，返回四个空数组即可，宁缺毋滥。"""

_NIGHTLY_SYSTEM_PROMPT = """你是 QQ 小群长期记忆的深度复盘整理官。请你认真审视当前群积累的全部人物实体、别名/大小号、黑话词典、事实声明与近期情景记录，进行统一去重、归并与纠偏。

重点检查：
1. 是否存在指向同一个人的重复实体（例如大小号、真名与外号分成了两个实体）？若有，放进 merge_entities 合并！
2. 哪些黑话/梗的表述可以更精准简练，哪些只是过时的一次性玩笑应该 archived 或 supersede？
3. 哪些 candidate（候选态）事实已被近期情景多次印证，可以晋升为 confirmed？
4. 绝对不要修改或归档 status=="locked"（管理员已锁定）的实体或声明。

请只输出严格合法的 JSON 对象（不要 Markdown 代码块）：
{
  "merge_entities": [{"keep_id": "保留实体ID", "drop_id": "被合并实体ID", "reason": "简短原因"}],
  "update_entities": [{"id": "实体ID", "canonical_name": "可选新主名", "summary": "可选精炼简介", "status": "confirmed|archived", "add_aliases": ["补充别名"]}],
  "supersede_claims": [{"claim_id": "过时或玩笑声明ID", "reason": "原因"}],
  "add_claims": [{"subject_id": "实体ID", "predicate": "relation|identity|preference|event", "object": "跨天综合提炼出的高价值事实", "confidence": 0.9}],
  "review_note": "用一句话总结本次复盘整理了什么"
}"""


def _extract_json_object(raw: str) -> dict[str, Any]:
    text = str(raw or "").strip()
    if not text:
        return {}
    # Strip optional ```json ... ``` fences
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fenced:
        text = fenced.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start : end + 1]
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else {}
    except json.JSONDecodeError:
        return {}


def _collect_recent_transcript(
    rt: Any,
    group_id: int,
    *,
    limit: int = 80,
    since_ts: str = "",
) -> tuple[str, str, str]:
    """Read up to ``limit`` recent messages for ``group_id`` from archives or in-memory buffer."""
    rows: list[dict[str, Any]] = []
    # 1. Try chat archives (newest JSONL files first)
    try:
        arch_root = Path(getattr(rt.CHAT_ARCHIVE_CONFIG, "root_dir", Path("logs/chat_archives")))
        group_arch = arch_root / str(group_id)
        if group_arch.is_dir():
            files = sorted(group_arch.glob("*.jsonl"))[-2:]
            for fp in files:
                for line in fp.read_text(encoding="utf-8", errors="replace").splitlines():
                    if not line.strip():
                        continue
                    try:
                        obj = json.loads(line)
                        if isinstance(obj, dict):
                            rows.append(obj)
                    except Exception:
                        continue
    except Exception:
        pass

    # 2. Fallback / supplement with in-memory recent_messages_for_group
    if len(rows) < 12:
        try:
            for item in list(rt.recent_messages_for_group(group_id)):
                if not isinstance(item, dict):
                    continue
                if rt.context_store.is_pending_bot_context_item(item):
                    continue
                rows.append({
                    "ts": item.get("timestamp") or "",
                    "user_id": item.get("user_id") or "",
                    "sender_name": item.get("name") or item.get("sender") or "",
                    "is_bot": item.get("role") == "机器人",
                    "text": item.get("text") or "",
                })
        except Exception:
            pass

    rows = rows[-limit:]
    if not rows:
        return "", "", ""

    lines: list[str] = []
    ts_start = ts_end = ""
    cursor = str(since_ts or "").strip()
    for r in rows:
        txt = str(r.get("text") or r.get("content") or "").strip()
        if not txt or txt == "（非文本消息）":
            continue
        raw_ts = r.get("ts") or r.get("timestamp") or ""
        if isinstance(raw_ts, (int, float)) and raw_ts > 0:
            ts_str = datetime.fromtimestamp(raw_ts).strftime("%Y-%m-%d %H:%M:%S")
        else:
            ts_str = str(raw_ts)[:19].replace("T", " ")
        if cursor and ts_str and ts_str <= cursor:
            continue
        if ts_str:
            if not ts_start:
                ts_start = ts_str
            ts_end = ts_str
        uid = str(r.get("user_id") or r.get("author") or "").strip()
        name = str(r.get("sender_name") or r.get("name") or uid or "群友").strip()
        is_bot = bool(r.get("is_bot") or r.get("self"))
        tag = "[Esti]" if is_bot else (f"{name}(qq:{uid})" if uid and uid.isdigit() else name)
        lines.append(f"[{ts_str[:16]}] {tag}: {txt[:240]}")

    return "\n".join(lines), ts_start, ts_end


def _pick_model_configs(rt: Any, group_id: int, *, prefer_smart: bool) -> list[dict[str, str]]:
    """Return ordered ready HTTP configs for distillation."""
    candidates: list[dict[str, str] | None] = []
    if prefer_smart:
        candidates.append(rt.fallback_text_http_config())
        candidates.append(rt.primary_text_http_config_for_group(group_id))
        if hasattr(rt, "second_fallback_text_http_config"):
            candidates.append(rt.second_fallback_text_http_config())
    else:
        candidates.append(rt.primary_text_http_config_for_group(group_id))
        if hasattr(rt, "second_fallback_text_http_config"):
            candidates.append(rt.second_fallback_text_http_config())
        candidates.append(rt.fallback_text_http_config())

    out: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for cfg in candidates:
        if not isinstance(cfg, dict) or not cfg.get("model") or not cfg.get("base_url"):
            continue
        key = (str(cfg["base_url"]), str(cfg["model"]))
        if key not in seen:
            seen.add(key)
            out.append(cfg)
    return out


async def _call_distill_llm(
    rt: Any,
    group_id: int,
    *,
    system_prompt: str,
    user_prompt: str,
    prefer_smart: bool,
    timeout: float,
    max_tokens: int,
) -> tuple[dict[str, Any], str]:
    configs = _pick_model_configs(rt, group_id, prefer_smart=prefer_smart)
    for raw_cfg in configs:
        cfg = rt.model_client.OpenAICompatibleTextConfig(
            base_url=raw_cfg["base_url"],
            api_key_env=raw_cfg["api_key_env"],
            model=raw_cfg["model"],
            timeout=timeout,
            max_output_tokens=max_tokens,
            reasoning_effort="high" if prefer_smart else "low",
            usage_purpose="context_summary",
            usage_phase="fallback" if prefer_smart else "primary",
            json_output=True,
        )
        try:
            turn = await rt.native_chat.complete(
                [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                [],
                config=cfg,
                allow_tools=False,
                json_output=True,
            )
            msg = getattr(turn, "message", None)
            raw_content = (
                msg.get("content") if isinstance(msg, dict) else getattr(turn, "content", "")
            ) or ""
            if turn.ok and str(raw_content).strip():
                parsed = _extract_json_object(str(raw_content))
                if parsed:
                    return parsed, str(raw_cfg["model"])
        except Exception:
            continue
    return {}, ""


async def distill_incremental(
    rt: Any,
    group_id: int,
    *,
    force: bool = False,
    limit: int = 80,
    only_new: bool = True,
) -> dict[str, Any]:
    gid = int(group_id)
    now = time.monotonic()
    if not force and (now - _LAST_RUN_AT.get(gid, 0.0)) < MIN_INCREMENTAL_INTERVAL_SECONDS:
        return {"ok": True, "skipped": "cooldown", "group_id": gid}
    if _DISTILL_LOCK.locked() and not force:
        return {"ok": True, "skipped": "busy", "group_id": gid}

    async with _DISTILL_LOCK:
        store = memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, gid)
        since_ts = await asyncio.to_thread(store.get_state, "last_distilled_ts") if only_new else ""
        transcript, ts_start, ts_end = await asyncio.to_thread(
            _collect_recent_transcript, rt, gid, limit=limit, since_ts=since_ts,
        )
        if not transcript or len(transcript) < 60:
            return {"ok": True, "skipped": "no_new_messages" if since_ts else "insufficient_messages", "group_id": gid}

        existing = await asyncio.to_thread(store.export_graph)
        known_hint = ""
        if existing["entities"]:
            names = [f"{e['canonical_name']}({e['kind']})" for e in existing["entities"][:30]]
            known_hint = f"本群已知实体参考：{', '.join(names)}\n\n"

        user_prompt = f"{known_hint}以下是本群近期聊天记录，请按要求提炼 JSON：\n\n{transcript}"
        parsed, used_model = await _call_distill_llm(
            rt, gid,
            system_prompt=_INCREMENTAL_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            prefer_smart=False,
            timeout=45.0,
            max_tokens=1800,
        )
        _LAST_RUN_AT[gid] = time.monotonic()
        _PENDING_COUNTS[gid] = 0
        if not parsed:
            return {"ok": False, "error": "distill_model_empty", "group_id": gid}

        def _apply() -> dict[str, int]:
            added_people = added_slang = added_claims = added_episodes = 0
            name_to_id: dict[str, str] = {}
            today = datetime.now().strftime("%Y-%m-%d")

            for p in parsed.get("people") or []:
                if not isinstance(p, dict) or not str(p.get("canonical_name") or "").strip():
                    continue
                conf = float(p.get("confidence") or 0.78)
                status = "confirmed" if conf >= 0.72 else "candidate"
                aliases: list[tuple[str, str]] = []
                for q in p.get("qq_ids") or []:
                    qs = re.sub(r"\D+", "", str(q or ""))
                    if qs:
                        aliases.append((f"qq:{qs}", "qq_id"))
                for a in p.get("aliases") or []:
                    if str(a or "").strip():
                        aliases.append((str(a).strip(), "nickname"))
                eid = store.upsert_entity(
                    kind="person",
                    canonical_name=str(p["canonical_name"]),
                    summary=str(p.get("summary") or ""),
                    aliases=aliases,
                    confidence=conf,
                    status=status,
                )
                name_to_id[memory_graph.normalize_alias(p["canonical_name"])] = eid
                added_people += 1

            for sl in parsed.get("slang") or []:
                if not isinstance(sl, dict) or not str(sl.get("term") or "").strip():
                    continue
                conf = float(sl.get("confidence") or 0.78)
                status = "confirmed" if conf >= 0.72 else "candidate"
                aliases = [(str(a).strip(), "nickname") for a in (sl.get("aliases") or []) if str(a or "").strip()]
                eid = store.upsert_entity(
                    kind="slang",
                    canonical_name=str(sl["term"]),
                    summary=str(sl.get("meaning") or ""),
                    aliases=aliases,
                    confidence=conf,
                    status=status,
                )
                name_to_id[memory_graph.normalize_alias(sl["term"])] = eid
                added_slang += 1

            for cl in parsed.get("claims") or []:
                if not isinstance(cl, dict):
                    continue
                subj = str(cl.get("subject") or "").strip()
                obj = str(cl.get("object") or "").strip()
                if not subj or not obj:
                    continue
                conf = float(cl.get("confidence") or 0.75)
                status = "confirmed" if conf >= 0.72 else "candidate"
                sid = name_to_id.get(memory_graph.normalize_alias(subj))
                if not sid:
                    sid = store.upsert_entity(kind="topic", canonical_name=subj, confidence=conf, status=status)
                    name_to_id[memory_graph.normalize_alias(subj)] = sid
                store.add_claim(
                    subject_id=sid,
                    predicate=str(cl.get("predicate") or "fact"),
                    object_text=obj,
                    confidence=conf,
                    evidence_date=today,
                    status=status,
                    supersedes_text=str(cl.get("supersedes") or ""),
                )
                added_claims += 1

            for ep in parsed.get("episodes") or []:
                if not isinstance(ep, dict) or not str(ep.get("title") or "").strip() or not str(ep.get("summary") or "").strip():
                    continue
                eids = [
                    name_to_id[memory_graph.normalize_alias(pt)]
                    for pt in (ep.get("participants") or [])
                    if memory_graph.normalize_alias(pt) in name_to_id
                ]
                store.add_episode(
                    title=str(ep["title"]),
                    summary=str(ep["summary"]),
                    ts_start=ts_start,
                    ts_end=ts_end,
                    entity_ids=eids,
                    keywords=ep.get("keywords") or [],
                )
                added_episodes += 1

            store.set_state("last_incremental_at", datetime.now().isoformat(timespec="seconds"))
            store.set_state("last_incremental_model", used_model)
            if ts_end:
                store.set_state("last_distilled_ts", ts_end)
            return {
                "people": added_people, "slang": added_slang,
                "claims": added_claims, "episodes": added_episodes,
            }

        counts = await asyncio.to_thread(_apply)
        return {"ok": True, "mode": "incremental", "group_id": gid, "model": used_model, **counts}


async def run_nightly_review(rt: Any, group_id: int | None = None) -> dict[str, Any]:
    target_groups = [int(group_id)] if group_id is not None else sorted(int(g) for g in rt.ALLOWED_GROUP_IDS)
    results: list[dict[str, Any]] = []

    async with _DISTILL_LOCK:
        for gid in target_groups:
            store = memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, gid)
            graph = await asyncio.to_thread(store.export_graph)
            if not graph["entities"] and not graph["episodes"]:
                results.append({"group_id": gid, "skipped": "empty_graph"})
                continue

            compact_payload = {
                "entities": [
                    {
                        "id": e["id"], "kind": e["kind"], "name": e["canonical_name"],
                        "status": e["status"], "mentions": e["mentions"],
                        "summary": e["summary"],
                        "aliases": [a["alias"] for a in e["aliases"][:12]],
                        "claims": [{"id": c["id"], "p": c["predicate"], "t": c["text"], "status": c["status"]} for c in e["claims"][:8]],
                    }
                    for e in graph["entities"][:60]
                ],
                "recent_episodes": [
                    {"date": ep["ts_start"][:16], "title": ep["title"], "summary": ep["summary"]}
                    for ep in graph["episodes"][:15]
                ],
            }
            user_prompt = "以下是本群当前积累的长期记忆图谱与近期情景，请深度复盘整理并输出 JSON：\n\n" + json.dumps(compact_payload, ensure_ascii=False)
            parsed, used_model = await _call_distill_llm(
                rt, gid,
                system_prompt=_NIGHTLY_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                prefer_smart=True,
                timeout=90.0,
                max_tokens=2400,
            )
            if not parsed:
                results.append({"group_id": gid, "ok": False, "error": "nightly_model_empty"})
                continue

            def _apply_review() -> dict[str, Any]:
                merged = updated = superseded = added = 0
                for m in parsed.get("merge_entities") or []:
                    if isinstance(m, dict) and store.merge_entities(str(m.get("keep_id") or ""), str(m.get("drop_id") or "")):
                        merged += 1
                for u in parsed.get("update_entities") or []:
                    if not isinstance(u, dict) or not u.get("id"):
                        continue
                    eid = str(u["id"])
                    # Protect locked entities
                    cur = next((e for e in graph["entities"] if e["id"] == eid), None)
                    if cur and cur["status"] == "locked":
                        continue
                    if store.update_entity(
                        eid,
                        canonical_name=u.get("canonical_name"),
                        summary=u.get("summary"),
                        status=u.get("status"),
                    ):
                        for a in u.get("add_aliases") or []:
                            if str(a or "").strip():
                                store.update_entity(eid, add_alias=str(a).strip(), alias_source="nightly")
                        updated += 1
                for sc in parsed.get("supersede_claims") or []:
                    if isinstance(sc, dict) and store.supersede_claim(str(sc.get("claim_id") or "")):
                        superseded += 1
                today = datetime.now().strftime("%Y-%m-%d")
                for ac in parsed.get("add_claims") or []:
                    if isinstance(ac, dict) and ac.get("subject_id") and ac.get("object"):
                        try:
                            store.add_claim(
                                subject_id=str(ac["subject_id"]),
                                predicate=str(ac.get("predicate") or "fact"),
                                object_text=str(ac["object"]),
                                confidence=float(ac.get("confidence") or 0.88),
                                evidence_date=today,
                                status="confirmed",
                            )
                            added += 1
                        except Exception:
                            pass
                note = str(parsed.get("review_note") or "已完成复盘整理")[:200]
                now_str = datetime.now().isoformat(timespec="seconds")
                store.set_state("last_nightly_date", now_str[:10])
                store.set_state("last_nightly_at", now_str)
                store.set_state("last_nightly_model", used_model)
                store.set_state("last_nightly_note", note)
                return {
                    "group_id": gid, "ok": True, "model": used_model,
                    "merged": merged, "updated": updated, "superseded": superseded, "added": added,
                    "review_note": note,
                }

            results.append(await asyncio.to_thread(_apply_review))
    return {"ok": True, "mode": "nightly", "results": results}


def note_group_message_for_distill(rt: Any, group_id: int) -> None:
    """Increment message counter; schedule incremental distillation every ~50 messages."""
    if rt.os.getenv("PYTEST_CURRENT_TEST"):
        return
    gid = int(group_id)
    count = _PENDING_COUNTS.get(gid, 0) + 1
    _PENDING_COUNTS[gid] = count
    batch = int(getattr(rt, "MEMORY_DISTILL_BATCH_MESSAGES", DEFAULT_BATCH_MESSAGES) or DEFAULT_BATCH_MESSAGES)
    if count >= max(20, batch) and (time.monotonic() - _LAST_RUN_AT.get(gid, 0.0)) >= MIN_INCREMENTAL_INTERVAL_SECONDS:
        _PENDING_COUNTS[gid] = 0
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(distill_incremental(rt, gid))
        except RuntimeError:
            pass


async def nightly_scheduler_loop(rt: Any) -> None:
    """Background loop that triggers nightly deep consolidation once daily at 04:00 AM."""
    while True:
        try:
            await asyncio.sleep(600)
            now = datetime.now()
            if now.hour != NIGHTLY_HOUR:
                continue
            today = now.strftime("%Y-%m-%d")
            # Check if any active group hasn't had today's nightly review yet
            for gid in sorted(int(g) for g in rt.ALLOWED_GROUP_IDS):
                store = memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, gid)
                if store.get_state("last_nightly_date") != today:
                    await distill_incremental(rt, gid, force=True, limit=120)
                    await run_nightly_review(rt, gid)
        except asyncio.CancelledError:
            raise
        except Exception:
            await asyncio.sleep(60)
