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
    {"canonical_name": "最常用主称呼", "qq_ids": ["数字QQ号"], "aliases": ["外号/简称/谐音"], "summary": "一句话客观陈述人物特点或身份", "confidence": 0.85, "needs_review": false}
  ],
  "slang": [
    {"term": "群内黑话/固定梗", "aliases": ["变体写法"], "meaning": "一句话客观陈述在本群里的含义与出处", "confidence": 0.85, "needs_review": false}
  ],
  "claims": [
    {"subject": "对应的人物主称呼或黑话词", "predicate": "identity|alt_account|preference|relation|event|rule", "object": "简洁客观的长期事实", "supersedes": "如果明确推翻了旧说法则填旧关键词，否则空串", "confidence": 0.8}
  ],
  "episodes": [
    {"title": "简短事件标题(15字内)", "summary": "谁在何时聊了什么重要话题及结论(80字内)", "keywords": ["关键词1", "关键词2"], "participants": ["人物名"]}
  ]
}

严格规则：
1. 固定外号、大小号（同一个人的多个 QQ 号或昵称）、**会反复出现且未来仍会使用的常驻黑话/固定群梗**、明确偏好/雷区、重要澄清是最高优先级。
2. **严格区分「常驻黑话/梗」与「一次性群风口语」**：仅出现一次、只带有群聊语言风格特色的临时俏皮话、谐音抖机灵或单轮吐槽（唯一作用是帮助理解当轮语境、未来不会作为固定词条反复出现）**不要**写入 `slang` 词典；只保留真正会反复复用的固定黑话与梗。
3. 机器人自己的发言不要当作群友事实记录（除非是群友明确纠正了机器人的认知）。
4. 明确陈述或多次印证的给 confidence 0.78~0.95（自动生效）；有一定线索但还需观察的给 0.63~0.71（进入候选）。
5. **需要人工判断**：遇到疑似会反复出现的本群黑话/梗、外号或大小号，但**看不懂出处、置信度低（< 0.63）或拿不准是认真设定还是玩笑**时，请将 `needs_review` 设为 `true` 交给管理员评判。**注意：`summary` / `meaning` 必须写成简洁直接的陈述句事实结论（即你推断最可能的含义，方便管理员看对后一键确认生效），严禁在正文里出现“待核验、待确认、待人工判断、存疑、与否、是否”等元描述字样。**
6. 若本段聊天没有值得长期沉淀的新信息，返回四个空数组即可，宁缺毋滥。"""

_NIGHTLY_SYSTEM_PROMPT = """你是 QQ 小群长期记忆的深度复盘整理官。请你认真审视当前群积累的全部人物实体、别名/大小号、黑话词典、事实声明与近期情景记录，进行统一去重、归并与纠偏。

重点检查：
1. 是否存在指向同一个人的重复实体（例如大小号、真名与外号分成了两个实体）？若有，放进 merge_entities 合并！
2. 哪些黑话/梗的表述可以更精准简练；哪些其实只是**一次性群风口语/临时吐槽（不会作为固定梗反复出现）**或过时玩笑，应该设为 `archived` 清理掉？
3. 哪些 candidate（候选态）事实已被近期情景多次印证，可以晋升为 confirmed？
4. 对于 `candidate`（候选态）中复盘后依然**拿不准、看不懂出处、或疑似大小号/黑话但证据不足**的条目，可将 status 设为 `needs_review` 推送给管理员人工判断；**对于已经是 `confirmed`（已生效）的条目，严禁将其退回 `needs_review`！注意：无论是否为 `needs_review`，`summary` 都必须写成干净直接的陈述句事实结论，方便管理员一键确认，严禁写入“待核验、存疑、与否、待确认、待人工判断”等字样。**
5. 绝对不要修改或归档 status=="locked"（管理员已锁定）或 confidence>=0.99（管理员已人工确认）的实体或声明。

请只输出严格合法的 JSON 对象（不要 Markdown 代码块）：
{
  "merge_entities": [{"keep_id": "保留实体ID", "drop_id": "被合并实体ID", "reason": "简短原因"}],
  "update_entities": [{"id": "实体ID", "canonical_name": "可选新主名", "summary": "可选精炼简介", "status": "confirmed|needs_review|archived", "add_aliases": ["补充别名"]}],
  "supersede_claims": [{"claim_id": "过时或玩笑声明ID", "reason": "原因"}],
  "add_claims": [{"subject_id": "实体ID", "predicate": "relation|identity|preference|event", "object": "跨天综合提炼出的高价值事实", "confidence": 0.9}],
  "review_note": "用一句话总结本次复盘整理了什么"
}"""


_STYLE_SYSTEM_PROMPT = """你是 QQ 小群氛围与发言风格分析师。请根据提供的本群跨日期真实聊天抽样，总结一份简洁实用的「本群发言风格基线」，供群聊机器人作为融入群聊气氛的参考。

请只输出严格合法的 JSON 对象（不要 Markdown 代码块）：
{
  "tone": "一句话概括本群整体语气与氛围（如轻松吐槽/二次元玩梗/技术闲聊/深夜树洞等）",
  "rhythm": "一句话概括发言节奏与长度偏好（如短句高频接梗、偶尔长段认真讨论等）",
  "banter_habits": "群友高频口癖、接话方式与互动习惯（简明列举3-5点）",
  "boundaries": "需要避开的雷点或分寸提醒（绝不学习脏话、人身攻击或刷屏复读）",
  "summary_block": "整合成一段不超过280字的中文提示词片段，直接面向机器人说明如何在保持自身性格的前提下自然融入本群气氛"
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


def _list_daily_archive_files(rt: Any, group_id: int) -> list[Path]:
    """Return chronologically sorted daily JSONL archive files for ``group_id``.

    Supports both flat ``YYYY-MM-DD.jsonl`` and nested ``YYYY-MM/YYYY-MM-DD.jsonl``.
    """
    try:
        cfg = getattr(rt, "CHAT_ARCHIVE_CONFIG", None)
        arch_root = Path(getattr(cfg, "root", None) or getattr(cfg, "root_dir", None) or Path("logs/chat_archives"))
        group_arch = arch_root / str(group_id)
        if not group_arch.is_dir():
            return []
        files = [
            p for p in group_arch.rglob("*.jsonl")
            if p.is_file() and p.name != "shared-recalled.jsonl"
        ]
        files.sort(key=lambda p: p.relative_to(group_arch).as_posix())
        return files
    except Exception:
        return []


def _read_jsonl_rows(fp: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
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
    return rows


def _format_archive_rows(
    rows: list[dict[str, Any]],
    *,
    since_ts: str = "",
    skip_bot: bool = False,
) -> tuple[str, str, str]:
    lines: list[str] = []
    ts_start = ts_end = ""
    cursor = str(since_ts or "").strip()
    for r in rows:
        txt = str(r.get("text") or r.get("content") or "").strip()
        if not txt or txt == "（非文本消息）":
            continue
        is_bot = bool(r.get("is_bot") or r.get("self") or r.get("direction") == "outbound")
        if skip_bot and is_bot:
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
        tag = "[Esti]" if is_bot else (f"{name}(qq:{uid})" if uid and uid.isdigit() else name)
        lines.append(f"[{ts_str[:16]}] {tag}: {txt[:240]}")
    return "\n".join(lines), ts_start, ts_end


def _collect_recent_transcript(
    rt: Any,
    group_id: int,
    *,
    limit: int = 80,
    since_ts: str = "",
) -> tuple[str, str, str]:
    """Read up to ``limit`` recent messages for ``group_id`` from archives or in-memory buffer."""
    rows: list[dict[str, Any]] = []
    for fp in _list_daily_archive_files(rt, group_id)[-2:]:
        rows.extend(_read_jsonl_rows(fp))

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
    return _format_archive_rows(rows, since_ts=since_ts)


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


def _apply_incremental_parsed(
    store: memory_graph.MemoryGraphStore,
    parsed: dict[str, Any],
    *,
    ts_start: str = "",
    ts_end: str = "",
) -> dict[str, int]:
    added_people = added_slang = added_claims = added_episodes = 0
    name_to_id: dict[str, str] = {}
    ev_date = (ts_end or ts_start)[:10] or datetime.now().strftime("%Y-%m-%d")

    for p in parsed.get("people") or []:
        if not isinstance(p, dict) or not str(p.get("canonical_name") or "").strip():
            continue
        conf = float(p.get("confidence") or 0.78)
        need_rev = bool(p.get("needs_review")) or conf < 0.63
        status = "needs_review" if need_rev else ("confirmed" if conf >= 0.72 else "candidate")
        summary = str(p.get("summary") or "").strip()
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
            summary=summary,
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
        need_rev = bool(sl.get("needs_review")) or conf < 0.63
        status = "needs_review" if need_rev else ("confirmed" if conf >= 0.72 else "candidate")
        meaning = str(sl.get("meaning") or "").strip()
        aliases = [(str(a).strip(), "nickname") for a in (sl.get("aliases") or []) if str(a or "").strip()]
        eid = store.upsert_entity(
            kind="slang",
            canonical_name=str(sl["term"]),
            summary=meaning,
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
            evidence_date=ev_date,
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

    return {
        "people": added_people, "slang": added_slang,
        "claims": added_claims, "episodes": added_episodes,
    }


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
            counts = _apply_incremental_parsed(store, parsed, ts_start=ts_start, ts_end=ts_end)
            store.set_state("last_incremental_at", datetime.now().isoformat(timespec="seconds"))
            store.set_state("last_incremental_model", used_model)
            if ts_end:
                store.set_state("last_distilled_ts", ts_end)
            return counts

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
                        "aliases": [a["alias"] for a in e["aliases"][:10]],
                        "claims": [{"id": c["id"], "p": c["predicate"], "t": c["text"], "status": c["status"]} for c in e["claims"][:6]],
                    }
                    for e in graph["entities"][:50]
                ],
                "recent_episodes": [
                    {"date": ep["ts_start"][:16], "title": ep["title"], "summary": ep["summary"]}
                    for ep in graph["episodes"][:12]
                ],
            }
            user_prompt = "以下是本群当前积累的长期记忆图谱与近期情景，请深度复盘整理并输出 JSON：\n\n" + json.dumps(compact_payload, ensure_ascii=False)
            parsed, used_model = await _call_distill_llm(
                rt, gid,
                system_prompt=_NIGHTLY_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                prefer_smart=True,
                timeout=110.0,
                max_tokens=4096,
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
                    cur = next((e for e in graph["entities"] if e["id"] == eid), None)
                    if not cur or cur["status"] == "locked":
                        continue
                    # Protect human-verified (confidence >= 0.99) entities from automated overwrite/archive/demotion
                    human_verified = float(cur.get("confidence") or 0) >= 0.99
                    if human_verified:
                        for a in u.get("add_aliases") or []:
                            if str(a or "").strip():
                                store.update_entity(eid, add_alias=str(a).strip(), alias_source="nightly")
                        continue
                    req_status = u.get("status")
                    # Never demote an already-confirmed entity back into the human review queue
                    if cur["status"] == "confirmed" and req_status in {"needs_review", "candidate"}:
                        req_status = "confirmed"
                    if store.update_entity(
                        eid,
                        canonical_name=u.get("canonical_name"),
                        summary=u.get("summary"),
                        status=req_status,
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


def _sample_style_transcript(rt: Any, group_id: int, *, max_days: int = 16, per_day: int = 16) -> str:
    """Sample representative bursts of non-bot human conversation across historical archive days."""
    files = _list_daily_archive_files(rt, group_id)
    if not files:
        text, _, _ = _collect_recent_transcript(rt, group_id, limit=120)
        return text
    if len(files) > max_days:
        step = (len(files) - 1) / float(max_days - 1)
        picked = [files[round(i * step)] for i in range(max_days)]
    else:
        picked = files
    sections: list[str] = []
    for fp in picked:
        rows = _read_jsonl_rows(fp)
        human_rows = [
            r for r in rows
            if not bool(r.get("is_bot") or r.get("self") or r.get("direction") == "outbound")
            and str(r.get("text") or r.get("content") or "").strip() not in {"", "（非文本消息）"}
        ]
        if len(human_rows) < 4:
            continue
        # Pick a contiguous burst from the middle/active section of that day
        start = max(0, (len(human_rows) - per_day) // 2)
        chunk = human_rows[start : start + per_day]
        txt, _, _ = _format_archive_rows(chunk, skip_bot=True)
        if txt:
            sections.append(f"--- {fp.stem} ---\n{txt}")
    return "\n\n".join(sections)


async def distill_group_style(rt: Any, group_id: int, *, force: bool = False) -> dict[str, Any]:
    """Distill a concise group chatting style baseline from cross-day historical chat samples."""
    gid = int(group_id)
    store = memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, gid)
    cur = await asyncio.to_thread(store.get_style_profile)
    if cur["locked"] and not force:
        return {"ok": True, "skipped": "style_locked", "group_id": gid, "style": cur}

    sample = await asyncio.to_thread(_sample_style_transcript, rt, gid)
    if not sample or len(sample) < 120:
        return {"ok": True, "skipped": "insufficient_history", "group_id": gid}

    user_prompt = f"以下是本群跨越不同日期的真实聊天抽样，请提炼本群发言风格基线 JSON：\n\n{sample[:14000]}"
    parsed, used_model = await _call_distill_llm(
        rt, gid,
        system_prompt=_STYLE_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        prefer_smart=True,
        timeout=75.0,
        max_tokens=1400,
    )
    if not parsed:
        return {"ok": False, "error": "style_model_empty", "group_id": gid}

    summary_block = str(parsed.get("summary_block") or "").strip()
    if not summary_block:
        parts = [
            f"氛围：{parsed.get('tone')}" if parsed.get("tone") else "",
            f"节奏：{parsed.get('rhythm')}" if parsed.get("rhythm") else "",
            f"习惯：{parsed.get('banter_habits')}" if parsed.get("banter_habits") else "",
            f"分寸：{parsed.get('boundaries')}" if parsed.get("boundaries") else "",
        ]
        summary_block = " ".join(p for p in parts if p).strip()
    if not summary_block:
        return {"ok": False, "error": "style_empty_block", "group_id": gid}

    saved = await asyncio.to_thread(store.set_style_profile, summary_block, model=used_model)
    return {"ok": True, "mode": "style", "group_id": gid, "model": used_model, "style": saved}


def _collect_backfill_chunks(
    rt: Any,
    group_id: int,
    *,
    days: int = 45,
    max_chunks: int = 20,
    chunk_size: int = 120,
) -> tuple[list[tuple[str, str, str]], str]:
    """Slice recent historical daily archives into evenly-spaced chunks for backfill distillation."""
    files = _list_daily_archive_files(rt, group_id)
    if not files:
        return [], ""
    files = files[-max(1, days):]
    all_rows: list[dict[str, Any]] = []
    for fp in files:
        for r in _read_jsonl_rows(fp):
            txt = str(r.get("text") or r.get("content") or "").strip()
            if txt and txt != "（非文本消息）":
                all_rows.append(r)
    if len(all_rows) < 12:
        return [], ""

    raw_chunks: list[list[dict[str, Any]]] = [
        all_rows[i : i + chunk_size]
        for i in range(0, len(all_rows), chunk_size)
        if len(all_rows[i : i + chunk_size]) >= 12
    ]
    if not raw_chunks:
        raw_chunks = [all_rows]
    if len(raw_chunks) > max_chunks:
        step = (len(raw_chunks) - 1) / float(max_chunks - 1)
        raw_chunks = [raw_chunks[round(i * step)] for i in range(max_chunks)]

    formatted: list[tuple[str, str, str]] = []
    newest_ts = ""
    for ch in raw_chunks:
        txt, ts_s, ts_e = _format_archive_rows(ch)
        if txt and len(txt) >= 60:
            formatted.append((txt, ts_s, ts_e))
            if ts_e and ts_e > newest_ts:
                newest_ts = ts_e
    return formatted, newest_ts


async def backfill_history(
    rt: Any,
    group_id: int,
    *,
    days: int = 45,
    max_chunks: int = 18,
    chunk_size: int = 120,
    concurrency: int = 4,
    include_style: bool = True,
    include_review: bool = True,
) -> dict[str, Any]:
    """Backfill historical chat archives into memory_graph using concurrent unlimited fast models,
    then distill group style profile and run smart-model consolidation review."""
    gid = int(group_id)
    chunks, newest_ts = await asyncio.to_thread(
        _collect_backfill_chunks, rt, gid, days=days, max_chunks=max_chunks, chunk_size=chunk_size,
    )
    if not chunks:
        return {"ok": True, "skipped": "no_archive_history", "group_id": gid}

    store = memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, gid)
    sem = asyncio.Semaphore(max(1, concurrency))

    async def _run_chunk(idx: int, chunk: tuple[str, str, str]) -> tuple[dict[str, Any], str, str, str]:
        txt, ts_s, ts_e = chunk
        async with sem:
            user_prompt = f"以下是本群历史聊天记录片段（第 {idx + 1}/{len(chunks)} 段，时间 {ts_s[:16]} ~ {ts_e[:16]}），请按要求提炼长期人物/外号/大小号/黑话/梗/情景 JSON：\n\n{txt}"
            parsed, model = await _call_distill_llm(
                rt, gid,
                system_prompt=_INCREMENTAL_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                prefer_smart=False,
                timeout=60.0,
                max_tokens=1800,
            )
            return parsed, model, ts_s, ts_e

    chunk_results = await asyncio.gather(*[_run_chunk(i, ch) for i, ch in enumerate(chunks)])

    def _apply_all() -> dict[str, Any]:
        totals = {"people": 0, "slang": 0, "claims": 0, "episodes": 0, "chunks_ok": 0}
        used_models: set[str] = set()
        for parsed, model, ts_s, ts_e in chunk_results:
            if not parsed:
                continue
            totals["chunks_ok"] += 1
            if model:
                used_models.add(model)
            c = _apply_incremental_parsed(store, parsed, ts_start=ts_s, ts_end=ts_e)
            for k in ("people", "slang", "claims", "episodes"):
                totals[k] += c[k]
        now_str = datetime.now().isoformat(timespec="seconds")
        store.set_state("last_backfill_at", now_str)
        if newest_ts:
            cur_cursor = store.get_state("last_distilled_ts")
            if newest_ts > cur_cursor:
                store.set_state("last_distilled_ts", newest_ts)
        totals["models"] = sorted(used_models)
        return totals

    totals = await asyncio.to_thread(_apply_all)
    style_res: dict[str, Any] = {}
    if include_style:
        style_res = await distill_group_style(rt, gid, force=False)
    review_res: dict[str, Any] = {}
    if include_review and totals["chunks_ok"] > 0:
        review_res = await run_nightly_review(rt, gid)
    return {
        "ok": True,
        "mode": "backfill",
        "group_id": gid,
        "chunks_total": len(chunks),
        **totals,
        "style_ok": bool(style_res.get("ok")),
        "review_ok": bool(review_res.get("ok")),
    }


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
